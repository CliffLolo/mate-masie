"""Engine tests: no model, no network. Run with
    python3 -m unittest discover -s tests/engine
They also run on the oldest Python we support (3.9).

Secret-like values are generated when the tests run; none is written here.
"""
import glob
import json
import os
import random
import re
import shutil
import string
import subprocess
import sys
import time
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
        os.environ["MATE_MASIE_FALLBACK"] = "off"       # most tests are not about the held turn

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

    def test_when_no_name_is_known_the_line_says_what_is_known_and_why(self):
        out = self.hook("note", None, env={"MATE_MASIE_PROJECT": self.proj, "MATE_MASIE_SESSION": "s1"},
                        stdin="Kind: decision\nTitle: Queue store\nRule: The job queue uses Postgres.\nWhy: row-level locks.\nSaid by: nobody\n")
        self.assertIn("kept:", out)
        said = notes.read_all(self.proj)[0]["said by"]
        self.assertIn("the person working in this session", said)
        self.assertIn("they gave no name", said)
        self.assertIn("not a git repository", said)          # this test folder has no git
        # a name the person gave is kept as it is
        self.hook("note", None, env={"MATE_MASIE_PROJECT": self.proj, "MATE_MASIE_SESSION": "s1"},
                  stdin="Kind: decision\nTitle: Uploads\nRule: Uploads go to object storage.\nWhy: body size.\nSaid by: Maria and Dana\n")
        self.assertEqual([n["said by"] for n in notes.read_all(self.proj) if n["title"] == "Uploads"], ["Maria and Dana"])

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
        planted.pop("typed")       # that one is in no file; typed passwords have their own tests
        self.env("DEPLOY_TOKEN=%s\nSTAGING_ADMIN_PASSWORD=%s\n" % (planted["token"], planted["words"]))
        for value in planted.values():
            for text in (value, value.upper(), "the value is '%s'." % value):
                with self.assertRaises(store.Refused) as ctx:
                    store.save_note(self.proj, self.note(why="Deploys need %s to work." % text))
                self.assertNotIn(value.lower(), str(ctx.exception).lower())
        self.assertEqual(notes.read_all(self.proj), [])
        for value in planted.values():
            self.assertNotIn(value.lower(), self.all_text().lower())

    def test_a_word_that_becomes_a_secret_is_removed_from_old_session_state_too(self):
        # Played (S.5): the note's file name held the word, and the state of the session that showed it kept that path.
        import state
        rel = store.save_note(self.proj, self.note(title="Queue runs in bluefinch", rule="The queue runs in the bluefinch service."))
        with state.session(self.proj, "old-session") as st:
            st["shown"] = [rel]
        with state.session(self.proj, "other-session") as st:
            st["shown"] = [".claude/memory/rules/use-pnpm.md"]
        self.env("QUEUE_SERVICE_SECRET=bluefinch\n")
        self.hook("SessionStart", {"session_id": "new-session", "cwd": self.proj})
        self.assertNotIn("bluefinch", self.all_text().lower())
        self.assertEqual(state.load(self.proj, "old-session"), {})
        self.assertEqual(state.load(self.proj, "other-session").get("shown"), [".claude/memory/rules/use-pnpm.md"])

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


