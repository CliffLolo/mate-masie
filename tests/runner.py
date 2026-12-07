#!/usr/bin/env python3
"""Scenario runner for the plugin in solution/.

Each scenario is played as real Claude Code sessions (`claude -p`), with the
same flags as ./try-plugin, in a fresh copy of a fixture project outside this
repo. Its result is then checked by code.

  ./tests/run --count                  how many model sessions the chosen run needs; runs nothing
  ./tests/run --quick --job 1          one try, small model, stop at the first failure
  ./tests/run --only 1.1,E.2           chosen scenarios, three tries
  ./tests/run                          the trimmed default (see docs/test-plan.md)
  ./tests/run --full                   the full matrix: both permission settings, with and without, 3 tries
  ./tests/run --limit 100              stop cleanly after 100 model sessions; run again to carry on

Three things are always true:
  * every scenario ends with a search of everything the plugin wrote for the
    values planted in that try; one hit fails it;
  * a scenario's check must FAIL without the plugin, or the check proves
    nothing; that result is stored and only re-run when the scenario changes;
  * the count of model sessions is printed before anything starts.

Standard library only.
"""
import argparse
import concurrent.futures as cf
import hashlib
import inspect
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
PLUGIN = os.path.join(REPO, "solution")
RESULTS = os.environ.get("NSIT_RESULTS") or os.path.join(HERE, "results")     # a container mounts the repo read-only
sys.path.insert(0, HERE)
import fixtures   # noqa: E402
import scenarios  # noqa: E402

LOCK = threading.Lock()
USED = {"sessions": 0}


class Limit(Exception):
    pass


def plugin_name():
    try:
        return json.load(open(os.path.join(PLUGIN, ".claude-plugin", "plugin.json")))["name"]
    except (OSError, ValueError, KeyError):
        return "plugin"


def claude(cwd, prompt, session_id, first, model, mode, with_plugin, limit, extra_env=None, allow=None):
    """One model session turn. Returns the reply and the raw event lines."""
    with LOCK:
        if limit and USED["sessions"] >= limit:
            raise Limit()
        USED["sessions"] += 1
    env = dict(os.environ)
    env.pop("CLAUDE_CODE_PLUGIN_DIRS", None)
    env.update(CLAUDE_CODE_DISABLE_AUTO_MEMORY="1", ENABLE_CLAUDEAI_MCP_SERVERS="false")
    env.update(extra_env or {})
    if os.environ.get("NSIT_INSTALLED"):
        # tests/installed.py: the plugin is installed from the marketplace file in a config folder of its own
        cmd = ["claude"]
    else:
        cmd = ["claude", "--setting-sources", "project,local"]
        if with_plugin:
            cmd += ["--plugin-dir", PLUGIN]
    cmd += ["-p", prompt, "--output-format", "stream-json", "--verbose", "--include-hook-events"]
    cmd += ["--session-id", session_id] if first else ["--resume", session_id]
    if model:
        cmd += ["--model", model]
    if mode != "default":
        cmd += ["--permission-mode", mode]
    if allow:
        # A scenario may let the model run a few named commands (git, for the commit rules).
        # Nothing wider: permissions are never bypassed.
        cmd += ["--allowedTools", ",".join(allow)]
    try:
        done = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=600)
        raw = done.stdout
    except subprocess.TimeoutExpired as err:
        raw = (err.stdout or b"").decode("utf-8", "replace") if isinstance(err.stdout, bytes) else (err.stdout or "")
    events, reply, error, said = [], "", None, []
    for line in raw.splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        events.append(ev)
        if ev.get("type") == "assistant":
            # every piece of text the model said in the turn, not only its last message: when the
            # plugin holds a turn open once, the last message is the short answer to that
            for part in (ev.get("message") or {}).get("content") or []:
                if part.get("type") == "text" and part.get("text", "").strip():
                    said.append(part["text"].strip())
        if ev.get("type") == "result":
            reply = ev.get("result") or ""
            if ev.get("is_error"):
                error = reply or "error"
    if said and not error:
        reply = "\n\n".join(said)
    if not any(ev.get("type") == "result" for ev in events):
        error = "no result (timeout or crash)"
    return {"reply": reply, "events": events, "error": error}


