"""The fallback: when a turn looked like a decision and nothing was recorded.

It makes no model call of its own. The Stop hook holds the turn open ONCE and
asks the session's own model, which is logged in however the session is, to
look at the person's last message again: record what it stated, or answer
"Nothing to keep." Where shell commands are refused, the model answers with the
note between two marker lines and the hook writes it through the same checked
write as every other note.

A turn can never be held twice. Two guards, either of which is enough:
Claude Code's own `stop_hook_active` field, and a mark in session state that
says which turn was held.
"""
import json
import os
import re

import paths

OPEN, CLOSE = "<mate-masie-note>", "</mate-masie-note>"
NOTHING = "Nothing to keep."

FIELDS = """Kind: decision | rule | prohibition | lesson
Title: <a few words naming the subject>
Rule: <one sentence: what holds from now on>
Why: <the reason the person gave; "not given" if they gave none>
Said by: <the names the person gave for who decided; the words not named if they named no one>
Applies: <everywhere, or a folder or file pattern, or a kind of task>
Triggers: <words someone would use when this matters>
Ends: <never | on YYYY-MM-DD | when branch NAME is merged | otherwise what the person said>"""

BLOCK_FORM = OPEN + "\n" + FIELDS + "\n" + CLOSE

# What the person sees when a turn is held is this one line (Claude Code prints a Stop hook's
# reason on screen), so it is kept short. What it means is told to the model once, unseen, in
# the session-start text (TOLD_AT_START).
HOLD_WITH_COMMAND = "mate-masie: look again (nothing was recorded this turn): record it, or reply exactly: " + NOTHING
HOLD_WITH_BLOCK = "mate-masie: look again (the note command did not run): reply with the note block only, or exactly: " + NOTHING

TOLD_AT_START = (
    "If a Stop hook says \"mate-masie: look again\", nothing was recorded in the turn that just ended. Look at the "
    "person's last message once more and at nothing else. If it stated something that should outlive this session, "
    "record it: with the note command when the hook says \"record it\", then one short sentence that it was "
    "recorded; or, when the hook asks for the note block, by replying with only this block, filled in, and no other "
    "text:\n" + BLOCK_FORM + "\nIf it stated nothing of that kind, reply with exactly: " + NOTHING + " Either way do "
    "no other work and repeat nothing from your earlier reply."
)


def switched_off(proj):
    """MATE_MASIE_FALLBACK=off, or {"fallback": false} in .claude/mate-masie.json. (The older names
    MATE_MASIE_EXTRACTOR and "extractor" are still read.)"""
    for name in ("MATE_MASIE_FALLBACK", "MATE_MASIE_EXTRACTOR"):
        if os.environ.get(name, "").lower() in ("off", "0", "false", "no"):
            return True
    try:
        with open(os.path.join(proj, ".claude", "mate-masie.json"), encoding="utf-8") as f:
            conf = json.load(f)
        return conf.get("fallback") is False or conf.get("extractor") is False
    except (OSError, ValueError, AttributeError):
        return False


def block_in(text):
    """The note the model put between the two marker lines of its reply, or ''. Only a block
    with a Rule line that is not the form's own placeholder counts."""
    m = re.search(re.escape(OPEN) + r"\s*\n(.*?)\n\s*" + re.escape(CLOSE), text or "", re.S)
    if not m:
        return ""
    body = m.group(1).strip()
    rule = re.search(r"(?mi)^\s*-?\s*Rule:\s*(.+)$", body)
    if not rule or rule.group(1).strip().startswith("<"):
        return ""
    return body


def count(proj, **add):
    """Running totals for the README's numbers: turns, flagged turns, held turns, seconds, kept."""
    import store
    path = os.path.join(paths.state_dir(proj), "stats.json")
    with store.lock(os.path.join(paths.state_dir(proj), "lock")):
        try:
            with open(path, encoding="utf-8") as f:
                stats = json.load(f)
        except (OSError, ValueError):
            stats = {}
        for key, value in add.items():
            stats[key] = round(stats.get(key, 0) + value, 1)
        store.checked_write(path, json.dumps(stats, sort_keys=True), proj)
    return stats
