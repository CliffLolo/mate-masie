# A1 — Claude Code platform: plugins and hooks, proven by experiment

Researched Sat 5 Dec 2026 on Claude Code **2.1.337**, macOS (Darwin 25.6.0), model for experiments `haiku` (resolved to `claude-haiku-5-5`).

**Tags.** `[tested]` = I ran it, evidence in this file or in the logs. `[docs only]` = read at the official page, not run (URL given). `[unverified]` = could not confirm, reason given.

**How the experiments were run.** A throwaway plugin (`a1probe`) whose `hooks/hooks.json` registers one logging command hook on 22 events, and a throwaway git project. Every run used the try-plugin flags from the project folder:

```
CLAUDE_CODE_DISABLE_AUTO_MEMORY=1 ENABLE_CLAUDEAI_MCP_SERVERS=false \
  claude --setting-sources project,local --plugin-dir <abs plugin path> --model haiku -p "<prompt>" [--output-format json|stream-json --verbose]
```

About 30 headless runs, each $0.001–0.004 at list price (two accidental loops cost about $0.02 each, see section 8).

Evidence on disk (all under `<scratchpad>/exp/a1/`):
- `plugin/` the probe plugin; `ctrl/` per-experiment behaviour scripts; `run.sh` the launcher
- `logs/events.jsonl` every hook stdin payload, in order, with run markers
- `logs/out-<run>.txt` model output per run; `logs/debug-*.txt` debug logs; `logs/env-<Event>.txt` hook environments
- `docs/` the official doc pages as fetched (Markdown)

**Caveats that affect how far the results carry.**
- Everything was run headless (`-p`). Interactive-only behaviour (trust dialog, permission prompts, `/hooks`, `systemMessage` display) is `[docs only]`.
- My shell is itself inside a Claude Code session, so nested-session variables were inherited. Runs marked CLEAN unset them; results did not differ for anything reported here.
- **The scratchpad path blocks CLAUDE.md loading** (section 13). Nothing in this file about CLAUDE.md being in context, or about `InstructionsLoaded`, could be tested in the assigned directory.

---

## 1. Headline answers to the twelve questions

| # | Question | Answer |
|---|---|---|
| 1 | Do plugin hooks fire in `-p` under the try-plugin flags? | Yes, with no trust or approval step: SessionStart, UserPromptSubmit, UserPromptExpansion, PreToolUse, PostToolUse, PostToolUseFailure, PostToolBatch, PermissionRequest, Stop, SubagentStart, SubagentStop, FileChanged, SessionEnd all observed `[tested]`. `InstructionsLoaded` and `CwdChanged` never fired `[tested, see 13]`. |
| 2 | Does SessionStart / UserPromptSubmit output reach the model? | Yes, both plain stdout and `additionalContext` `[tested]`. Cap is 10,000 characters per string; over it the model gets only a ~2,000-character preview `[tested]`. |
| 3 | Does PreToolUse deny block Bash and Write, and does the model see the reason? | Yes for JSON deny and for exit 2 + stderr, in `default`, `acceptEdits`, `dontAsk`, `auto`, `bypassPermissions` and `--dangerously-skip-permissions` `[tested]`. |
| 4 | Failed Bash command? | A separate event, `PostToolUseFailure`, with `error` = `"Exit code N\n<output>"`. PostToolUse does not fire for it. It can add context `[tested]`. |
| 5 | Stop / SessionEnd? | Both fire on `-p` exit. Transcript is readable JSONL. Stop can block and the model continues, also in `-p`. A plugin's SessionEnd hook is killed after about 1.5 s and the plugin cannot raise that `[tested]`. |
| 6 | Env vars, data dir, cwd? | `CLAUDE_PLUGIN_ROOT`, `CLAUDE_PLUGIN_DATA`, `CLAUDE_PROJECT_DIR` set on every event. Data dir is `~/.claude/plugins/data/<name>-inline`, auto-created, writable, persists across sessions, **shared by every project** `[tested]`. Hook cwd follows Claude's `cd` `[tested]`. |
| 7 | Hook failure? | Fail-open everywhere tested: exit 1, invalid JSON, timeout — the session and the tool call continue `[tested]`. |
| 8 | Can a hook call the model? | Yes. `claude -p` from inside a Stop hook: about 3.0 s wall, about $0.00013 with a minimal flag set. `prompt` and `agent` hook types also work from a plugin in `-p` `[tested]`. |
| 9 | Skills and commands with `--plugin-dir`? | Load, namespaced `<plugin>:<name>`, invocable in `-p` by slash and by the model through the Skill tool `[tested]`. |
| 10 | Who is the user? Session id stable? | Hooks get no user field. The transcript and the model's own context carry the account email. `session_id` is stable across `--resume` and `--continue`, new on `--fork-session` `[tested]`. |
| 11 | `claude plugin validate`? | Rejects structural hook errors (exit 1), only warns on unknown events, unknown manifest fields, missing scripts and missing skill frontmatter (exit 0) `[tested]`. |
| 12 | Surprises | See section 13. |

---

## 2. Hook events that exist (Dec 2026)

Source for this whole section: https://code.claude.com/docs/en/hooks `[docs only]` unless marked. 36 events are documented:

SessionStart, Setup, UserPromptSubmit, UserPromptExpansion, PreSkillShellCommand, PreToolUse, PermissionRequest, PermissionDenied, PostToolUse, PostToolUseFailure, PostToolBatch, Notification, MessageDisplay, SubagentStart, SubagentStop, TaskCreated, TaskCompleted, Stop, StopFailure, TeammateIdle, InstructionsLoaded, ConfigChange, CwdChanged, DirectoryAdded, FileChanged, WorktreeCreate, WorktreeRemove, PreCompact, PostCompact, PreModelSwitch, PostModelSwitch, Elicitation, ElicitationResult, SessionEnd.

Cadence: per session (SessionStart, SessionEnd); per turn (UserPromptSubmit, Stop, StopFailure); per tool call (PreToolUse, PostToolUse).

### 2.1 Common stdin fields

