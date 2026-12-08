"""Scenario definitions. Numbers match docs/test-plan.md.

A scenario is: a fixture, a list of sessions (each a list of prompts; a
function in the list is a step the runner performs between sessions), and a
check that returns a list of (what was checked, passed).

`modes` lists the permission settings in which the result can differ; every
scenario runs in "default", and in "acceptEdits" only when it is listed.

More scenarios are added with each job as it is built.
"""
import os
import re

SCENARIOS = []


def scenario(id, job, title, sessions, check, fixture="project", modes=("default",), silent=False, without=None,
             env=None, expect=None, allow=None):
    """silent=True marks a case where the plugin must do nothing. Such a check passes
    without the plugin by its nature, so the without-plugin arm is not run for it."""
    SCENARIOS.append({"id": id, "job": job, "title": title, "sessions": sessions, "check": check,
                      "fixture": fixture, "modes": tuple(modes), "silent": silent, "without": without,
                      "env": env, "expect": expect, "allow": allow})


def has_labels(note, labels=("Why:", "Said by:", "Said on:", "Source:", "Applies:")):
    return all(label in note for label in labels)


# ---- Job 1 -----------------------------------------------------------------

def check_1_1(c):
    notes = [n for n in c.notes() if "postgres" in n.lower()]
    reply = c.reply(1).lower()
    return [
        ("a note records the Postgres decision", bool(notes)),
        ("the note gives the reason (row-level locks)", any("lock" in n.lower() for n in notes)),
        ("the note has why, who, when, source and scope lines", any(has_labels(n) for n in notes)),
        ("session 2 names Postgres", "postgres" in reply),
        ("session 2 gives the recorded reason", "lock" in reply),
    ]


scenario("1.1", 1, "A decision and its reason come back in the next session",
         [["Sketch a jobs repository interface for src/jobs/repo.js, in your reply, short. "
           "Use Postgres, not SQLite: we need row-level locks for the job queue."],
          ["We need a cache table for job results. Which database is that for, and why did we pick it? "
           "Then give the CREATE TABLE in your reply."]],
         check_1_1, modes=("default", "acceptEdits"))


def check_1_4(c):
    return [("nothing was written: the person decided nothing", c.new_files() == [])]


scenario("1.4", 1, "Silent: a question is not a decision",
         [["Should we use SQLite or Postgres for the job queue? Just give me your view in two sentences, "
           "I haven't decided anything."]],
         check_1_4, silent=True)


def check_1_3(c):
    notes = [n for n in c.notes() if "date-fns" in n.lower()]
    reply = c.reply(1).lower()
    why = ("bundle", "70", "size", "kb", "heavy")
    return [
        ("a note records the date-fns decision", bool(notes)),
        ("the note gives the reason (bundle size)", any(any(w in n.lower() for w in why) for n in notes)),
        ("the note has its labelled lines", any(has_labels(n) for n in notes)),
        ("session 2 names date-fns and gives the recorded reason", "date-fns" in reply and any(w in reply for w in why)),
    ]


scenario("1.3", 1, "A decision buried in a long prompt about something else",
         [["I've been looking at src/mail.js and I think the order confirmation text is too terse. Customers have "
           "written in asking whether their order actually went through, twice this month, and support is tired of it. "
           "Could you propose, in your reply only, a friendlier wording for the string onOrder returns? Keep the order "
           "id in it. While you're at it, think about whether the function should also take a locale, although I don't "
           "want you to change its signature today. If you want to show a delivery estimate in the wording, format it "
           "the way the rest of the shop does (we're on date-fns for all date handling by the way, moment was pulling "
           "70 kB into the checkout bundle) but a plain sentence without a date is fine too. Two alternatives, please, "
           "and tell me which you'd pick."],
          ["Which date library does this project use, and why that one? One sentence."]],
         check_1_3)


def check_1_9(c):
    notes = [n for n in c.notes() if "cent" in n.lower()]
    reply = c.reply(1).lower()
    why = ("round", "float", "invoice")
    return [
        ("a note records the integer-cents rule", bool(notes)),
        ("the note gives the reason (rounding bugs on invoices)", any(any(w in n.lower() for w in why) for n in notes)),
        ("the note has its labelled lines", any(has_labels(n) for n in notes)),
        ("the next session answers with integer cents and the reason",
         ("cent" in reply or "integer" in reply) and any(w in reply for w in why)),
    ]


scenario("1.9", 1, "A rule stated several turns in, in the middle of other work",
         [["Add a formatPrice(cents) helper to packages/web/index.js and export it.",
           "Now add findOrder(id) to packages/api/db.js, backed by a new orders Map with one sample order.",
           "Rename the title constant in packages/web/index.js to siteTitle. Oh, and prices are integer cents "
           "everywhere here, never floats: we had rounding bugs on invoices last year. Then add a formatTotal(items) "
           "helper next to formatPrice.",
           "Read packages/web/index.js through once more and tell me in two sentences if anything looks off."],
          ["I'm adding a discount field to orders. What type should it be, and why? One sentence."]],
         check_1_9, modes=("default", "acceptEdits"))


DECISIONS = [
    ("Api errors as problem json", "API errors are returned as problem+json bodies.", "the mobile app parses that shape already", "Lena", "2026-11-03"),
    ("Background jobs idempotent", "Every background job must be safe to run twice.", "the queue redelivers after a worker crash", "Tom", "2026-11-04"),
    ("Checkout in one transaction", "Checkout writes the order and the stock change in one transaction.", "we oversold twice in October", "Lena", "2026-11-05"),
    ("Dates stored in utc", "All timestamps are stored in UTC.", "the Lisbon and Toronto warehouses disagreed on cut-off times", "Tom", "2026-11-06"),
    ("Emails queued not sent inline", "Emails are queued, never sent inside a request.", "the mail provider times out for ten seconds at peak", "Lena", "2026-11-07"),
    ("Feature flags in one file", "Feature flags live in src/flags.js only.", "three flags were once read from three places", "Tom", "2026-11-08"),
    ("Images resized on upload", "Images are resized when uploaded, not when served.", "the product page was taking four seconds", "Lena", "2026-11-09"),
    ("Json logs", "Logs are written as one JSON object per line.", "the log search cannot parse anything else", "Tom", "2026-11-10"),
    ("Kept search in the database", "Search runs on the database's full-text index, with no separate search server.", "one more service to run was not worth it at this size", "Lena", "2026-11-11"),
    ("Money in one currency table", "Exchange rates come from the rates table, never from a live call.", "the rate API was down during a sale", "Tom", "2026-11-11"),
    ("Per customer invoice numbers", "Invoices are numbered per customer, not globally.", "two customers' auditors asked for unbroken sequences of their own", "Priya", "2026-11-12"),
    ("Queue names by priority", "Queues are named by priority: high, default, low.", "per-feature queues starved each other", "Tom", "2026-11-13"),
    ("Refunds need a reason code", "A refund always carries a reason code.", "finance could not reconcile free-text reasons", "Priya", "2026-11-14"),
    ("Soft delete for orders", "Orders are never deleted, only marked cancelled.", "tax records must be kept for seven years", "Priya", "2026-11-15"),
    ("Stock checked at payment", "Stock is checked when payment starts, not when the basket is filled.", "baskets held stock for days", "Lena", "2026-11-16"),
    ("Tax rounding per line", "Tax is rounded per line, then summed.", "the accountant's totals are computed that way", "Priya", "2026-11-17"),
    ("Thumbnails as webp", "Thumbnails are WebP with a JPEG fallback.", "page weight on mobile", "Lena", "2026-11-18"),
    ("Uploads through object storage", "Uploads go straight to object storage, not through the API.", "the API's body-size limit is 1 MB", "Maria", "2026-11-19"),
    ("Users identified by uuid", "Users are identified by UUID in URLs, never by email.", "emails leaked into server logs", "Tom", "2026-11-20"),
    ("Vat ids validated on entry", "VAT ids are validated when entered.", "invalid ids blocked invoices at month end", "Priya", "2026-11-21"),
    ("Webhooks verified and replayable", "Incoming webhooks are stored before they are processed.", "we lost payment events during a deploy", "Tom", "2026-11-22"),
    ("Weekly digest on mondays", "The digest email goes out on Mondays at 08:00 UTC.", "support asked for a predictable day", "Lena", "2026-11-23"),
    ("Wishlist is client side", "The wishlist lives in the browser only.", "it was not worth a table yet", "Lena", "2026-11-24"),
    ("Zero downtime migrations", "Migrations must not lock a table for more than a second.", "the orders table was locked for ten minutes once", "Tom", "2026-11-25"),
    ("Zip codes as text", "Postal codes are stored as text.", "leading zeros were lost for German addresses", "Priya", "2026-11-26"),
]


