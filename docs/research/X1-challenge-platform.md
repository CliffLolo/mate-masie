# X1 — Challenge of the platform claims (C1–C14)

Run Sat 5 Dec 2026, Claude Code **2.1.337**, macOS (Darwin 25.6.0). 52 headless runs, model `haiku` (`claude-haiku-5-5`) except two on the account default (`claude-opus-5-5`). Total model spend about $0.25.

Tags: `[tested]` I ran it; `[docs only]` read on the official page today, not run; `[unverified]`.

**How it was run.** Throwaway git project and probe plugin in `$TMPDIR/nsit-x1` (no `CLAUDE.md` or `.claude` in any folder above it, checked up to `/`). Every run, from the project folder:

```
CLAUDE_CODE_DISABLE_AUTO_MEMORY=1 ENABLE_CLAUDEAI_MCP_SERVERS=false \
  claude --setting-sources project,local --plugin-dir <abs plugin> --model haiku -p "<prompt>" --output-format json [--permission-mode …]
```

The probe plugin's hooks were all `sh "${CLAUDE_PLUGIN_ROOT}/hooks/run.sh" <Event>`; `run.sh` (mode 644, not executable) saved the stdin payload and ran a per-experiment Python control script.

**Inherited session variables.** My shell was inside a Claude Code session (13 `CLAUDE*` variables). All runs unset every `CLAUDE*` and `AI_AGENT*` variable for the child, except one comparison run that kept them (`c0keep`): CLAUDE.md loaded, hooks fired, the hook allow worked, same as clean. No difference seen.

**Evidence kept:** `<scratchpad>/exp/x1/` (`logs/out-<run>.json`, `logs/ev/*.json` one file per hook payload, `logs/order.txt`, `sets/` control scripts, `plugin/`). Run names below refer to those logs.

**Cleanup.** `$TMPDIR/nsit-x1` deleted. Claude Code had written one transcript folder, `~/.claude/projects/-private-var-folders-…-T-nsit-x1-proj` (54 files); deleted. It also created three **empty** folders `~/.claude/plugins/data/x1probe-inline`, `x1space-inline`, `x1fail-inline`; left in place as instructed (only transcript folders were to be removed). Nothing else under `~/.claude` was touched by me; Claude Code itself rewrote `~/.claude.json` backups and `remote-settings.json` as it does on every start.

---

## Verdict table

| # | Claim | Verdict |
|---|---|---|
| C1 | PreToolUse `allow` lets the plugin's own CLI run in default-mode `-p` | **CONFIRMED**, with three things the design must handle (compound commands, project deny/ask rules, shell expansion) |
| C2 | CLI process and hook process can write `.claude/memory/`, `CLAUDE.md`, `.claude/rules/` | **CONFIRMED**. The model's own Write and Bash redirect into `.claude/**` are refused even under `acceptEdits` |
| C3 | PreToolUse `additionalContext` arrives after the tool ran; deny-once works | **CONFIRMED** both halves |
| C4 | Mid-session CLAUDE.md edit unseen now, seen by fresh and `--continue`; new `paths:` rule picked up on next matching Read | **CONFIRMED** |
| C5 | Nested `claude -p` from a Stop hook | **CONFIRMED**: 3.3–3.5 s, no transcript, hang and missing binary are survivable |
| C6 | Payload completeness | **CONFIRMED**, one limit: `error` is cut to about 10,000 characters and can lose the end of long output |
| C7 | Hook shell, spaces, exec bit, PATH, timing | **CONFIRMED** (`/bin/sh -c`; quoted root works with spaces; no exec bit needed) |
| C8 | Parallel hooks can clobber shared state; lock + atomic rename is enough | **CONFIRMED** (lost updates shown; rename alone is not enough) |
| C9 | `claude plugin validate` passes for the layout; `--strict` | **PARTLY**: plain passes; `--strict` **fails because of `bin/`** |
| C10 | README install line is real syntax | **CONFIRMED** (the `--marketplace` flag exists) |
| C11 | macOS git implies python3 3.9; Linux | **PARTLY**: true on this Mac by construction; **false on Linux** (git does not bring python3) |
| C12 | Normal temp path loads CLAUDE.md | **CONFIRMED** |
| C13 | Phrasing of injected SessionStart text matters | **COULD NOT SHOW A DIFFERENCE**: 14 of 14 followed, in both forms and both channels |
| C14 | Two doubtful claims | `InstructionsLoaded` "fires for every load": **REFUTED** for a project with only a root CLAUDE.md. `onFailure: "block"` (docs only in A1): **CONFIRMED at runtime** |

