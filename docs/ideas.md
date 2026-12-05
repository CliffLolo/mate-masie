# Ideas list

Every idea worth borrowing that the research turned up, ranked by expected effect on the score against build cost.
Sources point into `docs/research/` (the full notes per area) and from there to the primary link.

How to read the columns:

- **Job**: 1 remember, 2 expiry and staleness, 3 scope, 4 learn from failure, 5 clean instructions, 6 block; S = secrets rule; R = what the reading model checks; X = extension (tie-break only); T = reliability across the three tries.
- **Cost**: S is under two hours with Claude Code, M is half a day, L is a day or more.
- **Verdict**: IN (in the recommended design), LATER (after the six jobs work), OUT (left out, with the reason).

Nothing here is copied code. Licences are noted in the research notes; where a licence forbids reuse (AGPL, ELv2, a rider) only the idea is taken.

## Tier 1: decides the score, cheap enough to build first

| # | Idea | Source | Job | Cost | Verdict |
|---|---|---|---|---|---|
| 1 | Hook and CLI processes do every write; the model's own Write and Edit are never needed. In a headless default-mode session those are refused, while hook writes work in every mode. | Tested: A1 section 4.2, H section 2b | T, all | M | IN |
| 2 | Keep everything scored inside the project folder, as markdown sentences in a folder a reader finds by name (a `memory` folder with an index that links typed notes). The plugin data folder is machine-wide under `--plugin-dir` and invisible to a reader. | Tested: A1 section 7, H sections 0 and 1a | R, 1 | S | IN |
| 3 | Each kept item is written as quotable sentences: the situation, the action, a project-specific reason, who said it and when, the session it came from, where it applies, when it ends. | Proxify insights reader fields (H 1a); Copilot Memory's subject, fact, reason, citations (D); Y-statements and MADR (F) | R, 1, 3 | S | IN |
| 4 | Field labels that no secret pattern matches. A label containing the letters of "key", "token", "pass", "auth", "secret" or "cookie" hides the line from a Proxify-style reader, and "author" contains "auth". | Tested on Proxify's pattern: H section 0 point 5 | R, S | S | IN |
| 5 | One sanitizer on every write path, with three layers: exact values read from the project's env files and secret-named environment variables, known token shapes, and long random runs. Drop the item on a hit. | Proxify observer redactor and POC harness (B 1.4, H 1b); gitleaks and detect-secrets families (F); most competitor entries (C1b) | S | M | IN |
| 6 | Never persist raw prompts, raw commands or raw tool output. Keep a distilled sentence, the command's program and subcommand, and the exit code. | Proxify observer comment (B 3.5); H "score zero by accident" point 9 | S | S | IN |
| 7 | Re-scan the whole store at session start and at every stop; delete anything that fails. No "allow" marker. | F (inversion of the detect-secrets baseline); say-once store watcher (C1b 2.1); Bad Memory paper (E2) | S | S | IN |
| 8 | No entrypoint gate: behave the same when the session is a program. Proxify's own plugins switch off under `claude -p`. | Tested: H 1b; B 3.5 | T | S | IN |
| 9 | Finish all work inside the turn (prompt submit, tool hooks, stop). A plugin's session-end hook is killed after about 1.5 seconds. | Tested: A1 section 6.3; Proxify Hooks Playbook (B 1.3) | T | S | IN |
| 10 | Hooks fail open for context, and the enforcement hook is tiny. A crashing or slow hook lets the call through. | Tested: A1 section 8 | T, 6 | S | IN |
| 11 | Build every path from the project directory variable, never from the working directory, which follows the model's `cd`. | Tested: A1 section 7 | T | S | IN |
| 12 | The main agent records decisions by running the plugin's own CLI; a PreToolUse hook approves exactly that command shape so it needs no permission. | Field standard (C1b section 4); still-true measured 10 of 10 captures and 0 of 6 false ones | 1, 4 | M | IN, pending the challenger's test |
| 13 | A cheap-model extractor at Stop as a backstop when the agent recorded nothing: `claude -p` on a small model from the hook took about 3 seconds in tests. Regex cue lists fell to 56–78% recall on unseen wording in one competitor's probe. | Tested: A1 section 9.1; thebrankoo probes and teoad95 (C1b) | 1, 4, T | M | IN, behind a switch |
| 14 | Deliver a prohibition by refusing the first matching call once per session with the rule as the reason; a retry passes. PreToolUse context arrives after the tool has run, so it cannot prevent the first action. | Tested: A1 section 3.4, A2 section 1.3; thebrankoo ADR and say-once (C1b) | 3, 6 | S | IN |
| 15 | Escalate on the second break: reminder first, then a PreToolUse JSON deny whose reason states the rule, why, where it came from, what to do instead and how the block is lifted. | Proxify harness-engineering (B 3.2: "On the second miss, move to the next stronger mechanism"); Claude Code best practices (A2 1.6); TellOnce (E2) | 6 | M | IN |
| 16 | Count breaks at PreToolUse, never at PostToolUse: blocked and invalid calls skip the post events. | Tested: A1 section 4.5 | 6 | S | IN |
| 17 | Closed grammar of end conditions checked by code: a date, a branch merged, a path present or gone, text present or gone in a file, a tag, plus a plain-words condition that only the person can end. | selvedge (C2); eslint-plugin-unicorn and todo_or_die (F); Graphiti's "soft deadlines are not invalid" (E1); competitor field (C1b) | 2 | M | IN |
| 18 | Ending a rule changes its state and says so; nothing is silently deleted. | F (expiry tools distrust hard failure); adr-tools status lifecycle | 2, R | S | IN |
| 19 | Anchors: each item names the literal paths, scripts and commands it depends on; code re-checks them and marks the item "needs review" when one is gone. | Copilot Memory citations (D); claude-mem line anchors (C1); LaunchDarkly extinction (F); compound-engineering claim checker (C2) | 2 | M | IN |
| 20 | Replace in place, as one two-sided operation: the new item names what it replaces, the old one is closed with a pointer, and the instruction file line is rewritten, not appended. | adr-tools supersede (F); Graphiti invalidate with history (E1); STALE and MemStrata write-time supersession (E2) | 5, 2 | M | IN |
| 21 | Topic-named ids ("package-manager", not "use-pnpm"), so a changed decision lands on the same record. | giorgi-a-dev entry (C1b 2.17); deterministic supersession key in STALE (E2) | 5 | S | IN |
| 22 | `remember` refuses a near-duplicate or contradiction until the caller names what it replaces. | Sync-Optimize, nikashio, oqsan-syan entries (C1b) | 5 | S | IN |
| 23 | Route by lifetime and scope: lasting and global goes to one line in `CLAUDE.md`; lasting and scoped goes to a path-scoped rules file; temporary, conditional and learned items stay in memory and are injected by hooks after a re-check. | Proxify instruction-surfaces (B 3.2); agent-recall ADR (C1b 2.12) | 3, 5, 2 | M | IN |
| 24 | Native path scoping (`.claude/rules/*.md` with `paths:`) for lasting folder rules: tested to load on Read, Write of a new file, Edit and `cat`, and not otherwise. | Tested: A2 section 1.3 | 3 | S | IN |
| 25 | Budget injected text: one string under 10,000 characters, aim for under 1,500 at session start; scoped items once per session. | Tested cap: A1 section 3.3; Proxify 800-character habit (B 3.2); ReasoningBank one-item result (E2) | 3, 5 | S | IN |
| 26 | Our own multi-session runner: chained `claude -p` with the try-plugin flags, three tries per scenario, with and without the plugin, hook events recorded. `claude plugin eval` cannot carry state between sessions. | Tested: H section 2; Proxify eval habits (H 1d); Sync-Optimize and nikashio (C1b) | T | M | IN |

