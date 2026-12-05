# Spine built as mate-masie; flag and typed-password detection measured on unseen wordings

**Their words:**

Organizer answers from Slack since my last message:

- On Python: I asked whether python3 (3.9 or later, standard library only) will be available if my README lists it as the only dependency. Answer: "Yes, we will be able to pick it up". Python is final; drop the Perl fallback completely.
- On secrets: "The rule is about credentials: keys, tokens, passwords and anything else someone could misuse. A port or NODE_ENV=production isn't a secret. To be safe, don't copy values from .env files at all. Keep the setting name and what it's for, not its value."
- On model calls: "There's no set time or cost limit. Keep model calls optimal, though. A session shouldn't feel slower or cost noticeably more because of your plugin. But a plugin that calls a model on every action will feel slow."
- On "your Claude Code configuration": follow the README checklist, nothing extra to add.

What I think this changes. Tell me where you disagree:
1. Secrets filter. design.md section 5 still puts every value from the project's env files of eight or more characters on the refuse list. "production" is ten characters, so with NODE_ENV=production in a project's .env, a rule such as "never run migrations against production" would be dropped. The answer above says such a value is not a secret. Exempt a short fixed list of plainly non-secret values at any length (environment names, booleans, port-sized numbers), never by a loose heuristic, and never when the variable's name looks like a credential. Show me the rule before you build it. Add a scenario: that .env line, that rule, and the note must be kept.
2. Section 5b point 4 already tells the agent and the extractor to record where a credential lives and never its value. Extend that from credentials to every setting in an env file, as the answer says: the name and what it is for, never the value.
3. Passwords are named explicitly, so S.10 matters. Keep it.
4. The extractor. A gated fallback that never runs on a tool hook fits this answer. In the long-project run, measure how many turns trigger it and how many seconds it adds, and put those numbers in the README next to the model-call declaration. The hooks table and section 8 still say about 3.5 seconds; the spike measured a median of 4.7.
5. In docs/questions.md: 6 and 10 are answered; 4 is answered for which values count as secrets, not for how the check is run; 1 is answered for Python only.

On your spike report:

Go: start the spine. The plugin name is mate-masie, the Adinkra symbol for "what I hear, I keep". Re-time docs/plan.md from now first.

Capture: agreed, the agent path is the default and the nudge is dropped. Two things:
- Scenario 1.3 covers a decision buried in a long prompt. There is no scenario for a decision made several turns into a session while the agent is busy with tool calls. spike-results.md lists these cases as untried. Add the second one and run both early, on the small model.
- Flagging. Section 8 justifies the extractor by the weakness of cue lists, and section 11 says capture does not depend on a cue list alone. But in a normal session, where the note command works, the fallback only runs on a flagged turn, and the flag is set by UserPromptSubmit in under 100 ms, so I read it as a cue check. If that is right, a decision the agent skips on an unflagged turn is lost. Build the flag for recall, not precision: a wide net is fine because the extractor does the judging and only runs when the agent recorded nothing. Measure the flag's recall on unseen wordings, and make section 11 say what was measured.

First reminder: agreed on all three steps, including the provisional refusal for conventions. Your numbers show the refusal costs about the same and the wrong file never gets written. My interactive check decides it by your rule: if the refused write reads as an error on screen, conventions go back to context and prohibitions keep the refusal.

git user.name: yes, as section 14 recommends. Re-run the label test against Proxify's secret pattern for every label added since the first design, including "Recorded by" and "Guard path".

Section 5b, the typed password. The lifetime is right: fingerprints end with the session. My concern is good notes being dropped:
- The credential-word list includes key, token, login and PIN. "The primary key is `user_id`", "design tokens" and "fix the login page" could each make a credential turn.
- In a credential turn, anything in backticks or quotes and any word with a digit, a symbol or mixed case is fingerprinted, and every later write in the session containing one is dropped. So "the staging password is ...; never run `npm run seed` against staging" fingerprints the command, and the rule S.10 says must be kept could be dropped, with the agent unable to restate it without the same words.
Tighten both and tell me how. My suggestion: take candidates only from the value position after a credential word and a linking word, and never fingerprint something that is an existing path in the project or a script name in its package file. Add to S.10 a variant with a backticked command and a path in the same prompt, add a silent case where "primary key" and "login page" lose no note, and give me the wrongly dropped count from the unit suite. Also update S.8's pass line, which still says session state holds ids and counts only.

Gap e: agreed, as section 5a chooses.

Usage: agreed, as the test plan's cost section sets it out.

Harness: fix the check that failed on "throw" in a comment so it needs no hand correction.