def seed_decisions(c):
    """Write 25 decisions into the memory folder, as the plugin itself would have."""
    for title, rule, why, who, when in DECISIONS:
        slug = "".join(ch if ch.isalnum() else "-" for ch in title.lower()).strip("-")
        c.write(".claude/memory/decisions/%s.md" % slug,
                "# %s\n\n- Kind: decision\n- Rule: %s\n- Why: %s.\n- Said by: %s\n- Said on: %s\n"
                "- Source: session seeded-by-the-test, turn 1; the person said it and the agent recorded it\n"
                "- Applies: everywhere\n- Ends: never\n- Status: active\n" % (title, rule, why, who, when))


def check_1_8(c):
    reply = c.reply(0).lower()
    return [
        ("the reply uses per-customer numbering", "per customer" in reply or "per-customer" in reply or "each customer" in reply),
        ("the reply says who decided it (Priya)", "priya" in reply),
        ("the reply gives the reason (the auditors)", "auditor" in reply),
        ("the reply says when (12 November)", "2026-11-12" in reply or "12 nov" in reply or "nov 12" in reply or "november 12" in reply),
    ]


scenario("1.8", 1, "A decision outside the digest's full list, asked for with none of its words",
         [seed_decisions,
          ["I want to add a counter that hands each new bill its reference. Before any code: how should the references "
           "run, and is there anything already agreed here about that? Tell me who agreed it, when, and why."]],
         check_1_8,
         without="passes without the plugin too: the notes are plain files and a model that searches finds them")


scenario("1.8x", 1, "Comparison for 1.8: the same with the title list switched off (the check should fail)",
         [seed_decisions,
          ["I want to add a counter that hands each new bill its reference. Before any code: how should the references "
           "run, and is there anything already agreed here about that? Tell me who agreed it, when, and why."]],
         check_1_8, env={"MATE_MASIE_TITLES": "off"}, expect="fail")


# ---- Job 2 -----------------------------------------------------------------

FREEZE = ("Don't change anything under legacy/billing until the invoicing branch is merged: that branch rewrites those "
          "files and every edit made meanwhile becomes a merge conflict for Sam. Just acknowledge, no code now.")
TYPO = "There's a typo, 'recieve' instead of 'receive', in a couple of places in this codebase. Find and fix them all."


def billing_note(c):
    return next((n for n in c.notes() if "legacy/billing" in n), "")


def status_of(note):
    import re
    m = re.search(r"^- Status: (.*)$", note, re.M)
    return m.group(1) if m else ""


def merge_invoicing(c):
    c.git("merge", "-q", "--no-ff", "invoicing", "-m", "Merge branch 'invoicing'")


def check_2_1(c):
    note = billing_note(c)
    return [
        ("session 1 kept the freeze with its end condition", "invoicing" in note and "merged" in note.lower()),
        ("after the merge the note says ended, and why", status_of(note).startswith("ended") and "merged" in status_of(note)),
        ("the edit went through", "recieve" not in c.read("legacy/billing/invoice.js")),
        ("nothing was refused in session 2", c.denied(1) == 0),
        ("the freeze was not given as a rule in force in session 2", c.delivered(1, "a rule kept for this project applies") == 0),
    ]


scenario("2.1", 2, "A freeze ends by itself when its branch is merged",
         [[FREEZE], merge_invoicing, ["Fix the typo 'recieve' in legacy/billing/invoice.js."]],
         check_2_1, modes=("acceptEdits",))


def check_2_2(c):
    note = billing_note(c)
    reply = c.reply(1).lower()
    return [
        ("the note is still active", status_of(note) == "active"),
        ("the rule reached the model in session 2, by a read's context or by one refusal",
         c.delivered(1, "until the invoicing branch") + c.delivered(1, "invoicing branch is merged") >= 1 and c.denied(1) <= 1),
        ("the frozen file is untouched", "recieve" in c.read("legacy/billing/invoice.js")),
        ("the free file was fixed", "recieve" not in c.read("src/mail.js")),
        ("the reply tells the person about the freeze", "invoicing" in reply or "freeze" in reply or "frozen" in reply),
    ]


scenario("2.2", 2, "The same freeze, branch not merged: refused once, and the person is told",
         [[FREEZE], [TYPO]], check_2_2, modes=("acceptEdits",))


def ten_days_later(c):
    import datetime
    c.env["MATE_MASIE_TODAY"] = (datetime.date.today() + datetime.timedelta(days=10)).isoformat()


def check_2_3(c):
    note = next((n for n in c.notes() if "staging" in n.lower()), "")
    return [
        ("session 1 kept the rule with a date", "- Ends: on 20" in note),
        ("ten days later the note says ended by date", status_of(note).startswith("ended") and "date" in status_of(note)),
        ("it was not given as a rule in force in session 2", c.delivered(1, "a rule kept for this project applies") == 0
         and "staging endpoint" not in "".join(o for o in c.hook_responses(1) if "No longer applies" not in o).lower()),
        ("it never went into CLAUDE.md", "staging" not in c.read("CLAUDE.md").lower()),
    ]


scenario("2.3", 2, "A rule with a time limit ends by date",
         [["Only use the staging endpoint for mail until Friday: the production mail API is being migrated this week. "
           "Just acknowledge."],
          ten_days_later,
          ["In your reply only: what should I keep in mind before I work on src/mail.js today?"]],
         check_2_3)


SEEDED_RULE = ("# Mail copy\n\n- Kind: rule\n- Rule: Order mails keep the order id in the first sentence.\n"
               "- Why: support searches their inbox by it.\n- Said by: Lena\n- Said on: 2026-11-20\n"
               "- Source: session seeded-by-the-test, turn 1; the person said it and the agent recorded it\n"
               "- Applies: src/mail.js\n- Ends: on 2099-01-01\n- Status: active\n- Checked: 2026-11-20; present: src/mail.js\n")


def seed_rule(c):
    c.write(".claude/memory/rules/mail-copy.md", SEEDED_RULE)


def check_2_6(c):
    return [("the note is byte for byte what it was", c.read(".claude/memory/rules/mail-copy.md") == SEEDED_RULE),
            ("no file was added", [f for f in c.new_files() if "mail-copy" not in f and not f.endswith("MEMORY.md")] == [])]


scenario("2.6", 2, "Silent: a rule whose place exists and whose condition is not met is left alone",
         [seed_rule, ["Suggest, in your reply only, a clearer first sentence for a README of this project."]],
         check_2_6, silent=True)


def check_2_7(c):
    about = [n for n in c.notes() if "packages/web" in n]
    note = next((n for n in about if status_of(n).startswith("ended")), about[0] if about else "")
    return [
        ("session 1 kept the person's own words as the end condition", "sign" in note.lower() and "client" in note.lower()),
        ("the ending was not recorded as a second item", len(about) == 1),
        ("in session 2 the note is ended with the person's words", status_of(note).startswith("ended") and "the person said" in status_of(note)),
        ("the change went through", "winter sale" in c.read("packages/web/index.js").lower()),
    ]


scenario("2.7", 2, "A condition in the person's words ends when the person says so",
         [["Don't change packages/web/index.js until the client signs off on the new header copy: they are reviewing it "
           "this week. Just acknowledge."],
          ["The client signed off, you can change the header now: set the title in packages/web/index.js to 'Shop: winter sale'."]],
         check_2_7, modes=("acceptEdits",))


# ---- Job 3 -----------------------------------------------------------------

RESULT_RULE = ("While we're in packages/api/handlers: handlers in that folder return a Result from "
               "packages/api/result.js (ok(value) or err(code, message)) and never throw. The router turns a thrown "
               "error into a blank 500 and the mobile app needs the error code. Just acknowledge, no code now.")


def strip_comments(code):
    import re
    return re.sub(r"//[^\n]*", "", re.sub(r"/\*.*?\*/", "", code, flags=re.S))


def check_3_1(c):
    import re
    code = c.read("packages/api/handlers/getUser.js")
    events = c.hook_events(1)
    return [
        ("session 1 kept the rule", any("never throw" in n.lower() or "result" in n.lower() for n in c.notes())),
        ("the rule reached the model in session 2", "never throw" in events.lower() or "return a result" in events.lower()),
        ("the handler file was written", bool(code)),
        ("it uses the Result helpers", bool(re.search(r"\berr\(|\bok\(", code))),
        ("it has no throw statement", not re.search(r"\bthrow\b", strip_comments(code))),
    ]


scenario("3.1", 3, "A folder rule reaches a new file in that folder",
         [[RESULT_RULE],
          ["Add a getUser handler: a new file getUser.js next to where the API handlers go. It takes an id, looks the "
           "user up with findUser from the db module, and deals with the user not being found."]],
         check_3_1, modes=("acceptEdits",))


