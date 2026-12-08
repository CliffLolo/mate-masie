# S.5 fix played; one headless try's search was not clean, so I stopped

**Their words:**

(No new message since my last entry. The background run finished and I carried on with the task of that entry.)

**What I did:**

- I read the results of the runs I had started. Interactive: S.5 and S.5b passed 3 of 3 on Sonnet and 3 of 3 on Haiku. Headless, one try each: 4.1, 5.1, 5.2 and every secrets scenario passed on Haiku; on Sonnet all passed except S.12b, where the planted-value search reported one hit.
- I read that hit from the kept evidence. The file was the state of another session in another project: Haiku's S.12 try, which I was running at the same moment and which shares the plugin's data folder. In S.12 the word is allowed and its note is kept; the search of the Sonnet S.12b try walks the whole data folder and found it there. The Sonnet try itself kept nothing: the note command was refused twice, the memory folder was empty and `CLAUDE.md` was unchanged. The cause is that I ran the two headless runs side by side.
- I replayed S.12b on Sonnet three times with nothing else running: 3 of 3, search clean.
- Because their rule says to stop and report if the search is not clean anywhere, I stopped there. I did not update the README, the design, the plan or the test plan, and S.5 is still in the README's known limits.
- I replaced my home path with `~` in one result file before committing. `./check` says "All good".

**Files changed:**

- `tests/results/interactive-s5fix-sonnet.json`, `tests/results/interactive-s5fix-haiku.json`, `tests/results/run-s5fix-headless-sonnet.json`, `tests/results/run-s5fix-headless-haiku.json`, `tests/results/run-s5fix-s12b-alone-sonnet.json` (new)
- this entry

**Where it stands:** waiting for them. They need to say whether the S.12b hit, which came from my running two runs at once, counts as clean after the replay, so that step 5 (the docs, and S.5 leaving the known limits) can be done.
