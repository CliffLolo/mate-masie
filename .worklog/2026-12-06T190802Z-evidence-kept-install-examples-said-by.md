# Evidence kept from failed tries; 3.3 settled; section 15 played; install from a fresh clone; examples; who said it

**Their words:**

Good day's work. Go on with Monday's list in your order, with five additions:

1. Keep evidence from failed tries. Design section 17 says two of the three changes for 3.3 rest on a guess, because you did not see the note from the tries where the rule leaked. If the runners do not already keep the memory folder and the transcript of every failed try, make them. Then run 3.3 ten times on the small model and tell me the count and, for any failure, what the note said. If either guessed change turns out not to be needed, take it out.

2. Play the two section 15 fixes once each with a model, interactively: a second attempt the person declines counts no break, and a rule ends through the Stop hook when the end command did not run.

3. Move the install tests up. R.11 is third on Monday's list and the fresh-checkout test, R.10, is on Tuesday at 14:00, two hours into the freeze. "Installs with one command" is a hand-in requirement, so do R.11 straight after the Linux item and R.10 from the local marketplace file with it. A problem there then has a day to be fixed.

4. Put the default-model long run's memory folder, including its index, and its CLAUDE.md before and after, into docs/examples/long-project/. If that run's folder was not kept, play it once more. I want to read the notes as the reading model would, and the README can point at real output. Check them for anything private first.

5. "Said by: the person in the session" reads thin, as you say. When no name is known, make the line say what is known and why nothing more is: the person gave no name and git has none here. It should read as a statement, not a gap. Then show me one note before and after.

**What I did:**

I worked alone this turn; no helper agents.

- Addition 1. The runners kept nothing from a failed try. I made both keep the memory folder, `CLAUDE.md`, and each turn's tool calls, results, hook output and reply. I did not keep the raw transcript, and say so here because they asked for "the transcript": it holds the account's details and the whole system prompt, which must not go into the repo. Then 3.3 ten times: 8 of 10. Both failures showed the same note: the agent itself had written `Applies: everywhere`. So neither of my two guessed changes was the fix. I took both out, with their tests, as they said, and changed the instruction instead. Ten more tries: 10 of 10. I wrote down the one case that is now unguarded and unseen (`Applies: all tests`).
- Addition 2. Played both fixes interactively, with a twin of the first that should count a break. **The twin failed, and that was a real bug of mine from this afternoon:** the call let through was stored under Claude Code's own call id, a long random string, and my secrets filter refused to write it, so no break had been counted in any real session since that change. My engine tests had used short made-up ids. I found it by replaying headless with the engine's debug output on, after first checking what Claude Code really sends a hook before and after an edit. Fixed (a short hash of the id is kept); tests now use ids shaped like the real ones. All three plays pass.
- Linux and addition 3. Claude Code installs in a Linux container and validates the plugin there. From a fresh clone, in a throwaway config folder, `marketplace add` and `plugin install` both succeed. **I could not run any model session with the installed plugin, or any on Linux:** a throwaway config folder and a container are not logged in. I did not touch their credentials. I wrote the two ways forward for them to choose from. So R.11 and the second half of R.10 are not done.
- Addition 4. The earlier default-model run's folder had not been kept, so I played the long project once more (15 of 15) and put its memory folder and both versions of `CLAUDE.md` in `docs/examples/long-project/`, after scanning them for paths, addresses and names (none found).
- Addition 5. The no-name line now says what is known and why nothing more is, in three forms decided by code. Before and after are in design section 20.
- Went on with Monday's list: stale paths in `CLAUDE.md` (2.4 played 3 of 3; 2.5 engine test only) and the "you did it again" path (6.9 played 3 of 3).
- A final one-try regression failed 2.7, which had always passed. With the new kept evidence I read the cause at once (the agent had recorded a date where the person gave a condition) and fixed the engine's side of it; 5 of 5 after.
- I again wrote a clock time into the plan without running `date` (21:05, when it was 19:42) and corrected it. Third time today; I now read the clock in the same command that writes the time.
- Model sessions this turn: about 205 (177 headless and 19 interactive on the small model; 9 interactive on the default model).
- Engine tests: 102, passing on Python 3.15 and 3.9 here and in two Linux containers. `./check`: "no secrets" passes (145 files); the one FAIL is the README.
- Committed locally. Did not push.

Not done: R.11; a model session with the installed plugin; any model session on Linux; the remaining robustness and secrets rows; the teammate extension; the README.

**Files changed:**

- solution/engine/main.py, notes.py, instructions.py
- tests/runner.py, tests/interactive.py, tests/scenarios.py, tests/engine/test_engine.py; tests/results/ (new run files)
- docs/examples/long-project/ (new: README.md, CLAUDE.before.md, CLAUDE.after.md, memory/)
- docs/design.md, docs/test-plan.md, docs/plan.md
- .worklog/2026-12-06T190802Z-evidence-kept-install-examples-said-by.md (this entry)

**Where it stands:**

Waiting for them on one thing: how I may run a model session with the installed plugin and on Linux (a temporary install into their own setup, or a token they create). Everything else on Monday's list can go on without it.
