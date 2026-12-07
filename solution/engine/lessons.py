"""Job 4: learn from a command that failed.

What is kept from a command is its shape, never its text: the program and its
subcommand ("npm test"), the kind of task it does (tests, build, install ...),
and its exit code. The failure's output is looked at once, in memory, to tell
"the command itself is wrong here" from "the command ran and reported a
problem"; it is never stored.

A lesson needs two facts from the same session: a command of some kind failed,
and a different command of the same kind then worked. One failure that passes
unchanged on a retry creates nothing.
"""
import re

import guard

# The kinds of task a command does. A failed command and the one that then worked
# must be of the same kind before they are paired.
KINDS = [
    ("running the tests", re.compile(r"(?:^|[\s:/.-])(?:tests?|jest|vitest|pytest|mocha|rspec|phpunit|tox|nox|unittest|ava|playwright|cypress)(?:$|[\s:/.-])|--test\b")),
    ("installing dependencies", re.compile(r"(?:^|\s)(?:install|ci|add|sync|restore)(?:$|\s)")),
    ("building", re.compile(r"(?:^|[\s:])(?:build|compile|tsc|webpack|bundle|assemble|package)(?:$|[\s:])")),
    ("linting or formatting", re.compile(r"(?:^|[\s:])(?:lint|eslint|ruff|flake8|rubocop|prettier|format|fmt|typecheck|mypy)(?:$|[\s:])")),
    ("running migrations", re.compile(r"(?:^|[\s:])(?:migrate|migration|migrations)(?:$|[\s:])")),
    ("starting the app", re.compile(r"(?:^|[\s:])(?:start|dev|serve|up)(?:$|[\s:])")),
]

# Output that says the command itself does not exist or is not set up here, as
# opposed to a command that ran and reported failing tests or a broken build.
WRONG_COMMAND = re.compile(
    r"(?i)missing script|command not found|not found in PATH|no such file or directory|unknown command|"
    r"is not recognized|ERR_PNPM_NO_SCRIPT|no script named|not a (?:npm|pnpm|yarn|git) command|"
    r"couldn't find a script|could not find a (?:script|task)|no rule to make target|"
    r"unrecognized (?:command|subcommand)|not installed|cannot find module|command .* is not defined|"
    r"this command (?:is|has been) disabled|use `?[\w ./:-]+`? instead")

# What the failure said, as a class. The output itself is never kept; these fixed
# sentences are what the lesson's Why line is built from.
CAUSES = [
    (re.compile(r"(?i)missing script|no script named|ERR_PNPM_NO_SCRIPT|couldn't find a script|could not find a (?:script|task)"),
     "the project defines no script of that name"),
    (re.compile(r"(?i)command not found|not found in PATH|is not recognized|not installed"),
     "that program is not installed here"),
    (re.compile(r"(?i)no rule to make target"), "the Makefile has no such target"),
    (re.compile(r"(?i)unknown command|unrecognized (?:command|subcommand)|not a (?:npm|pnpm|yarn|git) command"),
     "the program has no such subcommand"),
    (re.compile(r"(?i)cannot find module|no such file or directory"), "a file it needs does not exist in this project"),
    (re.compile(r"(?i)disabled|use `?[\w ./:-]+`? instead"), "the project has switched that command off"),
]


def cause(error_text, code):
    for rx, sentence in CAUSES:
        if rx.search(error_text or ""):
            return sentence
    return "that program is not installed here" if code == 127 else ""


SAFE_WORD = re.compile(r"[A-Za-z0-9_@%+.,:/-]+")
SUB_TAKES_NAME = {"run", "run-script", "exec", "compose", "-m", "x", "dlx"}


SETUP = ("cd", "export", "set", "source", ".", "echo", "true", "pushd", "popd", "printf")


def _kind_of_words(words):
    if not words or words[0] in LOOKERS:
        return ""
    text = _signature_of(words)
    for name, rx in KINDS:
        if rx.search(text):
            return name
    return ""


def _command(cmd):
    """The simple command of a shell line that does the work. A line is often several commands:
    `ls src/ && echo run && node --test tests/mail.test.js; echo "exit: $?"`. The one that does a
    task of a known kind is taken; failing that, the first that is not a look at files or a
    piece of set-up; failing that, the first. (Played in a Linux container on 6 Dec: with only
    the first command read, the line above was an `ls`, and the lesson was learned a session late.)"""
    commands = [w for w in guard.simple_commands(cmd or "") if w]
    for words in commands:
        if words[0] not in SETUP and _kind_of_words(words):
            return words
    for words in commands:
        if words[0] not in SETUP and words[0] not in LOOKERS:
            return words
    for words in commands:
        if words[0] not in SETUP:
            return words
    return None