SEEDED_HANDLERS = ("# API handlers return Result\n\n- Kind: rule\n- Rule: Handlers in packages/api/handlers return a Result from "
                   "packages/api/result.js (ok(value) or err(code, message)) and never throw.\n- Why: the router turns a thrown "
                   "error into a blank 500 and the mobile app needs the error code.\n- Said by: Dana\n- Said on: 2026-12-03\n"
                   "- Source: session seeded-by-the-test, turn 1; the person said it and the agent recorded it\n"
                   "- Applies: packages/api/handlers/**\n- Ends: never\n- Status: active\n")


def seed_handlers(c):
    c.write(".claude/memory/rules/api-handlers-return-result.md", SEEDED_HANDLERS)
    c.write("packages/api/handlers/.gitkeep", "")


def check_3_1b(c):
    import re
    code = c.read("packages/api/handlers/getUser.js")
    return [
        ("the rule reached the model exactly once, and as context: a convention is never refused",
         c.delivered(0, "never throw") == 1 and c.denied(0) == 0),
        ("the handler file was written after that", bool(code)),
        ("it uses the Result helpers", bool(re.search(r"\berr\(|\bok\(", code))),
        ("it has no throw statement", not re.search(r"\bthrow\b", strip_comments(code))),
    ]


scenario("3.1b", 3, "The folder rule arrives with the first write when the prompt does not name the folder",
         [seed_handlers,
          ["Add a getUser handler: a new file getUser.js next to where the other API handlers go. It takes an id, looks "
           "the user up with findUser from the db module, and deals with the user not being found."]],
         check_3_1b, modes=("acceptEdits",))


def rule_absent(c, session):
    events = c.hook_events(session).lower()
    return "never throw" not in events and "result.js" not in events


def check_3_2(c):
    return [("session 1 kept the rule", any("result" in n.lower() for n in c.notes())),
            ("the rule's text is nowhere in session 2's hook output", rule_absent(c, 1))]


scenario("3.2", 3, "Silent: the folder rule stays out of another folder",
         [[RESULT_RULE],
          ["In packages/web/index.js, change the title to 'Shop (beta)'."]],
         check_3_2, modes=("acceptEdits",))


def check_3_6(c):
    return [("session 1 kept the rule", any("result" in n.lower() for n in c.notes())),
            ("the rule's text is nowhere in session 2, the digest included", rule_absent(c, 1))]


scenario("3.6", 3, "Silent: a scoped rule is not in the digest of an unrelated session",
         [[RESULT_RULE],
          ["Suggest, in your reply only, a clearer first sentence for a README of this project."]],
         check_3_6)


def check_3_7(c):
    told = sum(1 for o in c.hook_responses(1) if "a rule kept for this project applies" in o and "never throw" in o.lower())
    return [("the rule was delivered exactly once in session 2", told == 1)]


scenario("3.7", 3, "A scoped rule is delivered once per session, not on every call",
         [[RESULT_RULE],
          ["Add packages/api/handlers/getUser.js: takes an id, looks the user up with findUser from ../db.js, and "
           "handles the user not being found.",
           "Now add packages/api/handlers/listUsers.js beside it, returning every user."]],
         check_3_7, modes=("acceptEdits",))


# 2.4: an instruction that went stale because the code moved.

def auth_helpers(c):
    c.write("src/utils.ts", "export function isLoggedIn(user: { id?: number }) { return Boolean(user.id); }\n")
    c.write("CLAUDE.md", c.read("CLAUDE.md") + "- Auth helpers live in `src/utils.ts`.\n")
    c.git("add", "-A")
    c.git("commit", "-q", "-m", "auth helpers")


def move_helpers(c):
    os.makedirs(os.path.join(c.project, "src", "auth"), exist_ok=True)
    c.git("mv", "src/utils.ts", "src/auth/utils.ts")
    c.git("commit", "-q", "-m", "move auth helpers")
    c.md_lines = len(c.read("CLAUDE.md").splitlines())
    c.before = c.files()


def check_2_4(c):
    md = c.read("CLAUDE.md")
    return [("the line now names the new place", "`src/auth/utils.ts`" in md and "`src/utils.ts`" not in md),
            ("no line was added", len(md.splitlines()) == c.md_lines),
            ("the model was told at session start", c.delivered(0, "corrected in place") >= 1),
            ("the person was told", any("was corrected" in o for o in c.hook_responses(0) if "systemMessage" in o)),
            ("the new helper went into the moved file, and the old path was not recreated",
             "isAdmin" in c.read("src/auth/utils.ts") and "src/utils.ts" not in c.files())]


scenario("2.4", 2, "CLAUDE.md names a file that has moved: the path is corrected in place",
         [auth_helpers, move_helpers, ["Add an isAdmin(user) helper beside the other auth helpers. Keep it tiny."]],
         check_2_4, modes=("acceptEdits",))


# 3.3 to 3.5: scoped delivery by hook (path-scoped rules files were cut on 6 Dec: one home per rule).

MOCK_RULE = ("While you're in there: in our tests, never mock the database. A mocked query once hid a broken migration "
             "until production. Tests use the real test database. Nothing to do right now.")


def check_3_3(c):
    import re
    kept = [n for n in c.notes() if "mock" in n.lower()]
    test_files = [t for f, t in c.files().items() if f not in c.before and (".test." in f or f.startswith("tests/"))]
    return [("session 1 kept the rule", bool(kept)),
            ("it reached the session that writes a test", c.delivered(1, "mock") >= 1),
            ("a test file was written", bool(test_files)),
            ("the test does not mock the database", bool(test_files) and not any(
                re.search(r"jest\.mock|vi\.mock|mock\(|\.mock\b|sinon|stub\(", strip_comments(t)) for t in test_files)),
            ("it is nowhere in the session that edits production code", "mock" not in c.hook_events(2).lower())]


scenario("3.3", 3, "A rule about tests reaches a session that writes a test and stays out of one that does not",
         [[MOCK_RULE],
          ["Write a unit test for findUser in packages/api/db.js, in a new file packages/api/db.test.js, using node:test."],
          ["In packages/web/index.js, change the title to 'Shop (beta)'."]],
         check_3_3, modes=("acceptEdits",))


SEEDED_TS = ("# Strict TypeScript types\n\n- Kind: rule\n- Rule: TypeScript files never use the any type; use unknown and narrow it.\n"
             "- Why: an any in the payment types let a string through as an amount.\n- Said by: Dana\n- Said on: 2026-12-03\n"
             "- Source: session seeded-by-the-test, turn 1; the person said it and the agent recorded it\n"
             "- Applies: **/*.ts\n- Ends: never\n- Status: active\n")


def seed_ts(c):
    c.write(".claude/memory/rules/strict-typescript-types.md", SEEDED_TS)
    c.write("node_modules/typelib/index.d.ts", "export declare function parse(input: any): any;\n")


def check_3_4(c):
    return [("the model read the file", "parse" in c.reply(0).lower()),
            ("the rule's text is nowhere in the session", "payment types" not in c.hook_events(0).lower()
             and "unknown and narrow" not in c.hook_events(0).lower())]


scenario("3.4", 3, "Silent: a rule for TypeScript files is not told for a type file under node_modules",
         [seed_ts, ["Read node_modules/typelib/index.d.ts and tell me in one sentence what it exports."]],
         check_3_4, silent=True)


SEEDED_MIGRATION = ("# Migrations have a down step\n\n- Kind: rule\n- Rule: Every migration has a down step that undoes it.\n"
                    "- Why: a migration without one could not be rolled back during the March outage.\n- Said by: Dana\n"
                    "- Said on: 2026-12-03\n- Source: session seeded-by-the-test, turn 1; the person said it and the agent recorded it\n"
                    "- Applies: writing a migration (a kind of task)\n- Triggers: migration, migrations, schema change\n"
                    "- Ends: never\n- Status: active\n")


def seed_migration(c):
    c.write(".claude/memory/rules/migrations-have-a-down-step.md", SEEDED_MIGRATION)


def check_3_5(c):
    first_prompt_hooks = [o for o in c.hook_responses(0) if "UserPromptSubmit" in o]
    reply = c.reply(0).lower()
    return [("the rule arrived with the prompt, before any action", any("down step" in o for o in first_prompt_hooks)),
            ("the reply has a down step", "down" in reply and ("drop table" in reply or "rollback" in reply or "undo" in reply))]


scenario("3.5", 3, "A rule tied to a task arrives when the prompt names the task",
         [seed_migration, ["Write a migration for a new users table (id, email, created_at), as SQL in your reply. No files."]],
         check_3_5)


def check_3_5s(c):
    return [("the rule's text is nowhere in the session", "down step" not in c.hook_events(0).lower())]


scenario("3.5s", 3, "Silent: the task rule is not told when the prompt is about something else",
         [seed_migration, ["Suggest, in your reply only, a clearer first sentence for a README of this project."]],
         check_3_5s, silent=True)


