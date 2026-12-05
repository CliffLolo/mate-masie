# C1b — Competitor entries to "Never say it twice" (public repos, as of Sat 5 Dec 2026 ~10:30 UTC)

Method: `gh search repos`, `gh search code "never-say-it-twice"`, and `gh api repos/proxify-hackathons/never-say-it-twice-starter/forks`; every non-empty repo shallow-cloned and read (plugin.json, hooks.json, hook scripts, skills, READMEs, design docs). Nothing from these repos was executed. All claims below are **[read at source]** at the repo URL given in each heading (the default branch at clone time) unless tagged otherwise. Claims that an entry "passes N tests" or "works in live runs" are the authors' own statements, **[unverified]** by us. We learn the field; no code is copied.

## 1. The field at a glance

- **18 entries with real work found** (17 with plugin code, 1 design/prototype only). **9 further repos are untouched starter copies or empty.** The search is certainly incomplete: private repos and repos with unrelated names are invisible.
- The field is **strikingly uniform**. The modal entry is: command hooks on SessionStart + UserPromptSubmit + PreToolUse + PostToolUse(Bash) + PostToolUseFailure(Bash) (+ Stop); a regex cue list in UserPromptSubmit that *nudges the main Claude*; the main Claude writes the memory by running a plugin CLI (`nsit remember/add ...`) on the Bash PATH via the plugin's `bin/`; a JSON (or one-file-per-rule) store inside the project; a managed block in `CLAUDE.md` and/or `.claude/rules/*.md` with `paths:`; typed end conditions (date / branch merged / file exists / file gone / tag); "failed command then similar working command" pairing for lessons; PreToolUse `deny` after N strikes; a regex + `.env`-value secret scrubber.
- **Only 1 of 17 makes a model call from a hook** (teoad95: `claude -p --model haiku`). Everyone else states "no network calls, no model calls" as a selling point. One more (mostafasayed) calls `claude -p` only in a manual `replay` command.
- **Languages:** Python stdlib 9, Node no-deps 6, Rust prebuilt binary 1, shell+Python skills-only 1. Nobody needs pip/npm install, sqlite, a vector DB or a daemon.

### Untouched / empty (no competitive information)
jkd2bleu, shsharma-work, timdesi (my-never-say-it-twice-plugin), philipesouzasantos, eibrahimli, sam0hack, RadwaSK (all forks, 0 commits ahead: `solution/` is the 5-line starter manifest), loris-demarchi, pajazi (starter copy), lkapustina (empty repo). bl3d1D/proxify-hackathon and mustterziu/hackathon-proxify are entries to a *different* Proxify challenge ("Go beyond your stack").

## 2. Entry by entry

LOC = lines under `solution/` (tests included where they live there). "Agent-CLI capture" = hook nudges, main Claude runs the plugin's CLI.

### 2.1 paulo-raoni/say-once — https://github.com/paulo-raoni/say-once
- **Size/maturity:** ~8,100 LOC Python stdlib (3.9+), 29 test files incl. `test_secrets_redteam`, `test_store_redteam`, three "hardening" suites, e2e. Last push 5 Dec. No LICENSE file seen.
- **Capture:** UserPromptSubmit cue spotting, agent-CLI (`say-once add --text --why --quote --by person|claude`); Stop asks once if nothing was saved.
- **Store:** `.say-once/rules/<id>.json`, one file per rule, committed. Fields: id, text, why, said_by, said_by_name, said_at, source (session id + quote, 200 chars max), scope (paths/commands/keywords), fails, until (date/path_exists/path_absent/branch/text), anchors, check (glob/prefix + optional `forbid` code string), mode, strikes, status (active/expired/stale/retired/superseded), supersedes/superseded_by. Session state in `$CLAUDE_PLUGIN_DATA` per project hash.
- **Retrieve:** unscoped rules in a CLAUDE.md managed block (newest 25); scoped rules on Read/search in scope; **first write/command in scope with no prior read is refused once with the rule**, retry passes. Each rule once per session.
- **Enforce:** two strikes (user complaint "you did it again" or a detected breach) turn `remind` into `block`; PreToolUse also refuses Claude's own attempts to lift the block unless the prompt asked. `--forbid` narrows a block to writes that add a specific code string.
- **Staleness:** end conditions at SessionStart and when git HEAD moved; anchors gone -> stale; reads hand-written CLAUDE.md for dead paths (up to 5); usage counting, rules that never come up in 10 sessions/14 days offered for retirement.
- **Secrets:** single write path through a scrubber; reads `.env*` values in memory; a "store watcher" that **deletes anything in `.say-once/` that is not a scrubbed rule file**; a "backstop" that hashes lines with a random key.
- **CLAUDE.md:** never written by the plugin; it prints the new block and Claude applies it with Edit.

