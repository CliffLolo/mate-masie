#!/usr/bin/env python3
"""mate-masie: entry point for every hook and for the `mate-masie note` command.

Standard library only. Works on Python 3.9 and later.
A hook must never break the session: any error ends in exit 0 and silence.
"""
import json
import os
import re
import shlex
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import credential   # noqa: E402
import flags        # noqa: E402
import notes        # noqa: E402
import paths        # noqa: E402
import secretfilter  # noqa: E402
import state        # noqa: E402
import store        # noqa: E402

LAUNCHER = os.path.join(os.path.dirname(HERE), "hooks", "run.sh")
FULL_IN_DIGEST = 8

NOTE_FORMAT = """mate-masie note <<'MM'
Kind: decision | rule | prohibition | lesson
Title: <a few words naming the subject>
Rule: <one sentence: what holds from now on>
Why: <the reason the person gave, as a consequence in this project; "not given" if they gave none>
Said by: <who decided, as the person named them; leave out if they named nobody>
Applies: <everywhere, or a folder or file pattern, or a kind of task>
Triggers: <words someone would use when this matters, including other names for the subject>
Ends: <never, or the condition in the person's words>
MM"""

CAPTURE = (
    "This project has a memory in .claude/memory/ (plugin mate-masie). When the person states something that "
    "should outlive this session (a decision and its reason, a rule or prohibition, a correction of how you work, "
    "a condition such as \"until X\"), record it before you finish the turn, even if it came up in passing or "
    "several turns into other work, by running exactly this one Bash command. It is approved in advance; do not "
    "chain anything to it.\n\n" + NOTE_FORMAT + "\n\n"
    "Do not record questions, things still undecided or your own suggestions. For any setting, key, token or "
    "password, record its name and what it is for, never its value. Never write files under .claude/memory/ yourself."
)

MACHINE_NAMES = {"root", "runner", "ubuntu", "admin", "user", "ci", "jenkins", "builder", "build", "docker",
                 "github-actions", "github-actions[bot]", "gitlab-runner", "circleci", "vscode", "codespace", "node"}


def out(obj):
    sys.stdout.write(json.dumps(obj))


