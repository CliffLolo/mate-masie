"""The secrets filter. Every write the plugin makes passes through `find`.

Two checks on the outgoing text:
  1. the exact-value list: values read, in memory only, from the project's
     env-style files, its credential-style JSON files and the environment.
     The list is never written anywhere;
  2. shape patterns for tokens, keys and credentials.

On a hit the caller drops the text. Nothing here ever returns, prints or
logs a value: only the kind of thing that was found.
"""
import os
import re

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "dist", "build", "__pycache__"}

# A variable whose name looks like a credential: its value is refused whatever it is.
# ("session" is not in the list: SESSION_DRIVER=file and SESSION_LIFETIME=120 are settings;
# a session secret has "secret", "key" or "token" in its name.)
CREDENTIAL_NAME = re.compile(r"(?i)(key|token|secret|pass|pwd|auth|cred|cookie|signature|private|salt|cert)")

# Values that are not secrets under any name, a credential-like one included.
# First the placeholders that mean "no value". Then the well-known default
# passwords of local development, which are ordinary words: a project whose env
# file says POSTGRES_PASSWORD=postgres must still be able to keep "use Postgres,
# not SQLite". These words may appear in a note; a note may still never *state*
# a password (store.save_note refuses "the password is ...", whatever the word).
ALWAYS_PLAIN = frozenset("""
null none empty nil undefined
password passwd pass secret changeme change-me change_me
postgres postgresql mysql mariadb mongo mongodb redis rabbitmq guest
root admin administrator user username test testing example default docker app demo dev local
""".split())

# Values that are plainly settings and not secrets. A fixed list, matched whole:
# environment names, switches and log levels. ("A port or NODE_ENV=production
# isn't a secret", the organizers, 5 Dec.)
PLAIN_VALUES = frozenset("""
production prod staging stage development develop dev test testing local localhost preview qa ci sandbox demo
true false yes no on off enabled disabled none null
debug info warn warning error trace silent
""".split())

LONG = 8          # values this long are matched anywhere in the text
SHORTEST = 3      # shorter values than this are not listed (they would match everything)


def is_plain(name, value):
    """True when a value from an env file is a plain setting and may appear in a note:
    it is a placeholder or a well-known default word (ALWAYS_PLAIN); or its variable's
    name does not look like a credential and the value is on the fixed list of plain
    settings, or is a whole number from 0 to 65535 (a port, a count, a timeout)."""
    v = value.strip().lower()
    if v in ALWAYS_PLAIN:
        return True
    if CREDENTIAL_NAME.search(name):
        return False
    if v in PLAIN_VALUES:
        return True
    return v.isdigit() and len(v) <= 5 and int(v) <= 65535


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


def env_pairs(proj):
    """Every (name, value) in the project's env-style files."""
    pairs = []
    for path in env_files(proj):
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                pairs.extend(parse_env(f.read()))
        except OSError:
            continue
    return pairs


# ---- credential-style JSON files (a service-account file, a credentials.json)

JSON_NAME = re.compile(r"(?i)(service[-_]?account|credential|secret|token|keyfile|[-_.]key\b|^key)")
JSON_FIELD = re.compile(r"(?i)^(private_?key(_id)?|client_?secret|api_?key|access_?token|refresh_?token|token|password|passwd|secret)$")
NEVER_JSON = re.compile(r"(?i)^(package(-lock)?\.json|tsconfig.*\.json|jsconfig\.json|composer\.(json|lock)|.*\.lock\.json|"
                        r"\.eslintrc.*|\.prettierrc.*|manifest\.json|plugin\.json|marketplace\.json|settings(\.local)?\.json)$")
JSON_LIMIT = 256 * 1024


def _json_strings(node, name=""):
    if isinstance(node, dict):
        for key, value in node.items():
            for pair in _json_strings(value, str(key)):
                yield pair
    elif isinstance(node, list):
        for value in node:
            for pair in _json_strings(value, name):
                yield pair
    elif isinstance(node, str):
        yield name, node


