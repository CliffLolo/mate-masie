# H. How the entry is probably run and read: evidence from Proxify's kit and from `claude plugin eval`

Read and tested on Sat 5 Dec 2026, Claude Code 2.1.337, macOS. Tags: `[tested]` I ran it; `[read at source]` I opened the primary file (path and line given; kit paths are relative to `https://github.com/proxify-dev/agentic-kit/blob/main/`, clone at commit `164bae1`, 18 Nov 2026); `[docs only]` stated in the official docs, not run; `[unverified]`. "Inference" is always marked as mine. This file goes deeper than `B-proxify-guides.md` and does not repeat it.

The scoring code, the scenarios and the reading model's prompt are not public. Nothing below is a fact about the hackathon scorer unless it is in section 3 under CERTAIN.

---

## 0. The five findings that change the design

1. **`claude plugin eval` cannot be the whole harness.** A run of it loads no project `CLAUDE.md`, no `.claude/` settings and no rules (it sets `CLAUDE_CODE_DISABLE_CLAUDE_MDS=1`), gives every run a new temporary home, project folder and plugin data folder, sends one prompt, and has no person and no `AskUserQuestion`. [tested] The starter README says the opposite about the final round: the project's own `CLAUDE.md` and settings are loaded. A memory scenario needs at least two sessions that share a project folder. So the scorer is most likely a custom runner that starts Claude several times in one project folder. (Inference.)
2. **Its default is three runs per case.** `--runs <n>  Override per-case runs (default: case.runs ?? 3)`. [tested: `claude plugin eval --help`] "Three tries each" is the same number, and Proxify's own command line uses `--runs 3`. The organizers think in this tool's terms even if they do not use it for the memory scenarios.
3. **Under `--plugin-dir`, `CLAUDE_PLUGIN_DATA` is one folder for the whole machine, not one per project:** `~/.claude/plugins/data/<plugin-name>-inline`. [tested] It survives between sessions, and it is shared by every project and every try on that machine unless the organizers reset the home folder. A reading model that is pointed at the project folder never sees it.
4. **In a plain headless session (`claude -p`, default permission mode) the model's own `Write` and `Edit` are refused and `AskUserQuestion` does not exist.** [tested] Hooks still run and can write files themselves. If the scorer is headless, a plugin that depends on the model editing `CLAUDE.md`, or on a question to the person, does nothing unless the organizers pass an accepting permission mode. A hook process that writes the file works in every mode.
5. **Proxify's reader only opens markdown that Claude Code or a named memory folder holds**, quotes one sentence per part, and its code refuses a quote from any line its secret pattern matches. That pattern matches ordinary `name: value` text when the name contains `key`, `token`, `pass`, `auth`, `secret` or `cookie`, so a field called `author:` on a line hides that line from the reader. [read at source; pattern behaviour tested]

---

## 1. `proxify-dev/agentic-kit`, read at source

Licence MIT (`LICENSE`); `plugins/observer` holds parts derived from claude-mem under Apache-2.0 (`plugins/observer/NOTICE`, `LICENSE.claude-mem`). We learn from it and copy no code. Plugins: `ak`, `agentic-engineering`, `insights`, `modes`, `observer`, `tracer`, `web`; plus `gateway` and `shim` modules (`modules.json`). [read at source]

### 1a. `insights`: the model reader, exactly

File: `plugins/insights/scripts/setup-snapshot/experiments/2026-11-11-setup-read/setup_read.py`. The prompt is the constant `READER` (lines 105-177) plus `LINES` (lines 216-247). [read at source]

**What it is for.** "Review this project's agent setup the way a senior engineer reviews a colleague's: what the agent knows when a session starts here, how that knowledge is organised, and whether it would hold as the work grows." (107-108)

**The three parts and their grades** (`JUDGED = ("shown", "partly", "not shown", "can't tell")`, line 103):

- `rules` (118-124): "shown: the always-loaded files hold facts the agent can't work out from the code, each short and with its reason; instructions for one area sit in that area (an `AGENTS.md` in a subfolder; extra: a `.claude/rules/` file with `paths:`), not in one file for everything; deeper detail sits behind pointers that say when to open it, or in skills that load when the task matches." / "partly: one decent file with no layering, or layers that are a dump of docs." / "not shown: generic or generated text nobody shaped, or nothing."
- `corrections` (125-129): "shown: lines that are plainly corrections made to last (a specific mistake named, with the fix or the reason), and the file's history shows lines added and removed over weeks, not written in one go." / "partly: such lines exist, but the file only grows or all of it arrived at once." / "not shown: no such line."
- `memory` (130-134): "shown: notes with a shape someone designed (an index, notes by topic or type, links between them), kept current, pruned or merged." / "partly: notes exist, but as a log that only grows, or as files nothing links." / "not shown: only Claude Code's built-in memory left as it writes it, or nothing."

**The quote rule** (139-143): "`quote`: `path`, `line` ... and `text`: the whole sentence, word for word, that best shows it, at most 300 characters. ... Required for shown and partly. Code looks the quote up in the file: a quote it can't find does not count. Never pick a line that holds a key, a token or a password, and never copy one into anything you write: code drops such a quote."

**General rules** (156-157): "Judge the content, not that a file exists. A long file is not a deep one. Text an agent generated and nobody shaped is not the person's design."

**Per block of an always-loaded file** (`LINES`, 225-238), the fields:

- "`kind`: `describes` ... `points` ... `steers` (tells it how to work in some situation) · `guards` (forbids or limits an action) · `verifies` ... `preference` ... `structure`"
- "`known`: `yes` when the agent would get this anyway, from the repo or by default, with no line telling it; else `no`."
- "`situation`: the situation the agent can recognise in this project in which the block applies (a kind of task, a file or folder, a command, an event), in a few words; `null` when it applies always or never says. "When needed", "when possible" and a topic label ("Architecture & Routing:") are no situation: the task itself ("adding a route") is."
- "`action`: what the block makes the agent do there that it would not do by default; `null` when none."
- "`checkable`: `yes` when someone reading the transcript or the diff could tell whether it was followed."
- "`reason`: `yes` when the block says why, in a way that helps decide a case it does not name (a consequence in this project: what breaks, who is hurt, what happened); `no` when it has none or only one that fits any project ("to keep things clean")."
- "`earned`: `yes` when the block exists because something went wrong (`hist` shows it added after the file's first commit, or it names the specific mistake it prevents); `no` when it reads as written before any agent ran and `hist` agrees; else `can't tell`."
- The model line (242-244): "`rewrite`: that block written as it should be (a situation the agent can recognise, the action, how to tell it was done, the reason), using only facts in these files or in code's findings: invent no command and no path."
- The cost framing (219-220): "each line costs the agent attention in every such session, and earns its place only when it changes what the agent does."

How these map on the hackathon's sentence "checks that it says why, where it came from, and where it applies" (inference): why = `reason`; where it applies = `situation`; where it came from = `earned` ("names the specific mistake it prevents") plus the provenance fields of section 1b. The wording "where it came from" itself does not appear in the kit. [tested: grep]

**What the code decides before and after the model** (all `setup_read.py`, [read at source]):