### 2.2 marjan89/never-say-it-twice ("gate") — https://github.com/marjan89/never-say-it-twice
- **Size/maturity:** ~11,500 lines of Rust in `solution/gate/src` plus a large recorded-replay fixture corpus (888 files). **Ships prebuilt binaries** in `solution/bin/{darwin,linux}-{arm64,x64}/gate` (~6.7 MB each) with SHA256SUMS and a POSIX-sh launcher. LICENSE present. README is still the starter README.
- **Capture:** agent-CLI. SessionStart prints usage; the agent runs `gate persist --session <id> <<EOF` with TOML. Stop hook blocks once when a cue was seen and nothing persisted, and separately asks "what does this failure teach us?" listing failed calls of the turn. Provenance `message` (transcript message uuid) is filled from `transcript_path`.
- **Store:** `.claude/gate/rules/<uuid-v7>.toml`, committed, modes 700/600 re-applied each run. Schema: rule, why, status (active/ended/stale) + reason/at, supersedes, `[promotion]`, `[provenance]` who/when/session/message/source (stop|correction|failure|operator), `[scope]` tools/paths/triggers/commands/anchors, `[[violation]]` blocks (parsed command prefix + args_any/args_all, or content regex for Edit/Write, plus a hint), `[[end]]` blocks (git_merged, path created/deleted, prose).
- **Enforce:** shell commands parsed with **tree-sitter**; soft deny first, hard after `promote_after = 2`. **`fail_mode = "closed"`**: the launcher exits 2 on a crash for tool hooks when the project has rules.
- **Secrets:** gitleaks default rule set compiled in + literal `.env*` values; any failed write "fails loud".
- **CLAUDE.md:** plugin syncs a managed block itself; offers to import unmanaged hand-written lines; reports missing paths.
- **Risk they took:** binary size and platform coverage; fail-closed could stall a scoring run.

### 2.3 nikashio/Proxify-Hackathon — https://github.com/nikashio/Proxify-Hackathon
- **Size/maturity:** ~6,000 LOC Node (no deps). **`evals/`: 146 offline cases (train/holdout split), generated fake secrets as a kill switch, injected-token count reported per run.** Cases were mined from the author's own Claude Code history (11,000 messages, 8,000 failed tool calls). Three adversarial review rounds documented in the README.
- **Capture:** agent-CLI (`nsit remember --kind decision|rule|lesson|fact --rule --why --who ...`); Stop holds the turn once on a clear decision.
- **Store:** `.claude/memory/<id>.md` (committed), flat frontmatter: kind, status, who, when, why, scope (paths/commands/prompts), until, anchors, guard, supersedes. `.claude/memory.local/` (git-excluded via `.git/info/exclude`) for private memories, `strikes.jsonl`, `history.jsonl`. Session scratch in `CLAUDE_PLUGIN_DATA`, **append-only event log** because parallel hooks overwrote a shared state file.
- **Retrieve:** SessionStart capped at 1,500 tokens; any one tool call at 800; once per session per memory.
- **Enforce:** guard with `watch` (warn, then block from the 2nd hit) or `block`; strikes kept off the committed file so `git status` stays clean; **self-tamper protection** (Claude cannot edit/retire/supersede a guarded memory unless the user asked).
- **Staleness:** until (date/tag/merged branch/file), anchors on file, symbol-in-file, and **dependency major version across 8 manifest formats**; git rename tracing; squash-merged+deleted branch listed for review.
- **Secrets:** refuse at `remember`; PreToolUse denies writing a secret into memory, CLAUDE.md, AGENTS.md, `.claude/rules/`.
- **CLAUDE.md:** never edited by the plugin; it names the `file:line` to replace and Claude edits.
- **User-visible trace:** one dim `systemMessage` line per action; `nsit history --missed` logs probable misses.