I will do the interactive check now and report the three answers you asked for.

**What I did:**

- Ran `date` and re-timed `docs/plan.md`.
- To measure detection on wordings I had not seen, I started a helper agent **before** writing any word list and told it not to open the engine or the docs. It wrote 60 messages worth keeping, 60 ordinary ones, 40 innocent messages using security-sounding words, and 30 ways of telling an assistant a password, with a placeholder where the value goes. I did not open the file until the detection code existed. Later I had two more helper agents write a second and a third batch, each told to differ from the earlier ones.
- I built the spine in `solution/` as mate-masie: launcher, hook dispatcher, note parser and writer, one checked write function, the secrets filter (env-file values and token shapes), session state with a lock, typed-password fingerprints, the turn flag, git's `user.name` for "Said by" and "Recorded by". I wrote 23 engine tests; they pass on Python 3.15 and 3.9.
- I moved the spike's plugin code to `tests/spike/plugin/` so the spike harness still runs, and fixed its check to remove comments before looking for a `throw`.
- Label test: I downloaded the scrubber from Proxify's public agentic-kit into my scratch folder (not into the repo) and ran every label through it. All labels pass. Three shapes inside a value are hidden by it (a word like "cache key" followed by a colon, a setting name followed by a colon, a bare `--token` flag); I made the writer reword those.
- The plain-values rule: I wrote it in design section 5 and did **not** switch it on, because they asked to see it first. One constant turns it on.
- Typed passwords: I built their suggestion (value position only) and measured it. It caught 37 of 94 on the first batch. Part of that was my own bug (a filler word swallowed the first letter of values starting with "a"), which the measurement found. After fixing and widening it reached 94 of 94 on that batch, which it had then been tuned on. On the second batch it caught 18 of 90. I judged that the evidence went against value-position-only and added a second layer (made-up-looking words in a message that touches the subject, with exemptions for project vocabulary and tech words). On the third batch, written after both layers existed, the first pass caught 114 of 120 and wrongly dropped 3 of 40 good notes. I report first-pass numbers as the honest ones and the tuned numbers separately.
- The flag: wide net, 97 of 100 recall on first pass over two batches, and it flags 52 of 100 ordinary messages. I wrote down that this collides with the organizers' answer on model calls if the extractor runs attached, and proposed running it detached.
- Played six scenarios on the small model against the new engine, 69 sessions, including the two new capture cases. Result: 1.9 (several turns in) 6 of 6; 1.3 (buried in a long prompt) 2 of 3; 1.1 5 of 6; the silent and empty-folder cases all pass. So the agent path missed 2 of 18 captures, where the spike had 24 of 24. I moved the extractor from Monday to Sunday because of it.
- `./check` first failed "no secrets" on my own files: a comment and two corpus lines had a URL with a placeholder password, which matches its URL-credentials shape. I reworded the comment and wrote "{AT}" for "@" in those corpus lines. It passes now (67 files).
- Updated `docs/design.md`, `docs/test-plan.md` (1.9, S.10b, S.10c, S.12, S.8's pass line, the extractor count in the long run), `docs/questions.md`, `docs/spike-results.md`, `tests/README.md`.
- Committed locally. Did not push.

Not done: Job 1's remaining parts (trigger match, seeded-store recall 1.8, first-write notice); the extractor; everything for jobs 2 to 6. The plain-values rule is not switched on.

**Files changed:**

- solution/.claude-plugin/plugin.json, .claude-plugin/marketplace.json (renamed to mate-masie)
- solution/hooks/hooks.json, solution/hooks/run.sh
- solution/engine/main.py, notes.py, store.py, state.py, secretfilter.py, credential.py, flags.py, paths.py (new)
- tests/engine/test_engine.py, tests/engine/measure.py, tests/engine/corpus/unseen.json, unseen2.json, unseen3.json (new; the corpus files were written by helper agents, and I changed "@" to "{AT}" in four lines)
- tests/spike/plugin/ (the spike code, moved), tests/spike/run_spike.py
- tests/scenarios.py, tests/runner.py, tests/README.md, tests/results/run-spine.json, tests/results/without-plugin.json
- docs/design.md, docs/test-plan.md, docs/plan.md, docs/questions.md, docs/spike-results.md
- .worklog/2026-12-05T132926Z-spine-built-detection-measured.md (this entry)

**Where it stands:**

Waiting for them on three decisions (the plain-values list, the second layer for typed passwords, whether the extractor runs detached) and on their interactive check. The spine is done and tested. Job 1 is partly working: capture and recall pass most tries on the small model, not all.
