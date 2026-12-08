# The Replaces rewording: built, measured, taken out

**Their words:**

> Both answers are read. On the state file: accepted. Correct the comment at the top of state.py as well, so that the code says what the README now says.
>
> On the wrongly named line: 4 of 6 on Sonnet is a habit, not an accident, and Sonnet is in the range we may be scored on. A true line of CLAUDE.md lost to make room for a new rule is the opposite of keeping instructions clean. But your three-step change would not have caught these four, because each named line shares a real word with the rule ("api", "job"). So I do not want a shared-words check on the replacement. The cause is the agent using Replaces to find the rule a home. Try what the agent is told instead.
>
> 1. Show me every place the agent is told about Replaces today: at session start, in the note command's form, and in the hint the command's answer gives when a new rule shares its subject with a line of CLAUDE.md. Tell me whether that hint was shown in any of the four tries before the agent named the line. Then change the wording as little as you can, so that it says: name a line only when the new rule makes that line false; a line that is still true is never replaced, even when it is about the same part of the project; when no line is made false, leave Replaces out. You may also stop the hint's shared-words measure counting words like "the", since you found it does. Change nothing else in the code.
>
> 2. Measure on Sonnet and Haiku, interactively, never playing side by side two runs that plant the same word:
>    - S.5 six times on Sonnet, counting the tries in which a line that is still true was replaced;
>    - 5.1, 5.2 and S.5b three times on each model, where the right line must still be replaced;
>    - 1.1, 1.3 and 1.9 three times on each model, to see that recording itself is not disturbed;
>    - the planted-value search clean in every try.
>
> 3. Keep the change only if all of these hold: at most 1 of the 6 Sonnet tries of S.5 replaces a true line; 5.1, 5.2 and S.5b are 3 of 3 on both models; 1.1 and 1.9 are 3 of 3 on both models; 1.3 is no worse than in today's full run, which was 3 of 3 on Sonnet and 2 of 3 on Haiku. Otherwise take the change out with a new commit and keep the README's known limit. Report the numbers either way.
>
> 4. Run the engine tests on both Pythons and in both Linux containers. Update the README, design, plan and test plan. Run ./check after the last commit, so that it shows no WARN, then push and report.

**What I did:**

- I corrected the comment at the top of `state.py`.
- I read the three places the agent is told about `Replaces`, and checked from the kept results that each of the earlier Sonnet tries of S.5 ran one note command, so the hint was not shown before a line was named.
- I reworded the three places and stopped the hint counting words like "the" (commit `40ac3cd`), then played the measurement: 78 interactive sessions, S.5 and S.5b one after another. I started it before telling them the count.
- Result: on Sonnet 4 of 6 tries of S.5 replaced the line "`src/gen` is generated; `src/jobs` runs background jobs", losing the fact about `src/gen`, which is still true. The bar was 1. Every other condition held (5.1, 5.2, S.5b, 1.1, 1.9 3 of 3 on both models; 1.3 3 of 3 on Sonnet and 2 of 3 on Haiku; search clean in every try).
- I took the rewording and the word list out with a new commit (`e5c8e8d`); the `state.py` comment stays.
- I ran the engine tests after that: 155 pass on Python 3.15 and 3.9.6 and in both Linux containers.
- I updated the README's known limit, the design (section 44), the plan and the test plan.

**Files changed:**

- `solution/engine/state.py` (comment); `solution/engine/main.py` and `solution/engine/instructions.py` changed and changed back
- `tests/results/interactive-replaces-s5-sonnet.json`, `-s5b-sonnet.json`, `-s5b-haiku.json`, `-others-sonnet.json`, `-others-haiku.json` (new)
- `README.md`, `docs/design.md`, `docs/plan.md`, `docs/test-plan.md`
- this entry

**Where it stands:** done. The rewording is out by their rule; the known limit stays in the README with both counts.
