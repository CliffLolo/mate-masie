# A2 — Claude Code platform: memory, skills, subagents, settings/permissions, portable tooling

Researched Sat 5 Dec 2026 against Claude Code 2.1.337 (native Mach-O arm64 binary) on macOS 26.6.2.

Tags: **[tested]** = I ran it (run name in brackets, logs in `<scratchpad>/exp/a2/logs/`); **[read at source]** = official doc page opened today, not run ("docs only"); **[unverified]** = could not confirm.

All tests used the try-plugin command shape, from the project folder, in `-p` mode, model `haiku`:
`CLAUDE_CODE_DISABLE_AUTO_MEMORY=1 ENABLE_CLAUDEAI_MCP_SERVERS=false claude --setting-sources project,local --plugin-dir <abs plugin> --model haiku -p "<prompt>"`.
What was loaded was observed two ways at once: the model listing codewords it could see without tools, and a plugin `InstructionsLoaded` hook writing every load event to a log.

Docs base URL: `https://code.claude.com/docs/en/` (every page also exists as `.md`; index at `https://code.claude.com/docs/llms.txt`).

---

## 0. Test-method finding: memory files inside a scratchpad never load

- **[tested: t1, t1b]** A project placed inside a Claude Code session scratchpad gets **no** CLAUDE.md, CLAUDE.local.md, `.claude/rules` or AGENTS.md loading. Debug log line, verbatim (path shortened):
  `[CLAUDE.md] not loading <scratchpad>/exp/a2/parent/proj/CLAUDE.md: it, or what it links to, is in a session's scratchpad, a folder laid out like one (claude/<project>/<session id>/scratchpad or claude/s/<12 digits>/scratchpad), or a folder named .artifact-work. To load it, move it out of that folder.`
- **[tested: shape]** The refusal is by **path shape**, not by being under `/tmp`: the same project copied to `$TMPDIR/nsit-a2-exp/claude/s/123456789012/scratchpad/proj` was refused (13 "not loading" lines, no memory codewords), while `$TMPDIR/nsit-a2-exp/parent/proj` loaded everything.
- **[unverified]** A project directly under `/tmp` or `/private/tmp` that is not scratchpad-shaped: not run (I only had approval for one folder under `$TMPDIR`). The message names only the two shapes and `.artifact-work`, so it should load; test once before relying on it.
- Skills, agents, plugin hooks and settings files **do** load from a scratchpad project **[tested: t1, t8a, p-series setup]**. Only instruction files are refused.
- Consequence: never test the plugin on a project inside a scratchpad, and never have the plugin keep instruction files in a folder named `.artifact-work`.

---

## 1. Memory: CLAUDE.md, CLAUDE.local.md, rules, imports

