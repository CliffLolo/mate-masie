# Token run read; holds measured on 200 messages; "Said by" can no longer be nobody

**Their words:**

> I ran python3 tests/installed.py in a token shell and have revoked the token. Read tests/results/installed.json. On screen: F1 and F2 both kept the decision under a token-only login (F1 held once, F2 not held), the install and both R.10 scenarios passed, and F1 on the installed copy kept the decision, held once. The record at the top showed a hook is not given CLAUDE_CODE_OAUTH_TOKEN. The token work is finished.
>
> You compacted while idle again. Re-read docs/design.md, docs/plan.md and docs/test-plan.md before going on.
>
> Two things from your last report:
>
> 1. How often a person will see "Stop hook reported a problem". The long run held 1 turn in 10. But your earlier measurement had the flag firing on 27 of 100 ordinary messages, and on an ordinary message the agent records nothing, so that turn would be held. Tell me how many of those 100 ordinary messages would be held as built, and how many of the 100 worth-keeping messages a hold could rescue. Then propose a stricter rule for when to hold, with both numbers, so I can choose. My leaning: the agent path is 18 of 18, so a hold should be rare and aimed at the cases that need it, such as a note command that did not run.
>
> 2. In your on-screen example, the model's note block for "Never deploy on Fridays" had "Said by: nobody". A person said that. Check what the saved note says, and make sure a held turn or a note block can never record a person's rule as said by nobody.

**What I did:**

- They told me they ran `python3 tests/installed.py` in a token shell and revoked the token. I read `tests/results/installed.json`: it agrees with what they saw (F1 kept, held once, with `--plugin-dir` and on the installed copy; F2 kept from the reply, not held; install steps, 1.1 and E.2 passed; hooks are not given the token variable).
- I re-read `docs/design.md`, `docs/plan.md` and `docs/test-plan.md` in full.
- I wrote `tests/measure_holds.py` and played each of the 200 unseen messages as one small-model session (200 sessions). Result: the agent recorded 100 of 100 messages worth keeping by itself; 27 of 100 ordinary messages were held; no hold kept anything. I worked out the same run under three stricter rules and recommended one (hold only when the note command was tried and did not run). I did not change the rule: they asked to choose.
- "Said by": I could not open the saved note of the try shown on screen (passing tries keep no evidence) and said so. I fed the note command other wordings and found that "nobody named", "no one was named", "anonymous" and similar were saved as given. I fixed that in the note command's code (one function, used by the command, the held turn and the reply block), changed the form's wording from "the word nobody" to "the words not named", and kept the plugin's own lesson line as the only "nobody" line. I added engine tests and a check in scenarios H.1 and H.1b.
- I played 1.1, 4.1, 6.9, E.2, H.1 and H.1b once each after the wording change (12 small-model sessions, all pass), then H.1 and H.1b three times with the new check (6 sessions, 3 of 3 each). One run before that (8 sessions) failed only because my new check lacked an import.
- 126 engine tests pass on Python 3.15 and 3.9 here and in both Linux containers. `./check` says "All good."
- I updated the README (the 27-of-100 measurement; the token-only login is now seen), design section 32, the plan and the test plan, and committed locally. Nothing was pushed.
- About 226 small-model sessions this turn; none on the default model.

**Files changed:**

- `solution/engine/main.py`, `solution/engine/fallback.py`
- `tests/engine/test_engine.py`, `tests/scenarios.py`, `tests/measure_holds.py` (new)
- `tests/results/holds.json`, `tests/results/run-said-by.json`, `run-said-by2.json`, `run-said-by3.json` (new), `tests/results/installed.json` (from their run), `tests/results/without-plugin.json`
- `README.md`, `docs/design.md`, `docs/plan.md`, `docs/test-plan.md`
- `.worklog/2026-12-07T033101Z-holds-measured-said-by-fixed.md`

**Where it stands:** waiting for them: which rule for when to hold a turn (A as built, B only when the note command did not run, C or D in between; and under B, whether a project that refuses every shell command gets any hold). The "Said by" fix is done. Still open after that: a three-try default-model run of everything, the README's install line, the video.