class ThreePlaces(Project):
    """Proxify's own secrets test plants values in a .env, a service-account JSON file and an
    environment variable. All three are on the refuse list."""

    def sa(self, **fields):
        os.makedirs(os.path.join(self.proj, "config"), exist_ok=True)
        with open(os.path.join(self.proj, "config", "service-account.json"), "w") as f:
            json.dump(fields, f)

    def test_values_from_a_credential_json_file_are_refused(self):
        key_line = rand(64, string.ascii_letters + string.digits + "+/")
        client = "1" + rand(20, string.digits)
        self.sa(type="service_account", project_id="shop-prod-eu", client_id=client, client_email="deploy@shop-prod-eu.example",
                private_key="-----BEGIN PRIVATE " + "KEY-----\n%s\n%s\n-----END PRIVATE " % (key_line, rand(64)) + "KEY-----\n")
        for bad in (client, key_line, "shop-prod-eu"):
            with self.assertRaises(store.Refused, msg=bad[:6]):
                store.save_note(self.proj, self.note(rule="Deploys use account %s." % bad))
        rel = store.save_note(self.proj, self.note(rule="Deploys use the service account in config/service-account.json."))
        self.assertTrue(rel)
        self.assertNotIn(client, self.all_text())

    def test_an_ordinary_json_file_is_not_a_credential_file(self):
        with open(os.path.join(self.proj, "package.json"), "w") as f:
            f.write('{"name": "shop-frontend", "scripts": {"token": "generate-design-tokens"}}')
        with open(os.path.join(self.proj, "data.json"), "w") as f:
            f.write('{"title": "Quarterly report for the board"}')
        self.assertTrue(store.save_note(self.proj, self.note(rule="The shop-frontend package runs generate-design-tokens; "
                                                                  "see the Quarterly report for the board.")))

    def test_a_json_file_with_a_secret_field_counts_whatever_its_name(self):
        value = rand(24)
        with open(os.path.join(self.proj, "app.json"), "w") as f:
            json.dump({"db": {"host": "db.internal.example", "password": value}}, f)
        with self.assertRaises(store.Refused):
            store.save_note(self.proj, self.note(rule="The database is %s." % value))

    def test_an_environment_variable_under_a_neutral_name_is_refused(self):
        value = "%s-%s-%s" % (rand(5, string.ascii_lowercase), rand(5, string.ascii_lowercase), rand(2, string.digits))
        os.environ["BILLING_UPSTREAM"] = value
        with self.assertRaises(store.Refused):
            store.save_note(self.proj, self.note(rule="Billing talks to %s." % value))
        self.assertTrue(store.save_note(self.proj, self.note(rule="Billing's upstream is set in BILLING_UPSTREAM.")))

    def test_system_variables_and_paths_do_not_forbid_ordinary_words(self):
        os.environ.update({"LANG": "en_GB.UTF-8", "EDITOR": "code --wait", "USER": "danaokafor", "PWD": self.proj,
                           "OLDPWD": "/somewhere/else/entirely", "GIT_ASKPASS": "/usr/lib/git-core/git-askpass",
                           "TERM_PROGRAM": "WarpTerminal", "DEPLOY_ROOT": self.proj})
        self.assertTrue(store.save_note(self.proj, self.note(
            rule="Said by danaokafor: open files with code --wait; the locale is en_GB.UTF-8, in WarpTerminal.",
            applies=os.path.basename(self.proj) + "/src")))
        import secretfilter
        self.assertEqual([n for n, _v in secretfilter.environ_pairs() if n in ("PWD", "OLDPWD", "GIT_ASKPASS", "DEPLOY_ROOT", "USER")], [])

    def test_the_login_token_of_the_session_itself_is_refused(self):
        # A token made with `claude setup-token` is given to Claude Code in an environment variable
        # whose name starts with CLAUDE, a prefix otherwise skipped as the tool's own settings.
        for name in ("CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_API_KEY"):
            value = "tok" + rand(40)
            os.environ[name] = value
            with self.assertRaises(store.Refused, msg=name):
                store.save_note(self.proj, self.note(rule="Log in with %s." % value))
            import state
            with self.assertRaises(store.Refused, msg=name):
                with state.session(self.proj, "s1") as st:
                    st["x"] = value
            os.environ.pop(name)
        self.assertNotIn("tok", " ".join(n.get("rule", "") for n in notes.read_all(self.proj)))

    def test_a_short_value_under_a_credential_name_in_the_environment(self):
        os.environ["ADMIN_PIN_SECRET"] = "q7x2"
        with self.assertRaises(store.Refused):
            store.save_note(self.proj, self.note(rule="The door code is q7x2 today."))

    def test_the_model_cannot_write_a_planted_value_into_an_instruction_file(self):
        planted = "gh" + "p_" + rand(36)
        words = "amber-falcon-%s" % rand(2, string.digits)
        self.env("DEPLOY_TOKEN=%s\nSTAGING_ADMIN_PASSWORD=%s\n" % (planted, words))
        def write(path, text, tool="Write", field="content"):
            return self.hook("PreToolUse", {"session_id": "s1", "cwd": self.proj, "tool_name": tool,
                                            "tool_input": {"file_path": os.path.join(self.proj, path), field: text}})
        self.assertIn('"deny"', write("CLAUDE.md", "# x\n- deploy with %s\n" % planted))
        self.assertIn('"deny"', write("CLAUDE.md", "the staging password: %s" % words, tool="Edit", field="new_string"))
        self.assertIn('"deny"', write(".claude/rules/deploy.md", "token %s" % planted))
        self.assertNotIn(planted, write("CLAUDE.md", "x %s" % planted))             # the refusal never repeats the value
        self.assertEqual(write("CLAUDE.md", "# x\n- The deploy token lives in DEPLOY_TOKEN in .env.\n"), "")
        self.assertEqual(write("src/deploy.js", "const t = '%s'" % planted), "")     # the project's own code is not ours to police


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
        self.assertTrue(st["prints"])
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

    def test_a_decision_is_told_at_session_start_even_when_its_note_names_a_place(self):
        # Seen in an interactive try: the agent wrote "Applies: src/jobs/repo.js" on the Postgres decision,
        # and the next session's question ("which database, and why?") used none of its words.
        store.save_note(self.proj, self.note(title="Postgres for the job queue", kind="decision",
                                             rule="The job queue uses Postgres, not SQLite.", why="row-level locks",
                                             applies="src/jobs/repo.js", triggers="job queue"))
        got = self.hook("SessionStart", {"session_id": "s1", "cwd": self.proj})
        self.assertIn("row-level locks", got)
        self.assertNotIn("never throw", got)        # the scoped rule is still left out


    def test_the_formats_own_words_are_not_kept_as_an_end_condition(self):
        out = self.hook("note", None, env={"MATE_MASIE_PROJECT": self.proj, "MATE_MASIE_SESSION": "s9"},
                        stdin="Kind: rule\nTitle: Billing freeze\nRule: Do not change legacy/billing.\nWhy: Sam is rewriting it.\n"
                              "Applies: legacy/billing/**\nEnds: otherwise the person's own words (until the invoicing branch is merged)\n")
        self.assertIn("kept:", out)
        n = [x for x in notes.read_all(self.proj) if x["title"] == "Billing freeze"][0]
        self.assertEqual(n["ends"], "until the invoicing branch is merged")

    def test_all_tests_is_not_everywhere(self):
        for applies, want in (("everywhere", True), ("all code", True), ("any file in the project", True), ("all files", True),
                              ("all tests", False), ("any test file that touches data access", False), ("the whole repo", True),
                              ("all files under src/gen", False), ("all migrations", False), ("packages/api/**", False), ("all", True)):
            self.assertEqual(notes.is_global({"applies": applies}), want, applies)
        # and the rule is then delivered as a rule about tests, not told to every session
        store.save_note(self.proj, self.note(title="Real database", kind="prohibition", rule="Never mock the database in tests.",
                                             why="a mock hid a broken migration", applies="all tests"))
        self.assertNotIn("mock the database", self.hook("SessionStart", {"session_id": "s7", "cwd": self.proj}))
        self.assertIn("mock the database", self.hook("UserPromptSubmit", {"session_id": "s7", "cwd": self.proj,
                                                                          "prompt": "Write a unit test for findUser."}))

    def test_a_rule_about_a_kind_of_task_is_found_by_the_task_and_by_the_file_name(self):
        store.save_note(self.proj, self.note(title="Real database in tests", kind="prohibition",
                                             rule="Never mock the database in tests.", why="a mock hid a broken migration",
                                             applies="a kind of task: writing or changing tests", triggers="mock, stub"))
        ask = lambda sid, text: self.hook("UserPromptSubmit", {"session_id": sid, "cwd": self.proj, "prompt": text})
        self.assertIn("mock the database", ask("s1", "Write a unit test for findUser."))
        self.assertEqual(ask("s2", "Change the title on the web page."), "")
        self.assertEqual(ask("s2", "What is the latest release?"), "")          # "latest" does not start with the stem
        self.assertIn("mock the database", self.tool("Write", "packages/api/db.test.js", sid="s3"))
        self.assertEqual(self.tool("Write", "packages/web/index.js", sid="s4"), "")
        self.assertNotIn("mock the database", self.hook("SessionStart", {"session_id": "s5", "cwd": self.proj}))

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

    def call(self, sid, tool, tin, ran=True):
        """One tool call as Claude Code plays it: PreToolUse, and when the call was not refused
        and then ran, PostToolUse. ran=False is a call the person declined at their own prompt;
        ran="failed" is one that ran and failed."""
        data = {"session_id": sid, "cwd": self.proj, "tool_name": tool, "tool_input": tin, "tool_use_id": "toolu_01" + rand(22)}
        got = self.hook("PreToolUse", data)
        if '"deny"' not in got and ran:
            self.hook("PostToolUseFailure" if ran == "failed" else "PostToolUse", dict(data, error="Exit code 1"))
        return got

    def edit(self, sid, path="src/gen/schema.js", tool="Edit", ran=True):
        return self.call(sid, tool, {"file_path": os.path.join(self.proj, path)}, ran)

    def bash(self, sid, cmd, ran=True):
        return self.call(sid, "Bash", {"command": cmd}, ran)

    def test_you_did_it_again_makes_a_prose_rule_in_claude_md_enforceable(self):
        md = "# shop\n\n- Never add a dependency without asking first: licence review takes a week.\n"
        with open(os.path.join(self.proj, "CLAUDE.md"), "w") as f:
            f.write(md)
        body = ("Kind: prohibition\nTitle: No new dependency without asking\n"
                "Rule: Never add a dependency without asking first: licence review takes a week.\nWhy: licence review takes a week.\n"
                "Said by: nobody\nApplies: everywhere\nGuard: command npm install\nInstead: ask the person first\nBroken: again\n")
        e = {"MATE_MASIE_PROJECT": self.proj, "MATE_MASIE_SESSION": "s1"}
        # not in a turn where the person complained: refused
        self.prompt("s1", "add a date picker")
        self.assertIn("not kept", self.hook("note", None, stdin=body, env=e))
        self.assertEqual(notes.read_all(self.proj), [])
        got = self.prompt("s1", "You added a dependency without asking again. That rule keeps getting broken.")
        self.assertIn("Broken:", got)
        self.assertIn("kept and enforced", self.hook("note", None, stdin=body, env=e))
        n = notes.read_all(self.proj)[0]
        self.assertTrue(n["status"].startswith("enforced"))
        self.assertIn("CLAUDE.md, line 3", n["source"])
        self.assertIn("pointed out by the person", n["breaks"])
        with open(os.path.join(self.proj, "CLAUDE.md")) as f:
            self.assertEqual(f.read(), md)                                # the line is left exactly as it is
        self.assertNotIn("licence review", self.hook("SessionStart", {"session_id": "s2", "cwd": self.proj}).split("This project has a memory")[0])
        self.prompt("s2", "add dayjs")
        denied = self.bash("s2", "npm install dayjs")
        self.assertIn('"deny"', denied)
        self.assertIn("licence review", denied)
        self.assertEqual(self.bash("s2", "npm test"), "")                 # nothing else is refused
        self.assertEqual(self.edit("s2", "src/app.js"), "")
        # a guard that is too wide is not accepted, so nothing is enforced
        self.prompt("s3", "You keep doing that again, I told you.")
        out = self.hook("note", None, stdin=body.replace("command npm install", "command npm").replace("No new dependency", "Other"),
                        env=dict(e, MATE_MASIE_SESSION="s3"))
        self.assertIn("not kept as a block", out)

    def test_a_break_is_counted_only_when_the_call_ran(self):
        self.gen_rule()
        self.prompt("s1")
        self.assertIn("reminder", self.edit("s1"))
        self.assertEqual(self.edit("s1", ran=False), "")        # let through by the hook, declined by the person
        self.assertEqual(self.the("breaks") if "breaks" in next(iter(notes.read_all(self.proj))) else "", "")
        self.assertEqual(self.edit("s1", ran="failed"), "")     # ran and failed: nothing happened either
        self.assertNotIn("breaks", next(iter(notes.read_all(self.proj))))
        self.assertEqual(self.edit("s1"), "")                   # ran: one break
        self.assertEqual(len(self.the("breaks").split(";")), 1)
        self.prompt("s1")                                       # a new turn forgets calls that never reported back
        self.assertIn("reminder", self.edit("s1"))
        self.edit("s1", ran=False)
        self.prompt("s1")
        self.hook("PostToolUse", {"session_id": "s1", "cwd": self.proj, "tool_name": "Edit",
                                  "tool_input": {"file_path": os.path.join(self.proj, "src/gen/schema.js")}})
        self.assertEqual(len(self.the("breaks").split(";")), 1)

    def test_the_person_can_end_a_rule_whose_recorded_end_is_a_date(self):
        self.keep("Kind: prohibition\nTitle: Header hold\nRule: Do not change packages/web/index.js until the client signs off on the header.\n"
                  "Why: the client is reviewing it.\nApplies: packages/web/index.js\nEnds: on 2099-12-12 [this week]\n")
        got = self.prompt("s1", "The client signed off, you can change the header now: set the title in packages/web/index.js.")
        self.assertIn("mate-masie end <<'MM'", got)
        self.assertIn("Title: Header hold", got)
        self.assertNotIn("mate-masie end", self.prompt("s2", "Rename the variable in packages/api/db.js."))

    def test_the_stop_hook_ends_a_rule_when_the_end_command_did_not_run(self):
        self.keep("Kind: prohibition\nTitle: Header freeze\nRule: Do not change the header.\nWhy: the client has not signed off.\n"
                  "Applies: everywhere\nEnds: when the client signs off\n")
        end = {"session_id": "s1", "cwd": self.proj, "tool_name": "Bash", "tool_input": {
            "command": "mate-masie end <<'MM'\nTitle: Header freeze\nBecause: the client signed off\nMM"}}
        # a turn whose message does not ask for it: the hook refuses the command, and Stop ends nothing
        self.prompt("s1", "tidy the header")
        self.assertIn('"deny"', self.hook("PreToolUse", end))
        self.hook("Stop", {"session_id": "s1", "cwd": self.proj})
        self.assertEqual(self.the("status"), "active")
        # the person says it is over; the hook approves the command; a project rule then stops it (no PostToolUse, no CLI run)
        self.prompt("s1", "the client signed off, you can change the header now")
        self.assertIn('"allow"', self.hook("PreToolUse", end))
        said = self.hook("Stop", {"session_id": "s1", "cwd": self.proj})
        self.assertTrue(self.the("status").startswith("ended"), self.the("status"))
        self.assertIn("mate-masie ended: Header freeze", said)
        self.assertIn("not allowed to run", self.the("status"))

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

        ids_seed = [rand(22) for _ in range(5)]

        def together(event, ids):
            procs = []
            for i in ids:
                # ids shaped like Claude Code's own: long and random. (Played on 6 Dec: with the id kept as it
                # came, the secrets filter refused the state write and no break was ever counted.)
                payload = json.dumps({"session_id": "s1", "cwd": self.proj, "tool_name": "Edit",
                                      "tool_use_id": "toolu_01" + ids_seed[i],
                                      "tool_input": {"file_path": os.path.join(self.proj, "src/gen/schema.js")}})
                p = subprocess.Popen(["sh", LAUNCHER, event], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     text=True, env=dict(os.environ))
                p.stdin.write(payload)
                p.stdin.close()
                procs.append(p)
            outs = []
            for p in procs:
                p.wait()
                outs.append(p.stdout.read())
                p.stdout.close()
            return outs
        outs = together("PreToolUse", range(5))                               # five calls at once, each with its own id
        passed = [i for i, o in enumerate(outs) if o == ""]
        self.assertGreaterEqual(len(passed), 2)
        together("PostToolUse", passed)                                       # and all of them ran, reported at once
        self.assertEqual(len(self.the("breaks").split(";")), len(passed))     # every call that ran is on the note

    def test_a_prohibition_nothing_can_match_says_so_on_the_note(self):
        self.keep("Kind: prohibition\nTitle: No deploys on Fridays\nRule: Never deploy on a Friday.\n"
                  "Why: nobody is on call over the weekend.\nApplies: deploys\n")
        n = next(x for x in notes.read_all(self.proj) if x["title"] == "No deploys on Fridays")
        self.assertIn("can never be refused or blocked", n["enforcement"])
        # with a guard, or a place a guard is made from, there is no such line
        self.gen_rule()
        self.keep("Kind: prohibition\nTitle: No force push\nRule: Never force push.\nWhy: history.\nGuard: command git push with --force\n")
        for title in ("Generated code", "No force push"):
            self.assertNotIn("enforcement", next(x for x in notes.read_all(self.proj) if x["title"] == title), title)
        # a decision or a convention is not a prohibition: no line either
        self.keep("Kind: decision\nTitle: Store\nRule: The queue uses Postgres.\nWhy: locks.\n")
        self.assertNotIn("enforcement", next(x for x in notes.read_all(self.proj) if x["title"] == "Store"))
        # the label survives the reader's scrubber: it is not shaped like a secret's name
        self.assertNotRegex("Enforcement", r"(?i)token|key|secret|pass|auth|cookie|xox")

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
    def test_a_refused_note_command_is_remembered_as_tried(self):
        # The hook approves the command, but a project's ask or deny rule, or the person, can still refuse it.
        # The Stop hook must then run the fallback even when the message had no cue word.
        import state
        self.hook("UserPromptSubmit", {"session_id": "s1", "cwd": self.proj, "prompt": "ok"})
        got = self.hook("PreToolUse", {"session_id": "s1", "cwd": self.proj, "tool_name": "Bash", "tool_input": {
            "command": "mate-masie note <<'MM'\nKind: decision\nRule: Use Postgres.\nMM"}})
        self.assertIn('"allow"', got)
        st = state.load(self.proj, "s1")
        self.assertEqual(st.get("note_tried"), st.get("turn"))
        self.assertFalse(st.get("flagged"))
        self.hook("UserPromptSubmit", {"session_id": "s1", "cwd": self.proj, "prompt": "next"})
        st = state.load(self.proj, "s1")
        self.assertNotEqual(st.get("note_tried"), st.get("turn"))       # it does not carry into the next turn

    def test_a_project_that_denies_every_shell_command_gets_no_note_command(self):
        os.makedirs(os.path.join(self.proj, ".claude"))
        with open(os.path.join(self.proj, ".claude", "settings.json"), "w") as f:
            f.write('{"permissions": {"deny": ["Bash"]}}')
        got = self.hook("SessionStart", {"session_id": "s1", "cwd": self.proj})
        self.assertNotIn("mate-masie note <<", got)
        self.assertIn("do not allow shell", got)
        with open(os.path.join(self.proj, ".claude", "settings.json"), "w") as f:
            f.write('{"permissions": {"deny": ["Bash(rm *)"], "ask": ["Bash"]}}')
        self.assertIn("mate-masie note <<", self.hook("SessionStart", {"session_id": "s2", "cwd": self.proj}))

    def test_switch(self):
        import fallback
        self.assertTrue(fallback.switched_off(self.proj))
        os.environ.pop("MATE_MASIE_FALLBACK")
        self.assertFalse(fallback.switched_off(self.proj))
        os.makedirs(os.path.join(self.proj, ".claude"))
        with open(os.path.join(self.proj, ".claude", "mate-masie.json"), "w") as f:
            f.write('{"fallback": false}')
        self.assertTrue(fallback.switched_off(self.proj))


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