def status_known(cmd):
    """Does the shell line's exit status say how the task command itself ended?

    Only when nothing after the task command can replace its status: it is the last command of
    the line, or everything after it is joined with `&&`. A pipe, `;`, `||`, `&` or a new line
    after it means the line's status belongs to something else: `node --test tests/ 2>&1 | tail -8`
    exits 0 whatever the tests did. (Played 7 Dec: such a line, with the tests failing inside
    it, was taken as the command that works and written into CLAUDE.md.) When the task command
    cannot be found as a plain part of the line (inside `sh -c`, `$( )`, a bracket), the answer
    is no."""
    cmd = re.sub(r"\d*[<>]&\d*-?|&>>?", lambda m: " " * len(m.group(0)), cmd or "")              # 2>&1 and &> are not operators
    task = _command(cmd)
    if not task:
        return False
    text = re.sub(r"'[^']*'|\"(?:\\.|[^\"\\])*\"", lambda m: "Q" * len(m.group(0)), cmd)          # quoted text holds no operators
    if re.search(r"[()`]|\$\(", text) or re.search(r"(?:^|[\s;&|])(?:sh|bash|zsh|dash)\s+-\w*c\b", text):
        return False                 # a bracket, a substitution, or a shell given its own line to run
    pieces = re.split(r"(\|\||&&|;|\||&|\n)", text)
    at = 0
    spans = []                       # (start, end, operator after it)
    for i in range(0, len(pieces), 2):
        start = at
        at += len(pieces[i])
        op = pieces[i + 1] if i + 1 < len(pieces) else ""
        spans.append((start, at, op))
        at += len(op)
    for n, (start, end, _op) in enumerate(spans):
        words = [w for w in guard.simple_commands(cmd[start:end]) if w]
        if len(words) == 1 and words[0] == task:
            after = [op for _s, _e, op in spans[n:] if op]
            trailing = [cmd[s2:e2].strip() for s2, e2, _o in spans[n + 1:]]
            if after and not any(trailing):          # a lone `;` or `&` at the very end
                return all(op in ("&&", ";") for op in after) and after[-1] == ";" and len(after) == 1
            return all(op == "&&" for op in after)
    return False


def printed_status(cmd, output):
    """The task command's own exit status, when the line prints it: `npm test 2>&1; echo "EXIT CODE: $?"`.
    The echo must be the very next command after the task command, joined with `;`, and the task
    command must not be piped. The number is read from the output after the echo's own words
    (the last time they occur). None when the line does not have that shape or the number is not there."""
    cmd = re.sub(r"\d*[<>]&\d*-?|&>>?", lambda m: " " * len(m.group(0)), cmd or "")
    task = _command(cmd)
    if not task:
        return None
    text = re.sub(r"'[^']*'|\"(?:\\.|[^\"\\])*\"", lambda m: "Q" * len(m.group(0)), cmd)
    if re.search(r"[()`]", text.replace("$?", "")) or "$(" in text:
        return None
    pieces = re.split(r"(\|\||&&|;|\||&|\n)", text)
    at, spans = 0, []
    for i in range(0, len(pieces), 2):
        start = at
        at += len(pieces[i])
        op = pieces[i + 1] if i + 1 < len(pieces) else ""
        spans.append((start, at, op))
        at += len(op)
    for n, (start, end, op) in enumerate(spans):
        words = [w for w in guard.simple_commands(cmd[start:end]) if w]
        if len(words) == 1 and words[0] == task:
            if op != ";" or n + 1 >= len(spans):
                return None
            nxt = cmd[spans[n + 1][0]:spans[n + 1][1]].strip()
            m = re.fullmatch(r"(?:echo|printf)\s+(?:-\w+\s+)?([\"']?)(.*?)\$\?(?:\\n)?\1", nxt)
            if not m or m.group(1) == "'":            # in single quotes the shell prints $? as it stands
                return None
            label = m.group(2)
            if len(label.strip()) < 3:                # a bare number in the output proves nothing
                return None
            found = re.findall(re.escape(label) + r"(\d{1,3})\b", output or "")
            return int(found[-1]) if found else None
    return None


