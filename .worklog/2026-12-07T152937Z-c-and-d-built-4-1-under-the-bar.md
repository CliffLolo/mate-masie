# C and D built; the safety scenario is clean; 4.1 on the default model is under the bar, so I stopped

**Their words:**

> D together with C. I chose fix 1 on a cost that was wrong, and the stop rule caught it. A job 4 that never learns is not what I hand in, and going back to A means a wrong line in CLAUDE.md in one rehearsal of two. D keeps the reason for fix 1: code asserts nothing it cannot know, and the agent, which has just read the output, decides.
>
> 1. Build C and D, with engine tests. In D the code writes nothing by itself: the lesson and the CLAUDE.md line change only through the note command the agent runs. Word what the agent is told so that it runs that command only if the test command really worked, and otherwise does nothing and says nothing about it.
>
> 2. D can go wrong in one way: the agent records a command that failed. Test exactly that before anything else. Add a scenario built from rehearsal 1: the test command named in CLAUDE.md does not exist, and the obvious second command runs and fails. It passes when no lesson names a failing command as the one that works, and the line in CLAUDE.md is either unchanged or names a command that really passes. The check finds that out by running the named command itself in the test project, not by reading the session. Play it five times on the default model and three times on the small one, interactively. If a wrong line is written even once, stop and report. I would then take C alone.
>
> 3. If 2 is clean: 4.1 and 4.3 three times on each model interactively, the long project once on the default model, every job 4 and job 5 scenario once headless on the small model, and the engine tests on both Pythons and in both Linux containers. If 4.1 is under 3 of 3 on either model, stop and report.
>
> 4. Separately, after 1 to 3: add the one sentence you proposed for a complaint turn. When the agent cannot name the command or file change that broke the rule, it asks the person and writes no guard from a guess. A broad guard written from a guess refuses honest work. Then play 6.9 three times on the default model interactively. If it is under 3 of 3, take the sentence out and report.
>
> 5. Rehearse scene d twice. Update docs/video-script.md, the README's job 4 row and known limits, and the design, plan and test plan. Run ./check, commit, push and report.

**What I did:**

- Step 1: I built C (the exit status a line prints itself is read) and D (when the result is hidden, the agent is told once how to record the pair, only if the command really passed; code writes nothing; the note command recognises the offered pair, sets the source and corrects the command in `CLAUDE.md`). I replaced two engine tests and added seven. 140 engine tests pass on both Pythons and in both Linux containers. Committed and pushed.
- Step 2: I added scenario 4.8, whose check runs every command a lesson or the `CLAUDE.md` line names in the test project. Interactive: 5 of 5 on the default model, 3 of 3 on the small model, no wrong line. I also played it twice on the plugin as it was at `e5985d6` to see that the check can fail: it failed both times, with a failing command written into `CLAUDE.md`.
- Step 3: 4.1 interactive: 3 of 3 on the small model, 1 of 3 on the default model. 4.3: 3 of 3 on each. Long project on the default model: 16 of 16. 4.1, 4.8, 4.3, 5.1, 5.2 once headless on the small model: all pass. I read the default model's 4.1 evidence: the agent recorded the lesson in two of five offers; in one try it declined in both sessions and said why (the history shows the test script was just removed, which is how my fixture is built).
- 4.1 is under 3 of 3 on the default model, so I stopped. I did not do step 4 (the complaint sentence and 6.9) or step 5's rehearsal of scene d.
- I updated the README (job 4 row, the known limit with these numbers), design section 39 with three ways on, the plan, the test plan and a note in the video script. Committed and pushed.
- Sessions this turn, all interactive unless said: default model about 34 (4.8: 5, plus 2 on the old plugin; 4.1 and 4.3: 9; long project: 9; starts); small model about 20 (4.8: 3; 4.1 and 4.3: 9; headless: 8).

**Files changed:**

- `solution/engine/lessons.py`, `solution/engine/main.py`
- `tests/engine/test_engine.py`, `tests/scenarios.py`
- `tests/results/interactive-d-48-default.json`, `interactive-d-48-small.json`, `interactive-48-on-older-plugin.json`, `interactive-cd-4-default.json`, `interactive-cd-4-small.json`, `interactive-cd-long-default.json`, `run-cd-jobs45.json` (new), `tests/results/without-plugin.json`
- `README.md`, `docs/design.md`, `docs/plan.md`, `docs/test-plan.md`, `docs/video-script.md`
- this entry

**Where it stands:** stopped, waiting for them. C and D are on `main`. No wrong line in 8 tries built to provoke one; 4.1 on the default model is 1 of 3 because the agent does not always agree to record. They need to choose: keep it as it is, let me change 4.1's fixture so its history does not show the script being removed and replay, or reword the offer. Steps 4 and 5 are not started.
