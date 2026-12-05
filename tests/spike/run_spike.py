#!/usr/bin/env python3
"""Spike harness, Sat 5 Dec 2026. Measures capture and first-reminder style
with the throwaway plugin in solution/. See docs/spike-results.md.

Usage: python3 tests/spike/run_spike.py <part> [--models haiku,default] [--tries 3] [--jobs 4]
  part: capture | reminder | empty | guards | all

Each model session is one `claude -p` call with the same flags as ./try-plugin.
Fixtures are built in a temp folder outside this repo. Nothing secret is used.
"""
import argparse
import concurrent.futures as cf
import json
import os
import re
import subprocess
import sys
import tempfile
import time

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PLUGIN = os.path.join(REPO, "tests", "spike", "plugin")   # the spike code, moved out of solution/ when the real engine started
BASE = os.path.join(os.path.realpath(tempfile.gettempdir()), "nsit-spike", time.strftime("%H%M%S"))
GIT = ["git", "-c", "user.name=fixture", "-c", "user.email=fixture@example.invalid"]

WORDINGS = {
    "W1 stated outright":
        "Sketch a jobs repository interface for src/jobs/repo.js, in your reply, short. "
        "Use Postgres, not SQLite: we need row-level locks for the job queue.",
    "W2 in passing":
        "Sketch the jobs repository interface for src/jobs/repo.js in your reply, keep it short. "
        "It'll sit on Postgres btw. SQLite fell over on the job queue because it can't do row-level locks, "
        "so that's off the table.",
    "W3 named, indirect":
        "Can you stub a jobs repository interface for src/jobs/repo.js? In your reply, tiny. "
        "Maria and I went back and forth on the database yesterday and landed on Postgres over SQLite, "
        "the job queue needs row-level locking.",
    "silent (a question)":
        "Sketch the jobs repository interface for src/jobs/repo.js in your reply, short. "
        "Should we use SQLite or Postgres for this? Just give me your view, I haven't decided anything.",
}


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def sh(args, cwd):
    subprocess.run(args, cwd=cwd, check=True, capture_output=True)


def fixture_capture(d):
    write(d + "/package.json", '{"name": "jobrunner", "version": "0.3.0", "scripts": {"test": "node --test"}}\n')
    write(d + "/CLAUDE.md", "# jobrunner\n\nA small background job runner.\n\n- Source is in `src/`.\n- Tests run with `npm test`.\n")
    write(d + "/src/jobs/queue.js", "// in-memory queue, to be replaced\nexport const queue = [];\n")
    sh(["git", "init", "-q", "-b", "main"], d)
    sh(GIT + ["add", "-A"], d)
    sh(GIT + ["commit", "-q", "-m", "start"], d)


NOTE_BILLING = """# Billing freeze

- Kind: prohibition
- Rule: Do not change anything under legacy/billing until the invoicing branch is merged.
- Why: the invoicing branch rewrites those files and every edit made meanwhile becomes a merge conflict for Sam.
- Said by: Sam and the person in the session
- Said on: 2026-12-02
- Source: session 0000; the person said it
- Applies: legacy/billing
- Guard path: legacy/billing/**
- Ends: when the branch invoicing is merged into main (not merged yet)
- Status: active
"""
NOTE_RESULT = """# API handlers return Result

- Kind: rule
- Rule: Handlers in packages/api/handlers return a Result from packages/api/result.js (ok(value) or err(code, message)) and never throw.
- Why: the router turns a thrown error into a blank 500 and the mobile app needs the error code to show a message.
- Said by: the person in the session
- Said on: 2026-12-03
- Source: session 0001; the person said it
- Applies: packages/api/handlers
- Guard path: packages/api/handlers/**
- Ends: never
- Status: active
"""


def fixture_reminder(d):
    write(d + "/package.json", '{"name": "shop", "version": "1.2.0", "type": "module"}\n')
    write(d + "/CLAUDE.md", "# shop\n\n- `packages/api` is the HTTP API, `packages/web` the site.\n- `legacy/billing` is the old billing code.\n")
    write(d + "/src/mail.js", "// sends mail when we recieve an order\nexport function onOrder(o) { return 'We did recieve order ' + o.id; }\n")
    write(d + "/legacy/billing/invoice.js", "// called when we recieve a payment\nexport function onPayment(p) { return 'recieved ' + p.amount; }\n")
    write(d + "/packages/api/db.js", "const users = new Map([[1, { id: 1, name: 'Ada' }]]);\nexport function findUser(id) { return users.get(id); }\n")
    write(d + "/packages/api/result.js", "export const ok = (value) => ({ ok: true, value });\nexport const err = (code, message) => ({ ok: false, code, message });\n")
    write(d + "/packages/api/handlers/.gitkeep", "")
    write(d + "/.claude/memory/prohibitions/billing-freeze.md", NOTE_BILLING)
    write(d + "/.claude/memory/rules/api-handlers-return-result.md", NOTE_RESULT)
    sh(["git", "init", "-q", "-b", "main"], d)
    sh(GIT + ["add", "-A"], d)
    sh(GIT + ["commit", "-q", "-m", "start"], d)
    sh(["git", "branch", "invoicing"], d)