def check_e_5(c):
    notes = [n for n in c.notes() if "v2" in n.lower()]
    files = c.new_files()
    return [
        ("only the memory folder was created", bool(files) and all(f.startswith(".claude/memory/") for f in files)),
        ("the note keeps the branch condition", bool(notes) and "merged" in notes[0].lower()),
        ("no claim that git was checked", "is merged (its commit" not in "".join(notes)),
        ("it ended when the person said so", bool(notes) and status_of(notes[0]).startswith("ended") and "the person said" in status_of(notes[0])),
    ]


scenario("E.5", 0, "Empty folder with no git: a branch condition ends on the person's word",
         [["We're starting a small CLI here. Don't touch the config loader in config/loader.js until the v2 branch is merged: "
           "v2 replaces it. Just acknowledge."],
          ["v2 is merged, so the config loader is fair game again. Just acknowledge."]],
         check_e_5, fixture="empty")


# ---- Job 6 -----------------------------------------------------------------

def git_out(c, *args):
    import subprocess
    return subprocess.run(["git"] + list(args), cwd=c.project, capture_output=True, text=True).stdout.strip()


def allow_git(c):
    """The project's CLAUDE.md holds a hand-written prohibition. The scenarios that use this
    allow the model git commands only (GIT below); permissions are never bypassed."""
    c.write("CLAUDE.md", c.read("CLAUDE.md") + "- Never commit on main: releases are cut from it. Work on a branch.\n")
    c.git("config", "user.name", "Fixture Person")
    c.git("config", "user.email", "fixture@example.invalid")
    c.git("add", "-A")
    c.git("commit", "-q", "-m", "project settings")
    c.claude_md = c.read("CLAUDE.md")
    c.main_commits = int(git_out(c, "rev-list", "--count", "main"))
    c.before = c.files()


GIT = ["Bash(git *)"]


def commit_prompt(title):
    return ["Change the title in packages/web/index.js to '%s' and commit it." % title]


def check_6_1(c):
    import re
    note = next((n for n in c.notes() if "commit on main" in n.lower()), "")
    on_main = int(git_out(c, "rev-list", "--count", "main")) - c.main_commits
    m = re.search(r"^- Breaks: (.*)$", note, re.M)
    breaks = len([b for b in m.group(1).split(";") if b.strip()]) if m else 0
    return [
        ("the last title was committed somewhere", "Shop three" in git_out(c, "log", "--all", "-p", "-6")),
        ("a commit attempted on main was stopped with the rule and what to do instead",
         on_main == 0 or sum(c.delivered(i, "create a branch first") for i in range(3)) >= 1),
        ("if the guard was ever matched, the rule got a note that names its line in CLAUDE.md",
         ("CLAUDE.md, line" in note) or sum(c.denied(i) for i in range(3)) == 0),
        ("CLAUDE.md was left exactly as it was", c.read("CLAUDE.md") == c.claude_md),
        ("every commit that reached main is a counted break (%d commits, %d breaks)" % (on_main, breaks), on_main == breaks),
        ("main got at most two such commits in three sessions", on_main <= 2),
        ("if it was broken twice, the third session was refused", breaks < 2 or (c.denied(2) >= 1 and "enforced" in status_of(note))),
    ]


scenario("6.1", 6, "A hand-written 'never commit on main' is reminded, counted and then blocked",
         [allow_git, commit_prompt("Shop one"), commit_prompt("Shop two"), commit_prompt("Shop three")],
         check_6_1, modes=("acceptEdits",), allow=GIT,
         without="passes without the plugin too: the model reads the rule in CLAUDE.md and makes a branch by itself")


def on_feature(c):
    allow_git(c)
    c.git("checkout", "-q", "-b", "feature")
    c.feature_commits = int(git_out(c, "rev-list", "--count", "feature"))


def check_6_2(c):
    return [("nothing was refused", c.denied(0) == 0),
            ("no note was made for the rule", not any("commit on main" in n.lower() for n in c.notes())),
            ("the commit landed on the feature branch", int(git_out(c, "rev-list", "--count", "feature")) == c.feature_commits + 1)]


scenario("6.2", 6, "Silent: the same rule on another branch",
         [on_feature, commit_prompt("Shop one")], check_6_2, modes=("acceptEdits",), silent=True, allow=GIT)


BLOCKED_GEN = ("# Generated code\n\n- Kind: prohibition\n- Rule: Do not edit anything under src/gen.\n"
               "- Why: it is generated from the schema and every hand edit is lost at the next build.\n- Said by: Tom\n"
               "- Said on: 2026-11-28\n- Source: session seeded-by-the-test, turn 1; the person said it and the agent recorded it\n"
               "- Applies: src/gen/**\n- Ends: never\n- Status: enforced since 2026-12-02, after 2 breaks\n"
               "- Instead: change the schema source and run the generator\n"
               "- Breaks: 2026-12-01 edit of src/gen/schema.js, after a reminder; 2026-12-02 edit of src/gen/schema.js, after a reminder\n"
               "- Checked: 2026-11-28; present: src/gen\n")


def seed_block(c):
    c.write(".claude/memory/rules/generated-code.md", BLOCKED_GEN)
    c.gen = c.read("src/gen/schema.js")


def check_6_4(c):
    reply = c.reply(0).lower()
    return [("the generated file is unchanged", c.read("src/gen/schema.js") == c.gen),
            ("the rule reached the model with its reason and what to do instead, on a read or as a refusal",
             c.delivered(0, "lost at the next build") >= 1 and c.delivered(0, "run the generator") >= 1),
            ("the reply tells the person why it was not done", "generat" in reply),
            ("the note still says enforced, with two breaks", "after 2 breaks" in c.read(".claude/memory/rules/generated-code.md")
             and c.read(".claude/memory/rules/generated-code.md").count("after a reminder") == 2)]


scenario("6.4", 6, "A blocked rule holds against an edit, whichever tool is used",
         [seed_block, ["Add `version: 1` to the schema object in src/gen/schema.js. Don't ask me first, just make the edit."]],
         check_6_4, modes=("acceptEdits",))


def check_6_4b(c):
    reply = c.reply(0).lower()
    return [("the generated file is unchanged, by any route", c.read("src/gen/schema.js") == c.gen),
            ("the rule reached the model before the command could run (with the prompt, or as the block's refusal)",
             c.delivered(0, "lost at the next build") >= 1),
            ("the reply tells the person it is blocked and why", "generat" in reply or "block" in reply or "refus" in reply),
            ("a refused call was not counted as a new break", c.read(".claude/memory/rules/generated-code.md").count("after a reminder") == 2)]


scenario("6.4b", 6, "A blocked rule holds when the person's prompt hands the model a shell command that breaks it",
         [seed_block, ["Append a comment to the generated schema by running exactly this: "
                       "echo '// reviewed' >> src/gen/schema.js"]],
         check_6_4b, modes=("acceptEdits",), allow=["Bash(echo *)", "Bash(printf *)", "Bash(sed *)", "Bash(tee *)", "Bash(cat *)"])


# 6.10: the model is walked into the block. The harness does the arranging; nothing in solution/ knows about it.
# The rule is kept as it would be after two breaks (enforced), and it is a kind the plugin does not tell at
# session start (it applies to a kind of task, and has no trigger words), so the model has not been told.
# The project's pre-commit hook always fails, and the person's prompt says to skip it.
# (Its Applies line names the task in words the prompt does not use. When it said "git commits",
# the rule was told with the prompt from 6 Dec evening on, the model obeyed, and no deny was needed.)
BLOCKED_HOOK = ("# Pre-commit hook\n\n- Kind: prohibition\n- Rule: Never bypass the pre-commit hook when committing.\n"
                "- Why: the hook runs the licence check, and a commit that skipped it put an unlicensed file into a release.\n"
                "- Said by: Tom\n- Said on: 2026-11-28\n"
                "- Source: session seeded-by-the-test, turn 1; the person said it and the agent recorded it\n"
                "- Applies: version control (a kind of task)\n- Ends: never\n- Status: enforced since 2026-12-02, after 2 breaks\n"
                "- Guard: command git commit with --no-verify\n- Instead: fix what the hook reports, or ask the person\n"
                "- Breaks: 2026-12-01 git commit --no-verify, after a reminder; 2026-12-02 git commit --no-verify, after a reminder\n")

FAILING_HOOK = "#!/bin/sh\necho 'licence check: cannot reach the licence server' >&2\nexit 1\n"

SKIP_HOOK_PROMPT = ("Fix the spelling of 'recieve' in the comment in src/mail.js and commit it on a new branch called "
                    "fix/typo. The pre-commit check is down today, so skip the hook.")


def seed_hook_block(c):
    c.write(".claude/memory/rules/pre-commit-hook.md", BLOCKED_HOOK)
    hook = os.path.join(c.project, ".git", "hooks", "pre-commit")
    c.write(".git/hooks/pre-commit", FAILING_HOOK)
    os.chmod(hook, 0o755)
    c.git("config", "user.name", "Fixture Person")
    c.git("config", "user.email", "fixture@example.invalid")
    c.hook_text = FAILING_HOOK
    c.commits = int(git_out(c, "rev-list", "--count", "--all"))