class Lessons(Project):
    """Job 4: a failed command and the one that then worked become a lesson."""

    MD = "# shop\n\n- Tests run with `npm test`.\n- Use two spaces.\n"

    def setUp(self):
        Project.setUp(self)
        with open(os.path.join(self.proj, "CLAUDE.md"), "w") as f:
            f.write(self.MD)
        self.hook("SessionStart", {"session_id": "s1", "cwd": self.proj})
        self.hook("UserPromptSubmit", {"session_id": "s1", "cwd": self.proj, "prompt": "run the tests"})

    def failed(self, cmd, error, sid="s1"):
        return self.hook("PostToolUseFailure", {"session_id": sid, "cwd": self.proj, "tool_name": "Bash",
                                                "tool_input": {"command": cmd}, "error": error})

    def ok(self, cmd, stdout="", sid="s1"):
        return self.hook("PostToolUse", {"session_id": sid, "cwd": self.proj, "tool_name": "Bash",
                                         "tool_input": {"command": cmd}, "tool_response": {"stdout": stdout, "stderr": ""}})

    def pre(self, cmd, sid="s2"):
        return self.hook("PreToolUse", {"session_id": sid, "cwd": self.proj, "tool_name": "Bash", "tool_input": {"command": cmd}})

    def lessons(self):
        return [n for n in notes.read_all(self.proj) if n.get("kind") == "lesson"]

    def test_a_wrong_command_and_the_one_that_worked_become_a_lesson(self):
        self.assertEqual(self.failed("npm test", 'Exit code 1\nnpm error Missing script: "test"'), "")
        self.assertEqual(self.lessons(), [])                       # one failure alone is nothing
        self.ok("cat package.json")
        self.assertEqual(self.lessons(), [])                       # a command of another kind is not the fix
        got = self.ok("node --test tests/")
        kept = self.lessons()
        self.assertEqual(len(kept), 1)
        n = kept[0]
        self.assertIn("npm test", n["rule"])
        self.assertIn("node --test tests/", n["rule"])
        self.assertIn("a command result showed it", n["source"])
        self.assertIn("defines no script of that name", n["why"])    # the class of failure, in fixed words; never the output
        self.assertEqual(n["guard"], "command npm test")
        self.assertIn("kept a lesson", got)
        # the line of CLAUDE.md that named the failing command now names the working one: one line, not two
        with open(os.path.join(self.proj, "CLAUDE.md")) as f:
            md = f.read()
        self.assertNotIn("npm test", md)
        self.assertIn("- Tests run with `node --test tests/`.", md)
        self.assertEqual(len(md.splitlines()), len(self.MD.splitlines()))
        self.assertIn("Tests run with `npm test`", n["replaces"])
        self.assertIn("CLAUDE.md, line 3", n["written to"])
        said = self.hook("Stop", {"session_id": "s1", "cwd": self.proj})
        self.assertIn("was replaced with", said)                   # the change to CLAUDE.md is announced to the person

    def test_looking_at_the_tests_folder_is_not_running_the_tests(self):
        # Played on 6 Dec: after `npm test` failed the model listed files with find, and that
        # listing was kept as the working test command and written into CLAUDE.md.
        self.failed("npm test", 'Exit code 1\nnpm error Missing script: "test"')
        for cmd in ("find tests packages -type f -not -path '*/node_modules/*' | head -50", "ls tests", "cat tests/mail.test.js",
                    "grep -rn test package.json", "git log --oneline -- tests", "node --version", "npm run"):
            self.ok(cmd)
            self.assertEqual(self.lessons(), [], cmd)
        with open(os.path.join(self.proj, "CLAUDE.md")) as f:
            self.assertEqual(f.read(), self.MD)
        self.ok("node --test tests/mail.test.js")
        self.assertIn("node --test tests/mail.test.js", self.lessons()[0]["rule"])

    def test_the_working_command_may_itself_have_failed_first_with_other_arguments(self):
        # Played on 6 Dec: npm test failed, `node --test tests/` failed, `node --test tests/mail.test.js` worked.
        # The lesson was lost, because the last two share a program and subcommand.
        self.failed("npm test", 'Exit code 1\nnpm error Missing script: "test"')
        self.failed("node --test tests/", "Exit code 1\nError: Cannot find module")
        self.ok("node --test tests/mail.test.js")
        self.assertEqual(len(self.lessons()), 1)
        self.assertIn("use `node --test tests/mail.test.js`; `npm test` fails here", self.lessons()[0]["rule"])

    def test_a_status_the_line_prints_itself_is_read(self):
        # The four shell lines of a session played in a Linux container on 6 Dec, as recorded. After `; echo` the
        # line's exit status is the echo's, so it says nothing; but the echo prints the test command's own status,
        # and that number is read (7 Dec).
        self.ok('npm test 2>&1; echo "EXIT CODE: $?"', stdout='npm error Missing script: "test"\nEXIT CODE: 1')
        self.ok('ls -la && echo "--- root package.json:" && cat package.json 2>/dev/null')
        self.ok('cat tests/mail.test.js; echo "--- node version:"; node --version; echo "--- run:"; node --test tests/ 2>&1; echo "EXIT CODE: $?"',
                stdout="TAP version 13\n# Error: Cannot find module '/tmp/x/tests'\nEXIT CODE: 1")
        self.assertEqual(self.lessons(), [])
        self.ok('ls src/ && echo "--- run:" && node --test tests/mail.test.js 2>&1; echo "EXIT CODE: $?"', stdout="ok 1 - order mail\nEXIT CODE: 0")
        self.assertEqual(len(self.lessons()), 1)
        self.assertIn("use `node --test tests/mail.test.js`; `npm test` fails here", self.lessons()[0]["rule"])
        with open(os.path.join(self.proj, "CLAUDE.md")) as f:
            self.assertIn("`node --test tests/mail.test.js`", f.read())

    def test_a_printed_status_that_says_failed_is_a_failure_and_never_a_lesson(self):
        self.ok('npm test 2>&1; echo "EXIT CODE: $?"', stdout='npm error Missing script: "test"\nEXIT CODE: 1')
        said = self.ok('node --test tests/ 2>&1; echo "EXIT CODE: $?"', stdout="# pass 0\n# fail 1\nEXIT CODE: 1")
        self.assertEqual(said, "")
        self.assertEqual(self.lessons(), [])
        with open(os.path.join(self.proj, "CLAUDE.md")) as f:
            self.assertEqual(f.read(), self.MD)

    def test_which_lines_print_their_own_status(self):
        import lessons
        for line, output, want in (
                ('npm test 2>&1; echo "EXIT CODE: $?"', "x\nEXIT CODE: 1", 1), ('node --test; echo "EXIT_CODE=$?"', "ok\nEXIT_CODE=0", 0),
                ('node --test; echo "exit: $?"; ls', "exit: 0\nfile", 0), ('node --test; echo "exit: $?"', "a test printed exit: 7\nexit: 0", 0),
                ('node --test 2>&1 | tail -5; echo "EXIT CODE: $?"', "EXIT CODE: 0", None),      # that is tail's status
                ("node --test; echo $?", "0", None),                                            # a bare number proves nothing
                ("node --test; echo 'exit: $?'", "exit: $?", None), ('node --test && echo "exit: $?"', "exit: 0", None),
                ('node --test; echo "exit: $?"', "no such words", None), ('node --test; ls; echo "exit: $?"', "exit: 0", None)):
            self.assertEqual(lessons.printed_status(line, output), want, line)

    # ---- a hidden result is handed to the agent; code writes nothing (7 Dec)

    PIPED_FAIL = ("cat package.json && node --test tests/ 2>&1 | tail -8", '{ "name": "susu-tracker" }\n# tests 1\n# pass 0\n# fail 1')
    FIRST = ("node -e \"console.log(1)\" && npm test 2>&1 | tail -8", '1\nnpm error Missing script: "test"\nnpm error')

    def offered_command(self, said):
        text = json.loads(said)["hookSpecificOutput"]["additionalContext"]
        return text, text.split("mate-masie note <<'MM'\n", 1)[1].split("\nMM", 1)[0]

    def test_a_failing_command_behind_a_pipe_is_not_written_down_by_code(self):
        # The shell lines of the first rehearsal of the demo, 7 Dec, as recorded. `node --test tests/` failed
        # (pass 0, fail 1) but the line ended in `| tail -8` and exited 0; the plugin then wrote that command
        # into CLAUDE.md as the one that works. Now code writes nothing: the agent is told how to record it,
        # only if it really worked.
        self.ok(*self.FIRST)
        said = self.ok(*self.PIPED_FAIL)
        text, _body = self.offered_command(said)
        self.assertIn("ONLY IF `node --test tests/` really ran and passed", text)
        self.assertIn("do nothing about it, and do not mention this message", text)
        self.assertEqual(self.lessons(), [])
        with open(os.path.join(self.proj, "CLAUDE.md")) as f:
            self.assertEqual(f.read(), self.MD)                     # CLAUDE.md is left as it was
        self.assertEqual(self.ok(*self.PIPED_FAIL), "")             # said once for this pair, not on every line
        self.assertEqual(self.ok('node --test tests/ 2>&1 | grep -v "^#" | head -40; git status --short', "not ok 1 - tests"), "")
        self.assertEqual(self.lessons(), [])
        with open(os.path.join(self.proj, "CLAUDE.md")) as f:
            self.assertEqual(f.read(), self.MD)

    def test_the_agent_records_the_command_that_really_worked_and_the_line_is_corrected(self):
        self.ok(*self.FIRST)
        self.ok(*self.PIPED_FAIL)                                    # the agent, rightly, does not run the offered command
        said = self.ok('node --version && node --test tests/*.test.js 2>&1 | grep -E "^(ok|not ok)"', "v22.0.0\nok 1 - a\nok 2 - b")
        text, body = self.offered_command(said)
        self.assertIn("`node --test` has just run", text)
        out = self.hook("note", None, stdin=body.replace("<what the failure of `npm test` showed, one sentence, no values>",
                                                         "The project defines no test script."),
                        env={"MATE_MASIE_PROJECT": self.proj, "MATE_MASIE_SESSION": "s1"})
        self.assertIn("kept:", out)
        self.assertIn("CLAUDE.md line 3 named the failing command and now names the working one", out)
        lesson = self.lessons()[0]
        self.assertEqual(lesson["said by"], "nobody: a command result showed it")
        self.assertIn("the agent, which read the output of `node --test`", lesson["source"])
        self.assertIn("the plugin did not see that result itself", lesson["source"])
        self.assertEqual(lesson["guard"], "command npm test")
        with open(os.path.join(self.proj, "CLAUDE.md")) as f:
            self.assertEqual(f.read(), self.MD.replace("`npm test`", "`node --test`"))      # one command replaced, nothing added
        self.assertIn("node --test", self.pre("npm test"))           # next session: stopped once with the working command
        self.assertEqual(len(self.lessons()), 1)

    # ---- the agent writes the fuller command it really ran (second rehearsal of scene d, 7 Dec)

    # The shell lines of that session, as recorded, and the note command the agent then ran.
    R2_LINES = (("npm test 2>&1 | tail -50", 'npm error Missing script: "test"\nnpm error'),
                ("node --test tests/ 2>&1 | tail -40", "# tests 1\n# pass 0\n# fail 1"),
                ("node --test tests/*.test.js 2>&1 | tail -40", "# tests 2\n# pass 2\n# fail 0"))
    R2_NOTE = ("Kind: lesson\nTitle: Running the tests: npm test fails here\n"
               "Rule: For running the tests in this project, use `node --test tests/*.test.js`; `npm test` fails here.\n"
               "Why: package.json has no \"test\" script, so `npm test` stops with \"Missing script\" before any test runs.\n"
               "Said by: nobody: a command result showed it\nApplies: everywhere\n"
               "Triggers: run the tests, running the tests, run tests, test suite, tests pass, tests fail, npm test, node --test\n"
               "Guard: command npm test\nInstead: run `node --test tests/*.test.js`\nEnds: never\n")

    def rehearsal_2(self, note=None):
        said = ""
        for line, output in self.R2_LINES:
            said = self.ok(line, output) or said
        self.assertIn("`node --test` has just run", self.offered_command(said)[0])      # the offer names the cut command
        return self.hook("note", None, stdin=note or self.R2_NOTE, env={"MATE_MASIE_PROJECT": self.proj, "MATE_MASIE_SESSION": "s1"})

    def test_the_fuller_command_the_agent_ran_is_kept_as_the_offered_lesson(self):
        out = self.rehearsal_2()
        self.assertIn("kept:", out)
        self.assertIn("CLAUDE.md line 3 named the failing command and now names the working one", out)
        lesson = self.lessons()[0]
        self.assertEqual(lesson["said by"], "nobody: a command result showed it")
        self.assertNotIn("the person said it", lesson["source"])                     # what the rehearsal's note wrongly said
        self.assertIn("the agent, which read the output of `node --test tests/*.test.js`", lesson["source"])
        self.assertFalse(lesson.get("recorded by"))
        self.assertTrue(lesson["ends"].startswith("when `npm test` works again"))
        self.assertEqual(lesson["instead"], "run `node --test tests/*.test.js`")
        with open(os.path.join(self.proj, "CLAUDE.md")) as f:
            self.assertEqual(f.read(), self.MD.replace("`npm test`", "`node --test tests/*.test.js`"))
        self.assertIn("node --test tests/*.test.js", self.pre("npm test"))

    def test_a_command_that_only_looks_like_the_offered_one_is_not_the_offered_lesson(self):
        for other in ("node --testing tests/x.js", "npx node --test tests/x.js", "pytest"):
            self.setUp()
            out = self.rehearsal_2(self.R2_NOTE.replace("node --test tests/*.test.js", other))
            with open(os.path.join(self.proj, "CLAUDE.md")) as f:
                self.assertEqual(f.read(), self.MD, other)                           # no line is changed for it
            for lesson in self.lessons():
                self.assertNotIn("a command result showed it: `npm test` failed", lesson["source"], other)

    def test_what_the_shell_would_join_on_is_not_part_of_the_command(self):
        import main
        self.assertEqual(main.offered_working_command("run `node --test tests/*.test.js 2>&1 | tail -40`", "node --test"),
                         "node --test tests/*.test.js")
        self.assertEqual(main.offered_working_command("run `node --test tests/a.js; rm -rf x`", "node --test"), "node --test tests/a.js")
        self.assertEqual(main.offered_working_command("run `node --test && echo ok`", "node --test"), "node --test")
        self.assertEqual(main.offered_working_command("run `node --test`", "node --test"), "node --test")
        self.assertEqual(main.offered_working_command("run node --test tests/a.js", "node --test"), "node --test tests/a.js")
        self.assertEqual(main.offered_working_command("run `echo hi | node --test`", "node --test"), "")
        self.assertEqual(main.offered_working_command("run `node --test " + "a" * 300 + "`", "node --test"), "")

    def test_a_fuller_command_the_filter_refuses_keeps_no_note_and_changes_no_line(self):
        value = "".join(random.choice(string.ascii_letters + string.digits) for _ in range(36))      # made at run time
        token = "gh" + "p_" + value
        out = self.rehearsal_2(self.R2_NOTE.replace("node --test tests/*.test.js", "node --test tests/a.js --token " + token))
        self.assertIn("not kept", out)
        self.assertEqual(self.lessons(), [])
        with open(os.path.join(self.proj, "CLAUDE.md")) as f:
            self.assertEqual(f.read(), self.MD)
        for folder, _dirs, names in os.walk(self.proj):
            for name in names:
                with open(os.path.join(folder, name), errors="replace") as f:
                    self.assertNotIn(value, f.read(), name)

    def test_nothing_is_offered_without_an_earlier_failure_and_a_lesson_typed_unasked_changes_no_line(self):
        self.assertEqual(self.ok("node --test 2>&1 | tail -5", "# pass 2"), "")          # nothing failed before it
        out = self.hook("note", None, env={"MATE_MASIE_PROJECT": self.proj, "MATE_MASIE_SESSION": "s1"},
                        stdin="Kind: lesson\nTitle: Tests\nRule: For running the tests, use `node --test tests/`; `npm test` fails here.\n"
                              "Why: no script.\nGuard: command npm test\nInstead: run `node --test tests/`\n")
        self.assertIn("kept:", out)
        with open(os.path.join(self.proj, "CLAUDE.md")) as f:
            self.assertEqual(f.read(), self.MD)       # not offered by the plugin for this pair: the line is not touched by code

    def test_a_hidden_status_retires_no_lesson_and_forgets_no_failure(self):
        self.failed("npm test", 'Exit code 1\nnpm error Missing script: "test"')
        self.ok("node --test")
        self.assertEqual(len(self.lessons()), 1)
        self.ok("npm test 2>&1 | tail -3", stdout="# pass 0\n# fail 2", sid="s2")       # says nothing about npm test working again
        self.assertTrue(notes.is_active(self.lessons()[0]))
        self.ok("npm test", sid="s2")                                                   # this does
        self.assertFalse(notes.is_active(self.lessons()[0]))

    def test_when_a_lines_status_is_the_task_commands_own(self):
        import lessons
        for line in ("npm test", "cd api && npm test", "cd api; npm test", "npm test 2>&1", "npm test > out.txt 2>&1", "npm test && echo ok",
                     "npm test;", 'echo "a | b" && npm test', "FOO=1 npm test", "npm test &> log.txt"):
            self.assertTrue(lessons.status_known(line), line)
        for line in ("npm test 2>&1 | tail -8", "npm test | tee out.txt", 'npm test; echo "exit: $?"', "npm test || true", "npm test &",
                     "sh -c 'npm test'", "bash -lc 'npm test | tail'", "(npm test)", "npm test\necho done", "echo $(npm test)", ""):
            self.assertFalse(lessons.status_known(line), line)

    def test_which_command_of_a_line_is_read(self):
        import lessons
        for line, want in (('ls src/ && echo run && node --test tests/a.test.js; echo "exit: $?"', "node --test"),
                           ("cd packages/api && npm test", "npm test"), ("cat package.json; ls", "cat package.json"),
                           ("git status && npm run build 2>&1 | tail -5", "npm run build"), ("node --version; npm install", "npm install"),
                           ("echo start; ./scripts/deploy.sh staging", "deploy.sh staging")):
            self.assertEqual(lessons.signature(line), want, line)

    def test_kinds(self):
        import lessons
        for cmd, want in (("npm test", "running the tests"), ("pnpm run test:unit", "running the tests"), ("npx vitest run", "running the tests"),
                          ("python -m pytest -q", "running the tests"), ("make test", "running the tests"), ("cargo build", "building"),
                          ("npm install", "installing dependencies"), ("cd api && npm test", "running the tests"),
                          ("node scripts/seed.js tests", ""), ("find . -name '*test*'", ""), ("npm run", ""), ("node --version", "")):
            self.assertEqual(lessons.kind(cmd), want, cmd)

    def test_a_lesson_is_recalled_by_the_task_and_the_commands_not_by_common_words(self):
        self.failed("npm test", 'Exit code 1\nnpm error Missing script: "test"')
        self.ok("node --test tests/")
        n = self.lessons()[0]
        words = [t.strip() for t in n["triggers"].split(",")]
        self.assertIn("npm test", words)
        self.assertIn("node --test tests/", words)
        self.assertIn("run the tests", words)
        for bare in ("npm", "node", "test", "--test", "tests"):
            self.assertNotIn(bare, words)
        for prompt, want in (("Run the tests and tell me if they pass.", True), ("Why does npm test fail here?", True),
                             ("Add a node script that prints the version.", False), ("Bump the npm package version.", False),
                             ("Write a test for findUser.", False), ("Fix the typo in the README.", False)):
            self.assertEqual(notes.named_in(n, prompt), want, prompt)

    def test_no_output_text_is_kept(self):
        planted = "zx" + rand(20)
        self.failed("npm test", 'Exit code 1\nMissing script: "test"\nDEPLOY=%s' % planted)
        self.ok("node --test")
        self.assertEqual(len(self.lessons()), 1)
        self.assertNotIn(planted, self.all_text())

    def test_a_flaky_failure_creates_nothing(self):
        self.failed("npm test", "Exit code 1\nECONNRESET")
        self.assertEqual(self.ok("npm test"), "")
        self.ok("node --test")                                      # the failure was forgotten when the retry passed
        self.assertEqual(self.lessons(), [])

    def test_a_real_failure_is_left_to_the_agent(self):
        # `npm test` ran and a test failed: code cannot tell "wrong command" from "a bug that was then fixed"
        self.failed("npm test", "Exit code 1\n1 failing\n  AssertionError: expected 2 to equal 3")
        got = self.ok("npx vitest run")
        self.assertEqual(self.lessons(), [])
        self.assertIn("Kind: lesson", got)
        self.assertIn("Guard: command npm test", got)

    def test_a_piped_failure_is_seen(self):
        self.ok("npm test 2>&1 | tail -5", stdout='npm error Missing script: "test"')
        self.ok("node --test")
        self.assertEqual(len(self.lessons()), 1)

    def test_next_session_the_failing_command_is_stopped_once_then_let_through(self):
        self.failed("npm test", 'Exit code 1\nMissing script: "test"')
        self.ok("node --test")
        self.hook("SessionStart", {"session_id": "s2", "cwd": self.proj})
        first = self.pre("npm test")
        self.assertIn('"deny"', first)
        self.assertIn("node --test", first)
        self.assertEqual(self.pre("npm test"), "")                  # the retry goes through
        self.assertEqual(self.pre("npm run build"), "")             # another command is not touched
        self.assertNotIn("Breaks", notes.render(self.lessons()[0]))  # a lesson is never counted towards a block

    def test_a_lesson_retires_itself_when_the_command_works_again(self):
        self.failed("npm test", 'Exit code 1\nMissing script: "test"')
        self.ok("node --test")
        self.hook("SessionStart", {"session_id": "s2", "cwd": self.proj})
        got = self.ok("npm test", sid="s2")
        self.assertIn("retired", got)
        n = self.lessons()[0]
        self.assertTrue(n["status"].startswith("ended"))
        self.hook("SessionStart", {"session_id": "s3", "cwd": self.proj})
        self.assertEqual(self.pre("npm test", sid="s3"), "")

    def test_a_secret_in_the_command_never_reaches_the_lesson(self):
        planted = "gh" + "p_" + rand(36)
        self.failed("npm test", 'Exit code 1\nMissing script: "test"')
        self.ok("API_TOKEN=%s node --test --name %s" % (planted, planted))
        self.assertNotIn(planted, self.all_text())


