# The interactive list three times on Sonnet and on Haiku; one kept secret found

**Their words:**

> New information from the organizers. Asked which model they run plugins with, one answered: "May actually be haiku to sonnet, depending on the task complexity". Our three-try interactive run was on my account's default model, which may be neither.
>
> 1. Tell me the exact models behind "small model" and "default model" in our docs, and say it once in the test plan and the README.
>
> 2. Play every scenario of the interactive list three times on Sonnet and three times on Haiku, interactively, with the resume and usage-limit stop you built, and the long project once on each. Sonnet first: it has never been played. Tell me the session counts before you start. No plugin change during the run.
>
> 3. Report per model which scenarios are under 3 of 3, and for each whether it is a fault in the plugin, a fault in the check, or the model varying, read from the kept evidence. Change nothing. I decide what, if anything, is worth fixing this late.
>
> 4. Update the docs with the results. Run ./check, commit and push.

(This message arrived as pasted text.)

**What I did:**

- I read the model names from session transcripts: the small model answered as `claude-haiku-5-5`, the account default as `claude-opus-5-5` (in the 7 and 8 Dec runs I opened), Sonnet as `claude-sonnet-5-5`. I wrote that once in the test plan and once in the README.
- I stated the counts before starting (258 sessions per model, 516 in all), then played the 60 scenarios three times and the long project once on Sonnet, then the same on Haiku, four groups at a time. No usage limit was met and nothing had to be resumed.
- Sonnet: 176 of 180 tries, 57 of 60 scenarios 3 of 3, long project 13 of 16. Haiku: 178 of 180, 58 of 60, long project 16 of 16.
- I read each shortfall from the kept evidence and the code. One is a fault in the plugin and a kept secret (S.5 on Sonnet: a word the plugin wrote into `CLAUDE.md` stays there after it becomes a secret value). One is a limit of the plugin with the right outcome (3.1b on Sonnet). The rest are the model varying (4.1 and the long project on Sonnet; 1.3 and T.1 on Haiku). I found no fault in a check.
- I changed no plugin code and no test code.
- I updated the test plan, the README, the design (section 42) and the plan.

**Files changed:**

- `tests/results/interactive-full-sonnet-a.json`, `-b`, `-c`, `-d`, `-long`; `tests/results/interactive-full-haiku-a.json`, `-b`, `-c`, `-d`, `-long` (new)
- `README.md`, `docs/test-plan.md`, `docs/design.md`, `docs/plan.md`
- this entry

**Where it stands:** done, and waiting for them: whether to fix the S.5 fault before the freeze at 12:00 CET.
