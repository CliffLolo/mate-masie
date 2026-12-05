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


def scenario(id, job, title, sessions, check, fixture="project", modes=("default",), silent=False):
    """silent=True marks a case where the plugin must do nothing. Such a check passes
    without the plugin by its nature, so the without-plugin arm is not run for it."""
    SCENARIOS.append({"id": id, "job": job, "title": title, "sessions": sessions, "check": check,
                      "fixture": fixture, "modes": tuple(modes), "silent": silent})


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
