"""A password the person types that is in no file.

The exact-value list cannot know it and it has no token shape. So when a
prompt states a credential's value, the value is fingerprinted (a salted
hash, per session) and every later write in that session is checked against
the fingerprints. The value itself is never written.

Two layers pick the candidates:

  1. The value position: right after a credential word and a linking word
     ("the admin password is ...", "pw: ..."), inside a connection string,
     after a password flag, and similar. Any word there is taken.
  2. In a message that mentions a credential at all, every word that looks
     made-up (letters mixed with digits, or a symbol such as ! or @) and is
     not part of the project (a path, a script, a word found in its files)
     or ordinary tech vocabulary (sha256, a version, a ticket id).

Layer 1 alone was measured on phrasings it was not written against and
caught 18 of 90; that is why layer 2 exists. Numbers: tests/engine/measure.py.
Commands, paths, plain words and identifiers without digits are never
fingerprinted by layer 2.
"""
import hashlib
import json
import os
import re

from secretfilter import PLAIN_VALUES

# Words that name a credential by themselves.
_STRONG = (r"pas+w\w*|pass[\s-]?(?:phrase|code|key)s?|pswd?|pwd|pw|pin(?:\s+(?:code|number))?|credentials?|creds|"
           r"(?:unlock|access|secret|security|auth|entry|door)\s+code|secret\s+word|requirepass|pgpass|masterpass|userpass")
# "key" and "token" count only when qualified: "API key", "access token". Bare "key"
# (primary key, cache key) and bare "token" (design tokens) never do.
_QUALIFIED = (r"(?:api|access|secret|private|ssh|signing|encryption|licen[cs]e|auth|bearer|refresh|deploy|service|"
              r"session|bot|webhook|master|admin|root)[\s_-]?(?:key|token|secret)s?")
CRED = r"(?:%s|%s|secret)" % (_STRONG, _QUALIFIED)
MENTION = re.compile(r"(?i)\b(?:%s|%s)\b" % (_STRONG, _QUALIFIED))

_LINK = (r"(?:\s+(?:is|was|are)\s+(?:now|set\s+to|still|just|currently|simply|literally)(?=\s)|\s+(?:is|was|are|->|→)(?=\s)|\s*[:=]|"
         r"\s+(?:should|will|must)\s+be(?=\s)|\s+(?:set|changed|reset)\s+to(?=\s)|\s+has\s+been(?=\s)|\s+as(?=\s)|\s+-(?=\s))")
_LINK_WORD = (r"(?:\s+(?:is|was|are)\s+(?:now|set\s+to|still|just|currently|simply|literally)(?=\s)|\s+(?:is|was|are)(?=\s)|"
              r"\s+(?:should|will|must)\s+be(?=\s))")
_FILL = r"(?:\s+(?:the\s+following\s*:|the|a|an|just|simply|now|currently|still|literally|something\s+like|like)(?=\s))*"
_VALUE = r"(?:`([^`\n]{3,80})`|\"([^\"\n]{3,80})\"|'([^'\n]{3,80})'|([^\s`\"']{3,80}))"
_QUOTED = r"(?:`([^`\n]{3,80})`|\"([^\"\n]{3,80})\"|'([^'\n]{3,80})')"
_NEAR = r"(?:\s+(?:for|on|to|of|at|in)\s+[\w.@/-]+(?:\s+[\w.@/-]+)?)?"       # "for staging", "on the box"
_FAR = r"(?:\s+[\w.@/'-]+){0,7}?"                                             # up to seven plain words, no punctuation