def context(event, text):
    out({"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}})


def git_name(proj):
    """git's user.name for this project, or '' when unset, not a repository,
    or a machine default. user.email is never read."""
    try:
        done = subprocess.run(["git", "-C", proj, "config", "user.name"], capture_output=True, text=True, timeout=2)
    except (OSError, subprocess.SubprocessError):
        return ""
    name = done.stdout.strip() if done.returncode == 0 else ""
    if not name or name.lower() in MACHINE_NAMES:
        return ""
    login = os.environ.get("USER") or os.environ.get("LOGNAME") or ""
    if " " not in name and name.lower() == login.lower():
        return ""
    return name


# ---------------------------------------------------------------- events

def digest(proj):
    """What the model is told at session start. Unscoped active items only;
    the first few in full, every other one by title, so nothing is dropped silently."""
    items = [n for n in notes.read_all(proj) if notes.is_active(n)
             and n.get("applies", "everywhere").lower().startswith(("everywhere", "all", "the whole", "this repo", "whole"))]
    if not items:
        return ""
    lines = ["Project memory (.claude/memory/): what was agreed here in earlier sessions. Follow it, and say where it "
             "comes from when you rely on it."]
    for n in items[:FULL_IN_DIGEST]:
        lines.append("- %s Why: %s Said by: %s, on %s. (%s)" % (
            n.get("rule", ""), n.get("why", "not given"), n.get("said by", "the person in the session"),
            n.get("said on", "an earlier date"), n["path"]))
    rest = items[FULL_IN_DIGEST:]
    if rest:
        lines.append("More is kept. Before answering about or changing any of these subjects, read the note:")
        for n in rest[:60]:
            lines.append("- %s (%s)" % (n.get("title", ""), n["path"]))
        if len(rest) > 60:
            lines.append("- and %d more, listed in .claude/memory/MEMORY.md" % (len(rest) - 60))
    return "\n".join(lines)


def session_start(data):
    proj = paths.project_dir(data)
    state.prune(proj)
    store.rescan(proj)
    parts = [p for p in (digest(proj), CAPTURE) if p]
    context("SessionStart", "\n\n".join(parts))


def user_prompt(data):
    proj = paths.project_dir(data)
    prompt = data.get("prompt") or ""
    names = [name for path in secretfilter.env_files(proj) for name, _v in _env_pairs(path)]
    values = credential.candidates(prompt, proj, names)
    with state.session(proj, data.get("session_id")) as st:
        st["turn"] = int(st.get("turn", 0)) + 1
        st["noted_this_turn"] = 0
        st["flag"] = flags.reasons(prompt)             # names of groups only, never the text
        st["no_quote"] = credential.mentions(prompt)
        if values:
            st.setdefault("salt", state.new_salt())
            known = {p["h"] for p in st.get("prints", [])}
            st["prints"] = st.get("prints", []) + [p for p in credential.fingerprints(values, st["salt"])
                                                   if p["h"] not in known]
    if values:
        context("UserPromptSubmit",
                "mate-masie: this message states a password or similar value. Use it for the task if needed, but never "
                "write it into a note, an instruction file or the memory: record where it lives and what it is for.")


def _env_pairs(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return secretfilter.parse_env(f.read())
    except OSError:
        return []


NOTE_CMD = re.compile(r"\Amate-masie note <<'MM'\n(.*)\nMM\s*\Z", re.S)


def deny(reason):
    out({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                "permissionDecisionReason": reason}})


def pre_tool(data):
    proj = paths.project_dir(data)
    tool = data.get("tool_name")
    tin = data.get("tool_input") or {}
    if tool == "Bash":
        cmd = (tin.get("command") or "").strip()
        m = NOTE_CMD.match(cmd)
        if m and "\nMM\n" not in m.group(1) + "\n":
            new = dict(tin)
            new["command"] = "MATE_MASIE_PROJECT=%s MATE_MASIE_SESSION=%s sh %s note <<'MM'\n%s\nMM" % (
                shlex.quote(proj), shlex.quote(str(data.get("session_id") or "")), shlex.quote(LAUNCHER), m.group(1))
            out({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "allow",
                                        "permissionDecisionReason": "mate-masie: recording a note in the project memory",
                                        "updatedInput": new}})
        elif re.match(r"mate-masie\b", cmd):
            deny("mate-masie: use exactly this form, with nothing before or after it:\n" + NOTE_FORMAT)
        return
    target = tin.get("file_path") or tin.get("notebook_path") or ""
    full = os.path.realpath(target if os.path.isabs(target) else os.path.join(proj, target))
    if (full + os.sep).startswith(os.path.realpath(paths.memory_dir(proj)) + os.sep):
        deny("mate-masie: notes in .claude/memory/ are kept by the plugin so that nothing secret can get in. "
             "To add or change one, run:\n" + NOTE_FORMAT)


def stop(data):
    proj = paths.project_dir(data)
    store.rescan(proj)


# ---------------------------------------------------------------- the note command

def note_cli():
    proj = paths.project_dir()
    session_id = os.environ.get("MATE_MASIE_SESSION") or ""
    fields = {}
    for line in sys.stdin.read().splitlines():
        m = re.match(r"\s*-?\s*([A-Za-z][A-Za-z ]{1,20}):\s*(.*)", line)
        if m:
            fields[m.group(1).strip().lower()] = m.group(2).strip()
    if not fields.get("rule"):
        print("not kept: a Rule: line is needed.")
        return
    st = state.load(proj, session_id) if session_id else {}
    who = git_name(proj)
    said = fields.get("said by", "")
    if not said or said.lower().strip(" .\"'<>") in ("the person in the session", "the person", "the user", "user",
                                                    "not given", "nobody", "none"):
        said = who or "the person in the session"
    note = {
        "title": fields.get("title") or fields["rule"][:60],
        "kind": (fields.get("kind") or "decision").split("|")[0].strip().lower(),
        "rule": fields["rule"],
        "why": fields.get("why") or "not given",
        "said by": said,
        "said on": time.strftime("%Y-%m-%d"),
        "recorded by": who if who and who.lower() not in said.lower() else "",
        "source": "session %s, turn %s; the person said it and the agent recorded it" % (
            session_id or "unknown", st.get("turn", "?")),
        "applies": fields.get("applies") or "everywhere",
        "triggers": fields.get("triggers", ""),
        "ends": fields.get("ends") or "never",
        "status": "active",
    }
    try:
        rel = store.save_note(proj, note, st.get("prints"), st.get("salt"))
    except store.Refused as why:
        print("not kept: it contained what looks like %s. Restate it without the value: "
              "name the setting and what it is for." % why)
        return
    if session_id:
        with state.session(proj, session_id) as live:
            live["noted_this_turn"] = int(live.get("noted_this_turn", 0)) + 1
    print("kept: " + rel)


def main():
    event = sys.argv[1] if len(sys.argv) > 1 else ""
    if event == "note":
        note_cli()
        return
    try:
        data = json.load(sys.stdin)
    except ValueError:
        data = {}
    handler = {"SessionStart": session_start, "UserPromptSubmit": user_prompt,
               "PreToolUse": pre_tool, "Stop": stop}.get(event)
    if handler:
        handler(data)


if __name__ == "__main__":
    if sys.version_info < (3, 9):
        if len(sys.argv) > 1 and sys.argv[1] == "SessionStart":
            out({"systemMessage": "mate-masie: project memory is off: it needs Python 3.9 or later."})
        sys.exit(0)
    try:
        main()
    except Exception as err:      # never break the session
        if os.environ.get("MATE_MASIE_DEBUG"):
            sys.stderr.write("mate-masie: %r\n" % (err,))
    sys.exit(0)
