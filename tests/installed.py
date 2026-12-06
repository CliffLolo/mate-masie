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


VARIANT_NAMES = {"A": "as built", "B": "the nested call's hooks-off setting removed",
                 "C": "that, its no-settings flag and the launcher's environment guard removed (only the marker file is left)",
                 "D": "the marker check removed too: no guard left"}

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


def fallback_try(config, proj_root, label, session_no):
    """One session in a project whose settings deny shell commands, so the agent cannot record and
    the Stop hook's fallback must: the nested small-model call. Returns what was seen."""
    proj = tempfile.mkdtemp(prefix="nsit-fb-", dir=proj_root)
    os.makedirs(os.path.join(proj, ".claude"))
    with open(os.path.join(proj, ".claude", "settings.json"), "w") as f:
        json.dump({"permissions": {"deny": ["Bash"]}}, f)
    before = extractor_runs(config)
    started = time.time()
    turn = runner.claude(proj, DECISION, "%08d-0000-4000-8000-000000000000" % session_no, True, "haiku", "default", True, None)
    seconds = round(time.time() - started, 1)
    stop_events = [ev for ev in turn["events"] if ev.get("subtype") == "hook_response" and "Stop" in str(ev.get("hook_name"))]
    said = " | ".join(str(ev.get("stdout") or "").strip() for ev in stop_events if str(ev.get("stdout") or "").strip())
    try:
        said = " | ".join(json.loads(part).get("systemMessage", part) for part in said.split(" | ")) if said else ""
    except ValueError:
        pass
    memory = os.path.join(proj, ".claude", "memory")
    notes = [open(p_, errors="replace").read() for p_ in glob.glob(os.path.join(memory, "*", "*.md"))]
    kept = any("friday" in n.lower() for n in notes)
    seen = {"case": label, "calls": extractor_runs(config) - before, "stop_hooks": len(stop_events), "seconds": seconds,
            "kept": kept, "said": runner.clean(said, {})[:500] or "nothing", "error": turn["error"]}
    print("     %s" % label)
    print("       the Stop hook said:  %s" % seen["said"])
    print("       decision kept:       %s   (small-model calls: %d, Stop hook runs: %d, %.1f s)"
          % ("YES" if kept else "NO", seen["calls"], seen["stop_hooks"], seconds))
    return seen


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

    # ---- P: the way try-plugin and the final round run it: --plugin-dir, the project's own settings,
    #         and here a login that exists ONLY as a token in the environment (a config folder of its
    #         own, with no keychain login and nothing installed). Can the nested call log in that way?
    config_p = os.path.join(root, "config-plugin-dir")
    os.makedirs(config_p)
    os.environ["CLAUDE_CONFIG_DIR"] = config_p
    os.environ.pop("NSIT_INSTALLED", None)
    # ---- W: why. What a hook process is given, and what the nested call does with and without it.
    print("== why: what a hook process can see, and the nested call run by hand")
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
    step("W1: the session was given %s; a hook process is given it too" % " and ".join(token_names),
         bool(seen_by_hook) and all(v.get(n) is not None for v in seen_by_hook.values() for n in token_names),
         "seen by hooks: " + json.dumps(seen_by_hook))
    sys.path.insert(0, os.path.join(runner.PLUGIN, "engine"))
    import extractor
    report["nested_by_hand"] = []
    for label, child_env in (("with this shell's environment (the login variable present)", dict(os.environ)),
                             ("with the environment a hook gets (the login variables Claude Code withholds removed)",
                              {k: v for k, v in os.environ.items()
                               if not (seen_by_hook and any(v2.get(k) is None for v2 in seen_by_hook.values()) and k in runner.ACCOUNT_VARS)})):
        started = time.time()
        cwd = tempfile.mkdtemp(prefix="nsit-nested-", dir=root)
        try:
            done = subprocess.run(extractor.command(), input="The person's message:\n\n" + DECISION, capture_output=True, text=True,
                                  timeout=40, env=dict(child_env, MATE_MASIE_NESTED="1"), cwd=cwd)
            code, out_text, err_text = done.returncode, done.stdout, done.stderr
        except subprocess.TimeoutExpired:
            code, out_text, err_text = "timeout", "", ""
        try:
            answer = json.loads(out_text)
            shown = "is_error=%s result=%s" % (answer.get("is_error"), str(answer.get("result"))[:200])
        except ValueError:
            shown = out_text[:200]
        row = {"how": label, "exit_code": code, "seconds": round(time.time() - started, 1),
               "stdout": runner.clean(shown, {}), "stderr": runner.clean(err_text[:300], {})}
        report["nested_by_hand"].append(row)
        print("     the nested call %s:\n       exit code %s after %.1f s\n       it printed: %s\n       error text: %s"
              % (label, row["exit_code"], row["seconds"], row["stdout"].replace("\n", " ") or "nothing", row["stderr"].replace("\n", " ") or "nothing"))
    print("== the fallback with --plugin-dir, logged in by the token alone")
    seen = fallback_try(config_p, root, "P  --plugin-dir, try-plugin flags, token login only", 80)
    report["plugin_dir"] = seen
    step("P: with --plugin-dir and a token login, the fallback's nested call works and keeps the decision",
         seen["kept"] and seen["calls"] == 1 and not seen["error"], "the hook said: " + seen["said"])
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
    print("== R.11: the nested call on the installed copy, four ways")
    for number, name in enumerate(("A", "B", "C", "D")):
        shutil.rmtree(copy)
        shutil.copytree(pristine, copy)
        for item in VARIANTS[name]:
            edit(os.path.join(copy, item[0]), item[1], item[2] if len(item) > 2 else "")
        seen = fallback_try(config, root, "%s  %s" % (name, VARIANT_NAMES[name]), 65 + number)
        report.setdefault("r11", []).append(dict(seen, variant=name))
        detail = "small-model calls: %d; decision kept: %s; the hook said: %s" % (seen["calls"], "yes" if seen["kept"] else "no", seen["said"])
        if name == "A":
            step("R.11 A: one small-model call, the decision is kept, the session ends",
                 seen["calls"] == 1 and seen["stop_hooks"] == 1 and seen["kept"] and not seen["error"], detail)
        elif name == "D":
            step("R.11 D (every guard removed): more than one call shows the test can fail", seen["calls"] > 1 and not seen["error"], detail)
        else:
            step("R.11 %s: exactly one small-model call, and the session ends" % name,
                 seen["calls"] == 1 and seen["stop_hooks"] == 1 and not seen["error"], detail)
    shutil.rmtree(root, ignore_errors=True)
    runner.save(os.path.join(runner.RESULTS, "installed.json"), report)
    print("== done: the token is no longer needed and can be revoked now")
    return 0 if all(s["ok"] for s in report["steps"]) else 1


if __name__ == "__main__":
    sys.exit(main())
