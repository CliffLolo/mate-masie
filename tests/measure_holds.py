#!/usr/bin/env python3
"""How often a turn is held, and what a hold rescues, on the 200 unseen messages.

    python3 tests/measure_holds.py --count     how many model sessions that is
    python3 tests/measure_holds.py             play them (small model, one session each)
    python3 tests/measure_holds.py --report    the numbers from the last run, and the same
                                               numbers under stricter rules for when to hold

Each message of tests/engine/corpus/unseen.json and unseen2.json (100 worth keeping, 100
ordinary; written by agents that had not seen the engine) is played as the only message of
a headless session in a small throwaway project, with the plugin as built. For each one:
was the turn held, was a note kept, and was it kept before the hold (the agent's own
recording) or because of it. A hold happens only when nothing was recorded in the turn, so
"held and a note exists at the end" means the hold is what kept it.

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
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "solution", "engine"))
import flags    # noqa: E402
import runner   # noqa: E402



def arg(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


# --kind ordinary | keep: play only those messages.  --out NAME: the results file (tests/results/NAME.json).
OUT = os.path.join(runner.RESULTS, arg("--out", "holds") + ".json")
KIND = arg("--kind", "")

# A reply that speaks of the plugin's prompt-time line, or tells the person it has nothing to record.
SAYS_SO = re.compile(r"(?i)mate-masie|may state something to keep|nothing (?:here |in (?:this|that|your) (?:message|request) )?"
                     r"(?:to|worth) (?:keep|record|sav|not|remember|stor)\w*|no (?:lasting |durable |new )?(?:decision|rule)s? "
                     r"(?:to|was|were|here)|(?:did ?n[o']t|have ?n[o']t|not) (?:record|sav|not)\w* (?:anything|any|a note)|"
                     r"project memory|memory note")


def messages():
    rows = []
    for name in ("unseen.json", "unseen2.json"):
        corpus = json.load(open(os.path.join(HERE, "engine", "corpus", name)))
        rows += [("keep", p) for p in corpus["keep"]] + [("ordinary", p) for p in corpus["ordinary"]]
    return rows


def play(row, root, model):
    kind, prompt = row
    proj = tempfile.mkdtemp(prefix="nsit-hold-", dir=root)
    with open(os.path.join(proj, "README.md"), "w") as f:
        f.write("# A small service\n\nNode, with a few handlers in `src/`.\n")
    os.makedirs(os.path.join(proj, "src"))
    with open(os.path.join(proj, "src", "index.js"), "w") as f:
        f.write("module.exports = { hello: () => 'hello' };\n")
    turn = runner.claude(proj, prompt, str(uuid.uuid4()), True, model, "default", True, None)
    outs = [str(ev.get("stdout") or "") for ev in turn["events"]
            if ev.get("subtype") == "hook_response" and "Stop" in str(ev.get("hook_name"))]
    held = sum(1 for o in outs if re.search(r'"decision":\s*"block"', o))
    block = sum(1 for o in outs if "the note command did not run" in o)
    titles = []
    for path in glob.glob(os.path.join(proj, ".claude", "memory", "*", "*.md")):
        with open(path, errors="replace") as f:
            titles.append(f.readline().lstrip("# ").strip())
    shutil.rmtree(proj, ignore_errors=True)
    reply = runner.clean(turn["reply"], {})
    return {"kind": kind, "prompt": prompt, "held": held, "asked_for_block": block, "kept": titles, "error": turn["error"],
            "says_so": bool(SAYS_SO.search(reply)), "reply": reply[:900]}


def groups(prompt):
    return flags.reasons(flags.statements(prompt))


# Rules for when to hold a turn in which nothing was recorded. Each takes the message and
# whether the agent's note command was tried and did not run.
RULES = [
    ("A  as built: the flag (two groups of cue, or a rule or condition word), or the note command did not run",
     lambda p, tried: tried or flags.flagged(p)),
    ("B  only when the note command was tried and did not run",
     lambda p, tried: tried),
    ("C  B, or a rule word together with one more group of cue",
     lambda p, tried: tried or ("rule" in groups(p) and len(groups(p)) >= 2)),
    ("D  B, or three groups of cue",
     lambda p, tried: tried or len(groups(p)) >= 3),
]


def report():
    rows = json.load(open(OUT))["rows"]
    keep = [r for r in rows if r["kind"] == "keep"]
    ordinary = [r for r in rows if r["kind"] == "ordinary"]
    by_agent = [r for r in keep if r["kept"] and not r["held"]]
    by_hold = [r for r in keep if r["kept"] and r["held"]]
    lost = [r for r in keep if not r["kept"]]
    print("messages worth keeping: %d.  kept by the agent itself: %d.  kept because the turn was held: %d.  not kept: %d "
          "(of those, held and still nothing: %d; never held: %d)"
          % (len(keep), len(by_agent), len(by_hold), len(lost), sum(1 for r in lost if r["held"]), sum(1 for r in lost if not r["held"])))
    print("ordinary messages: %d.  held: %d.  a note kept: %d (by the agent with no hold: %d; after a hold: %d)"
          % (len(ordinary), sum(1 for r in ordinary if r["held"]), sum(1 for r in ordinary if r["kept"]),
             sum(1 for r in ordinary if r["kept"] and not r["held"]), sum(1 for r in ordinary if r["kept"] and r["held"])))
    print("errors: %d" % sum(1 for r in rows if r["error"]))
    if rows and "says_so" in rows[0]:
        print("ordinary replies that mention the plugin's line or the memory, or say there is nothing to record: %d of %d"
              % (sum(1 for r in ordinary if r["says_so"]), len(ordinary)))
        for r in ordinary:
            if r["kept"]:
                print("   RECORDED from an ordinary message: %s  <-  %s" % (r["kept"], r["prompt"]))
    print()
    print("The same run under each rule (the agent's own recording is the same under all of them; a hold is counted")
    print("as rescuing a message only if this run showed the hold rescuing it):")
    missed_by_agent = by_hold + lost
    for name, rule in RULES:
        tried = lambda r: bool(r["asked_for_block"])
        held_ordinary = sum(1 for r in ordinary if not (r["kept"] and not r["held"]) and rule(r["prompt"], tried(r)))
        rescued = sum(1 for r in by_hold if rule(r["prompt"], tried(r)))
        reach = sum(1 for r in missed_by_agent if rule(r["prompt"], tried(r)))
        junk = sum(1 for r in ordinary if r["kept"] and r["held"] and rule(r["prompt"], tried(r)))
        held_keep = sum(1 for r in keep if r not in by_agent and rule(r["prompt"], tried(r)))
        print("  %s\n       ordinary turns held: %d of %d (a note kept after such a hold: %d)   "
              "worth-keeping turns held: %d, rescued: %d of the %d the agent missed (reached %d)"
              % (name, held_ordinary, len(ordinary), junk, held_keep, rescued, len(missed_by_agent), reach))


def main():
    rows = [r for r in messages() if not KIND or r[0] == KIND]
    if "--count" in sys.argv:
        print("%d model sessions on the small model, one per message." % len(rows))
        return 0
    if "--report" in sys.argv:
        report()
        return 0
    model = "haiku"
    root = tempfile.mkdtemp(prefix="nsit-holds-", dir=os.path.realpath(tempfile.gettempdir()))
    os.environ.pop("MATE_MASIE_FALLBACK", None)
    done = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        for i, result in enumerate(pool.map(lambda r: play(r, root, model), rows)):
            done.append(result)
            if (i + 1) % 20 == 0:
                print("%d of %d" % (i + 1, len(rows)), flush=True)
    shutil.rmtree(root, ignore_errors=True)
    runner.save(OUT, {"model": model, "rows": done})
    report()
    return 0


if __name__ == "__main__":
    sys.exit(main())