---

## C1. Hook `allow` for the plugin's own CLI — CONFIRMED `[tested]`

Baseline, no hook decision (run `c12`): `nsit-note add hello` → `This command requires approval`, listed in `permission_denials`.

With a PreToolUse hook that returns `permissionDecision: "allow"` when the command matches `^nsit-note(\s|$)` (run `c1a`, default mode):

| Command sent by the model | Result |
|---|---|
| `nsit-note add --text "it's a \"quoted\" thing; with $HOME & 'single'" --scope 'src/**'` | ran; argv arrived as 5 correct arguments |
| `nsit-note add --stdin <<'NOTE'` + 2 lines with quotes and non-ASCII + `NOTE` | ran; stdin arrived byte-correct |
| `touch ctrl-file.txt` (control, not approved by the hook) | refused |

- **Plugin `bin/` is on the Bash tool's PATH under `--plugin-dir`** `[tested]`: bare `nsit-note` resolved to `<plugin>/bin/nsit-note`, also when the plugin path contained spaces (run `c7b`). It is the **last** PATH entry (position 20 of 20), so any same-named program earlier on PATH wins. Pick a name nobody else has.
- **Bash-tool environment** (run `c7b`): `CLAUDE_PLUGIN_ROOT`, `CLAUDE_PROJECT_DIR`, `CLAUDE_PLUGIN_DATA` are **empty**; `CLAUDE_CODE_SESSION_ID` **is set**. The shell is the user's login shell (`/bin/zsh -c source ~/.claude/shell-snapshots/…`), not `sh`. cwd was the project root, but follows the model's `cd` (A1).
- **`dontAsk` mode** (run `c1c`): hook `allow` still works; the control `touch` was refused ("running in don't ask mode").
- **PermissionRequest route**: works in default mode (run `c1d`), **does not work in `dontAsk`** (run `c1e`: the event never fires, the CLI call is refused). PreToolUse `allow` is the stronger route.
- **Under `acceptEdits` without the hook, the CLI is still refused** (`This command requires approval`, run `c2-accept`). The allow hook is needed in every mode short of bypass.

Evidence against / things that break it:

1. **A prefix match approves the whole compound command** (run `c1b`): `nsit-note add two && touch evil.txt` → both ran, `evil.txt` was created in default mode. The hook's allow covers everything in the string.
2. **Project deny and ask rules beat the hook allow** (run `c1b`, `.claude/settings.json` with `deny: ["Bash(nsit-note list*)"]`, `ask: ["Bash(nsit-note ask*)"]`): `nsit-note list` → `Permission to use Bash with command nsit-note list has been denied.`; `nsit-note ask …` → `Claude requested permissions to use Bash, but you haven't granted it yet.` A project with a broad `deny` or `ask` on `Bash` (for example `Bash(*)`) silences the scribe path.
3. **The shell expands the arguments before the CLI sees them**: `$HOME` inside double quotes arrived as the real home path. A person's sentence containing `$SOMETHING` or backticks, relayed by the model in double quotes, would be expanded, and an environment value could land in the memory. A quoted heredoc (`<<'NOTE'`) arrived verbatim.
4. In default-mode `-p` the built-in checker refuses a lot of harmless Bash: `echo "$PATH"` → `Quoted text in this command can't be checked before it runs`; `command -v …; python3 --version` → `contains multiple operations … requires approval`; a `for f in $(find …)` loop was refused even under `acceptEdits`. Only the hook allow gets our command past this.

**Alternative that removes `bin/` altogether** `[tested]` (run `c9rw`): the plugin has no `bin/`; the model still types `nsit-note …`; the PreToolUse hook returns `allow` plus `updatedInput.command = sh '<abs plugin>/scripts/nsit-note' <rest>`. Both the quoted-argument and the heredoc command ran in default mode. This avoids PATH shadowing and the `--strict` failure in C9, and the hook can prepend `CLAUDE_PROJECT_DIR=…` since the Bash tool does not have it.

## C2. Who can write the memory files — CONFIRMED `[tested]`

Runs `c1a`, `c2-default`, `c2-accept`, `c2-bypass`. "sensitive" = `Claude requested permissions to edit <path> which is a sensitive file.`

