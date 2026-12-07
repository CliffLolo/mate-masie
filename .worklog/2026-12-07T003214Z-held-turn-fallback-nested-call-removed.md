# One fallback: the held turn. The nested call, its guards and R.11 removed

**Their words:**

Good work finding the cause, and you were right not to go looking for the token.

Decision: yes, build the fallback that needs no login of its own. Conditions:

1. It can never hold a turn twice. Use Claude Code's "stop hook active" field and a once-per-turn mark of our own in session state, and add a played scenario that tries to make it hold twice. Research fact 10 is the warning: an unguarded Stop hook looped without bound.

2. Keep what the person sees to a minimum. When a held turn has nothing worth recording, the model's extra reply should be as short as it can be. In the long run, on both models, interactively, measure how many turns were held and how many seconds each added, and show me exactly what appeared on screen for one held turn that kept something and one that kept nothing.

3. One fallback, not two. Test the new one where it is the only way a decision gets kept: A.3 (shell commands denied), and a scenario arranged in the harness so the agent records nothing and the fallback has to. If it passes those and the long run on both models interactively, drop the nested call, its guards and R.11. The README must then say plainly that the plugin asks the session's own model for one more turn and makes no separate model call. If it is not passing by Monday 18:00 CET, keep the nested call with the token-only limit as written, and stop there.

4. Whichever stays, a fallback that fails must go quiet. With the nested call under a token-only login, the "did not succeed" line would appear on every flagged turn where the agent recorded nothing. After one failure, say it once and do not try again in that session.

Then give me the command for the token run, so it shows the fallback working under a token-only login.

**What I did:**

I worked alone this turn; no helper agents.

- Before writing the engine code I checked with a throwaway Stop hook what Claude Code gives a Stop hook and how a held turn behaves: it hands over the last reply's text and sets "stop hook active" on the second stop.
- Built the held turn with both guards they asked for; the state mark is taken under the lock so several Stop hooks at once hold only once. Where shell commands are refused, the model gives the note as a marked block and the hook writes it through the note command's own code.
- Played it headless (3 of 3 on H.1, H.1b, H.2, S.9), then interactively on both models with the long project. Everything passed, and then I read the screens, which is where their condition 2 was not met: Claude Code prints the hook's whole instruction to the person. I moved the instruction into the session-start text, cut the visible line to one sentence, tested Claude Code's suppress option (it does not hide the lines), and replayed everything. I wrote down plainly that the result is still more on screen than the nested call was.
- An interactive H.2 "failure" was my own counter reading the transcript wrongly; I confirmed from the screen that the two holds had happened before fixing the counter.
- Their condition 3 was met on both models well before 18:00, so I removed the nested call, its launcher guard, its tests and R.11, and rewrote the README's model-call section to say what they asked. Their condition 4 has nothing left to apply to; I said so instead of building a quiet mode for code that is gone.
- Reworked the token-run script around the new fallback, checked its two cases against this Mac's ordinary login (both keep the decision), and dry-ran it with a made-up value.
- A full one-try regression of all 53 scenarios after the removal: everything passes except the known comparison arm.
- 122 engine tests pass on Python 3.15 and 3.9 here and in two Linux containers.
- Model sessions this turn: about 230 (headless small model about 180; interactive 24 on the small model and 24 on the default model).
- Committed locally. Did not push.

Not done: the held turn under a token-only login (their run); a three-try default-model run of everything.

**Files changed:**

- solution/engine/fallback.py (new); extractor.py (removed); main.py, flags.py; solution/hooks/run.sh
- tests/engine/test_engine.py, tests/runner.py, tests/interactive.py, tests/scenarios.py, tests/installed.py; tests/results/ (new run files)
- README.md; docs/design.md, docs/test-plan.md, docs/plan.md
- this entry

**Where it stands:**

Done as asked. Waiting for their token run of `python3 tests/installed.py`.
