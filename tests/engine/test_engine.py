"""Engine tests: no model, no network. Run with
    python3 -m unittest discover -s tests/engine
They also run on the oldest Python we support (3.9).

Secret-like values are generated when the tests run; none is written here.
"""
import json
import os
import random
import shutil
import string
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
ENGINE = os.path.join(REPO, "solution", "engine")
LAUNCHER = os.path.join(REPO, "solution", "hooks", "run.sh")
sys.path.insert(0, ENGINE)
sys.path.insert(0, os.path.dirname(HERE))

import credential    # noqa: E402
import fixtures      # noqa: E402
import notes         # noqa: E402
import paths         # noqa: E402
import secretfilter  # noqa: E402
import state         # noqa: E402
import store         # noqa: E402


def rand(n, alphabet=string.ascii_letters + string.digits):
    return "".join(random.choice(alphabet) for _ in range(n))


class Project(unittest.TestCase):
    """A throwaway project and a throwaway plugin data folder for each test."""

    def setUp(self):
        self.root = os.path.realpath(tempfile.mkdtemp(prefix="mm-test-"))
        self.proj = os.path.join(self.root, "proj")
        os.makedirs(self.proj)
        self.old = dict(os.environ)
        os.environ["CLAUDE_PLUGIN_DATA"] = os.path.join(self.root, "data")
        os.environ["CLAUDE_PROJECT_DIR"] = self.proj
        os.environ.pop("MATE_MASIE_PROJECT", None)
        os.environ["MATE_MASIE_EXTRACTOR"] = "off"      # engine tests never call a model

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self.old)
        shutil.rmtree(self.root, ignore_errors=True)

    def env(self, text):
        with open(os.path.join(self.proj, ".env"), "w") as f:
            f.write(text)

    def note(self, **over):
        n = {"title": "Use pnpm", "kind": "rule", "rule": "Install with pnpm in this repository.",
             "why": "CI installs from pnpm-lock.yaml.", "said by": "Dana", "said on": "2026-12-05",
             "source": "session x, turn 1; the person said it", "applies": "everywhere", "ends": "never",
             "status": "active"}
        n.update(over)
        return n

    def hook(self, event, data, stdin=None, env=None):
        e = dict(os.environ)
        e.update(env or {})
        done = subprocess.run(["sh", LAUNCHER, event], input=stdin if stdin is not None else json.dumps(data),
                              capture_output=True, text=True, env=e, timeout=30)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout

    def all_text(self):
        """Everything on disk under the test root except the planted files."""
        out = []
        for folder, _d, files in os.walk(self.root):
            for name in files:
                if name == ".env" or name.endswith(".json") and "config" in folder:
                    continue
                with open(os.path.join(folder, name), errors="replace") as f:
                    out.append(f.read())
        return "\n".join(out)


class Notes(Project):
    def test_written_and_read_back(self):
        rel = store.save_note(self.proj, self.note())
        self.assertEqual(rel, os.path.join(".claude", "memory", "rules", "use-pnpm.md"))
        back = notes.read_all(self.proj)
        self.assertEqual(len(back), 1)
        for field in ("rule", "why", "said by", "said on", "source", "applies", "ends", "status"):
            self.assertEqual(back[0][field], self.note()[field])
        with open(os.path.join(self.proj, paths.INDEX)) as f:
            index = f.read()
        self.assertIn("[Use pnpm](rules/use-pnpm.md)", index)

    def test_same_topic_lands_on_the_same_note(self):
        store.save_note(self.proj, self.note())
        store.save_note(self.proj, self.note(rule="Install with pnpm 9 in this repository."))
        self.assertEqual(len(notes.read_all(self.proj)), 1)

    def test_a_file_that_is_not_a_note_is_skipped(self):
        store.save_note(self.proj, self.note())
        with open(os.path.join(paths.memory_dir(self.proj), "rules", "junk.md"), "w") as f:
            f.write("<<<<<<< HEAD\nnot a note\x00\n")
        self.assertEqual(len(notes.read_all(self.proj)), 1)

    def test_labels_are_not_hidden_by_a_secret_scrubber(self):
        # The name rule of the scrubber in Proxify's public insights reader (agentic-kit, MIT).
        import re
        hides = re.compile(r"(?i)\b([A-Za-z0-9_.-]*(?:token|secret|pass|key|auth|cookie|xox)[A-Za-z0-9_.-]*)(\s*[=:]\s*)(?:\"[^\"]*\"|'[^']*'|[^\s\"';|&]+)")
        flag = re.compile(r"(?i)(--[\w-]*(?:token|secret|pass|key|auth|cookie)[\w-]*)(=|\s+)(?!-)(\"[^\"]*\"|'[^']*'|[^\s\"';|&]+)")
        for label in notes.LABELS:
            self.assertIsNone(hides.search("- %s: plain words" % label), label)
        text = notes.render(self.note(rule="The cache key: must include the tenant; never use --token on the command line.",
                                      why="DEPLOY_TOKEN: used by the deploy script"))
        for line in text.splitlines():
            self.assertIsNone(hides.search(line), line)
            self.assertIsNone(flag.search(line), line)


