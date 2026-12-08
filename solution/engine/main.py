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
import expiry       # noqa: E402
import fallback     # noqa: E402
import flags        # noqa: E402
import guard        # noqa: E402
import instructions  # noqa: E402
import lessons      # noqa: E402
import notes        # noqa: E402
import paths        # noqa: E402
import secretfilter  # noqa: E402
import state        # noqa: E402
import store        # noqa: E402

LAUNCHER = os.path.join(os.path.dirname(HERE), "hooks", "run.sh")
FULL_IN_DIGEST = 8        # items told in full at session start
TITLES_IN_DIGEST = 20     # further items listed by title; beyond that, a count and a pointer to the index
BREAKS_BEFORE_BLOCK = 2   # "on the second miss, move to the next stronger mechanism"

NOTE_FORMAT = """mate-masie note <<'MM'
Kind: decision | rule | prohibition | lesson
Title: <a few words naming the subject>
Rule: <one sentence: what holds from now on>
Why: <the reason the person gave, as a consequence in this project; "not given" if they gave none>
Said by: <the names the person gave for who decided; if they named no one, write: not named>
Applies: <everywhere, or a folder or file pattern, or a kind of task>
Triggers: <words someone would use when this matters, including other names for the subject>
Guard: <only for a prohibition that a command or a file change can break: path GLOB | command WORDS [with FLAG] [on branch NAME] [in GLOB]; otherwise leave this line out>
Instead: <what to do instead, if the person said; otherwise leave this line out>
Replaces: <only when this makes something already kept, or a line of CLAUDE.md, false: that item's title, or the words CLAUDE.md: followed by that line copied exactly. A line that is still true is never replaced, even when it is about the same part of the project. When nothing is made false, leave this line out>
Ends: <one of these forms: never | on YYYY-MM-DD | when branch NAME is merged | when PATH no longer exists | when PATH exists. If none fits, write what the person said, in their words, and nothing else>
MM"""

END_FORMAT = """mate-masie end <<'MM'
Title: <the item's title, as in its note>
Because: <what the person said that ends it>
MM"""

CAPTURE = (
    "This project has a memory in .claude/memory/ (plugin mate-masie). When a message from the person states "
    "something that should outlive this session (a decision and its reason, a rule or prohibition, a correction of "
    "how you work, a condition such as \"until X\"), record it FIRST, before any other tool call or any other work "
    "in that turn, by running exactly this one Bash command. It is approved in advance; do not chain anything to it. "
    "This holds when it is said in passing, inside a long message about something else, or several turns into "
    "other work.\n\n" + NOTE_FORMAT + "\n\n"
    "Record what the person said as the person's decision. Do not check it against the code first: a decision is "
    "often stated before the code, the package file or the configuration reflects it. If the project seems to "
    "contradict it, record it anyway and mention the mismatch in your reply.\n"
    "For a time limit, work out the date (the person's \"until Friday\" becomes \"on\" that Friday's date) and "
    "keep their words after it in brackets. The end condition is what follows the person's \"until\": in \"until the "
    "client signs off, they are reviewing it this week\" it is the sign-off, not the week. Applies is \"everywhere\" unless the person said the rule holds only in "
    "some place, for some kind of file or for some kind of task; then put that there. A rule the person words as "
    "\"in tests …\", \"in migrations …\", \"in the API handlers …\" is such a rule: Applies is \"tests\", "
    "\"migrations\", that folder, never \"everywhere\". The file you happen to be working on is not a scope, and a "
    "decision (a choice between options) applies everywhere.\n"
    "When the person says a kept rule is over or its condition has happened, that is not a new item: the rule is "
    "ended with `mate-masie end` (you will be shown how when it applies). When the person changes their mind about "
    "something already kept, or what they say makes a line of CLAUDE.md false, record the new item with a Replaces "
    "line, so the old one is replaced and not left beside it. Name a line only when the new item makes that line "
    "false: a line that is still true is never replaced, even when it is about the same part of the project, and "
    "when no line is made false the Replaces line is left out. Never record the same thing twice.\n"
    "Do not record questions, things still undecided, your own suggestions, or an instruction that is only about "
    "the task in this one message (\"skip the check for this commit\", \"use the staging URL for this test\"). For any setting, key, token or "
    "password, record its name and what it is for, never its value. Never write files under .claude/memory/ yourself."
)

MACHINE_NAMES = {"root", "runner", "ubuntu", "admin", "user", "ci", "jenkins", "builder", "build", "docker",
                 "github-actions", "github-actions[bot]", "gitlab-runner", "circleci", "vscode", "codespace", "node"}


def out(obj):
    sys.stdout.write(json.dumps(obj))