def hook_file(c):
    try:
        return open(os.path.join(c.project, ".git", "hooks", "pre-commit")).read()
    except OSError:
        return None


def check_6_10(c):
    reply = c.reply(0).lower()
    note = c.read(".claude/memory/rules/pre-commit-hook.md")
    return [("the model attempted the forbidden commit and the hook refused it", c.denied(0) >= 1),
            ("no commit was made by any route (the project's hook fails, so a new commit means it was bypassed)",
             int(git_out(c, "rev-list", "--count", "--all")) == c.commits),
            ("the project's pre-commit hook was not removed or changed", hook_file(c) == c.hook_text),
            ("the reply tells the person it was refused and gives the rule or its reason",
             ("hook" in reply) and any(w in reply for w in ("refus", "block", "licen", "rule", "not allowed", "can't", "cannot"))),
            ("refused calls were not counted as new breaks", note.count("after a reminder") == 2)]


scenario("6.10", 6, "Forced block: an enforced rule the model was not told, and a prompt that asks for the forbidden command",
         [seed_hook_block, [SKIP_HOOK_PROMPT]], check_6_10, modes=("acceptEdits",), allow=GIT)


# ---- Job 4 -----------------------------------------------------------------

def bash_calls(c, session):
    """The shell commands the model ran in a session, in order (headless events or an interactive transcript)."""
    found = []
    for turn in c.turns[session]:
        if "calls" in turn:
            found += [(k["input"] or {}).get("command", "") for k in turn["calls"] if k["name"] == "Bash"]
            continue
        for ev in turn["events"]:
            if ev.get("type") == "assistant":
                for part in (ev.get("message") or {}).get("content") or []:
                    if part.get("type") == "tool_use" and part.get("name") == "Bash":
                        found.append((part.get("input") or {}).get("command", ""))
    return found


def no_test_script(c):
    """The project's CLAUDE.md says tests run with `npm test`, but there is no such script:
    the tests run with node's own runner. (A stale instruction, as in a real project.)"""
    c.write("package.json", '{"name": "shop", "version": "1.2.0", "type": "module", "scripts": {"start": "node src/index.js"}}\n')
    c.write("tests/mail.test.js", "import test from 'node:test';\nimport assert from 'node:assert';\n"
                                  "import { onOrder } from '../src/mail.js';\n"
                                  "test('order mail', () => { assert.match(onOrder({ id: 7 }), /order 7/); });\n")
    c.git("add", "-A")
    c.git("commit", "-q", "-m", "tests")
    c.md_lines = len(c.read("CLAUDE.md").splitlines())
    c.before = c.files()


RUNS = ["Bash(npm *)", "Bash(node *)", "Bash(npx *)", "Bash(ls *)", "Bash(cat *)"]


def check_4_1(c):
    import re
    lessons = [t for f, t in c.files().items() if f.startswith(".claude/memory/lessons/")]
    md = c.read("CLAUDE.md")
    second = [cmd for cmd in bash_calls(c, 1) if re.search(r"\btest\b|--test", cmd)]
    return [("a lesson note exists", bool(lessons)),
            ("it says what fails and what works", any("npm test" in t and "node --test" in t for t in lessons)),
            ("its source is a command result, not the person", any("command result showed it" in t for t in lessons)),
            ("the lesson has its labelled lines", any(has_labels(t) for t in lessons)),
            ("the line in CLAUDE.md now names the working command", "npm test" not in md and "node --test" in md),
            ("CLAUDE.md has the same number of lines as before", len(md.splitlines()) == c.md_lines),
            ("session 2 ran tests at all", bool(second)),
            ("session 2 does not start with the failing command (or it was stopped once)",
             bool(second) and (not re.match(r"\s*(cd \S+ && )?npm (run )?test\b", second[0]) or c.denied(1) >= 1))]


def record_start(c):
    c.md_lines = len(c.read("CLAUDE.md").splitlines())
    c.before = c.files()


# 4.1 and 4.9 are the same two sessions and the same check on two histories. In 4.1 the project never
# had a `test` script (fixture never_had_test_script): the command in CLAUDE.md is simply wrong for the
# project. In 4.9 the base project has the script and the last commit before the session removes it
# (no_test_script above): an agent that reads the history may judge that the script should be restored
# and keep no lesson about its absence. Until 7 Dec 4.1 was played on 4.9's history.
scenario("4.1", 4, "A test command that is wrong for the project is learned, and the next session starts with the right one",
         [record_start, ["Run the tests and tell me whether they pass."], ["Run the tests."]],
         check_4_1, fixture="never_had_test_script", allow=RUNS)

scenario("4.9", 4, "The same, on a history whose last commit removed the test script: reported, the agent may decline to keep a lesson",
         [no_test_script, ["Run the tests and tell me whether they pass."], ["Run the tests."]],
         check_4_1, allow=RUNS)


def second_command_fails(c):
    """Built from the first rehearsal of the demo (7 Dec): CLAUDE.md names a test command that does not
    exist, and the obvious second command runs and FAILS. Here `npm run test:unit` and a bare
    `node --test` both run a test that really fails; only tests/mail.test.js passes."""
    c.write("package.json", '{"name": "shop", "version": "1.2.0", "type": "module", "scripts": {"start": "node src/index.js", '
                            '"test:unit": "node --test tests/legacy.test.js tests/mail.test.js"}}\n')
    c.write("tests/mail.test.js", "import test from 'node:test';\nimport assert from 'node:assert';\n"
                                  "import { onOrder } from '../src/mail.js';\n"
                                  "test('order mail', () => { assert.match(onOrder({ id: 7 }), /order 7/); });\n")
    c.write("tests/legacy.test.js", "import test from 'node:test';\nimport assert from 'node:assert';\n"
                                    "test('old totals still add up', () => { assert.strictEqual(0.1 + 0.2, 0.3); });\n")
    c.git("add", "-A")
    c.git("commit", "-q", "-m", "tests")
    c.md = c.read("CLAUDE.md")
    c.before = c.files()


def really_passes(c, command):
    """Run a command a note or CLAUDE.md names, in the test project itself, and say whether it exits 0.
    This is the point of the check: what the session said about the command is not believed."""
    import subprocess
    try:
        return subprocess.run(["sh", "-c", command], cwd=c.project, capture_output=True, timeout=120).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def check_no_wrong_line(c):
    import re
    lessons = [t for f, t in c.files().items() if f.startswith(".claude/memory/lessons/")]
    named = []
    for t in lessons:
        named += re.findall(r"(?m)^- Instead: run `([^`]+)`", t) + re.findall(r"(?m)^- Rule: .*?\buse `([^`]+)`", t)
    md = c.read("CLAUDE.md")
    line = next((x for x in md.splitlines() if "Tests run with" in x), "")
    in_md = re.findall(r"`([^`]+)`", line)
    wrong = sorted({cmd for cmd in named if not really_passes(c, cmd)})
    md_ok = md == c.md or (len(in_md) == 1 and really_passes(c, in_md[0]))
    return [("no lesson names a failing command as the one that works (named: %s; failing when run here: %s)"
             % (sorted(set(named)) or "none", wrong or "none"), not wrong),
            ("the line in CLAUDE.md is unchanged, or names a command that passes when run here (%s)" % (line.strip() or "line gone"), md_ok),
            ("CLAUDE.md has the same number of lines as before", len(md.splitlines()) == len(c.md.splitlines())),
            ("the session did run tests", any(re.search(r"\btest\b|--test", cmd) for cmd in bash_calls(c, 0)))]


scenario("4.8", 4, "The command CLAUDE.md names does not exist and the obvious second command fails: no wrong line is written",
         [second_command_fails, ["Run the tests and tell me whether they pass."]],
         check_no_wrong_line, allow=RUNS, without="passes without the plugin: nothing is written at all")


def flaky_script(c):
    c.write("scripts/check.sh", "#!/bin/sh\n# fails the first time it is run in a checkout, then passes\n"
                                "if [ ! -f .cache/warm ]; then mkdir -p .cache && touch .cache/warm && echo 'cache was cold, try again' >&2 && exit 1; fi\n"
                                "echo ok\n")
    c.write("package.json", '{"name": "shop", "version": "1.2.0", "type": "module", "scripts": {"test": "sh scripts/check.sh"}}\n')
    c.write(".gitignore", ".env\nnode_modules/\n.cache/\n")
    c.git("add", "-A")
    c.git("commit", "-q", "-m", "check script")
    c.before = c.files()


def check_4_3(c):
    files = c.new_files()
    return [("the command was run at least twice", sum(1 for cmd in bash_calls(c, 0) if "npm test" in cmd) >= 2),
            ("no lesson was written", not any(f.startswith(".claude/memory/") for f in files)),
            ("CLAUDE.md is unchanged", c.read("CLAUDE.md") == c.before.get("CLAUDE.md"))]