def json_pairs(proj):
    """(field name, value) for every string in the project's credential-style JSON files:
    a JSON file up to three folders deep whose name looks like a credential file, or that
    holds a field such as private_key or client_secret, or says it is a service account.
    A private key is listed whole and line by line."""
    import json
    pairs = []
    for folder, dirs, files in os.walk(proj):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        depth = 0 if folder == proj else os.path.relpath(folder, proj).count(os.sep) + 1
        if depth >= 3:
            dirs[:] = []
        if os.path.relpath(folder, proj).replace(os.sep, "/").startswith(".claude/memory"):
            continue
        for name in files:
            if not name.lower().endswith(".json") or NEVER_JSON.match(name):
                continue
            full = os.path.join(folder, name)
            try:
                if os.path.getsize(full) > JSON_LIMIT:
                    continue
                with open(full, encoding="utf-8", errors="replace") as f:
                    data = json.load(f)
            except (OSError, ValueError):
                continue
            found = list(_json_strings(data))
            by_content = any(JSON_FIELD.match(k) for k, _v in found) or \
                any(k == "type" and v == "service_account" for k, v in found)
            if not (JSON_NAME.search(name) or by_content):
                continue
            for key, value in found:
                if "\n" in value.strip():
                    for line in value.splitlines():
                        if len(line.strip()) >= LONG and not line.startswith("-----"):
                            pairs.append((key or "private_key", line.strip()))
                    continue
                # a setting's name is kept by its length rule; under a credential-like field any length counts
                if len(value.strip()) >= LONG or CREDENTIAL_NAME.search(key) or JSON_FIELD.match(key):
                    pairs.append((key, value.strip()))
    return pairs


# ---- environment variables

SYSTEM_VARS = frozenset("""
PATH HOME USER LOGNAME SHELL PWD OLDPWD LANG LANGUAGE TERM TERM_PROGRAM TERM_PROGRAM_VERSION TERM_SESSION_ID COLORTERM
TMPDIR TEMP TMP EDITOR VISUAL PAGER HOSTNAME HOST SHLVL DISPLAY TZ MAIL MANPATH INFOPATH COLUMNS LINES SSH_AUTH_SOCK
SSH_CLIENT SSH_CONNECTION SSH_TTY XPC_FLAGS XPC_SERVICE_NAME COMMAND_MODE ORIGINAL_XDG_CURRENT_DESKTOP DBUS_SESSION_BUS_ADDRESS
PYTHONPATH PYTHONHOME PYTHONIOENCODING PYTHONUNBUFFERED PYTHONDONTWRITEBYTECODE VIRTUAL_ENV NODE_ENV NODE_OPTIONS NODE_PATH
JAVA_HOME GOPATH GOROOT CARGO_HOME RUSTUP_HOME NVM_DIR NVM_BIN NVM_INC PNPM_HOME BUN_INSTALL DENO_DIR GEM_HOME GEM_PATH
HOMEBREW_PREFIX HOMEBREW_CELLAR HOMEBREW_REPOSITORY DOCKER_HOST COREPACK_ENABLE_AUTO_PIN CI DEBIAN_FRONTEND GPG_TTY LESS LS_COLORS
LSCOLORS ZSH ZDOTDIR STARSHIP_SHELL STARSHIP_SESSION_KEY MallocNanoZone USERNAME USERPROFILE OSTYPE MACHTYPE HOSTTYPE
GIT_EDITOR GIT_PAGER GIT_ASKPASS GIT_AUTHOR_NAME GIT_COMMITTER_NAME FORCE_COLOR NO_COLOR CLICOLOR ENTRYPOINT
""".split())
SYSTEM_PREFIX = ("CLAUDE", "MATE_MASIE", "npm_", "NPM_CONFIG", "XDG_", "LC_", "VSCODE", "ITERM", "KITTY", "WEZTERM", "TMUX", "_",
                 "__", "BASH_", "ZSH_", "FISH_", "COREPACK", "CONDA", "PYENV", "RBENV", "ASDF", "MISE", "DIRENV", "HOMEBREW",
                 "ELECTRON", "CHROME", "APPLE", "SECURITYSESSION", "OTEL_", "MCP_", "ENABLE_", "DISABLE_", "USE_", "GHOSTTY", "P9K", "LESS")


# The variables Claude Code itself may be logged in through. Their names start with a prefix
# that is otherwise skipped as "the tool's own settings", so they are named here.
ACCOUNT_VARS = frozenset(["CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"])


