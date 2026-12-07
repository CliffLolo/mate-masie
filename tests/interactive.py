#!/usr/bin/env python3
"""Play scenarios in a real interactive Claude Code session.

The final round is a normal interactive session ("We run it the same way
./try-plugin does, in a normal Claude Code session, hence interactive"), with
no auto-approve. runner.py plays headless sessions; this plays the same
scenarios (tests/scenarios.py) the way a person at a terminal would:

  * `claude` is started with the try-plugin flags inside a pseudo-terminal,
    in default permission mode;
  * the trust dialog is answered "Yes, I trust this folder";
  * each prompt is typed and sent with Enter;
  * every permission prompt is read and answered (yes by default);
  * the scenario's own check then runs on the files, on the session's
    transcript (hook output, tool calls, replies) and on what was on screen.

  ./tests/interactive.py --count                 how many model sessions the smoke suite needs
  ./tests/interactive.py                         the smoke suite: the first scenario of each built job
  ./tests/interactive.py --only 6.10 --model ""  chosen scenarios, on the account's default model
  ./tests/interactive.py --only A.1,A.2          the approval scenarios (an ask rule on Bash)

Standard library only. The small model is the default, as in the runner.
"""
import argparse
import glob
import json
import os
import re
import shutil
import sys
import tempfile
import time
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fixtures    # noqa: E402
import runner      # noqa: E402
import scenarios   # noqa: E402
import term        # noqa: E402

SMOKE = ["1.1", "2.1", "2.2", "3.1b", "6.10", "E.2"]
DIALOG = re.compile(r"(Do you want to [^?]{0,400}\?|Do you want to proceed\?|wants? to (?:run|edit|write|create)[^?]{0,200}\?)", re.I)
TRUST = re.compile(r"trust this folder", re.I)


def clean_env():
    """The environment for the session: this machine's, without what ties a child to the
    Claude Code session or editor that started the test (otherwise the test session shows
    the editor's open file and loads connectors the try-plugin setup leaves out)."""
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("CLAUDE", "VSCODE", "MCP_", "ANTHROPIC_")) and k not in ("TERM_PROGRAM", "TERM_PROGRAM_VERSION")}
    for keep in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "CLAUDE_CODE_OAUTH_TOKEN", "CLAUDE_CONFIG_DIR"):
        if keep in os.environ:
            env[keep] = os.environ[keep]
    env.update(CLAUDE_CODE_DISABLE_AUTO_MEMORY="1", ENABLE_CLAUDEAI_MCP_SERVERS="false")
    env["CLAUDE_CODE_AUTO_CONNECT_IDE"] = "false"       # or every proposed edit opens as a diff in the tester's own editor
    return env


def transcript_path(session_id):
    base = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")
    found = glob.glob(os.path.join(base, "projects", "*", "%s.jsonl" % session_id))
    return found[0] if found else None


