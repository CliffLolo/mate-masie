# Remote in place; install line filled in; fresh-checkout test from the remote

**Their words:**

First message:

> The private remote is there: origin is github.com/CliffLolo/mate-masie and main is pushed. From now on, push after each commit. Never force-push.
>
> 1. Put CliffLolo/mate-masie into the README's install line, in the form the kit's README gives for installing a plugin, and anywhere else that still holds the OWNER/REPO placeholder.
>
> 2. Run the fresh-checkout test from the remote, in a throwaway config folder as you did for R.10, both ways: from a new clone's marketplace file, and by the repo's GitHub name as the README's install line gives it, or its command-line equivalent. Validate the plugin each time. No model session is needed. The repo is private for now, so tell me if a step fails only because of that.
>
> 3. Run ./check, commit, push, and confirm that main on the remote is the commit you tested.
>
> Then stop and report.

Second message:

> I declined that command because it deletes folders whose paths I cannot see. Write the docs and the work-log entry without a delete in the same command. For the temporary folders, either leave them or show me their full paths in a separate delete command so I can read them first. Then run ./check, commit, push, run the fresh-checkout test once more on that last commit as you planned, and report.

**What I did:**

- They told me they made the private remote and pushed `main`. I checked: `origin` is that repository and `origin/main` was at my last commit.
- I put `CliffLolo/mate-masie` into the README's install line in the kit's form (`/plugin install mate-masie --marketplace CliffLolo/mate-masie`), with the terminal form and the two-step form. No other file held the placeholder.
- I ran the fresh-checkout test from the remote both ways, each in an empty config folder, with no model session: a new clone's marketplace file, and the repository's name with the terminal command. Both installed; validate passed; the installed session-start hook answered.
- The validator's one warning was a missing author, so I added an `author` line to the plugin manifest (the name on the licence).
- I ran `./check`, committed and pushed (`6006a6d`), confirmed the remote's `main` was that commit, and ran the fresh-checkout test again on it: both ways pass and the installed commit is the pushed one.
- I then wrote one command that both removed my two temporary test folders (by paths read from a file) and edited the docs. They declined it. Nothing in it ran. I wrote the docs without any delete and left the two folders in place.
- No model session this turn.

**Files changed:**

- `README.md`, `solution/.claude-plugin/plugin.json`
- `docs/design.md`, `docs/plan.md`, `docs/test-plan.md`
- `.worklog/2026-12-07T125507Z-remote-install-line-fresh-checkout.md`

**Where it stands:** done once this entry and the docs are committed and pushed and the fresh-checkout test is run once more on that last commit (its result is in my reply, since it comes after this entry). Two temporary folders of mine are left in `/tmp` for them to decide about. Next, with them: making the repository public, the video, the hand-in.
