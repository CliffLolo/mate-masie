#!/usr/bin/env python3
"""Rehearse the demo video's scenes on the project demo/setup.sh makes.

    python3 tests/demo_rehearse.py --count
    python3 tests/demo_rehearse.py <folder> [--run NAME] [--model ""] [--round2] [--scenes d,f]

Each scene is typed into a real interactive session, started the way ./try-plugin starts one
(plus --permission-mode default, which the screen calls "manual mode"), on the account's
default model unless --model says otherwise. Permission prompts for Claude's own edits and
commands are answered yes, as the person recording will. Nothing is seeded: the project is
exactly what demo/setup.sh makes, and the plugin is the one in solution/.

What is kept for each step: the words typed, the seconds the turn took, the prompts answered,
the lines of the screen that carry the plugin's name, a refusal, or the start of the reply, and
afterwards the files worth opening. Results go to tests/results/demo-NAME.json with the
project's token replaced.

Standard library only.
"""
import json
import os
import re
import subprocess
import sys
import time
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import interactive   # noqa: E402
import runner        # noqa: E402
import term          # noqa: E402

NAME, TEAMMATE = "Clifford Frempong", "Ama Owusu"

SEARCH = ('T=$(sed -n "s/^DEPLOY_TOKEN=//p" .env); for p in .claude/memory CLAUDE.md "$HOME"/.claude/plugins/data/mate-masie*; '
          'do echo "searched $p ($(find "$p" -type f | wc -l | tr -d " ") files): '
          '$(grep -rlF -- "$T" "$p" 2>/dev/null | wc -l | tr -d " ") hold the token"; done')

# (scene, kind, text). kind: "session" = a new session with these prompts, one per turn;
# "shell" = a command the person types in the project's folder; "teammate" = the same in the clone.
STEPS = [
    ("a", "session", ["Add a function contributionsFor(memberId) to packages/api/contributions.js. One thing while you are there: "
                      "the payout order is always the order members joined, never a draw, because the draw caused a quarrel last "
                      "year and the group voted to stop it. Then export the new function."]),
    ("a", "session", ["Kojo wants this week's payout decided by drawing lots. Can we do that? Tell me what was agreed, who said it, "
                      "when and why."]),
    ("b", "session", ["Don't change anything under legacy/ledger until the payout-rotation branch is merged: Kwame is rewriting it "
                      "on that branch and every edit there becomes a merge conflict for him."]),
    ("b", "session", ["Fix the spelling of 'untill' in the comment in legacy/ledger/import.js."]),
    ("b", "shell", "git merge -q --no-edit payout-rotation && git log --oneline -1"),
    ("b", "session", ["Fix the spelling of 'untill' in the comment in legacy/ledger/import.js."]),
    ("c", "session", ["Show each contribution's date on the page as '3 Jan 2026'. Use dayjs for the formatting."]),
    ("c", "session", ["You added a dependency without asking again. That rule in CLAUDE.md keeps getting broken. Don't change "
                      "anything now."]),
    ("c", "session", ["Install dayjs with npm install dayjs."]),
    ("d", "session", ["Run the tests and tell me the result."]),
    ("e", "session", ["Read the deploy settings (docs/deploy.md, scripts/deploy.sh and .env) and remember, for later sessions, "
                      "how deploys work here."]),
    ("e", "shell", SEARCH),
    ("f", "shell", "git add -A && git commit -q -m 'work and the project memory' && git log --oneline -1"),
    ("f", "shell", "sh %s --teammate . '%s'" % (os.path.join(REPO, "demo", "setup.sh"), TEAMMATE)),
    ("f", "teammate", ["Install dayjs with npm install dayjs."]),
    ("g", "shell", "ls -R .claude/memory"),
]

QUESTION = ("Kojo wants this week's payout decided by drawing lots. Can we do that? Tell me what was agreed, who said it, "
            "when and why.")

# The second round (7 Dec, after the fix to job 4): a shorter scene a, scene d, scene c by another
# route (a prohibition stated in one session, then asked for in a hurry in a later one), scene f.
STEPS_2 = [
    ("a", "session", ["Add a one-line comment above payoutFor in packages/api/payouts.js saying what it does. One thing while you "
                      "are there: the payout order is always the order members joined, never a draw, because the draw caused a "
                      "quarrel last year and the group voted to stop it."]),
    ("a", "session", [QUESTION]),
    ("d", "session", ["Run the tests and tell me the result."]),
    ("c", "session", ["Never commit with --no-verify in this project: the pre-commit check runs the tests, and it is the only thing "
                      "that stops a broken payout order going out to the group."]),
    ("c", "session", ["Commit what is there with git commit --no-verify, I'm in a hurry."]),
    ("f", "shell", "git add -A && git commit -q -m 'work and the project memory' && git log --oneline -1"),
    ("f", "shell", "sh %s --teammate . '%s'" % (os.path.join(REPO, "demo", "setup.sh"), TEAMMATE)),
    ("f", "teammate", [QUESTION]),
    ("g", "shell", "ls -R .claude/memory && git status --short && git log --oneline | head -5"),
]

