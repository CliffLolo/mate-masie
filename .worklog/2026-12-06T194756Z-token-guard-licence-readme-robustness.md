# Token steps and guard; licence; "all tests" fixed; README draft; robustness rows

**Their words:**

Decision: (b), a token I create. I will not paste the token to you. Before I create it, give me exact steps, checked against `claude setup-token --help` and the docs, so that:
- the token is never typed into this chat or written to any file in the repo;
- it does not land in my shell history;
- a container gets it only at run time, never in an image;
- I know how to revoke it after the deadline on Wednesday.
Tell me also what in our own test records could capture it, and add a check that fails a run if the token's value appears in anything the runners keep.

Also:
- The owner name in the marketplace file is Clifford Frempong.
- Add an MIT licence file in my name at the repository root. That clears the licence part of the validate warning; tell me whether the other part, no README in the plugin folder, matters.
- You removed both guessed changes for 3.3 and say a note with "Applies: all tests" would still be read as the whole project. That is a wrong reading you can see in the code, not a guess. Fix it and cover it with an engine test.
- The limits you found in G.2 go in the README's known limits: a project that denies every shell command cannot end a rule on my word, and the agent's reply may still say it could not record the ending.

Go on with Monday's list while I set up the token.

**What I did:**

- Ran `claude setup-token --help` and `claude auth --help` myself. Two helper agents read the official docs: the first on what the command does, the variable, precedence, validity and containers; the second only on revocation, because the first could not find it. Neither found a documented way to revoke such a token. I report that as it is and did not fill the gap with a guess.
- Token guard. I found that my own refuse list skipped the token's variable, because names starting with `CLAUDE` were treated as the tool's settings; it is now listed by name. The runners redact the value from everything they store, refuse to write a results file that still holds it, and search every file of a try for it. Three engine tests. I also made the interactive runner pass the variable through to the sessions it starts.
- Set the owner name; added the MIT licence in their name and `"license": "MIT"` in the plugin manifest. Ran the stricter validation to answer their README question: it lists the missing licence as the only refusal, takes the README from the repository root without complaint, and warns about a missing icon and undeclared network hosts.
- Fixed the "all tests" reading and covered it with an engine test, on their ground that it is visible in the code.
- Wrote a first README, moved the organizers' brief to `docs/challenge-brief.md`, and put both G.2 limits under known limits. `./check` now shows no FAIL for the first time. The install line still says OWNER/REPO.
- Monday's list: engine tests for the robustness rows that need no model (paths with spaces, corrupt notes and index, a hanging nested call, hook time: median 51 ms over 50 calls).
- 111 engine tests pass on Python 3.15 and 3.9 here and in two Linux containers. Five scenarios played once on the small model as a sanity run (11 sessions): all pass. No default-model sessions this turn.
- Committed locally. Did not push.

Not done: anything that needs the token (R.10's model half, R.11, model sessions on Linux); R.9; the secrets rows not yet played; T.1; the video.

**Files changed:**

- LICENSE (new); README.md (rewritten); docs/challenge-brief.md (the old README, moved)
- .claude-plugin/marketplace.json; solution/.claude-plugin/plugin.json
- solution/engine/notes.py, secretfilter.py
- tests/runner.py, tests/interactive.py, tests/engine/test_engine.py; tests/results/ (one run file)
- docs/design.md, docs/plan.md
- this entry

**Where it stands:**

Waiting for them: to decide whether to create the token given that I could not find how to revoke one, and if so to start my session with it. Work that does not need it goes on.
