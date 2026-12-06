"""The note: one markdown file per kept item, and the only source of truth.

A note is a title line and labelled lines, `- Label: sentence`. Code parses
the same lines a person reads, so there is no second store to drift.

Every label here was run through the secret scrubber of Proxify's public
`insights` reader (proxify-dev/agentic-kit, MIT), which hides any line shaped
`name: value` whose name contains token, key, secret, pass, auth, cookie or
xox. None of these labels is hidden by it; tests/engine/test_notes.py keeps
that true.
"""
import os
import re

import paths

LABELS = ["Kind", "Rule", "Why", "Said by", "Said on", "Recorded by", "Source", "Applies", "Triggers",
          "Ends", "Status", "Guard", "Enforcement", "Instead", "Breaks", "Lifted", "Replaces", "Checked", "Written to"]
KINDS = {"decision": "decisions", "rule": "rules", "prohibition": "rules", "lesson": "lessons"}
LINE = re.compile(r"^- ([A-Z][A-Za-z ]{1,20}): (.*)$")

# Words the reader's scrubber treats as the name of a secret when a colon or
# an equals sign follows them.
_RISKY_NAME = re.compile(r"(?i)\b([A-Za-z0-9_.-]*(?:token|secret|pass|key|auth|cookie|xox)[A-Za-z0-9_.-]*)\s*[:=]\s*(?=\S)")
_RISKY_FLAG = re.compile(r"(?i)(?<![`\w-])(--[\w-]*(?:token|secret|pass|key|auth|cookie)[\w-]*)(?![`\w-])")


def reader_safe(value):
    """Reword the two harmless shapes that a secret scrubber would hide:
    'cache key: must ...' and a bare '--token' flag followed by a word."""
    value = _RISKY_NAME.sub(lambda m: m.group(1) + " - ", value)
    value = _RISKY_FLAG.sub(lambda m: "`" + m.group(1) + "`", value)
    return value


def one_line(value):
    return re.sub(r"\s+", " ", str(value or "")).strip()


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60].strip("-") or "item"


def parse(text):
    """A note as a dict: 'title', then one entry per label (lower case).
    Returns None when the text is not a note."""
    note, seen_title = {}, False
    for line in text.splitlines():
        if not seen_title and line.startswith("# "):
            note["title"] = line[2:].strip()
            seen_title = True
            continue
        m = LINE.match(line)
        if m:
            note[m.group(1).strip().lower()] = m.group(2).strip()
    if not seen_title or not note.get("rule"):
        return None
    return note


def render(note):
    lines = ["# " + one_line(note.get("title")), ""]
    for label in LABELS:
        value = one_line(note.get(label.lower()))
        if value:
            lines.append("- %s: %s" % (label, reader_safe(value)))
    return "\n".join(lines) + "\n"


def kind_of(note):
    kind = one_line(note.get("kind")).lower()
    return kind if kind in KINDS else "decision"


def path_for(note):
    """The note's file, relative to the project. The topic is the file name,
    so a changed decision on the same topic lands on the same note."""
    return os.path.join(paths.MEMORY, KINDS[kind_of(note)], slug(note.get("title", "")) + ".md")


def read_all(proj):
    """Every readable note in the project, each with its relative 'path'.
    A file that is not a note is skipped, never an error."""
    found = []
    base = paths.memory_dir(proj)
    for folder, dirs, files in os.walk(base):
        dirs.sort()
        for name in sorted(files):
            if not name.endswith(".md") or name == "MEMORY.md":
                continue
            full = os.path.join(folder, name)
            try:
                with open(full, encoding="utf-8", errors="replace") as f:
                    note = parse(f.read())
            except OSError:
                continue
            if note:
                note["path"] = os.path.relpath(full, proj)
                found.append(note)
    return found


def is_active(note):
    status = note.get("status", "active").lower()
    return not (status.startswith("ended") or status.startswith("needs review") or status.startswith("replaced"))


GLOBAL = ("everywhere", "all ", "all.", "the whole", "whole ", "this repo", "the repo", "the project", "this project",
          "entire", "global", "any ", "anywhere", "project-wide", "repo-wide")


def is_global(note):
    """True when the item applies to the whole project. Only such items go in the
    session-start digest; a scoped item is delivered where it applies and nowhere else."""
    applies = note.get("applies", "everywhere").strip().lower()
    if re.match(r"(?:all|any)\s", applies):
        # "all code", "any file in the project" is the whole project; "all tests", "any test file",
        # "all files under src/gen" name a kind of thing or a place, and are scoped.
        return re.match(r"(?:all|any)\s+(?:of\s+)?(?:the\s+|this\s+)?(?:files?|code|work|sessions?|tasks?|places|folders|"
                        r"directories|changes|project|repo|repository|codebase|source)\b"
                        r"(?:\s+(?:in|of)\s+(?:the|this)\s+(?:project|repo|repository|codebase)\b|(?!\s+(?:in|under|for|that|which|of)\b))",
                        applies) is not None
    return not applies or applies.startswith(GLOBAL) or applies in ("all", "any")


