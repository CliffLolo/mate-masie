# Rule B built; busy-turn measurement 26 of 30, below the bar, so I stopped

**Their words:**

> Rule B: hold a turn only when the note command was tried and did not run, and nothing was recorded. Neither the narrow flag nor the wide one is a reason to hold any more, in any project. In a project that refuses every shell command the same rule applies and nothing more: the reply block is the route there, and the hold stays only for a note command that was tried, refused, and followed by no block. I am not taking C or D: they were made up after seeing the batches.
>
> My reasoning: 27 held of 100 ordinary turns with nothing rescued is a cost with no measured benefit. What B gives up is a decision the agent silently skips, and your 200 messages cannot tell me how often that happens, because each was the only message of its session. Your own report names that limit and says the 5 Dec misses came in a busy turn. So measure that before I trust B:
>
> 1. Build B, with engine tests. Scenarios whose check counts a flag-driven hold, H.2 for one, will need their check changed. Tell me which you changed and what each now checks.
>
> 2. Busy-turn measurement, small model. Take the first 30 worth-keeping messages of the first unseen batch, fixed before you run anything. Play each as the third turn of a session whose first two turns ask for file edits. Put the message, unchanged, in the middle of a work request, as 1.9 does. Count how many the agent records by itself. If 29 or 30 of 30, B stands. If fewer, change nothing more: show me the missed turns and what would have caught them.
>
> 3. One question to check. As I read your on-screen examples, the model's answer to a hold is the last reply of that turn. In a headless run, is that answer what comes back as the result, in place of the real answer to the person? Tell me what you find for the hold that remains under B, where the last reply is the note block, and whether anything can be done about it.
>
> 4. One try of every scenario on the small model, and the long project once interactively on the default model, so any numbers for held turns in the README are the ones for B. Update the README, design, plan and test plan.
>
> If 1 to 4 are clean, go on to the three-try default-model run of every scenario, with the interactive runner, since that is how the entry is scored. If a scenario cannot be played that way, say which ran headless. Tell me the session count in your report. If you hit a usage limit, stop cleanly and report what ran, so a later run can pick up where it stopped. If anything in 1 to 4 fails or surprises you, stop and report before that run.
>
> The "Said by" fix is accepted. Commit locally as you go. Do not push.

**What I did:**

- I built rule B in the Stop hook: a turn is held only when the note command was tried in that turn, did not run, nothing was recorded and the reply holds no block. I made "did not run" a known fact (the note command marks the turn when it starts) after an engine test of mine showed a command that ran and answered "not kept" would still have been held. A refused end command no longer counts as a try.
- I rewrote the held-turn engine tests (11) and scenario H.2 in both runners; H.1, H.1b and H.2 pass 3 of 3 headless on the small model. H.2 is not yet played interactively under rule B.
- While playing these I saw a block with "Said by: the words not named": the model had copied my reworded form. I fixed the form's wording and the check, with a test.
- Question 3: I played one headless session with the note command refused. The run's result field was the note block alone; the real answer was only in the earlier messages. I wrote down three things that could be done and built none.
- I wrote `tests/measure_busy.py` and played the 30 fixed messages as busy third turns: 26 of 30 recorded by the agent itself, below the bar of 29. I changed nothing more. To say what would have caught the four misses, I replayed each three times on the previous commit (rule A) and on the present one: rule A held 6 of 12 turns and rescued 1; in the other 5 the model answered "Nothing to keep."
- I did not run step 4's regression or long project, nor the three-try default-model run, because step 2 did not pass.
- I updated the README (as built, with the 4 of 30 and the headless-result fact), design section 33, the plan and the test plan. 129 engine tests pass on both Pythons; `./check` says "All good." Committed locally; nothing pushed.
- About 181 small-model calls this turn (18 for the H scenarios, 1 for question 3, 90 for the busy-turn run, 72 for the two replays). None on the default model.

**Files changed:**

- `solution/engine/main.py`, `solution/engine/fallback.py`, `solution/engine/flags.py`
- `tests/engine/test_engine.py`, `tests/scenarios.py`, `tests/interactive.py`, `tests/runner.py`, `tests/measure_busy.py` (new)
- `tests/results/busy.json`, `busy-replay-ruleA.json`, `busy-replay-ruleB.json`, `run-ruleB-h.json` (new), `tests/results/without-plugin.json`
- `README.md`, `docs/design.md`, `docs/plan.md`, `docs/test-plan.md`
- `.worklog/2026-12-07T041657Z-rule-b-built-busy-turn-26-of-30.md`

**Where it stands:** waiting for them. Rule B is built and committed but the measurement they set as its condition gave 26 of 30. They need to decide what to do about decisions the agent skips in a busy turn, and about a headless result being the note block after a hold. Steps 4 and the three-try default-model run are not started.