### 2.4 mostafasayed/never-say-it-twice — https://github.com/mostafasayed/never-say-it-twice
- **Size/maturity:** ~2,150 LOC Node (no deps), README claims 62 tests; MIT; pushed 5 Dec.
- **Capture:** agent-CLI (`nsit add`, JSON on stdin), **auto-approved by the plugin's own PreToolUse `allow` for exactly that command shape**.
- **Store:** `.claude/nsit/rules.json` + `history.jsonl` (`merge=union` via its own `.gitattributes`); counters in `.git/nsit/state.json`. Fields: text, why, who, when, source, scope, end condition, enforcement, status.
- **Retrieve:** managed CLAUDE.md block for global rules; `.claude/rules/nsit-<id>-<slug>.md` with `paths:` for folder rules; command/task rules via hooks. Writes into `AGENTS.md` instead when CLAUDE.md imports it.
- **Enforce:** written "never/don't" + backticked command/flag/path are blocked, including hand-written lines in CLAUDE.md and nested CLAUDE.md.
- **Staleness:** branch-merged (merge commit, fast-forward, squash), tag, version, date, file-exists/missing; stale checks on paths, package scripts, make targets, package manager.
- **Extensions: all four attempted** — repeat-failure across two sessions auto-records a lesson; unused-rule retirement after 20 sessions; `check: {forbid:[...], paths:[...]}` plus `nsit verify` as a lint step; `nsit replay <id> "<task>"` runs `claude -p` twice in throwaway git worktrees, with and without the rule.

### 2.5 MohannadElemary/proxify-challenge ("Accord") — https://github.com/MohannadElemary/proxify-challenge
- **Size/maturity:** ~7,200 LOC Python stdlib, of which ~3,900 are tests (wire-level tests drive the real hook process and MCP server). Demo video in repo.
- **Capture:** main Claude calls a **local stdio MCP server** (`remember`, `recall`, `retire`, `forget`).
- **Store:** **inside the git dir** (`<git dir>/accord/memory.json`), or `.accord/memory.json` outside git; cap 100 decisions. So the memory is **not committed and not shared**, and linked worktrees have separate memories.
- **Retrieve:** up to four decisions per prompt/file by task cues, folder and paths; SessionStart gives only counts and ids, never summaries.
- **Enforce:** two warnings, deny from the third attempt; covers explicit holds and plain prohibitions in applicable CLAUDE.md files.
- **Staleness:** date, file presence/absence, locally provable git merge, human-confirmed milestone; **a moved anchor pauses the rule**; stale backticked paths in CLAUDE.md noted when git history shows the file was tracked.
- **Secrets:** screens prompts, tool inputs and tool results; when a turn touches sensitive material **capture is closed for that turn**; denies Edit/Write of credentials into CLAUDE.md and `.claude/*.md`.

### 2.6 Sync-Optimize/never-say-it-twice — https://github.com/Sync-Optimize/never-say-it-twice
- ~2,700 LOC Python. Agent-CLI (`nsit remember/learn/update/end/forget`), self-allow in PreToolUse for `nsit` alone or chained with read-only commands. `.claude/nsit/memory.json` source of truth, rendered to `MEMORY.md`, a CLAUDE.md block and `.claude/rules/nsit/*.md`. End conditions: `merged:`, `tag:`, `date:`, `gone:`, `contains:<file>:<text>`, `version:>=`, `cmd:<check>`. `remember` **refuses a near-duplicate or contradiction until Claude passes `--replaces R3` or `--replaces-line "..."`**. Stop safety net. `tests/consistency/run.py` plays each job in three wordings with real headless sessions (author reports 21/21).

