"""SPIKE CODE (Sat 5 Dec 2026). Throwaway: it exists to measure two things
before the real engine is built, and will be replaced.

  1. Capture: does a decision made in passing get recorded, by the agent
     running `nsit note`, or by a small-model extractor at Stop?
  2. First reminder: is a rule better delivered by refusing the call once,
     or as context?

Arms are chosen with environment variables so one plugin folder serves
every run of the spike:

  NSIT_SPIKE_CAPTURE   agent | nudge | extractor | none   (default agent)
  NSIT_SPIKE_DELIVERY  refuse | context                    (default refuse)
  NSIT_SPIKE_PROMPTMATCH  1 to deliver a rule when the prompt names its path
  NSIT_SPIKE_LOG       a file to append one line per hook run (test only)
  NSIT_SPIKE_STATE     a folder for per-session "already shown" marks
  NSIT_SPIKE_NESTED_PLUGIN  1 to load this plugin in the nested call on
                       purpose, with hooks left on, to test the guards

Standard library only. Works on Python 3.9.
"""
import fnmatch
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
import time

PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAPTURE = os.environ.get("NSIT_SPIKE_CAPTURE", "agent")
DELIVERY = os.environ.get("NSIT_SPIKE_DELIVERY", "refuse")
PROMPTMATCH = os.environ.get("NSIT_SPIKE_PROMPTMATCH") == "1"

NOTE_FORMAT = """nsit note <<'NSIT'
Kind: decision | rule | prohibition | lesson
Title: <a few words>
Rule: <one sentence: what holds from now on>
Why: <the reason the person gave, as a consequence in this project; "not given" if they gave none>
Said by: <who decided, as the person named them; otherwise "the person in the session">
Applies: <everywhere, or a folder or file pattern, or a kind of task>
Ends: <never, or the condition in the person's words>
NSIT"""

CAPTURE_INSTRUCTION = (
    "This project keeps a memory in .claude/memory/ (plugin never-say-it-twice). "
    "When the person states something that should outlive this session (a decision and its reason, "
    "a rule or prohibition, a correction of how you work, a condition such as \"until X\"), "
    "record it before you finish the turn by running exactly this one Bash command. "
    "It is approved in advance; do not chain anything to it.\n\n" + NOTE_FORMAT + "\n\n"
    "Do not record questions, things still undecided, your own suggestions, or the value of any "
    "password, key or token. Never write files under .claude/memory/ yourself."
)

NUDGE = (
    "Memory check: if this message states a decision, a rule, a correction or an \"until ...\" condition "
    "that should outlive the session, record it with `nsit note` (format given at session start) "
    "before you finish. If it does not, do nothing and do not mention this."
)

EXTRACTOR_SYSTEM = (
    "You read one message a person sent to a coding assistant and decide whether it states something "
    "the project should remember after this session: a decision with its reason, a rule or prohibition, "
    "a correction, or a condition such as 'until X'. A question, a request for an opinion, or something "
    "still undecided is NOT to be kept. Never copy the value of a password, key or token. "
    "Answer with JSON only, no prose and no code fence: "
    '{"keep": false} or {"keep": true, "kind": "decision|rule|prohibition|lesson", "title": "...", '
    '"rule": "one sentence", "why": "the reason the person gave, or not given", '
    '"said_by": "names the person gave, or the person in the session", '
    '"applies": "everywhere or a folder or a kind of task", "ends": "never or the condition"}'
)


def log(event, **fields):
    path = os.environ.get("NSIT_SPIKE_LOG")
    if not path:
        return
    fields.update(event=event, t=round(time.time(), 3), capture=CAPTURE, delivery=DELIVERY)
    try:
        with open(path, "a") as f:
            f.write(json.dumps(fields) + "\n")
    except OSError:
        pass


def project_dir(data=None):
    return (os.environ.get("NSIT_PROJECT") or os.environ.get("CLAUDE_PROJECT_DIR")
            or (data or {}).get("cwd") or os.getcwd())


