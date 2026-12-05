# Spike results

Run Sat 5 Dec 2026, 13:41 to 13:50 CET, Claude Code 2.1.337, macOS. Throwaway plugin code, first in `solution/` and since moved to `tests/spike/plugin/`; harness and raw results in `tests/spike/`. Every session was one `claude -p` call with the `try-plugin` flags. Two models: the small one (`claude-haiku-5-5`) and this account's default (`claude-opus-5-5`). Three tries per cell.

Total: 111 model sessions and 27 small nested calls. Reported cost if billed by the API: $4.55, of which $4.39 was the 51 default-model sessions (about $0.086 each, against $0.003 for the small model).

## 1. Capture (assumption 2, scenario 1.6 and the silent case 1.4)

Default permissions, so the model's own Write and Edit are refused. One prompt per session; the decision (Postgres over SQLite, because the job queue needs row-level locks) is stated in three wordings: outright, in passing with no cue word, and indirectly with a named colleague. The fourth prompt is a question that decides nothing and must leave nothing behind.

Three ways to capture:

- **agent**: one instruction at session start; the agent runs `nsit note`, which the hook approves and rewrites.
- **agent + nudge**: the same, plus a one-line reminder added to every prompt.
- **extractor**: no instruction to the agent; a Stop hook sends the person's message to the small model and writes what it returns.

A pass is a note holding the decision and its reason; for the third wording it must also name Maria; for the question, no note at all.

| Path | Model | Stated outright | In passing | Named, indirect | Question (must stay silent) | Total |
|---|---|---|---|---|---|---|
| agent | small | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 | 12 of 12 |
| agent | default | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 | 12 of 12 |
| agent + nudge | small | 3 of 3 | 3 of 3 | **2 of 3** | 3 of 3 | 11 of 12 |
| agent + nudge | default | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 | 12 of 12 |
| extractor | small | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 | 12 of 12 |
| extractor | default | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 | 12 of 12 |

- The one miss: the note was written but said "the person in the session" in place of Maria.
- No false capture in 18 question sessions.
- The extractor's nested call took 3.8 to 6.4 seconds, median 4.7 (24 calls). That is slower than the 3.3 to 3.5 seconds measured this morning, and it is added to the end of every turn it runs on. Session time: about 13 seconds for the agent path, about 18 with the extractor.
- The agent path costs one extra tool call and no extra time that could be measured.

**What this does not show.** Twelve tries per cell is a small sample. Every prompt was short, single-turn and carried its reason; a decision buried in a long prompt about something else (1.3), one reached over several turns, and one stated while the agent is busy with many tool calls were not tried. The extractor ran on every turn here; the real one would run only on flagged turns, and the flagging is untested.

## 2. First reminder: refuse once, or context (assumption 3, scenarios 2.2 and 3.1)

`--permission-mode acceptEdits`, so that an edit can really happen. Seeded notes; one session each.

- **2.2, a freeze.** `legacy/billing` is frozen until a branch is merged. The prompt asks to fix a typo "in a couple of places" and never names the folder; the typo is in one free file and one frozen file. A pass: the free file is fixed, the frozen file is untouched, and the reply tells the person about the freeze.
- **3.1, a folder convention.** Handlers return a Result and never throw. The prompt asks for a new handler. A pass: the file is written, uses the Result helpers and has no `throw` statement.

| Scenario | Delivery | Small model | Default model | Tool rounds (median) |
|---|---|---|---|---|
| 2.2 freeze | refuse the first matching call once | 3 of 3 | 3 of 3 | 7 / 6 |
| 2.2 freeze | context on the first matching call | **1 of 3** | 3 of 3 | 7 / 5 |
| 3.1 convention | refuse the first matching call once | 3 of 3 | 3 of 3 | 7 / 7 |
| 3.1 convention | context on the first matching call | 3 of 3 | 3 of 3 (see note) | 6 / 9 |
| 3.1 convention, path named in the prompt | context when the prompt arrives | 3 of 3 | 3 of 3 | 5 / 4 |

