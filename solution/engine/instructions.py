"""Job 5: keep the instructions clean.

Two things are done here, both by code and both through the one checked write:

  * a line in CLAUDE.md that a new item makes outdated is replaced in place
    (never a second line added beside it), and only on an exact match;
  * a new item on a subject that is already kept replaces the old note instead
    of sitting next to it.

CLAUDE.md is only ever changed by replacing one line with one line. Nothing is
appended to it.
"""
import os
import re

import notes
import store

FILE = "CLAUDE.md"
SMALL = frozenset("""
this that with from have will when what which where there here they them then than into onto over under about
uses used using does done make made must never always only also just some every each because project repo code
should would could their your ours want need needs
""".split())


def _norm(line):
    """A line reduced to its words, for an exact-but-forgiving comparison: bullets,
    emphasis marks, backticks, a final full stop and letter case do not count."""
    line = re.sub(r"^\s*(?:[-*+]|\d+[.)])\s+", "", line.strip())
    line = re.sub(r"[`*_]+", "", line)
    return re.sub(r"\s+", " ", line).strip().rstrip(".").lower()


def read(proj):
    try:
        with open(os.path.join(proj, FILE), encoding="utf-8", errors="replace") as f:
            return f.read().splitlines()
    except OSError:
        return None


def _write(proj, lines, st):
    st = st or {}
    store.checked_write(os.path.join(proj, FILE), "\n".join(lines) + "\n", proj, st.get("prints"), st.get("salt"))


def line_for(note):
    """The one line an item gets in CLAUDE.md: the instruction and its reason.
    No names and no dates: those are in the note."""
    rule = notes.one_line(note.get("rule")).rstrip(".")
    why = notes.one_line(note.get("why"))
    if why and why.lower() not in ("not given", "none", "not given in claude.md"):
        return "%s. Why: %s" % (rule, why.rstrip(".") + ".")
    return rule + "."


def replace_line(proj, old, new, st=None):
    """Replace the one line of CLAUDE.md that says `old` with `new`. Returns
    (line number, the old line as it stood), or (None, why not). Nothing is
    changed unless exactly one line matches."""
    lines = read(proj)
    if lines is None:
        return None, "there is no CLAUDE.md"
    want = _norm(old)
    if len(want) < 4:
        return None, "no line was given"
    hits = [i for i, line in enumerate(lines) if _norm(line) == want]
    if len(hits) != 1:
        return None, ("no line of CLAUDE.md says exactly that" if not hits else "more than one line of CLAUDE.md says that")
    i = hits[0]
    lead = re.match(r"^(\s*(?:[-*+]|\d+[.)])\s+)?", lines[i]).group(1) or ""
    before = lines[i]
    if in_protected_block(lines, i):
        return None, "that line is inside a block marked not to be edited"
    lines[i] = lead + new
    _write(proj, lines, st)
    return i + 1, before.strip()


def replace_command(proj, old, new, st=None):
    """Replace a backticked command in CLAUDE.md (`npm test`) with the one that works.
    Only when exactly one line holds it. Returns (line number, old line) or (None, why)."""
    lines = read(proj)
    if lines is None:
        return None, "there is no CLAUDE.md"
    span = re.compile(r"`\s*" + r"\s+".join(re.escape(w) for w in old.split()) + r"\s*`")
    hits = [i for i, line in enumerate(lines) if span.search(line)]
    if len(hits) != 1:
        return None, "no single line of CLAUDE.md names that command"
    i = hits[0]
    if in_protected_block(lines, i):
        return None, "that line is inside a block marked not to be edited"
    before = lines[i]
    lines[i] = span.sub(lambda _m: "`%s`" % new, lines[i], count=1)
    _write(proj, lines, st)
    return i + 1, before.strip()


def in_protected_block(lines, i):
    """True inside a block whose first lines say not to edit it (for example a
    section that opens with a DO NOT EDIT comment). Such a block is never touched."""
    open_tag = None
    for j, line in enumerate(lines[:i + 1]):
        m = re.match(r"\s*<([A-Za-z][\w-]*)>\s*$", line)
        if m and any("DO NOT EDIT" in x.upper() for x in lines[j + 1:j + 3]):
            open_tag = m.group(1)
        elif open_tag and re.match(r"\s*</%s>\s*$" % re.escape(open_tag), line) and j < i:
            open_tag = None
    return open_tag is not None


