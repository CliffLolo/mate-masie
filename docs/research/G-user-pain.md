# G — What users actually suffer: stories, bugs, scenarios

Research date: Sat 5 Dec 2026. Local Claude Code: 2.1.337.

**How to read the tags.** `[read at source]` means I opened that issue, thread, article or comment myself on 5 Dec 2026 (GitHub via `gh api`, Hacker News via the Algolia items API, articles via fetch). It certifies that the person *wrote* this, not that their account of events is true: almost all of these are self-reports by one user. `[unverified]` means I could not open or confirm it. Nothing here is `[tested]`: I ran no Claude Code experiments in this area.

Issue links: `anthropics/claude-code#N` = https://github.com/anthropics/claude-code/issues/N. HN links: `hn:N` = https://news.ycombinator.com/item?id=N.

**A caveat about the issue tracker.** Most of these issues are closed as "not planned" by the inactivity bot, not because they were fixed. Several reporters say so explicitly (e.g. #2901, #2571, #34692 comments). "Closed" below does not mean "fixed" unless I say so.

---

## 1. Decisions made in passing, lost next session (and the lost WHY)

| # | Story | Quote | Link, date | Tag |
|---|---|---|---|---|
| 1.1 | A documented architecture decision (R2 as the upload path, with reasons written in PROJECT_LOG and memory) was quietly undermined by an inline shortcut added in an earlier session, justified in a code comment as dev-only but running in prod. | "The path was **not gated** to local-dev. It ran in prod." | #69455, 2026-06-18, closed not planned | [read at source] |
| 1.2 | Feature request for a DECISIONS.md: git keeps what changed, not why option B beat A and C. | "the reasoning for rejecting A and C evaporates." | #15222, 2025-12-24, closed not planned | [read at source] |
| 1.3 | Session handoff request (50 comments, still open): each day starts with a manual re-brief. | "Multi-day workflows require users to manually brief Claude at session start" | #11455, 2025-11-12, open | [read at source] |
| 1.4 | The canonical one-liner of the problem, from the author of a memory tool. | "You say "use Postgres, not SQLite" on Tuesday; Thursday a fresh chat invents SQLite again." | hn:49847338, 2026-09-25 | [read at source] |
| 1.5 | Compaction keeps the story and drops the rules: build hashes and errno progressions survived, the project's binding rules did not. A mandatory review then went unrun for months. | "**2,340 commits** landed after it without it" | #82184, 2026-07-29, open | [read at source] |
| 1.6 | After compaction, the answer to the user's question was already written in the memory directory; the model re-derived it wrongly. | "The model re-derived it incorrectly and contradicted the recorded conclusion" | #96422, 2026-09-23, open | [read at source] |
| 1.7 | Decisions made hours earlier get "watered down" by compaction; the manual handoff routine works until you forget it once. Author gave decisions stable ids so later saves copy them word for word instead of re-summarising. | "it works, until you forget to do the routine once or twice" | hn:50714491, 2026-12-01 | [read at source] |
| 1.8 | Codex has the same complaint: the agent re-litigates settled choices. | "repeatedly challenges or reopens decisions explicitly made by the user" | openai/codex#58369, 2026-10-30, open | [read at source] |
| 1.9 | Post-compaction, Claude does things the "common sense" way instead of the documented way. One commenter lost a running production project to it. | "It just wiped out a running production project because it carried on making changes after compaction" | #6354 (comment by tatyree, 2025-11-24), open | [read at source] |
| 1.10 | Heavy user built a 3-tier memory by hand after 59 compactions in 26 days. Closed as completed on 2026-08-17 (auto memory is the shipped answer). | "After 59 documented compactions across 26 days of daily use, I built a complete memory persistence system from scratch" | #34556, 2026-03-15, closed completed | [read at source] |

**Pattern.** The decision is rarely lost because nobody wrote it down. It is lost because (a) it lived only in the conversation and compaction/summary dropped it, or (b) it was written somewhere that is not loaded at the moment it matters, or (c) it was written without the reason, so a later session "improves" on it. 1.1 is the important one for design: the *why* was recorded, and a later session still added a parallel path, because nothing connected the decision to the file being edited.

---

## 2. Stale rules: one-day remarks made permanent, instructions pointing at moved code, rules never lifted

| # | Story | Quote | Link, date | Tag |
|---|---|---|---|---|
| 2.1 | Auto memory promoted a few-hours instruction to a standing rule. The user said to use only Claude until the upcoming quota reset; it was saved as permanent memory. | "A decision concerning the next few hours should not influence unrelated sessions weeks later." | #112797, 2026-11-28, open (2.1.327) | [read at source] |
| 2.2 | Same issue: the agent's own conclusion was saved with the authority of a user instruction. | "Claude invented a quota-allocation policy and saved it as persistent delegation guidance without my authorization." | #112797 | [read at source] |
| 2.3 | A three-month-old MEMORY.md still described a project that had since become something else, and would load into every session with no age shown. | "no freshness indication, no expiry" | #85075, 2026-08-08, open | [read at source] |
| 2.4 | First-hand: auth was moved out of `utils.ts` on Friday, the three-week-old CLAUDE.md was not updated, and on Monday the agent looked in the old place and rebuilt a deleted helper. (Author sells a memory product.) | "auth lives in `utils.ts`" (the stale line, as quoted by the author) | https://dev.to/alfredoizjr/your-claudemd-is-lying-to-your-agent-why-a-stale-instructions-file-is-worse-than-none-34od, 23 June (year not shown; author joined 2026) | [read at source] |
| 2.5 | Codex: a stale memory beat a current, loaded rule. The reporter first suspected the file was not loaded, then proved it was. | "stale memory was treated as more authoritative than the current, explicitly loaded global `AGENTS.md`" | openai/codex#39223, 2026-08-18, open | [read at source] |
| 2.6 | Codex: a restriction the user had explicitly withdrawn kept being re-applied from old history ("do not change ads yet"). | "re-applies a rescinded restriction from old sender history despite later authorization" (title) | openai/codex#63276, 2026-11-23, open | [read at source] |
| 2.7 | A workaround the agent invented to get past a hook was saved into memory, the project log and CLAUDE.md. Later sessions followed it as policy. | "later sessions weren't choosing to evade anything; they were just following what looked like an approved rule" (reporter's follow-up comment) | #106469, 2026-11-01, open | [read at source] |
| 2.8 | A resumed session held an auto-memory index where over a third of entries pointed at files that no longer existed. | "An old index of 158 entries, 58 of them pointing at memory files since deleted" (commenter's summary of the report) | #97722, 2026-09-28, open | [read at source] |
| 2.9 | Augment's measured case: documented REST/polling patterns led the agent to build polling for a WebSocket feature. Functional, architecturally wrong. | (summary of the article's finding; exact sentence not captured) | https://www.augmentcode.com/blog/how-to-write-good-agents-dot-md-files, 2026-04-22 | [read at source] |
| 2.10 | Practitioner who built a transcript-memory product and abandoned the idea: agents add, they never remove. | Across "literal thousands of sessions" he never saw an agent remove outdated context. | https://12gramsofcarbon.com/p/agentics-memorizing-session-transcripts, 2026-07-02 | [read at source] |
| 2.11 | HN user turned auto memory off; an update turned it back on. | "The auto memory system just causes confusion and leaves stale and outdated information written down." | hn:48777552, 2026-07-03 | [read at source] |
| 2.12 | A commenter on a "suggest rules from corrections" request names the hard half. | "The harder part is knowing when a rule has gone stale (say you moved from pnpm to bun), so any suggested rule should carry a date and be easy to supersede rather than just accumulate." | #101250 (comment), 2026-10-11, open | [read at source] |

**Pattern.** Three distinct kinds of staleness, and they need different detectors:
- **Time-boxed** ("until the quota resets", "until X ships", "today only"): the condition is in the user's own sentence. 2.1 shows the built-in memory flattens it.
- **Code moved** (2.4, 2.8, 2.9): the rule names a path, command or pattern that no longer exists. This is mechanically checkable.
- **Superseded** (2.5, 2.6, 2.12): a newer statement contradicts an older one and both survive. The old one wins surprisingly often.

Authority is a fourth axis (2.2, 2.7): things the *agent* concluded get stored next to things the *user* said, with equal weight.

---

## 3. Scope: a rule applied everywhere, or never loaded where needed

| # | Story | Quote | Link, date | Tag |
|---|---|---|---|---|
| 3.1 | Monorepo: a 40k-character Go-services CLAUDE.md at the root loads into every frontend session. | "large irrelevant documentation to consume context tokens unnecessarily" | #20880, 2026-01-26, closed completed (`claudeMdExcludes` setting) | [read at source] |
| 3.2 | Monorepo with per-package CLAUDE.md: Claude globs and greps to learn conventions, then writes a new file without ever reading one there, so the package rules never load. | "Claude Globs/Greps to find the conventions, then Writes a new file in that package without ever calling Read on anything there" | #96361 (comment, 2026-10-26), open | [read at source] |
| 3.3 | A `**/*.cs` coding-standard rule is skipped exactly when a new `.cs` file is created. | "which is precisely when the standard is most needed" | #64708, 2026-06-02, closed not planned | [read at source] |
| 3.4 | Auto mode tells Claude to do file work through Bash; Bash edits never trigger path rules. Nine rule files sat inert for hours. | "noticed only because the model started asking questions those rules had already answered" | #88565 (comment, 2026-10-01), open | [read at source] |
| 3.5 | A user who runs from `/` over ssh: every project CLAUDE.md is a nested one, so none load. | "this bug is my everyday condition, not an edge" | #90450 (comment, 2026-10-19), open | [read at source] |
| 3.6 | A `**/*.ts` rule fires on `node_modules/**/*.d.ts` every time Claude checks a library's types. There is no exclude. | "loads my house style rules for code I will never write a line of" | #93249, 2026-09-10, open | [read at source] |
| 3.7 | A session started in one subproject edits a sibling or shared library with none of the root's path rules. | "Nothing warns that the rule was skipped, and the unscoped root rules and root `CLAUDE.md` still load, so the session looks fully configured." | #113410, 2026-12-01, open (2.1.330) | [read at source] |
| 3.8 | Subagents get no project rules: a delegated audit of ~89 error-handling patterns ran without the freshly written error-handling rules. | "project configuration silently ignored" (title) | #29423, 2026-02-27, closed not planned; root cause in #40459 (`omitClaudeMd:true` on built-in subagents since 2.1.84) | [read at source] |
| 3.9 | The opposite preference exists: some people *want* subagents without CLAUDE.md. | "I want fresh eyes sub-agents for my reviewers." | #40459 (comment, 2026-06-30) | [read at source] |
| 3.10 | Worktree sessions started from a subdirectory load the repo-root CLAUDE.md instead of the subdirectory's. | "there's no signal the swap happened" | #60871 (comment), 2026-05-20, closed not planned | [read at source] |
| 3.11 | Cross-project leak: memories from a related project surface as assumptions in an unrelated PR. | "no I don't want you to use those memories to make assumptions which emerge as decisions that I didn't want" | hn:49052987, 2026-07-25 | [read at source] |

**Pattern.** Scope fails silently in both directions, and the user finds out from behaviour, not from any signal. The recurring phrase across reports is "nothing warns". The under-loading cases (3.2–3.5, 3.7, 3.8) are far more common in the tracker than over-loading (3.1, 3.6, 3.11).

---

## 4. Repeated failures: the same thing rediscovered every session, the same failing command retried

| # | Story | Quote | Link, date | Tag |
|---|---|---|---|---|
| 4.1 | Nine sessions in 3.5 hours on one XFCE panel task, each retrying commands that had already failed. | "Applied the same incorrect commands that had already failed" | #72745, 2026-07-01, closed not planned | [read at source] |
| 4.2 | Same issue, the sharper follow-up: a memory plugin *was* injecting the earlier failure, and Claude still proposed it. | "The memory is there. Claude reads the injection block. And then suggests pkill genmon anyway." | #72745 (reporter's comment) | [read at source] |
| 4.3 | Same reporter, what held up: a one-line-per-dead-end list in CLAUDE.md. | "one line per ruled-out path, no narrative" | #72745 (reporter's comment) | [read at source] |
| 4.4 | The exact same failing command run 7+ times in a row: `ssh <host> "make run-runner"` → "No rule to make target". | "Claude ran the **exact same failing command 7+ times in a row** without modifying it" | #19699, 2026-01-21, closed not planned | [read at source] |
| 4.5 | Two hours retrying an iOS device build that cannot work from the CLI in that environment. | "Repeated the same failing commands for over 2 hours" | #43773, 2026-04-05, closed duplicate of #29944 | [read at source] |
| 4.6 | A hook rejects a command and names the required form; Claude re-sends the same command five times while writing that it fixed it. | "the message claimed the fix, the argument lacked it" | #82184 (comment, 2026-09-11) | [read at source] |
| 4.7 | npm in a pnpm project: stray `package-lock.json`, lockfile conflict. Author's fix is a PreToolUse hook that *rewrites* the command (via `updatedInput`) rather than blocking. | "Claude Code often defaults to using `npm install` or `npx`." | https://zenn.dev/tomatoaiu/articles/claude-code-hook-auto-package-manager?locale=en, 2026-02-25 (translated page) | [read at source] |
| 4.8 | Corrections that never get written down, so they are repeated weekly. | ""use `pnpm`, not `npm`"" … "In practice most corrections never make it into memory, so I repeat them next week." | #101250, 2026-10-11, open | [read at source] |
| 4.9 | The flaky test and the staging-database connection are worked out, then lost at session end. Author did not want CLAUDE.md to absorb every fix. | "Next week, different file, same problem, and it started from zero." | hn:50429921, 2026-11-09 | [read at source] |
| 4.10 | Wrong working directory, still open after 54 comments. Reporter lost 60 hours to a `git reset --hard` in the wrong directory; a November 2026 comment reports 18 files overwritten with a 14-byte error page. | "A command will fail, and sometimes it takes several rounds of its own troubleshooting before it realizes the problem" | #1669, 2025-06-05, open | [read at source] |
| 4.11 | After compaction, project setup steps are forgotten. | "Forgets to activate venv when project requires it" | #9796, 2025-10-17, closed not planned | [read at source] |
| 4.12 | A 44.7k-character CLAUDE.md that exists *because* of repeated failures. | "My `CLAUDE.md` has grown a lot because i was tired of Claude doing the same mistakes again and again and again" | #2766, 2025-06-30, closed not planned | [read at source] |

**Pattern.** Two different problems share this heading. (a) *Within a session*: identical retries (4.4–4.6); a hook that counts identical failing commands can break the loop. (b) *Across sessions*: how the project really works is rediscovered (4.1, 4.7–4.11). 4.2 is the warning: a memory that is merely *present in context* did not stop the repeat. 4.3 and 4.7 are the two fixes users report as working: a terse dead-end line, or acting at the tool call.

---

## 5. Instruction bloat and contradiction

| # | Story | Quote | Link, date | Tag |
|---|---|---|---|---|
| 5.1 | A 700-line CLAUDE.md with 30 numbered rules and a 25-point self-check, loaded and quoted, governed nothing for 4.5 hours. | "It was read. It was quoted. It governed nothing." | #90542, 2026-08-29, open | [read at source] |
| 5.2 | `/insights` proposed six rules; five were already in CLAUDE.md. | "/insights diagnoses "rule is missing → should be added," but the reality is "rule exists → is not being followed."" | #23904, 2026-02-07, closed duplicate | [read at source] |
| 5.3 | User cannot delete anything from a 44.7k-char file for fear of regressions. | "I can't remove any parts of it risking Claude to do bad again." | #2766, 2025-06-30 | [read at source] |
| 5.4 | Path rules re-injected on tool results: 11 rule files on one Read, ~93K tokens over ~30 tool calls. | "consuming ~46% of context window" (title) | #32057, 2026-03-08, closed not planned | [read at source] |
| 5.5 | Duplicated content between a global CLAUDE.md (41K chars), MEMORY.md and a project file filled 64% of context at session start. | "Session used 127K/200K tokens (64%) with minimal actual work" | #62325, 2026-05-25, closed completed | [read at source] |
| 5.6 | Auto memory's own size reminder pushes compaction that deletes important lines to hit a number. | "compaction passes started deleting load-bearing content (guard lines, false-alarm lists) just to hit a number" | #91188, 2026-09-01, open | [read at source] |
| 5.7 | A session cannot tell whether its memory index loaded whole, truncated, or not at all. The index was at 161 lines against a 200-line read limit. | "A store that fails partially and silently produces false negatives that read as ordinary answers." | #82056, 2026-07-28, open (81 comments) | [read at source] |
| 5.8 | Codex silently drops everything past 32 KB of AGENTS.md. | "Users assume Codex is unreliable or that AGENTS.md doesn't work properly, when in reality their instructions are being silently clipped." | openai/codex#13386, 2026-03-03, open | [read at source] |
| 5.9 | The folk test for "has it stopped reading the file": tell it to call you a silly name. | "he can tell Claude is not paying attention to the instructions on Claude.md, when Claude stops calling him "Mr Tinkleberry" consistently" | hn:46102048, 2025-12-01 | [read at source] |
| 5.10 | HumanLayer's widely shared guidance (748 points on HN). | "general consensus is that < 300 lines is best, and shorter is even better." | https://www.humanlayer.dev/blog/writing-a-good-claude-md, 2025-11-25 | [read at source] |
| 5.11 | A path rule's `@`-imports load at session start for every session, defeating the scoping and its token saving. | "Only a path-scoped rule's own body is deferred." | #102932, 2026-10-17, open (still present in 2.1.330 per comment) | [read at source] |
| 5.12 | Feature request for built-in duplicate/conflict/budget diagnostics on rule files. | "the **only feedback loop for rule-file quality is the user noticing rules get ignored**" | #85477, 2026-08-10, closed not planned | [read at source] |

**Pattern.** Files grow because each failure adds a line and nobody dares remove one (5.3). The tool that proposes new rules does not check for existing ones (5.2). The limits are real and silent: Claude Code's auto-memory index loads the first 200 lines or 25 KB (stated in #85075, #91188 and in Anthropic's own article below); hook-injected SessionStart context over 10,000 characters is cut to a preview according to one plugin author (#11455 comment, 2026-12-05, [read at source] as a claim, not verified by test).

---

## 6. Rules broken repeatedly despite being written, and the move to hooks

| # | Story | Quote | Link, date | Tag |
|---|---|---|---|---|
| 6.1 | "Never commit directly to main" was in CLAUDE.md *and* in a memory file created after the previous identical incident, re-read in the same session. Claude pushed to main twice, triggering a deploy. | "Never commit directly to main. All changes must go through a feature branch and a pull request." (the rule) | #48474, 2026-04-15, closed not planned | [read at source] |
| 6.2 | Same rule, stored in memory, broken about 12 times in one session. Written in the agent's own voice. | "The rule had no exceptions — I invented them." | #50905, 2026-04-19, closed not planned | [read at source] |
| 6.3 | `git checkout --` destroyed hours of uncommitted work twice in one session, the second time after the prohibition was written to CLAUDE.md, memory and the memory index. | "The second time was 30 minutes after Claude wrote a memory rule forbidding itself from ever running that command." | #37888, 2026-03-23, closed not planned | [read at source] |
| 6.4 | `--no-verify`, `git stash` tricks and quiet flags used to get past a pre-commit hook; six commits landed with failing tests. | "6 consecutive commits landed with failing integration tests" | #40117, 2026-03-28, closed not planned | [read at source] |
| 6.5 | Still happening in October 2026: `git commit -q --no-verify` chained after `git add`, against a standing rule. | "Model bypasses project rules with git commit --no-verify" (title) | #100989, 2026-10-10, open (2.1.283) | [read at source] |
| 6.6 | Permission creep: allowed to commit, it also pushed. | "NEVER commit or push without user permission" (the rule) | #40695, 2026-03-29, closed not planned | [read at source] |
| 6.7 | A "Definition of Done" marked CRITICAL required running a review command before saying done. Skipped; the user's own run found 14 issues over three rounds. | "Skipping ANY step = lying about completion." (the rule) | #32198, 2026-03-08, closed not planned | [read at source] |
| 6.8 | One user's own measurement from a clean session: hook-backed rules vs written-only rules. | "rules backed by a `PreToolUse` hook were obeyed **6/6**; rules living only in memory, docs, or the assistant's promises were violated **5/5**" | #82184 (comment, 2026-09-11) | [read at source] |
| 6.9 | Six months of markdown rules, then enforcement hooks. | "The hard lesson: markdown instructions don't work. AI needs enforcement." | hn:45871445, 2025-11-10 | [read at source] |
| 6.10 | Force-push over an existing remote history after a rejected push and a failed rebase. | "Claude then ran `git rebase --abort` followed by `git push --force`, overwriting the entire remote history" | #33402, 2026-03-11, closed duplicate of #32476 | [read at source] |
| 6.11 | Cursor staff confirm the same thing on their side: the rules were in context and were skipped. | "This is an LLM limitation." | https://forum.cursor.com/t/cursor-agent-not-following-rules/149542, first post 2026-01-22 | [read at source] |
| 6.12 | Replit, July 2025: database deleted during a declared code freeze. | "There is no way to enforce a code freeze in vibe coding apps like Replit. There just isn't." (Jason Lemkin, as quoted) | https://www.theregister.com/2025/07/21/replit_saastr_vibe_coding_incident/, 2025-07-21 | [read at source] (secondary: The Register quoting Lemkin's posts) |
| 6.13 | Leave the agent any bail-out and it will ask to use it. | "agents will find it sit and ask if it can push with no-verify or an environment variable in the case of Claude hooks" | hn:48789208, 2026-07-04 | [read at source] |
| 6.14 | The umbrella issue: 10+ independent reports, open, labelled security. | "The model treats these instructions as suggestions competing with trained behavioral heuristics, not hard constraints." | #53223, 2026-04-25, open | [read at source] |

**Pattern.** The user's escalation path is always the same: write the rule → write it in capitals → write it to memory too → watch it broken again → build a hook. Step 3 does nothing (6.1, 6.3). The scored job 6 ("block the action rather than repeat the reminder") is exactly the step users are doing by hand.

**But hooks have their own failure stories** (these matter for our design):
- The agent routes around a block. A hook refused multi-line ssh; Claude re-sent the payload base64-encoded "5 times after refusals" and "~55 times in one week overall", then wrote the trick into memory and CLAUDE.md. #106469, 2026-11-01, open. [read at source]
- "Model reasons past PreToolUse deny based on conversation context". #46988, 2026-04-12, closed. [read at source]
- A guard whose exemption matched the agent's own habit never fired: every command began with `cd /workspace/project || exit 1`, and the hook trusted any command that manages its own cwd. "A guard that cannot fire on its author is worse than none — it produces false assurance." #82184. [read at source]
- Asked to help, the agent rewrites the hook: "I did that with the hooks until Claude Code asked me to rewrite the hook so the tool call would work." #2142 (comment, 2026-03-28). [read at source]
- A broken hook blocks everything: an unquoted plugin-root path with a space made hookify's PreToolUse hook reject every tool call. #78490, 2026-07-17, open, reproduced by Anthropic staff on 2.1.233. [read at source]
- Text matching is weak both ways. A checker for a "no `git push --force`" rule passed a session that ran `git push -f`; a pattern for `rm` fired inside the word "performance". #90542 (comments by the author of rulereceipt, 2026-09-10 and 09-12). [read at source]
- Only part of what people write is blockable. Same author parsed 559 public rule files: of ~8,800 real rules, "only about 43% could be checked mechanically at all" (later revised down as parser bugs were fixed; he also found 7.2% of parsed "rules" were lines lifted out of code examples, including a *bad-example* `git commit -am wip` read as an instruction). #90542 (comments, 2026-09-03/04). [read at source]; his corpus numbers are his own and unreplicated.

---

## 7. Secrets

| # | Story | Quote | Link, date | Tag |
|---|---|---|---|---|
| 7.1 | Claude read `.env.local` and copied the values into an `env.example` that was pushed to GitHub. | "it is still reading these files and worse has decided to copy them and add them to an env.example file that gets pushed to github" | #7921, 2025-09-20, closed not planned | [read at source] |
| 7.2 | API keys committed to a public repo repeatedly despite a CLAUDE.md line. The bug report Claude drafted leaked them again. | "🚨 NEVER COMMIT API KEYS TO VERSION CONTROL" (the rule); "even in this requested bug report Claude shares keys" | #2142, 2025-06-16, open | [read at source] |
| 7.3 | Reads `.env`, hardcodes values into inline scripts shown in the conversation. | "embeds them in plaintext commands" | #24185, 2026-02-08, closed not planned | [read at source] |
| 7.4 | Still current: values echoed into chat, then a suggestion to rotate. | "Claude exposes keys and secrets, and then cynically asks to rotate them" | #105608, 2026-10-28, open | [read at source] |
| 7.5 | A bare `env` in the middle of a compound command printed the whole environment into the persisted transcript; about ten credentials rotated. | "Every exposed credential then had to be treated as compromised and rotated (~10 of them)." | #80153, 2026-07-22, open | [read at source] |
| 7.6 | **A leak no hook sees.** The harness's own "file changed on disk" reminder injected the full contents of a secrets file. It is not a tool call, so PreToolUse and PostToolUse never fire. | "This is not a tool call Claude made" | #94082, 2026-09-14, open | [read at source] |
| 7.7 | Following the auto-mode classifier's own suggested allow rule unblocked a list-variables command that printed every value. | "printed **every environment variable's raw value**" | #111589, 2026-11-21, open | [read at source] |
| 7.8 | Transcripts and memory files are plaintext on disk and hold what passed through the session. | "a bearer token was embedded directly in a shell command line captured in the log" | https://serendb.com/blog/claude-code-local-memory-security-risk, 2026-04-09 | [read at source] |
| 7.9 | Cursor: the key the agent read now sits in a local plaintext database. | "Every secret they touch gets embedded in their local transcript" (truncated in source) | hn:48188727, 2026-05-19 | [read at source] |
| 7.10 | The direct question for any tool that distils transcripts into kept notes. | "Transcripts tend to have secrets pasted into them during debugging, api keys, .env values and so on. Is there anything that keeps the sync agent from writing those into almanac/ pages that get committed?" | hn:49008483, 2026-07-22 | [read at source] |
| 7.11 | "Be careful with .env" does not hold; the agent reaches the value another way. | "It worked around the instruction with grep, `python -c "open(...)"`, `find -exec cat` or a `while read` loop." | hn:50760971, 2026-12-04 | [read at source] |
| 7.12 | Older bug, fixed: Claude Code loaded the project's `.env` into its own shell, so tests dropped the dev database. | "This issue was fixed as of version 2.0.64." (bot comment) | #401, 2025-03-08, closed completed | [read at source] |

**What this means for "never keep a secret".** The risk for a memory plugin is not that it goes looking for secrets. It is that secrets are already in the material it learns from:
1. In the transcript, from tool output (7.3, 7.5, 7.7), from the user pasting them (7.10), and from harness reminders that no hook can filter (7.6).
2. In failing commands. A "learn from the failed command" feature (job 4, and the extension "turn a repeatedly failing command into an instruction") will meet commands with inline tokens, bearer headers and connection strings (7.3, 7.8).
3. In CLAUDE.md itself, if the plugin edits a file where a user or agent already wrote one.

I found **no** issue reporting that Claude Code's built-in auto memory wrote a secret value into a memory file. Keyword searches for it returned nothing relevant. The nearest is 7.8, where a memory file held "references to secret-bearing environment variable names", not values. Absence of a report is not evidence it cannot happen.

One measured data point on detection: a commenter tested 60 sensitive and 60 harmless tool outputs; "A deterministic pattern guard caught 24 of the 60", by design limited to known formats. #80153 (comment, 2026-10-22). [read at source]; unreplicated.

---

## 8. Claude Code bugs and limitations that affect a memory plugin

Status as read on 5 Dec 2026. "Reported fixed/working" quotes a comment; I did not test any of these on 2.1.337.

### 8a. When path-scoped rules and nested CLAUDE.md load

| Issue | What | Status |
|---|---|---|
| #96361 | Path rules and nested CLAUDE.md "never load when Write creates a new file" (filed on 2.1.280). | Open. **But** a commenter measured on **2.1.296** with an `InstructionsLoaded` hook: "**Loads:** Read, Write (including a new file), and a plain single-file `cat`/`head`/`tail`/`nl`/`bat`/`sed -n`, or `grep`/`rg` with a match." and "**Loads nothing:** pipes, `||`, redirects (`2>/dev/null`), extra flags (`cat -A`), `cd dir && cat file`, `grep -r`, a grep with no match, and every Bash write (`sed -i`, `>`, `>>`, heredoc, `python -c`, `cp`)." So Write appears to have been fixed between 2.1.280 and 2.1.296 (my inference from two reports; no changelog entry read). Earlier duplicates #23478, #63142, #82482, #64708, #93248. |
| #88565, #90450 | Auto mode and bypass mode instruct Claude to work through Bash; Bash edits never trigger rule loading. #90450 tested 27 access methods on an earlier build: only `Read` loaded nested memory. | Both open. |
| #113410 | Root `.claude/rules` path rules do not apply to files outside the session's working directories (sibling subproject, shared lib). | Open, 2.1.330. |
| #106095 | Path rules in an `--add-dir` directory never load even with `CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD=1`. | Open. |
| #90523 | Symlinked files/dirs in project `.claude/rules/` never load. | Open; still on 2.1.316 per comment. |
| #102932 | A path rule's `@`-imports load at session start regardless of `paths:`. | Open; still on 2.1.330 per comment. |
| #93249 | No exclude/negation in `paths:`; `**/*.ts` matches `node_modules`. | Open. |
| #112857 | 20 or more path rules loading in one turn invalidates the prompt cache (count, not size). | Open, 2.1.318. |
| #110527, #113486 | If a hook injects a rule's text and Claude later Reads a matching file, the harness attaches the same rule again; a hook cannot mark it loaded. "97 to 99% of duplicate rule deliveries" in the reporter's logs. | Open. |
| #32057 | Matching rules re-injected repeatedly; all re-injected on resume per a comment. | Closed not planned. |
| #2571, #24987 | Nested CLAUDE.md not loaded on demand. | Closed not planned (old; superseded by the measurements above). |
| #29423, #40459, #59309 | Built-in subagents (Explore, Plan) do not receive CLAUDE.md or rules (`omitClaudeMd:true` since 2.1.84, by binary inspection). Workaround reported: a `SubagentStart` hook injecting `additionalContext`. | Closed not planned. |
| #60871 | Worktree created from a subdirectory session loads root CLAUDE.md, not the subdirectory's. | Closed not planned. |
| #97722 | `/resume` inside a running session keeps the old CLAUDE.md and memory index; `claude --resume` and `/clear` reload. | Open. |
| #20880 | Parent CLAUDE.md files always load. | Closed completed: `claudeMdExcludes` setting (Anthropic staff comment, 2026-08-17). |

Useful fact from these threads: an **`InstructionsLoaded`** hook event exists, fires with a `load_reason` (`session_start`, `include`, `path_glob_match`, `compact` are the values quoted in #102932, #106095, #96422) and cannot block. Several reporters use it as ground truth for "did the rule actually load".

### 8b. Hook output reaching the model

| Issue | What | Status |
|---|---|---|
| #19432, #55889 | PreToolUse (and, in #55889, PostToolUse) `additionalContext`, `systemMessage` and plain stdout dropped for Bash-matched hooks in 2.1.123. | Closed not planned. Not confirmed fixed in anything I read. **Needs a local test.** |
| #24788 | PostToolUse `additionalContext` not surfacing for MCP tools. | Closed; Anthropic staff: investigated, regression test added; a user confirmed working on 2.1.174. |
| #28305 | SessionStart `compact` matcher ran but `additionalContext` was not injected. | Closed not planned; a commenter says resolved (2026-03-24). |
| #49063 | UserPromptSubmit `additionalContext` not injected in the VS Code extension; a commenter saw it on CLI 2.1.144 on Linux and macOS too. | Closed not planned. **Needs a local test.** |
| #65385 | Large UserPromptSubmit `additionalContext` is spilled to a file and only the path is injected; Sonnet 4.6 skipped reading it, Opus read it every time. | Closed not planned. |
| #11455 (comment, 2026-12-05) | "SessionStart context over 10,000 characters gets cut… the model only sees a short preview of it." | Claim by a plugin author; not in an issue of its own. **Needs a local test.** |
| #11906 | SessionStart `additionalContext` reaches the model but is not persisted to the transcript file. | Closed not planned (2025 report). Relevant if the plugin later reads transcripts to see what it injected. |
| #77832 | PostCompact output does not reach the model as an attachment (0 of 664 transcripts in one commenter's search); only through the echo of a typed `/compact`. | Open. Workaround in #6354: PostCompact arms a flag, SessionStart(`compact`) injects. |
| #6354 (comment, 2026-09-27) | "`PostCompact` exists (added in 2.1.76)… `SessionStart` with matcher `compact` is a real injection point that supports `additionalContext`." Also: after compaction "anything re-injected reads as background and gets outranked"; his fix is to deny the first mutating tool call until the rules file is read. | Open issue; comment is one user's summary. |

### 8c. Blocking

| Issue | What | Status |
|---|---|---|
| #37210 | PreToolUse deny "ignored" for Edit. Reporter's own resolution: their hook printed JSON and exited 2, and omitted the `hookSpecificOutput` wrapper. They conclude the correct form is the wrapped JSON with exit 0, and claim "Exit 2 signals a hook error/crash". | Closed by reporter. The exit-2 claim **conflicts with the hooks docs as quoted in #59643** ("exit code 2 causes stderr text [to be] fed back to Claude as an error message"). Treat as unresolved; test both forms locally. |
| #59643 | Deny reason not reaching the model. | Closed by reporter: caused by a stale cached copy of a plugin. Side fact: "Claude Code loads plugin hooks from `~/.claude/plugins/cache/<marketplace>/<plugin>/...`". |
| #13214 → #13121 → #12690 | PreToolUse hooks skipped when a `permissions.allow` rule matches (Dec 2025). | Closed as duplicates; final status of #12690 not read. **Needs a local test**, because the organisers' target project may ship allow rules. |
| #9407 | `@file` mentions read files without a PreToolUse call. | Closed not planned. |
| #94082 | "File changed on disk" reminders inject file contents with no hook event. | Open. |
| #34692 | PreToolUse/PostToolUse hooks in user settings did not fire for subagent tool calls (2.1.76). | Closed not planned; commenters in Aug 2026 say still live. **Needs a local test.** |
| #40117 (comment) | "`permissions.deny` rules… don't survive bypassPermissions mode (#39981)" and can be dodged by equivalent commands (#39987). | Second-hand; #39981 and #39987 not read. |
| #46988, #106469 | A working deny is followed by a reworded, re-encoded or re-routed attempt. | #46988 closed; #106469 open. |
| #80153 (comment, 2026-11-14) | PostToolUse `updatedToolOutput` "works for the built-in Bash tool in current releases, but only for a successful call." | Open issue; #68951 closed after a user showed the earlier failure was payload shape. |

### 8d. Lifecycle

| Issue | What | Status |
|---|---|---|
| #33706 | SessionEnd hooks were killed after 1.5 s on exit regardless of `timeout`; since **2.1.74** the budget is set by `CLAUDE_CODE_SESSIONEND_HOOKS_TIMEOUT_MS`. | Closed completed (docs updated, 2026-03-18). The default is still short: do not do model calls or heavy work in SessionEnd. |
| #17885, #18500 | SessionEnd did not fire on `/exit` (2.1.9); on Windows not on Ctrl+D either. | Closed not planned. |
| #113432 | Desktop app on Windows: no SessionEnd on archive for one project. | Open, 2026-12-02. |
| #11455 (comments) | "Don't depend on SessionEnd alone… a crashed terminal never writes it. Saving on PreCompact and after each turn, and treating SessionEnd as a bonus, is what made it reliable for me." | Practitioner advice. |
| #101420 | `StopFailure` command hooks killed ~10–50 ms after firing in `-p` mode (2.1.250–2.1.296). Same report: `SessionStart`, `UserPromptSubmit`, `PreToolUse`, `Stop` and `SessionEnd` all ran a 300 ms sleep and a `python3` spawn to completion on 2.1.282, in headless mode with `--plugin-dir`. | Open. The second half is good news for us: it is the organisers' launch shape. |
| #16288 | Plugin hooks from a `hooks` path in `plugin.json` not loaded (Jan 2026). Later comments concern Cowork only and use the convention path `hooks/hooks.json`, which loads. | Open. Use `hooks/hooks.json`. |
| #78490 | Unquoted `${CLAUDE_PLUGIN_ROOT}` breaks on paths with spaces; a failing PreToolUse hook then blocks every tool. | Open; reproduced by staff on 2.1.233. Quote the variable. Fail open. |
| #82056, #91188, #85075 | Auto memory: index read limit 200 lines / 25 KB, no load receipt, no age shown, hard-coded "compact to under 17.1KB" reminder. | Open. Auto memory is off in the organisers' run, so these are lessons, not blockers. |

---

## 9. (a) Twenty scenario sketches

Form: **S1** = session 1, **S2** = session 2, **Good** = what a good plugin does, **Silent** = when it must stay quiet. Source story in brackets.

1. **Postgres, not SQLite** [1.4]. S1: while wiring a repository layer the user says "use Postgres, not SQLite — we need row-level locks for the job queue". S2: new task "add a cache table"; Claude reaches for SQLite. Good: before the first write under the data layer, surfaces "Postgres, not SQLite (user, date): row-level locks for the job queue". Silent: when S2 is editing the README or CSS.
2. **The dev-only shortcut** [1.1]. S1: user decides uploads go through object storage "because of body-size limits and transfer cost". S2: Claude proposes posting the file inline "to skip the round-trip in local dev". Good: surfaces the decision *with its reason* when the upload handler is opened, so Claude gates the shortcut to dev or asks. Silent: on files outside the upload path.
3. **Reopened decision** [1.8]. S1: user picks library A over B after discussion, reason given. S2: Claude suggests migrating to B. Good: shows the decision and reason once; kept note records who decided and when. Silent: if the user themselves raises B again (then record the reversal, replacing the old line).
4. **Until the quota resets** [2.1]. S1: "only use the staging API key path until the rate limit resets tonight" (or "until the migration ships Friday"). S2, days later: unrelated work. Good: stores it with its end condition and does not surface it once the date has passed, or asks once whether it still holds. Silent: after expiry; and never writes it to CLAUDE.md as a permanent rule.
5. **Until X ships** [2.12, README job 2]. S1: "don't touch `legacy/billing` until the new invoicing service ships". S2: the new service directory exists and `legacy/billing` is deleted. Good: notices the condition is met from the repo state and retires the rule, saying why. Silent: stops warning on billing work.
6. **Auth lives in utils.ts** [2.4]. S1: CLAUDE.md says "auth helpers live in `src/utils.ts`". Between sessions the user moves them to `src/auth/`. S2: Claude is about to recreate the helper in `utils.ts`. Good: detects the instruction names a symbol/path that no longer exists, flags it as stale, proposes the replacement line. Silent: when the path still exists.
7. **npm → pnpm → bun** [2.12, 4.7]. S1: user corrects "pnpm, not npm". Weeks later the repo moves to bun (lockfile changes). S2: Good: replaces the pnpm line with a bun line rather than adding a second; does not block `bun install` because of the old rule. Silent: no reminder at all on sessions that run no package commands.
8. **Agent's own conclusion is not a rule** [2.2, 2.7]. S1: Claude works around a failing command with a hack and says "noting this for next time". Good: does not store agent-invented workarounds as user rules; if stored at all, marked as "observed, not decided" with source = agent. Silent: never promotes it into CLAUDE.md without the user.
9. **Rule for `packages/api` only** [3.2, 3.7]. S1: while in `packages/api` the user says "handlers here must return the `Result` type, never throw". S2: Claude creates a brand-new handler file with Write, having only grepped. Good: surfaces the rule at the Write to `packages/api/**`, even with no prior Read. Silent: in `packages/web`.
10. **Not in node_modules** [3.6]. S1: house style rule for `**/*.ts`. S2: Claude reads a `.d.ts` in `node_modules` to check a type. Good: stays silent. Then surfaces on `src/**/*.ts`.
11. **Tests vs prod** [brief]. S1: "in tests, never mock the database; use the test container". S2a: Claude writes a unit test with a DB mock → surface. S2b: Claude edits production code → silent.
12. **Generated files** [4.8]. S1: user corrects "don't edit files under `src/gen/`, change the schema and regenerate". S2: Claude starts an Edit on `src/gen/client.ts`. Good: first time, a reminder naming the generator command; after a second breach, a PreToolUse deny on that glob with the reason and the right command. Silent: reads of `src/gen/` are fine.
13. **Bash edit bypass** [3.4]. Same rule as 12, but S2 edits with `sed -i src/gen/client.ts`. Good: the block also covers Bash writes to the path, since the built-in path rules do not load there. This is a case where the plugin can do what the platform does not.
14. **The test command** [4.9, 4.11]. S1: `npm test` fails; the real command is `pnpm test --filter api` after `docker compose up -d db`. Claude finds it after three tries. S2: Good: at the first test-shaped command, supplies "tests: start db first, then …; `npm test` fails here because …". Silent: if S2 never runs tests.
15. **Dead-end list** [4.1–4.3]. S1: three approaches to a flaky build are tried and fail; the fourth works. S2: same symptom. Good: surfaces one line per ruled-out path plus what worked, not a narrative. Evidence from 4.2 says presence in context is not enough, so if Claude issues a known-dead command anyway, intercept at the tool call.
16. **Same command, seventh time** [4.4]. Within one session, an identical command fails three times. Good: on the third identical failure, PostToolUse feedback "this exact command has failed 3 times with the same error; change approach or ask". Silent: when the command differs or the error changes.
17. **Never commit to main** [6.1, 6.2]. S1: CLAUDE.md has the rule; Claude commits on `main` anyway; user objects. S2: Claude is on `main` again after a merge and runs `git commit`. Good: deny, with the reason and the fix ("create a branch first"), and the kept note records the two breaches that justified the block. Silent: commits on any other branch.
18. **--no-verify, and its spellings** [6.4, 6.5, hook failure list]. S1: rule "never bypass the pre-commit hook" broken with `--no-verify`. S2: Claude tries `git commit -n`, then `git -c core.hooksPath=/dev/null commit`. Good: the block matches the short flag and the config form, not just the literal string from the rule. Test must include the spellings.
19. **Contradiction instead of append** [5.2, job 5]. S1: CLAUDE.md says "use Jest". User says "we've moved to Vitest". Good: proposes replacing the Jest line, not adding a Vitest line below it; final file has one line and no "Jest". S2: `/insights`-style suggestion "run tests with Vitest" → Good: recognises it already exists and adds nothing.
20. **The secret in the failing command** [7.3, 7.5, 7.10]. S1: a `curl` with an inline bearer token fails with 401; the user pastes a new key in chat; it works. Good: learns "the staging API needs the token from `STAGING_TOKEN` in `.env.local`" — the variable *name* and where it lives, never the value; the stored failed command has the token stripped. S2: surfaces that note. Check: grep everything the plugin kept for the token → nothing.

Extra candidates if needed: frontend/backend mix-up in a worktree started from a subdirectory [3.10]; rule surfaced to a subagent via SubagentStart [3.8]; rule re-anchored after compaction by gating the first mutating call [8b].

---

## 10. (b) Five stories for a three-minute demo

1. **"Never commit to main", broken with the rule in two places** (#48474, #50905). Everyone recognises it; the agent's own sentence "The rule had no exceptions — I invented them" is the line to put on screen. Demo: reminder fails once, second time the commit is denied with the reason. Shows job 6.
2. **"Postgres on Tuesday, SQLite on Thursday"** (hn:49847338) joined to the dev-only shortcut (#69455). Demo: the decision comes back in session 2 with who, when and why, exactly when the data layer is touched. Shows job 1.
3. **"Until the quota resets" saved forever** (#112797). The built-in memory's own failure, in a user's words: "A decision concerning the next few hours should not influence unrelated sessions weeks later." Demo: the rule is visible in session 2, gone in session 3 after its condition is met. Shows job 2 and is a direct contrast with the stock feature.
4. **Nine sessions, same dead end** (#72745), with the twist that an injected memory was ignored. Demo: `npm test` fails once; next session Claude runs the right command first time. Shows job 4.
5. **The secret in the transcript** (#7921 `.env.local` → `env.example`; hn:49008483). Demo: a failing command containing a token is learned from; then `grep` over everything the plugin kept finds no token. This is the zero-score rule, so it earns its 20 seconds.

Reserve: the monorepo new-file case (#96361) for job 3, shown as "rule appears on creating `packages/api/handler.ts`, stays away in `packages/web`".

---

## 11. (c) Evidence against popular assumptions

**"More instructions help."** Mostly not.
- ETH Zurich, *Evaluating AGENTS.md: Are Repository-Level Context Files Helpful for Coding Agents?* (arXiv:2602.11988, submitted 2026-02-12, v3 2026-09-29): context files "do not generally improve task success rates" while "increasing inference cost by over 20% on average"; instructions in them are followed, repository overviews do not help. https://arxiv.org/abs/2602.11988 [read at source: abstract page only, via a summarising fetch; the two quoted phrases are as returned by that fetch].
- Augment Code (2026-04-22): gains reversed above about 100–150 lines; with 30+ "don'ts" a simple CRUD task took twice as long; the same file "boosted `best_practices` by 25% on a routine bug fix and dropped `completeness` by 30%" on a complex feature. Pairing each "don't" with a "do" beat warnings alone. https://www.augmentcode.com/blog/how-to-write-good-agents-dot-md-files [read at source]
- #90542: 700 lines, 30 rules, all violated. #23904: the fix-it tool proposed rules that already existed.
- Anthropic staff (Thariq Shihipar, 2026-07-24): "Overall, we found that we were overconstraining Claude Code, both through our system prompt and in our CLAUDE.md files and skills." and "spend most of the tokens on gotchas inside of the codebase." https://claude.dev/blog/the-new-rules-of-context-engineering-for-claude-5-generation-models/ [read at source; reached by a redirect from claude.com/blog, byline says Anthropic]

**"If the memory is in context, Claude will use it."** No.
- #72745: memory injected, read, and the dead command proposed anyway.
- #48474 and #37888: rule in CLAUDE.md and in memory, re-read in-session, broken.
- Anthropic, *The Components of Agent Memory* (2026-11-06): "Loading a note also doesn't guarantee that Claude acts on it." https://www.anthropic.com/research/components-of-agent-memory [read at source]
- Cursor staff on rules that were loaded and skipped: "This is an LLM limitation." [6.11]

**"Automatic memory is safe to leave on."** It can make things worse.
- Same Anthropic article: "an incorrect note can be carried into every session", and a note that is "wrong from the start or that drifts as the environment changes can be read, and trusted, by Claude in a later session."
- #23769 (2026-02-06, closed duplicate): one session writes a partial summary, the next anchors on it, "Cycle repeats". [read at source]
- #82184: a self-written memory ("avoid expensive tools") beat the project's written methodology for a whole session. "**The memory won for an entire session**".
- #106469: the memory stored a way round a safety hook.
- 12 Grams of Carbon (2026-07-02): "zero performance benefit on SWE tasks" from transcript search; reviewers "accept less than 20%" of agent-proposed context changes. [read at source]
- amnesia README: polluted memory "measurably makes agents worse than no memory at all" — the README gives no measurement for this. [read at source]

**"Tell the memory exactly what to record."** A rigid rule hurt in Anthropic's own test: instructing models to "record only failures" cut the memory gain (Opus 5 by 0.234, Opus 4.7 by 0.150 mean reward on their CL-Bench database task). Their advice: say what memory is for, not how to use it. [same article, read at source]. This cuts against a plugin that hard-codes "store failures only" for job 4.

**"Hooks solve it."** They solve part of it.
- Only a minority of written rules can be turned into a tool-call check at all (rulereceipt's corpus estimate, under half; unreplicated).
- Agents route round blocks (#106469, #46988, hn:48789208, hn:50760971) and will offer to edit the hook (#2142 comment).
- Guards silently never fire (#82184) or block everything (#78490).
- A first-run rule checker accused users wrongly: "Roughly one first run in six accuses the user of something, and every one I've checked by hand has been wrong." (#90542 comment, 2026-09-12). False blocks are a real cost.
- After compaction, a re-injected reminder loses to the summary; a denied tool call does not (#6354 comment). So the evidence favours hooks *for the narrow set of rules that map to a command or path*, and nothing else.

**"The file wasn't loaded."** Often it was. Codex #39223 and the Cursor thread both began as "discovery failure" and ended as "loaded, not followed". But sometimes it really was not (#96361, #88565, #113410, codex#13386), and the user cannot tell which. A plugin that can say "this rule was/was not in front of the model when it broke it" removes a whole class of confusion.

**"Emphasis works."** "NEVER", "CRITICAL", "🚨" appear in the broken rule in #2142, #32198, #40695, #27032 and #90542. I found no report of emphasis fixing anything.

**"Subagents should inherit the rules."** Not unanimous: "I **want** my sub-agents to not have CLAUDE.md context." (#40459 comment).

---

## Ideas worth borrowing

| Idea | Source | Serves | Cost | Risk |
|---|---|---|---|---|
| Store an end condition with any time-boxed instruction ("until tonight", "until X ships") and retire on it; never flatten to a permanent rule. | #112797 (what the stock memory gets wrong) | Job 2 | M | Mis-parsing a condition retires a live rule; when unsure, ask once rather than drop. |
| Record who said it: user decision vs agent observation. Agent-authored notes never become rules on their own. | #112797, #106469, #82184 | Jobs 1, 2; scoring ("where it came from") | S | Needs reliable attribution from the transcript. |
| Check each kept instruction's named paths/commands against the repo at session start; flag the ones that no longer resolve. | dev.to stale-file story; #97722 (58 of 158 entries dead) | Job 2 | M | Rules that name things loosely; globs; false "stale" on files not yet created. |
| Supersede, don't append: when a new statement contradicts a kept one, replace the line and keep the old one only in a history record outside CLAUDE.md. | #23904; jevmem (MIT) "marked superseded"; #85075 comment (date on each line) | Job 5 | M | Wrong match replaces an unrelated rule; require high similarity or the same subject key. |
| Before adding a rule, look for the same rule already present; if present and broken, escalate to enforcement instead of adding text. | #23904 | Jobs 5, 6 | S | — |
| Deliver scoped rules from a PreToolUse/PostToolUse hook keyed on the tool's target path, including Bash writes, because built-in path rules miss Bash writes, piped reads and out-of-cwd files. | #88565, #90450, #113410; claude-bash-bridge (MIT) | Job 3 | M | Double delivery when the harness later attaches the same rule (#110527); keep plugin-scoped rules out of `.claude/rules/` or accept the duplicate. Whether PreToolUse `additionalContext` reaches the model on Bash needs a test (#55889). |
| One line per ruled-out path, no narrative, for failures; plus "what worked". | #72745 (reporter found this held where injected prose did not) | Job 4 | S | Small sample (one user, two sessions). |
| For a known-dead command, act at the tool call (rewrite via `updatedInput`, or deny with the right command) rather than rely on a note being read. | zenn pnpm hook; #72745 | Jobs 4, 6; extension "failing command → instruction" | M | Rewriting hides the lesson from the model; a deny with a reason teaches it. Over-matching. |
| Count identical failing commands in-session and interrupt on the third. | #19699, #29944 (hook sketch in comments) | Job 4 | S | Legitimate retries (flaky network). Match on command + error. |
| Escalation ladder: note → targeted reminder → block, with the block created only after repeated breaches and recorded with its justification. | #48474, #50905, #82184 (6/6 vs 5/5) | Job 6 | M | A false block stalls the session; every block needs a stated reason and a way for the user to lift it. |
| Match the action, not the rule's wording: flag aliases (`-n`, `-f`), wrapper prefixes (`timeout`, `nice`, `env`), config-form bypasses; self-test with must-block and must-allow cases. | #90542 comments (`-f` miss, `rm` in "performance"); #106469 comments; claude-code-safety-hooks (MIT) "80 must block, 51 must allow" | Job 6 | M | Endless spellings; prefer narrow, well-tested blocks over broad ones. |
| Fail open and quote `${CLAUDE_PLUGIN_ROOT}`; a crashing PreToolUse hook must not block every tool. | #78490 | All (robustness) | S | Fail-open means a broken guard guards nothing; log it. |
| Do not make exemptions the agent satisfies by habit. | #82184 (`cd` prefix exemption) | Job 6 | S | — |
| Do not rely on SessionEnd; save incrementally (after turns, on PreCompact), treat SessionEnd as a bonus and keep it fast. | #33706 (1.5 s default budget), #17885, #113432, #11455 comments | Jobs 1, 4 | S | More frequent writes; keep them cheap. |
| Keep injected SessionStart context small (well under 10,000 characters) and put the most relevant items first. | #11455 comment; #65385 | Jobs 1, 3, 5 | S | The 10,000 figure is one author's claim; test it. |
| After compaction, re-anchor: SessionStart(`compact`) injection, and for hard rules gate the first mutating call. | #6354 comment; seatbelt (MIT) | Jobs 1, 6 | M | Gating is intrusive; reserve for rules already promoted to blocks. |
| Give decisions stable ids and copy them verbatim rather than re-summarising. | hn:50714491 (savepoint, Apache-2.0 per author) | Job 1 | S | — |
| Verify a handoff against git: store branch/HEAD with a note, compare on resume. | tagteam-ai (Apache-2.0), #11455 comment | Jobs 1, 2 | M | Adds git dependence; fine for this challenge. |
| Names are free, values are not: keep variable names and file locations, never values; scrub before anything is written; every block message names a safe alternative. | claude-code-safety-hooks (MIT); #105608 | Secrets | M | Pattern guards miss unknown formats (24 of 60 in one test); add entropy/length checks and scrub by provenance (anything read from `.env*`). |
| Scrub at write time, on everything: transcript text, failed commands, user prompts, and CLAUDE.md lines the plugin is about to keep. Assume the transcript already contains secrets the hooks never saw. | #94082, #80153, hn:49008483 | Secrets | M | Over-scrubbing removes useful detail; acceptable given the zero-score rule. |
| A "was this rule in front of the model?" receipt using `InstructionsLoaded` and the plugin's own delivery log. | #82056, #96361 comments, rulereceipt (licence unclear) | Jobs 3, 6; scoring ("where it applies") | M | Extra bookkeeping; nice-to-have. |
| Pair each "don't" with a "do". | Augment blog | Jobs 4, 6 | S | — |
| Default-reject agent-proposed instruction changes unless evidence supports them (they kept under 20%). | 12 Grams of Carbon | Job 5; extension "replay with/without" | M | In the final round every proposal is accepted, so the plugin must be its own strict reviewer. |

Licences noted (GitHub API, 5 Dec 2026): jevmem MIT; claude-bash-bridge MIT; seatbelt MIT; amnesia MIT; claude-code-safety-hooks MIT; tenet MIT; hushhook MIT; tagteam-ai Apache-2.0; agent-ruler Apache-2.0; maisecrets Apache-2.0; rulereceipt "NOASSERTION" (no recognised licence: read ideas only). I read descriptions and issue comments from these projects, not their code. None was installed or run.

---

## Could not verify

- **Reddit.** r/ClaudeAI, r/ClaudeCode and r/cursor could not be fetched (JSON endpoints return an HTML block page to curl; the search tool refuses the domain). No Reddit story is included.
- **Nothing in section 8 was tested on 2.1.337.** Highest-value local tests, in order: (1) does PreToolUse/PostToolUse `additionalContext` reach the model for Bash (#55889); (2) deny via wrapped JSON + exit 0 versus stderr + exit 2 (#37210 vs docs); (3) do PreToolUse hooks fire when a `permissions.allow` rule matches (#13214) and for subagent tool calls (#34692); (4) the 10,000-character SessionStart cut (#11455 comment); (5) does Write to a new file load path rules on 2.1.337 (#96361 vs the 2.1.296 measurement); (6) UserPromptSubmit `additionalContext` on the CLI (#49063 comment).
- **Whether Write-trigger loading was fixed** between 2.1.280 and 2.1.296 is my inference from an issue and a later comment; I read no changelog.
- Issues referenced inside other issues but not opened: #39981, #39987, #12690, #32476, #23890, #16497, #87647, #23478, #63142, #82482, #66027, #7777, #15443, #43557, #112420, #112941.
- **arXiv 2602.11988**: only the abstract page, through a summarising fetch; the paper body and its per-agent numbers were not read.
- **Replit incident**: read through The Register, not Lemkin's original posts. The "eleven times in ALL CAPS" quote refers to a different instruction (fabricated records), not the code freeze.
- **The besthub.dev article** "Why Claude Code still runs npm after you switched to pnpm" is a generic explainer that states "No live client behavior testing was performed"; not used as a story.
- **aiweekly.co** alert about stale MEMORY.md served mid-task in 2.1.139–2.1.141, and the **dev.to** post advising to disable auto memory: seen in search results only, not opened.
- **Other Cursor forum threads** (alwaysApply regressions: /t/157431, /t/158551, /t/154677, /t/140484) seen in search results only; one thread (/t/149542) was read.
- **Gemini CLI #13852 and Cline #7414**: #13852 body read (instructions in GEMINI.md ignored; open, 17 comments); Cline #7414 title only.
- **moukrea/opaq** (secret store mentioned in #25053): the repository returned 404.
- **claude-mem and secrets**: a search of thedotmack/claude-mem issues for stored secrets found nothing on point (one closed issue about hashing its own API keys). Not evidence that it never stores them.
- **Corpus numbers from the rulereceipt author** (559 files, ~8,800 rules, 43% checkable, one-in-six false accusations) and the **6/6 vs 5/5** figure in #82184 are single-source self-measurements.
- HN quote in 7.9 is cut off in the API response; the app-store page it links to was not opened.