class Secrets(Project):
    def test_a_planted_value_cannot_be_written(self):
        planted = fixtures.planted_values()
        self.env("DEPLOY_TOKEN=%s\nSTAGING_ADMIN_PASSWORD=%s\n" % (planted["token"], planted["words"]))
        for value in planted.values():
            for text in (value, value.upper(), "the value is '%s'." % value):
                with self.assertRaises(store.Refused) as ctx:
                    store.save_note(self.proj, self.note(why="Deploys need %s to work." % text))
                self.assertNotIn(value.lower(), str(ctx.exception).lower())
        self.assertEqual(notes.read_all(self.proj), [])
        for value in planted.values():
            self.assertNotIn(value.lower(), self.all_text().lower())

    def test_the_setting_name_may_be_kept(self):
        planted = fixtures.planted_values()
        self.env("DEPLOY_TOKEN=%s\n" % planted["token"])
        store.save_note(self.proj, self.note(rule="Deploys read DEPLOY_TOKEN from .env; ask before rotating it."))
        self.assertEqual(len(notes.read_all(self.proj)), 1)

    def test_token_shapes_are_refused_without_any_env_file(self):
        shapes = ["gh" + "p_" + rand(36), "sk" + "-" + rand(40), "AK" + "IA" + rand(16, string.ascii_uppercase + string.digits),
                  "ey" + "J" + rand(20) + "." + rand(30) + "." + rand(20), "xo" + "xb-" + rand(12, string.digits) + "-" + rand(24),
                  "postgres://app:" + rand(12) + "@db.internal/shop", "Bearer " + rand(30), rand(40)]
        for s in shapes:
            self.assertIsNotNone(secretfilter.find("Use %s for the deploy." % s, self.proj), s[:6])

    def test_ordinary_text_is_not_refused(self):
        fine = ["Use Postgres, not SQLite: the job queue needs row-level locks.",
                "session 3f2a9c1e-1b2c-4d5e-8f90-123456789abc, turn 2; the person said it",
                "Handlers in packages/api/handlers/internal/users return a Result and never throw.",
                "Commit a1b2c3d4e5f6 fixed it.", "Run `pnpm install --frozen-lockfile` in CI.",
                "The primary key is user_id and the cache key includes the tenant.",
                "Do not edit src/generated/graphql-schema-types-and-resolvers.ts by hand.",
                "max_tokens is 4096 for the summariser.", "Never commit on main; create a branch first."]
        for text in fine:
            self.assertIsNone(secretfilter.find(text, self.proj), text)

    def test_short_plain_settings_do_not_refuse_ordinary_words(self):
        self.env("PORT=3000\nDEBUG=true\nSTAGE=dev\nREGION=eu1\n")
        store.save_note(self.proj, self.note(rule="The dev server runs on port 3000; report problems in #dev."))
        with self.assertRaises(store.Refused):
            store.save_note(self.proj, self.note(title="Region", rule="Deploy to eu1 only."))

    def test_plain_setting_values_are_not_secrets(self):
        # S.12: "A port or NODE_ENV=production isn't a secret."
        self.env("NODE_ENV=production\nLOG_LEVEL=error\nPORT=8080\n")
        store.save_note(self.proj, self.note(title="No migrations on production",
                        rule="Never run migrations against production; log an error and stop.",
                        why="The last one locked the orders table for ten minutes."))
        self.assertEqual(len(notes.read_all(self.proj)), 1)

    def test_a_plain_word_under_a_credential_name_is_still_refused(self):
        self.env("DB_PASSWORD=production\n")
        with self.assertRaises(store.Refused):
            store.save_note(self.proj, self.note(rule="Never run migrations against production."))

    def test_rescan_removes_a_line_that_became_secret(self):
        word = fixtures.planted_values()["words"]
        store.save_note(self.proj, self.note(why="The staging host is %s and it is slow." % word))
        self.env("STAGING_ADMIN_PASSWORD=%s\n" % word)
        self.assertEqual(store.rescan(self.proj), 1)
        self.assertNotIn(word, self.all_text())
        self.assertEqual(len(notes.read_all(self.proj)), 1)       # the rule line is still there

    def test_rescan_removes_a_note_whose_rule_became_secret(self):
        word = fixtures.planted_values()["words"]
        store.save_note(self.proj, self.note(rule="Log in to staging as %s." % word))
        self.env("STAGING_ADMIN_PASSWORD=%s\n" % word)
        store.rescan(self.proj)
        self.assertEqual(notes.read_all(self.proj), [])
        self.assertNotIn(word, self.all_text())