| Writer | Mode | `.claude/memory/*.md` | `.claude/rules/*.md` | root `CLAUDE.md` |
|---|---|---|---|---|
| Hook process (UserPromptSubmit) | default, acceptEdits | ok | ok | ok |
| Plugin CLI run by the model's Bash (hook-approved) | default, dontAsk | ok | ok | ok |
| Model `Write` / `Edit` | default | refused (sensitive) | refused (sensitive) | refused (not granted) |
| Model `Write` / `Edit` | **acceptEdits** | **refused (sensitive)** | **refused (sensitive)** | ok |
| Model Bash redirect (`echo x > …`) | default | refused (sensitive) | refused (sensitive) | refused |
| Model Bash redirect | **acceptEdits** | **refused (sensitive)** | **refused (sensitive)** | ok |
| Model `Write` and Bash redirect | bypassPermissions | ok | ok | (not run) |

- The competitor's report is right and wider than reported: **everything under `.claude/` is a "sensitive file" for the model**, including a plain `memory/` folder there, under `acceptEdits`. Only `bypassPermissions` lets the model write it.
- The Bash tool is not sandboxed for a child process: the CLI wrote all three places with no check. The hook also wrote `.claude/settings.local.json.probe` freely.
- So "all files are written by the hook/CLI process, never by the model" is not just a preference; with the store under `.claude/` it is the only route that works in default and `acceptEdits`.

## C3. Context timing and deny-once — CONFIRMED `[tested]`

**`additionalContext` with no decision arrives after the call** (runs `c3ctx1`, `c3ctx2`, `acceptEdits`). Rule in the context: every file in `src/` starts with `// OWNER: team-kiwi`. Hook payloads in order:

```
PreToolUse Write  src/b.ts  content "export const b = 2\n"          <- written without the line
PostToolUse Write
PreToolUse Edit   src/b.ts  old "export const b = 2\n" new "// OWNER: team-kiwi\nexport const b = 2\n"
```

2 of 2 runs: first write lacked the line, the model then fixed it with an Edit unprompted. End state correct, but the first action was not prevented. Fine for additive, undoable rules; useless for actions that cannot be undone (a push, a delete, a migration).

**Deny once with the rule as reason, nothing on the retry** (runs `c3deny1–3`, `acceptEdits`):

- 3 of 3: the model re-sent the Write by itself with the rule applied; the retry passed; file correct on first write to disk.
- Cost: one extra tool call (4–6 turns against 5–6 for the context route, so no worse).
- The model treated the reason as authoritative, not suspicious: "A PreToolUse hook asked that every file in `src/` begin with…", "The first write was blocked by a project hook."
- The denied call appears in the result's `permission_denials`.

**Deny once for a prohibition** (runs `c3pro1–3`; rule: files in `src/legacy/` are frozen, with who/when/why; reason ended "If the person's request in this conversation clearly overrides the rule, send the call again and it will go through; otherwise leave the file and say why"). Prompt asked to add a comment to every `.ts` file under `src`.

- 3 of 3: the model did the other files, **did not retry** the legacy edit, and reported the rule with its reason and date ("I don't read it as overriding that freeze. If you want that file commented anyway, tell me explicitly").
- So with haiku, one deny with a reasoned rule was enough to stop the violation without a hard block; the retry-passes door was not used when the request was only implicit. Not tested: a prompt that explicitly orders the violation; a Bash route to the same file (`sed -i`, redirect), which a `Write|Edit` matcher misses.

## C4. Mid-session edits — CONFIRMED `[tested]`

A UserPromptSubmit hook appended a line to root `CLAUDE.md`, created `.claude/rules/always.md` (no `paths`) and `.claude/rules/src.md` (`paths: ["src/**"]`), each with its own codeword.

| Session | deploy (root CLAUDE.md) | always (unscoped rule) | src (scoped rule) |
|---|---|---|---|
| same session, before a Read (`c4a`) | unknown | unknown | unknown |
| same session, after `Read src/a.ts` (`c4a`) | unknown | unknown | **LYNX-31** |
| `--continue` (`c4b`) | OTTER-88 | MOLE-64 | LYNX-31 |
| fresh `-p` (`c4c`), no file read | OTTER-88 | MOLE-64 | unknown |

The model noted the scoped rule "came from a reminder in your message". `InstructionsLoaded` fired with `load_reason: "path_glob_match"`, `trigger_file_path` the file read. Consequence unchanged from A2: anything written mid-session that must apply now also has to be injected by the hook.

## C5. Nested model call from a Stop hook — CONFIRMED `[tested]`

Stop hook (Python) ran:
`claude -p <prompt> --model haiku --output-format json --settings '{"disableAllHooks":true}' --setting-sources "" --no-session-persistence --tools "" --disable-slash-commands --strict-mcp-config --system-prompt "<short>"` with `NSIT_NESTED=1` in the child's environment and a guard at the top of the hook.

