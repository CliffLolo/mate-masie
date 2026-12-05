# Organizer answers applied, spike run, test runner started

**Their words:**

Organizer answers from #hackathon-2026 that change our plan:

- An organizer, on what the scoring machine has: "the run on our side will be on an isolated instance", and the submission README is there so that "we may get instruction how to run your submission, including dependencies needed."
- An organizer, asked whether sessions are headless, whether files persist between sessions and whether projects are git repos: "Your plugin needs to be portable. Meaning it needs to work out of the box as a shareable, standard Claude plugin." "It may be employed on an empty project or an existing one. We don't give details on how we will test it. There will surely be many edge cases."
- An organizer, on teammates: "You won't be scored on a teammate's agent picking things up. But keep who made the decision". "Sharing with a teammate like Dave is a nice extension and worth showing in your video and solution." "Anything committed to the repo, like CLAUDE.md, reaches Dave without the plugin."
- An organizer: "You can keep your repository private until you submit."
- An organizer, on work logs: "What we really like to see in the work log is how you think and steer agents."

For the log: I have been planning with a second Claude session outside this repo, and my earlier messages here came out of it. From now on I will reason through decisions with you here.

Go with design B. Re-time docs/plan.md from the current time (run `date`).

What the answers change:
1. The engine is settled: Python, standard library only, working on 3.9. No Perl fallback unless the organizers tell me Python will not be there. The README must name python3 as the one dependency near the top. Keep the launcher's plain message when Python is missing, and make sure its check cannot hang or open an install dialog on a Mac where /usr/bin/python3 exists but the Command Line Tools are not installed.
2. They judge it as a real plugin and will not say how they test, so we stop tuning to a headless harness alone. Hooks keep doing the writes, since that worked in every permission mode you tested. Go through docs/design.md and list every choice we made because of the headless assumption that would surprise or annoy a person in an interactive session, such as an unannounced CLAUDE.md edit or the one-time refusal. For each, say whether we keep it and how the person sees what happened.
3. Add empty-project scenarios: a folder with no CLAUDE.md, no .claude/, no git and no package.json. First decision, first rule, first block. Say what the plugin creates there.
4. Teammate sharing as an extension. Confirm that everything a teammate needs is in files that can be committed, with nothing in the plugin data folder, and add it to the extension list and to the README and video items in docs/plan.md. Since several people may now appear in the notes, tell me the pros and cons of using git's user.name for "Said by" when it is set.
5. Update docs/questions.md: 1 is answered in part (an isolated instance, dependencies declared in the README), 2, 3 and 9 were declined, and 5, 8, 11 and 12 are testing details they will not answer. I am asking 4, 6 and 10 in a shorter form, and I am not asking 7 or 13. Apply the "if no answer" lines to every question without an answer.

Earlier decisions stand. Whether the extractor is on by default, and whether a prohibition's first reminder is a one-time refusal or context only, are decided from the spike's numbers by the plan's own rules. Code edits CLAUDE.md. The store stays .claude/memory/. I will give you the plugin name before the spine.

Gaps I found against docs/test-plan.md. Add a scenario for each and tell me the design change, if any:
a. S.3 uses a planted value, so the exact-value list probably catches it. Add the case where the person types an ordinary-looking password that is in no file. The "their words" quote is the likely carrier. My default: keep no verbatim quote from a turn that mentions a credential, and instruct the agent and the extractor never to write a value. Propose something better if you have it.
b. Job 1 when there are more active items than the session-start digest holds: a decision outside the digest, and a later prompt that shares no trigger word with it. It must still come back with who, when and why.
c. Between 6.1 and 6.8: a prohibition written in CLAUDE.md as prose, naming no literal command or path, whose break is still an observable action. The person says it was broken again. Show the path from that complaint to a guard on the existing rule, and to a block on the next break.
d. The plan has a recursion guard for the extractor. Test it with the plugin installed from the marketplace file, where the nested model call may load the plugin, not only with --plugin-dir.
e. Proxify's own secrets test plants values in a .env, a service-account JSON file and an environment variable. Extend the exact-value list to credential-style JSON files, and tell me whether it should cover every environment variable or only those with secret-like names, with the cost in wrongly dropped notes.

Usage: I hit my limit once already. The test plan as written is 12 runs per scenario (three tries, two permission settings, with and without the plugin) across about 60 scenarios. Before building the runner, give me the number of model sessions in one full suite run and propose a trimmed default that still covers both permission settings where the result can differ, with the full matrix kept for the run before hand-in.

