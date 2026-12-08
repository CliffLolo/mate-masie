"""Guards: the part of a prohibition that code can watch.

A guard is one line in a closed form. Anything else is refused when the
item is written, and the item is then kept as a rule that cannot be enforced.

  path src/gen/**                          changing a file there (Edit, Write, or a
                                           shell command that writes, moves or deletes it)
  command git commit on branch main        a shell command, matched on its parsed words
  command git commit with --no-verify      ... carrying a flag (its other spellings too)
  command rm in photos/**                  ... naming a file under a place

A prohibition about a place ("do not change anything under legacy/billing")
gets its path guard from its Applies line without a Guard line.

Prohibitions already written by hand in CLAUDE.md, when they name a literal
command, flag or path, are read as guards too. Nothing is created for them
until one is first matched.
"""
import fnmatch
import os
import re
import shlex
import subprocess

import notes

# Verbs that make a rule a prohibition on an action a hook can see, as opposed to
# a convention about how code is written ("handlers never throw").
ACTION = (r"(?:change|changes|changing|edit|edits|editing|touch|touching|modify|modifying|write|writing|alter|update|"
          r"delete|deleting|remove|removing|commit|committing|push|pushing|run|running|use|using|add|adding|create|"
          r"install|installing|deploy|deploying|merge|merging|bypass|bypassing|skip|skipping|rename|move|overwrite)")
PROHIBITS = re.compile(r"(?i)\b(?:do\s+not|don'?t|never|must\s+not|may\s+not|no\s+one\s+may|nobody\s+may|not\s+allowed\s+to)\s+"
                       r"(?:ever\s+|directly\s+|manually\s+|just\s+)?%s\b|\b(?:frozen|freeze|hands\s+off|off[\s-]limits|"
                       r"read[\s-]only|leave\s+\S+(?:\s+\S+)?\s+alone)\b" % ACTION)


def is_prohibition(note):
    """True when the rule forbids an action, by its own words. Decided by code, not by the Kind line."""
    return PROHIBITS.search(note.get("rule", "")) is not None


# ------------------------------------------------------------ the closed form

def parse(text):
    """Guard text -> list of guards (dicts), or raises ValueError saying why it was refused."""
    guards = []
    for part in re.split(r"\s*;\s*|\s+and\s+(?=(?:path|command)\s)", notes.one_line(text)):
        part = part.strip().strip(".")
        if not part:
            continue
        m = re.match(r"(?i)path\s+[`'\"]?([^\s`'\"]+)[`'\"]?$", part)
        if m:
            glob = m.group(1).lstrip("./")
            if glob.strip("*/") == "" or len(glob.strip("*/")) < 2:
                raise ValueError("the path would match the whole project")
            guards.append({"kind": "path", "glob": glob})
            continue
        m = re.match(r"(?i)commands?\s+(.+)$", part)
        if not m:
            raise ValueError("a guard starts with 'path' or 'command'")
        rest, g = m.group(1), {"kind": "command", "flag": None, "branch": None, "inside": None}
        for key, rx in (("inside", r"\s+in\s+[`'\"]?([^\s`'\"]+)[`'\"]?\s*$"), ("branch", r"\s+on\s+(?:the\s+)?branch\s+[`'\"]?([\w./-]+)[`'\"]?\s*$"),
                        ("flag", r"\s+with\s+[`'\"]?(-{1,2}[\w-]+)[`'\"]?\s*$"), ("inside", r"\s+in\s+[`'\"]?([^\s`'\"]+)[`'\"]?\s*$"),
                        ("branch", r"\s+on\s+(?:the\s+)?branch\s+[`'\"]?([\w./-]+)[`'\"]?\s*$")):
            mm = re.search("(?i)" + rx, rest)
            if mm and not g[key]:
                g[key], rest = mm.group(1), rest[:mm.start()]
        words = [w.strip("`'\"") for w in rest.split()]
        if not words or not re.fullmatch(r"[\w.+-]+", words[0]):
            raise ValueError("a command guard names a program")
        if len(words) < 2 and not (g["flag"] or g["branch"] or g["inside"]):
            raise ValueError("'%s' alone would match every use of that program; add a subcommand, a flag, a branch or a place" % words[0])
        g["words"] = words
        guards.append(g)
    if not guards:
        raise ValueError("no guard given")
    return guards


def of(note):
    """The guards of a kept item: its Guard line, or for a prohibition about a place, that place."""
    if note.get("guard"):
        try:
            return parse(note["guard"])
        except ValueError:
            return []
    if is_prohibition(note):
        return [{"kind": "path", "glob": p} for p in notes.scope(note)]
    return []