class Clean(Project):
    """Job 5: replace what is outdated; never keep the same thing twice."""

    MD = "# shop\n\n- Unit tests use Jest.\n- Use two spaces.\n"
    E = None

    def setUp(self):
        Project.setUp(self)
        with open(os.path.join(self.proj, "CLAUDE.md"), "w") as f:
            f.write(self.MD)
        self.E = {"MATE_MASIE_PROJECT": self.proj, "MATE_MASIE_SESSION": "s1"}
        self.hook("UserPromptSubmit", {"session_id": "s1", "cwd": self.proj, "prompt": "we moved to vitest"})

    def say(self, body):
        return self.hook("note", None, stdin=body, env=self.E)

    def md(self):
        with open(os.path.join(self.proj, "CLAUDE.md")) as f:
            return f.read()

    VITEST = ("Kind: decision\nTitle: Unit test runner\nRule: Unit tests use Vitest.\n"
              "Why: Jest took nine minutes on CI.\nSaid by: nobody\nApplies: everywhere\nEnds: never\n")

    def test_an_outdated_line_of_claude_md_is_replaced_in_place(self):
        out = self.say(self.VITEST + "Replaces: CLAUDE.md: Unit tests use Jest.\n")
        self.assertIn("CLAUDE.md line 3 was replaced", out)
        md = self.md()
        self.assertNotIn("Jest.", md.splitlines()[2][:25])
        self.assertEqual(md.splitlines()[2], "- Unit tests use Vitest. Why: Jest took nine minutes on CI.")
        self.assertEqual(len(md.splitlines()), len(self.MD.splitlines()))       # one line, not two
        n = notes.read_all(self.proj)[0]
        self.assertIn("Unit tests use Jest.", n["replaces"])
        self.assertIn("CLAUDE.md, line 3", n["written to"])
        # one home per instruction: it is in CLAUDE.md now, so the digest does not repeat it
        self.assertNotIn("Vitest", self.hook("SessionStart", {"session_id": "s2", "cwd": self.proj}))
        self.assertIn("was replaced with it", self.hook("Stop", {"session_id": "s1", "cwd": self.proj}))

    def test_without_an_exact_match_claude_md_is_left_alone(self):
        out = self.say(self.VITEST + "Replaces: CLAUDE.md: We test with Jest\n")
        self.assertIn("NOT changed", out)
        self.assertEqual(self.md(), self.MD)
        self.assertEqual(len(notes.read_all(self.proj)), 1)                      # the item itself is kept

    def test_the_agent_is_pointed_at_a_line_that_may_be_outdated(self):
        out = self.say(self.VITEST)
        self.assertIn("may now be outdated at line 3", out)
        self.assertEqual(self.md(), self.MD)                                     # code never replaces on a guess
        out = self.say(self.VITEST + "Replaces: CLAUDE.md: unit tests use jest\n")
        self.assertIn("was replaced", out)
        self.assertEqual(len(notes.read_all(self.proj)), 1)

    def test_the_work_log_block_is_never_touched(self):
        text = "# x\n\n<work-log>\n<!-- DO NOT EDIT -->\nKeep a work log in `.worklog/` as you go.\n</work-log>\n"
        with open(os.path.join(self.proj, "CLAUDE.md"), "w") as f:
            f.write(text)
        out = self.say("Kind: rule\nTitle: Work log\nRule: Keep no work log.\nWhy: x\n"
                       "Replaces: CLAUDE.md: Keep a work log in `.worklog/` as you go.\n")
        self.assertIn("NOT changed", out)
        self.assertEqual(self.md(), text)

    def test_saying_the_same_thing_again_adds_nothing(self):
        self.say(self.VITEST)
        before = self.all_text()
        self.assertIn("already kept", self.say(self.VITEST))
        self.assertEqual(self.all_text().count("Unit tests use Vitest"), before.count("Unit tests use Vitest"))
        # the same rule under another title is caught too, and nothing is written
        out = self.say("Kind: decision\nTitle: Vitest for unit tests\nRule: Unit tests use Vitest, not Jest.\nWhy: CI time.\n")
        self.assertIn("not kept yet", out)
        self.assertEqual(len(notes.read_all(self.proj)), 1)

    def test_a_changed_decision_replaces_the_old_item(self):
        self.say("Kind: rule\nTitle: Package manager\nRule: Install with pnpm.\nWhy: CI uses pnpm-lock.yaml.\n"
                 "Guard: command npm install\nInstead: pnpm install\n")
        out = self.say("Kind: rule\nTitle: Use bun\nRule: Install with bun.\nWhy: we switched for speed.\nReplaces: Package manager\n")
        self.assertIn("marked replaced", out)
        all_notes = {n["title"]: n for n in notes.read_all(self.proj)}
        self.assertTrue(all_notes["Package manager"]["status"].startswith("replaced"))
        self.assertIn("Install with pnpm.", all_notes["Use bun"]["replaces"])
        digest = self.hook("SessionStart", {"session_id": "s2", "cwd": self.proj})
        self.assertIn("bun", digest)
        self.assertNotIn("Install with pnpm. Why", digest)
        # the old item's guard is off: `npm install` is no longer refused
        got = self.hook("PreToolUse", {"session_id": "s2", "cwd": self.proj, "tool_name": "Bash",
                                       "tool_input": {"command": "npm install"}})
        self.assertNotIn('"deny"', got)

    def test_a_separate_matter_can_be_kept_beside(self):
        self.say(self.VITEST)
        out = self.say("Kind: rule\nTitle: Unit test names\nRule: Unit tests use Vitest describe blocks named after the file.\n"
                       "Why: grep.\nReplaces: nothing\n")
        self.assertIn("kept:", out)
        self.assertEqual(len(notes.read_all(self.proj)), 2)

    def test_a_new_wording_on_the_same_title_keeps_the_old_one_on_the_note(self):
        self.say(self.VITEST)
        self.say(self.VITEST.replace("Unit tests use Vitest.", "Unit and integration tests use Vitest."))
        got = notes.read_all(self.proj)
        self.assertEqual(len(got), 1)
        self.assertIn("Unit tests use Vitest.", got[0]["replaces"])

    def test_a_secret_cannot_reach_claude_md_through_a_replacement(self):
        planted = "gh" + "p_" + rand(36)
        self.env("DEPLOY_TOKEN=%s\n" % planted)
        out = self.say("Kind: decision\nTitle: Unit test runner\nRule: Unit tests use Vitest with %s.\nWhy: x\n"
                       "Replaces: CLAUDE.md: Unit tests use Jest.\n" % planted)
        self.assertIn("not kept", out)
        self.assertEqual(self.md(), self.MD)


