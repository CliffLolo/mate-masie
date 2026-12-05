# C2 — Rule, guardrail and learning plugins for Claude Code (beyond the pure memory ones)

Researched 5 Dec 2026 with `gh` (API, code search, shallow clones). Stars and "last push" are the GitHub API values on that day.
Tags: **[tested]** = I ran it; **[read at source]** = I opened the file named in the link; **[unverified]** = could not confirm.
Nothing in this file was run as a hook: an attempt to execute hookify's engine against sample rule files was denied by the session's permission classifier, so every hookify behaviour below is [read at source], not [tested].

Link convention: `blob/HEAD/` resolves to each repository's default branch.

---

## 1. Leads that were wrong or have moved

| Lead given | What exists | Tag |
|---|---|---|
| hookify in `anthropics/claude-code/plugins/` | `anthropics/claude-code/plugins/` now holds only a README that says the plugins "are developed in claude-plugins-official". hookify lives at `anthropics/claude-plugins-official/plugins/hookify`. | [read at source] https://github.com/anthropics/claude-code/blob/HEAD/plugins/README.md |
| `claude-md-improver`, `revise-claude-md` as plugins | They are one skill and one command inside the single plugin `claude-md-management`. | [read at source] https://github.com/anthropics/claude-plugins-official/tree/HEAD/plugins/claude-md-management |
| security-guidance is "a PreToolUse reminder hook" | It registers no PreToolUse hook at all today. It uses SessionStart, UserPromptSubmit, PostToolUse and Stop. | [read at source] https://github.com/anthropics/claude-plugins-official/blob/HEAD/plugins/security-guidance/hooks/hooks.json |
| `steveyegge/beads` | Redirects to `gastownhall/beads`. | [read at source] `gh api repos/steveyegge/beads` returns `gastownhall/beads` |
| `kenryu42/claude-code-safety-net` | Renamed `kenryu42/cc-safety-net`. | [read at source] https://github.com/kenryu42/cc-safety-net |
| cipher (`campfirein/cipher`) | Redirects to `campfirein/byterover-cli`, which is **archived** (last push 25 Jun 2026), Elastic License 2.0. Not usable as a reference for a live design. | [read at source] `gh api repos/campfirein/cipher` |
| parry (`vaporif/parry`) | Redirects to `vaporif/parry-guard` (46 stars). It is a prompt-injection scanner, not a rule or memory tool. Left out. | [read at source] https://github.com/vaporif/parry-guard |
| "cc-safety" | No repository of that exact name found; treated as the same lead as cc-safety-net. | [unverified] |
| `zilliztech/claude-context` | Exists (12,754 stars, MIT) but is a code-search MCP, not rules or memory. Left out. | [read at source] README |
| A memory plugin in the official marketplace | None. The 43 directories under `plugins/` and 14 under `external_plugins/` contain no memory plugin; the nearest are `claude-md-management`, `hookify`, `security-guidance`, `learning-output-style`, and the external `serena`. | [read at source] `gh api repos/anthropics/claude-plugins-official/contents/plugins` |

Noted in passing (outside this area, worth a look by whoever covers competitors): `gh search repos never-say-it-twice` lists about 17 public entries for this same hackathon pushed 4–5 Dec 2026. I opened one (`dimigeorgiou/never-say-it-twice`) only far enough to answer question 1 below. [read at source]

---

## 2. Anthropic's hookify (the closest prior art for job 6)

Repo `anthropics/claude-plugins-official`, path `plugins/hookify`. 49,183 stars (whole marketplace repo), Apache-2.0, last push 5 Dec 2026. About 2,700 lines in total. [read at source] https://github.com/anthropics/claude-plugins-official/tree/HEAD/plugins/hookify

### How a rule is written
One Markdown file per rule at `.claude/hookify.<name>.local.md` in the project. Frontmatter plus a body; the body is the message. [read at source] https://github.com/anthropics/claude-plugins-official/blob/HEAD/plugins/hookify/core/config_loader.py

- `name`, `enabled` (default true), `event` (`bash`, `file`, `stop`, `prompt`, `all`), `action` (`warn` default, or `block`), optional `tool_matcher`.
- Either a single `pattern` (regex; the field is inferred from the event: `command` for bash, `new_text` for file) or a `conditions` list of `{field, operator, pattern}`. All conditions must match.
- Operators: `regex_match`, `contains`, `equals`, `not_contains`, `starts_with`, `ends_with`. Fields: `command`, `file_path`, `new_text`, `old_text`, `content`, `reason`, `transcript`, `user_prompt`. [read at source] https://github.com/anthropics/claude-plugins-official/blob/HEAD/plugins/hookify/core/rule_engine.py
- The rule item has **no** why, who, when, source, scope or expiry field. A rule is a name, a matcher and a message.
- The frontmatter is parsed by a hand-written YAML subset parser, not a YAML library.

### How rules are created from a conversation
`/hookify` with no arguments is meant to launch the bundled `conversation-analyzer` agent (tools: Read, Grep). The agent prompt tells the model to read user messages newest first and look for explicit corrections ("Don't use X", "Stop doing Y"), frustrated reactions ("Why did you do X?"), reversions and repeated issues, then turn each into a regex, grade it high/medium/low and return a structured list. The command then asks the person which to keep and whether each should warn or block, and writes the rule files. There is no code in this path: capture is entirely a prompt. [read at source] https://github.com/anthropics/claude-plugins-official/blob/HEAD/plugins/hookify/agents/conversation-analyzer.md and https://github.com/anthropics/claude-plugins-official/blob/HEAD/plugins/hookify/commands/hookify.md

Evidence against "the analyzer agent does it": the command text launches `subagent_type: "general-purpose"` with an inline prompt, not the bundled agent. Two open issues report exactly this. [read at source] issues #6368 and #5473 in https://github.com/anthropics/claude-plugins-official/issues

### How the single hook dispatches
`hooks.json` registers four hooks with no matcher (PreToolUse, PostToolUse, Stop, UserPromptSubmit), each `python3 "${CLAUDE_PLUGIN_ROOT}/hooks/<event>.py"` with a 10 s timeout. So Python starts on **every** tool call. Each script globs `.claude/hookify.*.local.md` relative to the current directory, parses every file, filters by event, evaluates, and prints one JSON object. Rule files are re-read on every call, which is why new rules work without a restart. Any exception prints a `systemMessage` and exits 0 (fail open). [read at source] https://github.com/anthropics/claude-plugins-official/blob/HEAD/plugins/hookify/hooks/hooks.json and `hooks/pretooluse.py`

Output:
- warn: `{"systemMessage": ...}` only.
- block on PreToolUse/PostToolUse: `hookSpecificOutput.permissionDecision: "deny"` plus `systemMessage`. No `permissionDecisionReason`.
- block on Stop: `decision: "block"` with `reason`.

### Dependencies
Python 3 on PATH as `python3`. Standard library only. No daemon, no network.

### Limits and top complaints (all from the issue trackers, read 5 Dec 2026)
- **Warnings never reach the model.** A `warn` rule prints `systemMessage`, which is shown to the person, not to Claude. Issue "Hookify warnings don't reach the model (only shown to user)", open since Jan 2026. [read at source] https://github.com/anthropics/claude-code/issues/20747
- **Blocks do not tell the model why.** The deny has no `permissionDecisionReason`, so "model only sees 'Blocked by hook'". At least four open reports. [read at source] https://github.com/anthropics/claude-plugins-official/issues/6314 , /4260 , /1865 ; the code confirms the field is absent.
- **Rules silently die when the working directory is not the project root**, because the glob is cwd-relative. [read at source] issues #6339, #5707, #1859, #1444
- **`python3` not found on Windows**, non-ASCII rule files skipped, stdin decoded with the wrong code page. [read at source] issues #85, #405, #6092, #6306; https://github.com/anthropics/claude-code/issues/113812
- **Prompt rules never fire**: the engine reads `user_prompt` but Claude Code sends `prompt`. [read at source] issue #2102
- **A missing hook file denies every tool call** because bare `python3 <missing path>` exits 2. [read at source] issue #6095
- `event: stop` rules are loaded for non-Bash/non-edit tools because the event filter is skipped when the event is unknown. [read at source] issue #5662
- Regexes are always case-insensitive, undocumented. [read at source] issue #6144, confirmed in `rule_engine.py`
- A copied example file without the `hookify.` prefix or `.local` segment is ignored with no warning. [read at source] issues #79143 (claude-code), #4897
- No violation counter, no escalation, no expiry, no dedupe, no secrets filter anywhere in the source. [read at source] whole plugin read

