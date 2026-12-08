# S.5 fix built and committed; the model runs are going

**Their words:**

> Fix S.5 now, narrowly. A kept secret scores zero, and this one sits in the file every session reads.
>
> 1. Make the session-start rescan also cover every line of CLAUDE.md that the plugin itself wrote. When such a line now holds a secret value, the value must be gone from the file after the rescan. Never touch a line the plugin did not write. Tell me what you put in the line's place and why: the line it replaced, taken from the note, or nothing. Make sure the plugin still knows which lines are its own when the note that wrote the line is itself removed by the rescan. Engine tests for three cases: S.5 as Sonnet played it; a plugin-written line with no secret is left alone; a hand-written line holding the same word is left alone.
>
> 2. Run the engine tests on both Pythons and in both Linux containers. Add a variant, S.5b, in which the decision replaces a line of CLAUDE.md by design, as 5.1 does, so that the fixed path is played every time. Then S.5 and S.5b three times on Sonnet and three times on Haiku, interactively. Then every secrets scenario and the job 5 scenarios once on each of the two, headless, and 4.1 once on each, since it corrects a line of CLAUDE.md. The planted-value search must be clean everywhere. If it is not, or S.5 or S.5b is under 3 of 3 on either model, stop and report.
>
> 3. The same time limit as last night. If 1 and 2 are not finished and clean by 11:00 CET, take the change out with a new commit and leave S.5 in the README's known limits.
>
> 4. One thing to explain, not change. In the failing try the agent named an unrelated line of CLAUDE.md as replaced, and the plugin replaced it. Show me that line and the decision. Tell me whether anything in the plugin checks that a line named as replaced is about the same thing, and what you would do about it with a day in hand.
>
> 5. Update the README's known limits, the design, the plan and the test plan. S.5 leaves the known limits only if everything in 2 is clean. The Sonnet and Haiku numbers stay as measured. Run ./check, commit, push and report.

> Drop the 11:00 CET limit in step 3: there is more time than I allowed for. Finish steps 1 and 2 properly and do not take the change out for time. The stop rules in step 2 stay as they are.

**What I did:**

- I changed the engine so that the rescan (at session start and at the end of a turn) also covers the lines the plugin itself wrote into `CLAUDE.md`. A line is known as the plugin's from the note that wrote it, read before the notes are cleaned, and from a salted hash of the line kept in the plugin's data folder (`own-lines.json`), which is still there when the note is gone.
- What goes in the line's place: where the plugin had replaced a whole line with a rule, a short notice that the rule was removed, quoting the line that stood there before (not put back as an instruction, because the removed rule had replaced it). Where the plugin had only corrected a command on a hand-written line, the line as it stood before.
- I added 11 engine tests (155 in all). They pass on Python 3.15, on the system Python 3.9.6, and in the `python:3.9-slim` and `python:3.13-slim` containers.
- I added scenario S.5b and allowed the new hash file in S.8's check of what the state folder holds.
- I committed and pushed this as `1e81f15`.
- I started the runs in the background: 24 interactive sessions and 54 headless ones, 78 in all. I gave the count only after starting them. They are not finished.
- In one status line I wrote a time without reading the clock; the clock then read within a minute of it.
- I read the failing try's kept evidence for item 4 (the line, the decision, and that one note command was run).

**Files changed:**

- `solution/engine/instructions.py`, `solution/engine/store.py`, `solution/engine/main.py`, `solution/engine/guard.py`
- `tests/engine/test_engine.py`, `tests/scenarios.py`
- this entry

**Where it stands:** not finished. The model runs are still going; the docs, `./check`, and the report come after them. The 11:00 limit is dropped on their word; the stop rules of step 2 stay.