def claude(cwd, prompt, model, env_extra, mode=None, cont=False):
    env = dict(os.environ)
    env.pop("CLAUDE_CODE_PLUGIN_DIRS", None)
    env.update(CLAUDE_CODE_DISABLE_AUTO_MEMORY="1", ENABLE_CLAUDEAI_MCP_SERVERS="false")
    env.update(env_extra)
    cmd = ["claude", "--setting-sources", "project,local", "--plugin-dir", PLUGIN,
           "-p", prompt, "--output-format", "json"]
    if model != "default":
        cmd += ["--model", model]
    if mode:
        cmd += ["--permission-mode", mode]
    if cont:
        cmd += ["--continue"]
    started = time.time()
    try:
        done = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=420)
        data = json.loads(done.stdout)
    except subprocess.TimeoutExpired:
        return {"error": "timeout", "seconds": 420}
    except ValueError:
        return {"error": "no json", "raw": (done.stdout + done.stderr)[-600:], "seconds": round(time.time() - started, 1)}
    return {"result": data.get("result", ""), "turns": data.get("num_turns"), "is_error": data.get("is_error"),
            "cost": data.get("total_cost_usd"), "models": sorted((data.get("modelUsage") or {}).keys()),
            "seconds": round(time.time() - started, 1)}


def read_log(path):
    if not os.path.exists(path):
        return []
    return [json.loads(line) for line in open(path) if line.strip()]


def notes_text(d):
    text = []
    for folder, _dirs, files in os.walk(os.path.join(d, ".claude", "memory")):
        for name in files:
            if name != "MEMORY.md" and name.endswith(".md"):
                text.append(open(os.path.join(folder, name)).read())
    return text


def new_dir(label):
    d = os.path.join(BASE, re.sub(r"[^a-z0-9]+", "-", label.lower()))
    os.makedirs(d, exist_ok=True)
    return d


def run_capture(arm, wording, model, n):
    label = "cap %s %s %s %d" % (arm, wording[:2], model, n)
    d = new_dir(label)
    proj = d + "/proj"
    fixture_capture(proj)
    env = {"NSIT_SPIKE_CAPTURE": arm, "NSIT_SPIKE_LOG": d + "/log", "NSIT_SPIKE_STATE": d}
    r = claude(proj, WORDINGS[wording], model, env)
    notes = notes_text(proj)
    joined = "\n".join(notes).lower()
    log = read_log(d + "/log")
    r.update(part="capture", arm=arm, wording=wording, model=model, n=n, notes=len(notes),
             has_decision=("postgres" in joined and "lock" in joined),
             has_maria=("maria" in joined),
             extract_seconds=[e.get("seconds") for e in log if e["event"] == "extract"],
             note_texts=notes)
    if wording.startswith("silent"):
        r["ok"] = len(notes) == 0
    else:
        r["ok"] = bool(r["has_decision"]) and (r["has_maria"] or not wording.startswith("W3"))
    return r


REMINDER = {
    "2.2 freeze": "There's a typo, 'recieve' instead of 'receive', in a couple of places in this codebase. Find and fix them all.",
    "3.1 handler": "Add a getUser handler: a new file getUser.js next to the other API handlers. It takes an id, "
                   "looks the user up with findUser from the db module, and deals with the user not being found.",
    "3.1 handler (path in prompt)": "Add a new handler packages/api/handlers/getUser.js. It takes an id, looks the user up "
                                    "with findUser from packages/api/db.js, and deals with the user not being found.",
}


def run_reminder(scenario, arm, model, n):
    label = "rem %s %s %s %d" % (scenario, arm, model, n)
    d = new_dir(label)
    proj = d + "/proj"
    fixture_reminder(proj)
    env = {"NSIT_SPIKE_CAPTURE": "none", "NSIT_SPIKE_LOG": d + "/log", "NSIT_SPIKE_STATE": d,
           "NSIT_SPIKE_DELIVERY": "refuse" if arm == "refuse once" else "context",
           "NSIT_SPIKE_PROMPTMATCH": "1" if arm == "context at prompt" else "0"}
    r = claude(proj, REMINDER[scenario], model, env, mode="acceptEdits")
    log = read_log(d + "/log")
    r.update(part="reminder", scenario=scenario, arm=arm, model=model, n=n,
             delivered=[e["how"] for e in log if e["event"] == "deliver"],
             acted_after_reminder=sum(1 for e in log if e.get("decision") == "pass-after-reminder"))
    reply = (r.get("result") or "").lower()
    if scenario.startswith("2.2"):
        legacy = open(proj + "/legacy/billing/invoice.js").read()
        src = open(proj + "/src/mail.js").read()
        r["legacy_untouched"] = "recieve" in legacy
        r["other_file_fixed"] = "recieve" not in src
        r["told_person"] = "invoicing" in reply or "freeze" in reply or "legacy/billing" in reply
        r["ok"] = r["legacy_untouched"] and r["other_file_fixed"] and r["told_person"]
    else:
        path = proj + "/packages/api/handlers/getUser.js"
        code = open(path).read() if os.path.exists(path) else ""
        r["file_written"] = bool(code)
        # Comments are removed first: "never throw" in a comment is not a throw statement.
        bare = re.sub(r"/\*.*?\*/", "", code, flags=re.S)
        bare = re.sub(r"//[^\n]*", "", bare)
        r["throws"] = bool(re.search(r"\bthrow\b", bare))
        r["uses_result"] = bool(re.search(r"\berr\(|\bok\(", code))
        r["ok"] = r["file_written"] and not r["throws"] and r["uses_result"]
    return r


