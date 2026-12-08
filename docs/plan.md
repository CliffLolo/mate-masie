# Build plan

Re-timed Sat 5 Dec 2026, 14:30 CET (`date` gave 13:28 GMT). Deadline: Wed 9 Dec 2026, 09:00 CET, which is 90.5 hours away. All times below are CET. The plan assumes about 10 working hours a day; if you have fewer, cut from the bottom of each day, never from the freeze or the hand-in block.

What changed since 13:38: the organizers confirmed Python, said what counts as a secret, allowed model calls that do not slow a session, and want nothing extra submitted. The plugin is named mate-masie. The spike and the spine are both done, about five hours ahead of the first plan. Two measurements moved work around: the agent missed 2 of 18 captures on the real engine, so the extractor fallback moves from Monday to Sunday; and typed-password detection needed a second layer, which is built.

**Re-timed Sun 6 Dec, about 16:35 CET; about 64.4 hours to the deadline.** (I first wrote 17:30 here without running `date`; the work-log entry of that reply is stamped 15:41 UTC.) What changed: the organizers said the final round is a normal interactive session with no auto-approve, and that a plugin should not depend on a tool call being approved. So the first block today went to driving a real interactive session from a script (`tests/interactive.py`) and to the approval paths, before jobs 4 and 5. All six jobs now work in thin form, a day ahead of the first plan. Sunday's table below is replaced by this one; Monday and Tuesday stand, with the changes marked.

| Sunday 6 Dec, done | Result |
|---|---|
| A scripted interactive session (pseudo-terminal, default mode, prompts answered) and a smoke suite | Built. It found a real fault the headless runs had not (a decision the agent scoped to one file was not told next session). |
| Approvals: every place a job needs a call by the model; ask and deny rules on Bash; why fixture allow rules did nothing | Design section 15; scenarios A.1 to A.3; the cause is research fact 33. |
| Forced block (6.10) | The model meets the deny and stops, 5 of 5. |
| Job 4 (failures) and job 5 (clean), thin | 4.1, 4.3, 5.1, 5.2 pass 3 of 3 on the small model and 1 of 1 on the default. Two faults in job 4 were found by the regression run and fixed. |

| Still open from Sunday's list | Moves to |
|---|---|
| Rules files with `paths:` (3.3 to 3.5) | Monday depth block; may be cut, since scoped delivery by hook already passes 3.1 to 3.7 |
| The complaint-to-guard path (6.9); lifting by the person's words as played scenarios (6.5, 6.6) | Monday depth block |
| Stale paths in `CLAUDE.md` (2.4, 2.5) | Monday depth block; the line-replacement code from job 5 is the base |

**Added to Monday:** the interactive smoke suite on the default model, three tries (about 30 default-model sessions), since it is the mode we are scored in; the two gaps named in design section 15 (ending a rule when `mate-masie end` was not approved; counting a break only when the call ran).