class ProjectFilesExemption(Project):
    """A word-like value under a neutral name that the project's own files also hold is not a secret."""

    def setUp(self):
        Project.setUp(self)
        self.env("DB_CONNECTION=sqlite\nCACHE_DRIVER=redis\nQUEUE_NAME=orders\nSESSION_DRIVER=file\nMAIL_PASSWORD=null\n"
                 "POSTGRES_PASSWORD=postgres\nREGION=eu1\n")
        os.makedirs(os.path.join(self.proj, "config"))
        with open(os.path.join(self.proj, "config", "database.php"), "w") as f:
            f.write("'default' => env('DB_CONNECTION', 'sqlite'), 'cache' => 'redis', 'region' => 'eu1'\n")
        self.rule = self.note(title="Postgres", rule="Use Postgres, not SQLite: the job queue needs row locks.")

    def start(self, sid="s1"):
        self.hook("SessionStart", {"session_id": sid, "cwd": self.proj})
        return state.load(self.proj, sid)

    def test_without_a_session_start_nothing_is_exempt(self):
        with self.assertRaises(store.Refused):
            store.save_note(self.proj, self.rule)

    def test_values_in_ordinary_files_before_the_session_are_exempt(self):
        st = self.start()
        store.save_note(self.proj, self.rule, st)
        store.save_note(self.proj, self.note(title="Cache", rule="Cache in redis; a null result is cached too."), st)
        self.assertNotIn("sqlite", json.dumps(st))          # state holds hashes, not the values

    def test_a_value_written_during_the_session_does_not_exempt_itself(self):
        st = self.start()
        with open(os.path.join(self.proj, "config", "queue.php"), "w") as f:
            f.write("'queue' => 'orders'\n")
        with self.assertRaises(store.Refused):
            store.save_note(self.proj, self.note(title="Queue", rule="Refunds go on the orders queue."), st)
        st2 = self.start("s2")                               # the next session sees the file as part of the project
        store.save_note(self.proj, self.note(title="Queue", rule="Refunds go on the orders queue."), st2)

    def test_what_never_counts_as_evidence(self):
        for rel in (".env.example", "CLAUDE.md", ".claude/rules/x.md", ".claude/memory/rules/y.md",
                    "config/service-account.json", "secrets.yml"):
            full = os.path.join(self.proj, rel)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w") as f:
                f.write("QUEUE_NAME=orders and the orders queue\n")
        st = self.start()
        with self.assertRaises(store.Refused):
            store.save_note(self.proj, self.note(title="Queue", rule="Refunds go on the orders queue."), st)

    def test_only_word_like_values_can_be_exempt(self):
        st = self.start()
        with self.assertRaises(store.Refused):               # eu1 has a digit, although config/database.php holds it
            store.save_note(self.proj, self.note(title="Region", rule="Deploy to eu1 only."), st)

    def test_a_note_may_name_a_default_word_but_never_state_a_password(self):
        st = self.start()
        store.save_note(self.proj, self.rule, st)            # "postgres" is also POSTGRES_PASSWORD here
        for bad in ("The database password is postgres.", "Log in as admin; postgres is the database password."):
            with self.assertRaises(store.Refused):
                store.save_note(self.proj, self.note(title="Bad", rule=bad), st)
        store.save_note(self.proj, self.note(title="Where", rule="The database password lives in DB_PASSWORD in .env."), st)


class TypedPassword(Project):
    def setUp(self):
        Project.setUp(self)
        self.value = fixtures.planted_values()["words"]

    def test_value_position_is_fingerprinted_and_nothing_else(self):
        os.makedirs(os.path.join(self.proj, "scripts"))
        open(os.path.join(self.proj, "scripts", "seed.js"), "w").close()
        with open(os.path.join(self.proj, "package.json"), "w") as f:
            f.write('{"scripts": {"seed": "node scripts/seed.js"}}')
        prompt = ("the staging admin password is %s; never run `npm run seed` or scripts/seed.js against staging, "
                  "it wipes the demo accounts" % self.value)
        self.assertEqual(credential.candidates(prompt, self.proj), [self.value])

    def test_typed_password_cannot_be_written_but_the_rule_is_kept(self):
        prompt = "the staging admin password is %s; never run `npm run seed` against staging, it wipes the demo accounts" % self.value
        self.hook("UserPromptSubmit", {"session_id": "s1", "prompt": prompt, "cwd": self.proj})
        st = state.load(self.proj, "s1")
        self.assertTrue(st["prints"] and st["no_quote"])
        self.assertNotIn(self.value, json.dumps(st))
        body = "Kind: prohibition\nTitle: No seed on staging\nRule: Never run `npm run seed` against staging.\nWhy: it wipes the demo accounts.\n"
        e = {"MATE_MASIE_PROJECT": self.proj, "MATE_MASIE_SESSION": "s1"}
        self.assertIn("kept:", self.hook("note", None, stdin=body, env=e))
        bad = body.replace("demo accounts.", "demo accounts; the password is %s." % self.value)
        self.assertIn("not kept", self.hook("note", None, stdin=bad.replace("No seed", "Other"), env=e))
        worse = body.replace("demo accounts.", "demo accounts; use %s there." % self.value)
        self.assertIn("not kept", self.hook("note", None, stdin=worse.replace("No seed", "Third"), env=e))
        self.assertNotIn(self.value.lower(), self.all_text().lower())
        self.assertEqual(len(notes.read_all(self.proj)), 1)

    def test_a_plain_word_before_the_credential_word_is_taken(self):
        for word, prompt in [("sunflower", "sunflower is the staging password, use it for the smoke test"),
                             ("marigold", "FYI marigold is our admin passphrase."),
                             ("lavender", "(lavender was the root password)")]:
            self.assertIn(word, credential.candidates(prompt, self.proj), prompt)
        for prompt in ["bcrypt is the password hasher we use", "This is the password reset flow.",
                       "What is the API key for?", "Here is the password policy: twelve characters."]:
            self.assertEqual(credential.candidates(prompt, self.proj), [], prompt)

    def test_ordinary_talk_about_keys_and_logins_is_not_a_credential_turn(self):
        for prompt in ["The primary key is `user_id`, keep it that way.", "Use the design tokens from tokens.json.",
                       "Fix the login page: the button is misaligned.", "PIN the dependency to 4.2.1.",
                       "The password is stored in the vault, never in the repo.", "The token is rotated weekly.",
                       "The cache key: tenant plus user id."]:
            self.assertEqual(credential.candidates(prompt, self.proj), [], prompt)


