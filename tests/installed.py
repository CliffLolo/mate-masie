#!/usr/bin/env python3
"""The plugin as someone who installs it gets it: from a fresh clone, through the
marketplace file, in a Claude Code config folder of its own.

    python3 tests/installed.py            R.10 and R.11 of docs/test-plan.md
    python3 tests/installed.py --count    how many model sessions that is

Your own Claude Code setup is not touched: everything happens under a throwaway
CLAUDE_CONFIG_DIR. Such a folder is not logged in, so a login must be in the
environment (CLAUDE_CODE_OAUTH_TOKEN from `claude setup-token`, or an API key).
The value is never printed, and the runner refuses to store a result that holds it.

R.10  clone, validate, `plugin marketplace add`, `plugin install`, then two
      scenarios played with the installed copy (no --plugin-dir): 1.1 in a
      project and E.2 in an empty folder.
R.11  the fallback's nested model call must not start the plugin again. Played
      four ways on the installed copy:
        A  as built
        B  the nested call's "hooks off" setting removed
        C  that, its "no settings" flag and the launcher's environment guard removed
           (so the nested session does load the plugin; only the marker file is left)
        D  the marker check removed too: nothing is left, to show the test can fail
      Counted each time: how often the small model was called. One is right.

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
    found = glob.glob(os.path.join(config, "plugins", "cache", "*", runner.plugin_name(), "*", "engine", "extractor.py"))
    return os.path.dirname(os.path.dirname(found[0])) if found else None


def extractor_runs(config):
    total = 0
    for path in glob.glob(os.path.join(config, "plugins", "data", "*", "projects", "*", "stats.json")):
        total += int(runner.load(path, {}).get("extractor_runs", 0))
    return total


def edit(path, old, new=""):
    with open(path) as f:
        text = f.read()
    if old not in text:
        raise SystemExit("cannot prepare the variant: %r is not in %s" % (old[:40], os.path.basename(path)))
    with open(path, "w") as f:
        f.write(text.replace(old, new, 1))


VARIANTS = {
    "A": [],
    "B": [("engine/extractor.py", '"--settings", \'{"disableAllHooks":true}\', ')],
    "C": [("engine/extractor.py", '"--settings", \'{"disableAllHooks":true}\', '),
          ("engine/extractor.py", '"--setting-sources", "", '),
          ("hooks/run.sh", '[ -n "${MATE_MASIE_NESTED:-}" ] && exit 0')],
    "D": [("engine/extractor.py", '"--settings", \'{"disableAllHooks":true}\', '),
          ("engine/extractor.py", '"--setting-sources", "", '),
          ("hooks/run.sh", '[ -n "${MATE_MASIE_NESTED:-}" ] && exit 0'),
          ("engine/extractor.py", "return bool(cwd) and os.path.exists(os.path.join(cwd, MARKER))", "return False")],
}


def main():
    if "--count" in sys.argv:
        print("R.10: 4 model sessions (1.1 and E.2, two sessions each); R.11: 4 outer sessions, each with one small nested call "
              "(variant D makes more, bounded by the 20-second limit). Small model throughout.")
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
    pristine = os.path.join(root, "pristine")
    shutil.copytree(copy, pristine)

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

    # ---- R.11: the nested call
    for name in ("A", "B", "C", "D"):
        shutil.rmtree(copy)
        shutil.copytree(pristine, copy)
        for item in VARIANTS[name]:
            edit(os.path.join(copy, item[0]), item[1], item[2] if len(item) > 2 else "")
        proj = tempfile.mkdtemp(prefix="nsit-r11-", dir=root)
        os.makedirs(os.path.join(proj, ".claude"))
        with open(os.path.join(proj, ".claude", "settings.json"), "w") as f:      # no shell: the agent cannot record, so the fallback runs
            json.dump({"permissions": {"deny": ["Bash"]}}, f)
        before = extractor_runs(config)
        started = time.time()
        turn = runner.claude(proj, DECISION, "%08d-0000-4000-8000-000000000000" % (ord(name)), True, "haiku", "default", True, None)
        seconds = round(time.time() - started, 1)
        stops = sum(1 for ev in turn["events"] if ev.get("subtype") == "hook_response" and "Stop" in str(ev.get("hook_name")))
        calls = extractor_runs(config) - before
        kept = os.path.isdir(os.path.join(proj, ".claude", "memory"))
        # what the Stop hook told the person: says whether the nested call answered, failed or found nothing
        said = " | ".join(str(ev.get("stdout") or "")[:300] for ev in turn["events"]
                          if ev.get("subtype") == "hook_response" and "Stop" in str(ev.get("hook_name")))
        detail = "small-model calls: %d; Stop hook runs in the outer session: %d; ended in %.1f s; decision kept: %s; the hook said: %s" % (
            calls, stops, seconds, "yes" if kept else "no", said or "nothing")
        if name == "D":
            step("R.11 %s (every guard removed): more than one call shows the test can fail" % name, calls > 1 and not turn["error"], detail)
        else:
            step("R.11 %s: exactly one small-model call, and the session ends" % name, calls == 1 and stops == 1 and not turn["error"], detail)
        report.setdefault("r11", []).append({"variant": name, "calls": calls, "stop_hooks": stops, "seconds": seconds, "kept": kept,
                                             "error": turn["error"], "said": runner.clean(said, {})})
    shutil.rmtree(root, ignore_errors=True)
    runner.save(os.path.join(runner.RESULTS, "installed.json"), report)
    return 0 if all(s["ok"] for s in report["steps"]) else 1


if __name__ == "__main__":
    sys.exit(main())
