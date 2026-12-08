# Other participants' handles taken out of the tree

**Their words:**

> Read. My decisions on your list.
>
> 1. My own e-mail address, machine name and login name, in the commit metadata and in the two old result files: accepted. They are mine, the history is part of what I hand in, and I will not start a fresh repository. Change no git setting.
>
> 2. docs/research/C1b-competitor-entries.md: keep what was learned and take the people out. In the tree, replace each participant's handle, and any link to their repository, with a neutral label (entry A, entry B, and so on). Add one line at the top saying the handles were removed on 8 Dec out of courtesy and that the first version of the file is in history. Then look for the same handles in every other tracked file and treat them the same way. If any are in the work log, do not edit it: tell me where.
>
> 3. The temp-folder id and the numeric user id: leave them. They name nobody.
>
> 4. Everything else on your list stays as it is: citations of published work, authors of public tools, products compared, the organizers' own starter history, and the test words.
>
> Then run ./check after the last commit, push, and report what changed.

**What I did:**

- In `docs/research/C1b-competitor-entries.md` I replaced the 18 participants' handles and repository links with the labels entry A to entry R, the ten handles of untouched forks with untouched 1 to 10, and the two handles from another challenge with "Two further repos", and added the line at the top.
- I also replaced the project names that stood for an entry (four of them), in prose with the label and inside paths and commands with a slug such as `entry-a`.
- I searched every tracked file for the same handles and names and did the same in four more files: `docs/ideas.md`, `docs/research.md`, `docs/research/C2-guardrails-sweep.md` and `docs/research/X2-challenge-sources.md`.
- None of the handles is in the work log.
- I changed no git setting and nothing under `solution/`.

**Files changed:**

- `docs/research/C1b-competitor-entries.md`, `docs/ideas.md`, `docs/research.md`, `docs/research/C2-guardrails-sweep.md`, `docs/research/X2-challenge-sources.md`
- this entry

**Where it stands:** done. Left in those files, and told to them: short quotations from the entries' READMEs, short commit ids of their repositories, and file paths inside them.