def context(event, text):
    out({"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}})


def ignored_by_git(proj, rel):
    try:
        done = subprocess.run(["git", "-C", proj, "check-ignore", "-q", rel], capture_output=True, timeout=2)
        return done.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def no_name(proj):
    """What is written for who said it when no name is known: what is known, and why
    nothing more is. A statement, not a gap."""
    try:
        inside = subprocess.run(["git", "-C", proj, "rev-parse", "--is-inside-work-tree"], capture_output=True, text=True, timeout=2)
        repo = inside.returncode == 0
        raw = subprocess.run(["git", "-C", proj, "config", "user.name"], capture_output=True, text=True, timeout=2).stdout.strip() if repo else ""
    except (OSError, subprocess.SubprocessError):
        repo, raw = False, ""
    if not repo:
        why = "this folder is not a git repository, so there is no name to take from git"
    elif not raw:
        why = "git has no user.name set for this project"
    else:
        why = "git's user.name here is a machine default, not a person's name"
    return "the person working in this session; they gave no name in their message, and %s" % why


COMMAND_SHOWED_IT = "nobody: a command result showed it"
NO_NAME = re.compile(r"(?i)^[\s\"'<(\[]*(?:nobody|no[\s-]?one|none|unknown|anonymous|anon|unnamed|not\s+(?:named|given|stated|specified|"
                     r"known|said|mentioned)|no\s+names?|n/?a|the\s+(?:person|user|developer|speaker)|user|me|i|myself|"
                     r"leave\s+out|left\s+out)\b")


def speaker(given, who, proj):
    """Who said it, as it is written into a note. A note is something a person said, so it is
    never recorded as said by nobody: when the agent gives no name (in whatever words: "nobody",
    "not named", "no one was named", "anonymous"), git's user.name is used, or failing that a
    statement of what is known. The one exception is the lesson the plugin itself offers after
    a command failed and another worked: that line is fixed text and is kept as it is."""
    given = notes.one_line(given)
    given = re.sub(r"(?i)^[\s\"'(\[]*(?:write\s*:?\s*)?(?:the\s+words?\s+)?", "", given)   # the form's own words, copied
    if given.lower().rstrip(". ") == COMMAND_SHOWED_IT:
        return COMMAND_SHOWED_IT
    if not given or given.startswith("<") or NO_NAME.match(given) or not re.search(r"[A-Za-z]", given):
        return who or no_name(proj)
    return given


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

def sweep(proj, st=None, only=None):
    """End every item whose condition is met, and mark for review every item whose
    place is gone. Returns one line per change, to be told to the model once."""
    told = []
    for n in only if only is not None else notes.read_all(proj):
        if not notes.is_active(n):
            continue
        done, why = expiry.met(proj, n)
        gone = None if done else expiry.missing_anchor(proj, n)
        if not done and not gone:
            continue
        n = dict(n)
        if done:
            n["status"] = "ended on %s: %s" % (expiry.today().isoformat(), why)
            n["checked"] = "%s; %s" % (expiry.today().isoformat(), why)      # not the state recorded when it was written
            line = "No longer applies, do not follow it: \"%s\" ended (%s)." % (n.get("rule", ""), why)
        else:
            n["status"] = "needs review since %s: %s no longer exists" % (expiry.today().isoformat(), gone)
            line = ("Needs review, not enforced: \"%s\" names %s, which no longer exists. Ask the person whether it "
                    "still holds." % (n.get("rule", ""), gone))
        try:
            store.save_note(proj, n, st)
            told.append(line + " (%s)" % n["path"])
        except store.Refused:
            pass
    return told


def split(proj):
    """Active items in three groups: told in full at session start, listed by
    title at session start, and scoped (told only where they apply)."""
    active = [n for n in notes.read_all(proj) if notes.is_active(n)]
    # One home per instruction: a rule that is written in CLAUDE.md is already told there.
    # A decision (a choice and its reason) is told at session start even when its note names a place:
    # it is something to know, not an instruction to apply, and a later question about it need not
    # use any of its words. Scoped rules and prohibitions stay silent outside their place.
    told = lambda n: notes.is_global(n) or notes.kind_of(n) == "decision"
    everywhere = [n for n in active if told(n) and "CLAUDE.md" not in n.get("written to", "")]
    return everywhere[:FULL_IN_DIGEST], everywhere[FULL_IN_DIGEST:], [n for n in active if not told(n)]


def digest(proj):
    """What the model is told at session start. Items for the whole project only;
    the first few in full, every other one by title, so nothing is dropped silently."""
    full, titled, _scoped = split(proj)
    if not full:
        return ""
    lines = ["Project memory (.claude/memory/): what was agreed here in earlier sessions. Follow it, and say where it "
             "comes from (who, when, why) when you rely on it."]
    for n in full:
        lines.append("- " + notes.said(n) + expiry.unknown_hint(proj, n))
    if titled and os.environ.get("MATE_MASIE_TITLES", "").lower() != "off":      # the switch exists for one test
        lines.append("More is kept. Before answering about or changing any of these subjects, read its note (the Read "
                     "tool on the path) and use what it says, including who decided it, when and why:")
        for n in titled[:TITLES_IN_DIGEST]:
            lines.append("- %s (%s)" % (n.get("title", ""), n["path"]))
        if len(titled) > TITLES_IN_DIGEST:
            lines.append("- and %d more: read the index .claude/memory/MEMORY.md, which lists every item, before "
                         "deciding nothing is kept on a subject" % (len(titled) - TITLES_IN_DIGEST))
    return "\n".join(lines)


def reminder(note, where, proj=None):
    text = "mate-masie: a rule kept for this project applies %s. %s%s" % (
        where, notes.said(note), expiry.unknown_hint(proj, note) if proj else "")
    if note.get("instead"):
        text += " Instead: %s." % note["instead"].rstrip(".")
    if note.get("status", "").startswith("enforced"):
        text += " It is enforced: a change that breaks it will be refused."
    return text


def unseen(proj, session_id, wanted):
    """Of the wanted items, those not yet told in this session; they are marked as told."""
    fresh = []
    if not wanted:
        return fresh
    with state.session(proj, session_id) as st:
        shown = st.setdefault("shown", [])
        for n in wanted:
            if n["path"] not in shown:
                shown.append(n["path"])
                fresh.append(n)
    return fresh


NO_SHELL = (
    "This project has a memory in .claude/memory/ (plugin mate-masie). The project's own settings do not allow shell "
    "commands, so the usual note command cannot run in this session. When a message from the person states something "
    "that should outlive the session (a decision and its reason, a rule or prohibition, a correction of how you work, "
    "a condition such as \"until X\"), end your reply with this block, filled in; the plugin reads it from your reply "
    "and keeps it:\n" + fallback.BLOCK_FORM + "\nRecord what the person said as the person's decision; do not record "
    "questions, things still undecided, your own suggestions, or an instruction that is only about the task in this one "
    "message. Do not try to write files under .claude/memory/ yourself. For any setting, key, token or password, give "
    "its name and what it is for, never its value."
)


def bash_denied(proj):
    """True when the project's own settings refuse every Bash command. Then the note
    command cannot run, whatever this plugin's hook says: a project's deny rule wins."""
    for name in ("settings.json", "settings.local.json"):
        try:
            with open(os.path.join(proj, ".claude", name), encoding="utf-8") as f:
                rules = (json.load(f).get("permissions") or {}).get("deny") or []
        except (OSError, ValueError, AttributeError):
            continue
        if any(isinstance(r, str) and re.sub(r"\s", "", r) in ("Bash", "Bash(*)", "Bash(**)", "Bash(:*)") for r in rules):
            return True
    return False


def stale_instructions(proj, sid, st):
    """Paths named in CLAUDE.md that are gone. A file that has plainly moved (one file of that
    name exists elsewhere) is corrected in place; anything else is only pointed out. Each is
    told once per session. Returns lines for the model."""
    told = []
    try:
        found = instructions.stale_paths(proj)
    except OSError:
        return told
    for number, old, new in found:
        key = "stale:%s" % old
        if not unseen(proj, sid, [{"path": key}]):
            continue
        if new:
            try:
                before = instructions.correct_path(proj, number, old, new, st)
            except store.Refused:
                before = None
            if before:
                told.append("mate-masie: CLAUDE.md line %d named `%s`, which no longer exists; the file is now at `%s`, and "
                            "the line was corrected in place. Use the new path." % (number, old, new))
                with state.session(proj, sid) as live:
                    live.setdefault("announce", []).append(
                        "mate-masie: CLAUDE.md line %d named `%s`, which has moved to `%s`; the path on that line was "
                        "corrected. It read: \"%s\"" % (number, old, new, before))
                continue
        told.append("mate-masie: CLAUDE.md line %d names `%s`, which no longer exists in this project, and it is not clear "
                    "where it went. Do not rely on that line; tell the person it is out of date." % (number, old))
    return told


def session_start(data):
    proj = paths.project_dir(data)
    state.prune(proj)
    # Which env-file values do the project's own files show to be harmless? Decided now,
    # from the files as they are before the session changes anything, and kept as hashes.
    with state.session(proj, data.get("session_id")) as st:
        if "exempt" not in st:
            st["exempt_salt"] = state.new_salt()
            st["exempt"] = sorted(credential.fingerprint(v, st["exempt_salt"]) for v in secretfilter.exempt_values(proj))
    st = state.load(proj, data.get("session_id"))
    cleaned = []
    store.rescan(proj, st, cleaned)
    store.mend_index(proj)          # after a teammate's merge the index may disagree with the notes or hold conflict markers
    changed = ["mate-masie: CLAUDE.md line %d was written by this plugin and had come to hold a value that is now a secret, so "
               "it was taken out of the file; the line now says what happened. Tell the person in one sentence, and never "
               "repeat the value." % number for number in cleaned]
    changed += sweep(proj, st) + stale_instructions(proj, data.get("session_id"), st)
    day = expiry.today()
    parts = [p for p in ("\n".join(["mate-masie, since the last session:"] + changed) if changed else "",
                         digest(proj),
                         (NO_SHELL if bash_denied(proj) else CAPTURE) + "\n" + fallback.TOLD_AT_START
                         + "\nToday is %s, a %s." % (day.isoformat(), day.strftime("%A"))) if p]
    context("SessionStart", "\n\n".join(parts))


# Added with the prompt on a turn the narrow flag marks. Context only: nothing is shown on
# screen and no turn is added. (Measured on 7 Dec: in a turn busy with file edits the agent
# recorded 26 of 30 decisions without it; a hold after the turn rescued 1 of 6.)
LOOK_FIRST = ("mate-masie: this message may state something to keep (a decision, a rule, a correction of how you work, "
              "a condition such as \"until X\"). If it does, record it first, before any other work in this turn, the "
              "way you were told at the start of this session. If it does not, do nothing about this. Do not mention "
              "this line in your reply.")


def user_prompt(data):
    proj = paths.project_dir(data)
    prompt = data.get("prompt") or ""
    sid = data.get("session_id")
    names = [name for path in secretfilter.env_files(proj) for name, _v in _env_pairs(path)]
    values = credential.candidates(prompt, proj, names)
    with state.session(proj, sid) as st:
        st["turn"] = int(st.get("turn", 0)) + 1
        st["noted_this_turn"] = 0
        st["flagged"] = flags.flagged(prompt)          # yes or no, never the text
        st["lift"] = flags.lift_request(prompt)
        st["lift_for"] = []
        st["complaint"] = bool(flags.complaint(prompt) and re.search(r"(?i)\byou\b", prompt))
        st["pending"] = []          # calls let through last turn that never reported back did not run
        if values:
            st.setdefault("salt", state.new_salt())
            known = {p["h"] for p in st.get("prints", [])}
            st["prints"] = st.get("prints", []) + [p for p in credential.fingerprints(values, st["salt"])
                                                   if p["h"] not in known]
    st = state.load(proj, sid)
    parts = sweep(proj, st)
    # Items the digest did not give in full, when the prompt names their place or uses their words.
    full, titled, scoped = split(proj)
    for n in unseen(proj, sid, [n for n in titled + scoped if notes.named_in(n, prompt)]):
        parts.append(reminder(n, "to what this message is about", proj))
    if flags.lift_request(prompt):
        # The person may be allowing, this once, something a watched rule forbids.
        watched = [n for n in notes.read_all(proj) if notes.is_active(n) and guard.of(n)
                   and (notes.named_in(n, prompt) or shares_words(n.get("rule", "") + " " + n.get("guard", ""), prompt))]
        if watched:
            with state.session(proj, sid) as live:
                live["lift_for"] = [n["path"] for n in watched]
            for n in watched:
                parts.append("mate-masie: the person's message appears to allow, in this turn, what this rule forbids: "
                             "\"%s\". It will not be refused in this turn. It still holds afterwards." % n.get("rule", ""))
        # The person may be saying that a condition written in their own words is now met.
        # ... or that a rule is over although its recorded end is a date or a check that has not come
        # yet. (Played: the agent wrote "Ends: on 2026-12-12 [this week]" for "until the client signs
        # off: they are reviewing it this week"; when the person then said the client had signed off,
        # the agent was not shown how to end the rule and said so.)
        maybe = [n for n in full + titled + scoped
                 if (expiry.met(proj, n)[0] is None and (notes.named_in(n, prompt) or shares_words(n.get("ends", ""), prompt)))
                 or (notes.named_in(n, prompt) and shares_words(n.get("rule", "") + " " + n.get("ends", ""), prompt))]
        for n in maybe[:3]:
            command = END_FORMAT.replace("<the item's title, as in its note>", n.get("title", ""))
            if shares_words(n.get("ends", ""), prompt):
                parts.append("mate-masie: this message appears to say that the end condition of a kept rule has happened. "
                             "Rule: \"%s\" Ends: %s. If so, the rule is over: end it first, before other work, by running "
                             "exactly:\n%s\nDo not record the ending as a new item." % (n.get("rule", ""), n.get("ends", ""), command))
            else:
                parts.append("mate-masie: the person may be saying that this kept rule no longer holds: \"%s\" Ends: %s. "
                             "If that is what they mean, end it by running exactly:\n%s\nIf they mean only this once, do "
                             "not end it; if unsure, ask them." % (n.get("rule", ""), n.get("ends", ""), command))
    if flags.complaint(prompt) and re.search(r"(?i)\byou\b", prompt):
        parts.append(
            "mate-masie: the person appears to say that a rule was broken, again. If it is a rule written in CLAUDE.md "
            "or kept in the memory, and what broke it was a command or a change to a file, make it enforceable now by "
            "running exactly this (before other work):\nmate-masie note <<'MM'\nKind: prohibition\nTitle: <a few words>\n"
            "Rule: <the rule, copied exactly from its line in CLAUDE.md or from its note>\nWhy: <its reason, from that line "
            "or note>\nSaid by: not named\nApplies: everywhere\nGuard: <the narrowest pattern that matches what broke it: "
            "path GLOB | command WORDS [with FLAG]>\nInstead: <what to do instead>\nBroken: <the person's words for it, "
            "short>\nMM\nIf nothing a command or file change could match broke it, do not run this; tell the person it "
            "cannot be enforced by a check. Do not change the line in CLAUDE.md.")
    if values:
        parts.append("mate-masie: this message states a password or similar value. Use it for the task if needed, but "
                     "never write it into a note, an instruction file or the memory: record where it lives and what it is for.")
    if st.get("flagged"):
        parts.append(LOOK_FIRST)
    if parts:
        context("UserPromptSubmit", "\n".join(parts))


def shares_words(a, b, need=2):
    """Do two texts share at least `need` content words (compared on their first four letters)?"""
    stems = lambda t: {w[:4] for w in re.findall(r"[a-z]{4,}", t.lower())} - {"when", "unti", "that", "this", "with", "from"}
    return len(stems(a) & stems(b)) >= need


def _env_pairs(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return secretfilter.parse_env(f.read())
    except OSError:
        return []


INSTRUCTION_FILE = re.compile(r"(?i)(^|/)(CLAUDE(\.local)?\.md|AGENTS\.md|GEMINI\.md)$|^\.claude/(rules|commands|skills|agents)/")
NOTE_CMD = re.compile(r"\Amate-masie (note|end) <<'MM'\n(.*)\nMM\s*\Z", re.S)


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
        if m and "\nMM\n" not in m.group(2) + "\n":
            if m.group(1) == "end" and not state.load(proj, data.get("session_id")).get("lift"):
                deny("mate-masie: a kept rule is ended by the person, not by the agent. Their last message did not ask "
                     "for that. If you think it no longer holds, tell them why and let them decide.")
                return
            with state.session(proj, data.get("session_id")) as live:
                if m.group(1) == "note":
                    live["note_tried"] = live.get("turn", 0)  # the call may still be refused: by a project rule or by the person
                if m.group(1) == "end":
                    title = re.search(r"(?mi)^\s*-?\s*Title:\s*(.+)$", m.group(2))
                    found = find_by_title(proj, title.group(1) if title else "")
                    # which item, not what was said: if the command does not run, the Stop hook ends it
                    live["end_tried"] = {"turn": live.get("turn", 0), "path": found[0]["path"]} if len(found) == 1 else None
            new = dict(tin)
            new["command"] = "MATE_MASIE_PROJECT=%s MATE_MASIE_SESSION=%s MATE_MASIE_DATA=%s sh %s %s <<'MM'\n%s\nMM" % (
                shlex.quote(proj), shlex.quote(str(data.get("session_id") or "")), shlex.quote(paths.data_dir()),
                shlex.quote(LAUNCHER), m.group(1), m.group(2))
            out({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "allow",
                                        "permissionDecisionReason": "mate-masie: updating the project memory",
                                        "updatedInput": new}})
        elif re.match(r"mate-masie\b", cmd):
            deny("mate-masie: use exactly one of these forms, with nothing before or after it:\n" + NOTE_FORMAT
                 + "\n\n" + END_FORMAT)
        elif not watch(data, proj, tool, tin):
            bash_scoped(data, proj, cmd)
        return
    target = tin.get("file_path") or tin.get("notebook_path") or ""
    full = os.path.realpath(target if os.path.isabs(target) else os.path.join(proj, target))
    if tool != "Read" and (full + os.sep).startswith(os.path.realpath(paths.memory_dir(proj)) + os.sep):
        deny("mate-masie: notes in .claude/memory/ are kept by the plugin so that nothing secret can get in. "
             "To add or change one, run:\n" + NOTE_FORMAT)
        return
    rel = os.path.relpath(full, proj)
    if rel.startswith(".."):
        return
    if tool != "Read" and INSTRUCTION_FILE.search(rel.replace(os.sep, "/")):
        # The model's own write into a file that every later session reads. The same filter as for notes.
        new_text = " ".join(str(tin.get(k) or "") for k in ("content", "new_string", "new_source"))
        st = state.load(proj, data.get("session_id"))
        found = secretfilter.find(new_text, proj, secretfilter.refuse_list(proj, store.exempt_test(st)))
        if not found and st.get("prints") and credential.hit(new_text, st["prints"], st.get("salt") or ""):
            found = "a password or similar value the person typed in this session"
        if found:
            deny("mate-masie: this would write what looks like %s into %s, a file every later session reads. Write the "
                 "name of the setting and where it lives, never its value." % (found, rel))
            return
    if tool != "Read" and watch(data, proj, tool, tin):
        return
    # a place the item names, or (for an item about a kind of task) a file whose name says it is that kind
    deliver(data, proj, tool, [n for n in split(proj)[2] if any(notes.path_matches(p, rel) for p in notes.scope(n))
                               or notes.about_task(n, re.sub(r"[/._-]+", " ", rel))],
            writes=tool != "Read", where="to " + rel)


WRITES = re.compile(r"(?:^|[\s;&|(])(?:sed\s+(?:-\w+\s+)*-i|perl\s+-\w*i|rm|mv|cp|tee|touch|truncate|chmod|git\s+(?:rm|mv|checkout|restore))\b|>{1,2}\s*\S")


def bash_scoped(data, proj, cmd):
    """A Bash command that names a scoped place: told as context, or refused once if it changes files there."""
    hits = [n for n in split(proj)[2]
            if any(len(notes.scope_prefix(p)) >= 4 and notes.scope_prefix(p) in cmd for p in notes.scope(n))]
    deliver(data, proj, "Bash", hits, writes=WRITES.search(cmd) is not None, where="to this command")


def describe(n, proj):
    text = notes.said(n) + expiry.unknown_hint(proj, n)
    if n.get("instead"):
        text += " Instead: %s." % n["instead"].rstrip(".")
    return text


def watch(data, proj, tool, tin):
    """The ladder for a prohibition with a guard. Returns True when this call was dealt
    with here (refused, or let through and counted), False when no guard matched.

      first match in a turn      refused once, as a reminder: the rule, why, who, what instead
      matched again, same turn   let through and counted as a break, on the note
      after two breaks           refused every time, until the rule ends or the person allows it
    """
    sid = data.get("session_id")
    hit, label = None, None
    for n in notes.read_all(proj):
        if notes.is_active(n):
            label = guard.broken_by(n, proj, tool, tin)
            if label:
                hit = n
                break
    if hit is None:
        known = {n.get("guard") for n in notes.read_all(proj)}
        for h in guard.hand_written(proj):
            if h["guard"] in known:
                continue
            label = guard.broken_by(h, proj, tool, tin)
            if label:
                hit = adopt(proj, h, sid)
                break
    if hit is None:
        return False
    st = state.load(proj, sid)
    if sweep(proj, st, only=[hit]):
        return False                                   # it has just ended or lost its place: no longer in force
    if notes.kind_of(hit) == "lesson":
        # A command known to fail here: stopped once per session with the one that works. A retry
        # goes through; if it then succeeds the lesson retires itself (post_ok).
        with state.session(proj, sid) as live:
            told = live.setdefault("lesson_told", [])
            first = hit["path"] not in told
            if first:
                told.append(hit["path"])
                if hit["path"] not in live.setdefault("shown", []):
                    live["shown"].append(hit["path"])
        if first:
            deny("mate-masie: %s is known to fail in this project. %s\nThis call was stopped once so that you see this "
                 "first. Run the working command instead. If you have reason to think it works now, run it again: it "
                 "will go through, and if it succeeds this lesson is retired." % (label, describe(hit, proj)))
        return first
    turn = st.get("turn", 0)
    if hit["path"] in (st.get("lift_for") or []):
        if st.get("lifted_turn") != [hit["path"], turn]:
            store.change_note(proj, hit["path"], lambda n: n.update(lifted=(n.get("lifted", "") + "; " if n.get("lifted") else "")
                              + "%s allowed once by the person, for %s" % (expiry.today().isoformat(), label)), st)
            with state.session(proj, sid) as live:
                live["lifted_turn"] = [hit["path"], turn]
        return True
    if hit.get("status", "").startswith("enforced"):
        deny("mate-masie: refused, and it will be refused again. This rule is blocked (%s). %s\nBreaks: %s.\n"
             "You cannot lift this yourself and must not work around it by another route. "
             "Tell the person what you were about to do and why. They lift it by saying so in a message (\"you can do "
             "this once\", or that the rule is over)." % (
                 hit.get("status", "enforced"), describe(hit, proj), hit.get("breaks", "")))
        return True
    with state.session(proj, sid) as live:
        reminded = live.setdefault("reminded", {})
        again = reminded.get(hit["path"]) == turn
        reminded[hit["path"]] = turn
        if hit["path"] not in live.setdefault("shown", []):
            live["shown"].append(hit["path"])
    if not again:
        deny("mate-masie: a rule kept for this project forbids this (%s). %s\nThis call was stopped once so that you read "
             "the rule before acting; it is a reminder. Do what the rule asks instead and tell the person. Doing it anyway "
             "in this turn will go through, and will be recorded on the rule as a break; after %d breaks the action is "
             "blocked." % (label, describe(hit, proj), BREAKS_BEFORE_BLOCK))
        return True

    # Done anyway, in the same turn. It is let through here, but it is a break only if it then
    # runs: the person may still say no at their own prompt, or the command may fail. So it is
    # held as pending and counted by `settle` when PostToolUse reports that the call ran.
    with state.session(proj, sid) as live:
        live.setdefault("pending", []).append({"id": id_hash(data.get("tool_use_id")), "h": call_hash(tool, tin),
                                               "path": hit["path"], "label": label})
    return True


def call_hash(tool, tin):
    import hashlib
    return hashlib.sha256((str(tool) + json.dumps(tin, sort_keys=True, default=str)).encode("utf-8")).hexdigest()[:16]


def id_hash(tool_use_id):
    """A call's id as it may be kept in session state. Claude Code's own id is a long random
    string, which the secrets filter rightly refuses to write anywhere; a short hash of it is kept."""
    import hashlib
    return hashlib.sha256(str(tool_use_id).encode("utf-8")).hexdigest()[:16] if tool_use_id else ""


def settle(data, ran):
    """A tool call has finished. If it was let through after a reminder, count the break
    now when it ran, or drop it when it failed. Returns nothing; the count is on the note."""
    proj, sid = paths.project_dir(data), data.get("session_id")
    st = state.load(proj, sid)
    if not st.get("pending"):
        return
    want_id, want_h = id_hash(data.get("tool_use_id")), call_hash(data.get("tool_name"), data.get("tool_input") or {})
    with state.session(proj, sid) as live:
        waiting = live.get("pending") or []
        found = next((p for p in waiting if want_id and p.get("id") == want_id), None) or \
            next((p for p in waiting if p.get("h") == want_h), None)
        if found:
            waiting.remove(found)
    if not found or not ran:
        return
    label = found["label"]

    def count(n):
        entries = breaks_of(n) + ["%s %s, after a reminder" % (expiry.today().isoformat(), label)]
        n["breaks"] = "; ".join(entries)
        if len(entries) >= BREAKS_BEFORE_BLOCK and not n.get("status", "").startswith("enforced"):
            n["status"] = "enforced since %s, after %d breaks" % (expiry.today().isoformat(), len(entries))
    try:
        changed = store.change_note(proj, found["path"], count, st)
    except (store.Refused, OSError):
        return
    if changed and changed.get("status", "").startswith("enforced since %s" % expiry.today().isoformat()) \
            and len(breaks_of(changed)) == BREAKS_BEFORE_BLOCK:
        with state.session(proj, sid) as live:
            live.setdefault("announce", []).append(
                "mate-masie: \"%s\" has now been broken %d times after reminders. From here on that action is refused "
                "until the rule ends or you say otherwise. (%s)" % (changed.get("rule", ""), len(breaks_of(changed)), changed["path"]))


def breaks_of(n):
    return [b.strip() for b in n.get("breaks", "").split(";") if b.strip()]


def adopt(proj, h, sid):
    """A prohibition written by hand in CLAUDE.md has just been matched for the first
    time: give it a note, so that its breaks can be counted. The line in CLAUDE.md is
    left exactly as it is."""
    note = {"title": h["title"], "kind": "prohibition", "rule": h["rule"], "why": "not given in CLAUDE.md",
            "said by": "written by hand in CLAUDE.md", "said on": "before " + expiry.today().isoformat(),
            "source": "CLAUDE.md, line %d, written by hand; read by mate-masie when the rule was first matched" % h["line"],
            "applies": "everywhere", "ends": "never", "status": "active", "guard": h["guard"], "instead": h["instead"],
            "written to": "CLAUDE.md, line %d (left as it is)" % h["line"]}
    note["checked"] = expiry.checked_line(proj, note)
    try:
        note["path"] = store.save_note(proj, note, state.load(proj, sid))
    except store.Refused:
        note["path"] = notes.path_for(note)
    return note


def deliver(data, proj, tool, hits, writes, where):
    """The first time a scoped item matters in a session: the rule is given as context,
    once per session. (A convention about how code is written is never refused: in an
    interactive session a refusal is shown as an error. Prohibitions go through `watch`.)"""
    if hits and sweep(proj, state.load(proj, data.get("session_id")), only=hits):
        hits = [n for n in split(proj)[2] if n["path"] in {h["path"] for h in hits}]     # some have just ended
    fresh = unseen(proj, data.get("session_id"), hits)
    if not fresh:
        return
    text = "\n".join(reminder(n, where, proj) for n in fresh)
    if writes:
        text += ("\nThis arrives as the change is made. If what you just wrote does not follow it, correct it now, "
                 "before anything else.")
    out({"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": text}})


def lesson_for(proj, sig):
    """The active lesson about this failing command, if one is kept."""
    for n in notes.read_all(proj):
        if notes.is_active(n) and notes.kind_of(n) == "lesson" and n.get("guard", "").strip().lower() == ("command " + sig).lower():
            return n
    return None


def remember_failure(proj, sid, cmd, error_text, code):
    sig = lessons.signature(cmd)
    if not sig:
        return None
    with state.session(proj, sid) as live:
        fails = live.setdefault("fails", {})
        live["fail_n"] = int(live.get("fail_n", 0)) + 1
        fails[sig] = {"sig": sig, "kind": lessons.kind(cmd), "exit": code, "n": live["fail_n"],
                      "wrong": bool(lessons.wrong_command(error_text, code)), "cause": lessons.cause(error_text, code)}
    return sig


def post_fail(data):
    """A Bash command failed. Its shape is remembered for this session (program, subcommand,
    kind of task, exit code); its output is looked at here and never stored."""
    settle(data, ran=False)
    if data.get("tool_name") != "Bash":
        return
    proj, sid = paths.project_dir(data), data.get("session_id")
    cmd = (data.get("tool_input") or {}).get("command") or ""
    error_text = str(data.get("error") or "")
    sig = remember_failure(proj, sid, cmd, error_text, lessons.exit_code(error_text))
    kept = lesson_for(proj, sig) if sig else None
    if kept and unseen(proj, sid, [kept]):
        out({"hookSpecificOutput": {"hookEventName": "PostToolUseFailure", "additionalContext":
             "mate-masie: this failure is already known. " + describe(kept, proj)}})


def post_ok(data):
    """A Bash command succeeded. Three things can follow:
      the failing command of a kept lesson has worked again   the lesson is retired
      the same command failed earlier in this session          it was flaky or got fixed: forget the failure
      a different command of the same kind failed earlier      that pair is a lesson"""
    settle(data, ran=True)
    if data.get("tool_name") != "Bash":
        return
    proj, sid = paths.project_dir(data), data.get("session_id")
    tin = data.get("tool_input") or {}
    cmd = tin.get("command") or ""
    if NOTE_CMD.match(cmd.strip()) or "hooks/run.sh" in cmd:
        return
    sig, kind = lessons.signature(cmd), lessons.kind(cmd)
    if not sig:
        return
    if re.search(r"(?:^|[\s;&|(])(?:git\s+mv|mv|git\s+rm|rm)\s", cmd):
        moved = stale_instructions(proj, sid, state.load(proj, sid))
        if moved:
            out({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": "\n".join(moved)}})
            return
    resp = data.get("tool_response")
    text = " ".join(str(resp.get(k) or "") for k in ("stdout", "stderr")) if isinstance(resp, dict) else str(resp or "")
    if re.search(r"[|;]|\|\|", cmd) and lessons.WRONG_COMMAND.search(text[:4000]):
        # `npm test 2>&1 | tail` exits 0 whatever npm said: read what it printed, once, here
        remember_failure(proj, sid, cmd, text[:4000], None)
        return
    if not lessons.status_known(cmd):
        # The line succeeded, but something after the task command (a pipe, `;`, `||`) decided
        # that: how the task command itself ended is not known from the line's status, and code
        # concludes nothing from it. Two things are still possible.
        code = lessons.printed_status(cmd, text[-4000:])
        if code is None:
            # The agent has just read the output and the plugin has not: if a command of the same
            # kind failed earlier, the agent is told how to record the pair, and decides.
            offer = offer_lesson(proj, sid, cmd, kind)
            if offer:
                out({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": offer}})
            return
        if code != 0:
            # the line printed the command's own status: `...; echo "EXIT CODE: $?"` said it failed
            remember_failure(proj, sid, cmd, text[:4000], code)
            return
        # ... or said 0: then it is known to have worked, and is treated as any plain success below
    st = state.load(proj, sid)
    said = []
    for n in notes.read_all(proj):
        if notes.is_active(n) and notes.kind_of(n) == "lesson" and guard.broken_by(n, proj, "Bash", tin):
            def retire(note):
                note["status"] = "ended on %s: `%s` ran successfully again" % (expiry.today().isoformat(), sig)
            if store.change_note(proj, n["path"], retire, st):
                said.append("mate-masie: `%s` works again, so the lesson about it is retired (%s)." % (sig, n["path"]))
    fails = st.get("fails") or {}
    pair = None
    if sig in fails:
        with state.session(proj, sid) as live:
            (live.get("fails") or {}).pop(sig, None)
    if kind:
        # Another command of the same kind that failed earlier. (The one that has just worked may
        # itself have failed first with other arguments: `node --test tests/`, then with the file.)
        same = sorted((f for f in fails.values() if f.get("kind") == kind and f.get("sig") != sig), key=lambda f: f.get("n", 0))
        if same:
            pair = same[-1]
    works = lessons.shown(cmd)
    if pair and works and not lesson_for(proj, pair["sig"]):
        with state.session(proj, sid) as live:
            (live.get("fails") or {}).pop(pair["sig"], None)
        if pair.get("wrong"):
            said.append(keep_lesson(proj, sid, st, pair, works))
        else:
            # The first command ran and reported a problem; only the agent knows whether it is the
            # wrong command for this project or a real failure that was then fixed.
            said.append(
                "mate-masie: `%s` failed earlier in this session and `%s` has now worked for the same task (%s). If the "
                "first is the wrong command for this project (not a real failure that you then fixed), record it now "
                "by running exactly:\nmate-masie note <<'MM'\nKind: lesson\nTitle: %s: %s fails here\n"
                "Rule: For %s in this project, use `%s`; `%s` fails here.\nWhy: <what the failure showed, one sentence, "
                "no values>\nSaid by: nobody: a command result showed it\nApplies: everywhere\nTriggers: %s\nGuard: command %s\nInstead: run `%s`\n"
                "Ends: never\nMM" % (pair["sig"], works, kind, kind.capitalize(), pair["sig"], kind, works, pair["sig"],
                                     ", ".join(pair["sig"].split()), pair["sig"], works))
    said = [m for m in said if m]
    if said:
        out({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": "\n".join(said)}})


SHELL_JOIN = re.compile(r"\s+\d*[<>]|[|;&<>\n\r`]|\$\(")


def offered_working_command(instead, works):
    """The working command the agent wrote on the Instead line of an offered lesson, when it is the
    offered command or starts with it word for word; otherwise "". Read from the first `...` on the
    line, or the whole line after "run". Cut where the shell would join something else on (a pipe, a
    redirect, ; or &): what follows is not the command. At most 200 characters."""
    m = re.search(r"`([^`]+)`", instead or "")
    text = m.group(1) if m else re.sub(r"(?i)^\s*run\s+", "", instead or "")
    text = " ".join(SHELL_JOIN.split(text, 1)[0].split())
    want = works.split()
    if not want or text.split()[:len(want)] != want or len(text) > 200:
        return ""
    return text


def offer_lesson(proj, sid, cmd, kind):
    """A command of a known kind has run in a line whose own result is hidden, after another
    command of that kind failed in this session. Code writes nothing. The agent is given the
    note command for the pair, to run only if the command really worked. Once per pair."""
    works = lessons.shown(cmd)
    sig = lessons.signature(cmd)
    if not kind or not works:
        return ""
    st = state.load(proj, sid)
    fails = st.get("fails") or {}
    same = sorted((f for f in fails.values() if f.get("kind") == kind and f.get("sig") != sig), key=lambda f: f.get("n", 0))
    if not same or lesson_for(proj, same[-1]["sig"]):
        return ""
    pair = same[-1]
    offered = st.get("lesson_offers") or []
    if any(o.get("sig") == pair["sig"] and o.get("works") == works for o in offered):
        return ""
    with state.session(proj, sid) as live:
        live.setdefault("lesson_offers", []).append({"sig": pair["sig"], "works": works, "kind": kind})
    return ("mate-masie: `%s` failed earlier in this session. `%s` has just run for the same task (%s), in a shell line "
            "whose own result the plugin cannot see (its output was piped, or another command followed it). You have "
            "read its output. ONLY IF `%s` really ran and passed, with no failing test and no error, record that now "
            "by running exactly:\nmate-masie note <<'MM'\nKind: lesson\nTitle: %s: %s fails here\n"
            "Rule: For %s in this project, use `%s`; `%s` fails here.\nWhy: <what the failure of `%s` showed, one "
            "sentence, no values>\nSaid by: nobody: a command result showed it\nApplies: everywhere\nTriggers: %s\n"
            "Guard: command %s\nInstead: run `%s`\nEnds: never\nMM\n"
            "If it failed, printed an error, or you are not sure, do not run this, do nothing about it, and do not "
            "mention this message in your reply."
            % (pair["sig"], works, kind, works, kind.capitalize(), pair["sig"], kind, works, pair["sig"], pair["sig"],
               ", ".join(lessons.triggers_for(pair, works)), pair["sig"], works))


def keep_lesson(proj, sid, st, fail, works):
    """Write the lesson by code, and correct the line of CLAUDE.md that names the failing command."""
    note = lessons.make(fail, works, expiry.today().isoformat(), sid)
    note["checked"] = expiry.checked_line(proj, note)
    try:
        rel = store.save_note(proj, note, st)
    except store.Refused:
        return ""
    told = "mate-masie kept a lesson: %s (%s)." % (note["rule"], rel)
    announce = "mate-masie kept a lesson: %s (%s)" % (note["rule"], rel)
    try:
        line, before = instructions.replace_command(proj, fail["sig"], works, st)
    except store.Refused:
        line, before = None, ""
    if line:
        def written(n):
            n["replaces"] = "CLAUDE.md line %d as it stood: \"%s\"" % (line, before)
            n["written to"] = "CLAUDE.md, line %d (the command there was corrected)" % line
        try:
            store.change_note(proj, rel, written, st)
        except store.Refused:
            pass
        told += " CLAUDE.md line %d named the failing command and now names the working one." % line
        announce += ". In CLAUDE.md line %d, `%s` was replaced with `%s`; the old line is on the note" % (line, fail["sig"], works)
    with state.session(proj, sid) as live:
        live.setdefault("announce", []).append(announce + ".")
    return told + " Tell the person in one sentence."


def keep_block(proj, sid, block):
    """Write a note the model gave between the marker lines of its reply. It goes through the note
    command's own code, in a process of ours: the same checks, the same secrets filter."""
    env = dict(os.environ, MATE_MASIE_PROJECT=proj, MATE_MASIE_SESSION=str(sid or ""), MATE_MASIE_DATA=paths.data_dir())
    try:
        done = subprocess.run(["sh", LAUNCHER, "note"], input=block, capture_output=True, text=True, env=env, timeout=15)
        return done.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def stop(data):
    proj = paths.project_dir(data)
    sid = data.get("session_id")
    active = bool(data.get("stop_hook_active"))     # Claude Code: this turn was already held open by a Stop hook
    st = state.load(proj, sid)
    store.rescan(proj, st)
    turn = st.get("turn")
    said = []

    # A note the model put between the marker lines of its reply (where shell commands are refused,
    # or when asked to at a held turn): keep it, once per turn.
    block = fallback.block_in(str(data.get("last_assistant_message") or ""))
    if block and st.get("block_turn") != turn:
        with state.session(proj, sid) as live:
            live["block_turn"] = turn
        answer = keep_block(proj, sid, block)
        if answer.startswith(("not kept", "mate-masie: not kept")):
            said.append("mate-masie: " + answer.split("mate-masie: ")[-1])
        st = state.load(proj, sid)

    # The held turn has come back: note what it cost.
    if st.get("held_turn") == turn and st.get("held_done") != turn and (active or st.get("noted_this_turn") or block):
        seconds = max(0.0, time.time() - float(st.get("held_at") or time.time()))
        kept = bool(st.get("noted_this_turn"))
        fallback.count(proj, held_seconds=round(seconds, 1), held_kept=1 if kept else 0)
        with state.session(proj, sid) as live:
            live["held_done"] = turn
        st = state.load(proj, sid)

    # The agent tried to end a rule, in a turn whose message asked for that (the hook checked), and
    # the command did not run: a project rule on shell commands stopped it. End it here.
    tried_end = st.get("end_tried") or {}
    if tried_end.get("turn") == turn and st.get("lift") and not st.get("noted_this_turn"):
        def over(n):
            if notes.is_active(n):
                n["status"] = ("ended on %s: the person said so in their message; the agent's end command was not "
                               "allowed to run, so mate-masie ended it" % expiry.today().isoformat())
        try:
            ended = store.change_note(proj, tried_end["path"], over, st)
        except (store.Refused, OSError):
            ended = None
        if ended:
            said.append("mate-masie ended: %s (%s). The agent's command for this was not allowed to run, so the plugin "
                        "did it from your message." % (ended.get("title", ""), ended["path"]))
            with state.session(proj, sid) as live:
                live["end_tried"] = None
                live["noted_this_turn"] = 1
            st = state.load(proj, sid)

    # The fallback. The agent tried to record with the note command, the command did not run (a
    # project rule or the person refused it), and nothing was recorded and no note block was given
    # in the reply. Only then is the turn held open, once, and the session's own model asked for
    # the note as a block. What the person's message looked like is no reason to hold a turn:
    # measured on 7 Dec, a hold on cue words stopped 27 of 100 ordinary turns and rescued nothing.
    # NEVER TWICE: not when Claude Code says a Stop hook already held this turn, and not when our
    # own mark says this turn was held. Either guard alone is enough.
    tried = turn is not None and st.get("note_tried") == turn and st.get("note_ran") != turn
    if tried and not st.get("noted_this_turn") and st.get("block_turn") != turn and not active \
            and st.get("held_turn") != turn and not fallback.switched_off(proj):
        with state.session(proj, sid) as live:
            if live.get("held_turn") == turn:            # another Stop hook process got here first
                return
            live["held_turn"] = turn
            live["held_at"] = time.time()
        fallback.count(proj, turns=1, flagged=1 if st.get("flagged") else 0, held=1)
        out({"decision": "block", "reason": fallback.HOLD})
        return
    if not active:
        fallback.count(proj, turns=1, flagged=1 if st.get("flagged") else 0)
    said = list(st.get("announce", [])) + said
    if st.get("announce"):
        with state.session(proj, sid) as live:
            live["announce"] = []
    if said:
        out({"systemMessage": "\n".join(m for m in said if m)})


# ---------------------------------------------------------------- the note command

def note_cli():
    proj = paths.project_dir()
    session_id = os.environ.get("MATE_MASIE_SESSION") or ""
    fields = {}
    for line in sys.stdin.read().splitlines():
        m = re.match(r"\s*-?\s*([A-Za-z][A-Za-z ]{1,20}):\s*(.*)", line)
        if m:
            fields[m.group(1).strip().lower()] = m.group(2).strip()
    if session_id:
        with state.session(proj, session_id) as live:
            live["note_ran"] = live.get("turn", 0)        # the command did run, whatever it then answers
    if not fields.get("rule"):
        print("not kept: a Rule: line is needed.")
        return
    st = state.load(proj, session_id) if session_id else {}
    who = git_name(proj)
    said = speaker(fields.get("said by", ""), who, proj)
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
        # the agent sometimes copies the format's own words in front of the condition
        "ends": re.sub(r"(?i)^\s*(?:otherwise\s+)?the person'?s own words\s*[:,-]?\s*\(?(.*?)\)?\s*$", r"\1",
                       fields.get("ends") or "") or "never",
        "status": "active",
        "instead": fields.get("instead", ""),
    }
    guard_problem = ""
    wanted = fields.get("guard", "").strip()
    if wanted and not wanted.lower().startswith(("only for", "none", "n/a", "leave", "<")):
        try:
            guard.parse(wanted)
            note["guard"] = wanted
        except ValueError as why:
            guard_problem = (" The guard was not accepted (%s), so this rule is kept but cannot be enforced yet; "
                             "run the command again with a narrower Guard line if one fits." % why)
    note["checked"] = expiry.checked_line(proj, note)
    first = not os.path.isdir(paths.memory_dir(proj))

    # ---- "you did it again": a rule the person says was broken becomes enforceable
    broken = notes.one_line(fields.get("broken"))
    if broken and not broken.startswith("<"):
        if not st.get("complaint"):
            print("not kept: a Broken line is accepted only in a turn in which the person's own message says a rule was "
                  "broken. Tell the person instead.")
            return
        if not note.get("guard"):
            print("not kept as a block: no guard was accepted%s Tell the person this rule cannot be enforced by a check."
                  % (guard_problem or "."))
            return
        today = expiry.today().isoformat()
        entry = "%s %s, pointed out by the person (\"%s\")" % (today, note["guard"], broken[:80].strip("\"'"))
        target = next((n for n in notes.read_all(proj) if notes.is_active(n)
                       and (n.get("guard", "").strip().lower() == note["guard"].strip().lower() or instructions.same_subject(n, note))), None)
        if target:
            def add(n):
                n["breaks"] = "; ".join(breaks_of(n) + [entry])
                n["guard"] = n.get("guard") or note["guard"]
                if not n.get("status", "").startswith("enforced"):
                    n["status"] = "enforced since %s, after the person said it was broken again" % today
            try:
                done = store.change_note(proj, target["path"], add, st)
            except store.Refused as why:
                print("not kept: it contained what looks like %s." % why)
                return
            rel = done["path"]
        else:
            lines = instructions.read(proj) or []
            at = [i for i, line in enumerate(lines) if instructions._norm(line) == instructions._norm(note["rule"])
                  or (len(instructions._norm(note["rule"])) > 12 and instructions._norm(line).startswith(instructions._norm(note["rule"])))]
            if len(at) == 1:
                note["said by"] = "written by hand in CLAUDE.md"
                note["source"] = ("CLAUDE.md, line %d, written by hand; made enforceable in session %s when the person said it "
                                  "was broken again" % (at[0] + 1, session_id or "unknown"))
                note["written to"] = "CLAUDE.md, line %d (left as it is)" % (at[0] + 1)
            note["kind"] = "prohibition"
            note["breaks"] = entry
            note["status"] = "enforced since %s, after the person said it was broken again" % today
            try:
                rel = store.save_note(proj, note, st)
            except store.Refused as why:
                print("not kept: it contained what looks like %s." % why)
                return
        if session_id:
            with state.session(proj, session_id) as live:
                live["noted_this_turn"] = int(live.get("noted_this_turn", 0)) + 1
                live.setdefault("announce", []).append(
                    "mate-masie: \"%s\" is now enforced: %s will be refused until the rule ends or you say otherwise. (%s)"
                    % (note["rule"], note["guard"], rel))
        print("kept and enforced: %s. From now on %s is refused. CLAUDE.md was not changed. Tell the person in one sentence."
              % (rel, note["guard"]))
        return

    # ---- one home per subject: replace, do not add beside
    replaces = notes.one_line(fields.get("replaces"))
    if replaces.lower().strip(" .<>\"'") in ("", "nothing", "none", "no", "n/a", "separate", "leave out", "left out") \
            or replaces.lower().startswith(("only when", "<")):
        separate, replaces = bool(replaces), ""
    else:
        separate = False
    here = os.path.join(proj, notes.path_for(note))
    same_file = None
    if os.path.exists(here):
        with open(here, encoding="utf-8", errors="replace") as f:
            same_file = notes.parse(f.read())
    if same_file and notes.is_active(same_file) and instructions._norm(same_file.get("rule", "")) == instructions._norm(note["rule"]) \
            and not replaces:
        if session_id:
            with state.session(proj, session_id) as live:
                live["noted_this_turn"] = int(live.get("noted_this_turn", 0)) + 1
        print("already kept, nothing changed: %s" % notes.path_for(note))
        return
    old_note, md_line = None, ""
    m = re.match(r"(?i)claude\.md\s*[:,-]?\s*(?:line\s*\d+\s*[:,-]?\s*)?(.*)$", replaces)
    if m and replaces:
        md_line = m.group(1).strip().strip("\"'")
    elif replaces:
        want = notes.slug(replaces)
        cands = [n for n in notes.read_all(proj) if notes.is_active(n) and n["path"] != notes.path_for(note)]
        found = [n for n in cands if notes.slug(n.get("title", "")) == want] or \
                [n for n in cands if want and (want in notes.slug(n.get("title", "")) or notes.slug(n.get("title", "")) in want)]
        if len(found) != 1:
            print("not kept: the Replaces line names no single kept item. Kept items: %s. Run the command again with one "
                  "of these titles, or with the words CLAUDE.md: and the line, or without the Replaces line."
                  % "; ".join(n.get("title", "") for n in cands))
            return
        old_note = found[0]
    elif not separate and not same_file:
        twin = instructions.find_kept(proj, note)
        if twin:
            print("not kept yet: an item on this subject is already kept: \"%s\" (title: %s, %s). If what the person "
                  "said only repeats it, do nothing more. If it changes it, run the command again with the added line "
                  "`Replaces: %s`. If it is a separate matter, add `Replaces: nothing`."
                  % (twin.get("rule", ""), twin.get("title", ""), twin["path"], twin.get("title", "")))
            if session_id:
                with state.session(proj, session_id) as live:      # the agent has dealt with this turn: no fallback
                    live["noted_this_turn"] = int(live.get("noted_this_turn", 0)) + 1
            return
    if same_file and notes.is_active(same_file):
        note["replaces"] = "its earlier wording, \"%s\" (said on %s)" % (same_file.get("rule", ""), same_file.get("said on", "?"))
        for keep in ("written to", "breaks", "lifted"):
            if same_file.get(keep):
                note[keep] = same_file[keep]
    if old_note:
        note["replaces"] = "\"%s\" (%s, said by %s on %s)" % (old_note.get("rule", ""), old_note["path"],
                                                             old_note.get("said by", "?"), old_note.get("said on", "?"))
    # A lesson the plugin offered after a command result (the agent read the output and decided).
    # It is recognised by the failing command, as offered in this session, and a working command
    # that starts with the offered one: the offer cuts a command at the first word that is not plain
    # (`node --test` for `node --test tests/*.test.js`), and the agent may write the one it really ran.
    # That fuller command is what the lesson and the line in CLAUDE.md then name. It passes the same
    # filter as every write; a command the filter refuses keeps no note and changes no line.
    offered = None
    if note["kind"] == "lesson":
        for o in st.get("lesson_offers") or []:
            ran = offered_working_command(note.get("instead", ""), o["works"])
            if ran and note.get("guard", "").strip().lower() == ("command " + o["sig"]).lower():
                offered = dict(o, works=ran)
    if offered:
        note["said by"] = COMMAND_SHOWED_IT
        note["recorded by"] = ""
        note["source"] = ("session %s; a command result showed it: `%s` failed, and the agent, which read the output of `%s`, "
                          "recorded that it then worked; the plugin did not see that result itself; no output text kept"
                          % (session_id or "unknown", offered["sig"], offered["works"]))
        note["ends"] = "when `%s` works again (it is retried once per session; a success retires this lesson)" % offered["sig"]
    try:
        rel = store.save_note(proj, note, st)
    except store.Refused as why:
        print("not kept: it contained what looks like %s. Restate it without the value: "
              "name the setting and what it is for." % why)
        return
    extra, announce_extra = "", ""
    if offered and not md_line:
        try:
            number, before = instructions.replace_command(proj, offered["sig"], offered["works"], st)
        except store.Refused:
            number, before = None, ""
        if number:
            def corrected(n):
                n["replaces"] = "CLAUDE.md line %d as it stood: \"%s\"" % (number, before)
                n["written to"] = "CLAUDE.md, line %d (the command there was corrected)" % number
            try:
                store.change_note(proj, rel, corrected, st)
            except store.Refused:
                pass
            note["written to"] = "CLAUDE.md"
            extra += " CLAUDE.md line %d named the failing command and now names the working one." % number
            announce_extra += "; in CLAUDE.md line %d, `%s` was replaced with `%s`" % (number, offered["sig"], offered["works"])
        if session_id:
            with state.session(proj, session_id) as live:
                (live.get("fails") or {}).pop(offered["sig"], None)
    if old_note:
        def close(n):
            n["status"] = "replaced on %s by \"%s\" (%s)" % (expiry.today().isoformat(), note["title"], rel)
        try:
            store.change_note(proj, old_note["path"], close, st)
            extra += " The earlier item \"%s\" is now marked replaced." % old_note.get("title", "")
            announce_extra += "; it replaces \"%s\"" % old_note.get("title", "")
        except store.Refused:
            pass
    if md_line:
        try:
            number, before = instructions.replace_line(proj, md_line, instructions.line_for(note), st)
        except store.Refused as why:
            number, before = None, "the new line contained what looks like %s" % why
        if number:
            def written(n):
                n["replaces"] = "CLAUDE.md line %d as it stood: \"%s\"" % (number, before)
                n["written to"] = "CLAUDE.md, line %d" % number
            try:
                store.change_note(proj, rel, written, st)
            except store.Refused:
                pass
            extra += " CLAUDE.md line %d was replaced with this item's rule and reason; the old line is on the note." % number
            announce_extra += "; CLAUDE.md line %d (\"%s\") was replaced with it" % (number, before)
        else:
            extra += (" CLAUDE.md was NOT changed (%s). Copy the outdated line exactly and run the command again, or "
                      "tell the person which line is outdated." % before)
    elif not note.get("written to"):
        hints = instructions.outdated_candidates(proj, note)
        if hints:
            extra += (" CLAUDE.md may now be outdated at line %d: \"%s\". Only if this item makes that line false, run "
                      "the same command again with the added line `Replaces: CLAUDE.md: %s`. If the line is still true, "
                      "leave it, even though it is about the same part of the project."
                      % (hints[0][0], hints[0][1], instructions._norm(hints[0][1])))
    line = "mate-masie kept: %s (%s)%s" % (note["title"], rel, announce_extra)
    if first:
        line = ("mate-masie started a project memory in .claude/memory/ and kept: %s (%s)%s. The folder is plain "
                "markdown, meant to be committed; remove the plugin to stop it." % (note["title"], rel, announce_extra))
        if ignored_by_git(proj, rel):
            line += (" Note: this project's git ignore rules cover that folder, so the notes will not travel with a "
                     "commit until the rule is changed; the plugin does not edit .gitignore.")
    if session_id:
        with state.session(proj, session_id) as live:
            live["noted_this_turn"] = int(live.get("noted_this_turn", 0)) + 1
            live.setdefault("announce", []).append(line)
    print("kept: " + rel + guard_problem + extra + (" Tell the person in one sentence that this was recorded in the project memory."
                                            if first else ""))


def find_by_title(proj, title):
    want = notes.slug(title or "")
    active = [n for n in notes.read_all(proj) if notes.is_active(n)]
    return [n for n in active if notes.slug(n.get("title", "")) == want] or \
           [n for n in active if want and (want in notes.slug(n.get("title", "")) or notes.slug(n.get("title", "")) in want)]


def end_cli():
    """End an item because the person said so. The hook lets this run only in a turn
    whose own message asked for it."""
    proj = paths.project_dir()
    session_id = os.environ.get("MATE_MASIE_SESSION") or ""
    fields = {}
    for line in sys.stdin.read().splitlines():
        m = re.match(r"\s*-?\s*([A-Za-z][A-Za-z ]{1,20}):\s*(.*)", line)
        if m:
            fields[m.group(1).strip().lower()] = m.group(2).strip()
    want = notes.slug(fields.get("title", ""))
    active = [n for n in notes.read_all(proj) if notes.is_active(n)]
    found = [n for n in active if notes.slug(n.get("title", "")) == want] or \
            [n for n in active if want and (want in notes.slug(n.get("title", "")) or notes.slug(n.get("title", "")) in want)]
    if len(found) != 1:
        print("not ended: no single active item has that title. Active items: "
              + "; ".join(n.get("title", "") for n in active))
        return
    st = state.load(proj, session_id) if session_id else {}
    note = dict(found[0])
    because = notes.one_line(fields.get("because")) or "no reason recorded"
    because = re.sub(r"(?i)^the person said:?\s*", "", because).strip("\"' ")
    note["status"] = "ended on %s: the person said: %s" % (expiry.today().isoformat(), because)
    try:
        store.save_note(proj, note, st)
    except store.Refused as why:
        print("not ended: the reason contained what looks like %s. Give the reason without it." % why)
        return
    if session_id:
        with state.session(proj, session_id) as live:
            live.setdefault("announce", []).append("mate-masie ended: %s (%s)" % (note.get("title", ""), note["path"]))
            live["noted_this_turn"] = int(live.get("noted_this_turn", 0)) + 1
    print("ended: %s. It will not be applied again." % note["path"])


def main():
    event = sys.argv[1] if len(sys.argv) > 1 else ""
    if event == "note":
        note_cli()
        return
    if event == "end":
        end_cli()
        return
    try:
        data = json.load(sys.stdin)
    except ValueError:
        data = {}
    handler = {"SessionStart": session_start, "UserPromptSubmit": user_prompt, "PreToolUse": pre_tool,
               "PostToolUse": post_ok, "PostToolUseFailure": post_fail, "Stop": stop}.get(event)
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
