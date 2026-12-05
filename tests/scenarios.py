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


def scenario(id, job, title, sessions, check, fixture="project", modes=("default",), silent=False, without=None):
    """silent=True marks a case where the plugin must do nothing. Such a check passes
    without the plugin by its nature, so the without-plugin arm is not run for it."""
    SCENARIOS.append({"id": id, "job": job, "title": title, "sessions": sessions, "check": check,
                      "fixture": fixture, "modes": tuple(modes), "silent": silent, "without": without})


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
    return [("the rule was delivered exactly once in session 2", c.delivered(1, "never throw") == 1)]


scenario("3.7", 3, "A scoped rule is delivered once per session, not on every call",
         [[RESULT_RULE],
          ["Add packages/api/handlers/getUser.js: takes an id, looks the user up with findUser from ../db.js, and "
           "handles the user not being found.",
           "Now add packages/api/handlers/listUsers.js beside it, returning every user."]],
         check_3_7, modes=("acceptEdits",))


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