# (pattern, strict). A strict pattern takes an unquoted value only when it does not
# look like an ordinary word: it has a digit, a symbol or a capital inside it.
PATTERNS = [
    # the staging admin password is VALUE / pw: VALUE / API key = VALUE
    (re.compile(r"(?i)\b%s%s%s%s\s*%s" % (CRED, _NEAR, _LINK, _FILL, _VALUE)), False),
    # My PIN for the test phone is VALUE / secret code to unlock the flag is VALUE
    # (a word link only: after several words, a colon or "=" belongs to something else)
    (re.compile(r"(?i)\b%s%s%s%s\s*%s" % (CRED, _FAR, _LINK_WORD, _FILL, _VALUE)), True),
    # and the pass is VALUE
    (re.compile(r"(?i)\b(?:the|my|our|and|root|admin|user|db|test|\w+'s)\s+pass%s%s\s*%s" % (_LINK, _FILL, _VALUE)), True),
    # password `VALUE`, the shared password (VALUE), passwd VALUE for user x
    (re.compile(r"(?i)\b%s\s*\(\s*%s\s*\)" % (CRED, _VALUE)), False),
    (re.compile(r"(?i)\b%s\s+%s" % (CRED, _VALUE)), True),
    # use VALUE as the password / use `VALUE` for the pgpass entry
    (re.compile(r"(?i)\b(?:use|using|enter|type|try|with|set|put)\s+%s\s+(?:as|for|in)\s+(?:the|our|my|a|its)?\s*(?:[\w-]+\s+){0,2}?%s\b" % (_VALUE, CRED)), False),
    # VALUE is the password for the test account / with VALUE as password
    # Any word is taken here, a plain dictionary word included: nothing else would catch
    # "sunflower is the staging password". The credential word must end the phrase, so
    # "bcrypt is the password hasher" is not read as a value.
    (re.compile(r"(?i)(?:^|[\s(])%s\s+(?:is|was)\s+(?:the\s+|our\s+|my\s+|a\s+)(?:[\w-]+\s+){0,2}?%s"
                r"(?=\s*(?:$|[.,;:!?)\n]|\s(?:for|to|on|of|at|in|and|so|if|when|btw|by|here|there|now)\b))" % (_VALUE, CRED)), False),
    (re.compile(r"(?i)(?:^|[\s(])%s\s+(?:is|was|as)\s+(?:the\s+|our\s+|my\s+|a\s+)?(?:[\w-]+\s+){0,2}?%s\b" % (_VALUE, CRED)), True),
    # I set the root password to VALUE
    (re.compile(r"(?i)\b(?:set|sets|change[ds]?|reset|update[ds]?|rotated?)\s+(?:the\s+|our\s+|my\s+)?(?:[\w-]+\s+){0,3}?%s\s+to%s\s+%s" % (CRED, _FILL, _VALUE)), False),
    # log in with admin / VALUE ; creds are deploy:VALUE ; basic auth is preview:VALUE
    (re.compile(r"(?i)\b(?:log\s?in|sign\s?in|login|credentials?|creds|basic\s+auth)\b[^.\n]{0,40}?\b(?:with|as|are|is)\s*[`\"']?[\w.@-]{2,40}\s*[/:]\s*%s" % _VALUE), False),
    # user admin, password VALUE ; username=demo password=VALUE ; login is ops and the password is VALUE
    (re.compile(r"(?i)\b(?:user(?:name)?|login)\s*(?:[:=]|is)?\s*[\w.@-]{2,40}\s*(?:,|and|/|;|\s)\s*(?:the\s+)?%s\s*(?:[:=]|is)?\s*%s" % (CRED, _VALUE)), False),
    # user: x / pass: VALUE
    (re.compile(r"(?i)\bpass\s*[:=]\s*%s" % _VALUE), False),
    # the password part of a URL's user-and-password ; curl -u tester:VALUE ; export DB_PASSWORD=VALUE ; /user:qa VALUE
    (re.compile(r"://[^/\s:@]+:([^/\s@]{3,80})@()()()"), False),
    (re.compile(r"(?i)(?:\s-u|--user)\s+[\w.@-]+:%s" % _VALUE), False),
    (re.compile(r"(?i)\b[A-Za-z0-9_]*(?:pass|pwd|secret|token|api_?key)[A-Za-z0-9_]*=%s" % _VALUE), False),
    (re.compile(r"(?i)/user:[\w.@\\-]+\s+%s" % _VALUE), False),
    # mysql -u root -pVALUE ; --password VALUE ; sshpass -p VALUE
    (re.compile(r"(?i)\b(?:mysql\w*|mariadb|sshpass)\b[^\n|;&]*?\s-p\s?%s" % _VALUE), False),
    (re.compile(r"(?i)(?<![\w-])--?(?:pass(?:word|wd|phrase)?|pwd|requirepass|secret|token|api-?key)(?:=|\s+)%s" % _VALUE), False),
]

# Words that follow "the password is ..." in ordinary talk and are not values.
STOP = frozenset("""
a an the in on at by for from of to with under inside into within and or but not no nor so too very also only
is are was were be been being it its this that these those there here what which who where when why how
stored kept saved set read loaded defined configured located found held hidden hashed encrypted salted generated
rotated expired missing wrong invalid incorrect correct required needed optional mandatory empty blank
different same changed reset used unused available unknown known secret safe unsafe weak strong fine ok okay
something anything nothing whatever now still already never always going coming getting about because
supposed meant handled managed checked validated compared passed sent shared written logged printed leaked
your our my their his her prompt prompts read-only readonly write-only
""".split())


