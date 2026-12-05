"""When a kept item stops applying.

Each item's `Ends:` line is read by code against a small, closed set of
forms. Anything else is the person's own words, and then only the person
can end it. An ended item is never told to the model as a rule and never
enforced. Nothing is deleted: the note keeps the day it ended and why.

  never
  on 2026-12-11                         a date (the day it stops)
  when branch invoicing is merged       checked with git
  when legacy/billing no longer exists  a path
  when docs/v2.md exists
  <anything else>                       the person's words

An item also names the paths it is about. If one that existed when the item
was written is gone, the item is marked "needs review" and is not enforced.
"""
import datetime
import os
import re
import subprocess

import notes


def today():
    """Today's date. MATE_MASIE_TODAY=YYYY-MM-DD overrides it, for tests."""
    fixed = os.environ.get("MATE_MASIE_TODAY", "")
    try:
        return datetime.date.fromisoformat(fixed) if fixed else datetime.date.today()
    except ValueError:
        return datetime.date.today()


def git(proj, *args):
    try:
        done = subprocess.run(["git", "-C", proj] + list(args), capture_output=True, text=True, timeout=3)
        return done.returncode, done.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return 127, ""


def is_repo(proj):
    return git(proj, "rev-parse", "--is-inside-work-tree")[0] == 0


def condition(note):
    """The end condition as (kind, value)."""
    text = notes.one_line(note.get("ends")).strip()
    low = text.lower()
    if not low or low.startswith("never"):
        return ("never", "")
    m = re.match(r"(?:on|until|till|by|from|after|before)?\s*(\d{4}-\d{2}-\d{2})\b", low)
    if m:
        return ("date", m.group(1))
    m = re.search(r"\b(?:when|until|till|once|after)\s+(?:the\s+)?[`'\"]?([\w./-]+?)[`'\"]?\s+branch\s+(?:is\s+|has\s+been\s+|gets\s+|was\s+)?merged", text, re.I) \
        or re.search(r"branch\s+[`'\"]?(?!(?:is|has|gets|was|merged)\b)([\w./-]+?)[`'\"]?\s+(?:is\s+|has\s+been\s+|gets\s+|was\s+)?merged", text, re.I)
    if m:
        return ("branch", m.group(1))
    m = re.search(r"\b(?:when|until|once)\s+[`'\"]?([\w./-]+)[`'\"]?\s+(?:no\s+longer\s+exists|is\s+(?:gone|deleted|removed))", text, re.I)
    if m:
        return ("path gone", m.group(1))
    m = re.search(r"\b(?:when|until|once)\s+[`'\"]?([\w./-]*[/.][\w./-]*)[`'\"]?\s+exists", text, re.I)
    if m:
        return ("path exists", m.group(1))
    return ("words", text)


def branch_state(proj, name):
    """(tip, ahead): the branch's commit, and whether it has commits the current branch lacks.
    (None, None) when the branch cannot be found."""
    for ref in ("refs/heads/" + name, "refs/remotes/origin/" + name):
        code, tip = git(proj, "rev-parse", "--verify", "--quiet", ref)
        if code == 0 and tip:
            merged = git(proj, "merge-base", "--is-ancestor", tip, "HEAD")[0] == 0
            return tip[:12], not merged
    return None, None


def checked_line(proj, note):
    """What is recorded when an item is written, so that later checks compare against it:
    which of its paths exist, and where its branch stood."""
    parts = [today().isoformat()]
    present = [notes.scope_prefix(p) for p in notes.scope(note)
               if notes.scope_prefix(p) and os.path.exists(os.path.join(proj, notes.scope_prefix(p)))]
    if present:
        parts.append("present: " + ", ".join(sorted(set(present))))
    kind, value = condition(note)
    if kind == "branch" and is_repo(proj):
        tip, ahead = branch_state(proj, value)
        if tip:
            parts.append("branch %s at %s, %s" % (value, tip, "not merged" if ahead else "no commits of its own yet"))
        else:
            parts.append("branch %s not found" % value)
    return "; ".join(parts)


def met(proj, note):
    """(True, why) when the end condition is met; (False, None) when it is not;
    (None, why) when code cannot tell and the person has to say."""
    kind, value = condition(note)
    if kind == "never":
        return False, None
    if kind == "date":
        try:
            day = datetime.date.fromisoformat(value)
        except ValueError:
            return None, "the date could not be read"
        return (True, "the date %s has come" % value) if today() >= day else (False, None)
    if kind == "path gone":
        return (True, "%s no longer exists" % value) if not os.path.exists(os.path.join(proj, value)) else (False, None)
    if kind == "path exists":
        return (True, "%s exists" % value) if os.path.exists(os.path.join(proj, value)) else (False, None)
    if kind == "branch":
        if not is_repo(proj):
            return None, "this folder is not a git repository"
        tip, ahead = branch_state(proj, value)
        was = re.search(r"branch %s at ([0-9a-f]{12}), (not merged|no commits)" % re.escape(value), note.get("checked", ""))
        if tip is None:
            since = note.get("said on", "")
            code, out = git(proj, "log", "--merges", "--format=%h", "--grep", value, "-n", "1",
                            *(["--since", since] if since else []))
            if code == 0 and out:
                return True, "a merge commit names branch %s (%s)" % (value, out[:12])
            return None, "branch %s cannot be found" % value
        if ahead:
            return False, None
        if was and was.group(2) == "no commits" and was.group(1) == tip:
            return False, None                 # it never had commits of its own: nothing was merged
        return True, "branch %s is merged (its commit %s is in the current branch)" % (value, tip)
    return None, "the condition is in the person's words"


def missing_anchor(proj, note):
    """A path the item is about that existed when it was written and is gone now."""
    m = re.search(r"present: ([^;]+)", note.get("checked", ""))
    for path in (m.group(1).split(",") if m else ()):
        path = path.strip()
        if path and not os.path.exists(os.path.join(proj, path)):
            return path
    return None


def unknown_hint(proj, note):
    """Words added to a reminder when code cannot check the condition."""
    kind, _value = condition(note)
    if kind in ("words", "branch"):
        ok, why = met(proj, note)
        if ok is None:
            return " (code cannot check this: %s; it ends when the person says so)" % why
    return ""
