"""The fallback: when a flagged turn ends and the agent recorded nothing, a
small model reads the person's last message and says whether it holds
something to keep.

It runs at Stop, attached, so the files are there when the turn is over.
It never runs on a tool hook, never more than once a turn, and never when
it is switched off (MATE_MASIE_EXTRACTOR=off, or "extractor": false in
.claude/mate-masie.json). Every run is said on screen and counted.

The person's message is read from the session transcript into memory and
is not copied anywhere. What the model returns goes through the same
checked write as everything else.
"""
import json
import os
import re
import subprocess
import tempfile
import time

import notes
import paths

LIMIT_SECONDS = 20
MARKER = ".mate-masie-nested"

SYSTEM = (
    "You read one message a person sent to a coding assistant and decide whether it states something the project "
    "should remember after this session: a decision (with its reason if given), a rule or prohibition, a correction "
    "of how the assistant works, or a condition such as 'until X'. A question, a request for an opinion, a one-off "
    "task, something still undecided, or a message saying that an earlier rule has ended or been lifted is NOT to be kept. Record what the person stated as their decision even if "
    "it may not be in the code yet. Never copy the value of a password, key, token or setting: name the setting "
    "and what it is for. Answer with JSON only, no prose and no code fence: "
    '{"keep": false} or {"keep": true, "kind": "decision|rule|prohibition|lesson", "title": "a few words", '
    '"rule": "one sentence: what holds from now on", "why": "the reason the person gave, or: not given", '
    '"said_by": "the names the person gave for who decided, or empty", '
    '"applies": "everywhere, or a folder or file pattern, or a kind of task", '
    '"triggers": "comma-separated words someone would use when this matters", "ends": "never, or the condition"}'
)


def switched_off(proj):
    if os.environ.get("MATE_MASIE_EXTRACTOR", "").lower() in ("off", "0", "false", "no"):
        return True
    try:
        with open(os.path.join(proj, ".claude", "mate-masie.json"), encoding="utf-8") as f:
            return json.load(f).get("extractor") is False
    except (OSError, ValueError, AttributeError):
        return False


def nested(cwd):
    """True inside the extractor's own nested session: its folder holds a marker file."""
    return bool(cwd) and os.path.exists(os.path.join(cwd, MARKER))


def last_prompt(transcript_path):
    """The person's last typed message, from the transcript. Kept in memory only."""
    last = ""
    try:
        with open(transcript_path, encoding="utf-8", errors="replace") as f:
            for line in f:
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if row.get("type") != "user" or row.get("isMeta"):
                    continue
                content = (row.get("message") or {}).get("content")
                if isinstance(content, str):
                    last = content
                elif isinstance(content, list):
                    if any(isinstance(b, dict) and b.get("type") == "tool_result" for b in content):
                        continue
                    texts = [b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text"]
                    if texts:
                        last = "\n".join(texts)
    except OSError:
        pass
    return last


def command():
    """The nested call, exactly as it is started."""
    return ["claude", "-p", "--model", "haiku", "--output-format", "json", "--no-session-persistence",
            "--tools", "", "--disable-slash-commands", "--strict-mcp-config",
            "--settings", '{"disableAllHooks":true}', "--setting-sources", "", "--system-prompt", SYSTEM]


def run(prompt, known_titles):
    """Ask the small model. Returns (item or None, seconds, error or None).

    The call logs in the way any `claude` started from this process would: from the keychain
    or the credentials file of the config folder, or from an API key in the environment.
    It cannot use a login that exists only as CLAUDE_CODE_OAUTH_TOKEN in the outer session's
    environment: Claude Code does not pass that variable to hook processes (seen 7 Dec), and
    the plugin does not go looking for it."""
    cmd = command()
    env = dict(os.environ)
    env["MATE_MASIE_NESTED"] = "1"
    text = "Already kept in this project (do not repeat these): %s\n\nThe person's message:\n\n%s" % (
        "; ".join(known_titles[:60]) or "nothing yet", prompt[:6000])
    started = time.time()
    try:
        with tempfile.TemporaryDirectory() as cwd:
            open(os.path.join(cwd, MARKER), "w").close()
            done = subprocess.run(cmd, input=text, capture_output=True, text=True, timeout=LIMIT_SECONDS,
                                  env=env, cwd=cwd, start_new_session=True)
        answer = json.loads(done.stdout)
        if not isinstance(answer, dict) or answer.get("is_error"):
            # for instance not logged in, or the account refused the call: say so, do not report "nothing to keep"
            return None, round(time.time() - started, 1), (
                "the small model call did not succeed (it starts its own `claude`, which could not log in or was "
                "refused; a login given only as CLAUDE_CODE_OAUTH_TOKEN is not passed on to it)")
        reply = answer.get("result", "")
        m = re.search(r"\{.*\}", reply, re.S)
        item = json.loads(m.group(0)) if m else {}
    except subprocess.TimeoutExpired:
        return None, round(time.time() - started, 1), "it took longer than %d seconds and was stopped" % LIMIT_SECONDS
    except (OSError, ValueError) as err:
        return None, round(time.time() - started, 1), type(err).__name__
    seconds = round(time.time() - started, 1)
    if not isinstance(item, dict) or not item.get("keep") or not notes.one_line(item.get("rule")):
        return None, seconds, None
    return item, seconds, None


def to_note(item, prompt, session_id, turn, fallback_name):
    """Validate what the model returned. A name is kept only if it is in the person's message."""
    kind = notes.one_line(item.get("kind")).lower()
    said = notes.one_line(item.get("said_by"))
    names = [n for n in re.findall(r"[A-Z][a-zA-Z'-]+", said) if n.lower() in prompt.lower()]
    said = ", ".join(dict.fromkeys(names)) if names else ""
    if said and re.search(r"(?i)\b(?:and i|we|me and|myself)\b", prompt):
        said += " and " + (fallback_name or "the person in the session")
    return {
        "title": notes.one_line(item.get("title")) or notes.one_line(item.get("rule"))[:60],
        "kind": kind if kind in notes.KINDS else "decision",
        "rule": notes.one_line(item.get("rule")),
        "why": notes.one_line(item.get("why")) or "not given",
        "said by": said or fallback_name or "the person in the session",
        "said on": time.strftime("%Y-%m-%d"),
        "recorded by": "",
        "source": "session %s, turn %s; the person said it; read from their message by a small model because "
                  "the agent recorded nothing" % (session_id or "unknown", turn),
        "applies": notes.one_line(item.get("applies")) or "everywhere",
        "triggers": notes.one_line(item.get("triggers")),
        "ends": notes.one_line(item.get("ends")) or "never",
        "status": "active",
    }


def count(proj, **add):
    """Running totals for the README's numbers: turns, flagged turns, runs, seconds, kept."""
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