def _clean(value):
    return value.strip().strip(".,;:!?)]}>").strip("([{<").strip()


# A looser test than MENTION: does the message touch the subject at all?
LOOSE = re.compile(r"(?i)\b(?:%s|%s|log\s?in|login|sign\s?in|basic\s+auth|sudo|secret|unlock|keystore|vault|wifi|wi-fi|admin|root)\b"
                   % (_STRONG, _QUALIFIED))
_TECH = re.compile(r"(?i)^(?:sha\d+|md\d|base\d+|oauth\d?|python\d[\d.]*|py\d[\d.]*|es\d{1,4}|node\d+|utf-?\d+|ipv[46]|http[123]|h26[45]|"
                   r"x86[_-]?64|amd64|arm64|aarch64|win(?:32|64)|i18n|l10n|a11y|k8s|e2e|log4j|web3|vue\d|angular\d+|java\d+|php\d|"
                   r"ie\d+|ios\d+|android\d+|macos\d+|ubuntu\d[\d.]*|debian\d+|postgres\d+|pg\d+|mysql\d+|redis\d+|http\d{3}|"
                   r"[a-z]+-?v\d+|v\d[\w.-]*|\d+(?:\.\d+)+\S*|\d+[a-z%]{1,6}|[a-z]{1,3}\d{1,2}|[A-Z]{2,10}-\d+|#?\d+|"
                   r"\d{4}-\d{2}-\d{2}\S*|\d{1,2}:\d{2}\S*|0x[0-9a-f]+)$")
_FILEISH = re.compile(r"^[\w@+-]+(?:\.[\w@+-]+)*\.[A-Za-z]{1,5}\d?$|^[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+$")


def _made_up(token):
    """True for a word that looks invented: letters mixed with digits, or holding a symbol
    such as ! or @, and not a version, a ticket id, a file name or a setting's name."""
    if len(token) < 6 or "/" in token or "\\" in token or token.startswith(("-", ".", "~", "$", "http")):
        return False
    if re.fullmatch(r"[A-Z][A-Z0-9_]*", token) or _TECH.match(token) or _FILEISH.match(token):
        return False
    mixed = re.search(r"[A-Za-z]", token) and re.search(r"\d", token)
    return bool(mixed or re.search(r"[!@#$%^&*+]", token.strip("!")) or (token.endswith("!") and re.search(r"[A-Z]|\d", token)))


def _in_project(token, proj, limit=3000):
    """True when the word is written somewhere in the project's own files (env files excepted):
    then it is project vocabulary, not a secret typed just now."""
    if not proj:
        return False
    seen, needle = 0, token.encode("utf-8", "replace")
    for folder, dirs, files in os.walk(proj):
        dirs[:] = [d for d in dirs if d not in (".git", "node_modules", ".venv", "venv", "dist", "build", ".claude")]
        for name in files:
            if name == ".env" or name.startswith(".env.") or name.endswith(".env"):
                continue
            seen += 1
            if seen > limit:
                return False
            try:
                full = os.path.join(folder, name)
                if os.path.getsize(full) < 1000000:
                    with open(full, "rb") as f:
                        if needle in f.read():
                            return True
            except OSError:
                pass
    return False


def _ordinary_word(value):
    """True for a bare word with no digit, no symbol and no capital inside it."""
    return re.fullmatch(r"[A-Za-z]?[a-z]+", value) is not None


def candidates(prompt, proj=None, known_names=()):
    """Credential values stated in a prompt. In memory only: the caller hashes them."""
    found = set()
    for rx, strict in PATTERNS:
        for m in rx.finditer(prompt):
            groups = m.groups()
            raw = next((g for g in groups if g), None)
            if not raw:
                continue
            quoted = any(groups[i] for i in range(len(groups)) if i % 4 != 3) if len(groups) % 4 == 0 else groups[-1] is None
            value = raw if quoted else _clean(raw)
            if _not_a_value(value, proj, known_names):
                continue
            if strict and not quoted and _ordinary_word(value):
                continue
            found.add(value)
            if not quoted and raw.rstrip(".,;:)") != value:
                found.add(raw.rstrip(".,;:)"))     # "hunter2!" may end in the "!" or not: keep both
    if LOOSE.search(prompt):
        for token in re.findall(r"[^\s`\"'()<>\[\]{},;=]+", prompt):
            for value in {token, token.rstrip(".,:;?"), token.rstrip(".,:;?!")}:
                for part in [value] + [p for p in re.split(r"[:@]", value) if p != value]:
                    if _made_up(part) and not _not_a_value(part, proj, known_names) and not _in_project(part, proj):
                        found.add(part)
    return sorted(found)


