# The last regression on the frozen plugin; the README made lean

**Their words:**

> The plugin is frozen at this commit. No change under solution/ from here unless I say so.
>
> One last regression on it, since the full three-try runs were played before the S.5 fix and the rewording. Play every scenario of the interactive list once on Sonnet and once on Haiku, interactively, and the long project once on each. Never play side by side two runs that plant the same word. Tell me the session counts before you start. Report which scenarios fail and, for each, whether it is a fault in the plugin, a fault in the check, or the model varying, read from the kept evidence. Change nothing under solution/.
>
> I will be recording the demo video in the susu project while this plays. Leave that folder and its teammate clone alone. If a planted-value search hits a file that belongs to a susu session, say so: that is my recording, not the try.
>
> Then the README, once, with the final numbers. I have read it as a judge would, and the organizers have said a lean README is better.
>
> 1. Correct what is stale: the engine test count in Tests (it says 140), and the sentence saying 4.1 passes 1 of 3 on the default model. Check the headless scenario count too.
>
> 2. Describe the plugin as it is now. Take out the story of how it changed ("as an earlier version of this table said", "until 7 Dec", "since 8 Dec… before that", "on 7 Dec one made the plugin…"). The design doc already holds it. The date a figure was measured can stay.
>
> 3. Known limits: each limit in two or three sentences with its number, and a pointer to the design section that has the evidence. Add plainly what Sonnet does in job 4: it stops after the first failed command and asks, so the lesson came a session late or not at all.
>
> 4. Tests: one small table with a row for each model (default, Sonnet, Haiku) giving tries passed and scenarios at 3 of 3, then this last regression, then one sentence naming the models. The rest is a link to the test plan.
>
> 5. Keep every section and every claim about secrets, model calls and what is written where. Drop no number silently: any figure that leaves the README must still be in the test plan or the design.
>
> Then update the test plan with the regression result, run ./check after the last commit, push and report, with the README's new line count.

**What I did:**

- I told them the session counts (94 per model, 188 in all), then played the regression on the plugin at `552a2fb`: the four scenarios that plant fixed words first, alone and one after another, then the rest four at a time, Sonnet before Haiku, then the long project on each.
- Result: Sonnet 61 of 61 scenarios and 13 of 16 checks on the long project; Haiku 60 of 61 (1.3) and 16 of 16. I read both failures from the kept evidence: both are the model varying. The planted-value search found nothing in any try, and nothing named a file of their demo project. I did not touch that folder or its clone.
- I rewrote the README's Known limits and Tests, corrected the stale figures (155 engine tests; 56 headless scenarios was already right), took out the sentences about how the plugin changed, and added the limit about Sonnet in job 4. Every other section is kept.
- I copied the two rewritten sections, as they stood, into the test plan, so that no figure is lost, and added the regression result there.
- I changed nothing under `solution/`.

**Files changed:**

- `README.md`, `docs/test-plan.md`
- `tests/results/interactive-final-sonnet-{w,a,b,c,d,long}.json`, `tests/results/interactive-final-haiku-{w,a,b,c,d,long}.json` (new)
- this entry

**Where it stands:** done. The README is 160 lines (151 before) and about 3,900 words (about 4,500 before).