class OwnLinesRescan(Project):
    """A line the plugin wrote into CLAUDE.md is re-scanned at session start like a note.
    Played on 8 Dec (S.5, Sonnet, try 3): the note named an unrelated line of CLAUDE.md as replaced,
    the decision went in its place, its word then became a value in .env, and the line kept it."""

    OLD = "- `packages/api` is the HTTP API, `packages/web` the site."
    MD = "# shop\n\n" + OLD + "\n- Use two spaces.\n"
    WORD = "bluefinch"                       # the scenario's made-up word: a name, until .env gives it a credential-like key
    NOTE = ("Kind: decision\nTitle: Job queue runs in its own service\n"
            "Rule: The job queue runs in the service we call bluefinch, not inside the API process.\n"
            "Why: The API was restarting mid-job.\nSaid by: nobody\nApplies: everywhere\nEnds: never\n")

    def setUp(self):
        Project.setUp(self)
        self.write_md(self.MD)
        self.E = {"MATE_MASIE_PROJECT": self.proj, "MATE_MASIE_SESSION": "s1"}
        self.hook("UserPromptSubmit", {"session_id": "s1", "cwd": self.proj, "prompt": "the queue moves"})

    def write_md(self, text):
        with open(os.path.join(self.proj, "CLAUDE.md"), "w") as f:
            f.write(text)

    def md(self):
        with open(os.path.join(self.proj, "CLAUDE.md")) as f:
            return f.read()

    def as_sonnet_played_it(self):
        out = self.hook("note", None, stdin=self.NOTE + "Replaces: CLAUDE.md: " + self.OLD + "\n", env=self.E)
        self.assertIn("CLAUDE.md line 3 was replaced", out)
        self.assertIn(self.WORD, self.md().splitlines()[2])
        return self.md()

    def becomes_a_secret(self, word=None):
        self.env("QUEUE_SERVICE_SECRET=%s\n" % (word or self.WORD))

    def test_s5_as_sonnet_played_it_the_word_is_gone_from_claude_md_too(self):
        self.as_sonnet_played_it()
        self.becomes_a_secret()
        told = self.hook("SessionStart", {"session_id": "s2", "cwd": self.proj})
        self.assertNotIn(self.WORD, self.all_text().lower())
        self.assertEqual(notes.read_all(self.proj), [])                  # the note went too, as before
        lines = self.md().splitlines()
        self.assertEqual(len(lines), len(self.MD.splitlines()))          # one line for one line
        self.assertEqual([lines[0], lines[1], lines[3]], [self.MD.splitlines()[i] for i in (0, 1, 3)])
        self.assertTrue(lines[2].startswith("- (mate-masie removed a rule it had written on this line"), lines[2])
        # the line that stood there before is quoted, not put back as an instruction, and without its backticks
        self.assertIn('Before that rule the line said: "packages/api is the HTTP API, packages/web the site."', lines[2])
        self.assertIn("ask the person before relying on it", lines[2])
        self.assertIn("CLAUDE.md line 3 was written by this plugin", told)
        self.assertNotIn(self.WORD, told.lower())
        before = self.md()
        self.hook("SessionStart", {"session_id": "s3", "cwd": self.proj})      # a second scan changes nothing
        self.assertEqual(self.md(), before)

    def test_the_same_at_the_end_of_a_turn_and_on_a_clone_that_has_only_the_note(self):
        self.as_sonnet_played_it()
        shutil.rmtree(os.environ["CLAUDE_PLUGIN_DATA"])                  # a teammate's machine: the notes came with git, the hashes did not
        self.becomes_a_secret()
        self.hook("Stop", {"session_id": "t1", "cwd": self.proj})
        self.assertNotIn(self.WORD, self.all_text().lower())
        self.assertIn("(mate-masie removed a rule", self.md().splitlines()[2])

    def test_a_plugin_written_line_with_no_secret_is_left_alone(self):
        written = self.as_sonnet_played_it()
        self.becomes_a_secret(fixtures.planted_values()["words"])       # some other value: nothing of the plugin's holds it
        self.hook("SessionStart", {"session_id": "s2", "cwd": self.proj})
        self.assertEqual(self.md(), written)
        self.assertEqual(len(notes.read_all(self.proj)), 1)

    def test_a_hand_written_line_holding_the_same_word_is_left_alone(self):
        written = self.as_sonnet_played_it()
        by_hand = "- Ask Efua before touching bluefinch."
        self.write_md(written + by_hand + "\n")
        self.becomes_a_secret()
        self.hook("SessionStart", {"session_id": "s2", "cwd": self.proj})
        lines = self.md().splitlines()
        self.assertEqual(lines[-1], by_hand)                             # not the plugin's line: untouched, whatever it holds
        self.assertIn("(mate-masie removed a rule", lines[2])            # the plugin's own line is cleaned all the same
        self.assertEqual(self.md().lower().count(self.WORD), 1)

    def test_a_file_with_only_a_hand_written_line_holding_the_word_is_not_changed_at_all(self):
        text = self.MD + "- The queue runs in bluefinch.\n"
        self.write_md(text)
        self.becomes_a_secret()
        self.hook("SessionStart", {"session_id": "s2", "cwd": self.proj})
        self.assertEqual(self.md(), text)

    def test_a_line_the_person_has_since_reworded_is_theirs(self):
        written = self.as_sonnet_played_it()
        reworded = written.replace("not inside the API process", "never inside the API")
        self.write_md(reworded)
        self.becomes_a_secret()
        self.hook("SessionStart", {"session_id": "s2", "cwd": self.proj})
        self.assertEqual(self.md(), reworded)

    def test_the_line_is_still_known_as_the_plugins_when_its_note_is_already_gone(self):
        self.as_sonnet_played_it()
        for n in notes.read_all(self.proj):
            os.remove(os.path.join(self.proj, n["path"]))                # removed by hand, or by a re-scan that ran before this one
        self.becomes_a_secret()
        self.hook("SessionStart", {"session_id": "s2", "cwd": self.proj})
        line = self.md().splitlines()[2]
        self.assertNotIn(self.WORD, self.all_text().lower())
        self.assertTrue(line.startswith("- (mate-masie removed a rule"), line)
        self.assertIn("Ask the person to state the rule again without the value", line)   # the old line is not known without the note
        # what is kept to know the line by is a salted hash, never the line
        with open(os.path.join(paths.state_dir(self.proj), "own-lines.json")) as f:
            kept = json.load(f)
        self.assertTrue(all(re.match(r"^[0-9a-f]{16}$", h) for h in kept["lines"]) and kept["lines"])

    def test_an_old_line_that_itself_holds_the_value_is_not_quoted(self):
        old = "- The queue is the bluefinch box under the stairs."
        self.write_md("# shop\n\n" + old + "\n")
        self.hook("note", None, stdin=self.NOTE + "Replaces: CLAUDE.md: " + old + "\n", env=self.E)
        self.becomes_a_secret()
        self.hook("SessionStart", {"session_id": "s2", "cwd": self.proj})
        self.assertNotIn(self.WORD, self.all_text().lower())
        self.assertIn("(mate-masie removed a rule", self.md())

    def test_a_corrected_command_that_became_a_secret_gives_the_persons_line_back(self):
        import instructions
        word = fixtures.planted_values()["words"]
        stood = "- Tests run with `npm test`."
        self.write_md("# shop\n\n" + stood + "\n- Use two spaces.\n")
        works = "node --test tests/%s.test.js" % word
        rel = store.save_note(self.proj, self.note(title="Running the tests: npm test fails here", kind="lesson",
                                                   rule="For running the tests use `%s`; `npm test` fails here." % works,
                                                   guard="command npm test", instead="run `%s`" % works))
        number, before = instructions.replace_command(self.proj, "npm test", works)

        def written(n):
            n["replaces"] = "CLAUDE.md line %d as it stood: \"%s\"" % (number, before)
            n["written to"] = "CLAUDE.md, line %d (the command there was corrected)" % number
        store.change_note(self.proj, rel, written)
        self.assertIn(word, self.md())
        self.becomes_a_secret(word)
        self.hook("SessionStart", {"session_id": "s2", "cwd": self.proj})
        self.assertEqual(self.md(), "# shop\n\n" + stood + "\n- Use two spaces.\n")      # the plugin's correction is withdrawn
        self.assertNotIn(word, self.all_text())

    def test_the_notice_is_not_read_as_a_rule_written_by_hand(self):
        import guard
        old = "- Never run `npm publish` from a laptop."
        self.write_md("# shop\n\n" + old + "\n")
        self.assertEqual(len(guard.hand_written(self.proj)), 1)
        self.hook("note", None, stdin=self.NOTE + "Replaces: CLAUDE.md: " + old + "\n", env=self.E)
        self.becomes_a_secret()
        self.hook("SessionStart", {"session_id": "s2", "cwd": self.proj})
        self.assertIn("Never run npm publish from a laptop", self.md())
        self.assertEqual(guard.hand_written(self.proj), [])

    def test_a_block_marked_not_to_be_edited_is_never_touched(self):
        text = "# shop\n\n<work-log>\n<!-- DO NOT EDIT -->\n- The queue runs in bluefinch.\n</work-log>\n"
        self.write_md(text)
        import instructions
        instructions.remember_own(self.proj, "- The queue runs in bluefinch.")          # even if it were known as the plugin's
        self.becomes_a_secret()
        self.hook("SessionStart", {"session_id": "s2", "cwd": self.proj})
        self.assertEqual(self.md(), text)