## Tier 2: clear gain, build after the six jobs run end to end

| # | Idea | Source | Job | Cost | Verdict |
|---|---|---|---|---|---|
| 27 | Failure lesson as a short episode: what was tried, why it failed here, what works, triggered by an exit code and a later success, not by opinion. | ReasoningBank, ExpeL, Reflexion (E2); LangMem episodes (E1); SRE postmortem row (F) | 4 | M | IN |
| 28 | A lesson that names a known-failing command refuses that command once with the working alternative; if the retry succeeds the lesson is retired by itself. | Derived from 14 plus tdd-guard's auto-reset (C2) and ESLint's "stale exemptions are errors" (F) | 4, 2 | S | IN |
| 29 | A failed command that matches a line in `CLAUDE.md` marks that line as possibly stale; a later working command replaces the line. | Agent READMEs "context debt" (E2); challenge page ("commands that changed") | 2, 4, 5 | M | IN |
| 30 | Same-turn repair: when the agent's own change breaks an anchor (a rename or delete), tell it in that turn and fix the path in place when the rename is unambiguous. | Proxify session-start line, measured 1.00 against 0.22 (B 3.3); Swimm triage (F) | 2, 5 | M | IN |
| 31 | Import hand-written prohibitions from `CLAUDE.md` that name a literal command or path as watched guards, so "a written rule keeps getting broken" is detectable. | mostafasayed and oqsan-syan entries (C1b) | 6 | M | IN |
| 32 | Lift only on the person's words: an end or loosen request for a blocking rule is honoured only in a turn whose own prompt asks for it; the model cannot lift its own block. | say-once, nikashio (C1b); pre-commit SKIP and push-protection bypass (F); TellOnce "current user message outranks a stored rule" (E2) | 6 | M | IN |
| 33 | Auto-lift when the end condition clears. | tdd-guard (C2) | 6, 2 | S | IN |
| 34 | A record of what each block stopped, kept on the rule's note. | Proxify harness ladder L4 (H 1a) | 6, R | S | IN |
| 35 | Lint pass on instruction files after any change: line count, dead links and paths, near-duplicate lines, dated wording, capitals. Say nothing when clean. | Proxify `after_edit.py` and reader pre-pass (B 3.3, 3.4); Karpathy lint and Anthropic "dreaming" (E1) | 5 | M | IN (short version) |
| 36 | Strip our own injected context before any capture, so the plugin never re-learns its own words. | claude-mem tag stripping (C1) | 5, S | S | IN |
| 37 | Provenance class on every item: the person said it, a command result showed it, or it was imported from a file. Never promote text from tool output or fetched pages to a rule. | Bad Memory, MINJA (E2); Anthropic memory tool guidance (E1) | S, R | S | IN |
| 38 | Subagents: key "already shown" by agent id and give subagents the unscoped digest at SubagentStart. | Tested hook behaviour: A1 section 4.6; still-true, thebrankoo (C1b) | 3 | S | LATER |
| 39 | Atomic writes (temp file then rename) and a directory lock; append-only session state, because parallel hooks overwrote a shared file for one competitor. | twice store (C1); nikashio (C1b); Anthropic "one writer per file" (E1) | T | S | IN |
| 40 | A review skill (`/<plugin>:review`) that prints what is kept, what was injected this session and why. | Gemini `/memory show`, Codex silent-cut complaint (D) | 5, demo | S | IN |
| 41 | Guard the plugin's own files: the model may not Write or Edit the memory folder directly, and may not write a secret into `CLAUDE.md` or rules files. | nikashio, Accord (C1b) | S, 5 | S | IN |
| 42 | Never create a `CLAUDE.md` in a project that only has `AGENTS.md` without importing it: doing so silently stops `AGENTS.md` being read. | Docs: A2 section 1.1 | 5 | S | IN |