### 1.1 Where files are looked up
- **[read at source]** Locations, in load order: managed policy (`/Library/Application Support/ClaudeCode/CLAUDE.md`, `/etc/claude-code/CLAUDE.md`), user `~/.claude/CLAUDE.md`, project `./CLAUDE.md` or `./.claude/CLAUDE.md`, local `./CLAUDE.local.md`. https://code.claude.com/docs/en/memory.md
- **[read at source]** "Claude Code loads `CLAUDE.md` and `CLAUDE.local.md` from your current working directory and every directory above it." All are concatenated, root-down; within a directory CLAUDE.local.md comes after CLAUDE.md. (same page)
- **[tested: m1]** Under the try-plugin flags, all of these loaded at session start: project `CLAUDE.md`, `CLAUDE.local.md` (hook `memory_type: Local`), `.claude/rules/always.md` (no `paths`), and the **parent folder's** `CLAUDE.md` one level above the project (hook reports it as `memory_type: Project`, `load_reason: session_start`). So try-plugin's comment is right: a CLAUDE.md above the project still loads.
- **[tested: m1]** Before creating the parent-folder case I checked every folder from `$TMPDIR` up to `/` for CLAUDE.md, CLAUDE.local.md, `.claude/CLAUDE.md`, AGENTS.md and `.claude/rules`: none existed.
- **[read at source]** CLAUDE.local.md "is skipped if you exclude `local` from `--setting-sources`"; project rules "are skipped if you exclude `project`". (memory.md)
- **[read at source]** AGENTS.md is read only when no CLAUDE.md / `.claude/CLAUDE.md` / CLAUDE.local.md exists in the cwd or above (v2.1.277+). Adding a CLAUDE.md to a project that relies on AGENTS.md **stops AGENTS.md being read** unless the CLAUDE.md imports it. `InstructionsLoaded` does not fire for a directly read AGENTS.md. (memory.md#agents-md) — a plugin that creates CLAUDE.md in an AGENTS.md-only project silently removes the project's existing instructions.
- **[read at source]** A `CLAUDE.md` at a plugin's root is **not** loaded; `claude plugin validate` warns. Instructions from a plugin must be a skill or hook output. https://code.claude.com/docs/en/plugins/components.md
- **[read at source]** Block-level HTML comments in CLAUDE.md are stripped before injection (still visible via Read). (memory.md) — a place for provenance metadata that costs no context, but then Claude does not see it unless it Reads the file.
- **[read at source]** CLAUDE.md "is delivered as a user message after the system prompt"; it is context, "not enforced configuration". (memory.md)

### 1.2 User-level exclusion
- **[tested: t8a init event]** With `--setting-sources project,local` the session's plugin list held only the `--plugin-dir` plugin plus built-ins, and the skill list held no personal skills, although the launching machine has user plugins enabled. User settings are excluded.
- **[unverified]** That `~/.claude/CLAUDE.md` itself is excluded: the machine has no `~/.claude/CLAUDE.md` or `~/.claude/rules`, I may not create one, and the substitute (`CLAUDE_CONFIG_DIR` pointing at a scratch folder) fails with "Not logged in" [tested: u1]. The docs do not state it in one sentence either; try-plugin's own comment asserts it.

### 1.3 `.claude/rules/*.md` and `paths:`
- **[read at source]** All `.md` under `.claude/rules/` are discovered recursively. Without `paths` they load at launch "with the same priority as `.claude/CLAUDE.md`". `paths` is the only frontmatter field read; accepts a YAML list or comma-separated string; frontmatter is removed before injection; unparseable YAML means the rule loads unconditionally. (memory.md)
- **[read at source]** Glob syntax: `**/*.ts`, `src/**/*`, `*.md` (any depth), `/*.md` (base dir only), brace expansion `{ts,tsx}`; patterns are relative to the directory containing `.claude`. Budget: 1,000 expanded patterns per rule. (memory.md)
- **[read at source]** "A path-scoped rule loads when Claude uses the Read, Write, or Edit tool on a matching file. It also loads when Claude views a matching file with a Bash command that counts as a read, such as `cat` or `head` on a single file." (memory.md)
- **[tested]** With `paths: ["src/api/**"]`:

| Action in the session | Scoped rule + nested `src/api/CLAUDE.md` loaded? | Run |
|---|---|---|
| nothing | no | m1 |
| Read `src/api/handler.ts` | yes (`path_glob_match`, `nested_traversal`) | m2 |
| Bash `cat src/api/handler.ts` | yes | m3 |
| Bash `grep -n export src/api/handler.ts` | yes | m5 |
| Bash `ls src/api` | **no** | m3b |
| Read `src/other/x.ts` (control) | no | m3c |
| Write a **new** file `src/api/fresh.ts`, nothing read first | yes, triggered by the new file | m4 |
| Edit tool call on `src/api/handler.ts` | yes | ed |

  All in `-p` mode. The hook's `trigger_file_path` named the file each time.
- **[tested: t8a init]** On macOS the default tool set has **no Glob or Grep tool** (tools listed: Bash, Edit, Read, Write, Skill, Task, ...). Docs agree: "On macOS, Linux, and WSL, the default set leaves out `Glob` and `Grep`". https://code.claude.com/docs/en/cli-reference.md — so Glob as a trigger is moot; searching happens through Bash.
- **[tested: m2-m5]** The rule arrives **after** the tool call that triggered it. For a Write, the file is already written when the rule first appears. A path-scoped rule therefore cannot prevent the first violation in a folder; only a PreToolUse hook can act before.
- **[read at source]** On-demand files (path-scoped rules, nested CLAUDE.md) are truncated at 40,000 characters on a 200K window. (memory.md)

### 1.4 Nested CLAUDE.md
- **[read at source]** Subdirectory CLAUDE.md / CLAUDE.local.md load "once Claude reads, writes, or edits another file in that subdirectory", including Bash reads. (memory.md)
- **[tested: m2, m3, m4, m5, ed]** Confirmed for Read, `cat`, `grep`, Write-new-file and Edit; not for `ls` [m3b].

### 1.5 `@path` imports
- **[read at source]** `@path/to/file` anywhere in CLAUDE.md; relative to the importing file; max depth "four hops"; skipped inside code spans/blocks; imports do not reduce context cost. Imports resolving **outside the working directory** need a one-time approval dialog in an interactive session. (memory.md)
- **[tested: m1]** In `-p` under the flags: an in-project import (`@docs/imp.md`) and a second hop (`@imp2.md` inside it) both loaded (`load_reason: include`). An external import (`@../ext.md`, one folder above the project) was **silently dropped**: no codeword, no hook event, nothing on stderr.

### 1.6 Size guidance
- **[read at source]** "target under 200 lines per CLAUDE.md file. Longer files consume more context and reduce adherence." Files over 4 MiB are skipped. A startup warning appears when a file is over the recommended length or the combined set is. (memory.md)
- **[read at source]** "If Claude keeps ignoring a line that is in CLAUDE.md, adding IMPORTANT probably won't fix it ... the line is a rule that can't have exceptions, in which case it belongs in a hook." and "If something has to happen every time, make it a hook, a deny rule, or a managed setting." https://code.claude.com/docs/en/best-practices.md
- **[read at source]** `/doctor prompt-audit` (v2.1.283+) is a built-in audit for stale/conflicting instruction files. (memory.md)

### 1.7 When memory is re-read
- **[tested: mid]** One `-p` session blocked in a Bash wait while an outside process (a) appended a codeword to root CLAUDE.md, (b) created a new unscoped rule file, (c) created a new path-scoped rule. After the wait, in the same session: (a) **not seen**, (b) **not seen**, (c) **seen** as soon as a matching file was Read. So start-of-session files are a snapshot; on-demand files are read from disk at trigger time.
- **[tested: res]** `--resume` of that same session: both (a) and (b) appeared. Resume re-reads memory from disk.
- **[tested: fresh]** A new session sees everything.
- **[read at source]** After compaction: "Project-root CLAUDE.md and unscoped rules: re-injected from disk"; path-scoped rules and nested CLAUDE.md reload on demand; skill descriptions are rebuilt. https://code.claude.com/docs/en/context-window.md — not tested (compaction is too costly to force).
- Consequence: when the plugin writes a rule into CLAUDE.md mid-session, the current session will not see it from the file; the hook that wrote it must also inject it into context if it should apply now.

### 1.8 InstructionsLoaded hook
- **[read at source]** Fires per file loaded; fields `file_path`, `memory_type` (User/Project/Local/Managed), `load_reason` (`session_start`, `nested_traversal`, `path_glob_match`, `include`, `compact`), `globs`, `trigger_file_path`, `parent_file_path`. No decision control; asynchronous. https://code.claude.com/docs/en/hooks.md
- **[tested: all m-runs]** A plugin `hooks/hooks.json` InstructionsLoaded command hook fired for every load with those fields, in `-p` mode. It gives a plugin a free, exact record of which rule was actually in context in which session (useful for "retire instructions that never matter").

### 1.9 Auto memory
- **[read at source]** `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`: "When disabled, Claude does not create or load auto memory files". https://code.claude.com/docs/en/env-vars.md Storage would be `~/.claude/projects/<project>/memory/`. Auto memory is also off by default in a session started by another Claude Code session. (memory.md)
- **[tested: t6a]** With the flag, the model reported no auto-memory instructions, no MEMORY.md path and no memory tool. After roughly 25 runs, none of the per-project folders Claude Code created under `~/.claude/projects/` contained a `memory` entry.
- **[read at source]** A subagent's `memory:` field is part of auto memory: with it off, "the `memory` field has no effect". https://code.claude.com/docs/en/sub-agents.md — so subagent memory is unusable in scored runs.

### 1.10 `claudeMdExcludes`
- **[read at source]** Setting, any layer (user/project/local/managed), arrays merge; glob patterns matched against absolute paths; skips matching CLAUDE.md or rules files; cannot exclude managed files. (memory.md) Not tested.

---

## 2. Skills

- **[read at source]** SKILL.md frontmatter fields: `name`, `description`, `when_to_use`, `argument-hint`, `arguments`, `disable-model-invocation`, `user-invocable`, `allowed-tools`, `disallowed-tools`, `model`, `effort`, `context` (`fork`), `agent`, `background`, `hooks`, `paths`, `shell`, `metadata`, `license`, `compatibility`. https://code.claude.com/docs/en/skills.md
- **[read at source]** Description budget: `description` + `when_to_use` truncated at 1,536 characters per skill; the whole listing is budgeted at 1% of the context window, least-used descriptions dropped first. `disable-model-invocation: true` removes the description from context. (skills.md)
- **[read at source]** Plugin skills live at `<plugin>/skills/<name>/SKILL.md` and are named `/<plugin>:<dir>`. Skill body enters the conversation once and is not re-read; after compaction only the first 5,000 tokens of each invoked skill are kept. Substitutions include `${CLAUDE_PLUGIN_ROOT}`, `${CLAUDE_PLUGIN_DATA}`, `${CLAUDE_PROJECT_DIR}`, `${CLAUDE_SESSION_ID}`; `` !`command` `` injects command output. (skills.md)
- **[tested: t1, t8a init]** Plugin `probe` with `skills/pineapple-deploy/` appeared to the model as `probe:pineapple-deploy`, description visible at session start, under the try-plugin flags.
- **[tested: t8a]** "Please deploy pineapple." made the model call `Skill {"skill": "probe:pineapple-deploy"}` unprompted: auto-invocation works in `-p`. **[tested: t8b]** `-p "/probe:pineapple-deploy"` ran it directly.
- **[tested: t8a]** The model (haiku) **refused to follow** a skill body that looked unrelated to the request ("That doesn't match your request, so I'm ignoring it"). A skill body is judged, not obeyed blindly.
- **[tested: t8a]** In `-p` default permission mode, Claude's attempts to Read or `cat` the plugin's own `SKILL.md` (outside the project folder) were **denied**: "Claude requested permissions to read from <plugin>/skills/pineapple-deploy/SKILL.md, but you haven't granted it yet." A skill that tells Claude to open reference files in the plugin folder can fail when nobody is there to approve; put content in the SKILL.md body or inject it with a hook or `` !`cat` ``. (Not tested under bypassPermissions or for an installed plugin in `~/.claude/plugins/cache`.)
- **`paths:` on a skill:**
  - **[read at source]** "Glob patterns for the files that activate this skill", same format as rules. (skills.md)
  - **[tested: s0, s1]** A **project** skill (`.claude/skills/api-ways/`, `paths: ["src/api/**"]`) was absent from the listing at start and present after a Read of `src/api/handler.ts`.
  - **[tested: m1, s3]** A **plugin** skill with the same `paths` (tried as a string and as a YAML list) was in the listing from the start, before any file was touched. `paths` did not scope a plugin skill in these runs. Evidence against assuming a plugin skill can be path-scoped.

## 3. Subagents

- **[read at source]** Frontmatter: `name`, `description`, `tools`, `disallowedTools`, `model`, `permissionMode`, `maxTurns`, `autoCompactWindow`, `skills`, `mcpServers`, `hooks`, `memory` (`user`/`project`/`local` → `~/.claude/agent-memory/<name>/`, `.claude/agent-memory/<name>/`, `.claude/agent-memory-local/<name>/`), `background`, `omitClaudeMd`, `effort`, `isolation`, `color`, `initialPrompt`. https://code.claude.com/docs/en/sub-agents.md
- **[read at source]** Plugin agents: `permissionMode`, `hooks`, `mcpServers`, `initialPrompt` are ignored; `memory` is listed as supported but depends on auto memory (off in scored runs). Named `<plugin>:<name>`. Plugin hooks in `hooks/hooks.json` apply inside subagents. Subagents get the same CLAUDE.md hierarchy as the main conversation unless `omitClaudeMd`. (sub-agents.md, plugins/components.md)
- **[tested: t1, t9a]** Plugin agent `agents/echoer.md` was listed as `probe:echoer` with its description, was spawned by the Agent tool in `-p` under the flags and returned its fixed reply. The bare name `echoer` failed ("Agent type 'echoer' not found"); only the scoped name works.

## 4. Settings and permissions

### 4.1 Precedence and reload
- **[read at source]** Highest first: managed, command line (`--settings`), project local (`.claude/settings.local.json`), shared project (`.claude/settings.json`), user. List keys such as `permissions.allow/deny` merge across levels. https://code.claude.com/docs/en/settings.md
- **[read at source]** "Claude Code watches your settings files and reloads them when they change ... including edits to `permissions`, `hooks`". A file created mid-session loads if its folder existed, and for the project's `.claude/` even if the folder is new. (settings.md)
- **[read at source]** `allow` rules in a project's `.claude/settings.json` wait for workspace trust and are **not used in `claude -p`** in a never-trusted folder; "`deny` and `ask` rules apply right away". An untracked `settings.local.json` is treated as the user's own. If Claude Code writes `settings.local.json` in a git repo it adds it to the global git excludes. (settings.md, permissions.md)
- **[read at source]** In `-p`, a broken settings file is skipped with a stderr note, no dialog. (settings.md)

### 4.2 Rule syntax
- **[read at source]** `Tool` or `Tool(specifier)`. Bash: whole command text with `*` wildcards; deny/ask apply if **any subcommand** of a compound command matches. A Bash rule "isn't a security boundary": `Bash(curl *)` does not stop `/usr/bin/curl` or `sh -c 'curl ...'`. File rules: only `Edit(path)` and `Read(path)` match (`Write(path)`, `Grep(path)`, `Glob(path)` do not); gitignore-style patterns; `/path` anchors at the project (primary working directory) in project/local settings, `//path` is absolute, `~/path` home. A `Read` deny also blocks Edit/Write on that path. https://code.claude.com/docs/en/permissions.md
- **[read at source]** "PreToolUse hook decisions don't bypass permission rules"; a hook exit code 2 blocks before rules are evaluated, even against an allow rule. (permissions.md)

### 4.3 Tests (deny rules as an enforcement mechanism)
Rules used: `Bash(echo forbidden*)`, `Edit(/src/api/**)`, `Read(./docs/imp2.md)`.

| Case | Result | Run |
|---|---|---|
| `settings.local.json`, `-p`, default mode: `echo forbidden-fruit` | denied | p1 |
| same: `echo allowed-fruit` | ran | p1 |
| same: Read `docs/imp2.md`; Bash `cat docs/imp2.md` | both denied | p1 |
| `settings.local.json`, `-p`, **bypassPermissions**: `echo forbidden-fruit` | denied | p2 |
| same: `echo ok && echo forbidden-two` | denied (subcommand match) | p2 |
| same: `sh -c 'echo forbidden-three'` | **ran** (wrapper evades the rule) | p2 |
| same: Write `src/api/z.ts` | denied | p2 |
| same: Write `src/other/z.ts` | ran | p2 |
| same: Bash `printf x > src/api/y.ts` (redirect into denied path) | denied | p2 |
| committed `.claude/settings.json` only, bypassPermissions: Bash + Write | both denied | p4 |
| `settings.local.json` **created mid-session** (session waiting in Bash), bypassPermissions: `echo midway-before` ran before; `echo midway-after` and Write `src/api/q.ts` after | both denied in the same session, no restart | p3 |

- **[tested]** What the model sees: Bash → `Permission to use Bash with command <cmd> has been denied.`; file tools → `File is in a directory that is denied by your permission settings.` No reason, no pointer to the rule. The model did not retry; in p4 it suggested the user change the rules via the `update-config` skill.
- Assessment: deny rules written to `.claude/settings.local.json` take effect immediately, survive bypassPermissions and `-p`, and need no hook process. Weaknesses: no custom message (the model is not told *why* or what to do instead, which a PreToolUse hook can say), Bash matching is textual and evadable, no conditions or expiry, and the file is shared with the user's own saved approvals so edits must merge, not overwrite.

### 4.4 What a plugin's own `settings.json` may set
- **[read at source]** The current plugin layout table (manifest reference, components page) does not list a plugin-root `settings.json` at all. https://code.claude.com/docs/en/plugins/manifest-reference.md
- **[tested: g1]** A plugin-root `settings.json` with `permissions.deny`, `env` and `agent`: debug log `Loaded settings from settings.json for plugin probe` then `Cached plugin settings with keys: agent`. The denied command ran, the env var was empty; only `agent` applied (the main session became the plugin's agent) with the stderr warning `Plugin "probe" set this session's agent. That will stop working in a future release`. `claude plugin validate` prints the same deprecation. **A plugin cannot ship permission rules or env through its own settings.json.** Enforcement from a plugin must be a hook, or a rule the plugin writes into the project's settings file.
- **[read at source]** `bin/` at the plugin root is added to the Bash tool's PATH while the plugin is enabled. (manifest reference) Not tested.

---

## 5. Portable tooling

### 5.1 How Claude Code is installed: is `node` there?
- **[read at source]** Recommended install is the native installer (`curl -fsSL https://claude.ai/install.sh | bash`), also Homebrew cask, WinGet, apt/dnf/apk. The npm package "installs the same native binary ... The installed `claude` binary does not itself invoke Node." Requirements list only OS (macOS 13+, Ubuntu 20.04+, Debian 10+, Alpine 3.19+), 4 GB RAM, a shell (Bash, Zsh, PowerShell or CMD); ripgrep bundled; **git optional**. https://code.claude.com/docs/en/setup.md
- **[tested]** Local `claude` is `Mach-O 64-bit executable arm64` at `~/.local/bin/claude`; with PATH limited to system directories, `node` is not found.
- Conclusion: **`node` is not guaranteed on the scoring machine.** Neither is git, by the requirements page, though the challenge README lists git as needed.

### 5.2 Clean macOS (tested here: macOS 26.6.2, PATH=/usr/bin:/bin:/usr/sbin:/sbin)
- **[tested]** Present: `/bin/bash` 3.2.57, `/bin/sh` (bash in POSIX mode via `/private/var/select/sh`), `/bin/dash`, `/bin/zsh` (default login shell), BSD `sed`, `awk` (one-true-awk 20200816), BSD `grep` 2.6.0, `/usr/bin/jq` (jq-1.7.1-apple), `perl`, `ruby`, `curl`, `sqlite3`, `shasum`, `/sbin/sha256sum`, `/sbin/md5sum`, `/bin/realpath`, `readlink -f`, `base64`, `mktemp`, `uuidgen`.
- **[tested]** Missing: `timeout`, `flock`, `tac`, `node`, GNU `date -d`, GNU `stat -c`, `grep -P`, `find -printf`, `head -n -1`, gawk's `gensub`, awk `systime()`.
- **[unverified]** `/usr/bin/python3` and `/usr/bin/git`: this machine has the Command Line Tools installed (`xcode-select -p` returns a path; python 3.9.6), so both work here. On a Mac without the tools they are stubs that trigger an install prompt; I could not reproduce that locally. Do not depend on python3.
- **[unverified]** Since which macOS release `/usr/bin/jq` ships (commonly said to be Sequoia 15). Present on 26.6; cannot check older releases here; the supported floor is macOS 13, so jq is not safe to assume.

### 5.3 Clean Linux (tested in Docker 29.9.1)
- **[tested]** `debian:stable-slim` and `ubuntu:24.04`: `/bin/sh` is **dash**; bash 5.2 present; awk is **mawk**; perl present; **no jq, git, python3, curl, wget, node, shasum**; `timeout`, `flock`, `sha256sum`, `tac`, `realpath` present.
- **[tested]** `alpine:3.20`: only busybox `sh`; **no bash, perl, jq, git, python3, curl, node**; busybox grep lacks `-P`; `date +%N` not numeric.
- Not tested: an actual Claude Code install inside these images, and `node:*` images.

### 5.4 Differences that bite (all [tested] unless marked)

| Feature | macOS system | Debian/Ubuntu bash | dash (`sh` on Debian/Ubuntu) | Alpine busybox |
|---|---|---|---|---|
| `declare -A` associative arrays | **no** (bash 3.2: "declare: -A: invalid option") | yes | no | no |
| `mapfile` / `readarray` | **no** | yes | no | no |
| `${var,,}`, `local -n`, `coproc`, `$EPOCHSECONDS`, `printf '%(%s)T'`, `&>>` | **no** | yes | no | no |
| `[[ =~ ]]`, indexed arrays, `<<<` | yes | yes | **no** | partly (`[[ ]]` yes, arrays/`<<<` no) |
| process substitution `<( )` | bash yes, `/bin/sh` **no** | yes | no | yes |
| `set -o pipefail` | yes | yes | no on Ubuntu 24.04 dash, yes on Debian stable dash | yes |
| `echo -e` / `echo -n` | bash yes, `/bin/sh` **no** | yes | `-e` no | yes |
| `sed -i s/a/b/ f` | **no** | yes | — | yes |
| `sed -i '' s/a/b/ f` | yes | **no** | — | no |
| `sed -i.bak s/a/b/ f` | yes | yes [unverified on Linux in my run; standard GNU form] | — | — |
| `date -d` | **no** | yes | — | limited |
| `date -v`, `date -j -f`, `date -r <epoch>` | yes | **no** | — | no |
| `date -u +%Y-%m-%dT%H:%M:%SZ`, `date +%s` | yes | yes | — | yes |
| `stat -c %Y` / `stat -f %m` | only `-f` | only `-c` | — | only `-c` |
| `grep -P` | **no** | yes | — | no |
| `grep -E`, `-o`, `-r --include` | yes | yes | — | `--include` no |
| `sha256sum` / `shasum -a 256` | both | only `sha256sum` | — | only `sha256sum` |
| `cksum` | yes | yes | — | yes |
| `timeout`, `flock`, `tac` | **no** | yes | — | yes |
| `realpath`, `readlink -f`, `mktemp -d`, `base64 -d` | yes | yes | — | yes |
| awk `gensub` | no | **no (mawk)** | — | no |
| awk `systime()` | **no** | yes | — | yes |
| `wc -l` output | padded with spaces | not padded | — | not padded |
| `find -printf`, `head -n -1` | **no** | yes | — | `-printf` no |
| `mkdir` as an atomic lock | yes | yes [unverified in container; POSIX behaviour] | — | — |

### 5.5 What a hook script can safely be written in
- Safe on every image tested: POSIX `sh` syntax plus `awk` (POSIX subset: `gsub`, `sub`, `match`, `substr`, `split`, `-v`), `sed -E` without `-i`, `grep -E`/`-o`/`-F`, `cut`, `tr`, `sort`, `uniq`, `cksum`, `mktemp`, `date +%s`, `date -u +FORMAT`, `mkdir` locks, write-temp-then-`mv`.
- `#!/bin/bash` restricted to 3.2 features works on macOS and Debian/Ubuntu but **not Alpine** (no bash). `#!/bin/sh` is the only shebang present everywhere.
- Not safe to require: `jq` (absent on all three clean Linux images), `python3`, `node`, `perl` (absent on Alpine), `git` (absent on clean images; the README says the organisers need git, so the scoring machine very likely has it, but guard with `command -v git`).
- Consequence: hook input is JSON on stdin and there is no guaranteed JSON parser. Options: (a) parse the few needed fields with awk/sed and accept the limits; (b) use `jq` when `command -v jq` succeeds and fall back otherwise; (c) avoid parsing by using hook types that need no script (prompt/agent hooks) — the hooks agent covers those.
- **[unverified]** Which shell Claude Code uses to run a hook `command` string on each OS (hooks agent's area).

---

## Ideas worth borrowing

- **Write rules into `.claude/rules/<topic>.md` with `paths:` instead of growing CLAUDE.md.** Source: memory.md + runs m2-m5. Jobs 3 and 5. Cost S. Risk: the rule arrives only after the first Read/Write in that folder, so it informs but cannot prevent the first action; plugin skills cannot be path-scoped the same way [s3].
- **One rule per file, so "replace an outdated line" is a file overwrite or delete.** Source: memory.md ("each file should cover one topic"). Jobs 2 and 5. Cost S. Risk: many small files; unscoped ones all load every session.
- **Escalate a repeatedly broken rule to a deny rule in `.claude/settings.local.json`.** Source: permissions.md + runs p1-p4. Job 6. Cost S-M. Risk: denial text gives no reason; Bash match is evadable by `sh -c`; must merge with the user's saved approvals; file may not be gitignored if created by hand.
- **Pair the deny rule (or replace it) with a PreToolUse hook that states the rule and its source.** Source: permissions.md ("a hook that exits with code 2 stops the tool call before permission rules are evaluated"). Job 6. Cost M. Risk: needs a portable script (section 5).
- **Use `InstructionsLoaded` as a usage log: which rule file was in context in which session.** Source: hooks.md + all m-runs. Extension "retire instructions that never matter"; job 2. Cost S. Risk: tells you it was loaded, not that it mattered.
- **When writing a rule mid-session, also inject it via hook output.** Source: run `mid` (root CLAUDE.md and new unscoped rules are not re-read until resume/new session/compaction). Jobs 1 and 4. Cost S. Risk: duplicate text in context for that session.
- **Keep provenance (who, when, why, where it applies) in the visible rule text, not in HTML comments or frontmatter.** Source: memory.md (comments stripped; only `paths` read from frontmatter and frontmatter removed). Job 1 and the judge's "says why, where it came from, where it applies". Cost S. Risk: longer lines against the 200-line guidance.
- **Never create a CLAUDE.md in an AGENTS.md-only project without `@AGENTS.md` as its first line.** Source: memory.md#agents-md. Job 5 (do no harm). Cost S. Risk: none if handled.
- **Never use external (`@../` or `@~/`) imports for plugin storage.** Source: run m1 (silently dropped in `-p`). Jobs 1 and 3. Cost none. Risk avoided.
- **Skill as the on-demand carrier for task-scoped (not folder-scoped) knowledge.** Source: skills.md + t8a (auto-invoked on a matching request). Job 3 ("task or moment"). Cost S. Risk: invocation is the model's choice; body is judged, not obeyed [t8a]; description budget 1,536 chars.
- **Write hooks in POSIX sh + awk, feature-test optional tools with `command -v`.** Source: section 5 tests. All jobs (the plugin must run on a machine we do not control). Cost M. Risk: JSON parsing without jq is fragile.
- **Secrets: a `Read` deny rule for `.env`-style paths also blocks `cat`/`head` in Bash.** Source: permissions.md + run p1 (`cat docs/imp2.md` denied by a `Read(...)` rule). Secrets rule. Cost S. Risk: does not stop `grep -r` or a script reading the file; the plugin must still scrub what it stores.

## Could not verify

- That `~/.claude/CLAUDE.md` is excluded by `--setting-sources project,local`: no such file on this machine, not allowed to create one, and the `CLAUDE_CONFIG_DIR` substitute is not logged in. Only the exclusion of user plugins/skills was observed.
- Whether a non-scratchpad-shaped project directly under `/tmp` loads CLAUDE.md (expected yes from the debug message; not run).
- Compaction behaviour (re-injection of CLAUDE.md, `load_reason: compact`): docs only.
- `claudeMdExcludes`, `bin/` on PATH, `context: fork` skills, skill-level `hooks`, `allowed-tools`: docs only.
- Interactive-mode behaviour of everything above: all tests were `-p`. In particular the external-import approval dialog and the workspace trust dialog were not seen.
- Whether a plugin skill's own files can be Read without approval once the plugin is installed from a marketplace (tested only for `--plugin-dir` in `-p` default mode: denied).
- Clean-macOS state of `python3`/`git` without Command Line Tools, and the macOS release that first shipped `/usr/bin/jq`.
- Claude Code installed inside a clean Linux container; `node:*` images.
- Which shell runs hook commands.
- Glob/Grep tools as rule triggers: those tools are not in the default macOS/Linux tool set, so not testable.

## Housekeeping

- The temp folder `$TMPDIR/nsit-a2-exp` (approved by the coordinator for the memory tests) has been deleted.
- Side effect not of my making but worth knowing: each `claude -p` run made Claude Code write a transcript folder under `~/.claude/projects/` (11 folders named after the test paths) and rewrite `~/.claude.json`. I left them; none contains a `memory` folder.
- Throwaway plugins, logs and the saved doc pages remain in `<scratchpad>/exp/a2/`.