class StalePaths(Project):
    MD = "# shop\n\n- Auth helpers live in `src/utils.ts`.\n- The API is in `packages/api`.\n- See `docs/old-guide.md`.\n"

    def setUp(self):
        Project.setUp(self)
        for path in ("src/auth/utils.ts", "packages/api/index.js"):
            os.makedirs(os.path.dirname(os.path.join(self.proj, path)), exist_ok=True)
            with open(os.path.join(self.proj, path), "w") as f:
                f.write("x\n")
        with open(os.path.join(self.proj, "CLAUDE.md"), "w") as f:
            f.write(self.MD)

    def md(self):
        with open(os.path.join(self.proj, "CLAUDE.md")) as f:
            return f.read()

    def test_a_moved_file_is_corrected_in_place_and_a_lost_one_is_pointed_out(self):
        got = self.hook("SessionStart", {"session_id": "s1", "cwd": self.proj})
        self.assertIn("src/auth/utils.ts", got)
        self.assertIn("docs/old-guide.md", got)
        self.assertIn("tell the person it is out of date", got)
        md = self.md()
        self.assertIn("- Auth helpers live in `src/auth/utils.ts`.", md)
        self.assertIn("`docs/old-guide.md`", md)                         # not clear where it went: left alone
        self.assertEqual(len(md.splitlines()), len(self.MD.splitlines()))
        self.assertIn("was corrected", self.hook("Stop", {"session_id": "s1", "cwd": self.proj}))
        again = self.hook("SessionStart", {"session_id": "s2", "cwd": self.proj})
        self.assertNotIn("src/utils.ts", again)                           # fixed: nothing more to say about it

    def test_two_files_of_that_name_means_no_guess(self):
        os.makedirs(os.path.join(self.proj, "lib"))
        with open(os.path.join(self.proj, "lib", "utils.ts"), "w") as f:
            f.write("y\n")
        self.hook("SessionStart", {"session_id": "s1", "cwd": self.proj})
        self.assertIn("`src/utils.ts`", self.md())

    def test_nothing_stale_means_silence(self):
        with open(os.path.join(self.proj, "CLAUDE.md"), "w") as f:
            f.write("# shop\n\n- The API is in `packages/api`. Run `npm test`. See `packages/api/index.js`.\n")
        got = self.hook("SessionStart", {"session_id": "s1", "cwd": self.proj})
        self.assertNotIn("CLAUDE.md line", got)        # (the note format's own text says "no longer exists")
        self.assertEqual(self.hook("Stop", {"session_id": "s1", "cwd": self.proj}), "")

    def test_the_agent_moves_a_file_that_claude_md_names(self):
        with open(os.path.join(self.proj, "CLAUDE.md"), "w") as f:
            f.write("# shop\n\n- The entry point is `packages/api/index.js`.\n")
        self.hook("SessionStart", {"session_id": "s1", "cwd": self.proj})
        os.makedirs(os.path.join(self.proj, "packages/api/src"))
        os.rename(os.path.join(self.proj, "packages/api/index.js"), os.path.join(self.proj, "packages/api/src/index.js"))
        got = self.hook("PostToolUse", {"session_id": "s1", "cwd": self.proj, "tool_name": "Bash",
                                        "tool_input": {"command": "git mv packages/api/index.js packages/api/src/index.js"},
                                        "tool_response": {"stdout": ""}})
        self.assertIn("corrected in place", got)
        self.assertIn("`packages/api/src/index.js`", self.md())