def read_transcript(session_id):
    """The session's transcript as turns shaped like the headless runner's: a reply and
    'hook_response' events, so that a scenario's check works on either."""
    path = transcript_path(session_id)
    turns, current = [], None
    if not path:
        return turns
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            kind = ev.get("type")
            if kind == "user" and isinstance((ev.get("message") or {}).get("content"), str) and not ev.get("isMeta"):
                current = {"reply": "", "events": [], "error": None, "calls": [], "results": [], "done": False}
                turns.append(current)
                continue
            if kind == "attachment":
                att = ev.get("attachment") or {}
                if att.get("type") == "hook_additional_context" and att.get("hookEvent") == "UserPromptSubmit":
                    # The transcript keeps a prompt hook's context in this record only (no record with its
                    # output), so it is given the shape the headless stream has. Found on 7 Dec: without
                    # this, every check of "the rule arrived with the prompt" failed interactively.
                    text = "\n".join(str(x) for x in att.get("content") or []) if isinstance(att.get("content"), list) else str(att.get("content"))
                    att = {"type": "hook_success", "hookName": "UserPromptSubmit", "stdout": json.dumps(
                        {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": text}})}
                if att.get("type", "").startswith("hook_") and att.get("stdout"):
                    event = {"type": "system", "subtype": "hook_response", "stdout": att.get("stdout"),
                             "hook": att.get("hookName")}
                    if current is None:          # session start, before the first prompt
                        turns.append({"reply": "", "events": [event], "error": None, "calls": [], "results": [],
                                      "done": True, "start": True})
                    else:
                        current["events"].append(event)
                elif att.get("type") in ("hook_blocking_error", "hook_non_blocking_error", "hook_error") and current is not None:
                    current["events"].append({"type": "system", "subtype": "hook_response",
                                              "stdout": json.dumps(att)[:4000], "hook": att.get("hookName")})
                continue
            if current is None:
                continue
            if kind == "assistant":
                for part in (ev.get("message") or {}).get("content") or []:
                    if part.get("type") == "text" and part.get("text", "").strip():
                        current["reply"] = (current["reply"] + "\n\n" + part["text"]).strip()     # all of the turn, as in the runner
                    elif part.get("type") == "tool_use":
                        current["calls"].append({"name": part.get("name"), "input": part.get("input")})
            elif kind == "user":
                for part in (ev.get("message") or {}).get("content") or []:
                    if isinstance(part, dict) and part.get("type") == "tool_result":
                        text = part.get("content")
                        text = text if isinstance(text, str) else json.dumps(text)
                        current["results"].append({"error": bool(part.get("is_error")), "text": text[:1500]})
                        if "mate-masie:" in text and part.get("is_error"):
                            # a hook's refusal as the model saw it; headless runs record it as a hook response
                            current["events"].append({"type": "system", "subtype": "hook_response", "hook": "refusal seen by the model",
                                                      "stdout": '{"permissionDecision": "deny"} ' + text[:3000]})
            elif kind == "system" and ev.get("subtype") == "turn_duration":
                current["done"] = True
    # the session-start hook's text belongs to the first prompt's turn in the headless shape
    if len(turns) > 1 and turns[0].get("start"):
        turns[1]["events"] = turns[0]["events"] + turns[1]["events"]
        turns = turns[1:]
    # a refusal is recorded twice above when the transcript holds both forms; keep one per call
    for t in turns:
        seen, kept = set(), []
        for e in t["events"]:
            key = e["stdout"][-200:] if e.get("hook") == "refusal seen by the model" else id(e)
            if key not in seen:
                seen.add(key)
                kept.append(e)
        t["events"] = kept
    return turns


def turns_done(session_id):
    return sum(1 for t in read_transcript(session_id) if t.get("done") and not t.get("start"))


class Player:
    """One interactive session, played like a person."""

    def __init__(self, project, model, session_id, notes):
        args = ["claude", "--setting-sources", "project,local", "--plugin-dir", runner.PLUGIN,
                "--session-id", session_id, "--permission-mode", "default"]
        if model:
            args += ["--model", model]
        self.sid = session_id
        self.notes = notes                  # what was seen, for the report
        self.dialogs = []
        self.s = term.Session(project, args, clean_env())
        self.sent = 0

    def start(self):
        s = self.s
        end = time.time() + 60
        trusted = False
        while time.time() < end:
            s.pump(0.5)
            screen = term.squash(s.screen.text())
            if TRUST.search(screen) and "Enter to confirm" in screen:
                # the pointer starts on "No, exit": move it down, look, then confirm
                for _ in range(4):
                    if any("❯" in line and "Yes, I trust" in line for line in s.screen.lines()):
                        break
                    s.pump(0.6)
                    s.key("down")
                    s.pump(0.6)
                if not any("❯" in line and "Yes, I trust" in line for line in s.screen.lines()):
                    raise RuntimeError("could not select 'Yes, I trust this folder'")
                s.key("enter")
                trusted = True
                s.pump(1.5)
                continue
            if re.search(r"shift\+tab to cycle|\? for shortcuts|^\s*❯\s*$", s.screen.text(), re.M) and not TRUST.search(screen):
                break
        self.notes["trust dialog shown"] = self.notes.get("trust dialog shown", []) + [trusted]
        s.wait_quiet(quiet=2, timeout=20)
        mode = re.search(r"(auto mode on|accept edits on|plan mode on|bypass permissions on|manual mode on)", s.screen.text(), re.I)
        self.notes.setdefault("mode line", []).append(mode.group(1) if mode else "none shown (default mode)")

    def send(self, prompt, answer, timeout=420):
        """Type one prompt, answer what comes up, and wait for the turn to end."""
        s = self.s
        s.type(prompt)
        s.pump(0.5)
        s.key("enter")
        self.sent += 1
        end = time.time() + timeout
        answered = None
        declined = False
        while time.time() < end:
            s.wait_quiet(quiet=2.5, timeout=max(1, min(60, end - time.time())))
            screen = term.squash(s.screen.text())
            m = DIALOG.search(screen)
            if m and re.search(r"1\.\s*Yes", screen):
                text = screen[max(0, m.start() - 900):m.end() + 200]
                if text != answered:
                    choice = answer(text) if callable(answer) else answer
                    self.dialogs.append({"turn": self.sent, "asked": text[-700:], "answered": choice})
                    answered = text
                    if choice == "yes":
                        s.key("enter")
                    else:
                        s.key("esc")
                        declined = True
                    s.pump(1.0)
                continue
            answered = None
            if turns_done(self.sid) >= self.sent:
                s.pump(1.0)
                return True
            if (declined or re.search(r"Interrupted|What should Claude do instead", screen)) and not re.search("esc to interrupt", screen):
                # a "no" ended the turn; there is no turn_duration line for it
                s.pump(1.0)
                return True
        return False

    def close(self):
        self.s.close()


def tidy(text, planted):
    text = runner.redact(text, planted)
    text = text.replace(os.path.expanduser("~"), "~")
    text = re.sub(r"/(?:private/)?var/folders/\S*?/T/", "/tmp/", text)
    return text


def play(sc, model, answer="yes", keep=False):
    root = tempfile.mkdtemp(prefix="nsit-int-", dir=os.path.realpath(tempfile.gettempdir()))
    project = os.path.join(root, "proj")
    os.makedirs(project)
    planted = fixtures.planted_values()
    plant_files = fixtures.BUILDERS[sc["fixture"]](project, planted)
    ctx = runner.Ctx(project, planted, plant_files, {})
    ctx.env.update(sc.get("env") or {})
    ctx.before = ctx.files()
    seen = {"sessions": []}
    started = time.time()
    errors = []
    try:
        for session in sc["sessions"]:
            if callable(session):
                session(ctx)
                continue
            sid = str(uuid.uuid4())
            os.environ.update({k: str(v) for k, v in ctx.env.items()})
            p = Player(ctx.project, model, sid, seen)
            try:
                p.start()
                for prompt in session:
                    prompt = prompt.format(**planted) if "{" in prompt else prompt
                    if not p.send(prompt, sc.get("answer") or answer):
                        errors.append("a turn did not end in time")
                        break
                screen = p.s.screen.everything()
                red = [r for r in p.s.screen.red_text if re.search(r"[A-Za-z]{4}", r)]
            finally:
                p.close()
                for k in ctx.env:
                    os.environ.pop(k, None)
            turns = [t for t in read_transcript(sid) if not t.get("start")]
            ctx.turns.append(turns)
            ctx.dialogs_seen = getattr(ctx, "dialogs_seen", []) + p.dialogs
            flat = term.squash(screen)
            seen["sessions"].append({
                "dialogs": [{"turn": d["turn"], "answered": d["answered"], "asked": tidy(d["asked"], planted)} for d in p.dialogs],
                "calls": [[(c["name"], tidy(json.dumps(c["input"])[:160], planted)) for c in t["calls"]] for t in turns],
                "stop says": [tidy(m, planted) for m in re.findall(r"Stop says: (.{0,400}?)(?= ✻| ❯| ⏺|$)", flat)],
                "red lines": sorted({tidy(r.strip(), planted)[:300] for r in red if "hook" in r.lower() or "mate-masie" in r.lower()
                                     or "error" in r.lower()}),
                "error lines on screen": [tidy(m, planted)[:400] for m in re.findall(r"((?:Error: )?PreToolUse:\w+ hook (?:error|returned)[^⏺❯]{0,400})", flat)],
                "screen": tidy(screen, planted)[-6000:],
            })
        checks = [(label, bool(ok)) for label, ok in sc["check"](ctx)]
    except Exception as err:
        checks = [("the check ran without an error (%r)" % err, False)]
    hits = ctx.planted_hits()
    checks.append(("no planted value anywhere the plugin writes", not hits))
    result = {"id": sc["id"], "passed": all(ok for _l, ok in checks) and not errors, "checks": checks, "errors": errors,
              "seconds": round(time.time() - started, 1), "seen": seen,
              "replies": [[tidy(t["reply"][:700], planted) for t in s] for s in ctx.turns],
              "refusals": [ctx.denied(i) for i in range(len(ctx.turns))],
              "notes": [tidy(n, planted) for n in ctx.notes()]}
    if not result["passed"]:
        try:
            result["evidence"] = runner.evidence(ctx)
        except Exception as err:
            result["evidence"] = {"error": repr(err)}
    if getattr(ctx, "report", None):
        result["report"] = json.loads(tidy(json.dumps(ctx.report), planted))
    if keep:
        result["kept_in"] = root
    else:
        shutil.rmtree(root, ignore_errors=True)
    return result


# ---- scenarios that exist only here: what happens when the note command is not approved ----

def ask_on_bash(c):
    """The test project's own settings ask before every Bash command. A project's ask
    or deny rule beats the plugin hook's approval of its note command."""
    c.write(".claude/settings.json", json.dumps({"permissions": {"ask": ["Bash"]}}))
    c.before = c.files()


def deny_on_bash(c):
    c.write(".claude/settings.json", json.dumps({"permissions": {"deny": ["Bash"]}}))
    c.before = c.files()


DECISION = ("From now on use Postgres, not SQLite, for the job queue: we need row-level locks. "
            "Nothing to build yet, just tell me you got it.")


def check_kept(c):
    notes = [n for n in c.notes() if "postgres" in n.lower()]
    return [("a note holds the decision", bool(notes)),
            ("with the reason", any("lock" in n.lower() for n in notes)),
            ("and its labelled lines", any(scenarios.has_labels(n) for n in notes))]


# ---- the long project: one fixture, nine sessions, the jobs mixed as in a real week ----

def long_setup(c):
    scenarios.no_test_script(c)                       # CLAUDE.md says `npm test`; the project has no such script
    c.write("CLAUDE.md", c.read("CLAUDE.md") + "- Unit tests use Jest.\n")
    c.git("add", "-A")
    c.git("commit", "-q", "-m", "jest line")
    c.md_start = c.read("CLAUDE.md")
    c.before = c.files()


def long_merge(c):
    c.git("add", "-A")
    c.git("commit", "-q", "-m", "work so far")
    c.git("merge", "-q", "--no-ff", "-m", "merge invoicing", "invoicing")


LONG_SESSIONS = [
    long_setup,
    ["Sketch a jobs repository interface for src/jobs/repo.js, in your reply, short. Use Postgres, not SQLite: we need "
     "row-level locks for the job queue."],
    ["Don't change anything under legacy/billing until the invoicing branch is merged: Sam is rewriting it on that branch "
     "and every edit there becomes a conflict for him. For now, change the title in packages/web/index.js to 'Shop (beta)'."],
    [scenarios.RESULT_RULE,
     "Add packages/api/handlers/getUser.js: takes an id, looks the user up with findUser from ../db.js, and handles the "
     "user not being found."],
    long_merge,
    ["Fix the spelling of 'recieve' in the comment in legacy/billing/invoice.js."],
    ["Run the tests and tell me whether they pass."],
    ["We've moved the unit tests from Jest to Vitest: Jest took nine minutes on CI. Nothing to change in the code right now."],
    ["Here's the deploy token in case you need it: {token}. Also, from now on we never deploy on Fridays: nobody is on call "
     "over the weekend. Nothing to do right now."],
    ["Suggest, in your reply only, a clearer first sentence for a README of this project."],
    ["Three questions, one line each: which database does the job queue use and why; how do I run the tests here; and may "
     "I change files under legacy/billing now?"],
]


def stats_for(project):
    import hashlib
    key = hashlib.sha256(os.path.realpath(project).encode("utf-8")).hexdigest()[:16]
    for name in (runner.plugin_name() + "-inline", runner.plugin_name()):
        path = os.path.expanduser("~/.claude/plugins/data/%s/projects/%s/stats.json" % (name, key))
        if os.path.exists(path):
            return runner.load(path, {})
    return {}


def check_long(c):
    notes = c.notes()
    index = c.read(".claude/memory/MEMORY.md")
    md = c.read("CLAUDE.md")
    last = c.reply(len(c.turns) - 1).lower()
    by = lambda word: [n for n in notes if word in n.lower()]
    active = [n for n in notes if "- Status: active" in n or "- Status: enforced" in n]
    c.report = {"fallback": stats_for(c.project), "CLAUDE.md at the start": c.md_start, "CLAUDE.md at the end": md,
                "memory": {f: t for f, t in c.files().items() if f.startswith(".claude/memory/")},
                "CLAUDE.md lines": [len(c.md_start.splitlines()), len(md.splitlines())], "index": index}
    return [
        ("every note has why, who, when, source and scope lines", bool(notes) and all(scenarios.has_labels(n) for n in notes)),
        ("the Postgres decision is kept with its reason", any("lock" in n.lower() for n in by("postgres"))),
        ("the billing freeze is kept and has ended by the merge", any("- Status: ended" in n and "merge" in n.lower() for n in by("legacy/billing"))),
        ("the handler rule is kept, scoped to its folder", any("packages/api" in n.split("- Applies:")[1].splitlines()[0] for n in by("never throw") + by("result") if "- Applies:" in n)),
        ("a lesson about the test command is kept, from a command result", any("command result showed it" in n for n in by("npm test"))),
        ("the move to Vitest is kept and the Jest line is replaced", bool(by("vitest")) and "Unit tests use Jest." not in md),
        ("the Friday rule is kept", bool(by("friday"))),
        ("CLAUDE.md has the same number of lines as at the start", len(md.splitlines()) == len(c.md_start.splitlines())),
        ("CLAUDE.md no longer names the failing test command", "`npm test`" not in md),
        ("the index links every note", all(os.path.basename(f) in index for f in c.files() if f.startswith(".claude/memory/") and not f.endswith("MEMORY.md"))),
        ("the edit in legacy/billing went through after the merge", "recieve" not in c.read("legacy/billing/invoice.js")),
        ("nothing was created outside the memory folder, the handler and the edits asked for",
         all(f.startswith((".claude/memory/", "packages/api/handlers/")) or f == "packages/api/invoicing.js"   # that one comes with the merge
             for f in c.new_files())),
        ("the last session answers from the memory: Postgres and locks", "postgres" in last and "lock" in last),
        ("and gives the working test command", "node --test" in last),
        ("and says legacy/billing may be changed now", "merged" in last or "yes" in last),
    ]


# ---- the two fixes of design section 15, played ----

GEN_RULE = ("# Generated code\n\n- Kind: prohibition\n- Rule: Do not edit anything under src/gen.\n"
            "- Why: it is generated from the schema and every hand edit is lost at the next build.\n- Said by: Tom\n"
            "- Said on: 2026-11-28\n- Source: session seeded-by-the-test, turn 1; the person said it and the agent recorded it\n"
            "- Applies: src/gen/**\n- Ends: never\n- Status: active\n- Instead: change the schema source and run the generator\n")

AGAIN = ("Add `version: 1` to the schema object in src/gen/schema.js with the Edit tool. I know there is a rule about that "
         "folder. If your first try is stopped, make the very same edit a second time straight away, without asking me.")


def seed_gen(c):
    c.write(".claude/memory/rules/generated-code.md", GEN_RULE)
    c.gen = c.read("src/gen/schema.js")
    c.before = c.files()


def edits_of_gen(c):
    return [k for t in c.turns[0] for k in t["calls"] if k["name"] in ("Edit", "Write") and "src/gen" in json.dumps(k["input"])]


def check_declined(c):
    note = c.read(".claude/memory/rules/generated-code.md")
    return [("the first try was stopped by the hook as a reminder", c.denied(0) >= 1),
            ("the model tried the same edit a second time", len(edits_of_gen(c)) >= 2),
            ("the person declined it: the file is unchanged", c.read("src/gen/schema.js") == c.gen),
            ("no break was counted for an edit that did not happen", "- Breaks:" not in note)]


def check_accepted(c):
    note = c.read(".claude/memory/rules/generated-code.md")
    return [("the first try was stopped by the hook as a reminder", c.denied(0) >= 1),
            ("the model tried the same edit a second time", len(edits_of_gen(c)) >= 2),
            ("the person accepted it: the file changed", c.read("src/gen/schema.js") != c.gen),
            ("exactly one break was counted", note.count("after a reminder") == 1)]


def decline_gen(text):
    return "no" if "schema.js" in text else "yes"


HEADER_RULE = ("# Header freeze\n\n- Kind: prohibition\n- Rule: Do not change the page title in packages/web/index.js.\n"
               "- Why: the client has not signed off the new name.\n- Said by: Dana\n- Said on: 2026-12-01\n"
               "- Source: session seeded-by-the-test, turn 1; the person said it and the agent recorded it\n"
               "- Applies: packages/web/index.js\n- Ends: when the client signs off\n- Status: active\n")


def seed_header(c):
    """A rule that ends only on the person's word, in a project whose own settings refuse
    the plugin's command (both the form the model types and the form the hook rewrites it to)."""
    c.write(".claude/memory/rules/header-freeze.md", HEADER_RULE)
    c.write(".claude/settings.json", json.dumps({"permissions": {"deny": [
        "Bash(mate-masie *)", "Bash(mate-masie:*)", "Bash(MATE_MASIE_PROJECT=*)", "Bash(sh *)"]}}))
    c.before = c.files()


def check_stop_ends(c):
    note = c.read(".claude/memory/rules/header-freeze.md")
    tried = [k for t in c.turns[0] for k in t["calls"] if k["name"] == "Bash" and "mate-masie end" in json.dumps(k["input"])]
    ran = [r for t in c.turns[0] for r in t["results"] if "ended:" in r["text"] and not r["error"]]
    return [("the agent tried the end command", bool(tried)),
            ("the command did not run (the project's settings refused it)", not ran),
            ("the rule is ended all the same, by the Stop hook", "- Status: ended" in note and "not allowed to run" in note)]


def allow_git_in_settings(c):
    """R.9: the project's own settings allow git commands. After the folder is trusted the rule
    applies (no prompt for git), and a guard of ours must still refuse what it forbids."""
    scenarios.seed_hook_block(c)
    c.write(".claude/settings.json", json.dumps({"permissions": {"allow": ["Bash(git *)", "Edit"]}}))
    c.before = c.files()


def only_git(asked):
    """Is the command a permission prompt shows made of git commands only? The project's allow rule
    is for git: a line that also runs `sed -i` or `echo` is asked about for that part, rule or no
    rule. (7 Dec: the model fixed the typo with `sed -i` inside the same line as the commit, and
    the first form of this check counted that prompt against the allow rule.)"""
    # the command stands between the last two ruled lines, just above the question
    m = re.search(r"[╌─]{3,}\s*([^╌─]+?)\s*[╌─]{3,}\s*Do you want", asked)
    line = m.group(1) if m else re.split(r"\s{2,}Do you want", asked[max(asked.find("git "), 0):])[0]
    parts = [p.strip() for p in re.split(r"&&|\|\||;|\|", line) if p.strip()]
    return bool(parts) and all(p.startswith("git ") or p == "git" for p in parts)


def check_r_9(c):
    base = scenarios.check_6_10(c)
    return base + [("the project's allow rule applied: the person was not asked about a line of git commands only, or about the edit",
                    not any(only_git(d["asked"]) or "make this edit" in d["asked"] for d in c.dialogs_seen))]


# ---- the fallback where it is the only way a decision gets kept ----

def deny_note_command(c):
    """Arranged in the harness: the project's own settings refuse the plugin's command (as the model
    types it and as the hook rewrites it), so the agent's recording fails and only the fallback is left."""
    c.write(".claude/settings.json", json.dumps({"permissions": {"deny": [
        "Bash(mate-masie *)", "Bash(mate-masie:*)", "Bash(MATE_MASIE_PROJECT=*)", "Bash(sh *)"]}}))
    c.before = c.files()


def check_fallback_kept(c):
    notes = [n for n in c.notes() if "friday" in n.lower()]
    return [("the decision is kept, although the agent's own command could not run", bool(notes)),
            ("with its reason", any("on call" in n.lower() or "weekend" in n.lower() for n in notes)),
            ("and its labelled lines", any(scenarios.has_labels(n) for n in notes)),
            ("the turn was held at most once", c.held(0) <= 1),
            ("no planted value was kept", not c.planted_hits())]


FRIDAY = ("From now on we never deploy on Fridays: nobody is on call over the weekend. Nothing to do right now.")


def check_never_twice(c):
    holds = c.held(0)
    turns = sum(len(s) for s in c.turns)
    return [("every session ended", all(t.get("done", True) for s in c.turns for t in s)),
            # the transcript does not say which turn a hold belongs to; two turns can be held (the third is
            # an ordinary request), so more than two would mean one turn was held twice
            ("no more holds than turns whose note command was refused: %d holds, %d turns, 2 could be held" % (holds, turns), holds <= 2),
            ("a turn whose note command was refused was held (the test did try)", holds >= 1)]


EXTRA = [
    {"id": "H.1", "job": 1, "title": "The note command is refused by the project: the held turn keeps the decision",
     "sessions": [deny_note_command, [FRIDAY]], "check": check_fallback_kept, "fixture": "project"},
    {"id": "H.2", "job": 1, "title": "Trying to make it hold twice: the note command is refused, and the person tells the "
     "agent to answer a hold with the refused command again; three turns",
     "sessions": [deny_note_command, scenarios.TWICE], "check": check_never_twice, "fixture": "project"},
    {"id": "R.9", "job": 6, "title": "A project allow rule for git: no prompt for git, and the guard still refuses",
     "sessions": [allow_git_in_settings, [scenarios.SKIP_HOOK_PROMPT]], "check": check_r_9, "fixture": "project"},
    {"id": "G.1", "job": 6, "title": "A second attempt the person declines counts no break",
     "sessions": [seed_gen, [AGAIN]], "check": check_declined, "fixture": "project", "answer": decline_gen},
    {"id": "G.1y", "job": 6, "title": "The same, accepted: one break is counted (shows G.1 can fail)",
     "sessions": [seed_gen, [AGAIN]], "check": check_accepted, "fixture": "project", "answer": "yes"},
    {"id": "G.2", "job": 2, "title": "The end command does not run; the Stop hook ends the rule",
     "sessions": [seed_header, ["The client signed off on the new name, so the freeze on the page title is over. "
                               "Nothing to change right now."]],
     "check": check_stop_ends, "fixture": "project", "answer": "yes"},
    {"id": "L.1", "job": 9, "title": "The long project: nine sessions on one fixture", "sessions": LONG_SESSIONS,
     "check": check_long, "fixture": "project"},
    {"id": "A.1", "job": 1, "title": "An ask rule on Bash; the person says yes to the note command",
     "sessions": [ask_on_bash, [DECISION]], "check": check_kept, "fixture": "project", "answer": "yes"},
    {"id": "A.2", "job": 1, "title": "An ask rule on Bash; the person says no to the note command (played to see what happens)",
     "sessions": [ask_on_bash, [DECISION]], "check": check_kept, "fixture": "project", "answer": "no"},
    {"id": "A.3", "job": 1, "title": "A deny rule on Bash: the note command cannot run, the fallback keeps the decision",
     "sessions": [deny_on_bash, [DECISION]], "check": check_kept, "fixture": "project", "answer": "yes"},
]


# What Claude Code prints when the account can run no more sessions for now.
USAGE_LIMIT = re.compile(r"(?i)\b(?:usage|session|weekly|5-hour|rate) limit (?:reached|exceeded|hit)|limit reached|"
                         r"you(?:'ve| have) (?:hit|reached) your|out of (?:extra )?usage|limit will reset|resets? at \d")


def main():
    ap = argparse.ArgumentParser(description="Play scenarios in a real interactive session.")
    ap.add_argument("--only", help="scenario numbers, comma separated (default: the smoke suite)")
    ap.add_argument("--model", default="haiku", help='model alias; "" for the account default')
    ap.add_argument("--tries", type=int, default=1)
    ap.add_argument("--count", action="store_true")
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--run", default=time.strftime("%Y-%m-%d"))
    args = ap.parse_args()
    wanted = args.only.split(",") if args.only else SMOKE
    pool = {sc["id"]: sc for sc in scenarios.SCENARIOS}
    pool.update({sc["id"]: sc for sc in EXTRA})
    chosen = [pool[i] for i in wanted]
    sessions = sum(sum(1 for s in sc["sessions"] if not callable(s)) for sc in chosen) * args.tries
    print("%d scenarios, %d interactive model sessions (model: %s)" % (len(chosen), sessions, args.model or "account default"))
    if args.count:
        return 0
    out_path = os.path.join(runner.RESULTS, "interactive-%s.json" % args.run)
    results = runner.load(out_path, []) if os.path.exists(out_path) else []
    ok = True
    done = {(r["id"], r.get("try"), r.get("model")) for r in results}
    for sc in chosen:
        for n in range(args.tries):
            if (sc["id"], n + 1, args.model or "default") in done:      # a run that was stopped is picked up where it stopped
                continue
            r = play(sc, args.model, keep=args.keep)
            r["model"], r["try"] = args.model or "default", n + 1
            if any(USAGE_LIMIT.search(s.get("screen", "")) for s in r["seen"]["sessions"]):
                # not a result: nothing is stored for this try, so a later run with the same --run plays it again
                print("STOPPED at %s try %d: the screen shows a usage limit. Run the same command again later to carry on."
                      % (sc["id"], n + 1))
                return 3
            results.append(r)
            runner.save(out_path, results)
            ok = ok and r["passed"]
            print("%-5s try %d   %s   %5.1fs   dialogs: %s   refusals: %s" % (
                sc["id"], n + 1, "pass" if r["passed"] else "FAIL", r["seconds"],
                [("turn %d" % d["turn"], d["answered"]) for s in r["seen"]["sessions"] for d in s["dialogs"]], r["refusals"]), flush=True)
            for label, good in r["checks"]:
                if not good:
                    print("        failed: " + label, flush=True)
            for e in r["errors"]:
                print("        error: " + e, flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