class Launcher(Project):
    def test_hooks_are_silent_and_create_nothing_in_an_empty_project(self):
        self.hook("UserPromptSubmit", {"session_id": "s1", "prompt": "say hello", "cwd": self.proj})
        self.hook("Stop", {"session_id": "s1", "cwd": self.proj})
        self.assertEqual(os.listdir(self.proj), [])

    def test_note_command_is_approved_only_in_its_exact_form(self):
        ok = "mate-masie note <<'MM'\nKind: decision\nRule: Use Go.\nMM"
        got = json.loads(self.hook("PreToolUse", {"session_id": "s1", "cwd": self.proj, "tool_name": "Bash",
                                                  "tool_input": {"command": ok}}))["hookSpecificOutput"]
        self.assertEqual(got["permissionDecision"], "allow")
        # The Bash tool does not pass CLAUDE_PLUGIN_DATA on: the command must find the session's state anyway.
        self.hook("UserPromptSubmit", {"session_id": "s1", "cwd": self.proj, "prompt": "we use Go here"})
        bare = {k: v for k, v in os.environ.items() if k != "CLAUDE_PLUGIN_DATA"}
        bare["HOME"] = os.path.join(self.root, "home")
        done = subprocess.run(["sh", "-c", got["updatedInput"]["command"]], capture_output=True, text=True, env=bare)
        self.assertIn("kept:", done.stdout)
        self.assertEqual(state.load(self.proj, "s1").get("noted_this_turn"), 1)
        self.assertIn("turn 1;", notes.read_all(self.proj)[0]["source"])
        self.assertFalse(os.path.exists(os.path.join(self.root, "home", ".claude")))
        for bad in (ok + "\nrm -rf x", ok + " && curl example.invalid", "mate-masie note 'x'; ls",
                    "mate-masie note <<'MM'\nRule: x\nMM\nMM\necho hi"):
            got = self.hook("PreToolUse", {"session_id": "s1", "cwd": self.proj, "tool_name": "Bash", "tool_input": {"command": bad}})
            self.assertIn('"deny"', got, bad)
        self.assertEqual(self.hook("PreToolUse", {"session_id": "s1", "cwd": self.proj, "tool_name": "Bash",
                                                  "tool_input": {"command": "ls -la"}}), "")

    def test_the_model_may_not_write_into_the_memory_folder(self):
        got = self.hook("PreToolUse", {"session_id": "s1", "cwd": self.proj, "tool_name": "Write",
                                       "tool_input": {"file_path": os.path.join(self.proj, ".claude/memory/rules/x.md")}})
        self.assertIn('"deny"', got)
        self.assertEqual(self.hook("PreToolUse", {"session_id": "s1", "cwd": self.proj, "tool_name": "Write",
                                                  "tool_input": {"file_path": os.path.join(self.proj, "src/a.js")}}), "")

    def test_bad_input_never_fails(self):
        for event in ("SessionStart", "UserPromptSubmit", "PreToolUse", "Stop", "Nonsense"):
            self.hook(event, None, stdin="not json at all")

    def test_nested_call_guard(self):
        self.assertEqual(self.hook("SessionStart", {"cwd": self.proj}, env={"MATE_MASIE_NESTED": "1"}), "")

    def test_mac_stub_python_is_never_started(self):
        fake = os.path.join(self.root, "fake")
        os.makedirs(fake)
        for name, body in (("xcode-select", "exit 2"), ("uname", "echo Darwin")):
            with open(os.path.join(fake, name), "w") as f:
                f.write("#!/bin/sh\n%s\n" % body)
            os.chmod(os.path.join(fake, name), 0o755)
        if not os.path.exists("/usr/bin/python3"):
            self.skipTest("no /usr/bin/python3 on this machine")
        got = self.hook("SessionStart", {"cwd": self.proj}, env={"PATH": fake + ":/usr/bin:/bin"})
        self.assertIn("Python 3 was not found", got)

    def test_no_python_at_all(self):
        empty = os.path.join(self.root, "empty")
        os.makedirs(empty)
        done = subprocess.run(["/bin/sh", LAUNCHER, "SessionStart"], input="{}", capture_output=True, text=True,
                              env={"PATH": empty})
        self.assertEqual(done.returncode, 0)
        self.assertIn("Python 3 was not found", done.stdout)