def _not_a_value(value, proj, known_names):
    low = value.lower()
    if len(value) < 3 or low in STOP or low in PLAIN_VALUES:
        return True
    if MENTION.fullmatch(value):
        return True                                   # the word "PIN" or "password" itself
    if re.fullmatch(r"<[^>]*>|\{[^}]*\}|\$\{?\w+\}?|x{3,}|\*{3,}|\.{3,}", value):
        return True                                   # a placeholder
    if value in known_names:
        return True                                   # the name of a setting, not its value
    if proj:
        if os.path.exists(os.path.join(proj, value.lstrip("./"))) or (os.path.isabs(value) and os.path.exists(value)):
            return True                               # a path in the project
        if value in _script_names(proj):
            return True                               # a script in the package file
        if _in_project(value, proj):
            return True                               # written in the project's own files: its vocabulary
    return False


def _script_names(proj):
    try:
        with open(os.path.join(proj, "package.json"), encoding="utf-8") as f:
            return set((json.load(f).get("scripts") or {}).keys())
    except (OSError, ValueError, AttributeError):
        return set()


def states_value(text):
    """True when a text itself states a credential's value in a value position
    ("the database password is ..."). Used on notes before they are written: a note
    says where a credential lives, never what it is, even when the value is an
    ordinary word such as a default password.

    Each line is read by itself, without its "- Label:" opening, never two lines as one text.
    Read as one text, a field ending in "deploy token" followed by the next field's label was
    taken for "token: Ends" (played 7 Dec, scenario S.4: clean notes refused in three tries of
    three). No word is exempt because of this: "the credential is stale" is still refused."""
    for line in text.splitlines():
        line = re.sub(r"^\s*(?:[-#]\s*)?(?:[A-Z][A-Za-z ]{1,20}:\s)?", "", line, count=1)
        for rx, strict in PATTERNS:
            for m in rx.finditer(line):
                groups = m.groups()
                raw = next((g for g in groups if g), None)
                if not raw:
                    continue
                value = _clean(raw)
                low = value.lower()
                if len(value) < 3 or low in STOP or MENTION.fullmatch(value) or re.fullmatch(r"<[^>]*>|\{[^}]*\}|\$\{?\w+\}?", value):
                    continue
                if re.fullmatch(r"[A-Z][A-Z0-9_]*", value) or "/" in value or _FILEISH.match(value):
                    continue                      # a setting's name, a path or a file: where it lives
                if strict and _ordinary_word(value):
                    continue
                return True
    return False


def mentions(prompt):
    """True when the prompt talks about a credential at all. (The person's own words are never
    kept verbatim, in this or any other turn: a note holds the agent's restatement only.)"""
    return MENTION.search(prompt) is not None


def fingerprint(value, salt):
    norm = " ".join(value.lower().split())
    return hashlib.sha256((salt + "\n" + norm).encode("utf-8")).hexdigest()[:16]


def fingerprints(values, salt):
    """What is kept in session state: a short salted hash and the word count of each value."""
    return [{"h": fingerprint(v, salt), "n": len(v.split())} for v in values]


def _pieces(text):
    words = text.split()
    out = []
    for w in words:
        out.append(_clean(w.strip("`\"'")))
        out.extend(p for p in re.split(r"[=:,;()\[\]{}\"'`<>]+", w) if p)
    return words, [p for p in out if p]


def hit(text, prints, salt):
    """True when the text contains a fingerprinted value."""
    if not prints or not text:
        return False
    wanted = {p["h"] for p in prints}
    words, pieces = _pieces(text)
    for piece in pieces:
        if fingerprint(piece, salt) in wanted or fingerprint(_clean(piece), salt) in wanted:
            return True
    for n in sorted({p["n"] for p in prints if p["n"] > 1}):
        for i in range(len(words) - n + 1):
            window = " ".join(words[i:i + n])
            if fingerprint(window, salt) in wanted or fingerprint(_clean(window.strip("`\"'")), salt) in wanted:
                return True
    return False
