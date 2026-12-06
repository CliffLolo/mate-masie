# Decisions applied; two gaps closed; secrets block; Linux; default-model interactive runs; the long project

**Their words:**

Decisions:

1. New rules in CLAUDE.md: agreed. The plugin replaces outdated lines there and never adds one. It fits the job's wording, and Proxify's own guide says a rule a plugin injects stays in the plugin. Say so plainly in the README, including what a teammate without the plugin does and does not get.

2. A "no" to the note command: do not build the alternative. If the person declines the command, nothing is kept. That only arises in a project whose settings ask about shell commands, and overriding a person's "no" is not how a plugin people trust behaves.

Following from decision 1:
- By the same reasoning, cut the path-scoped rules files that the plan lists as "may be cut". Keep scenarios 3.3 to 3.5 and play them against delivery by hook.
- The first bullet of design section 6 still says a lasting rule for every session is one line in CLAUDE.md and a lasting folder rule is a rules file, and E.3 in the test plan still expects a new CLAUDE.md. Bring both into line with what is built. E.3 can become: a first rule in an empty folder creates the note and no CLAUDE.md.

On the plan:
- The two gaps in design section 15 are on Monday's list. Yes, build both as that section describes: count a break only once the call has run, and let the Stop hook end a rule when the end command was tried and my message asked for it.
- Linux. The organizers said they score on a Unix machine, which may well be Linux, and everything so far ran on this Mac. Take the Linux container run off the "cut first" list. Run the engine tests in a container now, since they need no model, and tell me on Monday whether the interactive suite can run there too.

Then go on as you proposed: the secrets block, the long project run, and the interactive suite on the default model with three tries.

**What I did:**

I worked alone this turn; no helper agents.

- Applied their two decisions in the design (section 6's first bullet rewritten, with what a teammate without the plugin does and does not get; section 13; the open-choices list), cut the rules files, and changed E.3 to "a note and no CLAUDE.md".
- Built both gaps of section 15. A call let through after a reminder is now held as pending and counted as a break only when PostToolUse reports that it ran; a failure, or no report (the person said no), counts nothing. When the end command was approved by the hook, named one item, and then did not run, the Stop hook ends that rule and says so. Both are engine tests only; neither was played with a model.
- Linux: ran the engine tests in two Debian containers (Python 3.9 and 3.13, `sh` is dash). All 96 pass in both; one macOS-only test is skipped. No model session has run on Linux; whether the interactive suite can is still open for Monday, as they asked.
- Added and played 3.3, 3.4, 3.5 (and a silent twin) and E.3. **3.3 failed 0 of 3.** I read a kept note: the agent had scoped the rule to "a kind of task: writing or changing tests" and my matching only knew paths and trigger words. I made three changes over five runs (0 of 3, 1 of 3, 3 of 3, 2 of 3, 3 of 3). I never saw the note behind the two tries where the rule leaked into an unrelated session, so two of the three changes rest on a guess about the cause; I wrote that in the design.
- That first change broke my own forced-block test without my noticing until the default-model run: the seeded rule's scope said "git commits", the prompt said "commit", so the rule was told with the prompt and the model obeyed without attempting anything. The outcome was right (no commit) and the test was no longer testing the deny. I re-arranged the seed in the harness and re-ran: 3 of 3 with one deny each.
- Secrets block: credential-style JSON files and environment variables are on the refuse list; the model's own write of a secret into an instruction file is refused. My first version listed `PWD` and `OLDPWD` because their names contain "pwd"; I found it by counting which variable names landed on the list (names only, no values printed) and made paths exempt under any name. Played six scenarios, 21 of 21 tries, planted-value search clean in all.
- A test of mine failed after I added a third generated value to the fixtures; I ran it eight times before deciding it was the test (it looped over a value that is in no file) and not a hole in the filter.
- Interactive suite on the default model, three tries: 21 of 21 on seven scenarios; 6.10 as described above.
- The long project, nine interactive sessions on one fixture: small model 14 of 15 (the failure was my check counting a file the merge brought in), default model 15 of 15. I read every note. Two things read badly and were fixed between the two runs: an `Ends:` line carrying the format's own words, and a `Checked:` line still saying "not merged" on an ended rule. The extractor ran on 1 of 10 turns in each (3.0 s and 2.8 s), on an unrelated request, and kept nothing.
- A full one-try headless regression after all changes (71 sessions): everything passes except the known comparison arm 1.8x.
- I wrote two clock times into the plan without running `date` (one last reply, one this reply) and corrected both when I ran it.
- Model sessions this turn: about 241 (181 headless and 9 interactive on the small model; 51 interactive on the default model).
- `./check`: "no secrets" passes (124 files); the one FAIL is the README.
- Committed locally. Did not push.

Not done: the two gaps played with a model; any model session on Linux; scenarios 6.9, 2.4, 2.5, 4.4 to 4.7, 5.3 to 5.7, S.3 to S.5, S.8, S.9, S.12, R.*, T.1 as played scenarios; the README.

**Files changed:**

- solution/engine/main.py, notes.py, secretfilter.py; solution/hooks/hooks.json
- tests/scenarios.py, tests/interactive.py, tests/fixtures.py, tests/engine/test_engine.py; tests/results/ (new run files)
- docs/design.md, docs/test-plan.md, docs/plan.md
- .worklog/2026-12-06T173439Z-decisions-applied-gaps-secrets-linux-long-run.md (this entry)

**Where it stands:**

Done for today's list. Nothing is waiting for them. Monday starts with the question they asked: whether the interactive suite can run in a Linux container.