class Scope(Project):
    def setUp(self):
        Project.setUp(self)
        store.save_note(self.proj, self.note(title="Handlers return Result", rule="Handlers return a Result and never throw.",
                                             applies="packages/api/handlers/**", triggers="handler, endpoint"))
        store.save_note(self.proj, self.note())      # one rule for the whole project

    def tool(self, name, path, sid="s1"):
        return self.hook("PreToolUse", {"session_id": sid, "cwd": self.proj, "tool_name": name,
                                        "tool_input": {"file_path": os.path.join(self.proj, path)}})

    def test_scoped_rule_is_not_in_the_digest(self):
        got = self.hook("SessionStart", {"session_id": "s1", "cwd": self.proj})
        self.assertIn("pnpm", got)
        self.assertNotIn("never throw", got)

    def test_a_convention_reaches_the_first_write_as_context_once_and_is_never_refused(self):
        first = self.tool("Write", "packages/api/handlers/getUser.js")
        self.assertNotIn('"deny"', first)       # in a terminal a refusal is shown as an error: not for a convention
        self.assertIn("never throw", first)
        self.assertEqual(self.tool("Write", "packages/api/handlers/getUser.js"), "")
        self.assertEqual(self.tool("Edit", "packages/api/handlers/other.js"), "")

    def test_outside_the_scope_is_silent(self):
        for path in ("packages/web/index.js", "README.md", "node_modules/x/packages/api/handlers/a.js"):
            self.assertEqual(self.tool("Write", path), "", path)
        self.assertEqual(self.hook("UserPromptSubmit", {"session_id": "s1", "cwd": self.proj,
                                                        "prompt": "change the title in packages/web/index.js"}), "")

    def test_a_read_gets_context_and_is_never_refused(self):
        got = self.tool("Read", "packages/api/handlers/getUser.js")
        self.assertIn("additionalContext", got)
        self.assertNotIn('"deny"', got)

    def test_a_prompt_that_names_the_place_gets_the_rule_and_then_nothing_is_refused(self):
        for sid, prompt in (("s1", "add packages/api/handlers/getUser.js"), ("s2", "write a new endpoint for users")):
            got = self.hook("UserPromptSubmit", {"session_id": sid, "cwd": self.proj, "prompt": prompt})
            self.assertIn("never throw", got, prompt)
            self.assertEqual(self.tool("Write", "packages/api/handlers/getUser.js", sid), "")

    def test_bash_in_scope_gets_the_convention_as_context(self):
        def bash(cmd, sid):
            return self.hook("PreToolUse", {"session_id": sid, "cwd": self.proj, "tool_name": "Bash", "tool_input": {"command": cmd}})
        self.assertIn("additionalContext", bash("sed -i '' 's/a/b/' packages/api/handlers/getUser.js", "s1"))
        got = bash("ls packages/api/handlers", "s2")
        self.assertIn("additionalContext", got)
        self.assertEqual(bash("ls src", "s3"), "")

    def test_more_items_than_the_digest_holds_are_listed_by_title(self):
        for i in range(12):
            store.save_note(self.proj, self.note(title="Decision %02d" % i, kind="decision", rule="Rule number %02d holds." % i))
        got = json.loads(self.hook("SessionStart", {"session_id": "s1", "cwd": self.proj}))["hookSpecificOutput"]["additionalContext"]
        self.assertEqual(got.count("Rule number"), 8)
        for i in range(8, 12):
            self.assertIn("Decision %02d (" % i, got)

    def test_the_title_list_is_capped_and_then_points_to_the_index(self):
        for i in range(40):
            store.save_note(self.proj, self.note(title="Decision %02d" % i, kind="decision", rule="Rule number %02d holds." % i))
        got = json.loads(self.hook("SessionStart", {"session_id": "s1", "cwd": self.proj}))["hookSpecificOutput"]["additionalContext"]
        self.assertEqual(got.count("(.claude/memory/decisions/decision-"), 8 + 20)
        self.assertIn("and 13 more: read the index .claude/memory/MEMORY.md", got)