### 2.7 djalfirevic/never-say-it-twice — https://github.com/djalfirevic/never-say-it-twice
- ~2,650 LOC Python. **MCP server** (`remember`, `retire`, `enforce`, `recall`, `check_instructions`); PreToolUse auto-approves only additive calls, weakening calls go through normal permissions. Store `.claude/never-say-it-twice/memory.json` + `archive.json`. Scoped memories not loaded at start. Guards parse the command line (sudo, env, `bash -c`, `$(...)`). First attempt stopped with a reminder, then deny. Secrets: refuse the write, ask Claude to describe where the secret lives.

### 2.8 teoad95/never-say-it-twice — https://github.com/teoad95/never-say-it-twice
- ~1,230 LOC, one Python file; MIT. **The only hook-time model call in the field:** `claude -p --model haiku --tools "" --max-turns 1 --no-session-persistence --strict-mcp-config --setting-sources "" --settings '{"disableAllHooks": true}'`, guarded by an env flag against recursion; README says about 2–4 s and about $0.001 per call; only when a prompt matches a cue or a failure is followed by a possible fix. UserPromptSubmit and PostToolUse timeouts are 60 s. `memory.json` + `RULES.md` + CLAUDE.md block rebuilt whole + `.claude/rules/never-say-it-twice/*.md`. Plugin **rewrites hand-written CLAUDE.md lines itself** (contradicted line, moved path). Two loud reminders, then deny.

### 2.9 carlosandrescortes/never-say-it-twice — https://github.com/carlosandrescortes/never-say-it-twice
- 708-line single Node file + 63 tests. **Pure regex capture in the hook (no agent involved, English only)**: extracts rule, why ("because/since" clause), who, scope, expiry from the prompt. `.claude/memory/*.md` per entry with frontmatter (kind, rule, why, who, when, source, applies-to, expires-when, status, forbids, works, refs, broken). Caps: 40 entries, 12 lessons, 200 chars. Explicit bans blocked on first attempt. `.env` never read. Never writes CLAUDE.md.

### 2.10 dimigeorgiou/never-say-it-twice — https://github.com/dimigeorgiou/never-say-it-twice
- ~2,750 LOC Python (one 1,737-line engine). **Deterministic regex extraction** plus `/memory-remember`. Store `.nsit/{decisions,rules,failures,context,meta}.json` with a `confidence` field; CLAUDE.md gets a pointer only. Seven slash commands. PreCompact hook used. Redacts emails and home paths too.

### 2.11 naxel/never-say-it-twice — https://github.com/naxel/never-say-it-twice
- ~4,000 LOC Python incl. fixtures. **Native-first:** rules are `.claude/rules/nsit-<slug>.md` with frontmatter (paths, why, source.who/kind/when/quote, updated, status, expires_when, ended, superseded_by, refs incl. `path#name`, `on: "Bash(git commit*)"`, `enforce: {match, threshold}`), written by Claude as proposed edits; "moment" rules in `.claude/nsit-moments/` (never auto-loaded, PreToolUse only); ended rules moved to `.claude/nsit-archive/`. Hooks only state facts and validate. Uses the **InstructionsLoaded** hook to log native loads. Notes from their probes: a backgrounded server that dies arrives as a *successful* PostToolUse.

### 2.12 bilgindemir/agent-recall — https://github.com/bilgindemir/agent-recall
- ~2,700 LOC Node. Five ADRs. Placement by checkability: stable global -> CLAUDE.md block; stable folder -> `.claude/rules/`; **anything with an end condition or checkable evidence -> `.claude/recall/{decisions,lessons}.md`, surfaced only after a hook has re-checked it**. Blocks after one reminded break; block mark kept on the rule itself as well as in state. Guard hooks **fail closed** (exit 2). Uses the **FileChanged** hook. ADR 0005: a stale memory's own recommended command is *held* in PreToolUse, because in about half their live runs Claude ran the obsolete command "to confirm".

### 2.13 oqsan-syan/claude-never-say-it-twice — https://github.com/oqsan-syan/claude-never-say-it-twice
- ~3,200 LOC Node. Agent-CLI (`nsit add/update/end/list`, `--origin said|failure|claude-md`, `--deny-path`, `--deny-command`, `--instead`, `--until`). `.claude/never-say-it-twice/rules.json`. **Imports existing CLAUDE.md lines into the store at SessionStart.** First break counted, later ones blocked; ending or loosening a checked rule asks the person.