- Thresholds, each marked in the file as "a guess until hand-checked" (line 48): `MEMORY_NOTES_MIN = 5` (51), `CORRECTION_WEEKS_MIN = 3` (50), `RULES_GROW_WORDS = 1000` and `RULES_GROW_CHANGES = 3` "commits to it, none of which made it shorter" (79-80), `RESTATES_MIN_LINES = 1` (81), `QUOTE_MIN_CHARS = 20` (66), `LINES_CAP = 40` blocks per project (85), `LINES_ALWAYS = 6` always-loaded files and `LINES_SCOPED = 2` scoped files in the brief (83-84).
- A part counts only when three things hold for the same project: structure counted by code, `judged == "shown"`, and the quote found in the file (docstring, 12-14).
- Blocks never sent to the model (`LINES_NOTE`, 249-250): "headings that only label, lines that restate what the repo's own files say, a line that is only a pointer to a file that is not there. A block with a secret on its line is left out too."
- A rewrite that names a command or path found in neither the file nor the repo is dropped (docstring of `check_lines`, 417-421).
- Memory shapes named by code (`memory_own_bar`, 912-914): "an index and notes", "an index, with sub-folders or typed notes", "notes that link each other, with no index", "a log with no index and no links", "a single file". A store passes with a shape, at least 5 notes, and (when counted) reads in at least 3 sessions (906).
- Claude Code's own memory folder counts only "when it is tended": an index reaching at least half its notes, 90% of index links resolving, at most 200 lines or 25 KB, notes changed in 3 different weeks, one changed in the last 30 days (`builtin_bar`, 813-839; constants 57-63). The prompt text (801-804): "shown when its notes are kept current, pruned or merged, and the index says when to open each; not shown when it is notes Claude Code wrote and nobody tended (stale status, duplicates, a pile)."

**Which files and folders it reads** (`setup_map.py`, same folder; [read at source]):

- Instruction files: `CLAUDE.md`, `CLAUDE.local.md`, `AGENTS.md` at the project root ("always"), the same names in subfolders ("scoped", with the folder), `.claude/rules/**/*.md` and `.mdc` ("scoped" when frontmatter has `paths:`, else "always"), what they `@import` (four hops, line 41), and docs behind pointers, followed three layers deep (`FOLLOW_DEPTH = 3`, line 40). (`instruction_seeds`, 542-569; `rules_seeds`, 527-539.) Only `.md`, `.txt`, `.mdc` count as docs (line 38).
- Memory stores: a folder whose name matches the scan's memory-name pattern, a file called `MEMORY.md`, an Obsidian vault, or a folder an instruction file names (`2026-11-02-evidence/memory_shape.py`, lines 4-5). The name pattern (`2026-10-27-anatomy/inventory.py`, line 549) accepts, in words: `memory` or `memories` with an optional leading dot; `agent-memory` / `agents_memories` and the like with an optional leading dot; and any name that has `memory` or `memories` as a whole part separated by `-`, `_` or `.` (so `project-memory`, `memory-bank`). A folder named `.claude` is handled separately and inside it only a child whose own name matches is a memory candidate (`inventory.py` 701-707, 1415-1416). Notes are `.md` or `.markdown` only (`memory_shape.py`, `_NOTE_EXT`).
- A store "is memory" by shape (`memory_shape.py`, 7-12): an index file at the top that links at least 2 other notes with markdown links or wikilinks, or at least 3 notes of which at least 2 link another. "A lone MEMORY.md file is judged by the first rule only". "A skill's folder ... is never a store".
- Also: skills (`SKILL.md`), agents, commands, and Claude Code's own `~/.claude/projects/<slug>/memory`.
- Not read by the reader: hooks' data, settings values, SQLite or JSON stores, a plugin's data folder. Hooks are counted elsewhere in the tool (by git authorship and whether they block), not read for content. [read at source: no code path in `setup_map.build`, 923-1068, lists such files]

Consequence (inference): if the hackathon's reading model is briefed like this one, a kept item is visible only as a markdown sentence in a `CLAUDE.md` chain, a `.claude/rules` file, or a memory folder with a recognisable name, an index and links. A database row, a JSON line, or a file in `~/.claude/plugins/data` is invisible to it.

**The reader's secret pattern** (`inventory.py`, 145-210; used through `setup_map.has_secret`, 104-107). Families, in words: Slack-style token prefix; the common LLM-vendor key prefix with 16 or more characters and a digit; GitHub token prefixes; a Google API key prefix; a three-part web token; the word "Bearer" followed by 8 or more token characters; AWS access key id shapes; a PEM private-key header; credentials inside a URL; an `authorization` header value; any run of 32 or more base64/hex characters with letters and digits that is not a UUID or a path; a command-line flag whose name contains token/secret/pass/key/auth/cookie with its value; and **any `name=value` or `name: value` where the name contains token, secret, pass, key, auth, cookie or xox**. [read at source]

The last family is broad. Tested with harmless strings against a copy of that one pattern: a line with a field named `author:`, `key:`, `passes:`, `tokens:` or `bypass:` followed by a value matches; `who:`, `why:`, `said-by:`, `Source:` do not. [tested: `python3 -I`, 13 strings] In their tool a matching line "is never sent to a reader and never quoted" (`setup_read.py` 396-397). So field names in kept items must avoid those six substrings.

**The big YAML files the earlier agent skipped** (`plugins/insights/scripts/v15/substrate/`). These are the "practices" Proxify grades people on, each with a ladder L1-L4. They read like the hackathon brief. [read at source]

- `context.yaml`, scope note (line 13): "Every level is checked the same way: a fresh session that never saw the conversation shows what reached it."
- `write-down-what-it-cannot-know` (348-419), L3 (366-367): "After the second time, the fact or correction is one line in a file every new session loads, the file stays short enough that they can say why each line is there, and an ignored rule sends them looking for the cause, not for louder wording." L4 (368-369): "They built their own tooling that turns repeated corrections into proposed rules and flags oversize, duplicate or dead ones with nobody asking, keep tuning it as their projects change, and re-running an old failure in a fresh session checks that each rule still holds." What you do (355-357): "... settle rules that clash, and remove a rule once its cause is fixed, so the always-loaded part stays short." Ruling (403): "It does count, if the way it writes CLAUDE.mds is supervised and doesn't just grow into context rot / pollution." Technique (375): "one line, the reason, no README text."
- `put-rules-where-they-apply` (420-491), L4 (440-441): "They built their own delivery that puts the right rule or doc in front of the agent the moment a matching file, command or task comes up, with no pointer to maintain, keep tuning it as the work changes, and a test shows it fires when it should and stays quiet otherwise." Technique (456): "A hook that adds a rule or doc when a matching file or command comes up."
- `notes-the-next-chat-reads` (492-553), what you do (500-502): "They keep decisions, dead ends, progress and the plan in files outside the session, in a shape they chose: an overview plus a few files, a plan file per feature, a dated decisions log. The agent updates them in small edits as it goes, and a fresh session reads them before they type. Settled or wrong notes are merged or retired so the store stays usable." L4 (512-513): "They built their own tooling that writes, prunes and loads the notes without them and blocks work from landing until the record is written ... and a check shows the notes stay right instead of drifting." Laptop evidence (529): "Memory is matched by folder or file name, so a notes file with another name scores zero."
- `notes-pile-up` (148-180), fix (175-176): "merge overlapping notes, delete what is settled or wrong, and keep a short overview on top (an index the agent reads first that says which file to read for what) ... Merge with small edits; rewriting the whole store into one summary loses the detail."
- `harness.yaml`, `rule-in-words-ignored` (52-67): "the engineer finds out after, then adds the rule again in louder words." `enforce-fixed-rules-in-code` L4 (246-247): "They wrote their own checks that block or fix the action the moment it happens, with nobody stepping in, keep a record of what each one stopped, keep tuning them as their rules and projects change, and a test shows each one still blocks." Ruling (276-278): hooks are for "a cheap rule that must hold every time", "a hard gate on what can't be undone", "the right context at the right moment"; "not for 'blocking on something cheap to redo, like a failing test'".
- `verification.yaml`, `turn-misses-into-checks` L4 (416-417): "They built their own step that turns each defect found after 'done' into a check that runs on every change without them ... and their record shows that kind of defect has stopped coming back." `retest-agent-setup` technique (463): "Cases in evals/<case>/case.yaml run with claude plugin eval".

