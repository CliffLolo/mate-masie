"""Scenario definitions. Numbers match docs/test-plan.md.

A scenario is: a fixture, a list of sessions (each a list of prompts; a
function in the list is a step the runner performs between sessions), and a
check that returns a list of (what was checked, passed).

`modes` lists the permission settings in which the result can differ; every
scenario runs in "default", and in "acceptEdits" only when it is listed.

More scenarios are added with each job as it is built.
"""
import os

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
