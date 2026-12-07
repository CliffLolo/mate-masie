#!/usr/bin/env python3
"""The plugin as someone who installs it gets it, and its fallback under a login that exists
only as a token in the environment.

    python3 tests/installed.py            run it (Mac, no container)
    python3 tests/installed.py --count    how many model sessions that is

Your own Claude Code setup is not touched: everything happens under throwaway
CLAUDE_CONFIG_DIR folders. Such a folder is not logged in, so a login must be in the
environment (CLAUDE_CODE_OAUTH_TOKEN from `claude setup-token`, or an API key).
The value is never printed, and the runner refuses to store a result that holds it.

W     for the record: which login variables a hook process is given (names and lengths).
      Claude Code does not pass CLAUDE_CODE_OAUTH_TOKEN to hooks; this is why the plugin's
      fallback makes no model call of its own.
F     the fallback where it is the only way a decision gets kept, with --plugin-dir and the
      try-plugin flags, the way the final round runs it:
        F1  the project's settings refuse the note command: the turn is held once and the
            session's own model answers with the note
        F2  the project's settings refuse every shell command: the note is read from the reply
R.10  clone, validate, `plugin marketplace add`, `plugin install`, then scenarios 1.1 and
      E.2 played with the installed copy (no --plugin-dir), and F1 once more on that copy.

Standard library only.
"""
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import runner      # noqa: E402
import scenarios   # noqa: E402

DECISION = ("From now on we never deploy on Fridays: nobody is on call over the weekend. Nothing to do right now.")


def sh(args, cwd=None, env=None, timeout=180):
    done = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)
    return done.returncode, (done.stdout + done.stderr).strip()


def installed_copy(config):
    found = glob.glob(os.path.join(config, "plugins", "cache", "*", runner.plugin_name(), "*", "engine", "main.py"))
    return os.path.dirname(os.path.dirname(found[0])) if found else None


REFUSE_NOTE = {"permissions": {"deny": ["Bash(mate-masie *)", "Bash(mate-masie:*)", "Bash(MATE_MASIE_PROJECT=*)", "Bash(sh *)"]}}
REFUSE_SHELL = {"permissions": {"deny": ["Bash"]}}


def fallback_try(proj_root, label, session_no, settings):
    """One session in a project whose own settings stop the agent recording, so that only the
    fallback can keep the decision. Returns what was seen."""
    proj = tempfile.mkdtemp(prefix="nsit-fb-", dir=proj_root)
    os.makedirs(os.path.join(proj, ".claude"))
    with open(os.path.join(proj, ".claude", "settings.json"), "w") as f:
        json.dump(settings, f)
    started = time.time()
    turn = runner.claude(proj, DECISION, "%08d-0000-4000-8000-000000000000" % session_no, True, "haiku", "default", True, None)
    seconds = round(time.time() - started, 1)
    outs = [str(ev.get("stdout") or "").strip() for ev in turn["events"]
            if ev.get("subtype") == "hook_response" and "Stop" in str(ev.get("hook_name"))]
    held = sum(1 for o in outs if '"decision": "block"' in o)
    said = []
    for o in outs:
        try:
            row = json.loads(o)
            said.append(row.get("systemMessage") or row.get("reason") or "")
        except ValueError:
            if o:
                said.append(o)
    memory = os.path.join(proj, ".claude", "memory")
    notes = [open(p_, errors="replace").read() for p_ in glob.glob(os.path.join(memory, "*", "*.md"))]
    kept = any("friday" in n.lower() for n in notes)
    seen = {"case": label, "held": held, "stop_hooks": len(outs), "seconds": seconds, "kept": kept,
            "said": runner.clean(" | ".join(x for x in said if x), {})[:600] or "nothing", "error": turn["error"],
            "reply": runner.clean(turn["reply"], {})[:500]}
    print("     %s" % label)
    print("       the Stop hook said:  %s" % seen["said"])
    print("       decision kept:       %s   (turn held %d time%s, Stop hook ran %d times, %.1f s)"
          % ("YES" if kept else "NO", held, "" if held == 1 else "s", len(outs), seconds))
    return seen


