# Second token run prepared: the --plugin-dir case added; the fallback says when its call failed

**Their words:**

Yes. I will make a second token and run the script myself in the token shell, as I did today.

Before I do, add one case to it: the fallback under a token login with the plugin loaded by --plugin-dir, the way try-plugin and the organizers run it. The scoring account may be logged in by a token or key in the environment, not a keychain. If the nested small-model call cannot log in that way, the fallback is dead in the mode we are scored in, installed or not. That is a possibility I want ruled out, not something I have seen.

Make the script print, for each variant, what the Stop hook said and whether a decision was kept, and end with the same "done" line. Keep it to the Mac, no container. Then give me the exact command to run.

**What I did:**

I worked alone this turn; no helper agents.

- Added their case as the script's first step. To make it test a token login and nothing else, it runs in a config folder of its own that holds no login, with `--plugin-dir` and the try-plugin flags.
- The script now prints, for each fallback case, the Stop hook's words and whether the decision was kept, and ends with the "done" line. Mac only.
- While doing this I saw why the first run was unreadable: a nested call that comes back as an error was reported on screen as "found nothing to keep". I changed the engine to say the call did not succeed, with an engine test.
- Checked the new case's logic with this Mac's ordinary login (it keeps the decision), and dry-ran the whole script with a made-up invalid value (every case fails, as it must). I restored their real result file after the dry run.
- 119 engine tests pass on Python 3.15 and 3.9.
- Model sessions this turn: 1 real small-model session and its nested call; the dry run's calls failed at login.
- Committed locally. Did not push.

**Files changed:**

- solution/engine/extractor.py
- tests/installed.py, tests/engine/test_engine.py
- docs/design.md
- this entry

**Where it stands:**

Waiting for them to run the script with a new token and tell me; I then read `tests/results/installed.json`.