| Field | Notes |
|---|---|
| `session_id` | `[tested]` on every event |
| `transcript_path` | `[tested]` `~/.claude/projects/<cwd with / replaced by ->/<session_id>.jsonl` |
| `cwd` | `[tested]` follows Claude's `cd` |
| `hook_event_name` | `[tested]` |
| `prompt_id` | `[tested]` absent on SessionStart, present from the first prompt on |
| `permission_mode` | `[tested]` present on UserPromptSubmit, tool events, Stop; **absent on SessionStart and SessionEnd** |
| `effort` | `[tested]` `{"level":"medium"}` on tool events and Stop |
| `agent_id`, `agent_type` | `[tested]` present only when the hook fires inside a subagent |
| `scratchpad_dir` | `[docs only]`; not present in any of my payloads |

There is no user name, email or account field in any hook payload `[tested]`.

### 2.2 The events a memory plugin would use

| Event | Extra stdin fields | Matcher | What output can do | Default timeout |
|---|---|---|---|---|
| **SessionStart** | `source` (`startup`/`resume`/`clear`/`compact`/`fork`), optional `model`, `agent_type`, `session_title`; on resume/fork also `seconds_since_last_response`, `context_tokens`, `prompt_cache_likely_expired`, `estimated_cache_write_usd` `[tested]` | `source` | Plain stdout or `additionalContext` → context before the first prompt `[tested]`. Also `initialUserMessage`, `sessionTitle`, `watchPaths` `[tested]`, `reloadSkills`. Cannot block. Only `command` and `mcp_tool` types. | 600 s |
| **UserPromptSubmit** | `prompt`, optional `session_title` `[tested]` | none | Plain stdout or `additionalContext` → context alongside the prompt `[tested]`. `decision:"block"` + `reason` rejects the prompt `[tested]`. Cannot rewrite the prompt. Also fires for scheduled tasks and background subagent reports. | **30 s** |
| **UserPromptExpansion** | `expansion_type`, `command_name`, `command_args`, `command_source`, `prompt` `[tested]` | command name | block, `additionalContext` | 600 s |
| **PreToolUse** | `tool_name`, `tool_input`, `tool_use_id` `[tested]`; `mcp_server` for MCP tools | tool name | `hookSpecificOutput.permissionDecision` `allow`/`deny`/`ask`/`defer` + `permissionDecisionReason`; `updatedInput`; `additionalContext` (all `[tested]` except `defer`). Exit 2 + stderr = deny `[tested]`. Precedence across hooks: deny > defer > ask > allow. | 600 s |
| **PermissionRequest** | `tool_name`, `tool_input`, `permission_suggestions` `[tested]` | tool name | `hookSpecificOutput.decision.behavior` `allow`/`deny` (+ `updatedInput`) `[tested allow]`. Exit 2 is not a decision. | 600 s |
| **PostToolUse** | `tool_name`, `tool_input`, `tool_response` (structured object), `tool_use_id`, `duration_ms` `[tested]` | tool name | `additionalContext`; `decision:"block"` + `reason` (adds reason next to the result, tool already ran); `updatedToolOutput`. Exit 2 shows stderr to Claude. | 600 s |
| **PostToolUseFailure** | `tool_name`, `tool_input`, `tool_use_id`, `error`, `is_interrupt`, `duration_ms` `[tested]` | tool name | `additionalContext` `[tested]`. Cannot block. | 600 s |
| **PostToolBatch** | `tool_calls[]` each with `tool_name`, `tool_input`, `tool_use_id`, `tool_response` (the string the model saw) `[tested]` | none | `additionalContext`; `decision:"block"` stops the loop | 600 s |
| **Stop** | `stop_hook_active`, `last_assistant_message`, `background_tasks[]`, `session_crons[]` `[tested]` | none | `decision:"block"` + `reason` keeps Claude working `[tested]`; `additionalContext` also continues the turn. Exit 2 = block. Cap: 8 consecutive blocks. | 600 s |
| **SubagentStart / SubagentStop** | `agent_id`, `agent_type`; Stop also `agent_transcript_path`, `stop_hook_active` `[tested]` | agent type | Start: `additionalContext` only. Stop: as Stop. | 600 s |
| **SessionEnd** | `reason` (`clear`/`resume`/`logout`/`prompt_input_exit`/`other`) `[tested: "other" on -p exit]` | reason | None. JSON output discarded. | **1.5 s budget** |
| **PreCompact / PostCompact** | `trigger` (`manual`/`auto`), `custom_instructions` / `compact_summary` | trigger | PreCompact stdout becomes instructions for the summary; exit 2 blocks compaction | 600 s |
| **InstructionsLoaded** | `file_path`, `memory_type`, `load_reason`, `globs`, `trigger_file_path`, `parent_file_path` | load reason | None (observability only) | 600 s |
| **FileChanged** | `file_path`, `event` (`change`/`add`/`unlink`) `[tested]` | literal filenames to watch | `watchPaths`. Cannot block. Fires whatever wrote the file, including processes outside Claude. | 600 s |
| **CwdChanged** | new cwd | none | `watchPaths`; has `CLAUDE_ENV_FILE` | 600 s |
| **StopFailure** | error type | error type | Output ignored | 600 s |
| **Notification** | `message`, type | notification type | None | 600 s |
| **Setup** | `trigger` | `init`/`maintenance` | None. Fires only with `--init-only`, `-p --init`, `-p --maintenance`. | 600 s |

`[docs only]` for every cell not marked `[tested]`.

### 2.3 Hook handler types and fields

`[docs only]` https://code.claude.com/docs/en/hooks#hook-handler-fields

- Five types: `command`, `http`, `mcp_tool`, `prompt`, `agent`. `command`, `prompt`, `agent` `[tested]` from a plugin.
- `prompt` and `agent` are allowed on: PermissionDenied, PostToolBatch, PostToolUse, PostToolUseFailure, PreToolUse, Stop, SubagentStop, TaskCompleted, TaskCreated, TeammateIdle, UserPromptExpansion, UserPromptSubmit (and `prompt` only on PermissionRequest). Not on SessionStart, SessionEnd, PreCompact, FileChanged, InstructionsLoaded.
- Common fields: `type`, `if`, `timeout` (seconds), `statusMessage`, `once` (skill frontmatter only).
- Command fields: `command`, `args` (exec form, no shell), `async`, `asyncRewake`, `shell`, `onFailure` (`continue`/`block`, v2.1.295+).
- `if` holds exactly one permission rule, such as `Bash(git *)` or `Edit(src/**)`. Evaluated only on PreToolUse, PostToolUse, PostToolUseFailure, PermissionRequest, PermissionDenied, PreSkillShellCommand; on any other event a hook with `if` does not run. The filter is best-effort for Bash.
- Matcher: only letters, digits, `_`, `-`, spaces, `,`, `|` → exact match or list; anything else → unanchored JavaScript regex (`Edit.*` also matches `NotebookEdit`).
- Timeouts: 600 s for `command`/`http`/`mcp_tool`, 30 s for `prompt`, 60 s for `agent`; lowered to 30 s on UserPromptSubmit. `timeout` must be a number, a string fails validation `[tested]`.
- Matching hooks for one event run **in parallel**. The same handler defined in several settings files runs once; a plugin's copy stays separate.
- Async hooks (`async: true`, command only) cannot block or decide; their `additionalContext` arrives on the next turn. In `-p`, async hooks still running at teardown are killed.

