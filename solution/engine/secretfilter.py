"""The secrets filter. Every write the plugin makes passes through `find`.

Two checks on the outgoing text:
  1. the exact-value list: values read, in memory only, from the project's
     env-style files. The list is never written anywhere;
  2. shape patterns for tokens, keys and credentials.

On a hit the caller drops the text. Nothing here ever returns, prints or
logs a value: only the kind of thing that was found.
"""
import os
import re

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "dist", "build", "__pycache__"}

# A variable whose name looks like a credential: its value is refused whatever it is.
CREDENTIAL_NAME = re.compile(r"(?i)(key|token|secret|pass|pwd|auth|cred|cookie|session|signature|private|salt|cert)")

# Values that are plainly settings and not secrets. A fixed list, matched whole.
PLAIN_VALUES = frozenset("""
production prod staging stage development develop dev test testing local localhost preview qa ci sandbox demo
true false yes no on off enabled disabled none null
""".split())

LONG = 8          # values this long are matched anywhere in the text
SHORTEST = 3      # shorter values than this are not listed (they would match everything)


def is_plain(name, value):
    """True when a value from an env file is a plain setting and may appear in a note.
    Never true when the variable's name looks like a credential.

    As built today this is applied only to values shorter than LONG, which is what
    docs/design.md first approved. The wider rule (the fixed list at any length) is
    proposed in design section 5 and is switched on by PLAIN_AT_ANY_LENGTH."""
    if CREDENTIAL_NAME.search(name):
        return False
    v = value.strip().lower()
    if v in PLAIN_VALUES:
        return True
    return v.isdigit() and len(v) <= 5 and int(v) <= 65535


PLAIN_AT_ANY_LENGTH = False   # proposed, not approved yet: see docs/design.md section 5


def env_files(proj):
    found = []
    for folder, dirs, files in os.walk(proj):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        if os.path.relpath(folder, proj).count(os.sep) >= 2:
            dirs[:] = []
        for name in files:
            if name == ".env" or name.startswith(".env.") or name.endswith(".env"):
                found.append(os.path.join(folder, name))
    return found


def parse_env(text):
    pairs = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[7:].lstrip()
        name, value = line.split("=", 1)
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        else:
            value = re.sub(r"\s+#.*$", "", value)
        pairs.append((name.strip(), value))
    return pairs


def refuse_list(proj):
    """The values that must never be written, read fresh at each use. In memory only."""
    values = set()
    for path in env_files(proj):
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                pairs = parse_env(f.read())
        except OSError:
            continue
        for name, value in pairs:
            v = value.strip()
            if len(v) < SHORTEST and not CREDENTIAL_NAME.search(name):
                continue
            if not v:
                continue
            if (len(v) < LONG or PLAIN_AT_ANY_LENGTH) and is_plain(name, v):
                continue
            values.add(v.lower())
    return values


def _has_value(text_lower, value):
    if len(value) >= LONG:
        return value in text_lower
    # A short value counts only as a whole word, or "port" would refuse "report".
    return re.search(r"(?<![a-z0-9])" + re.escape(value) + r"(?![a-z0-9])", text_lower) is not None


_D = "-" * 5
SHAPES = [
    ("a vendor token", re.compile(r"\b(?:sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{16,}|github_pat_[A-Za-z0-9_]{20,}"
                                  r"|xox[abcdprs]-[A-Za-z0-9-]{4,}|glpat-[A-Za-z0-9_-]{16,}|npm_[A-Za-z0-9]{20,}"
                                  r"|[spr]k_(?:live|test)_[A-Za-z0-9]{10,}|hf_[A-Za-z0-9]{20,}|shp[a-z]{2}_[A-Za-z0-9]{16,}"
                                  r"|SG\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{16,})")),
    ("a cloud access key id", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b|AIza[0-9A-Za-z_-]{20,}")),
    ("a web token", re.compile(r"\beyJ[A-Za-z0-9_-]{6,}\.[A-Za-z0-9_-]{6,}(?:\.[A-Za-z0-9_-]*)?")),
    ("a private key", re.compile(_D + r"BEGIN [A-Z ]*PRIVATE KEY" + _D)),
    ("credentials inside a URL", re.compile(r"(?<=://)[^/\s:@]+:[^/\s@]{3,}@")),
    ("a bearer header", re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._~+/=-]{8,}")),
    ("an authorization header", re.compile(r"(?i)\bauthorization\s*[:=]\s*(?:basic\s+|token\s+)?[^\s'\"]{6,}")),
]
_ASSIGN = re.compile(r"(?i)\b[A-Za-z0-9_.-]*(?:token|secret|passw|pwd|api[_-]?key|apikey|private[_-]?key|credential)[A-Za-z0-9_.-]*"
                     r"\s*[=:]\s*[\"']?([^\s\"'`;,|&)]+)")
_PLACEHOLDER = re.compile(r"^(?:<.*>|\$\{?\w+\}?|\{\{?.*\}?\}|x{3,}|\*{3,}|\.{3}|your[-_].*|changeme|example|redacted|none|null|true|false)$", re.I)
_RUN = re.compile(r"[A-Za-z0-9+/_=-]{24,}")
_UUID = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")


def _random_run(run):
    """A long unbroken run of letters and digits that is not a readable name, a path or an id we write."""
    if _UUID.fullmatch(run) or "/" in run:
        return False
    if not (re.search(r"\d", run) and re.search(r"[A-Za-z]", run)):
        return False
    longest = max(len(seg) for seg in re.split(r"[-_=+]", run))
    if longest < 20:
        return False          # kebab or snake names break into short readable parts
    if re.fullmatch(r"[0-9a-f]+", run):
        return len(run) >= 32  # a hex digest or a full commit id
    return True


def find(text, proj=None, values=None):
    """The kind of secret found in `text`, as a few words, or None.
    `values` may carry a refuse list already built for this project."""
    if not text:
        return None
    if values is None and proj:
        values = refuse_list(proj)
    low = text.lower()
    for value in values or ():
        if _has_value(low, value):
            return "a value from one of the project's env files"
    for kind, rx in SHAPES:
        if rx.search(text):
            return kind
    for m in _ASSIGN.finditer(text):
        v = m.group(1)
        if len(v) >= 6 and not _PLACEHOLDER.match(v) and re.search(r"\d|[^A-Za-z]", v):
            return "a value given to a credential-like name"
    for token in re.findall(r"\S+", text):
        if token.count("/") >= 2:
            continue
        for m in _RUN.finditer(token):
            if _random_run(m.group(0)):
                return "a long random-looking run of characters"
    return None