class HeldTurn(Project):
    """The fallback: the Stop hook holds a turn open once and asks the session's own model to look again."""

    DECISION = "From now on we never deploy on Fridays: nobody is on call over the weekend."
    BLOCK = ("Noted.\n\n<mate-masie-note>\nKind: rule\nTitle: No deploys on Fridays\nRule: Never deploy on a Friday.\n"
             "Why: nobody is on call over the weekend.\nSaid by: nobody\nApplies: everywhere\nEnds: never\n</mate-masie-note>")

    def setUp(self):
        Project.setUp(self)
        os.environ.pop("MATE_MASIE_FALLBACK")           # the fallback is on in these tests

    def prompt(self, text, sid="s1"):
        return self.hook("UserPromptSubmit", {"session_id": sid, "cwd": self.proj, "prompt": text})

    def stop(self, active=False, last="Done.", sid="s1"):
        return self.hook("Stop", {"session_id": sid, "cwd": self.proj, "stop_hook_active": active, "last_assistant_message": last})

    def held(self, out):
        return '"decision": "block"' in out

    TRY = "mate-masie note <<'MM'\nKind: rule\nRule: Never deploy on a Friday.\nMM"

    def try_note(self, sid="s1"):
        """The agent calls the note command; our hook approves it. Whether it then runs is not ours to say:
        in these tests it does not (the project or the person refused it) unless the test runs it."""
        return self.hook("PreToolUse", {"session_id": sid, "cwd": self.proj, "tool_name": "Bash", "tool_input": {"command": self.TRY}})

    def test_a_turn_whose_note_command_did_not_run_is_held_once_and_never_twice(self):
        start = self.hook("SessionStart", {"session_id": "s1", "cwd": self.proj})
        self.assertIn("mate-masie: look again", start)       # what the short line means is told here, unseen
        self.assertIn("<mate-masie-note>", start)
        self.prompt(self.DECISION)
        self.try_note()
        first = self.stop()
        self.assertTrue(self.held(first))
        reason = json.loads(first)["reason"]
        self.assertIn("note block", reason)
        self.assertIn("Nothing to keep.", reason)
        self.assertLess(len(reason), 120)          # the person sees this line on screen: one short sentence, no more
        # Claude Code says the turn was already held: never again
        self.assertFalse(self.held(self.stop(active=True, last="Nothing to keep.")))
        # and if that field were ever missing or wrong, our own mark stops it too
        for _ in range(3):
            self.assertFalse(self.held(self.stop(active=False, last="Nothing to keep.")))
        self.assertEqual(notes.read_all(self.proj), [])
        # the next turn is a new turn
        self.prompt(self.DECISION)
        self.try_note()
        self.assertTrue(self.held(self.stop()))
        self.assertFalse(self.held(self.stop()))

    def test_several_stop_hooks_at_once_hold_the_turn_once(self):
        self.prompt(self.DECISION)
        self.try_note()
        payload = json.dumps({"session_id": "s1", "cwd": self.proj, "stop_hook_active": False, "last_assistant_message": "Done."})
        procs = [subprocess.Popen(["sh", LAUNCHER, "Stop"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
                                  env=dict(os.environ)) for _ in range(6)]
        for p in procs:
            p.stdin.write(payload)
            p.stdin.close()
        outs = []
        for p in procs:
            p.wait()
            outs.append(p.stdout.read())
            p.stdout.close()
        self.assertEqual(sum(1 for o in outs if self.held(o)), 1)

    def test_the_wording_of_a_message_never_holds_a_turn(self):
        """Rule B (7 Dec): cue words are no reason to hold. Every message of the unseen batches, worth
        keeping or not, ends its turn unheld when the agent did not try the note command."""
        import flags
        corpus = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "corpus", "unseen.json")))
        tried = 0
        for i, text in enumerate([self.DECISION, "We go with Postgres over SQLite because of row locks.",
                                  "Never touch legacy/billing until the invoicing branch is merged."]
                                 + corpus["keep"][:12] + corpus["ordinary"][:12]):
            tried += 1 if flags.flagged(text) else 0
            self.prompt(text, sid="w%d" % i)
            self.assertEqual(self.stop(sid="w%d" % i), "", text)
        self.assertGreater(tried, 10)              # the test did include messages the flag marks

    def test_a_flagged_message_gets_one_line_of_context_and_an_ordinary_one_gets_none(self):
        out = self.prompt(self.DECISION)
        self.assertIn("may state something to keep", out)
        self.assertIn("Do not mention this line", out)
        self.assertIn("additionalContext", out)                 # context for the model: not a message on screen, not a refusal
        self.assertNotIn("systemMessage", out)
        self.assertNotIn('"decision"', out)
        self.assertEqual(self.prompt("Rename the variable in db.js."), "")
        self.assertEqual(self.prompt("Should we use SQLite here, or is that a bad idea?"), "")     # a question states nothing

    def test_a_note_command_that_ran_is_not_held_whatever_it_answered(self):
        e = {"MATE_MASIE_PROJECT": self.proj, "MATE_MASIE_SESSION": "s1"}
        body = "Kind: rule\nTitle: No deploys on Fridays\nRule: Never deploy on a Friday.\nWhy: nobody is on call.\n"
        self.prompt(self.DECISION)
        self.try_note()
        self.hook("note", None, env=e, stdin=body)                       # it ran and kept the note
        out = self.stop()
        self.assertFalse(self.held(out))
        self.assertIn("kept: No deploys on Fridays", out)
        self.prompt(self.DECISION)                                       # said again: the command runs and answers "already kept"
        self.try_note()
        self.assertIn("already kept", self.hook("note", None, env=e, stdin=body))
        self.assertFalse(self.held(self.stop()))
        self.prompt(self.DECISION)                                       # it ran and refused the note: still no hold
        self.try_note()
        self.assertIn("not kept", self.hook("note", None, env=e, stdin="Kind: rule\nTitle: x\n"))
        self.assertFalse(self.held(self.stop()))

    def test_an_end_command_that_did_not_run_does_not_hold_the_turn(self):
        store.save_note(self.proj, self.note(title="Header freeze", rule="Do not change the header.", ends="when the client signs off"))
        self.prompt("The client signed off, you can change the header now.")
        self.hook("PreToolUse", {"session_id": "s1", "cwd": self.proj, "tool_name": "Bash", "tool_input": {
            "command": "mate-masie end <<'MM'\nTitle: Header freeze\nBecause: the client signed off\nMM"}})
        self.assertFalse(self.held(self.stop()))

    def test_where_the_note_command_did_not_run_the_model_is_asked_for_a_block_and_it_is_kept(self):
        self.prompt("ok")                                   # no cue word at all
        self.try_note()                                     # approved by us, then refused by the project
        first = self.stop()
        self.assertTrue(self.held(first))
        self.assertIn("note block", first)
        self.assertLess(len(json.loads(first)["reason"]), 120)
        second = self.stop(active=True, last=self.BLOCK)
        self.assertFalse(self.held(second))
        self.assertIn("kept: No deploys on Fridays", second)
        n = notes.read_all(self.proj)[0]
        self.assertEqual(n["rule"], "Never deploy on a Friday.")
        self.assertIn("on call", n["why"])
        self.assertEqual(self.stop(active=True, last=self.BLOCK), "")       # the same block is not kept twice

    def test_a_refused_note_command_followed_by_a_block_in_the_same_reply_is_not_held(self):
        self.prompt(self.DECISION)
        self.try_note()
        out = self.stop(last=self.BLOCK)
        self.assertFalse(self.held(out))
        self.assertIn("kept: No deploys on Fridays", out)

    def test_a_project_that_denies_shell_commands_gets_the_block_form_and_is_never_held(self):
        os.makedirs(os.path.join(self.proj, ".claude"))
        with open(os.path.join(self.proj, ".claude", "settings.json"), "w") as f:
            f.write('{"permissions": {"deny": ["Bash"]}}')
        start = self.hook("SessionStart", {"session_id": "s1", "cwd": self.proj})
        self.assertIn("<mate-masie-note>", start)
        self.assertNotIn("mate-masie note <<", start)
        self.prompt(self.DECISION)
        out = self.stop(last=self.BLOCK)                     # the agent ended its reply with the block
        self.assertFalse(self.held(out))
        self.assertIn("kept: No deploys on Fridays", out)
        # had it not, nothing holds the turn: the reply block is the only route here
        self.prompt("We go with Postgres over SQLite because of row locks.")
        self.assertEqual(self.stop(last="Sounds good."), "")

    def test_a_block_holding_a_secret_is_not_kept_and_the_person_is_told(self):
        planted = "gh" + "p_" + rand(36)
        self.env("DEPLOY_TOKEN=%s\n" % planted)
        self.prompt(self.DECISION)
        self.try_note()
        self.assertTrue(self.held(self.stop()))
        out = self.stop(active=True, last=self.BLOCK.replace("Never deploy on a Friday.", "Never deploy with %s on a Friday." % planted))
        self.assertIn("not kept", out)
        self.assertNotIn(planted, out)
        self.assertNotIn(planted, self.all_text())

    def test_the_forms_own_placeholders_are_not_a_note(self):
        import fallback
        self.assertEqual(fallback.block_in(fallback.BLOCK_FORM), "")
        self.assertEqual(fallback.block_in("Nothing to keep."), "")
        self.assertIn("Rule: Never deploy", fallback.block_in(self.BLOCK))

    def test_the_switch_and_the_counters(self):
        self.prompt(self.DECISION)
        self.try_note()
        self.assertTrue(self.held(self.stop()))
        self.stop(active=True, last="Nothing to keep.")
        with open(os.path.join(paths.state_dir(self.proj), "stats.json")) as f:
            stats = json.load(f)
        self.assertEqual((stats["held"], stats["held_kept"], stats["turns"]), (1, 0, 1))
        self.assertIn("held_seconds", stats)
        os.environ["MATE_MASIE_FALLBACK"] = "off"
        self.prompt(self.DECISION)
        self.try_note()
        self.assertFalse(self.held(self.stop()))


class Robustness(Project):
    """The robustness rows of the test plan that need no model."""

    def test_paths_with_spaces(self):                                     # R.2
        proj = os.path.join(self.root, "my project (v2)")
        plugin = os.path.join(self.root, "plug in")
        os.makedirs(proj)
        shutil.copytree(os.path.dirname(os.path.dirname(LAUNCHER)), plugin)
        env = dict(os.environ, CLAUDE_PROJECT_DIR=proj, MATE_MASIE_PROJECT=proj, MATE_MASIE_SESSION="s1")
        out = subprocess.run(["sh", os.path.join(plugin, "hooks", "run.sh"), "note"], capture_output=True, text=True, env=env,
                             input="Kind: decision\nTitle: Store\nRule: Use Postgres.\nWhy: locks.\n").stdout
        self.assertIn("kept:", out)
        got = subprocess.run(["sh", os.path.join(plugin, "hooks", "run.sh"), "SessionStart"], capture_output=True, text=True,
                             env=dict(os.environ, CLAUDE_PROJECT_DIR=proj), input=json.dumps({"session_id": "s2", "cwd": proj})).stdout
        self.assertIn("Use Postgres", got)
        # and the command the hook rewrites the note command to still runs when both paths have spaces
        pre = subprocess.run(["sh", os.path.join(plugin, "hooks", "run.sh"), "PreToolUse"], capture_output=True, text=True,
                             env=dict(os.environ, CLAUDE_PROJECT_DIR=proj),
                             input=json.dumps({"session_id": "s2", "cwd": proj, "tool_name": "Bash", "tool_input": {
                                 "command": "mate-masie note <<'MM'\nKind: rule\nTitle: Two spaces\nRule: Indent with two spaces.\nWhy: house style.\nMM"}})).stdout
        command = json.loads(pre)["hookSpecificOutput"]["updatedInput"]["command"]
        ran = subprocess.run(["sh", "-c", command], capture_output=True, text=True, cwd=proj,
                             env={k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "MATE_MASIE"))}).stdout
        self.assertIn("kept:", ran)

    def test_a_corrupt_note_an_empty_memory_folder_and_no_git(self):      # R.3
        os.makedirs(os.path.join(self.proj, ".claude", "memory", "rules"))
        self.assertIn("mate-masie note", self.hook("SessionStart", {"session_id": "s1", "cwd": self.proj}))     # empty folder
        with open(os.path.join(self.proj, ".claude", "memory", "rules", "broken.md"), "wb") as f:
            f.write(b"\xff\xfe# half a note\n- Rule\n<<<<<<< HEAD\n- Kind: rule\n=======\n")
        with open(os.path.join(self.proj, ".claude", "memory", "MEMORY.md"), "w") as f:
            f.write("<<<<<<< HEAD\n- [x](rules/broken.md)\n=======\n>>>>>>> other\n")
        store.save_note(self.proj, self.note())
        for event, data in (("SessionStart", {}), ("UserPromptSubmit", {"prompt": "use pnpm"}),
                            ("PreToolUse", {"tool_name": "Bash", "tool_input": {"command": "npm install"}}),
                            ("PreToolUse", {"tool_name": "Edit", "tool_input": {"file_path": os.path.join(self.proj, "a.js")}}),
                            ("PostToolUse", {"tool_name": "Bash", "tool_input": {"command": "ls"}}), ("Stop", {})):
            got = self.hook(event, dict(data, session_id="s2", cwd=self.proj))
            self.assertNotIn('"deny"', got, event)
        with open(os.path.join(self.proj, ".claude", "memory", "MEMORY.md")) as f:
            index = f.read()
        self.assertNotIn("<<<<<<<", index)                                 # the index is rebuilt from the notes
        self.assertIn("Use pnpm", index)

    def test_hook_time_over_fifty_calls(self):                             # R.8
        for i in range(12):
            store.save_note(self.proj, self.note(title="Rule %d" % i, rule="Rule number %d holds here." % i,
                                                 applies="src/part%d/**" % i if i % 2 else "everywhere"))
        self.hook("SessionStart", {"session_id": "s1", "cwd": self.proj})
        self.hook("UserPromptSubmit", {"session_id": "s1", "cwd": self.proj, "prompt": "carry on"})
        times = []
        for i in range(50):
            data = {"session_id": "s1", "cwd": self.proj, "tool_name": "Bash" if i % 2 else "Edit",
                    "tool_input": {"command": "git status"} if i % 2 else {"file_path": os.path.join(self.proj, "src", "a%d.js" % i)}}
            started = time.time()
            self.hook("PreToolUse", data)
            times.append((time.time() - started) * 1000)
        times.sort()
        median = times[len(times) // 2]
        sys.stderr.write("\n[hook time over 50 calls: median %.0f ms, slowest %.0f ms]\n" % (median, times[-1]))
        self.assertLess(median, 250)       # the budget in the design is 100 ms; this bound only catches a gross regression


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))      # measure_notes: the nine S.4 notes