### 2.4 Exit codes and output

`[docs only]` https://code.claude.com/docs/en/hooks#exit-code-output, with the tested rows marked.

- Exit 0: success, JSON fields applied. Stderr is never shown to Claude.
- Exit 2: blocking error on events that can block; stderr is the reason `[tested on PreToolUse]`.
- Any other exit code: non-blocking error, the action proceeds `[tested]`.
- Stdout counts as JSON only when it is exactly one JSON object and nothing else. Anything else is plain text or a parse failure.
- `additionalContext`, `systemMessage`, `initialUserMessage` and plain stdout are each capped at **10,000 characters**, measured per string. Over the cap the text is saved to a file and Claude gets the path plus the first 2,000 characters; Claude is not asked to read the file. No setting raises the cap.
- `additionalContext` is wrapped in a system reminder. The docs advise factual statements, not imperative commands, because command-style text can trigger prompt-injection defences.
- On `--resume`, saved context from mid-session hooks is replayed, not re-run; SessionStart hooks run again.
- Universal JSON fields: `continue` (false stops Claude entirely), `stopReason`, `systemMessage` (shown to the user), `suppressOutput` (no effect), `terminalSequence` (ignored in `-p`).

---

## 3. Experiments: hooks firing and context injection (questions 1, 2)

### 3.1 Events fire in headless mode `[tested]`

Run `t1`, prompt "Reply with just the word ok." Logged in order, with no prompt or approval of any kind:

```
SessionStart      {"session_id":"292d5ffe-…","transcript_path":"~/.claude/projects/<slug>/292d5ffe-….jsonl","cwd":"<proj>","hook_event_name":"SessionStart","source":"startup"}
UserPromptSubmit  {…,"prompt_id":"651cf6a3-…","permission_mode":"default","hook_event_name":"UserPromptSubmit","prompt":"Reply with just the word ok."}
Stop              {…,"permission_mode":"default","effort":{"level":"medium"},"hook_event_name":"Stop","stop_hook_active":false,"last_assistant_message":"ok","background_tasks":[],"session_crons":[]}
SessionEnd        {…,"hook_event_name":"SessionEnd","reason":"other"}
```

The stream-json `init` message lists the plugin as `{"name":"a1probe","source":"a1probe@inline"}` `[tested]`.

Interactive sessions hold back settings-file hooks until the workspace trust dialog is accepted; `-p` never shows the dialog and treats the folder as trusted `[docs only]` https://code.claude.com/docs/en/hooks#workspace-trust. Whether the same hold-back applies to `--plugin-dir` plugin hooks in an interactive session is `[unverified]` (no TTY in my environment).

### 3.2 Injected context reaches the model `[tested]`

Run `t2`: SessionStart printed plain text containing one codeword; UserPromptSubmit returned `additionalContext` with another. Asked for both, the model answered `ZEBRA-41 (deploy), MANGO-77 (staging)`.

### 3.3 Size cap `[tested]`

Run `t9c`:
- SessionStart `additionalContext` of about 11,950 characters with codewords at the start and end → the model knew the start codeword and **not** the end one.
- UserPromptSubmit `additionalContext` of about 9,780 characters → the model knew both the start and end codewords.

This matches the documented 10,000-character cap with a 2,000-character preview.

### 3.4 Context from other events `[tested]`

- PreToolUse `additionalContext` with no decision: the tool ran and the model reported the note (run `t12a`). It arrives next to the tool result, so after the call, not before it.
- PostToolUseFailure `additionalContext`: the model reported it (run `t3b`). In the transcript it is rendered as `<system-reminder>PostToolUseFailure:Bash hook additional context: …</system-reminder>`.

---

## 4. Experiments: blocking (question 3)

### 4.1 Deny works and the model sees the reason `[tested]`

Run `t3b` (`--permission-mode bypassPermissions`). Tool results exactly as the model received them:

| Call | Hook output | Tool result seen by the model |
|---|---|---|
| Bash `echo DENYJSON` | JSON `permissionDecision:"deny"` + reason | `PreToolUse:Bash hook error: Blocked by project rule R-17 (reason code GRAPE-5): DENYJSON commands are not allowed here.` |
| Bash `echo DENYEXIT` | exit 2 + stderr | `PreToolUse:Bash hook error: [bash <plugin>/scripts/log.sh PreToolUse]: Blocked by project rule R-18 (reason code LEMON-6): DENYEXIT is forbidden.\n\nThis hook comes from the a1probe@inline plugin.` |
| Write `protected.txt` | JSON deny | `PreToolUse:Write hook error: Blocked by project rule R-19 (reason code PEACH-7): protected files are frozen until the redesign merges.` |

The JSON form gives a cleaner message: exit 2 prefixes the hook's command line and appends the plugin name. The model quoted all three reasons verbatim and did not retry.

### 4.2 Deny holds in every permission mode `[tested]`

Same deny hook, runs `t4*`:

| Mode | Bash deny | Write deny | Un-denied Write `w.txt` |
|---|---|---|---|
| default | blocked | blocked | refused: "Claude requested permissions to write … but you haven't granted it yet." |
| `--dangerously-skip-permissions` | blocked | blocked | written |
| `--permission-mode bypassPermissions` | blocked | blocked | written |
| `--permission-mode acceptEdits` | blocked | blocked | written |
| `--permission-mode dontAsk` | blocked | blocked | refused by dontAsk |
| `--permission-mode auto` | blocked | blocked | written |

Blocked calls are listed in the result's `permission_denials`.

### 4.3 Other decisions `[tested]`, run `t12a` under bypassPermissions