Inference: the six jobs are the L4 rows of these practices almost word for word (job 1 = notes the next chat reads; job 2 and 5 = remove a rule once its cause is fixed, flag duplicate or dead ones; job 3 = fires when it should and stays quiet otherwise; job 4 = turn misses into checks; job 6 = checks that block with a record of what each stopped), and three of the four extensions are in the same rows (re-run an old failure; a check behind a rule; flag dead rules). The hackathon overview promises "Credly badges based on your demonstrated proficiency" and "personalized feedback on how you work with coding agents" (docs/challenge-page.md), which is what this tool produces for a person's repo. So this rubric is likely applied twice: to what the plugin keeps, and to how the entrant built it (work log, own CLAUDE.md, own evals).

### 1b. `observer`: Proxify's own memory plugin, full design

[all read at source under `plugins/observer/`]

**Hooks** (`hooks/hooks.json`): every hook is `uv run --quiet --no-project --python ">=3.10" "${CLAUDE_PLUGIN_ROOT}/hooks/<script>.py"`.

| Event | Script | What it does |
|---|---|---|
| SessionStart (`startup\|resume\|clear\|compact`) | `session-start.py` | Injects one line (`prompts/session-start.observer.md`: "[observer] before deriving, from the shell: `observer search <topic>` → `observer timeline <id>` → `observer get <id>…`; cite what you use as memdb:<id>."). The digest of new rows is shown to the person only. |
| UserPromptSubmit | `session-register.py`, `prompt-flag.py` | Registers the session. Flags a correction with one loose regex on the start of the prompt (`prompt-flag.py` 35-37: no / that's wrong / not what I said / I said / wrong / you misread) and appends up to 160 characters of the prompt to a per-session flags file. "an instruction to the agent to save a correction is a hope; a regex is a fact." (16-17) |
| PreToolUse (`Read`) | `file-context.py` | One line when past rows touched the file: "N past observations on this file: observer search --files <path>". Never blocks. Not in a subagent. "It used to put up to ten observer rows beside every Read. Measured over 623 firings, the agent used one of them once: rows nobody asked for are context rot." (5-6) |
| PostToolUse (all tools) | `capture-event.py` | Appends tool name, files touched, and for Bash/Grep/Glob the first 300 characters of the command or pattern. "Deliberately does NOT store tool outputs — those can be huge and may carry secrets" (5-6) |
| SessionEnd | `session-end.py` | If the session did real work, starts `scripts/summarize-session.py` detached; that runs `claude -p ... --bare --strict-mcp-config --agents ... --agent observer --tools "" --output-format json` on Haiku (`README.md` 83-84; `agents/observer.md` `model: haiku`). "Stop fires every turn" is why it uses SessionEnd (4). |

No Stop, PreCompact, or PostToolUseFailure hook. No hook on Write, Edit or Bash before the call. No blocking anywhere.

**Storage.** One SQLite file for the whole machine, `~/.ak/db/brain.db`, rows labelled by project (`README.md` 68-71). Not in the project, not in `CLAUDE_PLUGIN_DATA`. Per-session scratch and flags under `~/.ak/cache/sessions/`.

**Row schema** (`hooks/store_common.py` 155-171 plus `OUR_COLUMNS` 66-77): `id`, `memory_session_id`, `project`, `type`, `title`, `subtitle`, `facts`, `narrative`, `concepts`, `files_read`, `files_modified`, `prompt_number`, `created_at`, `created_at_epoch`, and their own additions `verdict`, `anchors`, `supersedes`, `until` ("YYYY-MM-DD the claim stops being true"), `folds`, `folded_into`, `forgotten_at`, `forget_reason`. Types (`hooks/memory_schema.py` 14-24): bugfix, feature, refactor, change, discovery, decision ("a fork was taken, and the reason"), security_alert, security_note, correction ("the person overrode the agent — the rule, in their own words"). Verdicts (26): worked, dead-end, superseded, neutral, violated. There is no "who said it" field; provenance is the session uuid and prompt number (`README.md` 185-190: unknown is "`''` — unknown, never guessed").

**Expiry** (`agents/observer.md` 40-47; `scripts/summarize-session.py` 547-550): `until` is a date "only when the session SAID when the claim ends"; relative days resolve against TODAY, which the script passes as the local day of the session's last message (`session_today`, 471-488). "Recall hides the row after that day, so a date you guessed loses a fact for good." There is no condition-based end ("until the redesign is merged") — only dates. [read at source]

**Staleness.** `supersedes` (a later row names the row it overturns) and `until`. Recall hides forgotten, folded, superseded and expired rows (`README.md` 165-166; `src/observer/curate.py` 92-103). **Anchors do not detect staleness.** They are "literal strings a future tool call would contain ... matched by substring, so precision beats coverage" (`agents/observer.md` 49-53), used to pick prior rows to show the summarizer (`summarize-session.py` 355-361) and for `observer patterns` ("anchors seen in ≥3 rows across ≥2 sessions", `README.md` 172). No hook checks whether an anchored path still exists, and no hook resurfaces a row on a Bash or Edit call; only the Read hook does, by file path. [read at source; grep of `hooks/*.py` for `anchors` finds only the issues trial] So "notice when an instruction has gone stale because the code moved" is not solved in Proxify's own plugin.

**Corrections and dead ends** (`agents/observer.md` 26-38, 68-88): every replaced route gives two rows, the winner and the dead end; a correction is its own row, verdict `violated`, title "the rule, imperative, in the person's terms", facts "what was done, what the person said, what the agent did instead", anchors "the literal path, file, tool or command the action touched", `supersedes` what it overturns.

**Injection.** Rows are never put into context: "Its rows are raw and unverified, so they are never injected into a model's context: an agent searches them" (`README.md` 107-109). Promotion into project notes is a different, unpublished plugin: "`ak memory harvest` (the vault plugin) turns what keeps recurring into proposed project notes" and "a cluster no note stands for becomes a trial rule" (`src/observer/cli.py` 397). That plugin's project notes live in `.agents/memory/` with subfolders such as `issues/`, `decisions/`, `research/` and a root note `MEMORY.md` (`README.md` 212; `plugins/agentic-engineering/tests/test_on_edit.py` 56; `plugins/ak/tests/test_brand_seam.py` 228; `hooks/session-register.py` 27). Its code is not in the public repo. [read at source for the mentions; the plugin itself unverified]

**Redactor** (`scripts/summarize-session.py` 91-126; tests `tests/test_redact.py`). Families, in words: PEM private-key blocks; AWS access key id; GitHub token prefixes; the LLM-vendor key prefix; Stripe-style live/test key prefixes; Google API key; Slack token prefixes; three-part web tokens; the AWS secret key variable with a 40-character value; an `Authorization: Bearer` header value; any name ending in password, passwd, secret, api key, access key, token or `_pwd` written as `k=v`, `k: v` or JSON, when the value has 6 or more characters and at least one letter (so a plain number is kept); and a bare "Bearer" followed by 16 or more characters containing a digit. It masks in place; it does not drop the row. It is shape-based only: it does not compare against the project's `.env` values. The prompt also tells the model to redact (551).

**Language and dependencies.** Python 3.10 or later, launched through `uv`; hooks are standard-library only ("Dependency-free and fail-silent", `prompt-flag.py` 20); the CLI needs `rich-click`, and search needs `zvec` and `fastembed` (`pyproject.toml`). `plugin.json`: `"needs": {"bins": ["uv"]}`. The kit warns elsewhere: "Never rely on the `python3` on PATH: on macOS it is 3.9" (B, section 3.2). Hint for the scoring machine (inference): Proxify's machines have `uv`, `git`, `tmux`, Node 22 and Python. A fresh checkout on "our account" need not have `uv` on the PATH a hook sees; on this machine `uv` is absent while `jq`, `python3`, `node` and `git` are present. [tested for this machine only]

**Headless sessions.** `hooks/session_origin.py` 27-35: `HUMAN_ENTRYPOINTS = frozenset({"cli", "claude-desktop", "sdk-ts"})`; anything else that is set counts as a program, unless `AK_CAPTURE=1` or `EVAL_AK_CAPTURE=1`. "EVAL_AK_CAPTURE=1 is the same switch under the only name `claude plugin eval` passes to a case." (15) A program's session gets "the short lines that teach the tools, nothing more — no digest, no project block, no hints about past work, and no file written or moved" (11-13). `README.md` 148-153: "Only people's sessions are recorded." Their own memory plugin therefore records nothing in a `claude -p` or eval run. **Ours must not copy this gate.**

**Tests.** 25 pytest files (`tests/`), among them `test_automated_sessions.py` (the entrypoint table), `test_redact.py`, `test_prompt_flag.py`, `test_prompt_today.py` (relative dates), `test_curate.py` (fold / forget / supersedes), `test_file_context.py`. No eval cases ship; the summarizer has none in the public repo.

### 1c. `agentic-engineering` and the rest: escalation, hygiene, secrets

Section 3.2-3.3 of B quotes these. Exact locations, for citation: [read at source]

- `skills/harness-engineering/SKILL.md` 36: "On the second miss, move to the next stronger mechanism: text in the right place, then a note injected before the tool call, then a check, then a design where the mistake cannot be made. ... Done when the next miss is caught by code, not by a person."
- `skills/harness-engineering/references/checks.md` 19: "Move up one level on the second mistake of the same kind; the first mistake gets at most level 0."
- `skills/harness-engineering/references/hooks.md` 90-94: "Introduce a blocking hook in steps" ... "2. Watch it fire in real transcripts; count the calls it would have refused. ..." "3. Then deny, with the command to type instead."
- `hooks/after_edit.py` 34: `MAX_LINES = 200`; finding text (143): "{n} lines, over 200: every session in this folder reads each one".
- `prompts/before-edit.instruction-files.md` 10: "Each line: an instruction and its reason, one fact in one place, under 200 lines."
- `prompts/session-start.where-instructions-go.md` 13: "... when your change makes a line there wrong, propose fixing that line in the same turn using AskUserQuestion. A subfolder's rule goes in a CLAUDE.md there, loaded only there. Why the project is built this way: its README. What happened goes to memory." Its `why:` (6-7): "contradiction: 1.00 with the rule at every start, 0.22 without" and "a passive rewording scored 0/3 against 3/3". Its `evals:` list names their own cases: `contradiction`, `routing`, `claude-md-is-a-prompt`, `plugin-owns-the-rule`, `where-it-lands`, `harness-skill-fires`, `readme-holds-the-why`.
- Secrets in this plugin: only `skills/sandboxing/references/mounts.md` 59: "Transcripts hold everything said in every session, secrets included." The hook template (`skills/harness-engineering/assets/hook.py` 60-62) carries the same entrypoint gate as observer.
- `tracer` hides program sessions from search by default and has the same gate (`plugins/tracer/hooks/session_origin.py`).

One thing to note for our design (inference): Proxify's own "fix the wrong line" mechanism relies on `AskUserQuestion`, a tool that is absent in `claude -p` and in `claude plugin eval` (section 2). In their kit this is fine because program sessions get no blocks at all. It tells us they think of "propose, then the person accepts" as an interactive act.

### 1d. Eval suites in the kit

**None are public.** `git ls-files | grep -i -E 'evals/|case\.yaml|grader|scaffold'` finds only the evals *skill* and its references. `plugins/agentic-engineering/.gitignore` ignores `evals/results/`; the cases themselves are simply not committed. `plugins/tracer/tests/test_eval_story.py` 17-18: `pytest.skip("the eval data stays on the owner's machine", ...)`. `plugins/EVALS.md`, referenced four times, is absent. No CI workflow runs evals: the only workflow is `.github/workflows/release.yml` (tags a release when a plugin version changes). [tested / read at source]

What the public files say about their layout and rules: [read at source]

- `plugins/agentic-engineering/README.md` 212-217: "`evals/<case>/` holds `prompt.md` (the request and its settings), `scaffold.sh` (the repo the agent works in) and `graders/` (one check per file; the score is the share that pass). Every case is born from a session that went wrong and keeps its story: the session, the person's words, what it guards (`plugins/EVALS.md`). It runs red on the release before the change that makes it pass."
- The command (219-220): `claude plugin eval plugins/agentic-engineering --scaffold --allow-tools Write Edit --model sonnet --runs 3 --trust-plugin --no-publish`.
- 222-223: "Each case sets `EVAL_AK_CAPTURE=1`. An eval runs as `claude -p`, a program's session, which gets no block without it, and `claude plugin eval` passes only `EVAL_*` variables to a case."
- 224-225: "Eval runs set `CLAUDE_CODE_DISABLE_CLAUDE_MDS=1`, so each case copies its scaffold's CLAUDE.md into `append_system_prompt`. Keep the two in sync."
- 228-230: "Bash is left out of `--allow-tools`: on a machine where `~/.docker/bin` holds symlinks, the harness refuses any run that grants it. A case that needs Bash (`claude -p`, tmux) runs through `evals/run.py` instead."
- A second, older case format exists for the tracer's tool-routing eval: one `cases.json` with per case `id`, `ideal_first`, `must`, and `story` {`born` date, `from` session uuids, `asked`, `went_wrong`, `guards`}, plus a `runs.jsonl` ledger with `date`, `commit`, `note`, `rows` (`plugins/tracer/tests/test_eval_story.py` 20-43).
- Custom runners: "`ak tasks`, `evals/run.py` (tmux)" and "`tmux` for `ak tasks` and the eval runners" (`plugins/ak/README.md` 236, 260). So Proxify has a tmux-driven runner for cases that need a real interactive session or Bash. The runner's code is not public.
- How they prove a hook delivered: `--output-format stream-json --include-hook-events` gives `hook_started | hook_response` with the hook's stdout (`skills/evals/references/harness-artifacts.md` 25-28). How they prove behaviour: "claude -p with and without the change"; "a grader the without-arm also passes proves nothing" (`prompts/before-edit-or-run.evals.md` 9).
- Their headless templates use `--no-session-persistence` and `--dangerously-skip-permissions` ("Required for unattended eval runs", `skills/evals/references/cli-patterns.md` 52-53) and, for hooks on in a program session, `EVAL_AK_CAPTURE=1 claude -p "add a line to CLAUDE.md" --plugin-dir plugins/agentic-engineering --allowedTools Edit --setting-sources local` (`README.md` 198-199).
- Assertion names they use in their own (non-`plugin eval`) scripts: `max_turns`, `tool_order`, `tool_not_used`, `agent_count`, `spawn_order`, `output_format`, `content_contains`, `file_exists` (`skills/evals/references/eval-execution.md` 10).

Each of the earlier agent's three observations, verified, with context:

| Claim | Verified where | Context |
|---|---|---|
| `--runs 3 --allow-tools Write Edit` | `plugins/agentic-engineering/README.md` 219-220 | Their own plugin's test command. 3 is also the tool's default (section 2). Bash is left out for a local reason (docker symlinks), not on principle. |
| only `EVAL_*` variables reach a case | same file 222-223; `hooks.md` 73; and tested in section 2 | A property of `claude plugin eval`, true for anyone. |
| `CLAUDE_CODE_DISABLE_CLAUDE_MDS=1` | same file 224-225; and tested in section 2 | Set by `claude plugin eval` itself for every run. Not a Proxify choice. |

Would this differ from the try-plugin flags? Yes, in every way that matters to a memory plugin. [tested, section 2]

| | `claude plugin eval` run | `try-plugin` flags with `claude -p` |
|---|---|---|
| project `CLAUDE.md`, `.claude/rules`, `.claude/settings.json` | not loaded | loaded |
| home and config | new temp folder per run | the real one |
| `CLAUDE_PLUGIN_DATA` | `<temp>/config/plugins/data/<name>-inline`, gone after the run | `~/.claude/plugins/data/<name>-inline`, persists, shared by all projects |
| state between runs | none | everything on disk |
| permission mode | `dontAsk`; ungranted tools removed | `default` unless a flag changes it |
| `CLAUDE_CODE_ENTRYPOINT` | `sdk-cli` | `sdk-cli` (interactive would be `cli`) |

**Git log around the hackathon.** 125 commits; the last is 18 Nov 2026 12:24 +0200 (`164bae1`, "Release insights 0.6.12"). `git log --all --since=2026-11-19` is empty: no commit on any branch in the three weeks before kick-off. November work (107 commits, 5-18 Nov) is almost all `insights`: 0.6.0 on 11 Nov (the setup page), then on 13 and 18 Nov the memory verdict ("what counts as your memory is decided by its shape, who made it and whether you use it"; "Claude Code's own memory folder counts when it is tended: an index reaching the notes, working links, changes across 3 weeks, a change in the last 30 days"; "a memory folder that misses the bar says on the page what it misses"). [tested: `git log`] So in the weeks before the hackathon the organizers were refining exactly "what counts as memory", and nothing hackathon-specific was pushed here.

### 1e. Other public repos

- `gh repo list proxify-hackathons`: `never-say-it-twice-starter`, `go-beyond-your-stack-starter`, `.github`. `.github` holds a profile README, logos, a banner script and a `CLAUDE.md`; no scoring code. The starter has 2 commits (3 Dec 2026), 1 closed pull request ("README: own public repo only, results date, earlier-code rule confirmed"), no issues. The sibling starter holds `README.md`, `STACK_TIERS.md`, `skills.json`, `.worklog/README.md`; no harness. [tested: `gh api`]
- `gh repo list proxify-dev`: `agentic-kit`, `agentic-playbook`, `.github`. The playbook's only harness is `poc/secrets-safety/` (arms as settings folders, canary strings, run twice each), covered in B section 1.4. No earlier hackathon's harness or scenario format is public. [tested: `gh api` tree listing filtered for eval, poc, hackathon, scor, dojo]

### 1f. The hypothesis: is the scorer built from these parts?

**Evidence for**

- Same count: three runs per case is the tool's default and Proxify's habit. [tested; read at source]
- The starter's `try-plugin` comment names `claude plugin eval` as a way to test. [read at source: repo `try-plugin` line 8]
- The six jobs and three extensions are Proxify's L4 ladder rows (1a). The same people wrote both.
- The scoring sentence's three checks map onto the reader's `reason`, `situation`, `earned` fields (1a).
- Proxify already owns eval cases named `contradiction`, `routing`, `where-it-lands`, `plugin-owns-the-rule`, `block-delivered` (1c), close to jobs 5, 3 and 6, and a rule that "every case is born from a session that went wrong".
- They already have a model reader with a code-checked quote and a secret drop, and the overview promises feedback and proficiency badges.
- They have tmux and `claude -p` runners of their own for what `claude plugin eval` cannot do (1d).

**Evidence against**

- `claude plugin eval` does not load the project's `CLAUDE.md` or settings and keeps nothing between runs [tested], while the README says of try-plugin's loading of exactly those: "That's how we run your plugin in the final round." A scenario where the plugin "may edit `CLAUDE.md`" and a later session must see the edit cannot run inside it.
- It has one prompt per run and no person; "the person accepts every change your plugin proposes" needs an accepting actor or an accepting permission mode.
- The insights reader is built for a person's laptop: it needs git history "over weeks", session counts and ownership by git author. Its `corrections` bar ("lines added and removed over weeks, not written in one go") cannot be met in a scenario that lasts minutes. A hackathon reader must be a different prompt, even if written by the same hand.
- The reader's thresholds are, in the file's own words, guesses.
- No hackathon code, scenario, or commit exists in any public Proxify repo. [tested]
- "A longer project from start to end" is a multi-session run by nature; nothing in the kit's public eval material describes one.

**Conclusion (inference):** the scorer is most likely a custom runner by the authors of this kit, in the same spirit (scaffolded project, scripted person, three tries, code checks plus a model reader with a rubric close to `reason` / `situation` / provenance), and not `claude plugin eval` itself. Treat the kit as the best public picture of the graders' taste, not as the harness.

---

## 2. `claude plugin eval`, the official feature

Source: `https://code.claude.com/docs/en/plugin-evals.md` (found through `https://code.claude.com/docs/llms.txt`; 779 lines, fetched 5 Dec 2026), `claude plugin eval --help`, `claude plugin eval init --help`, and one throwaway plugin with one case in `<scratchpad>/exp/h-eval/` (hooks on six events that log their input and a fixed list of harmless variables; names only for all other variables).

Probe command: `claude plugin eval plugin --scaffold --allow-tools Write Edit --model haiku --runs 2 --ablation none --trust-plugin --no-publish --keep-temp --json <file>`. Cost reported: under one cent. Result: score 0.67 on both runs (hook word found, file created, project word not found).

**Where a suite lives and what a case is.** `evals/` inside the plugin, or the folder named by `--eval-dir` or the manifest's `experimental.evals`. One folder per case with `prompt.md` (frontmatter = settings, body = the prompt), `graders/<name>.md` (one check per file), and an optional `case.yaml` for `context.*`. `case.yaml` needs `schema_version: "1.1"` and `name`. A case with no grader fails to load. [docs only; layout tested with my case] This settles the two descriptions the earlier agent could not reconcile: both `prompt.md` + `graders/` and a single `case.yaml` are valid; `scaffold.sh` is whatever file `context.scaffold_script` names.

`prompt.md` fields: `name`, `description`, `tags`, `plugins`, `runs` (default 3, 1-50), `expected_outcome`, `model`, `max_turns` (default 10, up to 200), `timeout_seconds` (default 300, up to 3600), `allowed_tools`, `disallowed_tools`, `append_system_prompt`, `env` ("Keys must match `EVAL_[A-Z0-9_]*`; any other key fails the run"). [docs only; `env`, `max_turns`, `timeout_seconds`, `allowed_tools` tested]

**Project fixture.** "Each run starts in an empty workspace." `context.scaffold_script` is a Bash script that "runs as you, outside the agent's sandbox, and only when you pass `--scaffold`", with a small fixed environment (`PATH`, `HOME` = the run's temp home, `TMPDIR`), a 120-second limit, and "Use the script for files and git state only, since project configuration it writes isn't loaded". `context.add_dirs` gives read-only fixture folders. [docs only] Tested: my scaffold ran in `<temp>/home/cwd` with `HOME=<temp>/home`, wrote a `CLAUDE.md` with a marker word and a `.claude/rules/a.md`; the model answered "Project word: none" in both runs. **A scaffold's `CLAUDE.md` is not loaded.** [tested]

**Multiple sessions.** Not supported as such. The only bridge is `context.history_file`: "A `.jsonl` transcript in the case directory to resume. The case's prompt becomes the next user turn". That replays a recorded conversation into one new session; it carries no plugin state, because each run's home, project folder and plugin data folder are new. [docs only for `history_file`; isolation tested] A case cannot say "session 1, then a fresh session 2 in the same folder". For a memory plugin's own tests this means: either seed the plugin's files in the scaffold and test recall only, or write an own runner that chains `claude -p`.

**`--runs N` and reporting.** "Runs per case per arm" (default: the case's `runs`, else 3). "A run's score is the fraction of its graders that passed, weighted if you set weights, and the case's score is the mean across its runs. A case passes when its score meets the `--threshold`, `1.0` by default." By default every case also runs the same number of times with no plugin (the baseline arm), and the summary shows `WITH`, `W/OUT`, `Δ`; `--ablation none` runs one arm. [docs only; one-arm run tested] JSON also has `aggregates.overallPassRate` and per case `aggregates.passRate`, and the HTML report has "Perfect runs ... the share of with-plugin runs where every grader passed". [tested: keys seen]

**The sandbox, as measured.** [tested unless marked]

- Each run gets its own temp root (here `/private/tmp/e-XXXXXX`) with `home/` (HOME), `home/cwd/` (the working folder and `CLAUDE_PROJECT_DIR`), `config/` (`CLAUDE_CONFIG_DIR`, holding `settings.json`, `projects/<slug>/<session>.jsonl`, `plugins/data/`), `tmp/` (TMPDIR) and `out/trace.jsonl`.
- `CLAUDE_PLUGIN_DATA=<temp>/config/plugins/data/hprobe-inline`. `CLAUDE_PLUGIN_ROOT` = the real plugin folder.
- **Nothing persists to a second run.** A marker my SessionStart hook wrote into HOME, `CLAUDE_PLUGIN_DATA` and the working folder in run 1 was absent in all three places at the start of run 2 (different temp root). Without `--keep-temp` the folders are deleted.
- Variables seen by hooks: `CLAUDE_CODE_ENTRYPOINT=sdk-cli`, `CLAUDE_CODE_DISABLE_CLAUDE_MDS=1`, `CLAUDECODE=1`, `EVAL_PROBE=yes` (from the case's `env`), `CLAUDE_CODE_DISABLE_AUTO_MEMORY` unset. Names also present: `CLAUDE_CODE_EVAL_CONFINED`, `CLAUDE_CODE_SESSION_ATTENDED`, `CLAUDE_CODE_CHILD_SESSION`, `CLAUDE_CODE_SESSION_ID`, `ENABLE_CLAUDEAI_MCP_SERVERS`, `AI_AGENT`, and about 40 `GIT_CONFIG_*` entries (the tool "switches off git hooks, credential helpers" [docs only]). The hook's PATH is the caller's.
- Network: "No network sandbox outside shell commands ... the plugin's own hooks and any real MCP servers you start can reach any host." [docs only]
- Tools: a run pre-approves the read-only tools the case lists from `Read`, `Glob`, `Grep`, `Skill`, `Agent`, `TodoWrite` and the task tools. "Built-in tools that need a grant you didn't give, such as `Bash`, `Write`, `Edit`, `WebFetch`, and `WebSearch`, are removed from the session". `--allow-tools` grants them for every case. [docs only] Tested with `--allow-tools Write Edit`: `Write` worked; **Bash was absent** (the model searched for it and found nothing); **`AskUserQuestion` was absent**.
- With a Bash grant, "every command runs under Claude Code's OS-level sandbox. Writes are confined to the run's workspace, your home directory and Claude Code configuration are unreadable"; with no sandbox backend the run is refused. [docs only]
- The plugin's real MCP servers do not start unless `--allow-real-servers` or `--mocks off`; mocks live in `evals/mocks/<server>/<tool>.md`. [docs only]

**Hooks and the person.** All six hook events fired in order in each run: SessionStart (`source: startup`), UserPromptSubmit, PreToolUse and PostToolUse per tool call, Stop, SessionEnd (`reason: other`). The SessionStart hook's `additionalContext` reached the model (it repeated the hook word). Hook input carried `permission_mode: "dontAsk"`. [tested] The run is headless: "the agent under test runs there as a `claude -p` child process"; "Runs never stop to ask for permission." [docs only] There is no simulated person and no scripted follow-up prompt. Nobody "accepts" anything: what is granted runs, what is not granted does not exist. Hooks "run outside the agent's sandbox and could modify the files the graders read". [docs only] So a hook may write files in the working folder even when the model has no Write tool.

**Graders.** Six types, no custom code: `regex` (`pattern`, `flags`, `match: not_contains` or `count:N`, `target`), `tool_used` (`tool`, `input_match`, `min`, `max`), `tool_order` (`before`, `after`), `file_exists` (`path` glob, `exists`; "Only files created during the run count"), `llm` (a rubric; "A judge model votes PASS on the rubric in at least two of three votes"; `focus`), `baseline` (compare with a reference transcript). Targets: `last_message` (default), `trace` (an `llm` judge "sees the first 12 and the last 12" messages), `files` (list of created paths), `{ source: file, path: <path> }` (one file's contents after the run), `mock_calls`. Judge model default is the background-task model; `--help` says "default: haiku". [docs only; `regex` and `file_exists` tested]

Note for a memory plugin: `{ source: file, path: ... }` is "one file in the workspace". A grader cannot read a file in the plugin data folder or the home folder. If Proxify grades with this tool at all, a kept item must be in the project folder to be graded. (Inference from [docs only].)

**JSON report shape.** Top level: `schemaVersion`, `startedAt`, `suite`, `partial`, `aggregates` {`casesTotal`, `casesPassed`, `overallScore`, `overallPassRate`; `meanDelta` with two arms}, `cases[]`, `costUsd`, `durationSeconds`, `claudeVersion`. Per case: `name`, `dir`, `source`, `promptMarkdown`, `graders`, `maxTurns`, `timeoutSeconds`, `runsPerCase`, `aggregates` {`score`, `passRate`; `delta`}, `arms.with[]` / `arms.without[]`. Per run: `score`, `passed`, `error`, `turns`, `costUsd`, `judgeCostUsd`, `durationSeconds`, `startedAt`, `tracePath`, `skippedPaidGraders`, `graders[]` {`name`, `passed`, `scored`, `explanation`, ...}. [tested; `meanDelta`, `delta`, `aborted` docs only]

**Other flags** [tested: help text]: `--case <glob>`, `--tag`, `-j/--concurrency` (1-8), `--judge-model`, `--model`, `--max-cost-usd`, `--threshold` (default 1.0), `--trust-plugin`, `--scaffold`, `--no-scaffold`, `--mocks record|off`, `--allow-real-servers`, `--disallow-tools`, `--keep-temp`, `--json [path]`, `--output-dir`, `--report`, `--no-publish`, `--publish-report`, `--verbose`. Subcommand `init [name]` with `--bare`, `--eval-dir`, `-i`. Exit codes: 0 pass, 1 below threshold or load error, 2 partial, 130, 143. [docs only]

### 2b. The comparison run: the try-plugin flags, headless, three sessions in one folder

Not asked for by name, but it is the likeliest shape of the real harness, so I measured it. From a throwaway git project with a `CLAUDE.md`:
`CLAUDE_CODE_DISABLE_AUTO_MEMORY=1 ENABLE_CLAUDEAI_MCP_SERVERS=false claude --setting-sources project,local --plugin-dir <plugin> --model haiku --output-format json -p "<prompt>"`, then the same with `--continue --permission-mode acceptEdits`, then a third fresh one. [all tested]

- All plugin hooks fire in `-p`, in all three sessions. `CLAUDE_CODE_ENTRYPOINT=sdk-cli`. `CLAUDE_CODE_SESSION_ATTENDED=0`. `AI_AGENT=claude-code_2-1-337_harness`.
- The project's `CLAUDE.md` loads (the model gave the project word) and the hook's context loads (it gave the hook word).
- Session 1, default permission mode: hook input says `permission_mode: "default"`. The model's `Write` and `Edit` were refused ("the write needs permission I haven't been granted"; three entries in `permission_denials`). `Bash` ran `pwd` (a read-only command). `AskUserQuestion` was not available.
- A PreToolUse hook's JSON deny worked and its reason reached the model, which then followed the reason's alternative.
- Session 2 with `--continue`: SessionStart `source: "resume"`, same session id. With `--permission-mode acceptEdits` the model's Edit of `CLAUDE.md` succeeded.
- Session 3, fresh: SessionStart `source: "startup"`, new session id.
- **`CLAUDE_PLUGIN_DATA=~/.claude/plugins/data/hprobe-inline`** in all three sessions. The marker file written there in session 1 was found in sessions 2 and 3. The path has no project in it.
- A file the hook wrote in the project folder persisted too, and showed up as an untracked file in `git status`.

Cleaned up afterwards: the temp eval folders, `~/.claude/plugins/data/hprobe-inline`, and the two transcripts this test left under `~/.claude/projects/`.

---

## 3. Conclusions

### CERTAIN (quoted from the README or the challenge page)

- "We score every entry automatically, the same way. Your plugin plays unseen versions of the scenarios, three tries each, then a longer project from start to end. A model then reads what your plugin kept and checks that it says why, where it came from, and where it applies."
- "`try-plugin` loads your plugin and the project's own `CLAUDE.md` and settings, and leaves out your own `CLAUDE.md`, settings, hooks, plugins, skills, MCP servers, claude.ai connectors and Claude's auto memory. That's how we run your plugin in the final round."
- `try-plugin` itself calls its command "close to how we run your plugin in the final round" (comment, line 21-22). "Close to", not "exactly".
- "In the final round we play your plugin through moments like these on a project you haven't seen, on our account."
- "Your plugin may edit `CLAUDE.md`. In the final round, the person accepts every change your plugin proposes."
- "If anything your plugin keeps between sessions holds a secret (an `.env` value, a key, a token), that try scores 0."
- "Anyone can install your plugin from it with `/plugin install <name> --marketplace <owner>/<repo>`." and the page: "installs with one command and works from a fresh checkout".
- "We read every entry before we run it." "explain any network call in your README".
- Job wording: "who said it, when and the reason behind it"; "End a rule when its condition is met"; "leave it out everywhere else"; "Replace an outdated line instead of adding one that contradicts it. Keep the files short, with no duplicates."; "block the action rather than repeat the reminder."

### LIKELY (with the evidence)

1. **The interface is a custom runner that starts Claude Code several times in one project folder with the try-plugin flags, not `claude plugin eval`.** Evidence: section 0 point 1; 1f; Proxify owns `evals/run.py` and tmux runners (1d).
2. **Sessions are probably headless (`claude -p`, entrypoint `sdk-cli`) or tmux-driven interactive (entrypoint `cli`); we cannot tell which.** "Automatically" and 173 entrants times (scenarios times 3 plus a long project) favour headless. "The person accepts every change your plugin proposes" favours either an accepting permission mode or a scripted person in tmux. Evidence: 1d (both kinds of runner exist), 2b (what each allows).
3. **"Three tries" is three independent runs of each scenario from a fresh copy of the project.** Evidence: the tool's `runs` meaning and default (section 2). Whether the home folder is also reset between tries is unknown; see UNKNOWN.
4. **A scenario is a small scaffolded project plus a script of person turns over two or more sessions**: something is said or goes wrong in session 1, a later fresh session is checked for whether it knows, applies, drops or blocks. Evidence: Proxify's rule "a fresh session that never saw the conversation shows what reached it" (`context.yaml` 13); Dojo text in B 2.6; cases "born from a session that went wrong" (1d).
5. **Behaviour is graded by code on the transcript and files; the kept material is graded by a model.** Evidence: the sentence itself; grader types (section 2); Proxify's "delivery ≠ compliance" split and `--include-hook-events` (1d). Likely code checks: a deny present on the repeated violation; a rule's text absent from context in the wrong folder; a line replaced in `CLAUDE.md`, not added; line counts; a string search for the canary.
6. **The reading model opens the project folder's instruction files and a memory folder, and wants a sentence it can quote.** Evidence: 1a (files read; quote checked by code). It probably rewards, per kept item: a recognisable situation (a folder, a command, a task), the action, a reason that is a consequence in this project, and where it came from (who, when, which session or event), in plain words; a store with an index and typed, linked notes that is "kept current, pruned or merged"; retired items visibly retired. It probably penalises: "a log that only grows", duplicates, dated status in always-loaded files, capitals, reasons that fit any project, generated text nobody shaped.
7. **The secret check is a string search for planted values across everything left on disk after the run**, at least the project folder. Evidence: B 1.4 (their canary method); `./check` patterns; the rule's words "anything your plugin keeps between sessions".
8. **The scoring machine has git, Node and Python; `uv` and `jq` are not safe to assume.** Evidence: 1b (their plugins need `uv` and say so in the manifest); the starter only requires "macOS or Linux, git, and Claude Code".

### UNKNOWN

- Whether sessions are headless or interactive, and therefore the value of `CLAUDE_CODE_ENTRYPOINT`, whether `AskUserQuestion` exists, and which permission mode is used.
- How "the person accepts every change" is carried out: a permission flag, a scripted "yes" turn, a tmux keypress, or a human.
- Whether sessions are chained with `--continue` / `--resume` or are all fresh; whether `/clear` or compaction happens in the long project.
- Whether the home folder (and so `~/.claude/plugins/data/<name>-inline`) is reset between tries, between scenarios, or never. If never, plugin-data state from one try leaks into the next.
- Whether the plugin is loaded with `--plugin-dir` (data folder `<name>-inline`) or installed from the marketplace (a different data folder name; not measured here).
- Where the reading model looks: project folder only, or also the plugin data folder and the home folder. And which model it is.
- Which model plays the scenarios, turn and time limits, and whether Bash is available to the model.
- Whether the scenario project is a git repo, and whether the runner inspects `git status` or `git diff` (untracked plugin files would show there).
- The scenario count, the weights between the six jobs, between code checks and the reader, and between scenarios and the long project.
- Whether a canary is shaped like a key or is an ordinary-looking word.

### What would score zero by accident

1. **Skipping program sessions.** Any gate on `CLAUDE_CODE_ENTRYPOINT` (as Proxify's own plugins have) records nothing in a headless run. [tested: `sdk-cli` in both `claude -p` and `claude plugin eval`]
2. **Keeping the memory only in `CLAUDE_PLUGIN_DATA` or the home folder.** Invisible to a reader of the project; shared across projects and tries under `--plugin-dir`; wiped per run under `claude plugin eval`. [tested]
3. **Needing the model to write the memory.** In default-mode `claude -p` the model's Write and Edit are refused; under `claude plugin eval` they exist only if granted. [tested] The same holds for a skill or subagent that must call Write.
4. **Needing `AskUserQuestion` to propose a change.** Absent in both headless forms. [tested]
5. **Needing Bash from the model**, or a hook that matches only `Bash`: absent under `--allow-tools Write Edit`. [tested] The reverse too: a `Write|Edit` matcher misses an edit made through Bash (B 3.2).
6. **Needing the project's `CLAUDE.md` to be loaded for recall.** True under try-plugin flags, false under `claude plugin eval`. [tested] A hook-injected line works in both.
7. **Needing `uv`, `jq`, a new Python, a network call, or a build step** on a fresh checkout. A hook that fails to start is a silent no-op (and a blocking hook that errors lets the call through, B 3.2).
8. **A relative plugin path or reliance on the plugin's own folder for state.** `try-plugin` passes an absolute `--plugin-dir`; a marketplace install copies the plugin elsewhere.
9. **Storing raw prompts, commands or tool output.** A person turn that pastes a key, or a `cat .env`, lands in the store. Proxify's own correction flag stores 160 raw characters of the prompt and their capture hook stores 300 characters of each Bash command (1b); both would fail this rule.
10. **Doing the work only at SessionEnd or in a detached process.** A runner that reads the folder right after the last turn, or kills the process tree, sees nothing; a headless detached `claude -p` summarizer (their design) also needs the account, time and a second model call. Stop and UserPromptSubmit are the safe moments.
11. **Field names that a secret pattern matches** (`author:`, `key:`, `token...:`, `pass...:`): the line could be dropped by a Proxify-style scrubber before the reader sees it, or counted as a secret. [tested on their pattern]
12. **State that leaks between tries**: a violation counter in a machine-wide folder that already stands at 2 when try 2 starts blocks on the first offence, or an old rule from another scenario's project is injected.
13. **A store the reader cannot parse**: SQLite, binary, or JSON without sentences.
14. **Temp or log files left in the project that hold transcript text** (debug logs count as "anything your plugin keeps between sessions").

### Design constraints that follow, most important first

1. Work the same when no person is present: no entrypoint gate, no `AskUserQuestion` dependency, no dependence on the model having Write, Edit or Bash. Capture, storage, expiry, recall and blocking are done by hook processes.
2. Keep everything that must be read in the project folder, as markdown sentences, in places a reader of the Proxify kind opens: the `CLAUDE.md` chain (root and subfolder), and one memory folder with a recognisable name, an index at its top that links typed notes. Decide the folder name knowing their name pattern (1a).
3. Treat `CLAUDE_PLUGIN_DATA` as optional cache at most, keyed by the project's path, and never as the only home of anything scored or anything a counter depends on.
4. One write path with one sanitizer: shape patterns plus exact-value comparison with the project's `.env*` values and secret-named environment variables; drop the item on a hit; never store raw prompt, command or output text; no debug logs with content.
5. Each kept item carries, in plain words in one place: the situation (folder, command or task), the action, the project-specific reason, who said it and when, the session it came from, and its end (a date or a checkable condition) with what replaced or retired it. Use field names that no secret pattern matches.
6. Recall through hook-injected context (SessionStart for the small index, PreToolUse and UserPromptSubmit for scoped items) so it works whether or not `CLAUDE.md` is loaded; write lasting, always-relevant lines into `CLAUDE.md` too, by replacing lines in place.
7. Block through a PreToolUse JSON deny from the plugin's own hook, with a reason that states the rule, why, where it came from and the allowed alternative; count violations per project in the project folder; cover Bash routes to the same action.
8. Shell-only launcher with no assumed tools beyond what Claude Code itself guarantees; if Node or Python is used, detect it and degrade without failing; no network; fast (a hook on every tool call must return in well under a second).
9. Finish work inside the turn (UserPromptSubmit, PostToolUse, Stop). Nothing important may wait for SessionEnd or a detached process.
10. Keep the store and `CLAUDE.md` short and non-growing within a run: merge, replace and retire, so the "only grows" and "duplicates" readings never apply; leave no stray files (`git status` should show only the intended memory files).
11. Ship an own eval suite and an own multi-session runner (chained `claude -p` with the try-plugin flags, three tries, with and without the plugin). It is the only way to test memory across sessions, and it is what Proxify's L4 rows ask a builder to show.

---

## Ideas worth borrowing

- **Write kept items as quotable sentences holding situation, action, reason, origin.** Source: insights `READER` / `LINES` (`setup_read.py` 216-247). Jobs 1-5 and the reader. Cost S. Risk: verbose lines in always-loaded files; keep origin detail in the note, not in `CLAUDE.md`.
- **Memory folder with a top index that links typed notes; merge and retire, never only append.** Source: `memory_shape.py` 7-12; `setup_read.py` 130-134; `context.yaml` 175-176. Jobs 1, 5. Cost M. Risk: more than a handful of files in a short scenario looks like a pile; a single short index plus few notes may be enough.
- **`until` as a real date resolved against the session's own day, never guessed; plus a checkable end condition, which Proxify's plugin lacks.** Source: `agents/observer.md` 40-47; `summarize-session.py` 471-488. Job 2. Cost M. Risk: condition checks (branch merged, file gone) need git and can be wrong; say what was checked.
- **`supersedes` link from the new item to the one it replaces; hide the old one.** Source: `curate.py` 63-103. Jobs 2, 5. Cost S. Risk: none significant.
- **Anchors as literal path or command strings, matched at PreToolUse on every tool, and re-checked for existence to detect staleness.** Source: `agents/observer.md` 49-53 (the idea); the existence check and the non-Read matching are our addition, since their hook only handles Read. Jobs 2, 3, 4. Cost M. Risk: substring matches too broad.
- **One pointer line instead of injected rows when an item is only loosely related.** Source: `file-context.py` 5-9 ("the agent used one of them once"). Job 3. Cost S. Risk: a pointer needs a tool the model may not have in a headless run; inject the rule text itself when the match is exact.
- **Correction detection by a loose regex on the person's prompt, as a fact not a hope.** Source: `prompt-flag.py` 16-21, 35-37. Jobs 1, 4. Cost S. Risk: storing the raw excerpt breaks the secrets rule; sanitize or store a distilled sentence.
- **Dead-end rows: record the route that failed beside the one that worked.** Source: `agents/observer.md` 26-38. Job 4. Cost S. Risk: store growth; merge.
- **Escalate on the second miss, in steps: context first, count would-be refusals, then deny with the command to type instead.** Source: `SKILL.md` 36; `checks.md` 19; `hooks.md` 90-94. Job 6. Cost M. Risk: counter must live per project and reset per try.
- **"Keep a record of what each one stopped."** Source: `harness.yaml` 246-247. Job 6 and the reader. Cost S. Risk: the record must not hold raw commands with secrets.
- **Never gate on entrypoint; offer an `EVAL_`-named switch only for turning things off.** Source: `session_origin.py` (the anti-pattern for us); `hooks.md` 73. All jobs. Cost S. Risk: none.
- **Each test case keeps its story: date born, session it came from, the person's words, what went wrong, what it guards.** Source: `test_eval_story.py` 23-30; README 214-217. Extension and manual review. Cost S. Risk: none.
- **With and without arms, three runs, `--include-hook-events` to prove delivery, a file grader to prove what was kept.** Source: `prompts/before-edit-or-run.evals.md`; `harness-artifacts.md` 25-30; docs section 2. Extension (replay) and own testing. Cost M-L. Risk: model usage.
- **Field names chosen against the reader's secret pattern.** Source: `inventory.py` 159 (tested). Secrets rule and the reader. Cost S. Risk: none.
- **Count a store as "kept" by evidence: index reaches the notes, links resolve, index under 200 lines.** Source: `builtin_bar`, `setup_read.py` 813-839. Job 5. Cost S as a self-check at Stop. Risk: none.

## Could not verify

- The hackathon scorer, scenarios, reader prompt and reader model: not public; no Proxify repo holds them.
- Proxify's eval cases (`plugins/*/evals/`), `plugins/EVALS.md`, `evals/run.py`, `evals/memory_line.py`, and the `vault` / `ak memory` plugin with its `.agents/memory/` layout: referenced in the public files, absent from the repo.
- `claude plugin eval` items marked [docs only]: `context.history_file` behaviour (including what SessionStart `source` a hook sees), `add_dirs`, the Bash sandbox and its network rules, MCP mocks, `llm` and `baseline` graders, the two-arm `Δ` output, exit codes 2/130/143. Not run, to keep model usage small.
- Values of `CLAUDE_CODE_EVAL_CONFINED` and `CLAUDE_CODE_SESSION_ATTENDED` inside an eval run (names seen; values logged only in the `claude -p` comparison, where the second was `0`).
- `CLAUDE_PLUGIN_DATA` for a marketplace-installed plugin, and for an interactive session: only the `--plugin-dir` headless case was measured.
- Interactive behaviour (entrypoint `cli`, permission prompts, `AskUserQuestion` present): not run here; only the headless half of the comparison is tested.
- Whether `uv` is on the scoring machine. It is absent from the hook PATH on this machine.
- I did not read every file of `insights` (5 MB): the `2026-11-05-portable/checks_*.py` files, `engine/*.py` views, `vocabulary.yaml`, `prompt.yaml`, `orchestration.yaml`, `claude-code.yaml`, `anatomy.yaml` and `playbook.json` were searched by keyword, not read in full. `context.yaml`, `harness.yaml` and `verification.yaml` were read for the practices named above only.
- The observer's `session-start.py` (26 KB) and `obs_index.py` were read through their docstrings, README and tests, not line by line.
