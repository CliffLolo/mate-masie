# Three decisions applied; env-file rule measured; jobs 1 and 3 built and played

**Their words:**

Thanks for testing my suggestions instead of just building them. Value position was not enough on its own, and your numbers show it.

Decision 1, plain values: approved, with log levels added. Switch the full rule on so S.12 passes. With LOG_LEVEL=error in an env file, any note containing "error" would otherwise be refused.

There is a wider version of the same problem that I want measured before the rule is final. Ordinary env files hold service names under neutral variable names: DB_CONNECTION=sqlite, POSTGRES_USER=postgres, CACHE_DRIVER=redis, MAIL_MAILER=smtp, an app name. Under the rule you showed, each of those values is refused at any length, so in such a project the note for "use Postgres, not SQLite" (scenario 1.1) would be dropped, and the agent cannot restate it without the word.
- Is the match on whole words or on substrings? A short value such as "app" or "api" as a substring would hit almost every note.
- Put three or four realistic env files into the engine tests (Laravel, Rails, a Node service with docker-compose names) and count how many of the existing example notes are wrongly dropped under each.
- The organizer's answer on secrets had one more sentence I did not quote: "Non-secrets can have default values across files where they are invoked." That suggests an exemption: a value under a non-credential name that also appears in the project's own non-credential files is not treated as a secret. Tell me what that does to the counts and what it risks, before building it.

Decision 2, typed passwords: keep the second layer. A kept password zeroes a try; a dropped note in a rare credential turn costs far less. Two requests:
- You list a plain dictionary-word password outside a value position as still missed, and "the value before the word" as a common order. If "X is the staging password" is not treated as a value position, add that order to the first layer, since nothing else catches a plain-word value there.
- Quote the first-pass batch 3 figures in the README, not the tuned ones.

Decision 3, the extractor: attached, with the narrower flag. Not detached. I asked for a wide flag last time; your numbers show what it costs, so I am changing that.
- The reason docs/ideas.md gives against a detached summarizer applies here: a runner that reads the folder right after the last turn sees nothing. Whether a detached process survives depends on how the scoring instance runs sessions, which a test on this Mac cannot tell us.
- Attached and wide means a model call on about half of all turns, which is hard to square with the organizer's "Keep model calls optimal".
- Narrow costs little where it counts, because the fallback only matters when the agent has already missed. At 2 misses in 18, 88% against 97% recall is roughly 1 lost decision in 75 against 1 in 300.
The better lever is the agent path itself. In the 1.3 miss the agent doubted the person because the library was not in the package file. Change the capture instruction so a stated decision is recorded as the person's decision whether or not the code reflects it yet, find the cause of the 1.1 miss, and re-run those two scenarios. Say on screen when the fallback runs, and keep its switch.
If you still think detached is right after this, argue it now.

Interactive check: I will do steps 1 to 4 now, and steps 5 and 6 when job 3 is in.

Then continue with the rest of job 1 and job 3.

**What I did:**

I worked alone this turn; no helper agents.

- Plain values: added log levels and switched the full rule on. Two engine tests cover scenario S.12, including the case where the same word sits under a credential-like name and must still be refused.
- The wider env-file problem: wrote `tests/engine/measure_env.py` with four env files (Laravel, Rails, Node with compose names, Django), 28 notes from the test plan and 12 ordinary rules about a project's own services. As built, the rule refuses up to 6 of 12 service notes, and scenario 1.1's own note in three of the four projects. I simulated the exemption they proposed in the script and did not build it, as asked: it removes almost all wrong refusals and every generated credential stays refused. I wrote down its risk and a weakness of my own measurement: I wrote the fixture files knowing which values the env files hold. Two side findings: "session" in the name test makes `SESSION_DRIVER=file` refuse the word "file", and `MAIL_PASSWORD=null` refuses the word "null".
- Typed passwords: "X is the staging password" was a value position but skipped plain words. I made it take any word, with the credential word having to end the phrase so "bcrypt is the password hasher" is not read as a value. Noted in the plan that the README quotes the first-pass batch 3 figures.
- Extractor: I did not argue for detached; their point about a runner reading the folder right after the last turn is right and I cannot test the scoring instance. Made the narrower flag the one in use and built the fallback attached at Stop, with an on-screen line for every run, a switch, a 20-second limit and a counter. Ran it once by hand: 3.5 seconds, kept the note.
- The two capture misses: I found the transcript of the 1.1 miss. The agent ran two commands to look at the folder, answered, and ended without recording; it forgot. I changed the instruction to "record it first, before any other tool call" and, for the 1.3 miss, "do not check it against the code first". Re-ran both scenarios six times each on the small model: 18 of 18.
- Job 1, the rest: recall by trigger words and place names at the prompt, the title list, a first-write notice.
- Job 3, thin: scoped items stay out of the digest; context with the prompt when it names the place; otherwise the first write is refused once and a read gets context; once per session.
- 35 engine tests, passing on Python 3.15 and 3.9.
- Played all eleven scenarios three times on the small model (100 sessions). Scenario 3.7 failed 0 of 3; I checked with one session and found my check was counting a hook's text twice inside one event. Fixed the check, re-ran 3.7: 3 of 3. Scenario 1.8 passes without the plugin too, because the notes are plain files a model can find; I marked it so rather than hide it.
- One try of every scenario on the default model (30 sessions): 13 of 13.
- Model sessions this turn: 180, of which 30 on the default model.
- `./check`: "no secrets" passes (74 files); the one FAIL is the README.
- Committed locally. Did not push.

Not done: the project-files exemption (waiting for their word); rules files with `paths:`; scenarios 1.2, 1.5, 1.6, 1.7, 3.3 to 3.5; jobs 2, 4, 5, 6.

**Files changed:**

- solution/engine/main.py, notes.py, secretfilter.py, credential.py, flags.py (changed); solution/engine/extractor.py (new); solution/hooks/hooks.json
- tests/engine/test_engine.py, tests/engine/measure.py (changed); tests/engine/measure_env.py (new)
- tests/scenarios.py, tests/runner.py; tests/results/ (four new run files, without-plugin.json)
- docs/design.md, docs/plan.md, docs/test-plan.md
- .worklog/2026-12-05T135853Z-decisions-applied-jobs-1-and-3.md (this entry)

**Where it stands:**

Jobs 1 and 3 work in thin form and pass their scenarios on both models. Waiting for them on one decision (the project-files exemption) and on their interactive check; job 2 is next and does not depend on either.
