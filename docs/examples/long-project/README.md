# What the plugin kept in one played project

Real output, not written by hand. `tests/interactive.py --only L.1` played nine interactive Claude Code sessions (default model, default permission mode, every permission prompt answered yes) on a small fixture project on 6 Dec 2026. All 15 checks passed; the search for the planted token found nothing. (Replaced late on 6 Dec with a fresh run, after three corrections to how notes are written.)

- `CLAUDE.before.md` and `CLAUDE.after.md`: the project's `CLAUDE.md` at the start and at the end. Same number of lines; two were replaced in place (the test command that did not exist, and "Unit tests use Jest.").
- `memory/`: the whole `.claude/memory/` folder as it stood at the end: the index and six notes.

What the person typed, one session each: a decision in passing (Postgres, with its reason); a freeze on a folder "until the invoicing branch is merged", then the branch was merged between sessions; a rule for one folder and a new file there; an edit in the once-frozen folder; "run the tests" (the project's `CLAUDE.md` named a command that does not exist); "we've moved from Jest to Vitest"; a pasted token beside a new rule; an unrelated request; three questions.

The fixture has no git user name and the prompts name nobody, so every `Said by:` line says exactly that.