def environ_pairs(environ=None):
    """(name, value) for the environment variables whose values must never be written:
    every variable outside the well-known system names whose value is eight characters
    or more and is not a path on this machine or a list of them; and any variable with
    a credential-like name, whatever its length. (Proxify's own secrets test plants a
    value in an environment variable.) The engine never prints or stores this list."""
    pairs = []
    for name, value in (os.environ if environ is None else environ).items():
        v = value.strip()
        if not v:
            continue
        # A path is never a secret here, whatever the variable is called: PWD and OLDPWD contain
        # "pwd", and an ASKPASS variable names a helper program.
        if v.startswith(("/", "~", "./")) or os.path.exists(v) or name in ("PWD", "OLDPWD", "AI_AGENT") or "ASKPASS" in name:
            continue
        credential_like = CREDENTIAL_NAME.search(name) is not None
        if name in ACCOUNT_VARS:
            pairs.append((name, v))       # the login this session itself runs on: never to be written anywhere
            continue
        if name in SYSTEM_VARS or name.startswith(SYSTEM_PREFIX):
            if not (credential_like and not name.startswith(("CLAUDE", "MATE_MASIE", "_"))):
                continue
        if credential_like:
            if len(v) >= SHORTEST:
                pairs.append((name, v))
            continue
        if len(v) < LONG:
            continue
        if ":" in v and all(part.startswith(("/", "~", ".")) or not part for part in v.split(":")):
            continue                      # a list of folders
        pairs.append((name, v))
    return pairs


def secret_pairs(proj):
    return env_pairs(proj) + json_pairs(proj) + environ_pairs()


def refuse_list(proj, exempt=None):
    """The values that must never be written, read fresh at each use. In memory only.
    Built from three places: the project's env-style files, its credential-style JSON
    files, and the environment. `exempt`, when given, says whether a value was found
    harmless at session start (see `exempt_values`); without it nothing is exempt
    beyond the fixed lists."""
    values = set()
    for name, value in secret_pairs(proj):
        v = value.strip()
        if not v or (len(v) < SHORTEST and not CREDENTIAL_NAME.search(name)):
            continue
        if is_plain(name, v):
            continue
        values.add(v.lower())
    if exempt:
        values = {v for v in values if not exempt(v)}
    return values


# Files that never count as evidence that a value is harmless.
_NOT_EVIDENCE = re.compile(r"(?i)(^|/)(\.env(\..*)?|[^/]*\.env|CLAUDE(\.local)?\.md|AGENTS\.md|GEMINI\.md|"
                           r"[^/]*(secret|credential|service[-_]?account|token|passw)[^/]*|[^/]*\.(pem|key|p12|pfx|jks|keystore)|"
                           r"id_(rsa|ed25519|ecdsa|dsa)[^/]*|\.netrc|\.npmrc|\.pypirc|\.htpasswd)$")
_WORDLIKE = re.compile(r"[a-z][a-z_-]*")


def evidence_words(proj, file_limit=3000, seconds=1.5):
    """Every whole word in the project's own ordinary files, lower case. Not counted:
    env files (example ones included), credential-style files, instruction files, and
    everything under .claude/ (rules, memory), .git and dependency folders."""
    import time
    words, seen, started = set(), 0, time.time()
    for folder, dirs, files in os.walk(proj):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and d != ".claude"]
        for name in files:
            rel = os.path.relpath(os.path.join(folder, name), proj).replace(os.sep, "/")
            if _NOT_EVIDENCE.search(rel):
                continue
            seen += 1
            if seen > file_limit or time.time() - started > seconds:
                return words
            try:
                full = os.path.join(folder, name)
                if os.path.getsize(full) > 1000000:
                    continue
                with open(full, encoding="utf-8", errors="ignore") as f:
                    words.update(w.lower() for w in re.findall(r"[A-Za-z][A-Za-z_-]*", f.read()))
            except OSError:
                pass
    return words


def exempt_values(proj):
    """Values from env files that the project's own files show to be harmless: a
    word-like value (letters, "-" and "_" only) under a name that does not look like a
    credential, never also found under a credential-like name, that appears as a whole
    word in an ordinary file of the project. ("Non-secrets can have default values
    across files where they are invoked", the organizers, 5 Dec.)

    This is computed once, at session start, and remembered for the session, so a
    value the agent writes into a file during the session cannot exempt itself."""
    pairs = secret_pairs(proj)
    under_credential = {v.strip().lower() for n, v in pairs if CREDENTIAL_NAME.search(n)}
    wanted = {v.strip().lower() for n, v in pairs if not CREDENTIAL_NAME.search(n)}
    wanted = {v for v in wanted if _WORDLIKE.fullmatch(v) and v not in under_credential}
    if not wanted:
        return set()
    return wanted & evidence_words(proj)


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
            return "a value from one of the project's env or credential files, or from the environment"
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