## Tier 3: extensions (tie-break only), in build order

| # | Idea | Source | Job | Cost | Verdict |
|---|---|---|---|---|---|
| 43 | Turn a command that keeps failing across sessions into an instruction without anyone typing it. Falls out of 27 with a cross-session counter. | README extension 1; AWM (E2); reflection-hook candidate pool (C2) | X | S | LATER, first |
| 44 | Retire instructions that never matter: count how often each item was delivered or matched (the InstructionsLoaded hook gives native loads for free) and offer retirement after N idle sessions; exempt blocks. | README extension 2; tested hook: A2 section 1.8; Codex `max_unused_days` (D); Unleash (F) | X | S–M | LATER, second |
| 45 | Back an instruction with a check: a `verify` command that tests every forbid pattern against the tree and exits non-zero, usable from a pre-commit hook or CI. | README extension 4; MADR Confirmation (F); Codex `prefix_rule` inline cases (D) | X | M | LATER, third |
| 46 | Replay a corrected moment with and without the instruction in throwaway worktrees, several runs each, and keep the instruction only if the outcome changes. | README extension 3; twice (C1); Trace Evolution Bench on seed variance (E2) | X | L | LATER, last, manual command only |

## Considered and left out

| Idea | Source | Why it is out |
|---|---|---|
| Vector or graph store | Mem0, Zep/Graphiti, Letta (E1) | Nothing read supports one at the scale of one repo's rules; it adds dependencies the scoring machine may lack, and a reader cannot parse it. |
| Background daemon or worker | claude-mem (C1) | Their tracker is dominated by orphaned processes, ports and install failures. |
| Session-end or detached transcript summarizer as the main capture | claude-mem, Proxify observer, episodic-memory (C1, H 1b) | Killed after 1.5 seconds unless detached; a runner that reads the folder right after the last turn sees nothing; transcripts hold secrets. |
| MCP server for remember and recall | Accord, djalfirevic (C1b) | Needs a runtime to be started and tool grants; Proxify found "a shell-only arm matched the MCP arms on every case". |
| Append-only memory | Mem0 v3 (E1) | The opposite of job 5; Proxify's reader grades "a log that only grows" as partly. |
| Storing memory inside the git directory or the plugin data folder | Accord (C1b); A1 section 7 | Invisible to anything reading the working tree; the data folder is shared across projects. |
| Generated repository overviews in `CLAUDE.md` | Gloaguen et al. (E2) | No measured gain and about a fifth more cost; Proxify's reader marks generated text as not shown. |
| Capitals and emphasis for ignored rules | claude-diary (C1) | Proxify counts it as a smell; the docs say a line that keeps being ignored belongs in a hook. |
| Deny rules written into the project's settings file | Tested: A2 section 4.3 | They block in every mode, but the model is given no reason, Bash matching is evadable with a wrapper, there is no condition or expiry, and the file is the user's own. A hook deny says why. |
| A subagent's `memory:` field | A2 section 3 | Inert when auto memory is off, which the scoring flags do. |
| Path-scoped plugin skills | Tested: A2 section 2 | `paths:` did not scope a plugin skill; it was listed from the start. |
| Time-based default expiry (for example 90 days) | Copilot Memory (D) | A scored scenario lasts minutes; a clock never fires there. Condition-based endings matter more. Usage-based retirement (44) covers the long run. |
| Fail-closed hooks | marjan89, agent-recall (C1b) | A bug in the hook would block every matching call on a machine we cannot see. Only the small deny path is strict. |
| Blocking reads of env files | Proxify secrets page (B 1.4) | The scored thing is what the plugin keeps, not what the model sees; blocking a read the person asked for breaks the task. |
| Asking the person through AskUserQuestion | Proxify's own plugin (H 1c) | The tool does not exist in a headless session. |
