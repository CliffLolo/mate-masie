# The offered lesson recognised by its failing command; safety and replays clean; scene d in the video

**Their words:**

> Mend it the first way: recognise by the failing command. A lesson whose source line says a person said it, when no person did, is the kind of error I will not leave in a note. And offering nothing when the command had to be cut loses the lesson.
>
> 1. When the agent runs the note command for a pair the plugin offered in this session, and its working command starts with the offered one, keep the note the way rehearsal 1's was kept: the command-result source line, treated as a lesson, and the line in CLAUDE.md corrected, here with the command the agent wrote. That command goes through the same secrets filter as any note, and a command the filter refuses changes no line. Add engine tests from rehearsal 2's recorded lines.
>
> 2. Safety first, as before: 4.8 five times on the default model and three times on the small one, interactively. If a wrong line is written even once, stop, take the change out with a new commit, and report.
>
> 3. Then 4.1 three times on each model interactively, the job 4 and job 5 scenarios and every secrets scenario once headless on the small model, the long project once on the default model, and the engine tests on both Pythons and in both Linux containers. Then scene d twice.
>
> 4. A time limit. The freeze is today at 12:00 CET. If 1 to 3 are not finished and clean by 11:00 CET, take the change out with a new commit, never a rewrite of history, leave the README's known limit as it is, and report.
>
> 5. Video: scene d goes in only if both rehearsals now give a correct lesson in the file: the right source line, a command that passes, and CLAUDE.md corrected. Otherwise round two's scene c takes the spare time. Update docs/video-script.md with the final order and the total time. It must come in under 3 minutes with a margin, so say what to shorten if it does not. Update the README. Run ./check, commit, push and report.

(This message arrived as pasted text.)

**What I did:**

- I built the mend in the note command (`offered_working_command` in `solution/engine/main.py`) with four engine tests, one of them from rehearsal 2's recorded shell lines and note. 144 engine tests pass on Python 3.15 and 3.9 and in both Linux containers. I committed and pushed it before any replay.
- I played 4.8 interactively, five times on the default model and three on the small one: no wrong line; nothing was written in any try.
- I played 4.1 three times on each model interactively (3 of 3 each), the long project once on the default model (16 of 16), and 4.1, 4.9, 4.8, 4.3, 5.1, 5.2 and the 14 secrets scenarios once headless on the small model (all pass).
- I rehearsed scene d twice in fresh projects and ran each lesson's command myself in its project: both exit 0, both lessons have the command-result source line, and line 8 of `CLAUDE.md` is corrected in both.
- All of this finished about 02:30 CET, before the 11:00 limit, so the change stays.
- I updated the video script (scene d in; final order a, b, d, e, f, g; 180 seconds by my estimates, with what to shorten), the README's known limit, the design (section 41), the plan and the test plan. I wrote down one thing I am not claiming: an agent can still record the shortened command the offer names without having run it in that form.
- Sessions used: default model 5 + 6 + 9 + 2 = 22; small model 3 + 6 + 30 = 39.
- I left two more folders in place: `/tmp/susu-rehearsal-7` and `/tmp/susu-rehearsal-8`.

**Files changed:**

- `solution/engine/main.py`, `tests/engine/test_engine.py`
- `tests/results/` (new: `interactive-mend-4-8-default.json`, `interactive-mend-4-8-small.json`, `interactive-mend-4-1-default.json`, `interactive-mend-4-1-small.json`, `interactive-mend-long-default.json`, `run-mend-headless.json`, `demo-d-mend-1.json`, `demo-d-mend-2.json`; changed by the headless runner: `without-plugin.json`)
- `README.md`, `docs/video-script.md`, `docs/design.md`, `docs/plan.md`, `docs/test-plan.md`
- this entry

**Where it stands:** done. Waiting for them for the recording, making the repo public, and the hand-in.