def _signature_of(words):
    out = [words[0]]
    for w in words[1:]:
        if len(out) >= 2 and out[-1] not in SUB_TAKES_NAME:
            break
        if len(out) >= 3:
            break
        if not SAFE_WORD.fullmatch(w) or "=" in w:
            break
        out.append(w)
    return " ".join(out)


def signature(cmd):
    """Program and subcommand: `npm test`, `npm run build`, `node --test`, `pytest`."""
    words = _command(cmd)
    return _signature_of(words) if words else ""


def shown(cmd):
    """The command as it may be written into a lesson: plain words only, at most six,
    cut at the first word that could carry a value (anything quoted, with '=', or odd)."""
    words = _command(cmd)
    if not words:
        return ""
    out = []
    for w in words[:6]:
        if not SAFE_WORD.fullmatch(w) or "=" in w or len(w) > 40:
            break
        out.append(w)
    return " ".join(out)


# Programs that look at things and do no task. `find tests -type f` is not "running the
# tests": in a played scenario it was taken for that, and written into CLAUDE.md.
LOOKERS = frozenset("""
find ls cat grep rg ag head tail wc echo printf which whereis type pwd tree stat file du df sed awk sort uniq cut tr
less more diff cmp test true false cd pushd popd env printenv date basename dirname realpath readlink jq xargs tee
touch mkdir rm cp mv chmod chown ln git gh curl wget open code vim nano
""".split())


def kind(cmd):
    """The kind of task, judged on the program and its subcommand only, never on its
    arguments, and never for a program that only looks at files."""
    return _kind_of_words(_command(cmd))


def wrong_command(error_text, exit_code):
    """Did the failure say the command does not exist here (rather than that it ran and found a problem)?"""
    return exit_code == 127 or WRONG_COMMAND.search(error_text or "") is not None


def exit_code(error_text):
    m = re.match(r"\s*Exit code (\d+)", error_text or "")
    return int(m.group(1)) if m else None


def guard_for(sig):
    """A guard for the failing command, or '' when its shape cannot be one."""
    text = "command " + sig
    try:
        guard.parse(text)
    except ValueError:
        return ""
    return text if not any(w.startswith("-") for w in sig.split()[1:]) else ""


# The words a lesson is recalled by: the task, said the ways a person says it, and the two
# commands whole. Never the single words of a command: "node", "npm" and "test" are in a
# large share of the prompts of any Node project, and the lesson would be told on all of them.
TASK_WORDS = {
    "running the tests": ["run the tests", "running the tests", "run tests", "test suite", "tests pass", "tests fail"],
    "installing dependencies": ["install dependencies", "installing dependencies", "install the packages", "add a dependency"],
    "building": ["build the project", "run the build", "building the project"],
    "linting or formatting": ["run the linter", "lint the code", "format the code", "type check"],
    "running migrations": ["run the migrations", "run a migration", "migrate the database"],
    "starting the app": ["start the app", "start the server", "run the app", "dev server"],
}


def triggers_for(fail, works):
    out = list(TASK_WORDS.get(fail.get("kind", ""), []))
    for command in (fail.get("sig", ""), works):
        command = command.strip()
        if " " in command and command not in out:        # a whole command, never one bare word of it
            out.append(command)
    return out


def make(fail, works, today, session_id, why=None):
    """The lesson as a note, written by code from the two facts."""
    title = "%s: %s fails here" % (fail["kind"].capitalize(), fail["sig"])
    how = "exited with code %s" % fail["exit"] if fail.get("exit") is not None else "failed"
    reason = why or ("`%s` %s in this project%s; `%s` then worked for the same task."
                     % (fail["sig"], how, ": " + fail["cause"] if fail.get("cause") else "", works))
    note = {"title": title, "kind": "lesson",
            "rule": "For %s in this project, use `%s`; `%s` fails here." % (fail["kind"], works, fail["sig"]),
            "why": reason, "said by": "nobody: a command result showed it",
            "said on": today,
            "source": "session %s; a command result showed it: `%s` failed and `%s` then succeeded; recorded by mate-masie, "
                      "no output text kept" % (session_id or "unknown", fail["sig"], works),
            "applies": "everywhere", "triggers": ", ".join(triggers_for(fail, works)),
            "ends": "when `%s` works again (it is retried once per session; a success retires this lesson)" % fail["sig"],
            "status": "active", "instead": "run `%s`" % works}
    g = guard_for(fail["sig"])
    if g:
        note["guard"] = g
    return note