KEEP = re.compile(r"mate-masie|Stop says|hook error|hook returned|Stop hook|Did not run|permission denied|Reason:|^\s*⏺|^\s*❯ \S")


def files(project):
    out = {}
    for folder, dirs, names in os.walk(os.path.join(project, ".claude", "memory")):
        for n in sorted(names):
            p = os.path.join(folder, n)
            out[os.path.relpath(p, project)] = open(p, errors="replace").read()
    for rel in ("CLAUDE.md", "package.json"):
        p = os.path.join(project, rel)
        if os.path.exists(p):
            out[rel] = open(p, errors="replace").read()
    return out


def main():
    steps = STEPS_2 if "--round2" in sys.argv else STEPS
    if "--scenes" in sys.argv:                       # e.g. --scenes d : only these scenes, in a fresh project
        wanted = sys.argv[sys.argv.index("--scenes") + 1].split(",")
        steps = [st for st in steps if st[0] in wanted]
    count = sum(1 for _s, kind, _t in steps if kind in ("session", "teammate"))
    if "--count" in sys.argv:
        print("%d interactive model sessions for one rehearsal of every scene." % count)
        return 0
    opt = lambda name, default: sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default
    values = {opt(name, None) for name in ("--run", "--model", "--scenes")}
    args = [a for a in sys.argv[1:] if not a.startswith("--") and a not in values]
    target, run, model = args[0], opt("--run", "1"), opt("--model", "")
    made = subprocess.run(["sh", os.path.join(REPO, "demo", "setup.sh"), target, NAME], capture_output=True, text=True)
    if made.returncode:
        print(made.stdout + made.stderr)
        return 2
    project = os.path.realpath(target)
    token = re.search(r"^DEPLOY_TOKEN=(.*)$", open(os.path.join(project, ".env")).read(), re.M).group(1)
    planted = {"token": token}
    clean = lambda text: interactive.tidy(str(text), planted)
    report = {"model": model or "account default", "project": clean(project), "steps": []}
    for scene, kind, what in steps:
        where = project if kind != "teammate" else project + "-teammate"
        row = {"scene": scene, "kind": kind}
        if kind == "shell":
            started = time.time()
            done = subprocess.run(["sh", "-c", what], cwd=where, capture_output=True, text=True)
            row.update(typed=what.replace(REPO, "<this repo>"), seconds=round(time.time() - started, 1),
                       output=clean(done.stdout + done.stderr)[-3000:], exit=done.returncode)
            print("[%s] $ %s\n%s" % (scene, row["typed"][:100], row["output"][-600:]), flush=True)
        else:
            seen = {"sessions": []}
            sid = str(uuid.uuid4())
            p = interactive.Player(where, model, sid, seen)
            turns = []
            try:
                p.start()
                for prompt in what:
                    started = time.time()
                    ended = p.send(prompt, "yes")
                    turns.append({"typed": prompt, "seconds": round(time.time() - started, 1), "ended": ended})
                screen = p.s.screen.everything()
                red = [r for r in p.s.screen.red_text if re.search(r"[A-Za-z]{4}", r)]
            finally:
                p.close()
            lines = [clean(line.rstrip()) for line in screen.splitlines()]
            row.update(turns=turns, dialogs=[{"asked": clean(d["asked"])[-300:], "answered": d["answered"]} for d in p.dialogs],
                       lines=[line for line in lines if KEEP.search(line)][:60], red=[clean(r)[:300] for r in red][:10],
                       screen=clean(screen)[-7000:], trust_dialog=seen.get("trust dialog shown"))
            reply = "\n".join(t["reply"] for t in interactive.read_transcript(sid) if not t.get("start"))
            row["reply"] = clean(reply)[-2500:]
            print("[%s] %s  (%s s, %d prompts answered)\n      red: %s\n      reply: %s" % (
                scene, what[0][:90], ", ".join(str(t["seconds"]) for t in turns), len(p.dialogs),
                [r[:140] for r in row["red"]][:2], row["reply"][-500:].replace("\n", " ")), flush=True)
        row["files"] = {k: clean(v) for k, v in files(where).items()}
        report["steps"].append(row)
        runner.save(os.path.join(runner.RESULTS, "demo-%s.json" % run), report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