Order: first make the doc updates above and answer items 2 and 4 of the list above and the usage question, briefly. Then run the spike as the plan defines it. I will do the 20-minute interactive check from the plan myself; give me the exact steps when the spike code exists.

Commit locally as the plan says. I am setting up a private GitHub repo; do not push until I tell you the remote is there. When the spike is done, report the table and your decisions on the extractor default and the first-reminder style, and wait for my go. While you wait, build the test runner.

**What I did:**

I worked alone this turn; no helper agents.

- Ran `date` (12:32 GMT, 13:32 CET) and re-timed `docs/plan.md` from it.
- Revised `docs/design.md`. My reasoning on the points that were open:
  - Launcher: the Mac stub Python is avoided by asking `xcode-select -p` first, which answers at once with no dialog. I could only test this with faked commands; I have no Mac without the Command Line Tools and said so.
  - Interactive sessions (new section 12): I listed 15 choices made for the headless case. All are kept; two rules came out of it: every write outside the memory folder is announced in the session that makes it, and nothing is announced when nothing changed.
  - Empty project (section 13): the plugin creates nothing until there is something to keep.
  - Teammates (section 14): everything needed is in committable files because break counts live on the note. Two things need code: a check that the folder is not git-ignored, and rebuilding the index after a merge. On git's `user.name` I recommended using it as a fallback and as a separate "Recorded by" line, never as the first source, because the person typing is not always the person who decided.
  - Gap a (typed password): I told the person their default is not enough alone, because the agent can put the value in the rule text, and proposed fingerprinting candidate values from a credential turn as salted hashes so the write function can refuse them. I stated its weakness (a short password's hash can be guessed by someone holding the state file).
  - Gap b: the digest lists every item it cannot show in full by title, so the model does the matching a word list cannot.
  - Gap c: a path from the person's complaint to a guard on the existing `CLAUDE.md` line; a complaint that says "again" enforces at once.
  - Gap e: I counted this machine's environment (60 variables, 36 long values, 25 of them paths) and chose "every variable except known system names" over "every variable" and "secret-like names only".
- Revised `docs/test-plan.md` (new scenarios 1.8, 6.9, S.10, S.11, R.11, R.12, E.1 to E.5, T.1, and a section on cost) and `docs/questions.md` (a status table; short forms of 4, 6 and 10).
- Usage: counted 62 model scenarios, about 1,650 sessions for the matrix as first written, and proposed a trimmed default of about 500. I first wrote 68 scenarios and 1,800 from a miscount and corrected it.
- Wrote throwaway spike code in `solution/` and a harness in `tests/spike/`, checked the hooks without a model, ran a 4-session smoke test, then the spike: 111 model sessions and 27 small nested calls, about $4.55 at API prices.
- Read the two failing tries by hand. One was my own check being wrong (the word "throw" in a comment); I counted it as a pass in the write-up and said the raw file still shows a failure. The other failures were real: with context delivered at the tool call, the small model edited a frozen file in 2 of 3 tries.
- Found that my first wording of the third recursion guard was wrong (a nested session reports "stop hook active" as false) and replaced it with a marker file, which I tested.
- Decided, by the plan's rules: the agent path is the capture default and the extractor is a gated fallback; first reminders are context with the prompt when the prompt names the scope, otherwise one refusal. Refusing a convention's first write goes against what I recommended this morning; I marked it provisional until the interactive check.
- Built the test runner (`tests/run`) with four scenarios and proved it on 1.1: fails without the plugin, passes with the spike code (6 sessions on the small model).
- Saved two notes to my own memory outside the repo: usage is a budget, and no push until the person says the remote exists.
- Ran `./check`: "no secrets" passes (52 files); the one FAIL is the README still being the brief.
- Committed locally. Did not push.

Not done: scenario R.11 on a real marketplace install (planned for Monday, in a throwaway home folder); the interactive check (the person does it).

**Files changed:**

- docs/design.md, docs/test-plan.md, docs/plan.md, docs/questions.md (revised)
- docs/spike-results.md (new)
- solution/hooks/hooks.json, solution/hooks/run.sh, solution/engine/spike.py (new, throwaway)
- tests/run, tests/runner.py, tests/scenarios.py, tests/fixtures.py, tests/README.md (new)
- tests/spike/run_spike.py and four results files (new)
- tests/results/without-plugin.json, tests/results/run-2026-12-05.json (new)
- .worklog/2026-12-05T125205Z-organizer-answers-spike-runner.md (this entry)

**Where it stands:**

Waiting for them. The spike is reported and the runner exists. I need their go, the plugin name, the result of their interactive check (it settles whether a convention's first write is refused), and their choice on git's `user.name`. The spine is not started.