def stems(text):
    return {w[:5] for w in re.findall(r"[a-z][a-z0-9+#.-]{2,}", text.lower()) if w not in SMALL and len(w) >= 3}


def outdated_candidates(proj, note, limit=2):
    """Lines of CLAUDE.md that are about the same subject as a new item, so may now be
    outdated. Returned to the agent as a hint; code never replaces on a guess."""
    lines = read(proj) or []
    want = stems(note.get("title", "") + " " + note.get("rule", ""))
    found = []
    for i, line in enumerate(lines):
        text = _norm(line)
        if len(text) < 8 or line.lstrip().startswith(("#", "<", "```")) or in_protected_block(lines, i):
            continue
        shared = want & stems(text)
        if len(shared) >= 2 and _norm(line_for(note)) != text:
            found.append((len(shared), i + 1, line.strip()))
    return [(n, text) for _s, n, text in sorted(found, reverse=True)[:limit]]


def same_subject(a, b):
    """Are two items about the same thing? Decided on the words of their titles and rules:
    at least three shared word stems, and at least half of the shorter one's."""
    sa = stems(a.get("title", "") + " " + a.get("rule", ""))
    sb = stems(b.get("title", "") + " " + b.get("rule", ""))
    shared = sa & sb
    return len(shared) >= 3 and len(shared) * 2 >= min(len(sa), len(sb))


def find_kept(proj, new):
    """An active item that the new one would duplicate or contradict, or None.
    Lessons written by code are left out: they are replaced by their own rule."""
    path = notes.path_for(new)
    for n in notes.read_all(proj):
        if notes.is_active(n) and n["path"] != path and notes.kind_of(n) != "lesson" and same_subject(n, new):
            return n
    return None


# ---- a path in CLAUDE.md that no longer exists (job 2: "notice when an instruction has gone stale because the code moved")

PATHLIKE = re.compile(r"`([A-Za-z0-9_.@-]+(?:/[A-Za-z0-9_.@-]+)+/?|[A-Za-z0-9_-]+\.[A-Za-z]{1,5})`")
SKIP = {".git", "node_modules", ".venv", "venv", "dist", "build", "__pycache__", ".claude"}


def stale_paths(proj):
    """Backticked paths in CLAUDE.md that do not exist in the project:
    [(line number, path, where it is now or None)]. "Where it is now" is given only when
    exactly one file in the project has the same name: then it has moved, and that is a fact."""
    lines = read(proj)
    if not lines:
        return []
    missing = []
    for i, line in enumerate(lines):
        if in_protected_block(lines, i) or line.lstrip().startswith("```"):
            continue
        for m in PATHLIKE.finditer(line):
            path = m.group(1)
            if path.startswith(("http", "www.")) or "*" in path or os.path.exists(os.path.join(proj, path)):
                continue
            if "/" not in path and not os.path.splitext(path)[1]:
                continue
            if "/" not in path and path.lower() in ("claude.md", "package.json", "readme.md"):
                continue
            missing.append((i + 1, path))
    if not missing:
        return []
    names = {}
    seen = 0
    for folder, dirs, files in os.walk(proj):
        dirs[:] = [d for d in dirs if d not in SKIP]
        for name in files:
            seen += 1
            if seen > 20000:
                break
            names.setdefault(name, []).append(os.path.relpath(os.path.join(folder, name), proj).replace(os.sep, "/"))
    out = []
    for number, path in missing:
        base = os.path.basename(path.rstrip("/"))
        found = names.get(base, []) if "." in base else []
        out.append((number, path, found[0] if len(found) == 1 else None))
    return out


def correct_path(proj, number, old, new, st=None):
    """Put the file's new place where the old one stood, on that one line. Returns the old line or None."""
    lines = read(proj)
    if not lines or number > len(lines) or ("`%s`" % old) not in lines[number - 1]:
        return None
    before = lines[number - 1]
    lines[number - 1] = before.replace("`%s`" % old, "`%s`" % new, 1)
    _write(proj, lines, st)
    return before.strip()