- `permissionDecision:"ask"`: in `-p` nobody can answer, so the call is denied and the model receives the reason as the tool error (`Rule R-30 (code FIG-8): confirm ASKME commands with the user.`). `ask` forced a prompt even under bypassPermissions.
- `permissionDecision:"allow"` + `updatedInput`: the rewritten command ran (`echo REWRITE` produced `rewritten-by-hook-OLIVE-9`). `updatedInput` replaces the whole input object.
- UserPromptSubmit `decision:"block"` in `-p` (run `t13a`): zero turns, exit 0, result text `UserPromptSubmit operation blocked by hook:\n<reason>\n\nOriginal prompt: Say hi.`
- PermissionRequest hook returning `decision.behavior:"allow"` in default-mode `-p` (run `t14`): the Write that would otherwise be refused was performed; a second Write the hook did not approve was refused.

### 4.4 `tool_input` shapes `[tested]`

```
Bash   {"command":"echo DENYJSON","description":"Echo DENYJSON marker"}          (timeout, run_in_background optional)
Write  {"file_path":"<abs>/protected.txt","content":"x"}
Edit   {"file_path":"<abs>/a.txt","old_string":"hello","new_string":"hi","replace_all":false}
Read   {"file_path":"<abs>/sub/s.txt"}                                            (offset, limit optional)
Skill  {"skill":"a1probe:recall"}
Agent  {"description":"…","prompt":"…","subagent_type":"general-purpose"}
```

- `file_path` is always absolute, also when the model was told a relative name `[tested]`.
- **MultiEdit does not exist** in 2.1.337: the session's tool list is Task, Bash, Edit, Read, Write, NotebookEdit, Skill, WebSearch, Monitor, Workflow, ToolSearch and scheduling tools. No MultiEdit, and no Glob or Grep in this build's `-p` tool list `[tested]`. The docs still describe Glob and Grep inputs `[docs only]`.
- PostToolUse `tool_response` is a structured object: Edit gives `filePath`, `oldString`, `newString`, `originalFile`, `structuredPatch`, `userModified`, `replaceAll`; Write gives `type:"create"`, `filePath`, `content`, `structuredPatch`, `originalFile`; Read gives `file.filePath`, `file.content`, `numLines`, `totalLines` `[tested]`.

### 4.5 What a blocked or invalid call fires `[tested]`

- A call denied by a PreToolUse hook fires **neither PostToolUse nor PostToolUseFailure**. Only PostToolBatch sees it, with the denial text as `tool_response`.
- An Edit on a file that does not exist is rejected by tool validation before hooks: **no PreToolUse, no PostToolUseFailure**, only PostToolBatch (`<tool_use_error>File does not exist…`). The docs confirm validation rejections fire neither event https://code.claude.com/docs/en/hooks#posttoolusefailure. A path-based deny hook therefore never sees an Edit to a missing file; a Write to the same path does reach it.

### 4.6 Hooks on subagent tool calls `[tested]`, run `t12b`

A subagent's `echo DENYJSON` hit the same plugin PreToolUse hook and was blocked. The payload carried `"agent_id":"a1dea240a36f7239e","agent_type":"general-purpose"`. Observed order: PreToolUse(Agent) → PostToolUse(Agent, `status:"async_launched"`) → SubagentStart → **Stop** (with the subagent in `background_tasks`) → PreToolUse(Bash, with `agent_id`) → SubagentStop (with `agent_transcript_path`) → **Stop** again. The subagent ran in the background, so Stop fired twice in one `-p` run and the output held two `result` lines.

---

## 5. Experiments: failures (question 4)

Run `t3b`, Bash `ls /nonexistent-dir-xyz` `[tested]`:

```
PostToolUseFailure {"permission_mode":"bypassPermissions","effort":{"level":"medium"},"hook_event_name":"PostToolUseFailure",
  "tool_name":"Bash","tool_input":{"command":"ls /nonexistent-dir-xyz","description":"List a nonexistent directory"},
  "tool_use_id":"toolu_01Nt…","error":"Exit code 1\nls: /nonexistent-dir-xyz: No such file or directory","is_interrupt":false,"duration_ms":90}
```

- PostToolUse did **not** fire for the failed command; PostToolUseFailure did. A plugin that wants both outcomes must register both events.
- There is no separate `exit_code` or `stderr` field. The exit code is the first line of `error` (`Exit code N`), followed by stdout and stderr interleaved. The docs say to key on `tool_name`, `is_interrupt` and that first line, and to treat the rest as display text `[docs only]` https://code.claude.com/docs/en/hooks#posttoolusefailure-input.
- Long strings are middle-truncated with a `... [N characters truncated] ...` marker `[docs only]`.
- PostToolBatch carries the same failure text as `tool_response`.

---

## 6. Experiments: Stop, SessionEnd, transcript (question 5)

### 6.1 Stop can block in `-p` `[tested]`, run `t5a`

Stop hook returned `{"decision":"block","reason":"Project check: before finishing, also state the word PINEAPPLE on its own line."}` when `stop_hook_active` was false. The model received a user message `Stop hook feedback:\n<reason>` and replied `PINEAPPLE`; the run ended with `num_turns: 2`. On the second Stop, `stop_hook_active` was true.

### 6.2 The block cap, and how it fails `[tested]`