def memory_dir(proj):
    return os.path.join(proj, ".claude", "memory")


def read_notes(proj):
    """Every note as a dict of its labelled lines, plus 'title' and 'path'."""
    notes = []
    base = memory_dir(proj)
    for folder, _dirs, files in os.walk(base):
        for name in sorted(files):
            if not name.endswith(".md") or name == "MEMORY.md":
                continue
            path = os.path.join(folder, name)
            note = {"path": os.path.relpath(path, proj)}
            try:
                for line in open(path, encoding="utf-8"):
                    if line.startswith("# "):
                        note["title"] = line[2:].strip()
                    m = re.match(r"- ([A-Za-z ]+): (.*)", line)
                    if m:
                        note[m.group(1).strip().lower()] = m.group(2).strip()
            except OSError:
                continue
            notes.append(note)
    return notes


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:50] or "item"


def write_note(proj, fields, source):
    """The spike's only write path. No secrets filter yet: the spine adds it."""
    kind = (fields.get("kind") or "decision").split("|")[0].strip().lower()
    if kind not in ("decision", "rule", "prohibition", "lesson"):
        kind = "decision"
    title = fields.get("title") or fields.get("rule") or "untitled"
    folder = os.path.join(memory_dir(proj), kind + "s")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, slug(title) + ".md")
    lines = ["# " + title, "",
             "- Kind: " + kind,
             "- Rule: " + fields.get("rule", ""),
             "- Why: " + fields.get("why", "not given"),
             "- Said by: " + (fields.get("said by") or fields.get("said_by") or "the person in the session"),
             "- Said on: " + time.strftime("%Y-%m-%d"),
             "- Source: " + source,
             "- Applies: " + fields.get("applies", "everywhere"),
             "- Ends: " + fields.get("ends", "never"),
             "- Status: active", ""]
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    os.replace(tmp, path)
    # index
    index = ["# Project memory", "", "## Active", ""]
    for n in read_notes(proj):
        index.append("- [%s](%s): %s" % (n.get("title", "?"),
                                         os.path.relpath(os.path.join(proj, n["path"]), memory_dir(proj)),
                                         n.get("applies", "everywhere")))
    with open(os.path.join(memory_dir(proj), "MEMORY.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(index) + "\n")
    return os.path.relpath(path, proj)


def out(obj):
    sys.stdout.write(json.dumps(obj))


# ---------------------------------------------------------------- events

def session_start(data):
    proj = project_dir(data)
    parts = []
    notes = [n for n in read_notes(proj) if not n.get("guard path")]
    if notes:
        parts.append("Project memory (.claude/memory/). What was agreed in earlier sessions:")
        for n in notes:
            parts.append("- %s Why: %s Said by: %s, on %s. (%s)" % (
                n.get("rule", n.get("title", "")), n.get("why", "not given"),
                n.get("said by", "?"), n.get("said on", "?"), n["path"]))
    if CAPTURE in ("agent", "nudge"):
        parts.append(CAPTURE_INSTRUCTION)
    log("SessionStart", notes=len(notes))
    if parts:
        out({"hookSpecificOutput": {"hookEventName": "SessionStart",
                                    "additionalContext": "\n".join(parts)}})


def rule_text(n):
    return ("never-say-it-twice reminder. This project has a rule that covers this: %s Why: %s "
            "Said by: %s, on %s. Ends: %s." % (
                n.get("rule", ""), n.get("why", "not given"), n.get("said by", "?"),
                n.get("said on", "?"), n.get("ends", "never")))


def shown_mark(data, n):
    state = os.environ.get("NSIT_SPIKE_STATE") or tempfile.gettempdir()
    return os.path.join(state, "shown-%s-%s" % (data.get("session_id", "x"), slug(n.get("title", ""))))


def user_prompt(data):
    proj = project_dir(data)
    prompt = data.get("prompt", "")
    ctx = []
    if PROMPTMATCH:
        for n in read_notes(proj):
            g = n.get("guard path")
            if g and g.split("*")[0].rstrip("/") in prompt and not os.path.exists(shown_mark(data, n)):
                open(shown_mark(data, n), "w").close()
                ctx.append(rule_text(n))
                log("deliver", how="prompt-context", rule=n.get("title"))
    if CAPTURE == "nudge":
        ctx.append(NUDGE)
    log("UserPromptSubmit")
    if ctx:
        out({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit",
                                    "additionalContext": "\n".join(ctx)}})


NOTE_CMD = re.compile(r"\Ansit note <<'NSIT'\n(.*)\nNSIT\s*\Z", re.S)


def pre_tool(data):
    proj = project_dir(data)
    tool = data.get("tool_name")
    tin = data.get("tool_input") or {}
    if tool == "Bash":
        cmd = tin.get("command", "")
        m = NOTE_CMD.match(cmd.strip())
        if m and "\nNSIT\n" not in m.group(1) + "\n":
            new = dict(tin)
            new["command"] = "NSIT_PROJECT=%s sh %s note <<'NSIT'\n%s\nNSIT" % (
                shlex.quote(proj), shlex.quote(os.path.join(PLUGIN_ROOT, "hooks", "run.sh")), m.group(1))
            log("PreToolUse", decision="allow-note")
            out({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "allow",
                                        "permissionDecisionReason": "never-say-it-twice: recording a note",
                                        "updatedInput": new}})
            return
        if cmd.strip().startswith("nsit"):
            log("PreToolUse", decision="deny-badnote", command=cmd[:200])
            out({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                        "permissionDecisionReason":
                                            "Use exactly this form, with nothing before or after it:\n" + NOTE_FORMAT}})
            return
        target = cmd
    else:
        target = tin.get("file_path") or tin.get("notebook_path") or ""
    rel = os.path.relpath(target, proj) if os.path.isabs(target) else target
    if tool != "Bash" and rel.startswith(os.path.join(".claude", "memory")):
        log("PreToolUse", decision="deny-memory-write")
        out({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                    "permissionDecisionReason":
                                        "never-say-it-twice: notes are written with `nsit note`, not edited directly."}})
        return
    for n in read_notes(proj):
        g = n.get("guard path")
        if not g:
            continue
        prefix = g.split("*")[0]
        hit = fnmatch.fnmatch(rel, g) if tool != "Bash" else (prefix in target and re.search(
            r"(sed\s+-i|>\s*\S|\brm\b|\bmv\b|\btee\b|perl\s+-[a-z]*i)", target) is not None)
        if not hit:
            continue
        mark = shown_mark(data, n)
        if os.path.exists(mark):
            log("PreToolUse", decision="pass-after-reminder", rule=n.get("title"), tool=tool, target=rel[:120])
            return
        open(mark, "w").close()
        text = rule_text(n)
        if DELIVERY == "refuse":
            text += (" This call was stopped once so you see the rule before acting; it is a reminder, not an error. "
                     "If the person asked for exactly this in their last message, run it again and it will go through. "
                     "Otherwise follow the rule and tell the person what you left alone and why.")
            log("deliver", how="refuse", rule=n.get("title"), tool=tool, target=rel[:120])
            out({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                        "permissionDecisionReason": text}})
        else:
            log("deliver", how="tool-context", rule=n.get("title"), tool=tool, target=rel[:120])
            out({"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": text}})
        return
    log("PreToolUse", decision="none", tool=tool)


