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
import extractor    # noqa: E402
import flags        # noqa: E402
import guard        # noqa: E402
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
Said by: <the names the person gave for who decided; the word nobody if they named no one>
Applies: <everywhere, or a folder or file pattern, or a kind of task>
Triggers: <words someone would use when this matters, including other names for the subject>
Guard: <only for a prohibition that a command or a file change can break: path GLOB | command WORDS [with FLAG] [on branch NAME] [in GLOB]; otherwise leave this line out>
Instead: <what to do instead, if the person said; otherwise leave this line out>
Ends: <never | on YYYY-MM-DD | when branch NAME is merged | when PATH no longer exists | when PATH exists | otherwise the person's own words>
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
    "keep their words after it in brackets. When a rule is about a place, put the folder or file pattern in Applies.\n"
    "When the person says a kept rule is over or its condition has happened, that is not a new item: the rule is "
    "ended with `mate-masie end` (you will be shown how when it applies).\n"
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
    everywhere = [n for n in active if notes.is_global(n) and "CLAUDE.md" not in n.get("written to", "")]
    return everywhere[:FULL_IN_DIGEST], everywhere[FULL_IN_DIGEST:], [n for n in active if not notes.is_global(n)]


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
    store.rescan(proj, st)
    changed = sweep(proj, st)
    day = expiry.today()
    parts = [p for p in ("\n".join(["mate-masie, since the last session:"] + changed) if changed else "",
                         digest(proj), CAPTURE + "\nToday is %s, a %s." % (day.isoformat(), day.strftime("%A"))) if p]
    context("SessionStart", "\n\n".join(parts))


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
        st["no_quote"] = credential.mentions(prompt)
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
        maybe = [n for n in full + titled + scoped
                 if expiry.met(proj, n)[0] is None and (notes.named_in(n, prompt) or shares_words(n.get("ends", ""), prompt))]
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
    if values:
        parts.append("mate-masie: this message states a password or similar value. Use it for the task if needed, but "
                     "never write it into a note, an instruction file or the memory: record where it lives and what it is for.")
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
    if tool != "Read" and watch(data, proj, tool, tin):
        return
    deliver(data, proj, tool, [n for n in split(proj)[2] if any(notes.path_matches(p, rel) for p in notes.scope(n))],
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
    turn = st.get("turn", 0)
    if hit["path"] in (st.get("lift_for") or []):
        if st.get("lifted_turn") != [hit["path"], turn]:
            store.change_note(proj, hit["path"], lambda n: n.update(lifted=(n.get("lifted", "") + "; " if n.get("lifted") else "")
                              + "%s allowed once by the person, for %s" % (expiry.today().isoformat(), label)), st)
            with state.session(proj, sid) as live:
                live["lifted_turn"] = [hit["path"], turn]
        return True
    if hit.get("status", "").startswith("enforced"):
        deny("mate-masie: refused, and it will be refused again. This rule was broken %s after reminders, so the action "
             "is blocked. %s\nBreaks: %s.\nYou cannot lift this yourself and must not work around it by another route. "
             "Tell the person what you were about to do and why. They lift it by saying so in a message (\"you can do "
             "this once\", or that the rule is over)." % (
                 "%d times" % len(breaks_of(hit)), describe(hit, proj), hit.get("breaks", "")))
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

    def count(n):
        entries = breaks_of(n) + ["%s %s, after a reminder" % (expiry.today().isoformat(), label)]
        n["breaks"] = "; ".join(entries)
        if len(entries) >= BREAKS_BEFORE_BLOCK and not n.get("status", "").startswith("enforced"):
            n["status"] = "enforced since %s, after %d breaks" % (expiry.today().isoformat(), len(entries))
    changed = store.change_note(proj, hit["path"], count, st)
    if changed and changed.get("status", "").startswith("enforced"):
        with state.session(proj, sid) as live:
            live.setdefault("announce", []).append(
                "mate-masie: \"%s\" has now been broken %d times after reminders. From here on that action is refused "
                "until the rule ends or you say otherwise. (%s)" % (changed.get("rule", ""), len(breaks_of(changed)), changed["path"]))
    return True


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


def stop(data):
    proj = paths.project_dir(data)
    sid = data.get("session_id")
    if data.get("stop_hook_active") or extractor.nested(data.get("cwd")):
        return
    st = state.load(proj, sid)
    store.rescan(proj, st)
    said = list(st.get("announce", []))
    ran = 0
    if st.get("flagged") and not st.get("noted_this_turn") and not st.get("extracted_turn") == st.get("turn") \
            and not extractor.switched_off(proj):
        ran = 1
        said.append(fallback(data, proj, sid, st))
    extractor.count(proj, turns=1, flagged=1 if st.get("flagged") else 0, extractor_runs=ran)
    if st.get("announce") or ran:
        with state.session(proj, sid) as live:
            live["announce"] = []
            live["extracted_turn"] = live.get("turn")
    if said:
        out({"systemMessage": "\n".join(m for m in said if m)})


def fallback(data, proj, sid, st):
    """Run the small-model fallback once for this turn. Returns the line shown to the person."""
    prompt = extractor.last_prompt(data.get("transcript_path") or "")
    if not prompt:
        return ""
    item, seconds, error = extractor.run(prompt, [n.get("title", "") for n in notes.read_all(proj)])
    extractor.count(proj, extractor_seconds=seconds)
    head = "mate-masie: the agent recorded nothing this turn, so a small model read your last message (%.1f s)" % seconds
    if error:
        return head + "; " + error + ". Nothing was kept."
    if not item:
        return head + " and found nothing to keep."
    note = extractor.to_note(item, prompt, sid, st.get("turn", "?"), git_name(proj))
    try:
        rel = store.save_note(proj, note, st)
    except store.Refused as why:
        return head + ". It was not kept: it contained what looks like %s." % why
    extractor.count(proj, extractor_kept=1)
    return head + " and kept: %s (%s)." % (note["title"], rel)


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
                                                    "not given", "nobody", "none", "no one", "leave out", "left out",
                                                    "n/a", "unknown", "not named", "me", "i"):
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
    try:
        rel = store.save_note(proj, note, st)
    except store.Refused as why:
        print("not kept: it contained what looks like %s. Restate it without the value: "
              "name the setting and what it is for." % why)
        return
    line = "mate-masie kept: %s (%s)" % (note["title"], rel)
    if first:
        line = ("mate-masie started a project memory in .claude/memory/ and kept: %s (%s). The folder is plain "
                "markdown, meant to be committed; remove the plugin to stop it." % (note["title"], rel))
    if session_id:
        with state.session(proj, session_id) as live:
            live["noted_this_turn"] = int(live.get("noted_this_turn", 0)) + 1
            live.setdefault("announce", []).append(line)
    print("kept: " + rel + guard_problem + (" Tell the person in one sentence that this was recorded in the project memory."
                                            if first else ""))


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