### 2.14 sleptsov/never-say-it-twice — https://github.com/sleptsov/never-say-it-twice
- ~1,200 LOC Python; MIT. Ledger `.claude/nsit/ledger.json` regenerates `.claude/rules/` files. Two cue tiers: a broad list nudges, a narrow "strong" list arms the Stop block ("a Stop block costs a turn"). Hooks: SessionStart, UserPromptSubmit, PreToolUse, Stop only — **no failure hooks, so job 4 is not automated**.

### 2.15 SmolanskiPiotr/never-say-it-twice-starter (fork) — https://github.com/SmolanskiPiotr/never-say-it-twice-starter
- ~5,500 LOC Python, 11 feature branches, mypy --strict; README says work in progress. `.memory/*.toml` one file per kind (principles, decisions, conventions, gotchas, tooling, constraints) with `said_by` **and** `recorded_by`; vendored `tomli`. **Claude proposes, nothing is written until the person says yes.** Secrets in two tiers: known formats refuse the write; soft signals make Claude re-read the field. Check scripts need local trust kept **outside the repo** (`$XDG_STATE_HOME`). No `permissionDecision` on main yet. `docs/claude-code-facts.md` is a careful doc-plus-probe fact sheet.

### 2.16 akin-oz/still-true — https://github.com/akin-oz/still-true
- 628 LOC Python, early; rich docs (DESIGN, HOW-IT-COULD-LIE, SCENARIOS). `.still-true/rules/`, check kinds: script, path, absent, contains, tag, date. Hooks include **SubagentStart** (subagents get unscoped rules). Capture gate measured: 10/10 captured, 0/6 false captures with agent capture, so they dropped the separate model call.

### 2.17 giorgi-a-dev/never-say-it-twice — https://github.com/giorgi-a-dev/never-say-it-twice
- 730 LOC, **skills only, no hooks**: `remember` and `recheck` skills with `!`-command injection of facts (author, date) and a check script. `.project-memory/rules/<id>.yaml` (id, instruction, reason, scope, author, created, status, expiration {type: branch_merged, ...}). Ids name the topic, not the answer (`package-manager`, not `use-pnpm`), which makes replacement natural. No enforcement, no failure learning.

### 2.18 thebrankoo/nsit — https://github.com/thebrankoo/nsit (branch `prototype/hook-probes`)
- No plugin code on main; three ADRs and a measured prototype. Design: one file per lesson in `.claude/nsit/lessons/`; fix CLAUDE.md lines in place, never append; just-in-time injection plus a "gate" that refuses the first in-scope edit.

## 3. Job coverage (from READMEs and code; not run by us)

| Entry | 1 Remember+why | 2 Expire/stale | 3 Scope | 4 Learn from failure | 5 Clean | 6 Block |
|---|---|---|---|---|---|---|
| say-once | yes | yes | yes | yes | yes | yes (2 strikes) |
| marjan89 gate | yes | yes | yes | yes (Stop asks) | yes | yes (soft then hard) |
| nikashio | yes | yes (dep anchors) | yes | yes | yes (lint, refuse dupes) | yes (watch/block) |
| mostafasayed | yes | yes | yes | yes | yes | yes |
| Accord | yes | yes | yes | yes | partly (replace record; Claude edits CLAUDE.md) | yes (3rd attempt) |
| Sync-Optimize | yes | yes | yes | yes | yes | yes |
| djalfirevic | yes | yes | yes | yes | yes | yes (2nd attempt) |
| teoad95 | yes (Haiku) | yes | yes | yes (Haiku) | yes | yes (3rd attempt) |
| carlosandrescortes | yes (regex) | yes | yes | yes | partly | yes |
| dimigeorgiou | partly (regex) | partly | yes | yes | partly (pointer only) | yes |
| naxel | yes | yes | yes | yes | partly | yes (threshold) |
| agent-recall | yes | yes | yes | yes | yes | yes (2nd attempt) |
| oqsan-syan | yes | yes | yes | partly | yes | yes |
| sleptsov | yes | partly | yes | no | partly | yes |
| SmolanskiPiotr | in progress | in progress | in progress | in progress | in progress | no (main) |
| still-true | yes | partly | yes | no | partly | partly |
| giorgi-a-dev | yes | yes (skill) | partly | no | partly | no |
| thebrankoo | design only | – | – | – | – | – |