A Stop hook whose condition can never be met (an `agent`-type hook checking for a file that does not exist):
- When the model answered each block with text only, the run ended after about 9 rounds (`num_turns: 18`, 91 s, about $0.022): the documented cap of 8 consecutive blocks.
- When the model made a tool call between blocks (it went looking for the hook's definition), the counter reset and the run did not end: I killed it after 23 blocks and more than 2 minutes. The docs state the count "resets each time Claude calls a tool" https://code.claude.com/docs/en/hooks#stop-input.

### 6.3 SessionEnd `[tested]`

- Fires on `-p` exit with `reason:"other"`.
- A hook that loops `sleep 1; echo alive` was killed after one iteration; stderr of the run showed `SessionEnd hook […] failed: Hook cancelled`. That is the 1.5 s budget.
- Setting `"timeout": 20` on the plugin's SessionEnd hook changed nothing (still killed after about 1.5 s). The docs: "Timeouts set on plugin-provided hooks don't raise the budget" https://code.claude.com/docs/en/hooks#sessionend-input.
- Launching with `CLAUDE_CODE_SESSIONEND_HOOKS_TIMEOUT_MS=6000` let it run 5 iterations. A plugin cannot set that for the person running it.
- Surviving the kill, four methods started from the hook, each writing a marker after 6 s:

| Method | Survived? |
|---|---|
| `nohup bash -c … &` | no |
| subshell with `trap '' HUP TERM INT` and `&` | no |
| `python3 subprocess.Popen(…, start_new_session=True)` | **yes** |
| `perl -MPOSIX` fork + `setsid()` + exec | **yes** |

Only a process in a new session outlives the hook. macOS has no `setsid` command, so Python or Perl is the portable route.

### 6.4 Transcript `[tested]`

- `transcript_path` is readable from Stop and SessionEnd hooks. In run `t5a` the copy taken at Stop already held the final assistant message. The docs warn this is not guaranteed and say to use `last_assistant_message` https://code.claude.com/docs/en/hooks#common-input-fields.
- Size: a 9-tool-call session produced 96 lines and 233 KB. Most lines are bookkeeping.
- Line types seen, by `type`: `user`, `assistant`, `attachment`, `system`, plus non-conversation records `session-owner`, `derived-from`, `api-request-route`, `api-request-shape`, `api-request-blob`, `api-request`, `queue-operation`, `data-flow-records`, `atis-latch`, `last-prompt`, `tools-used`, `cost-state`.
- Conversation lines:

```
user prompt     {"type":"user","message":{"role":"user","content":"<prompt text>"},"uuid":…,"parentUuid":null,"promptId":…,"timestamp":"2026-12-05T10:30:39.727Z","permissionMode":…,"cwd":…,"sessionId":…,"gitBranch":"main","version":"2.1.337"}
assistant text  {"type":"assistant","message":{"role":"assistant","model":"claude-haiku-5-5","content":[{"type":"text","text":"…"}],"stop_reason":"end_turn","usage":{…}},"uuid":…,"parentUuid":…,"timestamp":…}
tool call       {"type":"assistant","message":{…,"content":[{"type":"tool_use","id":"toolu_…","name":"Bash","input":{"command":"…","description":"…"}}],"stop_reason":"tool_use"}}
tool result     {"type":"user","message":{"role":"user","content":[{"type":"tool_result","tool_use_id":"toolu_…","content":"<text>","is_error":true}]},"toolUseResult":"Error: …","sourceToolAssistantUUID":…}
hook-denied     same as tool result, plus "toolDenialKind":"permission-rule","permissionDecision":{"decision":"reject","source":"hook","reasonType":"hook","reasonCode":"hook:PreToolUse"}
stop feedback   {"type":"user","isMeta":true,"message":{"role":"user","content":"Stop hook feedback:\n<reason>"},"hookText":…}
hook context    {"type":"attachment","attachment":{"type":"hook_additional_context","content":["…"],"hookName":"PostToolUseFailure:Bash","hookEvent":"PostToolUseFailure","toolUseID":…}}
hook run        {"type":"attachment","attachment":{"type":"hook_success","hookName":…,"stdout":…,"stderr":…,"exitCode":0,"command":…,"durationMs":10}}
```

- One assistant API message is split over several lines, one per content block (`thinking`, `tool_use`, `text`), sharing `message.id`. Thinking text is empty with a signature.
- A real user prompt is a `user` line whose `message.content` is a **string**; tool results are `user` lines whose content is a **list**. That is the reliable way to tell them apart.
- The format is undocumented and carries a `version` field per line; treat it as unstable `[unverified: no schema page found in the docs index]`.

---

## 7. Experiments: environment and storage (question 6)

Variables set inside a plugin command hook `[tested]` (file `logs/env-SessionStart.txt`, filtered to `CLAUDE*`):

```
CLAUDECODE=1
CLAUDE_CODE_CHILD_SESSION=1
CLAUDE_CODE_ENTRYPOINT=sdk-cli
CLAUDE_CODE_SESSION_ID=<same as session_id>
CLAUDE_CODE_SESSION_ATTENDED=0
CLAUDE_CODE_DISABLE_AUTO_MEMORY=1            (inherited from the launch command)
ENABLE_CLAUDEAI_MCP_SERVERS=false             (inherited)
CLAUDE_EFFORT=medium
CLAUDE_PID=<pid>
CLAUDE_PLUGIN_ROOT=<abs plugin dir>
CLAUDE_PLUGIN_DATA=~/.claude/plugins/data/a1probe-inline
CLAUDE_PROJECT_DIR=<abs project dir>
CLAUDE_ENV_FILE=~/.claude/session-env/<session_id>/sessionstart-hook-0.sh    (SessionStart only)
```

- `CLAUDE_ENV_FILE` was present on SessionStart and absent on UserPromptSubmit, Stop and SessionEnd `[tested]`. Docs: available on SessionStart, Setup, CwdChanged, FileChanged.
- The hook inherits the parent shell environment `[docs only]`.
- `CLAUDE_PLUGIN_ROOT` / `CLAUDE_PLUGIN_DATA` are **not** in the environment of Bash-tool commands; in skill and command bodies write `${CLAUDE_PLUGIN_ROOT}` and it is substituted `[docs only]` https://code.claude.com/docs/en/plugins/manifest-reference#environment-variables.

**Data directory** `[tested]`:
- Path `~/.claude/plugins/data/a1probe-inline`. The id is `<plugin name>@inline` under `--plugin-dir`, with non-alphanumerics replaced by `-`. A marketplace install gets a **different** directory, `<name>-<marketplace>` `[docs only]`.
- It existed before my hook touched it, is writable, and a file appended by SessionStart accumulated one line per session across 5 separate runs.
- It is per plugin, per user: **every project shares it**, it sits outside the project, and it is deleted on uninstall unless `--keep-data` `[docs only]`.

**Working directory** `[tested]`, run `t11a`: hooks start in the project root. After the model ran `cd sub`, the next PreToolUse, Stop and SessionEnd hooks had both process cwd and the `cwd` field set to `<proj>/sub`. `CLAUDE_PROJECT_DIR` stays at the root. Always build paths from `CLAUDE_PROJECT_DIR`, never from cwd.

Hooks run with full user permissions, outside the sandbox `[docs only]` https://code.claude.com/docs/en/plugins/security. My hooks wrote files outside the project without any prompt `[tested]`.

---

## 8. Experiments: timeouts and failure (question 7)

Run `t6`, one session with five broken hooks; the session completed normally and the Bash call ran `[tested]`:

| Hook | Fault | Recorded outcome | Effect |
|---|---|---|---|
| SessionStart | prints `{bad json` | `success`; debug log: "starts with { but is not a JSON object, treating as plain text" | none |
| UserPromptSubmit | stderr + exit 1 | `error`, exit 1 | prompt processed |
| PreToolUse, `timeout: 2` | sleeps 5 s then prints a deny | `cancelled`; debug log: "timed out after 2000ms" | **tool call ran**; the late deny was discarded |
| PostToolUse | prints `{"hookSpecificOutput": oops}` | `error`: "looks like a JSON object but is not valid JSON" | none |
| Stop | stderr + exit 1 | `error` | session ended normally |

- A crashing or slow policy hook lets everything through. `"onFailure": "block"` on a command hook turns a failure or timeout into a block `[docs only]` https://code.claude.com/docs/en/hooks#block-the-action-when-a-hook-fails; `claude plugin validate` accepts the field `[tested]`. It has no effect on Stop hooks.
- With `--output-format stream-json --verbose --include-hook-events`, each hook produces `hook_started` and `hook_response` lines with `stdout`, `stderr`, `exit_code`, `outcome` `[tested]`. SessionEnd produces neither.
- `--debug-file <path>` logs one `Hooks: <Event>:<match> [<command>] (plugin <id>) finished with status N (Nms)` line per hook `[tested]`. Logged hook overhead for a bash script: 10–50 ms.

---

## 9. Experiments: calling the model from a hook (question 8)

### 9.1 `claude -p` inside a Stop hook `[tested]`, run `t8`

| Nested command | Wall time | API time | Cost | Context sent |
|---|---|---|---|---|
| `claude -p … --model haiku --output-format json --settings '{"disableAllHooks":true}' --setting-sources "" --no-session-persistence --tools "" --disable-slash-commands --strict-mcp-config --system-prompt "<short>"` | 3.0 s | 1.2 s | $0.00013 | about 600 tokens |
| `claude -p … --model haiku --output-format json` | 3.7 s | 1.3 s | $0.0018 | about 22,000 tokens |

- The nested call used the same login; no API key was involved.
- The nested default call did **not** load the probe plugin: `--plugin-dir` is not inherited. A marketplace-installed plugin would load in the nested call, so a recursion guard is still needed. I used an environment variable set before the nested call and checked at the top of the hook.
- `--bare` is not usable on a subscription login: it reads only `ANTHROPIC_API_KEY` or `apiKeyHelper` `[docs only]`, `claude --help`.
- A synchronous Stop hook that calls the model holds the turn open for those seconds: the outer run took 10 s instead of about 4 s.

### 9.2 `prompt` and `agent` hook types from a plugin `[tested]`, run `t8b`

- PreToolUse `type:"prompt"` with `continueOnBlock: true` and `model: "haiku"`: `echo BANANA` was denied and the model received `PreToolUse:Bash hook error: [<the hook's prompt text>]: The Bash command text contains the word BANANA ("echo BANANA"), which the project rule blocks.` `echo APPLE` ran. **The hook's whole prompt text is shown to the model in the error.**
- Without `continueOnBlock`, a prompt hook's `ok:false` on PreToolUse ends the turn `[docs only]`.
- Stop `type:"agent"`: ran, used Bash to check a file, returned `ok:false`, and the model received `Stop hook feedback:\nAgent hook condition was not met: <reason>`. Each round took about 5 s.
- The agent hook's own tool calls fired the plugin's PreToolUse hook, with `"agent_id":"hook-agent-<uuid>"` and `"permission_mode":"dontAsk"`.
- Prompt and agent hooks return only `{ok, reason}`. They cannot return `additionalContext`, `updatedInput` or `permissionDecision:"ask"` `[docs only]`.

---

## 10. Experiments: skills and commands (question 9)

Plugin files `skills/recall/SKILL.md` and `commands/hello.md` `[tested]`:

- `init` message: `slash_commands` contains `a1probe:hello` and `a1probe:recall`; `skills` contains `a1probe:recall`.
- `claude -p "/a1probe:recall alpha beta"` → the skill body ran. `claude -p "/a1probe:hello gamma"` → `COMMAND-CARROT-13 gamma` (`$ARGUMENTS` substituted).
- Asked in plain words, the model called the Skill tool with `{"skill":"a1probe:recall"}`; the tool result was `Launching skill: a1probe:recall` followed by a user message `Base directory for this skill: <plugin>/skills/recall` and the body.
- A slash invocation fires UserPromptSubmit (with the line as typed) and then UserPromptExpansion: `{"expansion_type":"slash_command","command_name":"a1probe:recall","command_args":"alpha beta","command_source":"plugin","prompt":"/a1probe:recall alpha beta"}`.
- A relative `--plugin-dir ../plugin` worked when launched from the project folder: hooks fired and the command ran.
- The session also listed 15 built-in skills and 6 built-in agent types under the try-plugin flags, so the plugin is not alone in the skill listing.

Plugin components that exist `[docs only]` https://code.claude.com/docs/en/plugins/manifest-reference#standard-layout:

| Component | Default location | Note |
|---|---|---|
| Manifest | `.claude-plugin/plugin.json` | only `name` required |
| Skills | `skills/<name>/SKILL.md` | `[tested]` |
| Commands | `commands/*.md` | `[tested]`; docs prefer skills |
| Agents | `agents/*.md` | |
| Hooks | `hooks/hooks.json` (+ `hooks` manifest key, merged) | `[tested]` |
| MCP servers | `.mcp.json` | tools named `mcp__plugin_<plugin>_<server>__<tool>` |
| LSP servers | `.lsp.json` | |
| Output styles | `output-styles/` | |
| Workflows | `workflows/*.js` | |
| Themes | `themes/` | |
| Monitors | `monitors/monitors.json` | **do not start in `-p`** |
| Executables | `bin/` | on the Bash tool's PATH, after the user's own entries |
| Mods | `modules` key in `hooks/hooks.json` | JavaScript hooks inside Claude Code; hooks run in `-p`, interface does not |

A `CLAUDE.md` at the plugin root is **not** loaded as context, and validate warns about it `[docs only]`.

---

## 11. Experiments: identity and session id (question 10)

- No hook payload names the user `[tested]`.
- `git config user.name` returned an empty string on this machine, globally and in the test repo `[tested]`. It cannot be relied on.
- The transcript holds an `attachment` line of type `session_context` whose `userEmail` text gives the account email, and a `session-owner` line with `accountUuid` and `organizationUuid` `[tested]`. A hook can read these.
- The model has that email in its own context under the try-plugin flags: asked with tools disabled, it answered "User's email address: yes", "User's name: no" `[tested]`, run `t10e`. So the model can attribute a remark to the user's email without any hook.
- Storing that email is storing personal data; the repo's `./check` flags email addresses in `.worklog/`.

Session id `[tested]`, runs `t11a–d`:

| Launch | `session_id` | SessionStart `source` | Transcript file |
|---|---|---|---|
| new | `4dba6e71-…` | `startup` | `4dba6e71-….jsonl` |
| `--resume <id>` | same | `resume` | same file |
| `--continue` | same | `resume` | same file |
| `--resume <id> --fork-session` | new `f72f58cc-…` | `fork` | new file |

On resume and fork, SessionStart also carried `seconds_since_last_response`, `context_tokens`, `prompt_cache_likely_expired`, `estimated_cache_write_usd`. A resumed `-p` run started in permission mode `default`, not the mode of the original run.

---

## 12. Experiments: `claude plugin validate` (question 11)

`[tested]` on 13 throwaway plugin directories (`val/a` … `val/m`):

| Case | Exit | Message |
|---|---|---|
| Events at top level of `hooks.json`, no `"hooks"` wrapper | 1 | "PreToolUse/PermissionRequest is declared at the top level, outside the "hooks" object" |
| Hook entry without `type` | 1 | "Hook entry has no "type"" |
| Unknown hook type | 1 | "Unknown hook type "shellish"" |
| Handler placed directly in the matcher group, no inner `hooks` array | 1 | "Hook matcher "hooks" must be an array of hook entries" |
| `timeout` as a string | 1 | "Invalid command hook (timeout: … expected number, received string)" |
| Invalid JSON in `hooks.json` | 1 | "Invalid JSON syntax … At runtime this breaks the entire plugin load." |
| Manifest name with a space | 1 | "Plugin name cannot contain spaces. Use kebab-case" |
| Manifest without `name` | 1 | "name: Invalid input: expected string" |
| Unknown event name | **0** | warning "unknown hook event; entry ignored at runtime" |
| Unknown manifest field | **0** | warning "Claude Code ignores it at load time" |
| Hook command pointing at a script that does not exist | **0** | only a warning about unquoted `${CLAUDE_PLUGIN_ROOT}` |
| Skill with no frontmatter | **0** | warning "No frontmatter block found" |
| Valid hooks with `if`, `onFailure`, `statusMessage`, `timeout` | 0 | passes |
| Inline `hooks` object in `plugin.json` | 0 | passes |

- It always warns when `author` is missing.
- It prints "plugin directory" findings (missing README, LICENSE, icon) that do **not** change the exit code unless `--profile directory` is passed.
- `--strict` turns warnings into exit 1; `--json` prints a report.
- The repo's `./check` runs plain `claude plugin validate solution` and fails only on a non-zero exit.
- Validate does not check that hook scripts exist or are executable, so a passing plugin can still have hooks that never run.

---

## 13. Surprises that matter (question 12)

1. **CLAUDE.md is not loaded from a scratchpad-shaped path** `[tested]`. Debug log: `[CLAUDE.md] not loading <proj>/CLAUDE.md: it, or what it links to, is in a session's scratchpad, a folder laid out like one (claude/<project>/<session id>/scratchpad or claude/s/<12 digits>/scratchpad …`. The same line appears for `.claude/rules`, `CLAUDE.local.md` and `AGENTS.md`. With tools disabled the model said it had no project instructions. Any experiment about CLAUDE.md or rules run under `<session-tmp>` gives a false negative. For the same reason `InstructionsLoaded` never fired in my runs, from a plugin hook or from a project-settings hook, and stays `[docs only]`.
2. **`CwdChanged` did not fire** when the model ran `cd sub` in a Bash call, although the hook cwd changed afterwards `[tested]`, run `t11a`, one observation.
3. **A plugin's SessionEnd hook has 1.5 s and cannot extend it** (section 6.3).
4. **Blocked and invalid calls skip the Post events** (section 4.5). Counting "how often was this rule broken" from PostToolUse would miss every blocked attempt; PreToolUse or PostToolBatch sees them.
5. **A Stop hook that keeps blocking can run unbounded** when the model makes tool calls between blocks (section 6.2).
6. **`FileChanged` works in `-p`** `[tested]`: SessionStart returned `watchPaths:[<proj>/watched.txt]`; a Bash `echo w1 >> watched.txt` produced `{"hook_event_name":"FileChanged","file_path":"<proj>/watched.txt","event":"change"}`. It also fires for changes made outside Claude `[docs only]`. A matcher lists literal filenames only, no globs.
7. **PostToolUse for Bash can list changed files**: `tool_response.bashEditDiff.changedFiles` (public beta, best effort, auto and bypassPermissions modes or when `bashEditDiffEnabled` is set) `[docs only]` https://code.claude.com/docs/en/hooks#bash.
8. **`@file` mentions bypass PreToolUse**: the file content is inserted with no Read call `[docs only]` https://code.claude.com/docs/en/hooks#pretooluse.
9. **Typing `/skill` bypasses PreToolUse on the Skill tool**; UserPromptExpansion covers that path `[docs only]`.
10. **`claude plugin eval` exists and looks like the scoring description**: each case runs **three times by default**, in a fresh `claude -p` with only the plugin loaded `[docs only]` https://code.claude.com/docs/en/plugin-evals. Under it: a temporary home directory per run (so `CLAUDE_PLUGIN_DATA` does not persist), project `CLAUDE.md` and `.claude/` are not loaded, `max_turns` defaults to 10, and Bash/Write/Edit are removed unless granted with `--allow-tools`. Whether the organizers use it is `[unverified]`; the README says the final round runs as try-plugin does.
11. **Plugin hooks and same-named plugins**: when two enabled plugins share a name, only one registers its hooks; a `--plugin-dir` plugin replaces a same-named installed one `[docs only]` https://code.claude.com/docs/en/plugins/loading#name-conflicts.
12. **A mod can approve a call a PreToolUse hook denied** on machines without managed settings, unless the built-in guard stops it `[docs only]` https://code.claude.com/docs/en/hooks-guide#hooks-and-permission-modes. Not relevant under `--setting-sources project,local` with no mods loaded.
13. **Hooks cannot trigger slash commands or tool calls**; they speak only through stdout, stderr and exit codes `[docs only]` https://code.claude.com/docs/en/hooks-guide#limitations.

---

## Ideas worth borrowing

- **Deny with a JSON reason that names the rule and its source.** Source: section 4.1. Job 6. Cost S. Risk: the reason is the only thing the model sees, so it must say what to do instead; exit 2 adds noise (command line, plugin name).
- **Set `"onFailure": "block"` on the enforcement hook only.** Source: section 8, hooks reference. Job 6. Cost S. Risk: a bug in the hook then blocks every matching call; keep that hook tiny and dependency-free.
- **Inject scoped rules just in time from PreToolUse `additionalContext`, keyed on `tool_input.file_path` (always absolute) or the Bash command.** Source: sections 3.4, 4.4. Job 3. Cost M. Risk: the note arrives with the tool result, after the call ran; for "before" semantics use deny or UserPromptSubmit.
- **Budget SessionStart and UserPromptSubmit context under 10,000 characters per string, most important first.** Source: section 3.3. Jobs 1, 3, 5. Cost S. Risk: silent truncation to a 2,000-character preview.
- **Capture failures from PostToolUseFailure, parsing `Exit code N` from the first line of `error`; add a correction with `additionalContext` on the spot.** Source: section 5. Job 4 and the "repeatedly failing command" extension. Cost S–M. Risk: the rest of `error` is display text, not a stable format; never store it raw (it can contain secrets printed by the command).
- **Count rule violations in PreToolUse or PostToolBatch, not PostToolUse.** Source: section 4.5. Job 6. Cost S. Risk: PostToolBatch `tool_response` can be large.
- **Do end-of-session learning in a detached new-session process started from Stop or SessionEnd, calling `claude -p` with the minimal flag set.** Source: sections 6.3, 9.1. Jobs 1, 2, 4, 5. Cost M. Risk: it outlives the session, so the next session may start before it finishes; needs a lock file and a recursion guard variable; costs model usage on the organizers' account.
- **Use `last_assistant_message` and the hook's own running log instead of parsing the whole transcript.** Source: sections 6.1, 6.4. Job 1. Cost S. Risk: none; the transcript is 2–3 KB per line of bookkeeping and its format is undocumented.
- **If the transcript is parsed, treat a `user` line with string content as a real prompt and list content as tool results.** Source: section 6.4. Job 1. Cost S. Risk: format may change between versions.
- **Keep memory inside the project (`$CLAUDE_PROJECT_DIR/…`), not in `CLAUDE_PLUGIN_DATA`.** Source: section 7, surprise 10. All jobs, and "a model reads what your plugin kept". Cost S. Risk: the data dir is shared across projects, differs between `--plugin-dir` and marketplace installs, and is invisible to anyone reading the repo.
- **Build every path from `CLAUDE_PROJECT_DIR`, never from cwd.** Source: section 7. All jobs. Cost S. Risk: none.
- **Let a PermissionRequest hook approve the plugin's own memory-file edits.** Source: section 4.3. Job 5. Cost S. Risk: approving too broadly; match the exact file paths.
- **Use Stop `decision:"block"` at most once per turn, guarded by `stop_hook_active`, to ask the model to record a decision it just made.** Source: sections 6.1, 6.2. Jobs 1, 4. Cost S. Risk: an unguarded Stop hook can loop without bound; adds a model turn to every stop.
- **Watch memory and instruction files with `watchPaths` + FileChanged to notice outside edits and stale references.** Source: surprise 6. Jobs 2, 5. Cost M. Risk: literal filenames only; untested in interactive mode.
- **Attribute "who said it" from the account email the model already has, falling back to `git config user.name`, and store a non-identifying form.** Source: section 11. Job 1. Cost S. Risk: an email is personal data; git identity may be unset.
- **Ship a `/plugin:name` skill for reviewing and editing what was kept.** Source: section 10. Job 5 and the demo video. Cost S. Risk: none; works in `-p`.
- **Run `claude plugin validate --strict` and a headless smoke run with `--include-hook-events` before hand-in.** Source: sections 8, 12. Hand-in safety. Cost S. Risk: validate does not check that hook scripts exist.
- **Write `claude plugin eval` cases for the six jobs to measure with and without the plugin.** Source: surprise 10. The "replay with/without an instruction" extension. Cost M–L. Risk: its isolation differs from try-plugin (no project CLAUDE.md, temporary home), so results may not transfer.

## Could not verify

- **Interactive-mode behaviour**: whether an interactive session in an untrusted folder holds back `--plugin-dir` plugin hooks until the trust dialog is accepted; how `ask` prompts, `systemMessage` and blocked-prompt messages look. No TTY available.
- **`InstructionsLoaded`** payloads and whether it fires in `-p`: blocked by the scratchpad path rule (surprise 1) and by the instruction to work only in the assigned directory.
- **Whether project CLAUDE.md and `.claude/rules` load under the try-plugin flags** in a normal project path: same reason. The debug line shows the loader considered them, which suggests they would load elsewhere.
- **`CwdChanged`**: did not fire in one observation; not investigated further.
- **PreCompact / PostCompact, StopFailure, Notification, PermissionDenied, Setup, TaskCreated/TaskCompleted, ConfigChange**: registered but never triggered in my runs; docs only.
- **`permissionDecision:"defer"`, `async` / `asyncRewake` hooks, `http` and `mcp_tool` hook types, `updatedToolOutput`, `onFailure:"block"` at runtime**: docs only.
- **Glob and Grep tools**: documented, but absent from the `-p` tool list on 2.1.337; I did not check an interactive session.
- **Transcript JSONL schema**: no official schema page found in https://code.claude.com/docs/llms.txt; the format here is observation only.
- **Whether the organizers score with `claude plugin eval`**: inference from "three tries each"; not stated anywhere I read.
- **Marketplace-installed behaviour** (data dir name, hooks after `/plugin install`): not run; I only used `--plugin-dir`.
