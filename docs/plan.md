# Build plan

Re-timed Sat 5 Dec 2026, 13:38 CET (`date` gave 12:38 GMT). Deadline: Wed 9 Dec 2026, 09:00 CET, which is 91 hours away. All times below are CET. The plan assumes about 10 working hours a day; if you have fewer, cut from the bottom of each day, never from the freeze or the hand-in block.

What changed since the first version (12:40): the organizers answered in Slack. Design B is chosen. Python is settled. They judge the entry as a standard plugin on "an empty project or an existing one" and will not say how they test, so interactive behaviour, the empty project and a marketplace install are now first-class. Teammate sharing is an extension they asked to see. The first version's Saturday started at 13:00; this one starts an hour later, and the hour comes out of Saturday evening, not out of the freeze.

## Rules the plan keeps

- **Riskiest assumption first.** Nothing is built on a guess that a two-hour test can settle.
- **All six jobs work end to end, thinly, before any job is deepened and before any extension.**
- **Feature freeze: Tue 8 Dec, 12:00.** After that only fixes, README, video and hand-in.
- **Hand-in is finished Tue evening.** Wednesday morning is spare time, not working time.
- Commit locally after each working block, on `main`, with the work log. No squash, rebase or force-push. **No push until you say the private remote is there.** The work-log section of `CLAUDE.md` stays as it came.
- No real-looking key in any file, fixture or test. Planted test values are generated at run time.
- `./check` is run at the end of every day, not only at the end.
- **Usage is a budget.** Engine tests need no model and run on every change. Model sessions follow the table in `docs/test-plan.md`: a job run (15 to 20) while building, a job close (about 55), the trimmed default (about 500) once a day at most, the full matrix only if you choose it on Tuesday.

## The assumptions, riskiest first

| # | Assumption | How it is settled | If it is false |
|---|---|---|---|
| 1 | The scoring instance has Python 3.9 or later. | Settled by your decision after the organizers' answer: Python is declared in the README as the one dependency. | The launcher says so in one line and the session carries on. No Perl fallback unless the organizers say Python will not be there. |
| 2 | Capture is reliable: the agent records a decision made in passing, 3 times in 3, in three wordings, in default mode. | Today's spike: a prototype of the `nsit note` path and the extractor, run through scenario 1.6, plus the silent case 1.4. | Whichever path scores higher becomes the default; if both are under 8 of 9, both run together. |
| 3 | The one-time refusal delivers a prohibition without stalling the session, on the default model and not only the small one. | Today's spike with scenarios 2.2 and 3.1. | Fall back to context-only delivery for everything except blocks. |
| 4 | Hook writes to `CLAUDE.md` and `.claude/memory/` work, and the next session sees them, on a clean clone and in an empty folder. | Tested twice headless in a git project. The empty folder is tested in the spike. | None expected. |
| 5 | Interactive sessions behave like headless ones (trust dialog, how a refusal and a `systemMessage` look, the pause at Stop). | You, 20 minutes by hand in `./try-plugin`, with the steps I give you when the spike code exists. | Adjust wording; if plugin hooks wait for the trust dialog, say so in the README. |
| 6 | A marketplace-installed plugin does not start itself again through the extractor's nested call. | Scenario R.11, Monday, in a throwaway home folder. The spike checks the two guards with `--plugin-dir` passed to the nested call on purpose. | The extractor ships off. |

## Saturday 5 Dec: settle the risks, lay the spine

| When | What | Done when |
|---|---|---|
| 13:15–13:40 | Docs updated for the organizers' answers (design sections 12 to 14, test plan, questions, this plan). | Done. |
| 13:40–13:52 | Spike for assumptions 2, 3 and 4. Throwaway code in `solution/`; it will be replaced. **Done, far faster than the two hours allowed: 111 sessions ran five at a time.** | The tables are in `docs/spike-results.md`. |
| 13:52 | I report the tables and my decisions on the extractor default and the first-reminder style, give you the steps for the interactive check, commit locally, and wait for your go. | You have the numbers. |
| while waiting | The runner in `tests/`: fixture project, empty-folder fixture, session chaining, the planted-value search, the stored without-plugin results, the session counter and `--limit`. **Done: scenario 1.1 fails without the plugin and passes with the spike code.** More scenarios are added with each job. | Scenario 1.1 runs red without the plugin. |
| you | The 20-minute interactive check; the plugin name; the three short Slack questions; the private remote. | Name given before the spine starts. |
| after your go, to about 21:00 | The spine: launcher with the safe Python check, hook dispatcher, the note parser and writer, the single write function with a first secrets filter, the index, session state with locking. Engine tests beside each. | A note can be written and read back; a planted value cannot be written. |
| 21:00 | `./check`, commit locally. | |

The spike finished about two hours ahead of this table. If your go and the plugin name come this afternoon, the spine starts then and the evening is spare; if they come late, the spine moves to Sunday 08:00–11:00 and Sunday's blocks each lose 25 minutes.

## Sunday 6 Dec: all six jobs, thin

One job per block, each finished only when its first two scenarios pass 3 of 3 in a job close run.