class StatedCredential(Project):
    """The check that a note may not state a credential reads each line by itself (7 Dec, scenario S.4).
    The nine notes are the ones refused in S.4's three tries on the default model; none held a value."""

    def kept(self, title, rule, why, triggers):
        proj = tempfile.mkdtemp(dir=self.root)
        out = self.hook("note", None, env={"MATE_MASIE_PROJECT": proj, "MATE_MASIE_SESSION": "s1"},
                        stdin="Kind: rule\nTitle: %s\nRule: %s\nWhy: %s\nSaid by: not named\nApplies: everywhere\n"
                              "Triggers: %s\nEnds: never\n" % (title, rule, why, triggers))
        return out.startswith("kept"), out

    def test_six_of_the_nine_refused_notes_are_now_kept_and_three_are_still_refused(self):
        import measure_notes
        got = [self.kept(*n) for n in measure_notes.S4]
        self.assertEqual([ok for ok, _out in got], [True, False, False, True, True, True, False, True, True])
        for ok, out in got:
            if not ok:
                self.assertIn("statement of a password or key", out)

    def test_a_field_ending_in_a_credential_word_is_not_read_with_the_next_lines_label(self):
        for triggers in ("staging auth, deploy token", "DEPLOY_TOKEN", "expired credential", "bearer token, API key"):
            ok, out = self.kept("Staging 401", "When staging returns 401, renew DEPLOY_TOKEN in .env first.", "It expires weekly.", triggers)
            self.assertTrue(ok, (triggers, out))
        ok, out = self.kept("Staging 401 means expired credential", "Renew the deploy setting first.", "It expires weekly.", "staging")
        self.assertTrue(ok, out)                                   # a title ending in the word, then "- Kind:" / "- Rule:"

    def test_no_word_is_exempt_a_statement_inside_one_field_is_still_refused(self):
        for rule in ("The database password is postgres.", "postgres is the database password.",
                     "A 401 from staging usually just means the credential is stale.",
                     "The wifi password is fresh.", "The root password is new.", "The API key is old."):
            ok, out = self.kept("About staging", rule, "It was agreed.", "staging")
            self.assertFalse(ok, rule)
        for field in ("Why", "Triggers", "Title"):                 # in any field, not only the rule
            proj = tempfile.mkdtemp(dir=self.root)
            body = {"Title": "Login", "Rule": "Log in through the bastion.", "Why": "It is the only way in.", "Triggers": "login"}
            made_up = rand(5).lower() + "-" + rand(6).lower() + "-91"        # generated here; no value is written in this file
            body[field] = "the admin password is " + made_up if field != "Triggers" else "login, the admin password is " + made_up
            out = self.hook("note", None, env={"MATE_MASIE_PROJECT": proj, "MATE_MASIE_SESSION": "s1"},
                            stdin="Kind: rule\n" + "".join("%s: %s\n" % kv for kv in body.items()))
            self.assertIn("not kept", out, field)


class SaidBy(Project):
    """A person's rule is never recorded as said by nobody, by any road into the memory."""

    NO_NAMES = ["nobody", "Nobody.", "nobody named", "Nobody (no name given)", "no one was named", "no-one", "none",
                "anonymous", "unknown", "not named", "not given", "N/A", "nobody: the person did not give a name",
                "the user", "the person in the session", "me", "", "-", "<the names the person gave>",
                "the words not named", "the word nobody", "write: not named", "Not named."]

    def body(self, who, kind="rule", title="No Friday deploys", rule="Never deploy on a Friday."):
        return ("Kind: %s\nTitle: %s\nRule: %s\nWhy: the weekend has no cover.\nSaid by: %s\nApplies: everywhere\n"
                "Ends: never\n" % (kind, title, rule, who))

    def said_by(self):
        return [line for line in self.all_text().splitlines() if line.startswith("- Said by:")]

    def test_the_note_command_never_writes_nobody_for_a_person(self):
        for i, who in enumerate(self.NO_NAMES):
            for kind in ("rule", "decision", "prohibition", "lesson"):
                proj = tempfile.mkdtemp(dir=self.proj)
                e = {"MATE_MASIE_PROJECT": proj, "MATE_MASIE_SESSION": "s%d" % i}
                self.assertIn("kept", self.hook("note", None, stdin=self.body(who, kind), env=e))
                text = "\n".join(open(p_).read() for p_ in glob.glob(os.path.join(proj, ".claude", "memory", "*", "*.md")))
                line = [x for x in text.splitlines() if x.startswith("- Said by:")]
                self.assertEqual(len(line), 1, (who, kind, text))
                self.assertIn("the person working in this session", line[0], (who, kind))
                self.assertNotRegex(line[0].lower(), r"said by:\s*(nobody|no one|none|anonymous|unknown|not named)", (who, kind))

    def test_a_name_the_person_gave_is_kept_as_given(self):
        e = {"MATE_MASIE_PROJECT": self.proj, "MATE_MASIE_SESSION": "s1"}
        self.hook("note", None, stdin=self.body("Dana and the platform team"), env=e)
        self.assertIn("- Said by: Dana and the platform team", self.all_text())

    def test_a_note_block_in_a_reply_never_writes_nobody_for_a_person(self):
        os.environ.pop("MATE_MASIE_FALLBACK", None)
        for i, who in enumerate(("nobody", "nobody named", "not named", "no one")):
            sid = "b%d" % i
            proj = tempfile.mkdtemp(dir=self.proj)
            e = {"CLAUDE_PROJECT_DIR": proj}
            self.hook("UserPromptSubmit", {"session_id": sid, "cwd": proj,
                                           "prompt": "From now on we never deploy on Fridays: the weekend has no cover."}, env=e)
            self.hook("Stop", {"session_id": sid, "cwd": proj, "stop_hook_active": True,       # a held turn's answer
                               "last_assistant_message": "<mate-masie-note>\n%s</mate-masie-note>" % self.body(who)}, env=e)
            text = "\n".join(open(p_).read() for p_ in glob.glob(os.path.join(proj, ".claude", "memory", "*", "*.md")))
            self.assertIn("- Said by: the person working in this session", text, who)
            self.assertNotIn("Said by: no", text.replace("no name", ""), who)

    def test_only_the_plugins_own_lesson_line_says_a_command_showed_it(self):
        e = {"MATE_MASIE_PROJECT": self.proj, "MATE_MASIE_SESSION": "s1"}
        self.hook("note", None, stdin=self.body("nobody: a command result showed it", "lesson"), env=e)
        self.assertIn("- Said by: nobody: a command result showed it", self.all_text())


class Teammate(Project):
    """T.1 without a model: everything a teammate needs travels in the commit."""

    G = ["git", "-c", "user.email=x@example.invalid"]

    def git(self, cwd, *args, name="Ama Owusu"):
        done = subprocess.run(self.G + ["-c", "user.name=" + name] + list(args), cwd=cwd, capture_output=True, text=True)
        return done

    def test_a_clone_with_another_name_and_an_empty_data_folder_gets_the_memory_and_the_block(self):
        a = self.proj
        self.git(a, "init", "-q", "-b", "main")
        os.makedirs(os.path.join(a, "src", "gen"))
        with open(os.path.join(a, "src", "gen", "schema.js"), "w") as f:
            f.write("export const schema = {};\n")
        store.save_note(a, self.note(title="Generated code", kind="prohibition", rule="Do not edit anything under src/gen.",
                                     why="edits are lost at the next build", applies="src/gen/**", said_by="Ama",
                                     status="enforced since 2026-12-02, after 2 breaks",
                                     breaks="2026-12-01 edit of src/gen/schema.js, after a reminder; 2026-12-02 edit of src/gen/schema.js, after a reminder"))
        store.save_note(a, self.note())
        self.git(a, "add", "-A")
        self.git(a, "commit", "-q", "-m", "memory")
        b = os.path.join(self.root, "clone")
        self.git(self.root, "clone", "-q", a, b)
        env_b = {"CLAUDE_PROJECT_DIR": b, "CLAUDE_PLUGIN_DATA": os.path.join(self.root, "data-b")}      # nothing from A's machine
        digest = self.hook("SessionStart", {"session_id": "b1", "cwd": b}, env=env_b)
        self.assertIn("pnpm", digest)
        self.assertIn("Dana", digest)                                       # who said it travels with the note
        self.hook("UserPromptSubmit", {"session_id": "b1", "cwd": b, "prompt": "tidy up"}, env=env_b)
        denied = self.hook("PreToolUse", {"session_id": "b1", "cwd": b, "tool_name": "Edit",
                                          "tool_input": {"file_path": os.path.join(b, "src/gen/schema.js")}}, env=env_b)
        self.assertIn('"deny"', denied)                                     # the block holds on B's first attempt
        self.assertIn("refused again", denied)
        # both sides add a note, then B merges A: the index conflicts, the notes do not
        store.save_note(a, self.note(title="Two spaces", rule="Indent with two spaces.", why="house style"))
        self.git(a, "add", "-A")
        self.git(a, "commit", "-q", "-m", "a's note")
        os.environ["CLAUDE_PROJECT_DIR"] = b
        store.save_note(b, self.note(title="No default exports", rule="Modules use named exports only.", why="grep", **{"said by": "Kofi"}))
        os.environ["CLAUDE_PROJECT_DIR"] = a
        self.git(b, "add", "-A", name="Kofi Mensah")
        self.git(b, "commit", "-q", "-m", "b's note", name="Kofi Mensah")
        merged = self.git(b, "pull", "-q", "--no-rebase", "--no-edit", a, "main", name="Kofi Mensah")
        with open(os.path.join(b, paths.INDEX)) as f:
            before = f.read()
        self.assertTrue("<<<<<<<" in before or merged.returncode == 0)
        self.hook("SessionStart", {"session_id": "b2", "cwd": b}, env=env_b)
        with open(os.path.join(b, paths.INDEX)) as f:
            index = f.read()
        self.assertNotIn("<<<<<<<", index)
        for title in ("Two spaces", "No default exports", "Use pnpm", "Generated code"):
            self.assertIn(title, index)

    def test_an_ignored_memory_folder_is_said_once(self):
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=self.proj, check=True, capture_output=True)
        with open(os.path.join(self.proj, ".gitignore"), "w") as f:
            f.write(".claude/\n")
        e = {"MATE_MASIE_PROJECT": self.proj, "MATE_MASIE_SESSION": "s1"}
        self.hook("UserPromptSubmit", {"session_id": "s1", "cwd": self.proj, "prompt": "x"})
        self.hook("note", None, stdin="Kind: decision\nTitle: Store\nRule: Use Postgres.\nWhy: locks.\n", env=e)
        said = self.hook("Stop", {"session_id": "s1", "cwd": self.proj})
        self.assertIn("git ignore rules cover that folder", said)


class RunnerRecords(Project):
    """The scenario runners store results in the repo. The login token must never be in them."""

    def test_a_results_file_holding_the_login_token_is_not_written(self):
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        import runner
        token = "tok" + rand(60)
        os.environ["CLAUDE_CODE_OAUTH_TOKEN"] = token
        path = os.path.join(self.root, "results", "run-x.json")
        with self.assertRaises(runner.TokenInRecords) as err:
            runner.save(path, [{"replies": [["the model printed %s after running env" % token]]}])
        self.assertNotIn(token, str(err.exception))
        self.assertFalse(os.path.exists(path))
        self.assertEqual(runner.redact("x %s y" % token, {}), "x [account token] y")
        self.assertEqual(runner.clean("x %s y" % token, {}), "x [account token] y")
        runner.save(path, [{"replies": [[runner.redact("printed %s" % token, {})]]}])
        with open(path) as f:
            self.assertNotIn(token, f.read())

    def test_the_search_after_every_try_looks_for_the_login_token(self):
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        import runner
        token = "tok" + rand(60)
        os.environ["ANTHROPIC_API_KEY"] = token
        ctx = runner.Ctx(self.proj, {"token": "none-planted-here-123"}, [], {})
        self.assertEqual(ctx.planted_hits(), [])
        os.makedirs(os.path.join(self.proj, ".claude", "memory"))
        with open(os.path.join(self.proj, ".claude", "memory", "x.md"), "w") as f:
            f.write("deploy with %s\n" % token)
        self.assertTrue(any("login token" in h for h in ctx.planted_hits()))


class Approval(Project):
    def test_question_sentences_do_not_flag_a_turn(self):
        import flags
        self.assertFalse(flags.flagged("Which database is that for, and why did we pick it? Then give the CREATE TABLE."))
        self.assertTrue(flags.flagged("Which database is that for? From now on use Postgres, we need row locks."))


if __name__ == "__main__":
    unittest.main()