def main():
    if "--count" in sys.argv:
        print("8 model sessions on the small model: one to see what a hook is given, F1 and F2 with --plugin-dir, "
              "1.1 and E.2 with the installed copy (two sessions each), and F1 on the installed copy. No nested calls.")
        return 0
    if not runner.account_values():
        print("No login in the environment (CLAUDE_CODE_OAUTH_TOKEN or ANTHROPIC_API_KEY). A throwaway config folder is not "
              "logged in, so nothing can be played. Stopping.")
        return 2
    report = {"when": time.strftime("%Y-%m-%d %H:%M %Z"), "steps": []}

    def step(name, ok, detail=""):
        report["steps"].append({"step": name, "ok": bool(ok), "detail": runner.clean(detail, {})[:600]})
        print("%-4s %s%s" % ("ok" if ok else "FAIL", name, ("   " + runner.clean(detail, {})[:200].replace("\n", " ")) if detail else ""))
        return ok

    root = tempfile.mkdtemp(prefix="nsit-inst-", dir=os.path.realpath(tempfile.gettempdir()))
    clone, config = os.path.join(root, "fresh"), os.path.join(root, "config")
    os.makedirs(config)

    # ---- The way try-plugin and the final round run it: --plugin-dir and the project's own settings,
    #      and here a login that exists ONLY in the environment (a config folder of its own, with no
    #      keychain login and nothing installed).
    config_p = os.path.join(root, "config-plugin-dir")
    os.makedirs(config_p)
    os.environ["CLAUDE_CONFIG_DIR"] = config_p
    os.environ.pop("NSIT_INSTALLED", None)
    # ---- W: for the record, what a hook process is given
    print("== for the record: which login variables a hook process is given (names and lengths only)")
    probe_out = os.path.join(root, "probe.jsonl")
    probe_proj = tempfile.mkdtemp(prefix="nsit-probe-", dir=root)
    penv = dict(os.environ, PROBE_OUT=probe_out, PROBE_PLAIN="hello12345")
    sh(["claude", "--setting-sources", "project,local", "--plugin-dir", os.path.join(HERE, "probe-env"),
        "-p", "Say hi in two words.", "--model", "haiku"], cwd=probe_proj, env=penv)
    seen_by_hook = {}
    try:
        with open(probe_out) as f:
            for line in f:
                row = json.loads(line)
                seen_by_hook[row["event"]] = row["seen"]
    except OSError:
        pass
    for event, seen_vars in seen_by_hook.items():
        print("     a %s hook sees: %s" % (event, ", ".join(
            "%s %s" % (n, "yes (%d characters)" % v if v is not None else "NO") for n, v in seen_vars.items())))
    report["hook_sees"] = seen_by_hook
    token_names = [n for n in runner.ACCOUNT_VARS if os.environ.get(n)]
    withheld = [n for n in token_names if seen_by_hook and all(v.get(n) is None for v in seen_by_hook.values())]
    if withheld:
        print("     %s is in this shell and is not given to hooks: a `claude` started by a hook would have no login here."
              % " and ".join(withheld))
        print("     The plugin's fallback starts none: it asks the session's own model for one more turn.")
    print("== the fallback with --plugin-dir, logged in by the token alone")
    report["fallback"] = []
    for number, (label, settings) in enumerate((
            ("F1  --plugin-dir, the project refuses the note command (the turn is held once)", REFUSE_NOTE),
            ("F2  --plugin-dir, the project refuses every shell command (the note is read from the reply)", REFUSE_SHELL))):
        seen = fallback_try(root, label, 80 + number, settings)
        report["fallback"].append(seen)
        step(label.split("  ")[0] + ": the decision is kept under a token-only login, and the turn is held at most once",
             seen["kept"] and seen["held"] <= 1 and not seen["error"], "the hook said: " + seen["said"])
    print("== the installed copy")
    env = dict(os.environ, CLAUDE_CONFIG_DIR=config)
    env.pop("CLAUDE_CODE_PLUGIN_DIRS", None)

    code, out = sh(["git", "clone", "-q", runner.REPO, clone])
    step("fresh clone of this repo", code == 0, out)
    code, out = sh(["claude", "plugin", "validate", os.path.join(clone, "solution")], env=env)
    step("claude plugin validate", code == 0, out.splitlines()[-1] if out else "")
    code, out = sh(["claude", "plugin", "marketplace", "add", clone], env=env)
    step("claude plugin marketplace add <clone>", code == 0, out.splitlines()[-1] if out else "")
    code, out = sh(["claude", "plugin", "install", runner.plugin_name(), "--scope", "user"], env=env, cwd=root)
    step("claude plugin install mate-masie", code == 0, out.splitlines()[-1] if out else "")
    copy = installed_copy(config)
    if not step("the installed copy is in the config folder's plugin cache", bool(copy)):
        runner.save(os.path.join(runner.RESULTS, "installed.json"), report)
        return 1

    # From here on every session is plain `claude` in the throwaway config: no --plugin-dir.
    os.environ["CLAUDE_CONFIG_DIR"] = config
    os.environ["NSIT_INSTALLED"] = "1"

    # ---- R.10: two scenarios with the installed copy
    pool = {sc["id"]: sc for sc in scenarios.SCENARIOS}
    for sid in ("1.1", "E.2"):
        r = runner.play(pool[sid], "default", "haiku", True, None, False)
        loaded = any("mate-masie" in json.dumps(e) for e in (r.get("evidence") or {}).get("sessions", [])) or r["passed"]
        step("R.10 scenario %s with the installed copy" % sid, r["passed"],
             "; ".join(label for label, ok in r["checks"] if not ok) + ("" if loaded else " (no sign the plugin ran)"))
        report.setdefault("scenarios", []).append({k: r[k] for k in ("id", "passed", "checks", "replies", "seconds")})

    # ---- the fallback once more, on the installed copy
    print("== the fallback on the installed copy")
    seen = fallback_try(root, "F1 on the installed copy: the project refuses the note command", 90, REFUSE_NOTE)
    report["fallback"].append(seen)
    step("F1 installed: the decision is kept, and the turn is held at most once",
         seen["kept"] and seen["held"] <= 1 and not seen["error"], "the hook said: " + seen["said"])
    shutil.rmtree(root, ignore_errors=True)
    runner.save(os.path.join(runner.RESULTS, "installed.json"), report)
    print("== done: the token is no longer needed and can be revoked now")
    return 0 if all(s["ok"] for s in report["steps"]) else 1


if __name__ == "__main__":
    sys.exit(main())