| When | Job | Minimum that counts |
|---|---|---|
| 09:00–11:00 | 1. Remember | `nsit note` with approval and rewrite; session-start digest with the title list; trigger match on the prompt. Scenarios 1.1, 1.4, 1.7, and E.1, E.2 in the empty folder. |
| 11:00–13:00 | 3. Scope | Path match in PreToolUse for Read, Edit, Write and Bash; once per session; rules file with `paths:` for lasting scoped rules. Scenarios 3.1, 3.2, 3.6. |
| 14:00–16:00 | 2. Expiry | Date, branch-merged and path conditions; end at session start; path anchors; no-git fallback. Scenarios 2.1, 2.2, 2.4, E.5. |
| 16:00–18:00 | 6. Block | Guards for commands and paths; break count; deny with the full reason; lift by end condition. Scenarios 6.1, 6.2, 6.4, E.4. |
| 18:00–20:00 | 4. Failures | Failure signature; pairing with a later success; lesson note; first delivery of the known-failing command in the style the spike chose. Scenarios 4.1, 4.3. |
| 20:00–21:30 | 5. Clean | Topic replacement; in-place rewrite of the recorded line; duplicate refusal; creating `CLAUDE.md` where there is none; every write announced. Scenarios 5.1, 5.2, 5.6, E.3. |
| 21:30 | `./check`, commit locally. | All six jobs have at least two green scenarios. |

If Sunday ends with a job still red, Monday morning goes to that job and the day's deepening shrinks.

## Monday 7 Dec: secrets hard, then depth

| When | What | Done when |
|---|---|---|
| 09:00–12:00 | Secrets: the exact-value list from env files, credential-style JSON files and the environment; all shape families; credential turns and fingerprints; drop on hit; the re-scan; the guards on the model's own writes. All eleven secrets scenarios, plus an engine suite of strings that must pass and strings that must not (generated, never written into the repo), which also counts wrongly dropped notes. | S.1 to S.11 green 3 of 3. |
| 13:00–15:00 | The extractor backstop (if the spike decided it in): prompt read from the transcript in memory, hard time limit, the three recursion guards, validation of its output, the switch. R.11 on a marketplace install in a throwaway home folder. | 1.6 green in three wordings; R.5 and R.11 green. |
| 15:00–17:30 | Depth on the jobs most likely to be scored on an edge: the complaint-to-guard path (6.9), lifting by the person's words (6.5, 6.6, 2.7), Bash routes and flag spellings (6.3), recall beyond the digest (1.8), stale hand-written lines and same-turn repair (2.4, 2.5), lesson self-retirement (4.5), `CLAUDE.md` line replacement for a failing command (4.2). | Those scenarios green. |
| 17:30–19:30 | Robustness scenarios R.1 to R.12; a Linux container run; both Python ends (3.9 and the newest). | Green, or a written known limit. |
| 19:30–21:30 | The long project run, read with the reader's eyes. Fix what reads badly: reasons that fit any project, missing origins, a store that looks like a pile. Then the trimmed default run overnight if usage allows. | The reader-rubric check passes on every note. |
| 21:30 | `./check`, commit locally. | |

## Tuesday 8 Dec: extensions until noon, then hand-in

| When | What | Done when |
|---|---|---|
| 09:00–10:00 | Read the overnight run. Fix regressions only. | Every scenario 3 of 3. |
| 10:00–12:00 | Extensions, in order, stopping at noon wherever that falls: (1) teammate sharing: ignore check, index rebuild after a merge, "new since your last session, recorded by …" in the digest, scenario T.1; (2) repeated failure becomes an instruction; (3) retire idle items; (4) `nsit verify`. Replay is attempted only if the first four are done by 11:00. | Each has one green scenario and a line in the README. |
| **12:00** | **Feature freeze.** | |
| 12:00–14:00 | The review skill; README. Near the top: what it does, and **"Needs: Python 3.9 or later (`python3` on PATH). Nothing else."** Then: how to install it (the marketplace line and the `--plugin-dir` line); what it writes and where; what it does without asking (the one approved command, the `CLAUDE.md` line, the first refusal if kept) and how each is announced; every model call and that there is no other network call; sharing with a teammate (commit `.claude/memory/`, what travels, what a teammate without the plugin still gets); the name written to notes and how to turn it off; known limits. Fill in the owner name in the marketplace file. | `./check` shows no FAIL. |
| 14:00–15:00 | Fresh-checkout test: clone the repo to a new folder, validate, install from the marketplace file, run two scenarios by hand, one of them in an empty folder. | It works from a clean clone. |
| 15:00–17:30 | Demo video, up to 3 minutes, on a project of your own, no client code: a decision coming back with who, when and why; a freeze that ends by itself; a rule broken twice and then blocked; a search for the planted token finding nothing; **a teammate's clone with another name picking up the same memory and the same block**; where each thing was written. Record, trim, upload, test the link signed out. | Link works. |
| 17:30–18:30 | Read the whole work log for private details; the last suite run (trimmed default twice, or the full matrix: your choice then); `./check`; commit and push; confirm `main` on GitHub is the commit you tested; make the repo public if the hand-in needs it ("You can keep your repository private until you submit"). | Pushed. |
| 18:30–20:00 | Submit in the hackathons app: plugin folder, "does `./check` pass", "does your plugin call a model or the network" (answer from the README), the video link. | Submitted. |

## Wednesday 9 Dec

Spare time until 09:00 for a broken link or a failed push. No code changes: `main` at the deadline is what is scored, and a late fix that breaks the plugin cannot be undone without rewriting history.

## What gets cut first if time runs short

1. Replay extension.
2. `nsit verify`.
3. Idle-item retirement.
4. Same-turn repair (2.5) and dependency or symbol anchors.
5. The Linux container run (state it as untested in the README).
6. Teammate extras beyond what the design gives for free (the "new since" digest line; the README paragraph and the video segment stay).

Never cut: the secrets scenarios, the default-mode run of every job, the empty-folder scenarios, the fresh-checkout test, the freeze.