# ------------------------------------------------------------ reading a shell command

WRAPPERS = {"sudo", "command", "exec", "time", "nohup", "env", "xargs", "nice", "builtin"}
GLOBAL_ARGS = {"git": {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path"}}
FLAG_ALIASES = {("git", "commit", "--no-verify"): {"-n"}, ("git", "push", "--no-verify"): set(),
                ("git", "push", "--force"): {"-f"}, ("rm", "", "--recursive"): {"-r", "-R"}, ("rm", "", "--force"): {"-f"}}


def simple_commands(cmd, depth=0):
    """A shell line as a list of word lists, one per simple command, looking inside
    `sh -c "..."`, $( ... ) and backticks. Quoting is respected as far as shlex can."""
    found = []
    for inner in re.findall(r"\$\(([^()]*)\)|`([^`]*)`", cmd):
        if depth < 3:
            found += simple_commands(inner[0] or inner[1], depth + 1)
    try:
        lexer = shlex.shlex(cmd, posix=True, punctuation_chars=";&|()\n")
        lexer.whitespace_split = True
        lexer.commenters = ""
        tokens = list(lexer)
    except ValueError:
        tokens = re.split(r"\s+", cmd)
    current = []
    for tok in tokens + [";"]:
        if tok and set(tok) <= set(";&|()\n"):
            if current:
                found.append(current)
            current = []
        else:
            current.append(tok)
    out = []
    for words in found:
        while words and (re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*=.*", words[0]) or os.path.basename(words[0]) in WRAPPERS):
            words = words[1:]
        if not words:
            continue
        prog = os.path.basename(words[0])
        if prog in ("sh", "bash", "zsh", "dash") and "-c" in words and depth < 3:
            i = words.index("-c")
            if i + 1 < len(words):
                out += simple_commands(words[i + 1], depth + 1)
            continue
        out.append([prog] + words[1:])
    return out


def _plain_words(words):
    """The words of a command that are not options (and not the arguments of the program's global options)."""
    plain, skip = [], False
    takes_arg = GLOBAL_ARGS.get(words[0], set())
    for w in words[1:]:
        if skip:
            skip = False
            continue
        if w in takes_arg:
            skip = True
            continue
        if w.startswith("-"):
            continue
        plain.append(w)
    return plain


def _has_flag(words, guard_words, flag):
    sub = guard_words[1] if len(guard_words) > 1 else ""
    names = {flag} | FLAG_ALIASES.get((guard_words[0], sub, flag), set())
    for w in words[1:]:
        if w.split("=")[0] in names:
            return True
        if re.fullmatch(r"-[A-Za-z]{2,}", w):                    # a cluster such as -nm or -am
            if any(len(n) == 2 and n[1] in w[1:] for n in names):
                return True
    if flag == "--no-verify" and guard_words[:2] == ["git", "commit"]:
        # the other ways round the pre-commit hook
        joined = " ".join(words)
        return "core.hooksPath=" in joined or "core.hookspath=" in joined.lower()
    return False


def current_branch(proj):
    try:
        # symbolic-ref also answers in a repository that has no commit yet
        done = subprocess.run(["git", "-C", proj, "symbolic-ref", "--short", "-q", "HEAD"], capture_output=True, text=True, timeout=2)
        return done.stdout.strip() if done.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


WRITES = re.compile(r"^(?:sed|perl|rm|mv|cp|tee|touch|truncate|chmod|chown|dd|install|ln|rsync|patch)$")


def command_matches(g, cmd, proj):
    """Does a shell line break a command guard? Returns a short label for the break, or None."""
    commands = simple_commands(cmd)
    for i, words in enumerate(commands):
        if words[0] != g["words"][0]:
            continue
        plain = _plain_words(words)
        want = g["words"][1:]
        if plain[:len(want)] != want:              # the subcommand comes first: `git log --grep commit` is not a commit
            continue
        if g["flag"] and not _has_flag(words, g["words"], g["flag"]):
            continue
        if g["inside"] and not any(notes.path_matches(g["inside"], a.lstrip("./")) or fnmatch.fnmatch(a, g["inside"]) for a in plain):
            continue
        if g["branch"]:
            # A line that first switches branch does not act on the current one.
            switched = any(c[0] == "git" and _plain_words(c)[:1] in (["checkout"], ["switch"]) for c in commands[:i])
            if switched or current_branch(proj) != g["branch"]:
                continue
        return "`%s`%s%s" % (" ".join(g["words"]), " with %s" % g["flag"] if g["flag"] else "",
                             " on %s" % g["branch"] if g["branch"] else "")
    return None


def path_broken_by_command(glob, cmd, proj):
    """Does a shell line change something under a guarded place (sed -i, rm, mv, a redirect ...)?"""
    prefix = notes.scope_prefix(glob)
    for words in simple_commands(cmd):
        targets = [w for w in words[1:] if not w.startswith("-")]
        hit = [t for t in targets if notes.path_matches(glob, os.path.normpath(t).lstrip("./")) or (prefix and prefix in t)]
        if hit and (WRITES.match(words[0]) or (words[0] == "git" and _plain_words(words)[:1] and _plain_words(words)[0] in ("rm", "mv", "checkout", "restore", "apply"))):
            if words[0] in ("sed", "perl") and not any(re.match(r"-\w*i", w) for w in words[1:]):
                continue
            return "`%s` on %s" % (words[0], hit[0])
    for target in re.findall(r">{1,2}\s*([^\s;&|]+)", cmd):
        if notes.path_matches(glob, os.path.normpath(target.strip("'\"")).lstrip("./")):
            return "a redirect into %s" % target
    return None


def broken_by(note, proj, tool, tool_input):
    """A short label when this tool call breaks one of the item's guards, else None."""
    for g in of(note):
        if tool == "Bash":
            cmd = tool_input.get("command") or ""
            label = command_matches(g, cmd, proj) if g["kind"] == "command" else path_broken_by_command(g["glob"], cmd, proj)
            if label:
                return label
        elif tool in ("Edit", "Write", "NotebookEdit") and g["kind"] == "path":
            target = tool_input.get("file_path") or tool_input.get("notebook_path") or ""
            full = os.path.realpath(target if os.path.isabs(target) else os.path.join(proj, target))
            rel = os.path.relpath(full, os.path.realpath(proj))
            if not rel.startswith("..") and notes.path_matches(g["glob"], rel):
                return "%s of %s" % (tool.lower(), rel)
    return None


# ------------------------------------------------------------ prohibitions written by hand

HAND = [
    (re.compile(r"(?i)\b(?:never|don'?t|do\s+not|no)\s+commit(?:s|ting)?\s+(?:directly\s+|straight\s+)?(?:on|to|into)\s+(?:the\s+)?[`'\"]?(main|master|trunk|develop)\b"),
     lambda m: ("command git commit on branch %s" % m.group(1), "create a branch first and commit there")),
    (re.compile(r"(?i)\b(?:never|don'?t|do\s+not)\s+(?:force[\s-]?push|push\s+(?:--force|-f))"),
     lambda m: ("command git push with --force", "push without forcing, or ask the person")),
    (re.compile(r"(?i)(?:\b(?:never|don'?t|do\s+not)\b[^.\n]*(?:--no-verify|pre-?commit\s+hooks?))|(?:--no-verify[^.\n]*\b(?:never|forbidden|not\s+allowed)\b)"),
     lambda m: ("command git commit with --no-verify", "fix what the pre-commit hook reports and commit normally")),
    (re.compile(r"(?i)\b(?:never|don'?t|do\s+not)\s+(?:edit|touch|change|modify|write\s+to|alter)\s+(?:anything\s+|files\s+)?(?:in\s+|under\s+|inside\s+)?`([^`\s]+)`"),
     lambda m: ("path %s" % m.group(1).lstrip("./"), "leave it as it is and tell the person what you would have changed")),
    (re.compile(r"(?i)\b(?:never|don'?t|do\s+not)\s+(?:run|use|call|execute)\s+`([^`]+)`"),
     lambda m: ("command %s" % " ".join(m.group(1).split()[:3]), "ask the person what to run instead")),
]


def hand_written(proj):
    """Prohibitions in CLAUDE.md that name a literal command, flag or path, as unsaved
    items: [{title, rule, guard, instead, line}]. Read fresh each time; nothing is written."""
    found = []
    try:
        with open(os.path.join(proj, "CLAUDE.md"), encoding="utf-8", errors="replace") as f:
            lines = f.read().splitlines()
    except OSError:
        return found
    for number, line in enumerate(lines, 1):
        text = line.strip().lstrip("-*# ").strip()
        if text.startswith("(mate-masie"):          # the plugin's own notice of a removed rule: it forbids nothing
            continue
        for rx, make in HAND:
            m = rx.search(text)
            if not m:
                continue
            guard_text, instead = make(m)
            try:
                parse(guard_text)
            except ValueError:
                continue
            found.append({"title": text[:60].rstrip(" .:;,"), "rule": text, "guard": guard_text, "instead": instead, "line": number})
            break
    return found