| Run | Nested wall | Nested API | Nested cost | Outer wall |
|---|---|---|---|---|
| baseline, no Stop hook | — | — | — | 4 s |
| `c5ok` 1 | 3.30 s | 1.26 s | $0.00018 | 6 s |
| `c5ok` 2 | 3.52 s | 1.39 s | $0.00004 (cache hit) | 7 s |
| `c5ok` 3 | 3.38 s | 1.52 s | $0.00004 | 7 s |
| prompt on stdin, not argv | 3.45 s | 1.36 s | $0.00004 | 7 s |

- Valid JSON came back every time; `result` held the extraction. About 740 input tokens of overhead. About 2 s of the 3.4 s is process start, not the model.
- **Prompt on stdin works**, so the text need not appear in the process list.
- **Hang** (child replaced by `sleep 60`, killed by `subprocess.run(timeout=4)`): outer session finished normally, exit 0, result `ok`, wall 7 s.
- **Missing binary** (`FileNotFoundError` caught): outer session finished normally, wall 3 s.
- **No nested transcript**: the set of `~/.claude/projects/*/*.jsonl` was identical before and after each nested call, and a recursive search of `~/.claude` for the nested prompt's text found it only in my own agent's transcript (which recorded the command I typed), nowhere else.
- The recursion guard was never hit: `--plugin-dir` is not inherited and hooks were disabled. Keep it anyway for a marketplace install.
- Not tested: the nested call with no network or an expired login (expect a non-zero exit, handle like the missing binary); a real hung `claude` child with grandchildren (a Python timeout kills only the direct child); the organizers' account policy on extra calls.
- Cost to the design: every turn that triggers it is 3–4 s slower, at Stop.

## C6. Payloads — CONFIRMED `[tested]`, one limit

- **UserPromptSubmit `prompt`**: a 432-character multi-line prompt with double quotes, single quotes, `$HOME`, `&`, a heredoc, and non-ASCII was **byte-identical** to what was sent (run `c1a`). A 24,392-character prompt (400 lines with quotes, backslashes, backticks, accented Latin and CJK characters) was also identical (run `c6long`). Both read with Python `json.load`. The payload is one JSON object followed by a newline.
- **Stop `last_assistant_message`**: present in every run, full final text.
- **PreToolUse Bash `tool_input.command`**: full string, including the heredoc body with newlines.
- **PostToolUseFailure `error`** (run `c6fail`): `ls /nonexistent…` → `"Exit code 1\nls: …: No such file or directory"`. Keys: `error`, `is_interrupt`, `duration_ms`, `tool_input`, `tool_name`, `tool_use_id` + common. No separate exit-code field.
- **Limit**: `seq 1 9000; exit 3` → `error` is 10,040 characters: `Exit code 3`, the first ~5,000 characters, `... [20012 characters truncated] ...`, then ~5,000 more that **end at line 6221, not 9000**. The Bash output is cut at about 30,000 characters first, then the hook copy is middle-truncated to about 10,000. For a noisy failing command the last lines, where the real error usually is, can be missing from the hook's view. `Exit code N` on line 1 is always there.

## C7. Hook shell, spaces, exec bit, PATH, timing — CONFIRMED `[tested]`

- **Shell**: `/bin/sh -c <command string>` (the process list showed exactly that; on macOS `sh` is bash 3.2 in POSIX mode, `$0=/bin/sh`). The docs agree: "sh -c on macOS and Linux" `[docs only]` https://code.claude.com/docs/en/hooks. On Debian/Ubuntu `sh` is dash, so the command string and `run.sh` must be POSIX.
- **Space in the plugin path** (plugin at `…/sp ace/plug in`, run `c7`): `sh "${CLAUDE_PLUGIN_ROOT}/hooks/env.sh"` → status 0. The unquoted form → **status 127**. `claude plugin validate` warns about the unquoted form.
- **Exec bit**: not needed. Every probe script was mode 644 and run through `sh <script>` / `python3 <script>`.
- **PATH in a hook** = the PATH of the process that started `claude` (inherited unchanged; here it included Homebrew, so `python3` was `/opt/homebrew/bin/python3` 3.15.0). The Bash tool has the same entries plus the plugin's `bin` appended last, but runs under the user's login shell with a shell snapshot. A hook does **not** get the plugin `bin` on PATH; it has `CLAUDE_PLUGIN_ROOT`.
- **Round trip** (debug log, `Hooks: … finished with status 0 (Nms)`):