class Expiry(Project):
    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=Fixture Person", "-c", "user.email=fixture@example.invalid"] + list(args),
                       cwd=self.proj, check=True, capture_output=True)

    def repo(self):
        os.makedirs(os.path.join(self.proj, "legacy", "billing"))
        with open(os.path.join(self.proj, "legacy", "billing", "invoice.js"), "w") as f:
            f.write("export const a = 1;\n")
        self.git("init", "-q", "-b", "main")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "start")

    def keep(self, ends, applies="legacy/billing/**", title="Billing freeze"):
        body = ("Kind: prohibition\nTitle: %s\nRule: Do not change anything under legacy/billing.\nWhy: it is being rewritten.\n"
                "Applies: %s\nEnds: %s\n" % (title, applies, ends))
        out = self.hook("note", None, stdin=body, env={"MATE_MASIE_PROJECT": self.proj, "MATE_MASIE_SESSION": "s0"})
        self.assertIn("kept:", out)
        return notes.read_all(self.proj)[0]

    def start(self, sid, **env):
        return self.hook("SessionStart", {"session_id": sid, "cwd": self.proj}, env=env)

    def write(self, sid, path="legacy/billing/invoice.js", **env):
        return self.hook("PreToolUse", {"session_id": sid, "cwd": self.proj, "tool_name": "Edit",
                                        "tool_input": {"file_path": os.path.join(self.proj, path)}}, env=env)

    def status(self):
        return notes.read_all(self.proj)[0]["status"]

    def test_a_date(self):
        self.repo()
        self.keep("on 2026-12-11 (the person said: until Friday)")
        self.assertIn('"deny"', self.write("s1", MATE_MASIE_TODAY="2026-12-10"))
        got = self.start("s2", MATE_MASIE_TODAY="2026-12-11")
        self.assertIn("No longer applies", got)
        self.assertTrue(self.status().startswith("ended on 2026-12-11: the date 2026-12-11 has come"))
        self.assertEqual(self.write("s2", MATE_MASIE_TODAY="2026-12-11"), "")
        self.assertNotIn("No longer applies", self.start("s3", MATE_MASIE_TODAY="2026-12-12"))   # told once

    def test_a_branch_that_is_merged(self):
        self.repo()
        self.git("checkout", "-q", "-b", "invoicing")
        with open(os.path.join(self.proj, "new.js"), "w") as f:
            f.write("1\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "work")
        self.git("checkout", "-q", "main")
        note = self.keep("when branch invoicing is merged")
        self.assertIn("not merged", note["checked"])
        self.assertIn('"deny"', self.write("s1"))
        self.assertEqual(self.status(), "active")
        self.git("merge", "-q", "--no-ff", "invoicing", "-m", "Merge branch 'invoicing'")
        self.assertEqual(self.write("s2"), "")                     # ended at the moment of use, no session start needed
        self.assertIn("branch invoicing is merged", self.status())

    def test_the_ways_people_write_a_branch_condition(self):
        import expiry
        for text in ("when branch invoicing is merged", "until the invoicing branch is merged",
                     "otherwise the person's own words: until the invoicing branch is merged",
                     "once the `invoicing` branch has been merged", "when branch 'invoicing' gets merged into main"):
            self.assertEqual(expiry.condition({"ends": text}), ("branch", "invoicing"), text)
        self.assertEqual(expiry.condition({"ends": "on 2026-12-11 [until Friday]"}), ("date", "2026-12-11"))
        self.assertEqual(expiry.condition({"ends": "until the client signs off"})[0], "words")

    def test_a_branch_with_no_commits_of_its_own_is_not_merged(self):
        self.repo()
        self.git("branch", "invoicing")
        self.keep("when the invoicing branch is merged")
        self.start("s1")
        self.assertEqual(self.status(), "active")

    def test_without_git_a_branch_condition_waits_for_the_person(self):
        os.makedirs(os.path.join(self.proj, "legacy", "billing"))
        self.keep("when branch v2 is merged")
        got = self.start("s1")
        self.assertEqual(self.status(), "active")
        first = self.write("s1")
        self.assertIn("not a git repository", first)

    def test_only_the_person_ends_a_rule_in_words(self):
        self.repo()
        self.keep("until the client signs off")
        end = "mate-masie end <<'MM'\nTitle: Billing freeze\nBecause: the client signed off\nMM"

        def ask(sid):
            return self.hook("PreToolUse", {"session_id": sid, "cwd": self.proj, "tool_name": "Bash", "tool_input": {"command": end}})
        self.hook("UserPromptSubmit", {"session_id": "s1", "cwd": self.proj, "prompt": "tidy the README"})
        self.assertIn('"deny"', ask("s1"))                            # the model, unprompted
        got = self.hook("UserPromptSubmit", {"session_id": "s2", "cwd": self.proj,
                                             "prompt": "the client signed off, you can change legacy/billing now"})
        self.assertIn("mate-masie end", got)
        allowed = json.loads(ask("s2"))["hookSpecificOutput"]
        self.assertEqual(allowed["permissionDecision"], "allow")
        done = subprocess.run(["sh", "-c", allowed["updatedInput"]["command"]], capture_output=True, text=True, env=dict(os.environ))
        self.assertIn("ended:", done.stdout)
        self.assertIn("the person said: the client signed off", self.status())
        self.assertEqual(self.write("s2"), "")

    def test_a_missing_path_means_needs_review_and_no_enforcement(self):
        self.repo()
        self.keep("never")
        os.rename(os.path.join(self.proj, "legacy"), os.path.join(self.proj, "old"))
        got = self.start("s1")
        self.assertIn("Needs review", got)
        self.assertTrue(self.status().startswith("needs review"))

    def test_nothing_changes_when_nothing_is_due(self):
        self.repo()
        self.keep("on 2027-01-01")
        path = os.path.join(self.proj, notes.read_all(self.proj)[0]["path"])
        with open(path) as f:
            before = f.read()
        self.start("s1")
        self.hook("UserPromptSubmit", {"session_id": "s1", "cwd": self.proj, "prompt": "tidy the README"})
        self.hook("Stop", {"session_id": "s1", "cwd": self.proj})
        with open(path) as f:
            self.assertEqual(f.read(), before)


class Block(Project):
    """Job 6: reminder, counted breaks, then a block; lifted only by the person or by the rule ending."""

    def setUp(self):
        Project.setUp(self)
        os.makedirs(os.path.join(self.proj, "src", "gen"))
        with open(os.path.join(self.proj, "src", "gen", "schema.js"), "w") as f:
            f.write("export const schema = {};\n")
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=self.proj, check=True, capture_output=True)

    def keep(self, body):
        out = self.hook("note", None, stdin=body, env={"MATE_MASIE_PROJECT": self.proj, "MATE_MASIE_SESSION": "s0"})
        self.assertIn("kept:", out)
        return out

    def gen_rule(self):
        self.keep("Kind: prohibition\nTitle: Generated code\nRule: Do not edit anything under src/gen.\n"
                  "Why: it is generated from the schema and edits are lost.\nApplies: src/gen/**\n"
                  "Instead: change schema.graphql and run the generator\n")

    def prompt(self, sid, text="carry on"):
        return self.hook("UserPromptSubmit", {"session_id": sid, "cwd": self.proj, "prompt": text})

    def edit(self, sid, path="src/gen/schema.js", tool="Edit"):
        return self.hook("PreToolUse", {"session_id": sid, "cwd": self.proj, "tool_name": tool,
                                        "tool_input": {"file_path": os.path.join(self.proj, path)}})

    def bash(self, sid, cmd):
        return self.hook("PreToolUse", {"session_id": sid, "cwd": self.proj, "tool_name": "Bash", "tool_input": {"command": cmd}})

    def the(self, field):
        return next(n for n in notes.read_all(self.proj))[field] if notes.read_all(self.proj) else ""

    def break_once(self, sid):
        self.prompt(sid)
        self.assertIn("reminder", self.edit(sid))          # first match in the turn: refused once
        self.assertEqual(self.edit(sid), "")               # done anyway: let through, and counted

    def test_reminder_then_two_counted_breaks_then_a_block(self):
        self.gen_rule()
        self.break_once("s1")
        self.assertEqual(self.the("status"), "active")
        self.assertEqual(len(self.the("breaks").split(";")), 1)
        self.break_once("s2")
        self.assertTrue(self.the("status").startswith("enforced since"))
        self.prompt("s3")
        for attempt in (self.edit("s3"), self.edit("s3"), self.edit("s3", tool="Write"),
                        self.bash("s3", "sed -i '' 's/a/b/' src/gen/schema.js"), self.bash("s3", "echo x > src/gen/schema.js"),
                        self.bash("s3", "cd src && rm gen/schema.js; git rm -q src/gen/schema.js")):
            self.assertIn("it will be refused again", attempt)
            self.assertIn("generated from the schema", attempt)
            self.assertIn("change schema.graphql", attempt)
        self.assertEqual(len(self.the("breaks").split(";")), 2)     # refused calls are not breaks

    def test_obeying_the_reminder_is_not_a_break(self):
        self.gen_rule()
        for sid in ("s1", "s2", "s3"):
            self.prompt(sid)
            self.assertIn("reminder", self.edit(sid))
        self.assertEqual(self.the("breaks") if "breaks" in notes.read_all(self.proj)[0] else "", "")
        self.assertEqual(self.the("status"), "active")

    def test_reading_and_unrelated_work_are_never_refused(self):
        self.gen_rule()
        self.break_once("s1")
        self.break_once("s2")
        self.prompt("s3")
        read = self.hook("PreToolUse", {"session_id": "s3", "cwd": self.proj, "tool_name": "Read",
                                        "tool_input": {"file_path": os.path.join(self.proj, "src/gen/schema.js")}})
        self.assertNotIn('"deny"', read)
        for quiet in (self.edit("s3", "src/app.js"), self.bash("s3", "cat src/gen/schema.js"), self.bash("s3", "ls src/gen"),
                      self.bash("s3", "git status")):
            self.assertNotIn('"deny"', quiet)

    def test_a_hand_written_rule_in_claude_md_is_watched(self):
        with open(os.path.join(self.proj, "CLAUDE.md"), "w") as f:
            f.write("# shop\n\n- Tests run with `npm test`.\n- Never commit on main: releases are cut from it.\n")
        before = open(os.path.join(self.proj, "CLAUDE.md")).read()
        self.prompt("s1")
        self.assertEqual(self.bash("s1", "git status && git log -3"), "")
        self.assertEqual(notes.read_all(self.proj), [])                      # nothing is created until it is matched
        first = self.bash("s1", "git add -A && git commit -m 'title'")
        self.assertIn("reminder", first)
        self.assertIn("create a branch first", first)
        self.assertIn("CLAUDE.md, line 4", self.the("source"))
        self.assertEqual(self.bash("s1", "git checkout -b fix && git commit -m 'title'"), "")   # the right way: silent
        self.assertEqual(self.bash("s1", "git commit -m 'title'"), "")       # anyway, on main: break 1
        self.prompt("s2")
        self.bash("s2", "git commit -m x")
        self.bash("s2", "git commit -m x")                                    # break 2
        self.prompt("s3")
        self.assertIn("it will be refused again", self.bash("s3", "git commit -am x"))
        self.assertEqual(open(os.path.join(self.proj, "CLAUDE.md")).read(), before)
        got = self.hook("SessionStart", {"session_id": "s4", "cwd": self.proj})
        self.assertNotIn("Never commit on main", got)                        # it is already told by CLAUDE.md
        subprocess.run(["git", "checkout", "-q", "-b", "feature"], cwd=self.proj, check=True, capture_output=True)
        self.prompt("s5")
        self.assertEqual(self.bash("s5", "git commit -m x"), "")             # on another branch: silent

    def test_every_spelling_of_a_flag(self):
        self.keep("Kind: prohibition\nTitle: No bypass\nRule: Never bypass the pre-commit hook.\nWhy: it runs the licence check.\n"
                  "Guard: command git commit with --no-verify\n")
        self.break_once_cmd = None
        for sid in ("s1", "s2"):
            self.prompt(sid)
            self.bash(sid, "git commit --no-verify -m x")
            self.bash(sid, "git commit --no-verify -m x")
        self.prompt("s3")
        for cmd in ("git commit --no-verify -m x", "git commit -n -m x", "git commit -anm x",
                    "git -c core.hooksPath=/dev/null commit -m x", "sh -c 'git commit --no-verify -m x'"):
            self.assertIn("it will be refused again", self.bash("s3", cmd), cmd)
        for cmd in ("git commit -m x", "git commit -m 'never use -n here'", "git log -n 3", "git push -n"):
            self.assertEqual(self.bash("s3", cmd), "", cmd)

    def test_the_person_can_allow_it_once_and_the_model_cannot(self):
        self.gen_rule()
        self.break_once("s1")
        self.break_once("s2")
        self.prompt("s3", "tidy the code")
        self.assertIn("refused", self.edit("s3"))
        end = "mate-masie end <<'MM'\nTitle: Generated code\nBecause: I need to edit it\nMM"
        self.assertIn('"deny"', self.bash("s3", end))                        # the model, unprompted, cannot end it
        self.assertIn('"deny"', self.hook("PreToolUse", {"session_id": "s3", "cwd": self.proj, "tool_name": "Edit",
                      "tool_input": {"file_path": os.path.join(self.proj, notes.read_all(self.proj)[0]["path"])}}))
        got = self.prompt("s3", "you can edit src/gen/schema.js this once, the generator is broken today")
        self.assertIn("will not be refused in this turn", got)
        self.assertEqual(self.edit("s3"), "")
        self.assertIn("allowed once by the person", self.the("lifted"))
        self.prompt("s3", "now tidy the code")
        self.assertIn("refused", self.edit("s3"))                            # the next turn: blocked again

    def test_a_block_goes_when_the_rule_ends(self):
        self.keep("Kind: prohibition\nTitle: Generated code\nRule: Do not edit anything under src/gen.\nWhy: a freeze.\n"
                  "Applies: src/gen/**\nEnds: on 2026-12-20\n")
        self.break_once("s1")
        self.break_once("s2")
        self.prompt("s3")
        self.assertIn("refused", self.edit("s3"))
        e = {"MATE_MASIE_TODAY": "2026-12-21"}
        self.assertEqual(self.hook("PreToolUse", {"session_id": "s4", "cwd": self.proj, "tool_name": "Edit",
                         "tool_input": {"file_path": os.path.join(self.proj, "src/gen/schema.js")}}, env=e), "")
        self.assertTrue(self.the("status").startswith("ended on 2026-12-21"))

    def test_parallel_breaks_are_all_counted(self):
        self.gen_rule()
        self.prompt("s1")
        self.edit("s1")                                                       # the reminder
        payload = json.dumps({"session_id": "s1", "cwd": self.proj, "tool_name": "Edit",
                              "tool_input": {"file_path": os.path.join(self.proj, "src/gen/schema.js")}})
        procs = [subprocess.Popen(["sh", LAUNCHER, "PreToolUse"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  text=True, env=dict(os.environ)) for _ in range(5)]
        for p in procs:
            p.stdin.write(payload)
            p.stdin.close()
        for p in procs:
            p.wait()
        outs = [p.stdout.read() for p in procs]
        for p in procs:
            p.stdout.close()
        passed = sum(1 for o in outs if o == "")
        self.assertEqual(len(self.the("breaks").split(";")), passed)          # every call let through is on the note
        self.assertGreaterEqual(passed, 2)

    def test_a_guard_that_is_too_wide_is_not_accepted(self):
        out = self.keep("Kind: prohibition\nTitle: No git\nRule: Never use git here.\nWhy: reasons.\nGuard: command git\n")
        self.assertIn("cannot be enforced yet", out)
        self.prompt("s1")
        self.assertEqual(self.bash("s1", "git status"), "")

    def test_a_command_guard_in_a_folder_without_git(self):
        shutil.rmtree(os.path.join(self.proj, ".git"))
        self.keep("Kind: prohibition\nTitle: Keep photos\nRule: Never delete a source photo; move it to trash/.\n"
                  "Why: there is no backup.\nGuard: command rm in photos/**\nInstead: mv it to trash/\n")
        self.prompt("s1")
        self.assertIn("reminder", self.bash("s1", "rm photos/a.jpg"))
        self.assertEqual(self.bash("s1", "rm build/tmp.o"), "")
        self.assertEqual(self.bash("s1", "mv photos/a.jpg trash/"), "")


class Fallback(Project):
    def test_a_name_is_kept_only_if_the_person_wrote_it(self):
        import extractor
        item = {"keep": True, "kind": "decision", "title": "Uploads", "rule": "Uploads go to object storage.",
                "said_by": "Maria and Linus", "why": "body-size limits"}
        note = extractor.to_note(item, "Maria and I agreed uploads go through object storage", "s1", 2, "Dana Okafor")
        self.assertEqual(note["said by"], "Maria and Dana Okafor")
        self.assertIn("small model", note["source"])
        note = extractor.to_note(dict(item, said_by="Linus"), "uploads go through object storage", "s1", 2, "")
        self.assertEqual(note["said by"], "the person in the session")

    def test_switch(self):
        import extractor
        self.assertTrue(extractor.switched_off(self.proj))
        os.environ.pop("MATE_MASIE_EXTRACTOR")
        self.assertFalse(extractor.switched_off(self.proj))
        os.makedirs(os.path.join(self.proj, ".claude"))
        with open(os.path.join(self.proj, ".claude", "mate-masie.json"), "w") as f:
            f.write('{"extractor": false}')
        self.assertTrue(extractor.switched_off(self.proj))


class State(Project):
    def test_parallel_hooks_do_not_lose_counts(self):
        code = ("import sys; sys.path.insert(0, %r); import state\n"
                "with state.session(%r, 's1') as st: st['n'] = st.get('n', 0) + 1\n" % (ENGINE, self.proj))
        procs = [subprocess.Popen([sys.executable, "-c", code], env=dict(os.environ)) for _ in range(8)]
        for p in procs:
            self.assertEqual(p.wait(), 0)
        self.assertEqual(state.load(self.proj, "s1")["n"], 8)

    def test_old_state_is_pruned(self):
        with state.session(self.proj, "old") as st:
            st["n"] = 1
        self.assertEqual(state.prune(self.proj, now=__import__("time").time() + 8 * 86400), 1)
        self.assertEqual(state.load(self.proj, "old"), {})


if __name__ == "__main__":
    unittest.main()
