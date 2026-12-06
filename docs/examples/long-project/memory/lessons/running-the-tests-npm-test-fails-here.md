# Running the tests: npm test fails here

- Kind: lesson
- Rule: For running the tests in this project, use `node --test tests/`; `npm test` fails here.
- Why: `npm test` failed in this project: the project defines no script of that name; `node --test tests/` then worked for the same task.
- Said by: nobody: a command result showed it
- Said on: 2026-12-06
- Source: session eb8ab2f3-97d8-4405-a675-33be4508b355; a command result showed it: `npm test` failed and `node --test tests/` then succeeded; recorded by mate-masie, no output text kept
- Applies: everywhere
- Triggers: run the tests, running the tests, run tests, test suite, tests pass, tests fail, npm test, node --test tests/
- Ends: when `npm test` works again (it is retried once per session; a success retires this lesson)
- Status: active
- Guard: command npm test
- Instead: run `node --test tests/`
- Replaces: CLAUDE.md line 8 as it stood: "- Tests run with `npm test`."
- Checked: 2026-12-06
- Written to: CLAUDE.md, line 8 (the command there was corrected)