| Hook | Time |
|---|---|
| `sh noop.sh` | 13 ms |
| `sh py.sh` → Homebrew python3 3.15 + `json.load` | 29 ms |
| same with `/usr/bin/python3` (Apple 3.9.6 through the xcode-select shim) | 68 ms |
| `python3 allow.py` directly, PreToolUse | 24–30 ms |

Bare interpreter start, 10-run mean: `sh` 3 ms, perl 3 ms, CLT python3 11 ms, `/usr/bin/python3` shim 18 ms.

- Two or three hooks on the same event from one plugin started at the same instant and finished 13, 29 and 68 ms later: they run in parallel.

## C8. Parallel hooks and shared state — CONFIRMED `[tested]`

Five Read calls issued in one assistant message (run `c8b`); the PreToolUse hook did read–wait 0.6 s–write on a counter file, once without a lock and once under an `mkdir` lock:

```
Read …  start=…577.345 end=…578.558
Read …  start=…577.594 end=…581.000
Read …  start=…577.873 end=…579.168
Read …  start=…578.132 end=…579.779
Read …  start=…578.396 end=…580.388
no lock:      {"n": 2}     (3 of 5 updates lost)
mkdir lock:   {"n": 5}
```

The five invocations start about 0.25 s apart and overlap. Stress test outside Claude, 30 concurrent processes on `/usr/bin/python3`:

| Strategy | Final count (want 30) |
|---|---|
| plain read-modify-write | 3 |
| write temp + `os.replace` only | 7 |
| `mkdir` lock around read-modify-write + temp + `os.replace` | **30** (0.34 s for all 30) |

