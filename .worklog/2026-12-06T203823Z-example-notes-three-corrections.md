# Three corrections from their reading of the example notes; fresh examples

**Their words:**

I read the six notes in docs/examples/long-project as the reading model would. They are good. Three things before the token sitting:

1. The lesson note has "Triggers: --test, node, npm, test". Those are common words in any Node project, so the lesson would be told on a large share of prompts. Triggers that code writes for a lesson should name the task and the failing command, not single common words. Fix it and tell me how often that lesson would now be delivered across the long run's prompts.

2. "No deploys on Fridays" is Kind: prohibition, Status: active, with no Guard line, so it can never be blocked, and the note does not say so. Design section 7 says a rule with no guard should say it cannot be enforced. Make the note state it.

3. None of the six notes keeps the person's own words. The typed-password part of design section 5 counts "the absence of any verbatim quote" as a defence, so I take it quotes were dropped on purpose. Is that for every turn, or only turns that mention a credential? Either way I agree with keeping them out. But section 4's example note still shows "Their words", and its text still says they are kept up to 160 characters. Make the design say what is built.

Then replace the examples in docs/examples/long-project with a fresh run, so they show the fixed notes.

**What I did:**

I worked alone this turn; no helper agents.

- Lesson triggers: code now writes the task as a person says it and the two commands whole, never a bare word of a command. I then counted, as they asked, on the long run's ten prompts, and the count went partly against their expectation, so I report it as it is: the old triggers matched 0 of 10 there (those prompts never use "npm" or "node" as a word, and "test" alone was already ignored); the new ones match 2, the two that are about running tests. Their point holds for other projects, and the new engine test checks prompts like "add a node script". I also told them a fact that changes the question: in that run the lesson is never delivered by a trigger at all, because its line was written into `CLAUDE.md`.
- A prohibition with nothing to match now says so on an `Enforcement:` line; I checked the new label against the reader's scrubber pattern in a test.
- The person's words: I read the code before answering. They are never kept, in any turn. The flag that marked credential turns for this was set and never read, so I removed it. Design section 4's example and text now say what is built, and what is lost by it.
- While there I found that one of my scenario checks could not fail (it looked for a label that does not exist) and replaced it with one that can.
- Played the long project once more on the default model (15 of 15; extractor on 1 of 10 turns, 2.3 s) and replaced the examples, after scanning them for anything private (nothing found).
- 116 engine tests pass on Python 3.15 and 3.9 here and in two Linux containers. Three scenarios replayed once on the small model after the changes.
- Model sessions this turn: 9 interactive on the default model, about 6 headless on the small model.
- Committed locally. Did not push.

**Files changed:**

- solution/engine/lessons.py, notes.py, store.py, main.py, credential.py
- tests/engine/test_engine.py, tests/scenarios.py; tests/results/ (new run files)
- docs/examples/long-project/ (replaced); README.md; docs/design.md
- this entry

**Where it stands:**

Done. Waiting for them to restart the session with the token; then `sh tests/token-sitting.sh` and nothing else.
