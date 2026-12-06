# The token sitting read; 4.1 on Linux traced to an engine fault; R.11 worded honestly

**Their words:**

I ran the token sitting myself in the shell that had the token, and I have revoked the token. For the record: your session did not see the variable because I had stored it in a new window without exporting it.

Read tests/results/installed.json and tests/results/interactive-linux.json and report. What I saw on screen:
- Installed copy: everything ok, and R.11 A, B and C ok. "FAIL R.11 D (every guard removed)" showed one small-model call. Word that honestly in the docs: the plugin did not loop, and the test could not show that it can.
- The marketplace and the plugin were reported as installed at user scope. Confirm that was the throwaway config folder and that my own Claude Code setup was not touched.
- Linux, 8 scenarios, small model, one try each: 7 passed. 4.1 failed after 520 seconds and eight permission prompts, with "session 2 does not start with the failing command (or it was stopped once)".

4.1 is the one that matters. Find the cause from the kept evidence before changing anything, and tell me whether it is something about Linux, something about that container, or a one-off. If you need a second Linux run to be sure, say so and I will create a new token.

**What I did:**

I worked alone this turn; no helper agents. They ran the sitting and revoked the token; I only read the two result files afterwards.

- Read both files and scanned them: no token, no home path, no address.
- Their setup: the script used a throwaway config folder, and I checked their real one afterwards. No file under their plugins folder or settings mentions the marketplace or the plugin. Two data folders named after the plugin are there; I checked their dates (5 Dec) before saying they are from my earlier runs.
- 4.1: read the kept evidence first, as they asked. The lesson had been learned a session late because the working command sat behind an `ls` in one compound shell line, and my code read only the first command of a line. Before changing anything I replayed that session's recorded lines through the engine on the Mac and got the same result, which is what lets me say it is not Linux and not the container. Then I fixed the engine and built the test from the recorded lines. 4.1 after the fix on the Mac: 3 of 3 headless, 3 of 3 interactive. I told them no second Linux run is needed for this.
- R.11: wrote it as they asked (no loop; the test could not show that it can fail). Reading the file I found something they had not seen on screen and that weakens R.11 further: in all four variants the decision was not kept, and my script had not recorded why. I said plainly that I do not know whether the nested call failed or found nothing, and that the first would also explain variant D. The script now records the Stop hook's words.
- While adding tests I found that a helper in my lesson tests was named `fail` and had been hiding unittest's own failure method for that class; renamed it.
- 118 engine tests pass on Python 3.15 and 3.9 here and in two Linux containers.
- Model sessions this turn: 18 on the small model (12 headless, 6 interactive).
- Updated the README's limits to say what was and was not seen on Linux and with an installed copy.
- Committed locally. Did not push.

**Files changed:**

- solution/engine/lessons.py
- tests/engine/test_engine.py, tests/installed.py; tests/results/ (installed.json and interactive-linux.json from their run; two new run files)
- README.md; docs/design.md, docs/plan.md
- this entry

**Where it stands:**

Done as asked. One open question for them: whether to make a second token for one more R.11 run. Not needed for 4.1.