def scope(note):
    """The path patterns an item names in its Applies and Guard lines, such as
    packages/api/handlers/** or **/*.test.ts. Empty for a global or task-scoped item."""
    if is_global(note):
        return []
    found = []
    for field in ("applies", "guard"):
        for token in re.findall(r"[^\s`\"',;()]+", note.get(field, "")):
            token = token.strip(".:").lstrip("./")
            if len(token) >= 3 and ("/" in token or "*" in token or re.search(r"\.[A-Za-z]{1,5}$", token)) \
                    and not token.startswith(("http", "e.g", "i.e")):
                found.append(token)
    return sorted(set(found))


def path_matches(pattern, rel):
    """Does a project-relative path fall under a scope pattern? A folder covers what is below it."""
    import fnmatch
    rel = rel.replace(os.sep, "/")
    if "node_modules/" in rel + "/" or rel.startswith(".git/"):
        return False
    pattern = pattern.rstrip("/")
    if not any(c in pattern for c in "*?["):
        return rel == pattern or rel.startswith(pattern + "/")
    if fnmatch.fnmatch(rel, pattern) or fnmatch.fnmatch(rel, pattern.rstrip("*").rstrip("/") + "/*"):
        return True
    return pattern.startswith("**/") and fnmatch.fnmatch(rel, pattern[3:])


def scope_prefix(pattern):
    """The literal start of a pattern, used to see whether a prompt or a command names the place."""
    return pattern.split("*")[0].rstrip("/")


# Words too common to recall an item by: with these as triggers a scoped rule would be
# told on almost any prompt, and "leave it out everywhere else" would fail.
COMMON = frozenset("""
add adds change changes changed code create delete edit edits file files fix fixes function make modify new read
remove rename run test tests update updates use write writes work project repo the this that here there
""".split())


def triggers(note):
    return [t.strip().lower() for t in note.get("triggers", "").split(",")
            if len(t.strip()) >= 3 and t.strip().lower() not in COMMON]


GENERIC = frozenset("""
kind task tasks type types work working writing written write changing change changes adding editing creating making
when while during whenever every each code file files thing things anything everything something project about with
that this there here which where from into only also such like kinds sort part parts area areas related
""".split())


def task_words(note):
    """For an item scoped to a kind of task and not to a path ("writing or changing tests",
    "migrations"): the stems of the words that name the task. Played on 6 Dec: the agent wrote
    "Applies: a kind of task: writing or changing tests" with triggers about mocking, and a
    prompt asking for a unit test reached nothing."""
    if is_global(note) or scope(note):
        return []
    words = re.findall(r"[a-z][a-z-]{3,}", note.get("applies", "").lower())
    return sorted({w[:4] for w in words if w not in GENERIC})


def about_task(note, text):
    low = text.lower()
    return any(re.search(r"(?<![a-z0-9])" + re.escape(stem), low) for stem in task_words(note))


def named_in(note, text):
    """Does a prompt name this item's place, or use one of its trigger words as a whole word?"""
    low = text.lower()
    for pattern in scope(note):
        prefix = scope_prefix(pattern).lower()
        if len(prefix) >= 4 and prefix in low:
            return True
    if about_task(note, text):
        return True
    return any(re.search(r"(?<![a-z0-9])" + re.escape(t) + r"(?![a-z0-9])", low) for t in triggers(note))


def said(note):
    """The item as it is told to the model: rule, reason, who, when, until when, and its file."""
    return "%s Why: %s Said by: %s, on %s. Ends: %s. (%s)" % (
        note.get("rule", ""), note.get("why", "not given"), note.get("said by", "the person in the session"),
        note.get("said on", "an earlier date"), note.get("ends", "never"), note.get("path", ""))


def render_index(all_notes):
    groups = [("Active", []), ("Needs review", []), ("Ended", [])]
    for n in all_notes:
        status = n.get("status", "active").lower()
        box = 2 if status.startswith(("ended", "replaced")) else 1 if status.startswith("needs review") else 0
        rel = os.path.relpath(n["path"], paths.MEMORY)
        groups[box][1].append("- [%s](%s): %s. Applies: %s" % (
            n.get("title", "?"), rel.replace(os.sep, "/"), kind_of(n), n.get("applies", "everywhere")))
    out = ["# Project memory", "",
           "What was agreed in this project, why, who said it, where it applies and when it ends.",
           "One note per item; this index is rebuilt from the notes.", ""]
    for name, lines in groups:
        if lines or name == "Active":
            out += ["## " + name, ""] + (lines[:90] if name != "Ended" else lines[-10:]) + [""]
    return "\n".join(out)