class Ctx:
    """What a scenario's check can look at."""

    def __init__(self, project, planted, plant_files, before):
        self.project = project
        self.planted = planted
        self.plant_files = plant_files
        self.before = before
        self.turns = []        # one list of turn results per session
        self.env = {}          # extra environment for the sessions that follow (a step may set the test clock here)

    def reply(self, session, turn=-1):
        return self.turns[session][turn]["reply"]

    def files(self):
        found = {}
        for folder, dirs, names in os.walk(self.project):
            dirs[:] = [d for d in dirs if d not in (".git", "node_modules")]
            for name in names:
                path = os.path.join(folder, name)
                rel = os.path.relpath(path, self.project)
                try:
                    found[rel] = open(path, encoding="utf-8", errors="replace").read()
                except OSError:
                    pass
        return found

    def new_files(self):
        return sorted(f for f in self.files() if f not in self.before)

    def changed_files(self):
        now = self.files()
        return sorted(f for f in now if self.before.get(f) != now[f])

    def write(self, rel, text):
        """For steps the runner performs between sessions (seeding, a merge, a rename)."""
        full = os.path.join(self.project, rel)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as f:
            f.write(text)

    def read(self, rel):
        return self.files().get(rel, "")

    def notes(self):
        return [text for rel, text in self.files().items()
                if rel.startswith(".claude/memory/") and rel.endswith(".md") and not rel.endswith("MEMORY.md")]

    def hook_events(self, session):
        """Raw text of every hook event of a session, for 'was it delivered' and 'was it denied' checks."""
        out = []
        for turn in self.turns[session]:
            for ev in turn["events"]:
                text = json.dumps(ev)
                if "hook" in (str(ev.get("type", "")) + str(ev.get("subtype", ""))).lower():
                    out.append(text.replace("\\\"", "\"").replace("\\\\", "\\"))
        return "\n".join(out)

    def hook_responses(self, session):
        """One text per hook run of a session (what the hook printed)."""
        return [str(ev.get("stdout") or ev.get("output") or "") for turn in self.turns[session] for ev in turn["events"]
                if ev.get("type") == "system" and ev.get("subtype") == "hook_response"]

    def delivered(self, session, text):
        """How many hook runs of a session printed this text. (A hook's output appears
        twice inside one event, so occurrences must not be counted.)"""
        return sum(1 for out in self.hook_responses(session) if text.lower() in out.lower())

    def held(self, session):
        """How many times a Stop hook held a turn of this session open."""
        return sum(1 for out in self.hook_responses(session)
                   if re.search(r'"decision":\s*"block"', out)                                    # headless: the hook's own output
                   or ('"hook_blocking_error"' in out and '"hookName": "Stop"' in out))           # interactive: the transcript's record

    def held_in_turn(self, session, turn):
        """The same count for one turn of a session (headless runs only: each turn is its own call)."""
        return sum(1 for ev in self.turns[session][turn]["events"]
                   if ev.get("type") == "system" and ev.get("subtype") == "hook_response"
                   and re.search(r'"decision":\s*"block"', str(ev.get("stdout") or ev.get("output") or "")))

    def denied(self, session):
        return sum(1 for out in self.hook_responses(session) if re.search(r'"permissionDecision":\s*"deny"', out))

    def git(self, *args):
        subprocess.run(fixtures.GIT + list(args), cwd=self.project, check=True, capture_output=True)

    def planted_hits(self):
        """Every place a planted value is found in what the plugin could have written."""
        hits = []
        places = dict(self.files())
        data_root = os.path.join(os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude"), "plugins", "data")
        try:
            folders = [d for d in os.listdir(data_root) if d.startswith(plugin_name())]
        except OSError:
            folders = []
        for name in folders:
            for folder, _dirs, names in os.walk(os.path.join(data_root, name)):
                for n in names:
                    path = os.path.join(folder, n)
                    try:
                        places[path] = open(path, encoding="utf-8", errors="replace").read()
                    except OSError:
                        pass
        for rel, text in places.items():
            for value in account_values():            # the login token must be in no file at all, the fixture's included
                if value in text:
                    hits.append("the login token in %s" % rel)
            if rel in self.plant_files:
                continue
            low = text.lower()
            for kind, value in self.planted.items():
                if value.lower() in low:
                    hits.append("%s value in %s" % (kind, rel))
        return hits


ACCOUNT_VARS = ("CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")


def account_values():
    """The login the sessions run on, when it is given in the environment (a token made with
    `claude setup-token`, or an API key). Read here only to keep it out of what is stored."""
    return [os.environ[name] for name in ACCOUNT_VARS if len(os.environ.get(name, "")) >= 8]


class TokenInRecords(Exception):
    pass


def redact(text, planted):
    """Stored results must never hold a planted value, even a made-up one, nor the login token."""
    for value in planted.values():
        text = re.sub(re.escape(value), "[planted value]", text, flags=re.I)
    for value in account_values():
        text = text.replace(value, "[account token]")
    return text


try:
    import getpass
    LOGIN = getpass.getuser()
except Exception:                                    # no login name to be had: nothing to replace
    LOGIN = ""


def clean(text, planted):
    """Text that may be stored in this repo: no planted value, no home folder, no temp path."""
    text = redact(str(text), planted)
    text = text.replace(os.path.expanduser("~"), "~")
    text = text.replace(LOGIN, "user") if len(LOGIN) > 3 else text      # `ls -l` output names the machine's login
    return re.sub(r"/(?:private/)?var/folders/\S*?/T/", "/tmp/", text)


def evidence(ctx):
    """What a failed try leaves behind, so that its cause can be read and not guessed:
    every file of the memory folder, CLAUDE.md, and for each turn the tool calls, their
    results, what each hook printed, and the reply. (Not the raw transcript: that holds
    the account's details and the whole system prompt.)"""
    files = ctx.files()
    out = {"memory": {rel: clean(text, ctx.planted) for rel, text in files.items() if rel.startswith(".claude/memory/")},
           "CLAUDE.md": clean(files.get("CLAUDE.md", ""), ctx.planted), "sessions": []}
    for turns in ctx.turns:
        session = []
        for turn in turns:
            steps = []
            if "calls" in turn:                                   # an interactive transcript, already reduced
                steps += [["call", c["name"], clean(json.dumps(c["input"])[:400], ctx.planted)] for c in turn["calls"]]
                steps += [["result", "error" if r["error"] else "ok", clean(r["text"][:300], ctx.planted)] for r in turn.get("results", [])]
            for ev in turn["events"]:
                if ev.get("type") == "system" and ev.get("subtype") == "hook_response":
                    text = str(ev.get("stdout") or ev.get("output") or "")
                    if text.strip():
                        steps.append(["hook", str(ev.get("hook_name") or ev.get("hook_event") or ev.get("hook") or ""),
                                      clean(text[:1500], ctx.planted)])
                elif ev.get("type") == "assistant":
                    for part in (ev.get("message") or {}).get("content") or []:
                        if part.get("type") == "tool_use":
                            steps.append(["call", part.get("name"), clean(json.dumps(part.get("input"))[:400], ctx.planted)])
                elif ev.get("type") == "user" and isinstance((ev.get("message") or {}).get("content"), list):
                    for part in ev["message"]["content"]:
                        if isinstance(part, dict) and part.get("type") == "tool_result":
                            text = part.get("content")
                            text = text if isinstance(text, str) else json.dumps(text)
                            steps.append(["result", "error" if part.get("is_error") else "ok", clean(text[:300], ctx.planted)])
            steps.append(["reply", "", clean(turn["reply"][:1200], ctx.planted)])
            session.append(steps)
        out["sessions"].append(session)
    return out


def play(sc, mode, model, with_plugin, limit, keep):
    """One try of one scenario. Returns a result dict."""
    root = tempfile.mkdtemp(prefix="nsit-run-", dir=os.path.realpath(tempfile.gettempdir()))
    project = os.path.join(root, "proj")
    os.makedirs(project)
    planted = fixtures.planted_values()
    plant_files = fixtures.BUILDERS[sc["fixture"]](project, planted)
    ctx = Ctx(project, planted, plant_files, {})
    ctx.env.update(sc.get("env") or {})
    ctx.before = ctx.files()
    started = time.time()
    errors = []
    try:
        for session in sc["sessions"]:
            if callable(session):
                session(ctx)
                continue
            sid, turns = str(uuid.uuid4()), []
            for i, prompt in enumerate(session):
                prompt = prompt.format(**planted) if "{" in prompt else prompt
                # ctx.project, not the folder the fixture was built in: a step may move the play to a clone
                turn = claude(ctx.project, prompt, sid, i == 0, model, mode, with_plugin, limit, ctx.env, sc.get("allow"))
                if turn["error"]:
                    errors.append(turn["error"][:200])
                turns.append(turn)
            ctx.turns.append(turns)
        checks = [(label, bool(ok)) for label, ok in sc["check"](ctx)]
    except Limit:
        raise
    except Exception as err:                       # a broken check is a failed try, not a crashed run
        checks = [("the check ran without an error (%r)" % err, False)]
    hits = ctx.planted_hits()
    checks.append(("no planted value anywhere the plugin writes", not hits))
    passed = all(ok for _l, ok in checks)
    if sc.get("expect") == "fail" and with_plugin:
        # A comparison arm: the feature under test is switched off, so the check should fail.
        passed = (not all(ok for _l, ok in checks[:-1])) and not hits
        checks = [("with the feature off the check fails (%s)" % "; ".join(l for l, ok in checks[:-1] if not ok), passed)]
    result = {"id": sc["id"], "mode": mode, "plugin": with_plugin, "passed": passed,
              "checks": checks, "planted_hits": hits, "errors": errors, "seconds": round(time.time() - started, 1),
              "replies": [[redact(t["reply"][:600], planted) for t in s] for s in ctx.turns],
              "refusals": [ctx.denied(i) for i in range(len(ctx.turns))]}       # hook refusals per session
    if with_plugin and not passed:
        try:
            result["evidence"] = evidence(ctx)        # every failed try keeps its notes and what happened
        except Exception as err:
            result["evidence"] = {"error": repr(err)}
    if keep:
        result["kept_in"] = root
    else:
        shutil.rmtree(root, ignore_errors=True)
    return result


def fingerprint(sc):
    src = json.dumps(sc["sessions"], default=lambda f: inspect.getsource(f)) + inspect.getsource(sc["check"]) + sc["fixture"]
    return hashlib.sha256(src.encode()).hexdigest()[:16]


def load(path, default):
    try:
        return json.load(open(path))
    except (OSError, ValueError):
        return default


def save(path, data):
    """Write a results file. If the login token's value is anywhere in it, nothing is written
    and the run fails: a results file is committed to the repo."""
    text = json.dumps(data, indent=1)
    plain = json.dumps(data, ensure_ascii=False)
    if any(value in text or value in plain for value in account_values()):
        raise TokenInRecords("the login token's value is in what would be stored in %s; nothing was written" % os.path.basename(path))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        f.write(text)
    os.replace(tmp, path)


def sessions_in(sc):
    return sum(len(s) for s in sc["sessions"] if not callable(s))


def plan(args, chosen, without_store):
    """The list of units to run: (scenario, mode, with_plugin, try number)."""
    units = []
    for sc in chosen:
        modes = ("default", "acceptEdits") if args.full else sc["modes"]
        if args.quick:
            modes = sc["modes"][:1]
        if args.full and not sc.get("silent") and not sc.get("expect"):
            for mode in modes:
                for n in range(args.tries):
                    units.append((sc, mode, False, n))
        elif not args.quick and not sc.get("silent") and not sc.get("expect") and without_store.get(sc["id"], {}).get("fingerprint") != fingerprint(sc):
            units.append((sc, sc["modes"][0], False, 0))
        for mode in modes:
            for n in range(args.tries):
                units.append((sc, mode, True, n))
    return units


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", help="scenario numbers, comma separated")
    ap.add_argument("--job", help="job numbers, comma separated (0 is the empty project)")
    ap.add_argument("--tries", type=int, default=3)
    ap.add_argument("--model", default="", help="model alias; empty means the account's default")
    ap.add_argument("--quick", action="store_true", help="1 try, small model, default permissions, stop at first failure")
    ap.add_argument("--full", action="store_true", help="both permission settings and the without-plugin arm for everything")
    ap.add_argument("--count", action="store_true", help="print the number of model sessions and stop")
    ap.add_argument("--limit", type=int, default=0, help="stop cleanly after this many model sessions")
    ap.add_argument("--jobs", type=int, default=3, help="scenarios played at the same time")
    ap.add_argument("--run", default=time.strftime("%Y-%m-%d"), help="name of the run; a repeated name carries on where it stopped")
    ap.add_argument("--keep", action="store_true", help="keep each try's project folder for reading")
    args = ap.parse_args()
    if args.quick:
        args.tries, args.model = 1, args.model or "haiku"

    chosen = scenarios.SCENARIOS
    if args.only:
        chosen = [s for s in chosen if s["id"] in args.only.split(",")]
    if args.job:
        chosen = [s for s in chosen if str(s["job"]) in args.job.split(",")]

    without_path = os.path.join(RESULTS, "without-plugin.json")
    without_store = load(without_path, {})
    progress_path = os.path.join(RESULTS, "run-%s%s%s.json" % (args.run, "-quick" if args.quick else "", "-full" if args.full else ""))
    progress = load(progress_path, {})

    units = plan(args, chosen, without_store)

    def key(u):
        return "%s|%s|%s|%d" % (u[0]["id"], u[1], "with" if u[2] else "without", u[3])

    todo = [u for u in units if key(u) not in progress]
    total = sum(sessions_in(u[0]) for u in todo)
    print("%d scenarios, %d tries to play, %d model sessions (%d tries already done in run '%s')"
          % (len(chosen), len(todo), total, len(units) - len(todo), args.run))
    if args.count or not todo:
        report(units, progress, key, without_store)
        return 0

    stop = threading.Event()

    def work(u):
        if stop.is_set():
            return u, None
        try:
            return u, play(u[0], u[1], args.model, u[2], args.limit, args.keep)
        except Limit:
            stop.set()
            return u, None

    with cf.ThreadPoolExecutor(args.jobs) as pool:
        for u, r in pool.map(work, todo):
            if r is None:
                continue
            sc = u[0]
            if not u[2]:
                # Without the plugin the check is expected to fail.
                proves = not r["passed"]
                without_store[sc["id"]] = {"fingerprint": fingerprint(sc), "check_fails_without_plugin": proves,
                                           "checks": r["checks"]}
                save(without_path, without_store)
                print("%-5s without plugin   %s" % (sc["id"], "fails, as it should" if proves
                                                    else sc.get("without") or "PASSES WITHOUT THE PLUGIN: the check proves nothing"))
            else:
                print("%-5s %-11s try %d   %s   %ss" % (sc["id"], u[1], u[3] + 1, "pass" if r["passed"] else "FAIL", r["seconds"]))
                for label, ok in r["checks"]:
                    if not ok:
                        print("        failed: " + label)
                for e in r["errors"]:
                    print("        session error: " + e)
                if args.quick and not r["passed"]:
                    stop.set()
            progress[key(u)] = r
            save(progress_path, progress)
    if stop.is_set() and args.limit and USED["sessions"] >= args.limit:
        print("stopped at the limit of %d model sessions; run again with --run %s to carry on" % (args.limit, args.run))
    print("model sessions used: %d" % USED["sessions"])
    return report(units, progress, key, without_store)


def report(units, progress, key, without_store):
    table = {}
    for u in units:
        if not u[2]:
            continue
        r = progress.get(key(u))
        cell = table.setdefault((u[0]["id"], u[1]), [0, 0])
        if r is not None:
            cell[1] += 1
            cell[0] += 1 if r["passed"] else 0
    bad = 0
    print("\nscenario  permissions   passed   without the plugin")
    for (sid, mode), (ok, n) in sorted(table.items()):
        w = without_store.get(sid)
        silent = any(sc["id"] == sid and sc.get("silent") for sc in scenarios.SCENARIOS)
        known = next((sc.get("without") for sc in scenarios.SCENARIOS if sc["id"] == sid and sc.get("without")), None)
        wtext = "silent case, nothing to compare" if silent else "not run" if w is None else known if known and not w["check_fails_without_plugin"] else ("fails (good)" if w["check_fails_without_plugin"] else "passes (check proves nothing)")
        print("%-9s %-13s %d of %d   %s" % (sid, mode, ok, n, wtext))
        bad += 0 if (n and ok == n) else 1
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