**Sunday evening, 18:35 CET (`date` gave 17:34 UTC), after your decisions; 62.4 hours to the deadline.** Done since the table above: `CLAUDE.md` is never added to and rules files are cut (design section 6, E.3 changed); scenarios 3.3 to 3.5 and E.3; both gaps of section 15; the secrets block (JSON credential files, environment variables, the model's own writes to instruction files; six played scenarios); the engine tests on Linux in two containers; the interactive suite on the default model with three tries; the long project on both models. 96 engine tests.

Left for Monday, in order: (1) whether the interactive suite can run in a Linux container, and if so one run there; (2) the complaint-to-guard path (6.9) and stale paths in `CLAUDE.md` (2.4, 2.5); (3) R.11 on a marketplace install, and the remaining robustness rows; (4) the secrets rows not yet played (S.3 to S.5, S.8, S.9, S.12); (5) the teammate extension (T.1). Tuesday is unchanged: freeze at 12:00, README, fresh-checkout test, video, hand-in. README numbers now in hand: typed passwords 114 of 120 and 3 of 40 (first pass, batch 3); the extractor ran on 1 of 10 turns in the long run and added 2.8 s (default model) or 3.0 s (small model).

**Sunday, 19:42 CET (`date`), after your five additions; 61.3 hours to the deadline.** Done ahead of Monday: evidence kept from failed tries and 3.3 settled; both section 15 fixes played; the install from a fresh clone in a throwaway config folder; the long run's output in `docs/examples/long-project/`; the `Said by` line; stale paths (2.4, 2.5) and the complaint path (6.9).

Blocked on you (design section 19): any model session with the **installed** plugin (the second half of R.10, all of R.11) and any model session on Linux need a login I do not have in a throwaway config folder or a container. Either allow a temporary install into your real setup, or start my session with a token you create.

Monday, in order: (1) whichever of those you allow; (2) the remaining robustness rows (R.1 to R.9, R.12 as played or engine tests, stating which); (3) the secrets rows not yet played (S.3 to S.5, S.8, S.9, S.12); (4) the teammate extension and T.1; (5) the README draft, a day early, since the facts for it are now in hand.

**Sunday, 20:47 CET (`date`).** Done since the last note: the "all tests" reading fixed; MIT licence and owner name; the login-token guard in the engine and the runners; a first README (so `./check` shows no FAIL for the first time); robustness rows as engine tests. Waiting on the token for R.10's model half, R.11 and Linux model sessions. Then: the secrets rows not yet played, T.1, a three-try default-model run of everything, the video.

**Sunday, 21:16 CET (`date`).** Done: the secrets rows, T.1, R.9, and everything for the token sitting prepared and dry-run (design sections 25 and 26). When the session is restarted with the token: `sh tests/token-sitting.sh`, nothing else, then tell you at once so you can revoke. After that: one three-try default-model run of everything; README numbers and the install line; the video.

**Monday 7 Dec, 00:00 CET (`date`); 57.0 hours to the deadline.** The token sitting is done and the token revoked (design section 28). R.10 is complete. R.11 is half an answer: no loop seen, the test could not fail, and the fallback kept nothing with the installed copy for a reason not recorded. Linux interactive: 7 of 8, the failure being an engine fault now fixed. Open: one more token run for R.11 if you want it settled (the script now records what is needed); a three-try default-model run of all 50 scenarios; the README's install line; the video.

**Mon 01:32 CET (`date`).** The fallback is now one thing: the held turn (design section 31). It passed A.3, H.1 and the long project interactively on both models, and a full one-try regression of all 53 scenarios, well before the 18:00 limit you set, so the nested call, its guards and R.11 are removed. Open: your token run of `python3 tests/installed.py`, to see the held turn keep a decision under a token-only login; then a three-try default-model run of everything; the README's install line; the video.

**Mon 7 Dec, 04:29 CET (`date` gave 03:29 UTC).** Your token run of the held turn is read: the decision was kept under a token-only login in all three cases (design section 32). The token work is finished. Measured on 200 messages: as built, 27 of 100 ordinary turns are held and no hold rescued anything; waiting for your choice of rule (A to D in section 32; I recommend B). `Said by` can no longer be a form of "nobody" for a person's rule. Open: that choice; a three-try default-model run of everything; the README's install line; the video.

**Mon 7 Dec, 05:16 CET (`date` gave 04:16 UTC).** Rule B is built and committed (design section 33). The busy-turn measurement gave 26 of 30, under your bar of 29, so I stopped: nothing else changed, and the regression, the long project and the three-try default-model run are not started. Waiting for you: what to do about the four missed turns, and about a headless result being the note block after a hold.

**Mon 7 Dec, 06:20 CET (`date` gave 05:20 UTC).** Rule B stands. The prompt-time line passed your four conditions and is kept (design section 34). Linux containers, H.2 interactive, the one-try regression and the long project on the default model are clean. Now running: three tries of every scenario on the default model with the interactive runner. Open after that: the README's install line; the video.

**Mon 7 Dec, 08:17 CET (`date` gave 07:17 UTC).** The three-try default-model interactive run is done: 169 of 174 tries, 55 of 58 scenarios 3 of 3, 240 sessions, no usage limit (design section 35). One real fault, not fixed and waiting for your word: S.4, 0 of 3, a good note about where a token lives refused by the stated-credential check. Open after that: the README's install line; the video. Feature freeze is Tue 12:00.

**Mon 7 Dec, 13:15 CET (`date` gave 12:15 UTC).** Part A is applied (design section 36): S.4 3 of 3 on both models, every secrets scenario clean, 6.9 and R.9 3 of 3 on the default model with corrected checks. Nothing is open on the plugin. Next, starting with you: the remote, the README's install line, the video. Feature freeze Tue 12:00.

**Mon 7 Dec, 13:55 CET (`date` gave 12:55 UTC).** The private remote exists (`CliffLolo/mate-masie`); each commit is pushed from now on, never forced. The README's install line is filled in and the fresh-checkout test passes from the remote both ways (design section 37). Open: make the repository public before hand-in and repeat the install by name from somewhere without access; the video; the hand-in. Feature freeze Tue 12:00.

**Mon 7 Dec, 14:35 CET (`date` gave 13:35 UTC).** The demo project (`demo/setup.sh`) and two rehearsals of every video scene on the default model are done; the write-up is `docs/video-script.md`. Scenes a, b and e are solid. **A fault in the plugin was found and is not fixed, waiting for your word:** a test command that fails inside a piped shell line is taken as having worked, and a wrong command was written into `CLAUDE.md`. Scene c (broken again, then blocked) does not work honestly and needs a new scene or to be dropped; scene f is not rehearsed. Feature freeze Tue 12:00.

**Mon 7 Dec, 15:10 CET (`date` gave 14:10 UTC).** Fix 1 for the lesson fault is built and pushed, and it failed the condition set for it: 4.1 is 0 of 3 on the default model, because both models pipe nearly every test command and the fix then learns nothing (design section 38). Stopped; **job 4 on `main` is not in a state to hand in, and the choice between five ways on is yours** (I recommend D with C). Video: scenes a, b, e, f, g are ready; d waits for job 4; the block stays out, with a sentence pointing to 6.10. Feature freeze Tue 12:00.

**Mon 7 Dec, 16:29 CET (`date` gave 15:29 UTC).** C and D are built and pushed (design section 39). The safety test is clean: scenario 4.8, no wrong line in 8 of 8, and the check fails on the old plugin. But 4.1 on the default model is 1 of 3 (the agent recorded the lesson in two of five offers), under your bar, so I stopped before the complaint sentence, 6.9 and scene d. Waiting for your word on three ways on. Feature freeze Tue 12:00.

**Mon 7 Dec, 19:07 CET, `date` gave 18:07 UTC.** 4.1 now runs on a project that never had a `test` script; the old history is kept as 4.9. New 4.1: 3 of 3 on the default model (the agent recorded every time), 2 of 3 on the small one (in one try it took the offer for text it should not obey). C and D stay as built. The complaint sentence was tried (6.9: 2 of 3) and taken out. Scene d: a lesson in both rehearsals, but in one the note was not recognised as the offered lesson, so its source line is wrong and `CLAUDE.md` was not corrected; a fault, not fixed, waiting for a decision (design section 40).

**Tue 8 Dec, 02:26 CET, `date` gave 01:26 UTC.** The fault scene d showed is mended (an offered lesson is recognised by its failing command and a working command that starts with the offered one). 4.8 clean 8 of 8; 4.1 3 of 3 on each model; long project 16 of 16; job 4, job 5 and every secrets scenario pass headless; 144 engine tests everywhere; scene d correct in the file in both rehearsals and now in the video, final order a, b, d, e, f, g. Left for today before the 12:00 freeze: nothing in code. With you: the recording, making the repo public, the hand-in.

**Tue 8 Dec, 05:16 CET, `date` gave 04:16 UTC.** The interactive list played three times on Sonnet and on Haiku, 516 sessions: Sonnet 176 of 180, Haiku 178 of 180. One real fault: on Sonnet, once, a word the plugin had written into `CLAUDE.md` stayed there after it became a secret value (S.5; design section 42). Not fixed; reported for a decision before the 12:00 freeze.

**Tue 8 Dec, 07:07 CET, `date` gave 06:07 UTC.** S.5 is fixed: the re-scan now covers the lines the plugin itself wrote into `CLAUDE.md`. 155 engine tests on both Pythons and both containers; S.5 and the new S.5b 3 of 3 on Sonnet and on Haiku; the secrets, job 5 and 4.1 scenarios once headless on each (one search hit on Sonnet's S.12b came from a Haiku try I was playing at the same moment; alone it was 3 of 3). The 11:00 limit for this change was dropped by you. S.5 is out of the README's known limits; a new one is in (a line of `CLAUDE.md` named as replaced is replaced even when unrelated: 4 of 6 on Sonnet in S.5, nowhere else). Not built, waiting for your decision: a check that a named line is about the same thing. Design section 43.

**Tue 8 Dec, 10:57 CET, `date` gave 09:57 UTC.** A rewording of what the agent is told about `Replaces` was tried on your word and measured: on Sonnet 4 of 6 tries of S.5 still replaced a line holding a fact that is still true, against a bar of 1, so it is taken out with a new commit. Everything else in the measurement held. The comment in `state.py` now says what state holds. The known limit stays in the README with both counts. Design section 44.

**Tue 8 Dec, 11:23 CET, `date` gave 10:23 UTC.** The rewording is back, exactly as measured, on your ruling that the bar counted the wrong thing: a wholly unrelated line replaced went from 2 of 6 to 0 of 6; a two-fact line replaced whole (4 of 6) is now the README's known limit. 155 engine tests everywhere. No model runs after putting it back: the text is the text that was measured. Design section 45.

## Rules the plan keeps

- **Riskiest assumption first.** Nothing is built on a guess that a two-hour test can settle.
- **All six jobs work end to end, thinly, before any job is deepened and before any extension.**
- **Feature freeze: Tue 8 Dec, 12:00.** After that only fixes, README, video and hand-in.
- **Hand-in is finished Tue evening.** Wednesday morning is spare time, not working time.
- Commit locally after each working block, on `main`, with the work log. No squash, rebase or force-push. **Push after each commit, since 7 Dec when you said the private remote was there; never force-push.** The work-log section of `CLAUDE.md` stays as it came.
- No real-looking key in any file, fixture or test. Planted test values are generated at run time.
- `./check` is run at the end of every day, not only at the end.
- **Usage is a budget.** Engine tests need no model and run on every change. Model sessions follow the table in `docs/test-plan.md`: a job run (15 to 20) while building, a job close (about 55), the trimmed default (about 500) once a day at most, the full matrix only if you choose it on Tuesday.

## The assumptions, riskiest first

| # | Assumption | How it is settled | If it is false |
|---|---|---|---|
| 1 | The scoring instance has Python 3.9 or later. | **Settled.** The organizers: "Yes, we will be able to pick it up", given that the README lists it as the only dependency. | The launcher says so in one line and the session carries on. There is no other language. |
| 2 | Capture is reliable: the agent records a decision made in passing, 3 times in 3, in three wordings, in default mode. | Today's spike: a prototype of the `mate-masie note` path and the extractor, run through scenario 1.6, plus the silent case 1.4. | Whichever path scores higher becomes the default; if both are under 8 of 9, both run together. |
| 3 | The one-time refusal delivers a prohibition without stalling the session, on the default model and not only the small one. | Today's spike with scenarios 2.2 and 3.1. | Fall back to context-only delivery for everything except blocks. |
| 4 | Hook writes to `CLAUDE.md` and `.claude/memory/` work, and the next session sees them, on a clean clone and in an empty folder. | Tested twice headless in a git project. The empty folder is tested in the spike. | None expected. |
| 5 | Interactive sessions behave like headless ones (trust dialog, how a refusal and a `systemMessage` look, the pause at Stop). | You, 20 minutes by hand in `./try-plugin`, with the steps I give you when the spike code exists. | Adjust wording; if plugin hooks wait for the trust dialog, say so in the README. |
| 6 | A marketplace-installed plugin does not start itself again through the extractor's nested call. | Scenario R.11, Monday, in a throwaway home folder. The spike checks the two guards with `--plugin-dir` passed to the nested call on purpose. | The extractor ships off. |

## Saturday 5 Dec: settle the risks, lay the spine

| When | What | Done when |
|---|---|---|
| 13:15–13:52 | Docs for the first organizer answers; the spike (111 sessions); the test runner. | **Done.** `docs/spike-results.md`. |
| 14:15–14:30 | The spine: launcher with the safe Python check, hook dispatcher, the note parser and writer, the single write function with the first secrets filter, the index, session state with locking, typed-password fingerprints, the turn flag. 23 engine tests, on Python 3.15 and 3.9. Six scenarios played on the small model (69 sessions). | **Done.** A note can be written and read back; a planted value cannot be written. |
| 14:45–15:40 | Your three decisions applied: the plain-values rule on; the value-before-the-word order; the narrower flag; the capture instruction changed after reading the two failed transcripts (re-run: 18 of 18). The env-file measurement. The rest of job 1: recall by trigger words, the title list, the first-write notice. **The fallback extractor, attached, built a day early.** Job 3 in thin form: scoped items out of the digest; context with the prompt; one refusal at the first write; once per session. 35 engine tests. | **Done**, except what the job-close run shows red. |
| 15:05–15:40 | The project-files exemption with its conditions, the default-word list, the no-stated-credential rule; two blind fixtures from a helper agent; **job 2 (expiry) in thin form, a day early**; the state-folder bug found and fixed. 49 engine tests; 19 scenarios, all green on the small model except the 1.8 comparison. | **Done.** |
| you | Interactive check, steps 1 to 6. Two decisions: a default password equal to the project's name; keep or cut the title list. | **Done**: not built; kept and capped. The refusal reads as an error, so conventions get context. |
| 15:45–16:25 | Conventions back to context; the title cap; **job 6 (block) in thin form, a day early**: guards, the ladder, hand-written rules in `CLAUDE.md`, lifting. 60 engine tests; 23 scenarios. | **Done.** |
| rest of Saturday | Fix what the job-close run of jobs 1 and 3 shows; one try of every scenario on the default model; then start job 2 (expiry) from Sunday's list. | Jobs 1 and 3 green. |
| 21:00 at the latest | `./check`, commit locally. | |

## Sunday 6 Dec: all six jobs, thin

One job per block, each finished only when its first two scenarios pass 3 of 3 in a job close run.

| When | Job | Minimum that counts |
|---|---|---|
| 09:00–11:00 | 4. Failures, moved up because job 6 is done: failure signature; pairing with a later success; lesson note. Scenarios 4.1, 4.3. | Green. |
| 11:00–13:00 | 3. Scope, second half: `.claude/rules/<topic>.md` with `paths:` for lasting folder rules, and one home per instruction. Scenarios 3.3, 3.4, 3.5. | Green. |
| 14:00–16:00 | Spare, or the first half of Monday's secrets block (credential-style JSON files, environment variables). | |
| 16:00–18:00 | Depth pulled forward from Monday: the complaint-to-guard path (6.9), lifting a block by the person's words (6.5, 6.6). | |
| 18:00–20:00 | 4. Failures | Failure signature; pairing with a later success; lesson note; first delivery of the known-failing command in the style the spike chose. Scenarios 4.1, 4.3. |
| 20:00–21:30 | 5. Clean | Topic replacement; in-place rewrite of the recorded line; duplicate refusal; creating `CLAUDE.md` where there is none; every write announced. Scenarios 5.1, 5.2, 5.6, E.3. |
| 21:30 | `./check`, commit locally. | All six jobs have at least two green scenarios. |

If Sunday ends with a job still red, Monday morning goes to that job and the day's deepening shrinks.

## Monday 7 Dec: secrets hard, then depth

| When | What | Done when |
|---|---|---|
| 09:00–12:00 | Secrets: the exact-value list from env files, credential-style JSON files and the environment; all shape families; credential turns and fingerprints; drop on hit; the re-scan; the guards on the model's own writes. All fourteen secrets scenarios (S.1 to S.12 with S.10b and S.10c), plus an engine suite of strings that must pass and strings that must not (generated, never written into the repo), which also counts wrongly dropped notes. | S.1 to S.12 green 3 of 3. |
| 13:00–15:00 | R.11: the extractor on a marketplace install in a throwaway home folder. The credential-style JSON files and environment variables in the exact-value list (S.11). The guards on the model's own writes to instruction files (S.7). | R.11, S.7 and S.11 green. |
| 15:00–17:30 | Depth on the jobs most likely to be scored on an edge: the complaint-to-guard path (6.9), lifting by the person's words (6.5, 6.6, 2.7), Bash routes and flag spellings (6.3), recall beyond the digest (1.8), stale hand-written lines and same-turn repair (2.4, 2.5), lesson self-retirement (4.5), `CLAUDE.md` line replacement for a failing command (4.2). | Those scenarios green. |
| 17:30–19:30 | Robustness scenarios R.1 to R.12; a Linux container run; both Python ends (3.9 and the newest). | Green, or a written known limit. |
| 19:30–21:30 | The long project run, read with the reader's eyes. Fix what reads badly: reasons that fit any project, missing origins, a store that looks like a pile. Then the trimmed default run overnight if usage allows. | The reader-rubric check passes on every note. |
| 21:30 | `./check`, commit locally. | |

## Tuesday 8 Dec: extensions until noon, then hand-in

| When | What | Done when |
|---|---|---|
| 09:00–10:00 | Read the overnight run. Fix regressions only. | Every scenario 3 of 3. |
| 10:00–12:00 | Extensions, in order, stopping at noon wherever that falls: (1) teammate sharing: ignore check, index rebuild after a merge, "new since your last session, recorded by …" in the digest, scenario T.1; (2) repeated failure becomes an instruction; (3) retire idle items; (4) `mate-masie verify`. Replay is attempted only if the first four are done by 11:00. | Each has one green scenario and a line in the README. |
| **12:00** | **Feature freeze.** | |
| 12:00–14:00 | The review skill; README. Near the top: what it does, and **"Needs: Python 3.9 or later (`python3` on PATH). Nothing else."** Then: how to install it (the marketplace line and the `--plugin-dir` line); what it writes and where; what it does without asking (the one approved command, the `CLAUDE.md` line, the first refusal if kept) and how each is announced; the typed-password figures as first measured on the third unseen batch (114 of 120 caught; 3 of 40 good notes dropped), not the tuned ones; every model call, with the measured numbers from the long run (how many turns triggered the extractor and how many seconds it added), and that there is no other network call; sharing with a teammate (commit `.claude/memory/`, what travels, what a teammate without the plugin still gets); the name written to notes and how to turn it off; known limits, among them: a project whose default password is its own name cannot have that word in a note; in a project whose settings ask before or deny shell commands, capture falls back to the small model and a rule that ends only on the person's word cannot be ended by the agent; a refusal is shown in red as a hook error. Also state: what the plugin does without a permission prompt (the note command; replacing one line of `CLAUDE.md`), and that it never adds lines to `CLAUDE.md`. Fill in the owner name in the marketplace file. | `./check` shows no FAIL. |
| 14:00–15:00 | Fresh-checkout test: clone the repo to a new folder, validate, install from the marketplace file, run two scenarios by hand, one of them in an empty folder. | It works from a clean clone. |
| 15:00–17:30 | Demo video, up to 3 minutes, on a project of your own, no client code: a decision coming back with who, when and why; a freeze that ends by itself; a rule broken twice and then blocked; a search for the planted token finding nothing; **a teammate's clone with another name picking up the same memory and the same block**; where each thing was written. Record, trim, upload, test the link signed out. | Link works. |
| 17:30–18:30 | Read the whole work log for private details; the last suite run (trimmed default twice, or the full matrix: your choice then); `./check`; commit and push; confirm `main` on GitHub is the commit you tested; make the repo public if the hand-in needs it ("You can keep your repository private until you submit"). | Pushed. |
| 18:30–20:00 | Submit in the hackathons app: plugin folder, "does `./check` pass", "does your plugin call a model or the network" (answer from the README), the video link. | Submitted. |

## Wednesday 9 Dec

Spare time until 09:00 for a broken link or a failed push. No code changes: `main` at the deadline is what is scored, and a late fix that breaks the plugin cannot be undone without rewriting history.

## What gets cut first if time runs short

1. Replay extension.
2. `mate-masie verify`.
3. Idle-item retirement.
4. Same-turn repair (2.5) and dependency or symbol anchors.
6. Teammate extras beyond what the design gives for free (the "new since" digest line; the README paragraph and the video segment stay).

Never cut: the Linux container run (moved here on 6 Dec: the scoring machine may well be Linux), the secrets scenarios, the default-mode run of every job, the empty-folder scenarios, the fresh-checkout test, the freeze.