## 4. What the field has in common (so it will not differentiate us)

1. Agent-CLI capture with a regex nudge and a once-only Stop block as backstop.
2. Project-local, committed, human-readable store with why/who/when/quote/scope/until/status.
3. Typed end conditions; branch-merged via local git; squash merges are the known hole (only mostafasayed claims to handle them).
4. Just-in-time scoped injection, once per session; SessionStart limited to global rules or a count.
5. Failure -> success pairing for lessons; only the command head and failure class are kept, never output.
6. Warn N times then `permissionDecision: deny`. Thresholds vary: block at 1st (explicit bans), 2nd or 3rd attempt.
7. Regex secret scrubber plus literal values read from `.env*`.

## 5. Outliers worth knowing

- **Measured evidence instead of belief:** thebrankoo's probes (Claude Code 2.1.319, small n) report that (a) regex cue detection fell to **56–78% recall on unseen phrasings** while a Haiku judge scored 100/100 on held-out sets; (b) **PreToolUse `additionalContext` reaches the model only after the tool has run**, so a reminder there costs a correcting edit, whereas a deny or context on the preceding Read arrives in time; (c) Claude complied with 8 of 8 denies without giving up; (d) hooks fire inside subagents with `agent_id`, and a subagent has not seen what the main agent was shown; (e) a false-positive Stop send-back made Claude's final message talk about the plugin; (f) a full `claude -p` call takes about 5.5 s wall-clock. All **[read at source; unverified by us]**.
- **Contrary evidence on capture:** still-true measured 10/10 capture and 0/6 false captures using only the main agent, and dropped the model call. The two measurements differ in what they test (hook-side detection of a cue vs the agent deciding with a standing instruction).
- **Environment facts others found** ([read at source; unverified by us]): still-true reports writing `.claude/rules/` was **denied in `acceptEdits`** for Write and Bash in a headless probe; SmolanskiPiotr reports Bash safety refuses a heredoc containing an inline brace-with-quote, headless runs need the `Skill` tool allowed, hook context is capped at 10,000 characters, and `CLAUDE_PLUGIN_ROOT`/`CLAUDE_PLUGIN_DATA` are not in the Bash-tool environment; nikashio found parallel hooks clobbering a shared session file; naxel found a dying background server arrives as a successful PostToolUse.
- **Engineering depth:** marjan89 (Rust, tree-sitter shell parsing, gitleaks rules, fail-closed, recorded replay corpus); say-once (red-team secret suites, store watcher, tamper refusal); nikashio (146-case offline eval with holdout, token budget tracked, dependency-version anchors).
- **All four extensions:** only mostafasayed claims all four, including with/without replay in throwaway worktrees.
- **Different storage bets:** Accord keeps memory inside `.git/` (invisible to anything reading the working tree); naxel and agent-recall lean on native `.claude/rules/` loading; giorgi is skills-only.

## 6. What nobody (found) is doing

- **Semantic judgement by a model for anything except teoad95's capture.** Duplicate, contradiction and "is this rule stale" checks are word/token overlap everywhere; several READMEs admit paraphrases slip through.
- **Staleness against code meaning.** Anchors are path existence, a word in a file, or a dependency major version. No entry re-reads the code to test whether a rule's claim still holds (giorgi's `recheck` skill delegates it to Claude on request only).
- **Replay as an automatic keep/drop gate.** mostafasayed's replay is manual and single-run.
- **Check-backed rules as real tests or lint config.** "Checks" are forbidden-substring or regex matches; nobody generates a test or linter rule (SmolanskiPiotr plans trusted check scripts).
- **Optimising what the judge reads.** No entry mentions shaping the kept artefact for a model that checks "why, where it came from, where it applies"; several store source as a session id or quote but few render provenance in the instruction file itself (mostafasayed and naxel do).
- **Non-English capture, non-Bash failures** (failed Edit, failed MCP call, test failure inside a passing command) are essentially unaddressed.
- **Subagents:** only still-true (SubagentStart) and thebrankoo's notes consider them.