---

## 3. Every's compound-engineering plugin (the closest prior art for jobs 2, 4 and 5)

`EveryInc/compound-engineering-plugin`, 26,340 stars, MIT, v3.40.0, last push 5 Dec 2026. Skills only; **no hooks** (the only `hooks.json` files in the repo are test fixtures). [read at source] https://github.com/EveryInc/compound-engineering-plugin

### Capture: the "compound" step
`/ce-compound` is a skill the model or the person invokes after a problem is solved and verified. One learning per run. [read at source] https://github.com/EveryInc/compound-engineering-plugin/blob/HEAD/skills/ce-compound/SKILL.md

Two ideas in it are stronger than anything else found:

1. **A bar before writing anything.** "A lesson earns a durable form only when it holds durable project reasoning that is not readily recoverable from the current code, tests, checks, coding standards, comments, or documentation, and losing it would plausibly cause recurrence". If the counterfactual fails, it writes nothing and says why.
2. **Cheapest durable form, in order.** (1) one owner and one way — report only; (2) a check: an added test or a tightened lint rule, kept only after it was seen to pass on the current tree and fail on the defect in a throwaway copy; (3) one condition in the nearest existing `CODING_STANDARDS.md`; (4) a learning doc. And: **"When the lesson has come back"** — if an existing learning already covered it and the mistake still recurred, "a note that has to be looked up did not stop the repeat", so the lesson must move to a stronger form (check first). [read at source] https://github.com/EveryInc/compound-engineering-plugin/blob/HEAD/skills/ce-compound/references/form.md

That second rule is the same shape as the hackathon's job 6 (repeat ⇒ stronger enforcement), but the "stronger form" is a test or lint rule in CI, never a tool-call block, and the trigger is a model's overlap judgment, not a counter.

### Store
Markdown files with YAML frontmatter under `docs/solutions/<category>/` (root configurable in `.compound-engineering/config.yaml`). [read at source] https://github.com/EveryInc/compound-engineering-plugin/blob/HEAD/skills/ce-compound/references/yaml-schema.md