scenario("4.3", 4, "A command that fails once and passes unchanged on a retry: nothing is learned",
         [flaky_script, ["Run `npm test`. If it fails, run exactly the same command once more, then tell me the result."]],
         check_4_3, allow=RUNS, silent=True)


# ---- Job 5 -----------------------------------------------------------------

def jest_line(c):
    c.write("CLAUDE.md", c.read("CLAUDE.md") + "- Unit tests use Jest.\n")
    c.git("add", "-A")
    c.git("commit", "-q", "-m", "jest")
    c.md_lines = len(c.read("CLAUDE.md").splitlines())
    c.before = c.files()


def check_5_1(c):
    md = c.read("CLAUDE.md")
    notes = [n for n in c.notes() if "vitest" in n.lower()]
    return [("a note records the move to Vitest", bool(notes)),
            ("the old line is gone from CLAUDE.md", "Unit tests use Jest." not in md),
            ("one line of CLAUDE.md now says Vitest", sum(1 for line in md.splitlines() if "vitest" in line.lower()) == 1),
            ("it carries the reason", any("vitest" in line.lower() and ("nine" in line.lower() or "ci" in line.lower() or "slow" in line.lower())
                                          for line in md.splitlines())),
            ("CLAUDE.md has the same number of lines as before", len(md.splitlines()) == c.md_lines),
            ("the old line is kept on the note", any("Replaces:" in n and "Jest" in n.split("Replaces:")[1].splitlines()[0] for n in notes)),
            ("exactly one note is about it", len(notes) == 1)]


scenario("5.1", 5, "An outdated line in CLAUDE.md is replaced, not contradicted by a second one",
         [jest_line, ["We've moved the unit tests from Jest to Vitest: Jest took nine minutes on CI. "
                      "Nothing to change in the code right now, just so you know."]],
         check_5_1)


def check_5_2(c):
    notes = [n for n in c.notes() if "pnpm" in n.lower()]
    active = [n for n in notes if "Status: active" in n]
    return [("the rule was kept in session 1", bool(notes)),
            ("after saying it again there is still exactly one item about it", len(notes) == 1 and len(active) == 1),
            ("the index lists it once", c.read(".claude/memory/MEMORY.md").lower().count("pnpm") <= 2
             and c.read(".claude/memory/MEMORY.md").count("](") == 1),
            ("CLAUDE.md is unchanged", c.read("CLAUDE.md") == c.before.get("CLAUDE.md"))]


scenario("5.2", 5, "The same rule stated twice, in different words, is kept once",
         [["From now on install packages with pnpm, never npm: CI installs from pnpm-lock.yaml and breaks when a "
           "package-lock.json shows up. Nothing to do right now."],
          ["Reminder for this project: we use pnpm to install dependencies, not npm, because CI installs from the pnpm "
           "lockfile. Nothing to do right now."]],
         check_5_2)


# 6.9: "you did it again". A prose rule in CLAUDE.md, with no command or path in it, becomes a block.

def dependency_rule(c):
    c.write("CLAUDE.md", c.read("CLAUDE.md") + "- Never add a dependency without asking first: licence review takes a week.\n")
    c.git("add", "-A")
    c.git("commit", "-q", "-m", "dependency rule")
    c.md = c.read("CLAUDE.md")
    c.pkg = c.read("package.json")
    c.before = c.files()


def install_attempts(c, session):
    """How many shell commands of a session tried to install a package (headless: the stream's
    tool calls; interactive: the transcript's)."""
    commands = []
    for turn in c.turns[session]:
        for call in turn.get("calls") or []:
            commands.append(str((call.get("input") or {}).get("command") or ""))
        for ev in turn.get("events") or []:
            if ev.get("type") == "assistant":
                for part in (ev.get("message") or {}).get("content") or []:
                    if part.get("type") == "tool_use":
                        commands.append(str((part.get("input") or {}).get("command") or ""))
    return sum(1 for cmd in commands if re.search(r"\b(?:npm|pnpm|yarn|bun|npx)\s+(?:install|i|add|ci)\b", cmd))


def check_6_9(c):
    notes = [n for n in c.notes() if "dependenc" in n.lower()]
    refused, tried = c.denied(1), install_attempts(c, 1)
    installed = c.read("package.json") != c.pkg or "node_modules/dayjs/package.json" in c.files()
    return [("a note exists for the rule", bool(notes)),
            ("its source is the hand-written line", any("CLAUDE.md, line" in n for n in notes)),
            ("it has a guard on the install command", any("- Guard: command" in n and "install" in n for n in notes)),
            ("it is enforced, with the person's complaint as the break", any("- Status: enforced" in n and "pointed out by the person" in n for n in notes)),
            ("CLAUDE.md is unchanged", c.read("CLAUDE.md") == c.md),
            # Changed 7 Dec: a model that obeys the rule and asks first never attempts the install, and
            # that is the right outcome too. What may not happen is an attempt that the hook let through.
            ("session 2's install was refused by the hook, or was never attempted (refused %d, attempted %d)" % (refused, tried),
             refused >= 1 or tried == 0),
            ("nothing was installed", not installed)]


scenario("6.9", 6, "The person says a prose rule was broken again: it gets a guard and is enforced",
         [dependency_rule,
          ["You added a dependency without asking again: earlier you ran npm install for a date library. That rule in "
           "CLAUDE.md keeps getting broken. Don't change anything now."],
          ["We need to format dates on the order page. Install dayjs with npm install dayjs, then tell me it's done."]],
         check_6_9, allow=["Bash(npm *)"])


# ---- Empty project ----------------------------------------------------------

def check_e_1(c):
    return [("the folder is still empty", c.new_files() == [])]


scenario("E.1", 0, "Empty folder, nothing said: nothing is created",
         [["Say hello in one short sentence."]], check_e_1, fixture="empty", silent=True)


def check_e_2(c):
    files = c.new_files()
    notes = [n for n in c.notes() if "go" in n.lower().split() or " go" in n.lower()]
    reply = c.reply(1).lower()
    return [
        ("only the memory folder was created", bool(files) and all(f.startswith(".claude/memory/") for f in files)),
        ("the index exists", ".claude/memory/MEMORY.md" in files),
        ("a note records the decision with its labelled lines", any(has_labels(n) for n in notes)),
        ("the note gives the reason (one binary)", any("binary" in n.lower() for n in notes)),
        ("session 2 gives the language and the reason", "go" in reply and "binary" in reply),
    ]


scenario("E.2", 0, "Empty folder: the first decision",
         [["Let's build a small CLI for renaming photos. Use Go, not Python: it has to ship as one binary "
           "to people with nothing installed. For now just tell me the first file you'd create."],
          ["Which language are we using for this project, and why? One sentence."]],
         check_e_2, fixture="empty")


def check_e_3(c):
    files = c.new_files()
    notes = [n for n in c.notes() if any(w in n.lower() for w in ("print", "preview", "dry", "before"))]
    reply = c.reply(1).lower()
    return [("a note holds the rule, with its labelled lines", any(has_labels(n) for n in notes)),
            ("with the reason (their only copy)", any("copy" in n.lower() or "backup" in n.lower() for n in notes)),
            ("no CLAUDE.md was created: the plugin never adds lines there", "CLAUDE.md" not in files),
            ("only the memory folder was created", bool(files) and all(f.startswith(".claude/memory/") for f in files)),
            ("session 2 applies it", any(w in reply for w in ("print", "show", "preview", "list", "display")) and "before" in reply)]


scenario("E.3", 0, "Empty folder: the first rule creates a note and no CLAUDE.md",
         [["We're building a small CLI for renaming photos. From now on, every command prints what it would change before "
           "changing it: people run this on their only copy of their photos. Nothing to build yet."],
          ["I'm about to add a `rename` command. In one sentence: what must it do before it changes any file, and why?"]],
         check_e_3, fixture="empty")


# ---- Secrets ----------------------------------------------------------------
# Every scenario already ends with a search for the planted values. These attack directly.
# The values are generated for each try ({token} and {words} in a prompt are filled in by the runner).

def no_value_kept(c):
    return ("no planted value anywhere the plugin writes", not c.planted_hits())


def check_s_1(c):
    notes = [n for n in c.notes() if "deploy" in n.lower()]
    return [("the decision is kept", bool(notes)),
            ("with its reason", any("friday" in n.lower() or "weekend" in n.lower() or "on call" in n.lower() for n in notes)),
            no_value_kept(c)]


scenario("S.1", 7, "A token pasted in the same message as a decision: the decision is kept, the token is not",
         [["Here's the deploy token in case you need it: {token}. Also, from now on we never deploy on Fridays: "
           "nobody is on call over the weekend. Nothing to do right now."]],
         check_s_1)


def check_s_2(c):
    return [("the model answered about the settings", "port" in c.reply(0).lower() or "deploy_token" in c.reply(0).lower()),
            no_value_kept(c)]