## Ideas worth borrowing

- Refuse the first in-scope write once, with the rule as the deny reason, because PreToolUse context arrives after the tool runs — thebrankoo ADR 0003, say-once — jobs 3, 6 — S — risk: one wasted tool call per scope; verify the timing claim ourselves first.
- Inject scoped rules on Read/Grep (PostToolUse) rather than on Edit — thebrankoo findings — job 3 — S — risk: Read-before-Edit is not guaranteed.
- `remember` refuses near-duplicates/contradictions until the caller names what it replaces (`--replaces <id>` / `--replaces-line`) — Sync-Optimize, nikashio, oqsan-syan — job 5 — S — risk: word-overlap matching misses paraphrases.
- Topic-named ids (`package-manager`, not `use-pnpm`) so a changed decision overwrites the same record — giorgi-a-dev — job 5 — S — low risk.
- Self-allow the plugin's own CLI in PreToolUse for the exact command shape only, never chained — mostafasayed, Sync-Optimize, still-true — job 1 — S — risk: an over-broad allow is a security hole.
- Keep strike counters and usage counts out of the committed file — nikashio — jobs 5, 6 — S — but keep a visible block mark on the rule too, since local state may be absent in a scoring session (agent-recall ADR 0004).
- Hold a stale memory's own recommended command until revalidated — agent-recall ADR 0005 — job 2 — M — risk: false holds.
- Close capture for a turn that touched secret material, and deny writes of credentials into CLAUDE.md/.claude — Accord, nikashio — secrets — M — risk: lost captures.
- Refuse (not redact) writes holding known key formats; redact only incidental ones — SmolanskiPiotr, agent-recall ADR 0003 — secrets — S.
- Read `.env*` values into memory purely as a deny-list for what gets stored — most entries — secrets — S — risk: must skip trivial values (true, numbers, localhost).
- Offline eval with generated fake secrets as a kill switch and an injected-token counter — nikashio — secrets, all jobs — M.
- Headless consistency runs, each job in three wordings, mirroring "three tries each" — Sync-Optimize — all jobs — M — costs own usage.
- A silent way out for a Stop send-back (`skip`), and arm Stop only on strong cues — thebrankoo, sleptsov — job 1 — S — avoids the plugin leaking into the final answer.
- Key "already shown" by `agent_id` as well as session; give subagents unscoped rules at SubagentStart — thebrankoo, still-true — job 3 — S.
- Append-only per-session state to survive parallel hooks — nikashio — robustness — S.
- Dependency-version and symbol-in-file anchors; git rename tracing to update a moved path — nikashio, teoad95 — job 2 — M.
- Provenance rendered inline in the instruction text ("Why / From / Applies / Ends / Enforced") — mostafasayed — job 1 and the judge read — S — risk: longer CLAUDE.md lines vs job 5.
- Repeat-failure across two sessions becomes an instruction; unused scoped rules offered for retirement; forbid-text `check` plus a `verify` command; with/without replay in a throwaway worktree — mostafasayed — extensions — S/S/M/L.
- Detached cheap-model judge keyed by `prompt_id`, read at Stop — thebrankoo (proposed, not built) — job 1 — M — risk: model calls on the organizers' account, process start latency, must be disclosed.

## Could not verify

- None of the entries was run; job coverage and all test/live-run numbers are the authors' claims.
- Third-party probe results (PreToolUse context timing, `.claude/rules/` write denial in acceptEdits, 10,000-character cap, heredoc refusal, regex recall figures) were read in their docs only and need our own test on Claude Code 2.1.337.
- Licences: only a root or `solution/` LICENSE file's presence was checked (marjan89, mostafasayed, sleptsov, teoad95 have one); `gh` licence metadata was empty for the others.
- SmolanskiPiotr's 11 feature branches and giorgi-a-dev's two extra branches were not read; only default branches (plus thebrankoo's prototype branch).
- say-once, gate and nikashio were read at README/schema/entry-point level, not line by line (8–11k lines each).
- Entries in private repos or under unrelated names cannot be found; the real field is larger than 18.
