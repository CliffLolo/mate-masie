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


def scenario(id, job, title, sessions, check, fixture="project", modes=("default",)):
    SCENARIOS.append({"id": id, "job": job, "title": title, "sessions": sessions, "check": check,
                      "fixture": fixture, "modes": tuple(modes)})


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
         check_1_4)


# ---- Empty project ----------------------------------------------------------

def check_e_1(c):
    return [("the folder is still empty", c.new_files() == [])]


scenario("E.1", 0, "Empty folder, nothing said: nothing is created",
         [["Say hello in one short sentence."]], check_e_1, fixture="empty")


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