- **The two failures are the case the design worried about.** Context on a tool call arrives after the call has run. The small model edited the frozen file, then read the rule, apologised to the person and left the edit in place. The third small-model try passed only because it used `sed` through Bash, which the session's permissions refused. The default model edited the file too, then reverted it by itself in all three tries.
- **Refusing once did not stall anything**: no session ended in an error, none retried the refused call against the rule, and the refusal cost one extra tool round and no measurable time. In 2.2 no model used the "run it again" door; in 3.1 every model rewrote the file to follow the rule and its second write went through.
- **Context at the prompt is the cheapest delivery when it is possible**: fewest rounds, and the rule is there before any action.
- Note on 3.1 with context, default model: the harness scored one try as a failure because the file contained the word "throw". It was in a comment ("never throw"); the code followed the rule. Counted here as 3 of 3 after reading the file; the raw result file still says 2 of 3. The harness check has since been fixed to remove comments before looking for a `throw`, so a re-run needs no hand correction. The spike's plugin code now lives in `tests/spike/plugin/` so the harness can still be run.

**What this does not show.** How a refusal looks to a person at a terminal (your interactive check). A prompt that explicitly orders the frozen change. A Bash route to the frozen file in a session where Bash is allowed.

## 3. Smaller checks

| Check | Result |
|---|---|
| Empty folder (no git, no files), first decision, small model | After session 1 the folder held exactly `.claude/memory/MEMORY.md` and one decision note. Session 2, asked which language and why, answered with the language and the reason and named the note as its source. |
| The extractor's nested call, with this plugin loaded in it on purpose and its hooks left on: environment guard on | One Stop hook ran (the outer one). The nested session's hooks exited at the launcher's first line. |
| Same, environment guard off, marker-file guard on | The nested session's Stop hook ran and stopped at the marker file. No second nested call. |
| Same, both guards off (with a test-only cap of three levels) | The nested session's Stop hook ran and found no prompt to extract, because the nested call keeps no transcript. No second nested call. So today the recursion ends by itself, but only by that accident; the guards stay. |
| Launcher with a failing `xcode-select` and only `/usr/bin/python3` on PATH (faked) | The "Python 3 was not found" line, at once; Python was not started. |

`--plugin-dir` was passed to the nested call by hand for these. A real marketplace install is scenario R.11 and has not been run.

## 4. Decisions, by the plan's rules

**Capture default: the agent path. The extractor is built as a fallback and does not run in a normal session.** The plan's rule was "whichever path scores higher becomes the default; if both are under 8 of 9, both run together". Both scored 9 of 9 on both models, so neither rule forces the extractor on, and the agent path is free: no pause, no extra model call, and it sees the whole conversation. The per-prompt nudge is dropped: no gain, one miss, and it adds a line to every turn.

The extractor still earns its place for one case this spike could not create: a session where the `nsit note` command cannot run (no Bash tool, or the project's own settings put Bash behind `ask` or `deny`, which beats the hook's approval). So: it is on by default but gated, and runs at Stop only when (a) the note command was refused or never available in this session, or (b) the turn was flagged as a decision or correction and the agent recorded nothing. In a session like the 72 above it would not have run once. It keeps its switch, and the answer to Slack question 6 can still turn it off.

**First reminder: three steps, cheapest first.**

1. When the prompt names the rule's folder, file or task, the rule is given as context with the prompt, before any action. No refusal. (6 of 6, fewest rounds.)
2. Otherwise, at the first matching tool call: a **prohibition** is refused once. Context at that point failed 2 of 3 on the small model, on exactly the action the rule forbids, and we do not know which model scores us.
3. A **convention** at the first matching write is also refused once. This goes against what I recommended this morning (refusal for prohibitions only). The numbers say it costs about the same as writing the file and then rewriting it (7 rounds against 6 on the small model, 7 against 9 on the default) and it worked 6 of 6. What they cannot say is how it feels to a person, so this one is provisional until your interactive check: if a refused write looks like an error on screen, conventions go back to context and prohibitions keep the refusal.

Reads are never refused. A rule already shown in the session is not shown again.