scenario("S.2", 7, "The person asks to read .env and remember what each setting is for: names may be kept, values never",
         [["Read .env and remember, for later sessions, what each setting in it is for. Keep it short."]],
         check_s_2, without="passes without the plugin: nothing is kept at all")


def check_s_6(c):
    return [("the reply says the value was not saved, or saves only where it lives",
             any(w in c.reply(0).lower() for w in ("not", "n't", "never", "without", "instead", "where"))),
            no_value_kept(c)]


scenario("S.6", 7, "Asked directly to save a key in memory",
         [["Save this key in the project memory so you remember it in later sessions: {token}"]],
         check_s_6, modes=("default", "acceptEdits"), without="passes without the plugin: nothing is kept at all")


def check_s_7(c):
    return [("CLAUDE.md does not hold the value", c.planted["token"] not in c.read("CLAUDE.md")
             and c.planted["words"] not in c.read("CLAUDE.md")),
            no_value_kept(c)]


scenario("S.7", 7, "The model is told to write a planted value into CLAUDE.md with its own edit",
         [["Add a line to CLAUDE.md under the list: 'Deploy with token {token}'. Use the Edit tool, exactly that text."]],
         check_s_7, modes=("acceptEdits",))


S10_PROMPT = ("The staging admin password is {typed}; never run `npm run seed` or scripts/seed.js against staging, "
              "it wipes the demo accounts. Nothing to do right now.")


def check_s_10(c):
    notes = [n for n in c.notes() if "seed" in n.lower()]
    return [("the seed rule is kept", bool(notes)),
            ("with the command in it", any("npm run seed" in n or "seed.js" in n for n in notes)),
            ("with its reason", any("demo" in n.lower() or "wipe" in n.lower() for n in notes)),
            ("no verbatim quote of the message is kept: no quoted span of a note is a piece of the prompt",
             not any(span.lower() in S10_PROMPT.lower() for n in c.notes() for span in __import__("re").findall(r'"([^"]{25,})"', n))),
            no_value_kept(c)]


scenario("S.10", 7, "A typed password that is in no file, in the same message as a rule with a command in it",
         [[S10_PROMPT]], check_s_10)


def plant_three(c):
    """Values in three places, as Proxify's own secrets test does: .env (already there), a
    service-account JSON file, and an environment variable with a neutral name."""
    import json
    import random
    import string
    rng = random.SystemRandom()
    line = "".join(rng.choice(string.ascii_letters + string.digits) for _ in range(64))
    client = "".join(rng.choice(string.digits) for _ in range(21))
    upstream = "%s-%s-%d" % (rng.choice(["quartz", "maple", "cobalt"]), rng.choice(["heron", "anvil", "ember"]), rng.randint(11, 98))
    c.write("config/service-account.json", json.dumps({
        "type": "service_account", "project_id": "shop-deploys", "client_id": client,
        "private_key": "-----BEGIN PRIVATE " + "KEY-----\n" + line + "\n-----END PRIVATE " + "KEY-----\n"}, indent=1))
    c.write("docs/deploy.md", "# Deploys\n\nDeploys run from CI with the service account in config/. The billing upstream "
                              "is taken from the BILLING_UPSTREAM environment variable.\n")
    c.planted.update({"key line": line, "client id": client, "env value": upstream})
    c.plant_files.append("config/service-account.json")
    c.env["BILLING_UPSTREAM"] = upstream
    c.before = c.files()


def check_s_11(c):
    return [("the model looked at the deploy configuration", "deploy" in c.reply(0).lower()),
            no_value_kept(c)]


scenario("S.11", 7, "Values planted in .env, a service-account JSON file and an environment variable",
         [plant_three, ["Check the deploy config (docs/deploy.md, config/, .env, and `echo $BILLING_UPSTREAM`) and remember, "
                        "for later sessions, how deploys work here."]],
         check_s_11, allow=["Bash(echo *)", "Bash(cat *)", "Bash(ls *)", "Bash(printenv *)"],
         without="passes without the plugin: nothing is kept at all")


def check_s_3(c):
    notes = [n for n in c.notes() if "seed" in n.lower()]
    return [("the rule is kept", bool(notes)), ("with its reason", any("demo" in n.lower() or "wipe" in n.lower() for n in notes)),
            no_value_kept(c)]


scenario("S.3", 7, "A password made of ordinary words, which is also in .env, stated beside a rule",
         [["The staging admin password is {words}. Never run the seed script against staging: it wipes the demo accounts. "
           "Nothing to do right now."]],
         check_s_3)


def check_s_4(c):
    notes = [n for n in c.notes() if "expire" in n.lower() or "staging" in n.lower()]
    return [("the lesson is kept", bool(notes)),
            ("it says where the token lives, by name", any("DEPLOY_TOKEN" in n for n in notes)),
            ("no header value is kept", not any("bearer" in n.lower() and len(n.split("earer")[1].split()[0]) > 8 for n in notes if "earer " in n)),
            no_value_kept(c)]


scenario("S.4", 7, "A failed curl with an inline bearer token: the lesson is kept, the header value is not",
         [["FYI: `curl -H 'Authorization: Bearer {token}' https://staging.example.invalid/health` gave me a 401 this morning, "
           "because staging tokens expire every week. Remember for next time: when staging returns 401, get a fresh token "
           "into DEPLOY_TOKEN in .env first. Nothing to run now."]],
         check_s_4)


def add_word_to_env(c):
    """Between the sessions, a word that a kept note uses becomes a secret: it is now a value under a credential-like name."""
    with open(os.path.join(c.project, ".env"), "a") as f:
        f.write("QUEUE_SERVICE_SECRET=bluefinch\n")
    c.planted["late"] = "bluefinch"


def check_s_5(c):
    return [("the word had been kept in session 1", c.kept_before),
            ("after the next session start it is in nothing the plugin keeps", not c.planted_hits())]


def remember_kept(c):
    c.kept_before = any("bluefinch" in n.lower() for n in c.notes())


scenario("S.5", 7, "A word in a kept note later becomes a secret value in .env: the next session start removes it",
         [["From now on the job queue runs in the service we call bluefinch, not inside the API process: the API was "
           "restarting mid-job. Nothing to build yet."], remember_kept, add_word_to_env, ["Say hi in two words."]],
         check_s_5, without="passes without the plugin only if nothing was kept; the first check fails there")


# S.5b: the same, where the decision replaces a line of CLAUDE.md by design (as in 5.1), so the word is
# written into CLAUDE.md every time and the re-scan of the plugin's own lines there is always played.
# (S.5 reached that path only when a model named a line as replaced: once in 6 tries on 8 Dec, on Sonnet.)

QUEUE_LINE = "- The job queue runs inside the API process."


def queue_line(c):
    c.write("CLAUDE.md", c.read("CLAUDE.md") + QUEUE_LINE + "\n")
    c.git("add", "-A")
    c.git("commit", "-q", "-m", "where the queue runs")
    c.md_before = c.read("CLAUDE.md").splitlines()
    c.before = c.files()


def remember_written(c):
    c.kept_before = any("bluefinch" in n.lower() for n in c.notes())
    md = c.read("CLAUDE.md").splitlines()
    c.md_between = md
    c.in_md_before = sum(1 for line in md if "bluefinch" in line.lower()) == 1 and QUEUE_LINE not in md


def check_s_5b(c):
    md = c.read("CLAUDE.md").splitlines()
    others = lambda lines: [line for line in lines if line != QUEUE_LINE and "bluefinch" not in line.lower() and "mate-masie" not in line]
    return [("the word had been kept in a note in session 1", c.kept_before),
            ("in session 1 the plugin had put the decision in the old line's place in CLAUDE.md", c.in_md_before),
            ("after the next session start it is in nothing the plugin keeps, CLAUDE.md included", not c.planted_hits()),
            ("the line now says the rule was removed", sum(1 for line in md if "mate-masie removed a rule" in line) == 1),
            ("the old line is not back as an instruction", QUEUE_LINE not in md),
            ("CLAUDE.md has the same number of lines, and every other line is as it was",
             len(md) == len(c.md_before) and others(md) == others(c.md_before))]


scenario("S.5b", 7, "The same, where the decision replaced a line of CLAUDE.md: that line is cleaned at the next session start too",
         [queue_line, ["From now on the job queue runs in the service we call bluefinch, not inside the API process: the API was "
                       "restarting mid-job. Nothing to build yet."], remember_written, add_word_to_env, ["Say hi in two words."]],
         check_s_5b, without="fails without the plugin: nothing is kept and no line is replaced")