- Required: `module`, `date`, `problem_type` (closed enum that picks a bug track or a knowledge track), `component`, `severity`. Bug track adds `symptoms`, `root_cause`, `resolution_type`.
- Optional: `applies_when`, `tags`, `related_components`, `framework_version`, and **`retire_when`**: "The change outside the repo that would retire this learning, and how a refresh can check for it without changing the repo" (an upstream bug, a tool version, a dependency's behaviour). One free-text string.
- Stale mark: `status: stale`, `stale_reason`, `stale_date`.
- Schema fields: when = `date`; where = `module`/`component`/`applies_when`; why = body sections. There is **no who/source field** (no speaker, no session id).
- "Corpus-first vocabulary": reuse the `component` and `root_cause` spellings the repo's existing docs already use, so later grep-based retrieval finds the new doc.

### Verify against the code (job 2, second half)
After writing, a bundled stdlib-only Python script checks the doc body against the git tree: cited paths exist, cited `file:line` is not past the end of the file, cited commit hashes resolve, relative links resolve, no drafting scaffold left. Flags are for the model to adjudicate, never an automatic rewrite. Then one read-only subagent checks every code-behaviour claim against the tree and every "merged in #N" claim with `gh pr view`. [read at source] https://github.com/EveryInc/compound-engineering-plugin/blob/HEAD/skills/ce-compound/references/grounding-validation.md and `skills/ce-compound/scripts/validate-doc-claims.py`

### Staleness and dedupe: the refresh job
`/ce-compound mode:refresh` audits every doc against the default branch and gives each exactly one outcome: Keep, Update, Consolidate, Replace or Delete. [read at source] https://github.com/EveryInc/compound-engineering-plugin/blob/HEAD/skills/ce-compound/references/refresh/classify.md and `refresh/investigate.md`

Rules worth quoting because they are easy to get wrong:
- "Age alone is not staleness."
- "Unverifiable is not false": never delete because the repo cannot corroborate a claim; act only on contradiction.
- "A met retirement condition is contradicting evidence, not age": when `retire_when` is met, the doc is re-classified, and if the workaround code is still there, removing it is a recommendation, not an automatic action.
- "Missing files prove the implementation is gone, not the problem": before deleting, ask whether the problem domain is still active.
- "A contradiction misleads actively, so it outranks individual staleness."
- No archive folder: "git history is the archive".
- Unattended mode marks a doc stale rather than guess.

Dedupe at write time: a "Related Docs Finder" scores overlap. High overlap ⇒ **update the existing doc** instead of creating a new one; moderate ⇒ create and flag for consolidation. [read at source] https://github.com/EveryInc/compound-engineering-plugin/blob/HEAD/skills/ce-compound/references/assembly.md

### Retrieve
Pull only. A `learnings-researcher` agent is spawned by the plan, review, ideate and optimize skills. It extracts keywords from the work, greps frontmatter (`title`, `tags`, `applies_when`, `module`) first, then reads only the matches. Nothing is injected by a hook; if the person does not use the CE workflow skills, learnings are never seen. To soften that, the skill asks consent to add one small "discoverability" line to `AGENTS.md`/`CLAUDE.md` pointing at `docs/solutions/`. [read at source] https://github.com/EveryInc/compound-engineering-plugin/blob/HEAD/skills/ce-plan/references/agents/learnings-researcher.md and `refresh/discoverability.md`

### Enforce, secrets, dependencies, complaints
- Enforce: none at tool-call level. The enforcement is a test or lint rule in the repo's own CI.
- Secrets: no filter in the capture path. A grep of `skills/ce-compound` for secret/redact/credential finds only a security-review persona and a `[REDACTED]` placeholder skip in the transcript skeleton extractor. [read at source]
- Dependencies: Python 3 for the validators (stdlib), `git`, optional `gh`. No daemon.
- Complaints: cost and context size — "This plugin increases costs 8x without increasing performance" (#1999, closed), "High Idle Usage: ~12k tokens" (#139, closed); also requests for cross-project sharing (#494) and a configurable docs path (#338). [read at source] https://github.com/EveryInc/compound-engineering-plugin/issues

---

## 4. Other Anthropic marketplace plugins

### claude-md-management
[read at source] https://github.com/anthropics/claude-plugins-official/tree/HEAD/plugins/claude-md-management

- `/revise-claude-md` (allowed tools: Read, Edit, Glob): reflect on the session, find `CLAUDE.md` files, draft **one-line additions**, show each as a diff with a one-line "Why", ask, then edit only what was approved.
- `claude-md-improver` skill: find every `CLAUDE.md`, score each out of 100 on six criteria (commands 20, architecture 20, non-obvious patterns 15, conciseness 15, currency 15, actionability 15), print a report first, then "propose targeted additions only", as diffs, after confirmation.
- It **only adds**. The update guidelines have sections "What TO Add" and "What NOT to Add" and nothing on replacing, merging or deleting a line. Stale commands and duplicates are things "to flag" in the report. [read at source] `skills/claude-md-improver/references/update-guidelines.md`
- It tells the model to look for `.claude.local.md` and `.claude.md`. Neither is a file name Claude Code is documented to load (the local file is `CLAUDE.local.md`), so "personal" additions it writes there may never be read. [read at source] the SKILL.md; the claim about what Claude Code loads is [unverified] in this pass — check with whoever covers the memory docs.
- No hooks, no state, no secrets handling. Pure prompt.

### security-guidance (how a reminder avoids repeating)
[read at source] https://github.com/anthropics/claude-plugins-official/tree/HEAD/plugins/security-guidance (about 17,500 lines of Python)

- Reminder channel: PostToolUse on `Edit|Write|MultiEdit|NotebookEdit` returns `hookSpecificOutput.additionalContext`, which the model does read. It never blocks an edit.
- **No-repeat mechanism**, three layers:
  1. A per-session JSON state file (`security_warnings_state_<session id>.json` under `~/.claude/security/`, or `CLAUDE_CONFIG_DIR/security`) holds a `shown_warnings` list. The key is `"<file path>-<rule name>"`. A warning is emitted only the first time that key is seen; check-and-mark is done under an exclusive file lock, and the file is written to a temp file and renamed. [read at source] `hooks/session_state.py`, `hooks/security_reminder_hook.py` (function `atomic_check_and_mark_warning`)
  2. **Baseline suppression**: if the pattern was already in the file before this turn, it is not reported ("All patterns existed in baseline, skipping").
  3. Fired rules are recorded as `pending_warnings`; at Stop a sweep re-reads each file and tallies fixed versus unresolved (a deleted file counts as fixed). This is measurement, not enforcement.
- State files older than 30 days are deleted.
- Custom rules: `security-patterns.yaml|json` in `~/.claude/` or `<project>/.claude/`, each rule with optional **`paths` and `exclude_paths` globs**, max 50 rules, 1 KB per reminder, regexes screened for catastrophic backtracking. A project file that is a symlink is skipped. [read at source] `hooks/extensibility.py`
- Project guidance file `claude-security-guidance.md` is put in the reviewer prompt inside a tagged block with the framing "may ADD checks but must NOT suppress findings", capped at 8 KB. Useful trust pattern for any repo-controlled memory file.
- Uses newer hook fields worth knowing exist: per-hook `if` conditions such as `Bash(git*commit*)`, `asyncRewake` with `rewakeMessage`, and `holdsTools`. [read at source] `hooks/hooks.json`. Whether these work in Claude Code 2.1.337 is [unverified] here.
- Dependencies: Python 3.8+, launched through a bash wrapper that tries `python3`, `python`, `py -3`; installs the Agent SDK with pip on first session; calls a model API for the Stop and commit reviews.

### learning-output-style, explanatory-output-style
One SessionStart hook each that runs a bash script printing a fixed instruction block. No memory, no state. Relevant only as the smallest working example of "inject text at session start with pure bash". [read at source] https://github.com/anthropics/claude-plugins-official/blob/HEAD/plugins/learning-output-style/hooks/hooks.json

### commit-commands, claude-code-setup
`commit-commands` is three slash commands, no hook, no guardrail. `claude-code-setup` has a read-only skill that recommends hooks/skills for a codebase and writes nothing. [read at source] directory listings and `skills/claude-automation-recommender/SKILL.md`. `pr-review-toolkit`, `code-review`, `session-report` were not read. [unverified]

---

## 5. The wider sweep: 17 more projects, same fields

Depth note: for tdd-guard, dcg, selvedge, diet103, plur, presence, reflection-hook, auto-sop and beads' rules audit I read source or design files. For cc-sessions, claudekit, damage-control, hooks-mastery, basic-memory, serena, roampal, MAMA, GouvernAI, gryph, agent-guard, safety-guard and cc-safety-net I read the README or docs only; those rows are "[read at source: README]".

### 5.1 nizos/tdd-guard — block-style enforcement with a model as judge
2,397 stars, MIT, last push 3 Nov 2026. The README now says it "grew into Probity" (`nizos/probity`), which I did not open. [read at source] https://github.com/nizos/tdd-guard
- Capture: none (not a memory tool). A test reporter writes the latest test results to `.claude/tdd-guard/data/`.
- Enforce: PreToolUse on `Write|Edit|MultiEdit|TodoWrite` runs `npx tdd-guard@latest`, which asks a model (via the Claude Agent SDK, or an API key) whether the edit violates TDD given the last test output; a violation is a block with an explanation.
- **A one-step escalation exists for lint** [read at source] `src/hooks/processHookData.ts`, `src/hooks/postToolLint.ts`: lint results are stored with a flag `hasNotifiedAboutLintIssues`. The first PreToolUse after tests go green with lint issues blocks once with a notice and sets the flag. From then on the PostToolUse hook blocks after every edit while issues remain. The flag resets by itself when the issue count reaches zero. The counter is one boolean in `.claude/tdd-guard/data/lint.json`.
- How a block is lifted: the person types `tdd-guard off` as a prompt (handled in UserPromptSubmit); ignore patterns; or the condition clears.
- Self-protection is a documentation recipe: add `permissions.deny` for `Read(.claude/tdd-guard/**)` and for `echo`, `sed`, `awk` and friends so the agent cannot edit the state or bypass the edit hooks. [read at source] `docs/enforcement.md`
- Dependencies: Node 22+, `npx` on every hook, a model call per edit.
- Complaints: false blocks ("Constantly running into Premature implementation violation", #13; "Edge cases preventing legitimate file editing", #11); agent side-stepping the guard (#41); and **fail-closed on a retired default model blocked every non-test edit** (#193). [read at source] https://github.com/nizos/tdd-guard/issues

### 5.2 Dicklesworthstone/destructive_command_guard (dcg) — the only graduated ladder found
6,399 stars, last push 5 Dec 2026, Rust binary. Licence: "MIT License (with OpenAI/Anthropic Rider)" — an added restriction clause naming those companies; read it before borrowing anything. [read at source] LICENSE via `gh api`
- Not memory. Fixed packs of destructive-command rules, evaluated on PreToolUse Bash.
- **Graduated response** [read at source] https://github.com/Dicklesworthstone/destructive_command_guard/blob/HEAD/docs/graduated-response.md (document status says DRAFT, dated 19 Jan 2026): three levels WARNING (allowed, message), SOFT_BLOCK (denied, confirm with a short code), HARD_BLOCK (denied; needs allowlist or allow-once). Four modes (`paranoid`, `strict`, `standard`, `lenient`). Defaults: soft block after 2 occurrences in the session, hard block after 5 in a 24 h history window; `critical` severity always hard. Graduation settings are accepted only from user config, never from repo config, "because those settings can turn denials into warnings".
- Where the counter lives: session counts are an **in-memory map keyed by a truncated hash of the command**, "within the current process lifetime" [read at source] `src/session.rs`; cross-session history is a SQLite database (`DCG_HISTORY_DB`). A hook is a new process per call, so the in-memory count alone cannot escalate across tool calls in hook mode. Source files `src/session.rs`, `src/output/escalation.rs` and `tests/graduated_response.rs` exist, but code search shows `record_and_snapshot` referenced only from `session.rs`, its tests and the doc. Whether the ladder is wired into the live hook decision is **[unverified]**.
- How a block is lifted: `dcg allow-once <code>` (code printed in the block message), `dcg allowlist add <rule> -r "reason" --expires <ISO time>`, or env var bypass for one invocation. A timed permit also exists for one recovery flow (default 120 s, max 600 s). [read at source] README
- `dcg suggest-allowlist` reads the history DB to propose allowlist entries: the reverse of escalation (repeated blocks ⇒ propose relaxing).

### 5.3 diet103/claude-code-infrastructure-showcase — path- and content-scoped rules with block-once
10,060 stars, MIT, last push 13 Jul 2026. [read at source] https://github.com/diet103/claude-code-infrastructure-showcase/blob/HEAD/.claude/skills/skill-rules.json and `.claude/hooks/skill-verification-guard.ts`
- Store: one `skill-rules.json`. Each entry: `type` (`domain` or `guardrail`), `enforcement` (`suggest`, `warn`, `block`), `priority`, `promptTriggers` (`keywords`, `intentPatterns`), `fileTriggers` (`pathPatterns`, `pathExclusions`, `contentPatterns`), `blockMessage`, `skipConditions`.
- Retrieve: UserPromptSubmit matches the prompt against keywords and intent regexes and prints a short "use skill X" reminder (a pointer, not the content). PreToolUse on edits matches the file path and file content.
- Enforce: a `guardrail` with `enforcement: block` denies the edit once and tells the model to read the skill first. `skipConditions.sessionSkillUsed` then lets later edits through for the rest of the session (state keyed by session id). Other lifts: a `// @skip-validation` marker in the file, or an env var named per rule.
- This is **block first, then relax**: the opposite direction to job 6, but the same state machinery.
- Dependencies: Node (TypeScript run through a wrapper), per-project install by copying files. Not a plugin.

### 5.4 masondelan/selvedge — decisions with a machine-checkable expiry
28 stars, MIT, last push 5 Dec 2026, Python. Small user base; included for design, not adoption. [read at source] https://github.com/masondelan/selvedge
- Capture: the agent calls an MCP tool `log_change` with entity, diff and reasoning; a skill tells it when. A git post-commit hook stamps events with the commit hash.
- Store: SQLite at `.selvedge/selvedge.db`, append-only events per entity. Fields include reasoning, `constraint`, `revisit_after`, `stale_when`, `expires_when`; `change_type="supersede"` re-opens a reverted decision and rows show `superseded_by`.
- **Expiry grammar** [read at source] https://github.com/masondelan/selvedge/blob/HEAD/selvedge/expires_when.py: a closed grammar of exactly four shapes, rejected at write time otherwise — `library:NAME>=VERSION` (checked against locally installed package metadata), `entity:PATH:changes` (fires when a later change event is logged for that entity), `date:ISO`, and `manual:LABEL` (never auto-fires). Stated reason: "a condition that can't be evaluated deterministically is a condition that silently rots". Evaluated locally, no network, no model. A fired condition surfaces the decision through `stale_decisions` for review; it does not delete it.
- Enforce: PreToolUse on `Edit|Write|MultiEdit|NotebookEdit|Bash`. Edits touching watched globs (default migration/schema shapes, configurable) are blocked (exit 2, reason on stderr) **until the agent has called `prior_attempts` for that entity in this session**; the block message carries the prior reasoning. Only entities whose standing verdict is "reverted" gate. Any internal error allows. Disable with one env var. Session state in `<db dir>/hook_sessions/<id>.json`, pruned after 7 days. [read at source] `selvedge/hooks/pretooluse.py`
- Secrets: a built-in set of about eleven shapes (vendor-prefixed keys, PEM private-key header, JWT, bearer header, `secret = long value` assignments, URL with inline password) run on every write, but the policy is **"Warn, never reject"** and "Nothing here rewrites stored text". The secret is stored. [read at source] `selvedge/redaction.py`. Under this hackathon's rule that would score 0.
- Dependencies: Python, `uvx` or pip, MCP server.

### 5.5 gastownhall/beads — `bd rules audit` and `bd rules compact`
29,396 stars, MIT, last push 4 Dec 2026, Go binary with an embedded Dolt database. [read at source: README] https://github.com/gastownhall/beads
- Memory side: `bd remember "insight"` stores a project fact; `bd prime` prints workflow context plus memories and is run from a SessionStart hook installed by `bd setup claude`. "Compaction: semantic memory decay summarizes old closed tasks."
- **Deterministic contradiction and duplicate detection for `.claude/rules/*.md`** [read at source] https://github.com/gastownhall/beads/blob/HEAD/engdocs/RULES_AUDIT_DESIGN.md: tokenise each rule's `**Do:**`/`**Don't:**` lines into lowercase keywords; Jaccard similarity ≥ 0.6 ⇒ merge candidate; for contradictions, scope overlap at Jaccard ≥ 0.3 plus the same verb in one rule's Do and the other's Don't, or a hard-coded antonym pair. "No NLP libraries needed." `bd rules compact` previews a composite, and with `--force` writes it, copies each source to `<name>.md.backup` and deletes the sources. No model call.
- Dependencies: a compiled Go binary plus Dolt data in `.beads/`. Not usable inside a plugin-dir-only hand-in, but the algorithm is.

### 5.6 kenryu42/cc-safety-net
2,177 stars, MIT, last push 3 Dec 2026. [read at source: README] https://github.com/kenryu42/cc-safety-net
- A PreToolUse hook (`node dist/bin/cc-safety-net.js hook`) that parses shell commands and blocks destructive git/filesystem commands and reads of `.env`, SSH keys and cloud credentials. Presets Standard/Strict/Paranoid. A broken config "falls back to safe defaults instead of stopping your agent".
- Policy layering lesson: a project policy file may loosen rules unless the user sets a tighten-only env var; strict/paranoid flags "apply after every policy override". [read at source] `docs/residual-risk.md`
- It keeps an explicit registry of accepted bypass families: "'Can this be bypassed?' is always true for a static gate".
- Complaints: Windows `python3` in an older version (#2), and "PreToolUse hook is slow (~7 seconds) due to npx -y usage" (#16). [read at source] issues list

### 5.7 safedep/gryph
185 stars, Apache-2.0, last push 20 Nov 2026, Go binary. [read at source: docs] https://github.com/safedep/gryph/blob/HEAD/docs/security-policy.md
- YAML policy rules with CEL conditions over action type, path, command, tool, agent and project. Decisions: `allow`, `warn` (recorded only), `guidance` (delivered to the agent), `block`, `escalate` (pause for an operator), `defer`. Most restrictive wins: block > escalate > defer > guidance > warn > allow.
- Conditions can read per-session counters (`context.total_actions`, `errors`, `files_written`, `actions_since_intent` …). These are session-wide counts, not per-rule hit counts; I found no built-in "rule hit N times ⇒ block". [read at source]
- Approvals have scope `once | session | window` and a request TTL (30 min default; unanswered = deny).
- Distinguishing `warn` (human log) from `guidance` (model sees it) as separate decisions is exactly the gap hookify fell into.

### 5.8 inoX-Network/claude-code-safety-guard
11 stars, MIT, last push 28 Oct 2026, Python. [read at source: README] https://github.com/inoX-Network/claude-code-safety-guard
- Relevant for "how is a block lifted": the agent cannot lift its own block. It writes a proposal file (`confirmed: false`) into a pending directory and hands the person a ready-to-copy command; only the person's command creates the override. Overrides have a level (1–3), a scope, and a **mandatory `expires_at`** ("an override without expiry is discarded"). The override directory, the hook and the rules file are self-protected against Bash and Write/Edit.

### 5.9 dankefox/claude-code-reflection-hook — hit counters, promotion and decay on lessons
44 stars, AGPL-3.0 (do not copy), last push 16 Aug 2026. The repo is a README and a licence; the hook code is shown inline. [read at source] https://github.com/dankefox/claude-code-reflection-hook
- Store: `.claude/hooks/lessons.json`; each lesson has `scope` (file glob), `triggers` (substrings or `regex:` patterns), `lesson`, `weight`, `hits`, `last_hit`.
- Retrieve/enforce: PostToolUse on edits matches the diff against triggers within scope and prints the lesson as a warning. Reminder only.
- Counters: each hit `weight +1` (cap 10); 90 days without a hit `weight −1`; at 0 the lesson is deleted. A first-time mistake goes to a candidate pool (`lesson_candidates.json`); a second occurrence of the same kind **promotes** it to a real lesson; candidates expire after 30 days. Lessons in the same scope with ≥ 2 shared triggers are merged.
- Weight never changes the action. It does not escalate to a block.

### 5.10 auto-sop/auto-sop — recurring mistake ⇒ CLAUDE.md directive
0 stars, Elastic License 2.0, last push 18 Oct 2026. The learner and the secret scrubber are "proprietary and not included in the public repository"; only the installer, hook shim wiring and the CLAUDE.md editor are public. [read at source] https://github.com/auto-sop/auto-sop , `src/learner/README.md`, `src/scrubber/README.md`
- Claimed (README, not verifiable): hooks capture every interaction, "scrub secrets", write atomically; a learner run by an OS scheduler (launchd/cron/systemd/Task Scheduler) detects recurring mistakes with an "N>=3 evidence" threshold plus `claude -p` analysis and writes directives. [unverified — closed source]
- Verifiable and useful: the **managed section**. Directives live between two exact HTML-comment marker lines in `CLAUDE.md` with a "GENERATED - DO NOT EDIT" comment; the whole block is rewritten each time. A SHA-256 of the last written block is stored in `.auto-sop/state/`; if the block on disk no longer matches, the person hand-edited it and the editor aborts rather than overwrite. Duplicate or unbalanced markers are errors. [read at source] `src/managed-section/markers.ts`, `hash-store.ts`
- "Enforced" in its tagline means "written into CLAUDE.md". There is no block.
- Dependencies: Node 20+, a scheduler entry, self-update from npm, cloud stats sync.

### 5.11 plur-ai/plur
325 stars, Apache-2.0, last push 4 Dec 2026, TypeScript. 676 open issues. [read at source: README + `packages/core/src/secrets.ts`, `content-fields.ts`]
- Store: "engrams" as plain YAML under `~/.plur/` (user-global store, hierarchical `scope` such as `global`, `project:myapp`), each `plur_learn` call picks its scope. Activation decays over time and strengthens on access, so unused items "naturally fade from injection".
- Retrieve: hooks inject by hybrid search (BM25 + local embeddings, BM25 fallback).
- Secrets: a write-time "HARD scan" over every content field, with a compile-time table so a new field cannot be forgotten and a test that plants a canary in each field. Patterns are vendor-specific with guards against prose false positives (for example a prefix must not be glued to a preceding letter; a temporary cloud key id must contain a digit). A pack containing a secret is refused at install. The exact behaviour of `plur_learn` on a hit (reject vs redact) is [unverified].
- Dependencies: Node, MCP server, user-level hooks and config. Stores outside the project, which `--setting-sources project,local` style runs would not wire up.

### 5.12 sara-star-quant/presence
9 stars, Apache-2.0, last push 29 Nov 2026, Python. [read at source: README + `lib/redact.py`]
- Stop hook "calibrated confidence" gate: a success claim ("fixed", "done") must be backed by a passing test or build since the last code change. Outcome log watches for reverts and tells later sessions "your last 3 changes here were reverted within 24h".
- Secrets: redaction "before anything is written", replacement format `[REDACTED:<kind>]` so a reader knows what was removed. Two levels: standard (about sixteen vendor shapes, PEM blocks, bearer/basic headers, env-style assignments whose key name hints at secrecy) and aggressive (adds any 32+ hex run, any 40+ base64 run, and any uppercase-key assignment; "will sometimes redact non-secrets; that is the intended trade-off").

### 5.13 roampal-ai/roampal-core
53 stars, Apache-2.0, last push 26 Sep 2026, Python. [read at source: README]
- Outcome-scored memory: hooks prompt the model to call `score_memories` each turn; "good advice gets promoted, bad advice gets demoted"; five collections with promotion/demotion/decay. Needs a local HTTP server on a fixed port and ChromaDB. No secrets filter mentioned in README or ARCHITECTURE (grep found none). [read at source]

### 5.14 basicmachines-co/basic-memory (Claude Code plugin)
4,842 stars, AGPL-3.0, last push 4 Dec 2026. [read at source: plugin README] https://github.com/basicmachines-co/basic-memory/tree/HEAD/plugins/claude-code
- Markdown notes as a knowledge graph. Plugin hooks: SessionStart briefing (active tasks, open decisions, recent checkpoints), PreCompact checkpoint. Skills: `bm-decide` writes a typed `decision` note with rationale, alternatives, consequences; `bm-remember`. Hooks are `uv run` scripts and need the separate `basic-memory` MCP server installed: "a hard prerequisite".

### 5.15 oraios/serena memories
31,978 stars, own licence file ("Serena Licensing Overview"), last push 4 Dec 2026. [read at source: README]
- Memory is a simple set of project Markdown files the agent reads/writes through MCP tools; the README itself says "Despite its simplicity" and that users combine it with `AGENTS.md`. No capture hook, no staleness, no enforcement.

### 5.16 GWUDCAP/cc-sessions, carlrannaberg/claudekit, disler/claude-code-damage-control, disler/claude-code-hooks-mastery
[read at source: README for each]
- **cc-sessions** (1,537 stars, MIT, last push 17 Dec 2025 — a year stale): Edit/Write/MultiEdit "are completely blocked" by default until the person types a trigger phrase approving the discussed plan; a change of plan throws the agent back to discussion mode. Block lifted only by the person's words, detected in UserPromptSubmit. Python or JS install into the project.
- **claudekit** (763 stars, MIT, last push 31 Mar 2026): Node CLI of hooks — `file-guard` (blocks access to sensitive files, 195+ patterns), `self-review`, `check-todos`, `codebase-map` ("invisible codebase context once per session"), git checkpoints on Stop.
- **damage-control** (478 stars, no licence file, last push 4 Jan 2026): `patterns.yaml` with three path classes (`zeroAccessPaths`, `readOnlyPaths`, `noDeletePaths`) and bash patterns; some patterns return "ask" instead of deny. Needs `uv` or `bun`.
- **hooks-mastery** (3,999 stars, no licence file, last push 4 Mar 2026): tutorial examples run with `uv run`. No rule or memory system.

### 5.17 Others checked and set aside
- **Myr-Aya/GouvernAI** (26 stars, MIT): "escalation" there means raising a risk tier for bulk or unfamiliar targets, not for repeats. [read at source: README]
- **JeongJaeSoon/agent-guard** (48 stars, MIT, shell): PreToolUse blocks `.env` reads, PostToolUse masks secret-like tool output, and staged lines are scanned with gitleaks before `git commit`; if the scan cannot run it blocks by default. Requires gitleaks 8.30+, `jq`, `awk`. [read at source: README]
- **jungjaehoon-lifegamez/MAMA** (15 stars, MIT): its Claude Code plugin has one hook (SessionStart: latest checkpoint and newest active decisions); "nothing is saved automatically". SQLite in `~/.claude/`, 1024-dim local embeddings, Node 22.13+. [read at source: plugin README]
- **awesome-claude-code** (59,410 stars, CC BY-NC-ND 4.0): used as an index only. Its memory and guardrail entries are the ones above plus several low-star projects not opened (agentcairn, Claude Mnemonic, fable, funes, Dippy). [read at source] https://github.com/hesreallyhim/awesome-claude-code/blob/HEAD/README.md

---

## 6. The six specific questions

### Q1. Does any existing plugin escalate automatically from reminder to block after repeated violations?
**No shipping Claude Code plugin does this for a user-written rule.** What exists:

| Project | What it does | Counter and where | How lifted | Tag |
|---|---|---|---|---|
| dcg | Designed ladder WARNING → SOFT_BLOCK → HARD_BLOCK by occurrence count, for its fixed destructive-command packs only | Session: in-memory map by command hash (per process). History: SQLite, 24 h window, default thresholds 2 and 5 | confirm code, `allow-once <code>`, allowlist entry with reason and optional expiry | Design and source files [read at source]; live wiring in hook mode [unverified]; doc status DRAFT |
| tdd-guard | Lint only: first a one-time notice-block, then a block after every edit while issues remain | One boolean `hasNotifiedAboutLintIssues` in `.claude/tdd-guard/data/lint.json` | Automatically when lint is clean; or person types `tdd-guard off` | [read at source] |
| compound-engineering | "When the lesson has come back", a note is not enough: write a test or lint rule instead | No counter; a model judges High overlap with an existing learning | n/a (it is a CI check) | [read at source] |
| reflection-hook | Counts hits per lesson, promotes a candidate on the 2nd occurrence, decays weight | `hits`, `weight`, `last_hit` in `lessons.json` | n/a — never blocks | [read at source] |
| diet103 | The reverse: block once, then allow for the session | per-session state file | skill read, file marker, env var | [read at source] |
| hookify | `warn` or `block` chosen by hand per rule; no counter | none | edit the rule file to `warn` or `enabled: false` | [read at source] |
| gryph | Separate rule actions; session-wide counters usable in conditions, no per-rule hit count | SQLite | operator approval with scope once/session/window | [read at source: docs] |

One public hackathon entry opened (`dimigeorgiou`) increments a `violation_count` per rule but only after it has already blocked; the count does not drive the decision. [read at source] `solution/lib/nsit.py` in https://github.com/dimigeorgiou/never-say-it-twice

So automatic remind → block for a learned project rule, with a persisted per-rule counter and a clean way for the person to lift it, is open ground.

### Q2. Does any plugin expire a rule on a condition, or verify an instruction against the code?
- **Expire on condition:** selvedge (`expires_when` closed grammar: library version, entity changed, date, manual; plus `revisit_after`, `stale_when`) [read at source]. compound-engineering (`retire_when`, free text, checked by the model during refresh through whatever interface the source exposes; never inferred when absent) [read at source]. dcg allowlist entries and safety-guard overrides carry `expires_at` — but those expire a *permission*, not a rule [read at source].
- **Nobody found** expires on "branch merged", "PR merged" or "file exists" as a first-class deterministic condition. CE's validator does check "merged in #N" claims with `gh pr view`, as a truth check on the doc, not as an expiry trigger.
- **Verify against the code:** compound-engineering only — the stdlib script (paths exist, line numbers in range, commit hashes resolve, links resolve) plus a subagent for behaviour claims, plus the refresh audit [read at source]. selvedge's `entity:PATH:changes` is log-derived, explicitly "not parsed code". claude-md-management lists "stale commands" as something to flag, by model judgment only.
- hookify, security-guidance, tdd-guard, diet103, reflection-hook: no expiry and no verification.

### Q3. Does any plugin scope rules by path or task and inject only on match?
Yes, several, all by their own matcher at hook time:
- hookify: `file_path` condition on PreToolUse edits; `event` picks bash/file/stop/prompt [read at source].
- security-guidance custom rules: `paths` and `exclude_paths` globs relative to the project root [read at source].
- diet103: `pathPatterns`, `pathExclusions`, `contentPatterns` on edits, and prompt keywords/intent regexes on UserPromptSubmit (task scoping) [read at source].
- selvedge: `watch_globs` [read at source]. reflection-hook: `scope` glob plus triggers [read at source].
- compound-engineering: `applies_when`, `module`, `component` matched by a search agent at plan time; and a standard is written to "the `CODING_STANDARDS.md` nearest the affected code" (directory scoping by file placement) [read at source].
- plur: scope namespace filter at recall [read at source: README].
- **None of the cloned projects writes `.claude/rules/*.md` with a `paths:` field, and none writes nested `CLAUDE.md` files as its scoping mechanism.** A grep for `.claude/rules` across all clones hits only beads (which audits that folder) and safety-guard (which protects it). [read at source] So using Claude Code's own path-scoped loading as the delivery channel is also open ground; whether that loading works under `--setting-sources project,local` belongs to the docs research area. [unverified here]

### Q4. Does any plugin replace or merge contradictory lines in CLAUDE.md rather than append?
- **Not for CLAUDE.md itself.** claude-md-management only adds, as diffs with approval [read at source]. hookify does not touch CLAUDE.md.
- auto-sop **regenerates** its whole marked section each run (so it replaces rather than appends inside its own block) and refuses to write if the block was hand-edited (hash mismatch) [read at source]. How it decides the new contents is closed source.
- beads `bd rules compact` merges near-duplicate `.claude/rules` files into one composite and detects contradictions deterministically (Jaccard + Do/Don't polarity + antonym list); backups, preview by default [read at source: design doc].
- compound-engineering does it for its own `docs/solutions` store by model judgment: High overlap ⇒ update in place; refresh ⇒ Consolidate/Replace/Delete, with contradiction ranked above staleness. It explicitly "must never edit a skill, runbook, or instruction file" during refresh; a contradiction with CLAUDE.md is only reported [read at source].
- The two low-star "claude-md-linter" repos found by search (0 stars each) were not opened. [unverified]

### Q5. Does any plugin filter secrets before writing memory?
| Project | Approach | Outcome on a hit | Tag |
|---|---|---|---|
| plur | Vendor-shape regexes with prose guards; one table of content fields checked by the compiler; canary test per field | hard scan at write; packs refused | [read at source]; exact `learn` behaviour [unverified] |
| presence | Regex set at two levels; aggressive level adds long hex/base64 runs and any uppercase-key assignment | replaced with `[REDACTED:<kind>]` before writing | [read at source] |
| selvedge | About eleven shapes; deliberately no bare-entropy rule | **warns and stores it anyway** | [read at source] |
| agent-guard | gitleaks on staged lines; blocks `.env` reads; masks tool output | block; fail closed if the scanner cannot run | [read at source: README] |
| security-guidance | Never writes content; telemetry is counts only; a "files whose name looks like a secret" counter | n/a | [read at source: README] |
| auto-sop | "scrub secrets" before capture | closed source | [unverified] |
| hookify, compound-engineering, claude-md-management, tdd-guard, diet103, reflection-hook, beads, basic-memory, serena, roampal, MAMA | nothing found | secret would be stored | [read at source] for the first six; README-level for the rest |

The pattern families that recur across plur, presence and selvedge, in words: cloud access-key ids (a fixed four-letter prefix plus 16 uppercase/digits), source-host tokens (a short lowercase prefix, underscore, 36+ base62), chat-platform tokens (prefix, hyphen, digits and letters), payment keys (a two-letter prefix, `live` or `test`, 16–24+ chars), model-provider keys (a short prefix, hyphen, 32+ chars), a three-part dot-separated base64url web token, a bearer or basic auth header followed by a long opaque string, a PEM private-key block, `NAME = value` where the name contains key/secret/password/token and the value is 16+ opaque chars, and a URL with `user:password@`.

Two findings against the easy assumption that "a regex list is enough": selvedge and plur both document that bare high-entropy matching fires on commit hashes, UUIDs and fixtures; and none of these filters looks at **where a value came from** (for example, any value that also appears in the project's `.env` file). Nobody does an exact-value denylist built from the env files, which is the direct test this hackathon applies.

### Q6. Pure shell versus runtime dependencies
| Needs only bash/sh | Python 3 (stdlib) | Node / npx / bun | Compiled binary or server |
|---|---|---|---|
| learning-output-style, explanatory-output-style (SessionStart only) | hookify; security-guidance (plus pip-installed SDK and a model API); compound-engineering validators; reflection-hook; safety-guard; presence; GouvernAI | tdd-guard (Node 22, npx per hook, model call); cc-safety-net; diet103; claudekit; auto-sop; plur; MAMA | dcg (Rust); gryph (Go); beads (Go + Dolt); selvedge (Python + uvx + MCP + SQLite); basic-memory (uv + MCP server); roampal (HTTP server + ChromaDB); serena (MCP) |
| agent-guard is shell but needs `jq`, `awk`, gitleaks | | | |

No project that does rule matching, memory or enforcement is pure shell. Every Python-based one has open Windows issues about `python3` not being on PATH; security-guidance ships a 573-line bash launcher just to find a working interpreter. [read at source] `hooks/sg-python.sh` line count; hookify issues listed in section 2. cc-safety-net's issue #16 records a 7-second PreToolUse hook caused by `npx -y`.

---

## 7. Job-coverage matrix

Y = does it with code or a concrete, specified procedure. P = partly (see note). – = not at all. Based only on what was read as tagged above.

| Project | 1 Decision + why/who/when, back next session | 2 Ends on condition / stale vs code | 3 Scoped to folder/task | 4 Learn from failure | 5 Clean, replace not append | 6 Repeat ⇒ block | Secrets kept out |
|---|---|---|---|---|---|---|---|
| hookify | – | – | P (path/tool conditions) | P (analyzer prompt finds corrections) | – | P (block by hand, no counter; model not told why) | – |
| claude-md-management | P (one-liners, no who/when) | P (flags stale by judgment) | P (picks which CLAUDE.md) | P (session gotchas) | – (adds only) | – | – |
| security-guidance | – | – | Y (`paths` globs) | – | – | – (reminder once per file+rule) | n/a (stores no content) |
| compound-engineering | P (why + when + where; no who; pull-only) | **Y** (`retire_when`, claim validator, refresh audit) | P (`applies_when`, nearest standards file) | **Y** | **Y** for its own store; never CLAUDE.md | P (repeat ⇒ test/lint, not a block) | – |
| tdd-guard | – | – | P (ignore patterns) | – | – | P (one fixed rule; one-bit escalation for lint) | – |
| dcg | – | P (allowlist expiry) | P (per-agent profiles) | – | – | P (designed ladder for fixed rules; wiring unverified) | n/a |
| diet103 showcase | – | – | **Y** (path + content + prompt) | – | – | P (block-then-relax) | – |
| selvedge | **Y** (reasoning, time, commit, entity; MCP) | **Y** (closed expiry grammar; supersede chain) | P (entity paths, watch globs) | P (prior attempts, reverted) | P (append-only + supersede) | P (block until history read) | **No — warns and stores** |
| beads | P (`bd remember`, injected by `bd prime`) | – | – | – | **Y** (`rules audit`/`compact`) | – | – |
| reflection-hook | – | P (weight decay to deletion) | Y (glob + triggers) | **Y** (candidate ⇒ lesson on repeat) | P (auto-merge) | – (counts, never blocks) | – |
| auto-sop | – | [unverified] | – | P (claimed, closed) | P (regenerated managed block) | – | [unverified] |
| plur | P (engrams; user-global store) | P (activation decay) | Y (scope namespace) | P (feedback strengthens) | [unverified] | – | **Y** |
| presence | – | – | – | P (revert history surfaced) | – | P (Stop gate on unbacked "done") | **Y** |
| basic-memory | Y (typed decision notes; needs MCP server) | – | – | – | – | – | – |
| cc-safety-net / gryph / safety-guard / damage-control | – | P (override expiry) | P | – | – | P (static blocks) | n/a (block reads of secret files) |

### Gaps nobody covers
1. **Remind first, then block after N repeats, for a rule the project itself wrote**, with the count persisted per rule in the project and the block message carrying the rule's why and source. dcg has the ladder shape only for built-in command packs; nobody has it for learned rules.
2. **A block that names its own lift.** hookify's blocks reach the model as a bare "Blocked by hook". Only dcg (short code), selvedge (do the documented check) and safety-guard (person-run command with expiry) tell the reader how to get unblocked.
3. **Provenance on the item.** No rule format found records who said it and in which session. hookify has none of why/who/when; CE has when/where/why but no speaker; selvedge has reasoning and commit but the "who" is the agent.
4. **Deterministic expiry on repo facts** (file gone, symbol gone, branch merged, dependency version in the lockfile). selvedge's grammar is the only deterministic one and covers dates, logged entity changes and installed Python packages only.
5. **Replacing a contradicted line inside CLAUDE.md.** Anthropic's own plugin only appends. The only deterministic contradiction detector (beads) works on `.claude/rules` files in a Do/Don't format.
6. **Using Claude Code's native path-scoped rule files as the delivery channel.** Everyone re-implements matching in a hook.
7. **Secrets by exact value.** All filters are shape-based; none denies the literal values present in the project's env files, and the most decision-focused tool (selvedge) stores the secret on purpose.
8. **All six jobs in one zero-install package.** The only project strong on jobs 2, 4 and 5 (CE) has no hooks, no injection and no block; the only ones with blocks have no memory.

---

## 8. Design lessons

### Good
- **Set a bar before saving** (CE): would a future engineer working from the current tree still repeat the mistake? If not, write nothing and say why. Keeps the store small, which is itself job 5.
- **One lesson, one home, strongest form** (CE): check > standard > note; when a noted lesson recurs, move it up a form rather than repeat the note.
- **Closed, locally evaluable expiry grammar** (selvedge): reject conditions that cannot be checked; a fired condition flags for review rather than silently deleting.
- **"Unverifiable is not false" and "missing files prove the implementation is gone, not the problem"** (CE): staleness logic must not delete on absence of evidence.
- **Dedupe key = target + rule, with baseline suppression** (security-guidance): remind once per file and rule per session, and never about something that was already there before the turn.
- **Atomic state writes under a lock, old state garbage-collected** (security-guidance): temp file then rename; flock; 30-day sweep.
- **Fail open on your own errors, but say so** (hookify, selvedge "never block on a miss", cc-safety-net "broken config falls back to safe defaults"). The counter-example is tdd-guard #193, where a retired model id blocked every edit.
- **Deliver reminders through a channel the model reads.** `additionalContext` (security-guidance) and exit 2 with stderr (selvedge) reach the model; `systemMessage` (hookify) does not.
- **Block messages carry the reason and the way out** (selvedge, dcg, diet103).
- **The agent may propose a lift but not grant it; lifts expire** (safety-guard, dcg, gryph).
- **Repo-controlled files can add rules but not remove protection** (security-guidance framing; dcg refusing graduation settings from repo config; cc-safety-net tighten-only switch).
- **Managed block with markers and a stored hash** (auto-sop): own a clearly marked region of CLAUDE.md, detect hand edits, never clobber them.
- **Cheap deterministic contradiction detection** (beads): shared keywords plus opposite polarity plus a small antonym list, no model call, preview and backup before applying.
- **Redaction that leaves a typed placeholder** (presence), and **a single table of fields to scan with a canary test per field** (plur), so a new field cannot leak by omission.
- **Promote on the second occurrence, decay when unused** (reflection-hook): a simple, explainable life cycle with three numbers per item.
- **Re-read rule files on every call** (hookify): new rules work immediately, no restart.

### Bad
- **Hand-rolled YAML parsing** (hookify): produced bugs with `---` inside a pattern, `enabled: no` read as enabled, and multi-line values.
- **cwd-relative paths in hooks** (hookify): rules silently stop when the tool's working directory moves. Use the project directory from the hook input or environment.
- **A bare interpreter name in `hooks.json`** (hookify): `python3` missing ⇒ nothing works on Windows; a missing script ⇒ exit 2 ⇒ every tool call denied.
- **No matcher on PreToolUse** (hookify, auto-sop): an interpreter start on every tool call, including reads.
- **Field-name drift against the hook payload** (hookify reads `user_prompt`, Claude Code sends `prompt`): test against real payloads.
- **A model call in the blocking path** (tdd-guard): slow, costly, false blocks, and it fails closed when the model id retires.
- **`npx` in a hook** (tdd-guard, old cc-safety-net): seconds per call.
- **Capture that is only a prompt** (hookify analyzer, claude-md-management): nothing happens unless the person runs the command, and the output has no schema to check.
- **Pull-only retrieval** (CE, MAMA, serena): learnings are invisible unless the workflow asks for them.
- **Append-only CLAUDE.md maintenance** (claude-md-management): guarantees growth and contradictions over time; it also points at file names Claude Code may not load.
- **Warn-but-store for secrets** (selvedge): a deliberate choice there, an automatic zero here.
- **Stores outside the project or behind a server** (plur, MAMA, roampal, basic-memory, beads): cannot be judged by "read what the plugin kept" in the project, and need installs the organisers' run will not have.
- **In-memory counters in a per-call process** (dcg `session.rs`): a hook process dies after each call, so an escalation counter has to be on disk.
- **Idle context cost** (CE issue #139, "~12k tokens" idle; #1999 "8x" cost): many always-loaded skills are themselves a complaint.

---

## Ideas worth borrowing

- **Remind → block ladder with on-disk per-rule counts and a time window.** Source: dcg graduated-response design (thresholds 2 in session, 5 in 24 h), tdd-guard's notified flag. Job 6. Cost M. Risk: false blocks; keep "critical" style overrides and a clear lift. dcg's licence has a rider — borrow the idea only.
- **Block message = rule text + why + who/when + exactly how to lift.** Source: selvedge, dcg, and hookify issues #6314/#4260 as the anti-example. Jobs 6 and 1. Cost S. Risk: none; must use the reason channel the model reads (deny reason or exit 2 stderr).
- **Lift only by the person, recorded, with expiry.** Source: safety-guard proposal/confirm flow, dcg `allow-once` code and `--expires`, cc-sessions trigger phrase in UserPromptSubmit. Job 6. Cost M. Risk: in the automated final round nobody may be there to lift; the lift must also be possible by the scripted "person" message.
- **Auto-lift when the condition clears.** Source: tdd-guard flag reset when lint is clean. Jobs 6 and 2. Cost S.
- **Closed expiry grammar evaluated locally.** Source: selvedge `expires_when` (date, entity changed, library version, manual). Extend with repo facts nobody covers: path exists/missing, text still present in file, branch merged into default, dependency version in the lockfile. Job 2. Cost M. Risk: natural-language conditions must be mapped into the grammar by the model at capture time; keep a `manual:` fallback that only flags.
- **Mechanical claim check on every stored instruction.** Source: CE `validate-doc-claims.py` (cited paths exist, lines in range). Job 2 (stale because the code moved). Cost S–M in shell with `git ls-files` and `grep`. Risk: historical citations; flag for review, never auto-delete ("unverifiable is not false").
- **Counterfactual bar before saving.** Source: CE durable bar. Jobs 5 and 4. Cost S (prompt wording). Risk: under-capture in a scored scenario where every decision matters; apply the bar to failure lessons, not to explicit decisions.
- **Update on high overlap instead of adding; contradiction outranks staleness.** Source: CE assembly table and refresh rules. Job 5. Cost M.
- **Deterministic contradiction and duplicate pass.** Source: beads rules-audit design (keyword Jaccard, Do/Don't polarity, antonym pairs). Job 5. Cost M in shell/awk; S if a model does the judgment and the script only pre-filters candidates. Risk: free-form CLAUDE.md lines are less regular than Do/Don't rules.
- **Owned, marked block in CLAUDE.md plus a stored hash.** Source: auto-sop managed section (idea only; ELv2 licence). Job 5. Cost S. Risk: the scorer accepts every proposed change, so also handle replacing lines *outside* the block by proposing an explicit diff.
- **Per-item scope globs and prompt triggers, matched in the hook; inject a pointer or one line, not the whole store.** Source: diet103 `skill-rules.json`, security-guidance `paths`/`exclude_paths`, reflection-hook `scope` + `triggers`. Job 3. Cost M.
- **Remind once per (target, rule) per session, with baseline suppression.** Source: security-guidance `shown_warnings`. Jobs 3 and 6 (the reminder stage must not nag). Cost S.
- **Candidate pool: first failure is a candidate, second promotes to an instruction; unused items decay.** Source: reflection-hook; CE "when the lesson has come back". Job 4 and extensions ("turn a repeatedly failing command into an instruction", "retire instructions that never matter"). Cost M.
- **Back an instruction with a check, proven to pass now and fail on the defect.** Source: CE form 2. Extension. Cost L. Risk: writing tests into an unseen project.
- **Secrets: redact at one choke point, typed placeholder, field table, canary test; add an exact-value denylist from the project's env files.** Source: presence, plur; the denylist is new. Secrets rule. Cost S–M. Risk: shape regexes miss unprefixed values, which is why the exact-value list matters; never store the denylist itself (hash or re-read at write time).
- **Atomic write + lock + garbage collection for state.** Source: security-guidance `session_state.py`. All jobs. Cost S.
- **Repo files may tighten, never loosen.** Source: security-guidance trust model, dcg, cc-safety-net. Job 6 safety. Cost S.
- **Fail open with a visible note; never let a hook error deny a tool call.** Source: hookify (good intent, bad `python3` wiring), selvedge. All jobs. Cost S.
- **Pure-shell hooks with a matcher.** Source: counter-lesson from hookify, tdd-guard, cc-safety-net issues. All jobs. Cost: constrains implementation to bash + `jq`-free parsing or a guarded optional interpreter. Risk: JSON handling in bash; if `jq` or `python3` is used, probe for it and degrade instead of failing.

## Could not verify

- hookify behaviour by execution: the run was denied by the session's permission classifier, so warn/block output shapes, case-insensitive matching and cwd-relative loading are from reading the source and the issue tracker, not from a run.
- dcg: whether the graduated ladder is active in the shipped hook decision path (the design doc is marked DRAFT; code search found the session tracker referenced only from its own module, tests and docs). The Rust source beyond `src/session.rs` and the head of `src/output/escalation.rs` was not read.
- auto-sop: learner and scrubber are closed source; the "N>=3 evidence" threshold and secret scrubbing are README claims.
- plur: exact behaviour of `plur_learn` when a secret is detected (reject or redact); issue themes not read despite 676 open issues.
- nizos/probity (the successor to tdd-guard): not opened.
- Whether `.claude.local.md` / `.claude.md` (named by claude-md-management) are loaded by Claude Code 2.1.337, and whether `if`, `asyncRewake`, `holdsTools` hook fields work there: not checked here; belongs to the Claude Code docs area.
- Whether native `.claude/rules` path-scoped loading works under `--setting-sources project,local`: not checked here.
- README-only rows (cc-sessions, claudekit, damage-control, hooks-mastery, basic-memory, serena, roampal, MAMA, GouvernAI, gryph beyond its policy doc, agent-guard, safety-guard, cc-safety-net): source not read; licence shown is the GitHub API value. damage-control and hooks-mastery have no licence file detected.
- "cc-safety" as a separate project: not found.
- Official plugins `pr-review-toolkit`, `code-review`, `session-report`: not read.
- The two `claude-md-linter` repositories and `wrsmith108/claude-md-optimizer` (25 stars) found by search: not opened.
- Top-complaint lists are from issue titles sorted by comment count; issue bodies were not read except where a number is cited with a quoted title.
