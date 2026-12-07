# README: seven changes asked for after a judge's read

**Their words:**

First message:

> ./check printed one WARN at the last commit and you did not read it. Run ./check again, show me the WARN line in full, and tell me whether it needs a fix. Do not change any code or docs yet. The work-log entry and its commit are fine.

Second message:

> The WARN is settled. I have read the README as a judge would. It covers what the kit asks for, and I want seven changes to it. Docs only: no code changes.
>
> 1. After the opening paragraph, add one real note from docs/examples/long-project, exactly as written, with a one-line lead-in. Pick the one that best shows why, who said it, where it applies and when it ends. If its "Said by" line is the no-name sentence, say in the lead-in that a name appears there when git has one. A reader should see what the plugin keeps before reading how.
>
> 2. Add one or two sentences on how a person uses it: there is nothing to learn and no command to type. You state decisions as you normally would, and you lift a block or end a rule by saying so.
>
> 3. Move the "Tested on 7 Dec…" paragraph out of Install and into Tests. Install keeps only the ways to install.
>
> 4. In Tests, add the headline result of the three-try run, stated honestly: 58 scenarios, three tries each, interactive, default model; 55 passed 3 of 3 in the run; in replays afterwards, S.4 passed 3 of 3 on both models after one plugin fix, and 6.9 and R.9 passed 3 of 3 after their checks were corrected. Check those figures against the test plan before you write them.
>
> 5. The teammate paragraph says "Played once as a scenario… 3 of 3". Say what was actually played.
>
> 6. Add a short section, "Beyond the six jobs", listing each extension that is built and has been played, one line each with its scenario. Nothing that is not built.
>
> 7. Check that every link in the README points to a file that exists in the repo. I am not sure docs/challenge-brief.md does.
>
> Then run ./check, commit, push, and show me the changed parts of the README in your report.

**What I did:**

- First message: I ran `./check` again. It printed no WARN on the committed tree, so I could not show the line. I read the script and said what I believe it was (a work-log entry written but not yet committed when I ran it), marked as inferred, and that it needs no fix. I changed nothing, and wrote no entry for that reply; it is recorded here.
- Second message, README only:
  1. Added the note about `legacy/billing` from the example project, copied from the file, with a lead-in that says a name appears in `Said by` when git or the message gives one.
  2. Added two sentences on use: nothing to learn, no command to type.
  3. Moved the "Tested on 7 Dec" paragraph from Install to Tests, and added that the repository was private when it was tested.
  4. Added the three-try run's result to Tests after checking the figures against the test plan (58 scenarios, 240 sessions, 169 of 174 tries, 55 scenarios 3 of 3; S.4, 6.9 and R.9 in replays).
  5. Rewrote the teammate sentence to say what T.1 plays, its results on each model and runner, and what is only an engine test.
  6. Added "Beyond the six jobs" with five lines, each naming its scenario.
  7. Checked the five links: every target exists and is tracked by git, `docs/challenge-brief.md` included.
- I ran `./check`, committed and pushed. No code changed; no model session.

**Files changed:**

- `README.md`
- this entry

**Where it stands:** done. Next with them: making the repository public, the video, the hand-in.
