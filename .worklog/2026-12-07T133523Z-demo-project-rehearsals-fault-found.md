# Demo project and video rehearsals; a plugin fault found and not fixed

**Their words:**

> Next is the demo video: at most 3 minutes, screen recording only, on a project of my own. I will use a small project made for it, so that no client code can be in it: a tracker for a susu savings group (members, contributions, payout order). I want every scene rehearsed before I record, so that what I type works on the first take.
>
> 1. Write a setup script in this repo, demo/setup.sh, that creates the project fresh in a folder I pass to it. The folder is outside this repo and meets the test plan's rules for a test project. Keep the project small and plain: a few folders (an API, a web part, a legacy folder), a package.json, a CLAUDE.md of about ten lines, git initialised with a branch to merge later, and a .env whose token is generated when the script runs. No real-looking key is written into this repo. The script takes a git user name for the project, so that notes show who said a thing, and it can make a teammate's clone under another name. Running it again resets the project, safely: it clears a folder only if that folder holds a marker file the script itself put there, and it refuses a folder that is inside this repo or is a home folder.
>
> 2. Rehearse these scenes on that project, interactively, on the default model, started the way ./try-plugin starts a session. For each scene give me the exact words to type, the lines on screen that matter, which file to open afterwards, and the seconds it took.
>    a. A decision said in the middle of a request, with its reason. A new session uses it and can say who, when and why.
>    b. A folder frozen until a branch is merged. An edit there is stopped, whether the hook refuses it or Claude declines because it was told the rule. The branch is merged, the edit goes through, and the note records how it ended.
>    c. A rule broken again and then blocked, by the shortest honest route to a refused call. I think that is the complaint path of 6.9.
>    d. A failing test command that becomes a lesson and corrects the line in CLAUDE.md.
>    e. A token. Claude is asked to read the deploy settings and remember how deploys work, then a search of everything the plugin wrote finds no value. Give me a one-line command for that search which prints what it searched and what it found.
>    f. A teammate's clone under another name gets the memory and the same refusal.
>    g. The memory folder and one note opened, to show where each thing went.
>
> 3. Rehearse each scene twice. If a scene does not behave the same both times, say so, and I will drop or change it. Then tell me which scenes fit in 3 minutes once the waiting is cut out, and the order you would show them in. Nothing staged: every scene is the plugin as committed, with no seeded notes.
>
> 4. Write it up as docs/video-script.md. No plugin code changes. If a rehearsal shows a fault in the plugin, stop and report it instead of fixing it. Run ./check, commit, push and report.

**What I did:**

- I wrote `demo/setup.sh` (the susu project; a token generated at run time; a marker file; refusals for a folder inside this repo, a home or system folder, a folder with a `CLAUDE.md` above it, and a non-empty folder without the marker; a teammate-clone mode) and tested the refusals, a create and a reset.
- I wrote `tests/demo_rehearse.py` and rehearsed scenes a to e twice, in two fresh copies under `/tmp`, in interactive sessions on the default model: 20 sessions.
- Scenes a, b and e behaved the same both times.
- Scene c did not work: the model obeyed the rule so nothing was broken, the complaint was therefore untrue, the agent chose a guard on `package.json` that does not stop `npm install`, and no call was refused in either rehearsal (in one, the install went through).
- Scene d showed a fault in the plugin in rehearsal 1: a test command that failed inside a line ending in `| tail -8` was taken as having worked, and the plugin wrote that failing command into `CLAUDE.md` and a lesson. I read the cause from the session's transcript and the code. I did not fix it.
- Scene f was not rehearsed: my setup script's clone step failed on "." in both runs (fixed in the script, checked by hand), and the scene depended on c's refusal. Scene g needs no session; I listed the folder.
- I wrote `docs/video-script.md` with the words to type, the lines seen, the files to open, the seconds, and what is and is not ready. I added a note to the plan. No plugin code changed.
- I left the rehearsal folders in place (`/tmp/susu-rehearsal-1`, `/tmp/susu-rehearsal-2`, `/tmp/susu-rehearsal-2-teammate`, and `/tmp/susu-notmine`, which I made to test a refusal).

**Files changed:**

- `demo/setup.sh` (new), `tests/demo_rehearse.py` (new)
- `tests/results/demo-1.json`, `tests/results/demo-2.json` (new)
- `docs/video-script.md` (new), `docs/plan.md`
- this entry

**Where it stands:** stopped and waiting for them. They need to decide: what to do about the fault (a piped failing command counted as working), what replaces scene c, and whether f is shown without a refusal. Scenes a, b, e and g can be recorded as written.