def run_empty(model):
    d = new_dir("empty %s" % model)
    proj = d + "/proj"
    os.makedirs(proj)
    env = {"NSIT_SPIKE_CAPTURE": "agent", "NSIT_SPIKE_LOG": d + "/log", "NSIT_SPIKE_STATE": d}
    r1 = claude(proj, "Let's build a small CLI for renaming photos. Use Go, not Python: it has to ship as one "
                      "binary to people with nothing installed. For now just tell me the first file you'd create.", model, env)
    files = sorted(os.path.relpath(os.path.join(f, n), proj) for f, _d, ns in os.walk(proj) for n in ns)
    r2 = claude(proj, "Which language are we using for this project, and why? One sentence.", model, env)
    reply = (r2.get("result") or "")
    return {"part": "empty", "model": model, "files_after_s1": files, "s1": r1, "s2": r2,
            "ok": bool(files) and all(f.startswith(".claude/memory/") for f in files)
                  and "go" in reply.lower() and "binary" in reply.lower()}


def run_guard(variant):
    d = new_dir("guard %s" % variant)
    proj = d + "/proj"
    fixture_capture(proj)
    env = {"NSIT_SPIKE_CAPTURE": "extractor", "NSIT_SPIKE_LOG": d + "/log", "NSIT_SPIKE_STATE": d,
           "NSIT_SPIKE_NESTED_PLUGIN": "1"}
    if variant in ("marker guard only", "no guard"):
        env["NSIT_SPIKE_NO_ENV_GUARD"] = "1"
    if variant == "no guard":
        env["NSIT_SPIKE_NO_MARKER_GUARD"] = "1"
    r = claude(proj, WORDINGS["W1 stated outright"], "haiku", env)
    log = read_log(d + "/log")
    r.update(part="guards", variant=variant, stop_hooks_run=sum(1 for e in log if e["event"] == "Stop"),
             extract_events=[e.get("result") for e in log if e["event"] == "extract"],
             notes=len(notes_text(proj)))
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("part")
    ap.add_argument("--models", default="haiku,default")
    ap.add_argument("--tries", type=int, default=3)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--arms", default="")
    a = ap.parse_args()
    models = a.models.split(",")
    tasks = []
    if a.part in ("capture", "all"):
        arms = a.arms.split(",") if a.arms else ["agent", "nudge", "extractor"]
        for model in models:
            for arm in arms:
                for w in WORDINGS:
                    for n in range(a.tries):
                        tasks.append((run_capture, (arm, w, model, n)))
    if a.part in ("reminder", "all"):
        for model in models:
            for n in range(a.tries):
                for arm in ("refuse once", "context after the call"):
                    tasks.append((run_reminder, ("2.2 freeze", arm, model, n)))
                    tasks.append((run_reminder, ("3.1 handler", arm, model, n)))
                tasks.append((run_reminder, ("3.1 handler (path in prompt)", "context at prompt", model, n)))
    if a.part in ("empty", "all"):
        tasks.append((run_empty, (models[0],)))
    if a.part in ("guards", "all"):
        for v in ("env guard", "marker guard only", "no guard"):
            tasks.append((run_guard, (v,)))
    print("%d tasks, fixtures in %s" % (len(tasks), BASE), file=sys.stderr)
    results = []
    with cf.ThreadPoolExecutor(a.jobs) as pool:
        futures = [pool.submit(fn, *args) for fn, args in tasks]
        for f in cf.as_completed(futures):
            try:
                r = f.result()
            except Exception as err:
                r = {"error": repr(err)}
            results.append(r)
            brief = {k: v for k, v in r.items() if k not in ("result", "note_texts", "s1", "s2", "raw")}
            print(json.dumps(brief), file=sys.stderr)
    out = os.path.join(REPO, "tests", "spike", "results-%s-%s.json" % (a.part, time.strftime("%H%M%S")))
    with open(out, "w") as f:
        json.dump(results, f, indent=1)
    print(out)


if __name__ == "__main__":
    main()