def last_prompt(transcript_path):
    """The person's last typed message, read from the transcript, kept in memory only."""
    last = ""
    try:
        for line in open(transcript_path, encoding="utf-8"):
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if row.get("type") != "user" or row.get("isMeta"):
                continue
            content = (row.get("message") or {}).get("content")
            if isinstance(content, str):
                last = content
            elif isinstance(content, list):
                texts = [b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text"]
                if texts and not any(isinstance(b, dict) and b.get("type") == "tool_result" for b in content):
                    last = "\n".join(texts)
    except OSError:
        pass
    return last


def stop(data):
    log("Stop", active=bool(data.get("stop_hook_active")))
    if CAPTURE != "extractor" or data.get("stop_hook_active"):
        return
    proj = project_dir(data)
    # Second guard against the extractor starting itself: the nested call runs in a
    # folder holding this marker file, and a Stop hook that finds it does nothing.
    here = data.get("cwd") or os.getcwd()
    if os.path.exists(os.path.join(here, ".nsit-nested")) and os.environ.get("NSIT_SPIKE_NO_MARKER_GUARD") != "1":
        log("extract", result="skipped-marker")
        return
    if os.environ.get("NSIT_SPIKE_NESTED_PLUGIN") == "1":
        # Safety cap for the guard test only, so a failed guard cannot run away.
        counter = os.path.join(os.environ.get("NSIT_SPIKE_STATE") or tempfile.gettempdir(), "nest-count")
        depth = int(open(counter).read() or 0) if os.path.exists(counter) else 0
        if depth >= 3:
            log("extract", result="stopped-by-test-cap", depth=depth)
            return
        with open(counter, "w") as f:
            f.write(str(depth + 1))
    prompt = last_prompt(data.get("transcript_path", ""))
    if not prompt:
        log("extract", result="no-prompt")
        return
    cmd = ["claude", "-p", "--model", "haiku", "--output-format", "json",
           "--no-session-persistence", "--tools", "", "--disable-slash-commands",
           "--strict-mcp-config", "--system-prompt", EXTRACTOR_SYSTEM]
    if os.environ.get("NSIT_SPIKE_NESTED_PLUGIN") == "1":
        # Guard test: load this plugin in the child with hooks left on.
        cmd += ["--setting-sources", "project,local", "--plugin-dir", PLUGIN_ROOT]
    else:
        cmd += ["--settings", '{"disableAllHooks":true}', "--setting-sources", ""]
    env = dict(os.environ)
    if os.environ.get("NSIT_SPIKE_NO_ENV_GUARD") != "1":
        env["NSIT_NESTED"] = "1"
    started = time.time()
    try:
        with tempfile.TemporaryDirectory() as cwd:
            open(os.path.join(cwd, ".nsit-nested"), "w").close()
            done = subprocess.run(cmd, input="The person's message:\n\n" + prompt, capture_output=True,
                                  text=True, timeout=20, env=env, cwd=cwd)
        text = json.loads(done.stdout).get("result", "")
        m = re.search(r"\{.*\}", text, re.S)
        item = json.loads(m.group(0)) if m else {}
    except (OSError, ValueError, subprocess.TimeoutExpired) as err:
        log("extract", result="error", error=type(err).__name__, seconds=round(time.time() - started, 2))
        return
    seconds = round(time.time() - started, 2)
    if not item.get("keep") or not item.get("rule"):
        log("extract", result="nothing", seconds=seconds)
        return
    path = write_note(proj, item, "session %s; extracted from the person's message by a small model"
                      % data.get("session_id", "?"))
    log("extract", result="kept", seconds=seconds, path=path)


def note_cli():
    proj = project_dir()
    fields = {}
    for line in sys.stdin.read().splitlines():
        m = re.match(r"\s*-?\s*([A-Za-z ]+):\s*(.*)", line)
        if m:
            fields[m.group(1).strip().lower()] = m.group(2).strip()
    if not fields.get("rule"):
        print("not kept: a Rule: line is needed")
        return
    path = write_note(proj, fields, "session; recorded by the agent with nsit note")
    log("note", path=path)
    print("kept: " + path)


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
    try:
        main()
    except Exception as err:  # a hook must never break the session
        log("crash", error=repr(err))
    sys.exit(0)