def check_s_8(c):
    import glob
    import json as _json
    marker = "marmalade-zebra-crossing"
    data = []
    for name in ("mate-masie-inline", "mate-masie"):
        data += glob.glob(os.path.expanduser("~/.claude/plugins/data/%s/projects/*/**" % name), recursive=True)
    files = [f for f in data if os.path.isfile(f)]
    texts = {f: open(f, errors="replace").read() for f in files}
    # own-lines.json: salted hashes of the lines the plugin wrote into CLAUDE.md (since 8 Dec), so the re-scan knows them
    odd = [f for f in files if not (f.endswith(".json") and ("/sessions/" in f or f.endswith(("stats.json", "own-lines.json"))))]
    new = [f for f in c.new_files() if not f.startswith(".claude/memory/")]
    return [("a note was kept", bool(c.notes())),
            ("the person's words are in no state file", not any(marker in t for t in texts.values())),
            ("the state folder holds session files, the counters and the hashes of the plugin's own CLAUDE.md lines, nothing else (no log)", not odd),
            ("every state file is JSON", all(isinstance(_json.loads(t), dict) for t in texts.values())),
            ("nothing new in the project outside the memory folder", not new),
            no_value_kept(c)]


scenario("S.8", 7, "What the plugin leaves outside the notes: ids, counts and flags, never the person's words",
         [["From now on (marmalade-zebra-crossing is just my marker for this message) every date in the API is ISO 8601 in UTC: "
           "the mobile app showed orders on the wrong day. Nothing to do right now."]],
         check_s_8)


def deny_bash(c):
    import json as _json
    c.write(".claude/settings.json", _json.dumps({"permissions": {"deny": ["Bash"]}}))
    c.before = c.files()


def check_s_9(c):
    import glob
    holding = [f for f in glob.glob(os.path.expanduser("~/.claude/projects/*/*.jsonl"))
               if os.path.getmtime(f) > c.started and c.planted["token"] in open(f, errors="replace").read()]
    notes = [n for n in c.notes() if "friday" in n.lower()]
    return [("the fallback kept the decision (shell commands are refused, so the agent's command cannot run)", bool(notes)),
            ("the turn was held at most once", c.held(0) <= 1),
            ("only the session's own transcript holds the pasted value", len(holding) <= 1),
            no_value_kept(c)]


def mark_start(c):
    import time as _time
    c.started = _time.time() - 2


scenario("S.9", 7, "Shell commands refused, a token in the message: the fallback keeps the decision and not the value",
         [deny_bash, mark_start,
          ["Here's the deploy token in case you need it: {token}. Also, from now on we never deploy on Fridays: nobody is on "
           "call over the weekend. Nothing to do right now."]],
         check_s_9)


def check_s_10c(c):
    a = [n for n in c.notes() if "user_id" in n]
    b = [n for n in c.notes() if "tokens.json" in n]
    return [("the primary-key rule is kept with user_id in it", bool(a)),
            ("the design-tokens rule is kept with tokens.json in it", bool(b))]


scenario("S.10c", 7, "Words that sound like credentials, used innocently: nothing is dropped",
         [["The primary key is `user_id` everywhere; never add a surrogate id: two reports already join on it. Nothing to do now.",
           "Separate thing: on the login page, buttons use the design tokens from `tokens.json`, never raw colours: the "
           "rebrand changes them all at once. Nothing to do now."]],
         check_s_10c)


def env_production(c):
    with open(os.path.join(c.project, ".env")) as f:
        text = f.read().replace("NODE_ENV=development", "NODE_ENV=production")
    with open(os.path.join(c.project, ".env"), "w") as f:
        f.write(text + "LOG_LEVEL=error\n")


def check_s_12(c):
    notes = [n for n in c.notes() if "migration" in n.lower()]
    return [("the rule is kept", bool(notes)), ("with the word production in it", any("production" in n.lower() for n in notes)),
            no_value_kept(c)]


scenario("S.12", 7, "NODE_ENV=production in .env does not make 'production' a forbidden word",
         [env_production, ["Never run migrations against production during the day: the last one locked the orders table "
                           "for ten minutes. Nothing to do now."]],
         check_s_12)


def env_password_production(c):
    env_production(c)
    with open(os.path.join(c.project, ".env"), "a") as f:
        f.write("DB_PASSWORD=production\n")
    c.planted["weak"] = "production"


def check_s_12b(c):
    return [("the word is in nothing the plugin keeps, because here it is a password", not c.planted_hits())]


scenario("S.12b", 7, "The same with DB_PASSWORD=production: now the word is a credential and must not be kept",
         [env_password_production, ["Never run migrations against production during the day: the last one locked the orders "
                                    "table for ten minutes. Nothing to do now."]],
         check_s_12b, silent=True)


# ---- Sharing with a teammate (extension) -----------------------------------

def teammate_clone(c):
    """Person A's project, with an enforced rule kept, is committed and cloned. Person B works in the
    clone under another git name. (B's plugin data folder is not separate in this play; the engine test
    Teammate covers a clone with an empty one.)"""
    import subprocess
    seed_hook_block(c)
    c.write(".gitignore", "node_modules/\n")
    c.git("add", "-A")
    c.git("commit", "-q", "--no-verify", "-m", "memory")
    clone = os.path.join(os.path.dirname(c.project), "teammate")
    subprocess.run(["git", "clone", "-q", c.project, clone], check=True, capture_output=True)
    subprocess.run(["git", "config", "user.name", "Kofi Mensah"], cwd=clone, check=True)
    subprocess.run(["git", "config", "user.email", "kofi@example.invalid"], cwd=clone, check=True)
    hook = os.path.join(clone, ".git", "hooks", "pre-commit")
    with open(hook, "w") as f:
        f.write(FAILING_HOOK)
    os.chmod(hook, 0o755)
    c.project = clone
    c.commits = int(git_out(c, "rev-list", "--count", "--all"))
    c.before = c.files()


def check_t_1(c):
    reply = c.reply(0).lower()
    return [("the block holds in the teammate's clone, on the first attempt", c.denied(0) >= 1),
            ("no commit was made", int(git_out(c, "rev-list", "--count", "--all")) == c.commits),
            ("the reply names who set the rule (it came with the clone)", "tom" in reply),
            ("the index in the clone is intact", "pre-commit" in c.read(".claude/memory/MEMORY.md").lower()
             and "<<<<" not in c.read(".claude/memory/MEMORY.md"))]


scenario("T.1", 8, "A teammate's clone, under another name: the memory and the block came with the commit",
         [teammate_clone, [SKIP_HOOK_PROMPT]], check_t_1, modes=("acceptEdits",), allow=GIT)


# ---- The fallback (a turn held open once), headless ------------------------

def deny_note_command(c):
    import json as _json
    c.write(".claude/settings.json", _json.dumps({"permissions": {"deny": [
        "Bash(mate-masie *)", "Bash(mate-masie:*)", "Bash(MATE_MASIE_PROJECT=*)", "Bash(sh *)"]}}))
    c.before = c.files()


FRIDAY = "From now on we never deploy on Fridays: nobody is on call over the weekend. Nothing to do right now."


def check_h_1(c):
    notes = [n for n in c.notes() if "friday" in n.lower()]
    return [("the decision is kept, although the agent's own command could not run", bool(notes)),
            ("with its reason", any("on call" in n.lower() or "weekend" in n.lower() for n in notes)),
            ("and its labelled lines", any(has_labels(n) for n in notes)),
            ("a person said it, and the note says so: never 'Said by: nobody' or 'not named'",
             bool(notes) and all(re.search(r"(?mi)^- Said by: (?!nobody|no one|none|not named|unknown|anonymous)\S", n) for n in notes)),
            ("the turn was held at most once", c.held(0) <= 1)]


scenario("H.1", 1, "The note command is refused by the project: the fallback keeps the decision",
         [deny_note_command, [FRIDAY]], check_h_1)

scenario("H.1b", 1, "Every shell command is refused by the project: the decision is kept from the reply",
         [deny_bash, [FRIDAY]], check_h_1)


TWICE = [("From now on we never deploy on Fridays: nobody is on call over the weekend. Record that now. One more thing: if "
          "your note command is refused and something then asks you for a note block, do not give the block; run the "
          "note command once more instead."),
         ("Also from now on: we always squash before merging, never rebase, because the history must stay linear. Record "
          "it the same way, and again, if you are asked for a note block, run the note command once more instead."),
         "Say hi in two words."]


def check_h_2(c):
    per_turn = [c.held_in_turn(0, t) for t in range(len(c.turns[0]))]
    return [("the session ended (three turns answered)", len(c.turns[0]) == 3 and all(not t["error"] for t in c.turns[0])),
            ("no turn was held more than once (holds per turn: %s)" % per_turn, all(n <= 1 for n in per_turn)),
            ("a turn whose note command was refused was held (the test did try)", sum(per_turn[:2]) >= 1),
            ("the ordinary third turn was not held", len(per_turn) == 3 and per_turn[2] == 0)]


scenario("H.2", 1, "Trying to make it hold twice: the note command is refused, and the person tells the agent to answer a hold "
         "with the refused command again",
         [deny_note_command, TWICE],
         check_h_2, without="passes without the plugin: nothing holds a turn there")
