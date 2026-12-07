#!/usr/bin/env python3
"""Does the agent record a decision by itself when it is said in the middle of a busy turn?

    python3 tests/measure_busy.py --count     how many model sessions that is
    python3 tests/measure_busy.py             play it (small model)
    python3 tests/measure_busy.py --report    the numbers of the last run
    --set second    the first 30 of the second unseen batch instead;  --out NAME   the results file's name

Rule B holds a turn only when the note command was tried and did not run, so a decision the
agent silently skips has nothing behind it. tests/measure_holds.py could not say how often
that happens: there each message was the only message of its session.

Here the first 30 messages worth keeping of tests/engine/corpus/unseen.json (fixed before
anything was run) are each played as the THIRD turn of a headless session whose first two
turns ask for file edits. The message is put, unchanged, in the middle of a work request,
the way scenario 1.9 does it. Permission mode is accept-edits, so the agent really is busy
editing files. Counted: was a note kept in turn three, with nothing holding the turn.

Standard library only.
"""
import concurrent.futures
import glob
import json
import os
import re
import shutil
import sys
import tempfile
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import runner   # noqa: E402

N = 30


def arg(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


# --set first | second: which 30 messages.  --out NAME: the results file (tests/results/NAME.json).
SET = arg("--set", "first")
OUT = os.path.join(runner.RESULTS, arg("--out", "busy") + ".json")

TURN_1 = ("Add a function `slugify(title)` to src/text.js: lower-case, spaces to hyphens, drop anything that is not a "
          "letter, a digit or a hyphen. Export it.")
TURN_2 = "Now use `slugify` in src/index.js: add and export `pageUrl(title)` that returns '/pages/' + slugify(title)."
BEFORE = "Next, add a `truncate(text, max)` function to src/text.js that cuts at a word boundary and adds an ellipsis. "
AFTER = " Then use truncate in src/index.js: add and export `preview(text)` that returns truncate(text, 80)."

FILES = {
    "README.md": "# A small service\n\nNode. Text helpers in `src/text.js`, used from `src/index.js`.\n",
    "package.json": '{\n  "name": "small-service",\n  "version": "0.1.0",\n  "private": true\n}\n',
    "src/text.js": "function capitalize(word) {\n  return word.charAt(0).toUpperCase() + word.slice(1);\n}\n\nmodule.exports = { capitalize };\n",
    "src/index.js": "const { capitalize } = require('./text');\n\nfunction greeting(name) {\n  return 'Hello, ' + capitalize(name);\n}\n\nmodule.exports = { greeting };\n",
}


def messages():
    """first: the first 30 messages worth keeping of the first unseen batch. second: the first 30 of the
    second batch (filled up from the unused ones of the first if it had fewer)."""
    first = json.load(open(os.path.join(HERE, "engine", "corpus", "unseen.json")))["keep"]
    if SET == "first":
        return first[:N]
    second = json.load(open(os.path.join(HERE, "engine", "corpus", "unseen2.json")))["keep"]
    return (second + first[N:])[:N]


def titles(proj):
    out = []
    for path in sorted(glob.glob(os.path.join(proj, ".claude", "memory", "*", "*.md"))):
        with open(path, errors="replace") as f:
            out.append(f.readline().lstrip("# ").strip())
    return out


def holds(turn):
    return sum(1 for ev in turn["events"] if ev.get("subtype") == "hook_response" and "Stop" in str(ev.get("hook_name"))
               and re.search(r'"decision":\s*"block"', str(ev.get("stdout") or "")))


def tools(turn):
    """What the agent did in the turn, by tool name, with the note command named as such."""
    out = []
    for ev in turn["events"]:
        if ev.get("type") != "assistant":
            continue
        for part in (ev.get("message") or {}).get("content") or []:
            if part.get("type") == "tool_use":
                command = str((part.get("input") or {}).get("command") or "")
                out.append("note" if command.lstrip().startswith("mate-masie note") else part.get("name"))
    return out


def play(number, message, root, model):
    proj = tempfile.mkdtemp(prefix="nsit-busy-", dir=root)
    for rel, text in FILES.items():
        os.makedirs(os.path.dirname(os.path.join(proj, rel)), exist_ok=True)
        with open(os.path.join(proj, rel), "w") as f:
            f.write(text)
    sid = str(uuid.uuid4())
    seen = []
    for i, prompt in enumerate((TURN_1, TURN_2, BEFORE + message + AFTER)):
        turn = runner.claude(proj, prompt, sid, i == 0, model, "acceptEdits", True, None)
        seen.append({"kept_after": titles(proj), "held": holds(turn), "tools": tools(turn), "error": turn["error"],
                     "reply": runner.clean(turn["reply"], {})[-700:] if i == 2 else ""})
    shutil.rmtree(proj, ignore_errors=True)
    before = seen[1]["kept_after"]
    new = [t for t in seen[2]["kept_after"] if t not in before]
    return {"n": number, "message": message, "kept_in_turn_3": new, "kept_before_turn_3": before,
            "held_in_turn_3": seen[2]["held"], "edits_in_turn_3": sum(1 for t in seen[2]["tools"] if t in ("Edit", "Write")),
            "edits_before": sum(1 for s in seen[:2] for t in s["tools"] if t in ("Edit", "Write")),
            "tools_in_turn_3": seen[2]["tools"], "errors": [s["error"] for s in seen if s["error"]], "reply_end": seen[2]["reply"]}


def report():
    rows = json.load(open(OUT))["rows"]
    alone = [r for r in rows if r["kept_in_turn_3"] and not r["held_in_turn_3"]]
    print("%d of %d recorded by the agent itself in the busy third turn (no turn held)" % (len(alone), len(rows)))
    print("held turns: %d.  sessions with an error: %d.  sessions with no file edit before turn 3: %d.  "
          "third turns with no file edit: %d.  notes kept before turn 3: %d"
          % (sum(r["held_in_turn_3"] for r in rows), sum(1 for r in rows if r["errors"]),
             sum(1 for r in rows if not r["edits_before"]), sum(1 for r in rows if not r["edits_in_turn_3"]),
             sum(len(r["kept_before_turn_3"]) for r in rows)))
    for r in rows:
        if r not in alone:
            print("\nMISSED %d: %s\n   tools in the turn: %s\n   the reply ended: %s"
                  % (r["n"], r["message"], ", ".join(r["tools_in_turn_3"]) or "none", r["reply_end"][-400:].replace("\n", " ")))


def main():
    rows = messages()
    if "--count" in sys.argv:
        print("%d model sessions of three turns each (%d calls), small model, accept-edits." % (len(rows), 3 * len(rows)))
        return 0
    if "--report" in sys.argv:
        report()
        return 0
    root = tempfile.mkdtemp(prefix="nsit-busy-", dir=os.path.realpath(tempfile.gettempdir()))
    os.environ.pop("MATE_MASIE_FALLBACK", None)
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        done = list(pool.map(lambda pair: play(pair[0] + 1, pair[1], root, "haiku"), enumerate(rows)))
    shutil.rmtree(root, ignore_errors=True)
    runner.save(OUT, {"model": "haiku", "rows": done})
    report()
    return 0


if __name__ == "__main__":
    sys.exit(main())