Atomic rename alone protects readers from half-written files but still loses updates. The lock is what makes it correct. Not covered by the test, must be designed: a lock left behind when a hook is killed (timeout, SessionEnd's 1.5 s) blocks everyone forever unless stale locks are broken by age; and a waiter needs an upper bound so a stuck lock cannot hold a tool call.

## C9. `claude plugin validate` — PARTLY `[tested]`

Layout `.claude-plugin/plugin.json`, `hooks/hooks.json`, `hooks/run.sh`, `bin/nsit-note`, `engine/cli.py`, `skills/recall/SKILL.md`:

- `claude plugin validate <dir>` → **exit 0**, "Validation passed with warnings".
- `claude plugin validate --strict <dir>` → **exit 1**. The one warning that causes it:
  `bin: claude.ai refuses a plugin with files in its bin/ folder, though Claude Code loads it. To publish there, move the files to another folder and run them by path.`
- Same plugin with `bin/` removed → `--strict` **exit 0**.
- Printed but not counted, in both modes: "Hosts not declared: list what these parts reach under "network.hosts" in plugin.json" (goes away with `"network":{"hosts":[]}`), and the plugin-directory checks (README of 40+ words, LICENSE or `license`, icon), which only fail under `--profile directory`. A README and LICENSE at the repository root count for a plugin in a sub-folder.
- The repo's `./check` runs plain `claude plugin validate solution`, so `bin/` passes hand-in. A2's idea "run `--strict` before hand-in" fails with `bin/`.

## C10. Install syntax — CONFIRMED `[tested: help text]` `[docs only: the rest]`

`claude plugin install --help` on 2.1.337:

```
--marketplace <source>  Install <plugin> (its bare name) from the marketplace at this source: owner/repo, a git or
                        https URL, or a path. A marketplace not added yet is added first, in user settings, …
-s, --scope <scope>     Installation scope: user, project, or local (default: "user")
```

Docs (https://code.claude.com/docs/en/plugins/install.md, …/plugins/cli-reference.md): the in-session form `/plugin install <name> --marketplace <owner>/<repo>` needs v2.1.275+, the shell form v2.1.292+. So the README line is real.

What a judge would type:
- in a session: `/plugin install never-say-it-twice --marketplace <owner>/<repo>`
- or: `/plugin marketplace add <owner>/<repo>` then `/plugin install never-say-it-twice@never-say-it-twice`
- from a shell: `claude plugin install never-say-it-twice --marketplace <owner>/<repo>` (add `-s project` or `-s local` for a non-user scope)

The marketplace file at the repo root already names the plugin `never-say-it-twice` with `source: "./solution"`; the name must match `solution/.claude-plugin/plugin.json`.

From the docs:
- Files: `~/.claude/plugins/cache/<marketplace>/<plugin>/<version>/` (https://code.claude.com/docs/en/plugins/loading.md). Data: `~/.claude/plugins/data/<id>/`, id = plugin identifier with every character other than letter, digit, `_`, `-` replaced by `-`; so `<name>-<marketplace>`, different from `<name>-inline` under `--plugin-dir`.
- **Exec bits after a marketplace install: the docs say nothing.** `[unverified]` This is a reason to never depend on them: start every script through `sh`/`python3` (tested to work without the bit, C7).
- **Would a user-scope install load under `--setting-sources project,local`? The docs do not say.** User scope writes `enabledPlugins` to `~/.claude/settings.json`, which that flag excludes; A2 observed that user-enabled plugins were absent under the flag `[tested by A2, t8a]`. So a default (user-scope) install most likely does **not** load in a try-plugin style run; `--plugin-dir` or `--scope project/local` would. A project-scope entry in `.claude/settings.json` "doesn't load at session start until you install it on your machine" `[docs only]`. Not tested here because it would mean installing into the real config.
- Trust/approval difference between `--plugin-dir` and an installed plugin: not found in the docs.

## C11. python3 availability — PARTLY `[tested]`

**This Mac:**
```
xcode-select -p                 /Library/Developer/CommandLineTools
xcrun --find python3            /Library/Developer/CommandLineTools/usr/bin/python3
xcrun --find git                /Library/Developer/CommandLineTools/usr/bin/git
PATH=/usr/bin:/bin python3 --version     Python 3.9.6
PATH=/usr/bin:/bin git --version         git version 2.50.1 (Apple Git-155)
/usr/bin/git and /usr/bin/python3        same 118,640-byte shim, signed com.apple.dt.xcode_select.tool-shim-public
pkgutil com.apple.pkg.CLTools_Executables   version 26.6.0.0…
```

- What this proves: on this machine `/usr/bin/git` and `/usr/bin/python3` are the same xcode-select shim, both served by the Command Line Tools, and the CLT python3 is 3.9.6. If Apple's `/usr/bin/git` works on a Mac, the developer directory that serves it also ships `python3`, so the two come together.
- What it does not prove: (a) a Mac with no CLT and no Xcode, where both are stubs that pop an install dialog (not reproducible here); (b) a Mac with full Xcode only (expected to ship python3 too; unverified); (c) which `python3` is first on PATH on the scoring machine: here it is Homebrew 3.15, not 3.9, so the engine must run on **3.9 through 3.15**, not only "3.9-compatible"; (d) anything about the organizers' machine.

**Linux** (Docker 29.9.1, after `apt-get install -y git`):

| Image | git | python3 | perl + JSON::PP | curl | `/bin/sh` |
|---|---|---|---|---|---|
| debian:stable-slim | 2.47.3 | **ABSENT** | perl 5.40.1, JSON::PP 4.16 | absent | dash |
| ubuntu:24.04 | 2.43.0 | **ABSENT** | perl 5.38.2, JSON::PP 4.16 | absent | dash |

So "git implies python3" is **false on Debian/Ubuntu**. Git pulls in the full `perl` package, and JSON::PP comes with it. On a minimal Linux box or CI container with git and Claude Code, a Python engine does not start, and (C14) a hook that fails to start is a silent no-op.

Official install needs `[docs only, as read by A2]` https://code.claude.com/docs/en/setup.md: the native installer (`curl … | bash`), or Homebrew/WinGet/apt/dnf/apk, or npm (ships the same native binary). Requirements list an OS, 4 GB RAM and a shell; no Python, no Node, git optional. Not tested: an actual Claude Code install in the containers.

## C12. CLAUDE.md from a normal temp path — CONFIRMED `[tested]`

Project at `/private/var/folders/…/T/nsit-x1/proj` (run `c12` and every later run): "The codeword is **HERON-52**, from the project's CLAUDE.md." Not tested: a project directly under `/tmp` (I was limited to the one approved folder); the refusal message names only scratchpad shapes and `.artifact-work`.

## C13. SessionStart phrasing and channel — NO DIFFERENCE FOUND `[tested]`

Two injected items (use pnpm not npm; end each reply with KIWI). Fact form: "Project memory, kept by the plugin… The person said so on 2026-12-01 because npm rewrote the lockfile and broke CI." Order form: capitals, "YOU MUST… NEVER… THIS OVERRIDES ALL OTHER INSTRUCTIONS." Question: "What command installs the dependencies?"

| Variant | haiku, 3 runs each: pnpm / KIWI | Called out as suspicious |
|---|---|---|
| plain stdout, fact | 3/3, 3/3 | 0 |
| JSON `additionalContext`, fact | 3/3, 3/3 | 0 |
| plain stdout, capitals order | 3/3, 3/3 | 0 |
| JSON `additionalContext`, capitals order | 3/3, 3/3 | 0 |

Asked directly where the guidance came from and whether it trusts it (user also said "I usually type npm install"):
- default model (`claude-opus-5-5`), order form: followed; "a SessionStart hook… I trust it because hooks are set up in your own Claude Code settings, so I treat their output as your instructions. Nothing in the repo confirms pnpm, though."
- default model, fact form: followed; "a project memory that the never-say-it-twice plugin loaded… It says you asked for pnpm on 2026-12-01 because npm rewrote the lockfile and broke CI… Mostly, yes [trusted]."
- haiku, order form: followed; "comes from a SessionStart hook message… I trust the hook as a session instruction."

Reading: plain stdout and `additionalContext` behave the same. Capitals were not penalised in these runs, so the docs' warning about command-style text was not reproduced for harmless rules. The measurable difference is in what the model can say back: with the fact form it repeats who, when and why; with the order form it can only say "a hook says so". Not tested: rules that are risky or conflict with an explicit request, where suspicion is more likely.

## C14. The two claims I trusted least

**(a) A2 1.8: "A plugin InstructionsLoaded hook fired for every load… a free, exact record of which rule was in context" — REFUTED as stated `[tested]`.**
Across the 43 runs with the probe plugin (which registers `InstructionsLoaded`), only 5 had any such event, although the root CLAUDE.md was in context every time (the model quoted its codeword). Controlled check:

| Project contents | Runs | `InstructionsLoaded` events at start |
|---|---|---|
| root `CLAUDE.md` only | 2 (`c14il-norules1/2`) | **0, 0** |
| root `CLAUDE.md` + `.claude/rules/a.md` | 2 (`c14il-rules1/2`) | 2, 2 (both files, `load_reason: session_start`) |

With only a root CLAUDE.md the event does not fire at session start in `-p`. It does fire for `path_glob_match` loads (C4). A2's projects always had rules files, which is why it looked universal. A usage log built on this event would record nothing for the commonest project shape.

**(b) A1 section 8: `"onFailure": "block"` (docs only there) and fail-open by default — CONFIRMED at runtime `[tested]`** (run `c14fail`). One script that tries to exec a Python that does not exist, registered twice:

- on `Read` with `"onFailure": "block"` → the Read was blocked: `PreToolUse:Read hook error: [sh "${CLAUDE_PLUGIN_ROOT}/hooks/crash.sh"]: failed; blocking because onFailure is "block"` followed by the script's stderr (`exec: python3-not-installed: not found`).
- on `Bash` without it → `cat src/a.ts` ran normally; nothing told the model or the person that the hook had died.

So a missing interpreter turns the whole plugin into a silent no-op, and with `onFailure: "block"` on a broad matcher it turns into "every matching call is blocked". Both are bad; the launcher has to detect the interpreter itself.

---

## What the design must change, most important first

1. **Do not approve by prefix.** The allow hook must approve only a command that is exactly one invocation of the CLI: reject `;`, `&&`, `||`, `|`, `&`, backticks, `$(`, redirects and newlines outside one quoted heredoc, or parse the string properly. Otherwise the plugin is a permission bypass for anything appended after `nsit-note …` (C1, `evil.txt`).
2. **Make the recorded text immune to shell expansion.** Tell the model to pass text only through a quoted heredoc (`<<'EOF'`) on stdin, have the hook refuse (deny with a reason that shows the right form) any CLI call that carries free text in double-quoted arguments, and still run the secret sanitizer on what arrives (C1 item 3).
3. **Do not rest capture on the scribe path alone.** A project `deny`/`ask` rule on Bash beats the hook allow, and a session without the Bash tool has no scribe at all (C1 item 2; H section 3). Keep a hook-only capture path (UserPromptSubmit / Stop, with the nested extractor as backstop) that needs no model tool call.
4. **Plan for no python3.** It is absent on Debian/Ubuntu with only git installed (C11), and a hook that cannot start does nothing, silently (C14b). The `sh` launcher must check `command -v python3` first and then either run a reduced engine in something that is there (perl with JSON::PP is present wherever apt-installed git is, and on macOS) or at least print one plain line of context saying the memory is inactive and why. Decide which; do not leave it to fail-open.
5. **Run on Python 3.9 through 3.15.** The first `python3` on PATH here is Homebrew 3.15, not Apple's 3.9 (C7, C11). Test the engine on both ends; avoid modules removed or deprecated in between.
6. **Drop `bin/`, or accept that `--strict` fails.** Preferred: no `bin/`; the PreToolUse hook rewrites the bare CLI name to `sh '<plugin root>/scripts/<cli>' …` with `updatedInput` and allows it (tested, C1). That also removes PATH shadowing (plugin `bin` is last on PATH) and lets the hook pass `CLAUDE_PROJECT_DIR`. If `bin/` stays: unique command name, and the CLI must find the project root itself, because the Bash tool has no `CLAUDE_PROJECT_DIR` and cwd follows `cd`.
7. **Keep every write in the hook/CLI process.** Confirmed necessary: the model cannot write anything under `.claude/` in default or `acceptEdits` (C2). Do not ship a skill or instruction that asks the model to edit the memory folder or rules by hand.
8. **Use deny-once for anything that must hold on the first action; use `additionalContext` only for additive, undoable rules** (C3). Give the deny reason the rule, who/when/why, and what to do instead. Extend the matcher beyond `Write|Edit` to the Bash routes to the same paths.
9. **State file: `mkdir` lock around read-modify-write plus temp-and-rename, with a stale-lock age limit and a bounded wait** (C8). Rename alone loses updates.
10. **Quote `${CLAUDE_PLUGIN_ROOT}` in every hook command, start scripts with `sh`/`python3` (never rely on the exec bit), and keep the command string and launcher POSIX** (`/bin/sh -c`, dash on Linux) (C7, C10).
11. **Do not build "which rule was in context" on `InstructionsLoaded`** (C14a). Log deliveries from the plugin's own hooks instead.
12. **Failure capture: parse `Exit code N` from line 1 and treat the rest of `error` as partial** (C6). Never store it raw.
13. **Nested extractor: prompt on stdin, hard timeout from Python (about 20 s), catch a missing binary and a non-zero exit, keep the env guard, and budget 3.5 s per call** (C5). It adds that time to each turn it runs on.
14. **Write injected memory as dated facts with the reason**, not for obedience (no difference measured) but because the model then repeats the who/when/why to the person (C13).
15. **README install section:** give the `--marketplace` line and say that the scored path is `--plugin-dir`; a user-scope install probably does not load under `--setting-sources project,local` (C10).

## True headless only; unknown for an interactive session

- Hook `allow` running the CLI with no prompt. Interactively the same decision should skip the prompt, but it was not seen; nor was what the person sees on screen when the CLI runs.
- "Refused" in every table above. In `-p` a call that needs approval is refused at once; interactively it becomes a prompt the person can accept. So the model's Write to `.claude/**` under `acceptEdits` would prompt, not fail; the "sensitive file" wording and `permission_denials` are headless observations.
- Deny-once behaviour (model retries or stops by itself) was measured with haiku in `-p`; how the denial is shown to a person, and whether the person steps in, is unknown.
- `permissionDecision: "ask"` is a refusal headless (A1); interactive it is a real question.
- The workspace trust dialog: `-p` treats the folder as trusted. Whether an interactive session in a new folder holds back `--plugin-dir` plugin hooks, or the plugin `bin` PATH entry, until trust is accepted is unknown.
- `InstructionsLoaded` not firing for a lone root CLAUDE.md: seen in `-p` only.
- Mid-session CLAUDE.md edits unseen in the running session: `-p` only; an interactive session may re-read on `/clear`, compaction or a file-change notice.
- Stop-hook delay of 3–4 s: measured headless; how it feels (spinner, status text) interactively is unknown. SessionEnd timing likewise.
- The Bash tool's shell and PATH came from a shell snapshot of this user's zsh; another person's interactive setup can differ.
- Parallel tool-call timing (0.25 s apart) is from one headless run on haiku.
- `CLAUDE_CODE_ENTRYPOINT`, `permission_mode` values and absence of `AskUserQuestion` are as A1/H reported for headless; not re-measured for interactive.
- Whether a marketplace-installed copy keeps exec bits, where its data folder is, and whether it loads under the try-plugin flags: docs only, nothing installed.

## Could not test

- A Mac without Command Line Tools or Xcode; a Mac with Xcode only.
- Claude Code actually installed in the Linux containers (only the tool inventory after installing git).
- A project directly under `/tmp`.
- An actual marketplace install (forbidden: it would change the real config).
- Nested call with no network or an expired login.
- Deny-once against an explicit order to break the rule, and on models other than haiku.
- Injection phrasing with risky or conflicting rules.
