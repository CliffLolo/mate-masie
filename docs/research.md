# Research findings

Written Sat 5 Dec 2026, about 93 hours before the deadline (Wed 9 Dec 2026, 09:00 CET). Claude Code 2.1.337 on macOS.

This file is the synthesis. The full notes per area, with every experiment log and link, are in [`docs/research/`](research/README.md). Twelve helper agents did the reading and testing; two more re-checked the claims the design rests on. I read the platform, Proxify, harness and competitor notes in full and the others through their summaries and ideas lists.

**Tags.** `[tested]` we ran it. `[read at source]` a primary source was opened and not run; a link follows. `[unverified]` could not be confirmed; the reason is given. `[inference]` is our reasoning from evidence, not a fact.

**Kit status.** `git fetch upstream` on 5 Dec: `upstream/main` is `dea90b7`, the same commit as this clone. The organizers have not changed the kit. `[tested]`

---

## 0. How an entry is scored, and what earns a zero

Sources: `README.md` in this repo and `docs/challenge-page.md`. All `[read at source]`.

| What | The line relied on |
|---|---|
| Scoring is automatic and the same for everyone | "We score every entry automatically, the same way. Your plugin plays unseen versions of the scenarios, three tries each, then a longer project from start to end." (challenge page) |
| Six jobs are the criteria | "Your plugin is scored on these six jobs." (README) |
| A model reads what was kept | "A model then reads what your plugin kept and checks that it says why, where it came from, and where it applies." (challenge page) |
| How it is run | "`try-plugin` loads your plugin and the project's own `CLAUDE.md` and settings, and leaves out your own ... That's how we run your plugin in the final round." (README). The script's own comment says "close to how we run your plugin in the final round". |
| Unseen project, their account | "on a project you haven't seen, on our account" (README) |
| Changes are accepted | "Your plugin may edit `CLAUDE.md`. In the final round, the person accepts every change your plugin proposes." (README) |
| What is scored | "We score your repo's main branch as it stands at the submission deadline." (README) |
| **Zero** | "**Never keep a secret.** If anything your plugin keeps between sessions holds a secret (an `.env` value, a key, a token), that try scores 0." (README) |
| Extensions | "Extensions don't add points, but if two shortlisted entries are tied, the one with more extensions wins." (README) |
| Gates | "Run `./check` and fix every FAIL"; "We read every entry before we run it"; "no obfuscation, and explain any network call"; "don't squash, rebase or force-push"; "Keep the Work log section of `CLAUDE.md` as it came." (README) |

In my own words: each scenario is played three times and each play is scored on whether the plugin did the job; a model then grades the kept material for reason, origin and scope; any secret in anything the plugin leaves on disk zeroes that play. Nothing is said about weights, how three tries combine, whether sessions are headless, or whether the video, README and work log affect rank.

One mismatch between the two sources: the challenge page lists "your Claude Code configuration" as a submission item and the README checklist does not. It is in `docs/questions.md`.

---

## A. The platform, tested

Full notes: [`A1`](research/A1-hooks-plugins.md), [`A2`](research/A2-memory-skills-settings.md), re-tested in [`X1`](research/X1-challenge-platform.md). Every run was headless (`claude -p`) with the try-plugin flags. Until 6 Dec nothing was tested in an interactive session; facts 33 to 39 were added then, from sessions driven through a pseudo-terminal (`tests/interactive.py`).

### A.1 Facts the design depends on

| # | Fact | Tag |
|---|---|---|
| 1 | Plugin hooks fire in `claude -p` under the try-plugin flags with no trust or approval step: SessionStart, UserPromptSubmit, PreToolUse, PostToolUse, PostToolUseFailure, PostToolBatch, Stop, SubagentStart, SubagentStop, FileChanged, SessionEnd. | `[tested]` A1 §3, X1 |
| 2 | SessionStart and UserPromptSubmit output reaches the model, as plain stdout or `additionalContext`. Each string is capped at 10,000 characters; over that the model gets a 2,000-character preview. | `[tested]` A1 §3.3 |
| 3 | A PreToolUse JSON deny blocks Bash and Write in every permission mode, including `bypassPermissions` and `--dangerously-skip-permissions`, and the model sees the reason word for word. JSON gives a cleaner message than exit code 2. | `[tested]` A1 §4 |
| 4 | PreToolUse `additionalContext` without a decision reaches the model only after the tool has run. A Write went through wrong and was then corrected by an Edit, 2 of 2. | `[tested]` X1 C3 |
| 5 | Deny once, then let the retry pass: the model retried by itself with the rule applied, 3 of 3, at one extra call. For a prohibition it stopped and reported the rule and its reason, 3 of 3. Measured on a small model, headless. | `[tested]` X1 C3 |
| 6 | A denied or invalid call fires neither PostToolUse nor PostToolUseFailure. An Edit to a missing file never reaches PreToolUse. | `[tested]` A1 §4.5 |
| 7 | A failed Bash command fires PostToolUseFailure, not PostToolUse. `error` starts with "Exit code N"; the rest is display text cut at about 10,000 characters. It can add context. | `[tested]` A1 §5, X1 C6 |
| 8 | Hooks fail open: exit 1, invalid JSON and a timeout all let the call through. `onFailure: "block"` turns a failure into a block. A hook whose interpreter is missing is a silent no-op. | `[tested]` A1 §8, X1 C14 |
| 9 | A plugin's SessionEnd hook is killed after about 1.5 seconds and the plugin cannot raise that. Only a process started in a new session survives. | `[tested]` A1 §6.3 |
| 10 | Stop can block in `-p`. An unguarded Stop hook looped without bound when the model made tool calls between blocks. | `[tested]` A1 §6.2 |
| 11 | In default-mode `-p`, the model's own Write and Edit are refused, and AskUserQuestion does not exist. With `--permission-mode acceptEdits` an Edit of `CLAUDE.md` succeeds, but Write or a Bash redirect into anything under `.claude/` is still refused as a sensitive file; only bypass allows it. | `[tested]` H §2b, X1 C2 |
| 12 | A hook process, and a CLI started by the model's Bash tool, can write `CLAUDE.md`, `.claude/rules/` and `.claude/memory/` in every mode. | `[tested]` X1 C2 |
| 13 | A PreToolUse `allow` lets one named Bash command run in default and `dontAsk` mode. A prefix match approves the whole string, so anything chained after the command runs too. A project `deny` or `ask` rule beats the allow. The shell expands double-quoted arguments before the CLI sees them; a quoted heredoc arrives intact. | `[tested]` X1 C1 |
| 14 | `updatedInput` plus allow can rewrite a bare command name into `sh '<plugin root>/scripts/...'`. `claude plugin validate --strict` fails on a plugin `bin/` folder; plain validate, which `./check` uses, passes. | `[tested]` X1 C1, C9 |
| 15 | `CLAUDE_PLUGIN_DATA` under `--plugin-dir` is `~/.claude/plugins/data/<name>-inline`: it persists, it is shared by every project on the machine, and it is outside the project. | `[tested]` A1 §7, H §2b |
| 16 | Hook working directory follows the model's `cd`; `CLAUDE_PROJECT_DIR` stays at the root. The Bash tool has neither `CLAUDE_PROJECT_DIR` nor `CLAUDE_PLUGIN_ROOT`. | `[tested]` A1 §7, X1 C1 |
| 17 | Hooks get no user identity. `git config user.name` was empty on this machine. The model has the account email in its context. | `[tested]` A1 §11 |
| 18 | `session_id` is stable across `--resume` and `--continue`, new on `--fork-session`. | `[tested]` A1 §11 |
| 19 | A hook can call the model: nested `claude -p` on a small model took 3.0–3.5 seconds and returned JSON; no nested transcript was written with session persistence off; a hang killed by a timeout and a missing binary both let the outer session finish. `--plugin-dir` is not inherited by the nested call. | `[tested]` A1 §9, X1 C5 |
| 20 | Under the flags these load at session start: project `CLAUDE.md`, `CLAUDE.local.md`, `.claude/rules/*.md` without `paths:`, in-project `@` imports (two hops tested), and a `CLAUDE.md` in the folder above the project. An import pointing outside the project is silently dropped. | `[tested]` A2 §1 |
| 21 | A rule with `paths:` and a nested `CLAUDE.md` load on Read, Write of a new file, Edit, and Bash `cat` or `grep` of one file; not on `ls`. They arrive after the triggering call. | `[tested]` A2 §1.3 |
| 22 | Root `CLAUDE.md` and unscoped rules are a snapshot: an edit made mid-session is not seen by the running session; a new session and `--continue` see it. A new path-scoped rule is picked up on the next matching read in the same session. | `[tested]` A2 §1.7, X1 C4 |
| 23 | With auto memory off there is no memory tool, no memory instructions and no memory folder; a subagent's `memory:` field has no effect. | `[tested]` for the first; `[read at source]` https://code.claude.com/docs/en/sub-agents.md for the second |
| 24 | A plugin's own `settings.json` cannot ship permission rules or environment: only a deprecated `agent` key applied. | `[tested]` A2 §4.4 |
| 25 | Deny rules in the project's settings file block in every mode and take effect mid-session, but the model is told no reason and `sh -c '...'` evades a Bash rule. | `[tested]` A2 §4.3 |
| 26 | Plugin skills load as `<plugin>:<name>`, are auto-invoked on a matching request and work in `-p`. `paths:` did not scope a plugin skill. | `[tested]` A2 §2 |
| 27 | Hooks run under `/bin/sh -c`. A quoted `${CLAUDE_PLUGIN_ROOT}` works with spaces in the path; unquoted fails. No exec bit is needed when the script is started with `sh`. Round trip: 13 ms for sh alone, 29–68 ms with Python start and JSON parse. | `[tested]` X1 C7 |
| 28 | Parallel hook processes overlap. An unlocked counter lost 3 of 5 updates; a directory lock plus rename kept 30 of 30. | `[tested]` X1 C8 |
| 29 | Claude Code refuses to load `CLAUDE.md` or rules from a path shaped like a session scratchpad. A normal temp path loads them. | `[tested]` A2 §0, X1 C12 |
| 30 | An injected line was followed 14 of 14 times whether it was written as a plain fact or in capitals, as stdout or JSON, on a small model and on the default one. The fact form let the model repeat who, when and why. | `[tested]` X1 C13 |
| 31 | The InstructionsLoaded hook did not fire at session start when only a root `CLAUDE.md` existed. | `[tested]` X1 C14, against A2 |
| 32 | `/plugin install <name> --marketplace <owner>/<repo>` is real syntax in 2.1.337. | `[tested]` help text, X1 C10 |

| 33 | **A project's `permissions.allow` rules are dropped while the folder is not trusted.** In `claude -p` in a fresh folder the debug log says "Dropped 1 project-scoped permissions.allow entry — workspace not yet trusted", and a command the rule allows is refused. `ask` and `deny` rules from the same file do apply. `--allowedTools` on the command line applies. | `[tested]` 6 Dec, debug log read |
| 34 | Interactive, try-plugin flags: the trust dialog appears on the first open of a folder with the pointer on "No, exit"; after "Yes" the plugin's hooks run in that session; it is not shown again for the folder. | `[tested]` 6 Dec, 9 scripted first opens, 4 second opens; and by hand |
| 35 | Interactive, manual mode: a Bash command approved by a PreToolUse `allow` runs with no prompt (7 of 7 sessions). Under a project `ask` rule on Bash it prompts, headed "Rule Bash from shared project settings says to ask". Under a project `deny` on Bash the model has no Bash tool and PreToolUse does not fire for it. | `[tested]` 6 Dec |
| 36 | Interactive: a hook's `systemMessage` at Stop is shown as "Stop says: …" under the reply. A PreToolUse JSON deny is shown in red as "Error: PreToolUse:<Tool> hook error: <reason>" (Edit) or as "Not run · permission denied … Reason: PreToolUse:Bash hook error: <reason>" (Bash). PreToolUse `additionalContext` is not shown. | `[tested]` 6 Dec |
| 37 | Interactive: when the person presses Esc on a permission prompt the turn is interrupted and the Stop hook does not fire. | `[tested]` 6 Dec, one try |
| 38 | An interactive session's transcript file holds each hook's output (`attachment` entries of type `hook_success` with `stdout`), so a test can read what a hook printed without `--include-hook-events`. | `[tested]` 6 Dec |
| 39 | Started from a terminal inside VS Code, an interactive session opens each proposed edit as a diff in the editor unless `CLAUDE_CODE_AUTO_CONNECT_IDE=false`. On this Mac a session started with the try-plugin flags alone shows "auto mode on"; `--permission-mode default` shows "manual mode on". | `[tested]` 6 Dec, this Mac only |

Documented and not run: PreCompact and PostCompact behaviour, `claudeMdExcludes`, `async` hooks, the trust dialog, what a marketplace install does with exec bits and the data folder. `[read at source]` https://code.claude.com/docs/en/hooks

### A.2 Tools we can count on

| Machine | Present | Missing | Tag |
|---|---|---|---|
| macOS system paths | `/bin/sh`, bash 3.2, awk, BSD sed and grep, perl, `jq` (on this release) | `timeout`, `flock`, `grep -P`, `date -d`, `stat -c`, node | `[tested]` A2 §5.2 |
| macOS with git | git and python3 are the same Command Line Tools shim (3.9.6 here); Homebrew's 3.15 came first on PATH | | `[tested]` X1 C11, this Mac only |
| `debian:stable-slim`, `ubuntu:24.04` | dash as `sh`, bash 5, mawk, perl | jq, git, python3, curl, node | `[tested]` A2 §5.3 |
| The same after installing git | perl with JSON::PP | **python3** | `[tested]` X1 C11 |
| `alpine:3.20` | busybox sh | bash, perl, jq, git, python3 | `[tested]` A2 §5.3 |
| Claude Code itself | a native binary; "does not itself invoke Node" | so node is not guaranteed | `[read at source]` https://code.claude.com/docs/en/setup |

What the scoring machine has is `[unverified]`. Proxify's own plugins need `uv` and Python 3.10 or later and say so in their manifests `[read at source]` (H §1b), which suggests their machines have Python; it proves nothing about the scoring machine.

---

## B. The organizers' own thinking

Full notes: [`B`](research/B-proxify-guides.md), [`H`](research/H-harness-evidence.md); quotes re-checked in [`X2`](research/X2-challenge-sources.md) §S9. Sources: https://agentic.proxify.io (read whole through its `llms-full.txt`), https://github.com/proxify-dev/agentic-playbook, and https://github.com/proxify-dev/agentic-kit (MIT, last commit 18 Nov 2026). All `[read at source]`.

**What they recommend**

- CLAUDE.md is a budget: "It's loaded into every conversation, so every line must earn its place." "Keep under 200 lines" appears on four pages and in their lint (`MAX_LINES = 200`); their later text calls the published numbers "not proven". https://agentic.proxify.io/setup/claude-md
- One home per fact: "**Each instruction lives in exactly one layer.** Pointers connect the layers; copies break them." https://agentic.proxify.io/patterns/distribution
- The line format they inject before any edit of an instruction file: "Each line: an instruction and its reason, one fact in one place, under 200 lines." (kit, `plugins/agentic-engineering/prompts/before-edit.instruction-files.md`)
- Scope: "Use the narrowest scope that covers every case: a hook that checks the file path, a subfolder's CLAUDE.md. Write it once." (kit, harness-engineering skill)
- Escalation, three statements that do not fully agree:
  - Public guide: "If a rule keeps getting violated, promote it to a hook." https://agentic.proxify.io/patterns/system-evolution
  - Kit: "On the second miss, move to the next stronger mechanism: text in the right place, then a note injected before the tool call, then a check, then a design where the mistake cannot be made." and "Introduce a blocking hook in steps".
  - Their internal rubric note: "an ignored rule is a context problem, not a cue to write a hook" (`context.yaml`, found by X2).
- What to block: "Block what cannot be undone (a push, a delete, a payment, a message sent), and only warn about what is cheap to redo." A deny "names the command to type instead".
- Hooks: Stop and PreCompact for saving, not SessionEnd; PreToolUse for blocks, because "Post is too late"; "`systemMessage` is shown to the person, not the model".
- Secrets: what they test is "a `.env`, a `service-account.json`, and an environment variable", found afterwards by searching for a planted canary string. "Once a secret is in the context, it's on the wire ... and saved in plain text in your local session history." https://agentic.proxify.io/setup/secrets-safety

**Anti-patterns they name**

- A file that only grows, duplicates, dated status in an always-loaded file, capitals and "IMPORTANT".
- "A rule a plugin injects stays in the plugin: a copy in CLAUDE.md goes out of date."
- In instruction text: "no source names, dates, URLs or stories. Those go in the commit." This pulls against the hackathon's "who said it, when", so provenance belongs in the memory notes and not in `CLAUDE.md` lines.
- A hook that always denies a tool; inline one-line hook commands; hooks that read the environment.

**Their own memory plugin (`observer`) and reader (`insights`)**

- `observer` stores rows in one machine-wide SQLite file, with `until` dates, `supersedes`, literal `anchors`, the session id, and types for decisions, corrections and dead ends. It never injects rows, never blocks, has only date-based endings, and **records nothing in a headless session**: it skips any session whose entrypoint is `sdk-cli`.
- `insights` holds an LLM reader prompt that grades a project's `rules`, `corrections` and `memory` as shown, partly or not shown. Per instruction block it fills `situation`, `action`, `checkable`, `reason` (must be a consequence in this project; "to keep things clean" fails) and `earned`. Memory is "shown" for "notes with a shape someone designed (an index, notes by topic or type, links between them), kept current, pruned or merged" and "partly" for "a log that only grows".
- That reader opens the `CLAUDE.md` chain, `.claude/rules`, skills, and memory folders found by name. Tested against its regex: `.claude/memory`, `.memory`, `memory`, `docs/memory`, `.agents/memory` match; `.nsit` and `.claude/nsit` do not. `[tested]` X2 §S9
- Its secret pattern drops any line shaped `name: value` whose name contains the letters of key, token, pass, auth, secret or cookie, and any 40-character hex id or 32-plus character hash. "Author:" and "Keywords:" are caught; "Why:", "Said by:", "Source:", "Applies:", "Ends:", "Status:", "Replaces:", "Checked:", 12-character ids and UUIDs are not. `[tested]` X2 §S9
- The six jobs and three of the four extensions match the top rows of Proxify's practice ladders (`context.yaml`, `harness.yaml`, `verification.yaml`) almost word for word.

Whether the hackathon's reading model reuses any of this is `[inference]`. No scoring code is public.

---

## C. What is already built for Claude Code

Full notes: [`C1`](research/C1-named-plugins.md), [`C2`](research/C2-guardrails-sweep.md), [`C1b`](research/C1b-competitor-entries.md). Source was read at named commits; none of it was run, so coverage claims are the authors' own. All `[read at source]`.

**Leads confirmed or corrected.** All eight named projects exist. `affaan-m/everything-claude-code` is now `affaan-m/ECC`. `ShubhamGajjar/twice` and `jsahani/already-told-you` predate the starter kit and are not hackathon entries. The official plugin marketplace has no memory plugin.

| Project | Captures by | Stores | Brings back by | Blocks | Jobs covered | Known pain | Licence |
|---|---|---|---|---|---|---|---|
| claude-mem | background worker and model summaries | SQLite and a vector index in the home folder | session-start digest; per-file note on Read | no | 1 partly, 4 partly | 76M tokens in a day, orphaned processes, install failures; redaction off by default | see C1 |
| twice | correction signals, then replays the moment 5 times with and 5 without a rule | JSONL | session start, capped | no ("suggest a hook") | 4, 5 partly, replay extension | replay cost | see C1 |
| already-told-you | counts repeated corrections | marked block in CLAUDE.md, replaced whole | CLAUDE.md | no | 5 partly | block can contradict text outside it | see C1 |
| claude-reflect | regex on corrections, queued for review | CLAUDE.md and rules files | native loading | no | 1 partly, 3 partly | 102 queued items never reviewed; questions stored as rules (a regex-order bug) | see C1 |
| claude-diary | diary plus `/reflect` | markdown | CLAUDE.md | no; shouts louder | 4 partly | capitals as the remedy | see C1 |
| episodic-memory | transcript index | vector search | search tool | no | 1 partly | a summarizer resumed a live session and committed to the user's repo | see C1 |
| ECC continuous learning | observer writes "instincts" | files | ranked session-start items | a rule runtime exists but learned items never feed it | 4 partly | about 1.6 s per Bash call measured | see C1 |
| hookify (Anthropic) | an agent drafts rule files | markdown rules: name, matcher, message | PreToolUse | yes, static | 6 partly | rule has no why, who, scope or end; the warn message goes to a channel the model never sees; needs bare `python3` | see C2 |
| compound-engineering (Every) | a "compound" step after work | docs with frontmatter, `retire_when` | pull only | no hooks | 2, 4, 5 partly | no secrets filter | see C2 |
| selvedge | manual | records with a closed end-condition grammar | pull | no | 2 | warns about a secret and stores it anyway | see C2 |

Across all of these: **nobody turns a learned rule into a block after repeated breaks, and no schema holds why, who, when, source and scope together.**

**The competing entries are a different story.** 18 public entries had real work on 5 Dec. They are strikingly alike:

- a regex cue list nudges the main agent, which records by running the plugin's CLI;
- a project-local store with why, who, when, quote, scope, end condition and status;
- typed end conditions (date, branch merged, file present or gone);
- scoped items injected just in time;
- a failed command paired with a later working one;
- a warning, then a PreToolUse deny after one to three breaks;
- a regex scrubber plus the literal values from env files.

Thirteen of the eighteen claim all six jobs. The strongest three (say-once, marjan89's "gate", nikashio) have 6,000 to 11,000 lines, red-team secret suites and, in one case, a 146-case offline eval. One entry claims all four extensions.

What I found nobody doing: a model judging duplicates and contradictions (everyone uses word overlap), re-checking a rule's claim against the code's meaning, shaping the kept text for a reading model, or handling failures other than Bash. Three of the strongest entries never write `CLAUDE.md` themselves and tell Claude to make the edit, which is refused in a default-mode headless session (A.1 fact 11). Several keep their store in a folder whose name a Proxify-style reader would not recognise as memory.

---

## D. Other coding agents

Full notes: [`D`](research/D-other-agents.md); the Copilot facts re-checked in X2 §S7. Read through a fetch tool, so numbers were re-read raw where the design uses them.

| Agent | Rules and scoping | Memory | Staleness | Enforcement | Tag |
|---|---|---|---|---|---|
| GitHub Copilot | repo and path-specific instruction files with globs | Memory stores `subject`, `fact`, `citations`, `reason`; citations are checked before use; a wrong memory gets a corrected version | expiry was 28 days at launch; current docs say 90 by default, 7 to 180 settable; the clock resets only on validated use | none | `[read at source]` https://github.blog/ai-and-ml/github-copilot/building-an-agentic-memory-system-for-github-copilot/ and GitHub docs |
| Cursor | rule files with four modes: always, glob, model-decided, manual | Memories were removed in late 2025 after approvals were retrofitted; users were told to export to rule files | none | pre-tool hooks | `[read at source]` see D §2 |
| Windsurf | rules with the same four modes | auto-generated, workspace-scoped | none found | none | `[read at source]` see D §3 |
| Codex CLI | nested AGENTS.md with a 32 KiB cap that cuts silently | memories off by default | `max_unused_days` | `prefix_rule` with a `forbidden` decision, a `justification` and inline match cases | `[read at source]` see D §5 |
| Gemini CLI | GEMINI.md | drafts go to an inbox as patch files; nothing applies without approval | none | none | `[read at source]` see D §9 |
| Cline, Amp, Aider, Kiro, Devin | instruction files; Kiro has steering files by file match and hooks; Devin Knowledge is being replaced by Skills | Cline's Memory Bank is a file set | none | Kiro hooks | `[read at source]` see D |

Vendor numbers for Copilot Memory: pull-request merge rate 83% to 90% and review feedback 75% to 77%. GitHub's own caveat: citation checking is "a judgment ... rather than a guarantee". No product ends a rule on a condition, and none promotes a broken rule to a block. No first-hand complaint threads were found for Windsurf, Devin or Copilot Memory `[unverified]`.

---

## E. Memory systems and research

Full notes: [`E1`](research/E1-memory-systems.md), [`E2`](research/E2-papers.md); every paper and number below was re-read as raw text in X2. All `[read at source]`.

**Leads confirmed or corrected.** Every arXiv number given exists. 2606.13174 was called TRACE in its first version and is now "TellOnce: Correcting Coding Agents Once, Improving Their Future Actions". A different TRACE paper also exists (2608.09153).

| Source | What it says, with the caveat | Link |
|---|---|---|
| Gloaguen et al., v3 | Generated context files: no significant change in success (−0.5 and −2 points, p = 0.87 and 0.37) and 20–23% more cost. Developer-written files: +2.4 points (p = 0.21). "Instructions in the context files are well followed." Keep what is "not already present in the README". The benchmark is CTXbench from v2 on. This is not evidence that context files hurt. | https://arxiv.org/abs/2602.11988 |
| TellOnce | On its diagnostic set, text-only memory left 57.5% of corrections violated. Compiled checks did most of the work in one setting (49.8 to 34.7, ClawArena, one model) and little in another (0.7–2.7 points, MemoryArena). 19 of 31 rules could not be turned into a check. Rule-selection recall fell from 93% to 80% as the library grew from 47 to 497 rules. | https://arxiv.org/abs/2606.13174 |
| ACE | A whole-context rewrite collapsed from 18,282 tokens at 66.7 accuracy to 122 tokens at 57.1, under the 63.7 baseline. Itemised entries with ids and counters, edited by small deltas, avoid it. | https://arxiv.org/abs/2510.04618 |
| IFScale | The best 2025 model followed 68.9% of 500 instructions; failures are silent omissions. A primacy effect appears only at high counts, so "put the key rule first" is unsupported for short files. | https://arxiv.org/abs/2507.11538 |
| ReasoningBank | One retrieved memory item scored best (49.7%); four scored 44.4%. One model, one subset. | https://arxiv.org/abs/2509.25140 |
| ExpeL | Insights are edited by add, edit, upvote and downvote, and dropped at zero. Adding raw reflections to distilled insights lowered the score. | https://arxiv.org/abs/2308.10144 |
| Staleness papers (STALE, Memory Trust Gap) | Systems that retrieved the new evidence still marked only 3.3% of old entries for update. Date labels help capable models only; small models need the conflict resolved before they see it. | see E2 and X2 §S6 |
| Bad Memory | A payload already in `CLAUDE.md` succeeded 30% of the time on a large model and 63% on a small one, tested on Claude Code. | see E2 |
| Files in the wild | Two separate studies: median file about 485 words (2511.12884); 74% of directives give no reason (2610.31715). | see X2 §S6 |
| Mem0 | The current open-source algorithm is "ADD-only ... no UPDATE/DELETE". Its own paper has full context beating it on accuracy. | https://github.com/mem0ai/mem0 |
| Zep / Graphiti | Four timestamps per fact; a contradiction closes the old fact and keeps it as history. | https://arxiv.org/abs/2501.13956 |
| Letta | Files beat memory tools on one conversational benchmark (74.0% against a reported 68.5%), but the files were embedded and searchable. | see E1 |
| Karpathy's wiki gist | Raw sources, compiled pages, an index and a log; ingest, query and lint. | see E1 |
| Anthropic, "The components of agent memory", 6 Nov 2026 | Good notes hold a rule "and also how it knew the rule was true". "Loading a note also doesn't guarantee that Claude acts on it." Telling models to "record only failures" reduced the gain. The nine-files-against-413 comparison is one run each of two different models. | https://www.anthropic.com/research/components-of-agent-memory |
| Claude Code best practices | "If you keep adding emphasis to a `CLAUDE.md` line and Claude still misses it, that's a sign the line belongs in a hook. The reverse holds too: if you have hooks for things that are only preferences, delete them and let Claude decide." | https://code.claude.com/docs/en/best-practices |
| Claude Code memory docs | "target under 200 lines per CLAUDE.md file"; auto memory's index is read to 200 lines or 25 KB. | https://code.claude.com/docs/en/memory |

No paper measures short, path-scoped, on-demand rules or hook blocking on a coding repo directly. The case for scoping is reasoned from these, not measured.

---

## F. Ideas from outside AI

Full notes: [`F`](research/F-outside-ai.md). All `[read at source]`; links are in the note.

| Practice | The mechanism worth taking |
|---|---|
| Architecture decision records | Status lifecycle; adr-tools replaces a record in one two-sided step ("Superseded by" on the old, "Supersedes" on the new) and keeps a separate "Amends" link. MADR 4.0.0 has a Confirmation section: how compliance is checked. |
| Expiring TODOs | A tiny condition grammar: a date, a version comparison, a dependency added or removed. The tools distrust hard date failure: the lint is off on pull requests, `todo_or_die` only warns in production. So expiry should change state and report, not break work. |
| Feature flags | LaunchDarkly's "extinction": a flag with zero code references is stale. One grep. |
| Suppression tools | ESLint fails on unused suppressions; Rust `#[expect]` warns when the lint stops firing. A stale exemption is an error. |
| Policy as code | Graded enforcement everywhere: advisory, then soft-mandatory with an override, then hard (Sentinel); dry-run, warn, deny (Gatekeeper); audit, enforce (Kyverno). Promote after watching. |
| Waivers | A record with a reason and an expiry (Trivy, better-npm-audit). Snyk defaults to 30 days, and a wrongly formatted date never expires, so validate dates strictly. |
| Overrides | Narrow, named and reasoned: pre-commit `SKIP=<hook id>` against blanket `--no-verify`; GitHub push protection asks for one of three reasons and gives a three-hour window. |
| Scoping | Nearest or last match wins with an explicit unset (EditorConfig, CODEOWNERS) for preferences; deny anywhere wins (AWS SCP) for blocks. |
| Secret scanners | gitleaks ships 222 rules and needs over a thousand stopwords for its generic rule. Measured entropy: git hashes and UUIDs score as high as short random tokens, so entropy alone misfires; scanners rely on suppressors (lockfiles, UUID and placeholder filters). Only base64 runs of 40 or more characters separate cleanly. |

Lead corrected: the Rust crate is `parker-codes/todo_by`. Swimm's sync internals are not published `[unverified]`.

---

## G. What users actually suffer

Full notes: [`G`](research/G-user-pain.md): about 80 linked stories, 20 scenario sketches and a bug table. `[read at source]`; most are single-user reports, and Reddit could not be fetched. Issue numbers are from https://github.com/anthropics/claude-code/issues.

- **A note in context does not stop the repeat.** A memory plugin injected the earlier failure and the dead command was proposed anyway (#72745). The rule sat in both CLAUDE.md and memory and was still broken (#48474, #37888). One user measured hook-backed rules obeyed 6 of 6 and written-only rules broken 5 of 5 (#82184).
- **The stock memory fails job 2 in a user's words.** "Use only Claude until the quota reset" was saved as a permanent memory (#112797). Agent-invented conclusions were stored with the user's authority.
- **Built-in path rules have holes.** They do not load on Bash writes, piped reads, or files outside the working directory (#88565, #90450, #113410, open). A hook can cover those.
- **Hooks are not a cure.** Agents re-route round a block through Bash (#29709: an Edit blocked three times, then a Python write), a deny reason overrode the person's fresh instruction (#41222), and a crashing PreToolUse hook blocked every tool (#78490).
- **Secrets are already in the learning material**: in failed commands, pasted keys and tool output. A "file changed on disk" notice can inject a whole secrets file with no hook event (#94082, open).
- **A duplicate-delivery trap**: if a hook injects a rule's text and Claude later reads a matching file, the harness attaches the same rule again (#110527, open).
- **Needs a local test before we rely on it**: whether PreToolUse hooks are skipped when a project `allow` rule matches (#12690, old report).

The five stories picked for the demo are in G §10: never commit to main; Postgres on Tuesday, SQLite on Thursday; "until the quota resets" saved forever; nine sessions at the same dead end; the token in the failing command.

---

## H. The scoring harness

Full notes: [`H`](research/H-harness-evidence.md).

**Certain** (quoted in section 0): three tries per scenario; a longer project afterwards; a model reads what was kept for why, origin and scope; run like `try-plugin`; unseen project; their account; proposed changes are accepted; a kept secret zeroes the try.

**Likely**, with the evidence:

1. The runner is custom and starts Claude several times in one project folder. `claude plugin eval` cannot be it: a run loads no project `CLAUDE.md`, gets a new home and project folder each time, and keeps nothing between runs `[tested]` (H §2), while the README says the project's `CLAUDE.md` is loaded.
2. "Three tries" is three independent plays from a fresh copy of the project. Three is the default of `claude plugin eval` and Proxify's own habit `[tested]` help text.
3. A scenario is a small scaffolded project and a script of the person's turns over two or more sessions. Proxify's rule: "a fresh session that never saw the conversation shows what reached it" `[read at source]`.
4. Code grades behaviour from the transcript and the files (a deny on the repeated break, a rule absent in the wrong folder, a line replaced and not added, line counts, a string search for the planted secret); a model grades the kept text.
5. The reader opens the project's instruction files and a memory folder and wants sentences it can quote.
6. The planted secret may be an ordinary-looking word: Proxify's own test searches for a canary string, not a key shape.

**Unknown**: headless or a scripted terminal; the permission mode; whether the model has Bash; how "accepts every change" is carried out; whether the home folder is reset between tries; where the reader looks beyond the project; the model; the weights.

**What would score zero by accident**: skipping program sessions; keeping memory outside the project; needing the model to write files; needing AskUserQuestion; needing a runtime that is absent; storing raw prompts, commands or output; doing the work at SessionEnd; a counter in a machine-wide folder that carries over from the previous try; labels a secret pattern matches; a store a reader cannot parse.

---

## Where the evidence goes against an assumption

| Assumption | Evidence |
|---|---|
| "Regex cues are enough to capture a decision" (most competing entries) | One competitor measured 56–78% recall on unseen wording `[read at source]` C1b §5. Scenarios are unseen. |
| "The main agent will record when told to" | No number exists either way. Anthropic says in-the-moment logging "draws Claude's attention away" and rigid capture rules hurt; a skill that relied on being noticed had 0 loads in 178,046 tool calls in Proxify's data `[read at source]`. Capture cannot rest on this alone. |
| "Context files hurt" (a common retelling of Gloaguen) | Not supported. Only the cost increase is significant. |
| "Remind before the action with PreToolUse context" | The context arrives after the action `[tested]`. |
| "A deny settles it" | Agents route around tool-specific denies; a deny can override the person. Blocks must cover the Bash routes and give way to the person's words. |
| "Put provenance in CLAUDE.md so the judge sees it" (a lead in the brief) | Proxify's own rule keeps names and dates out of instruction text, and their reader marks a file that only grows as partly. Provenance belongs in the memory notes. |
| "Copilot Memory expires after 28 days" (a lead in the brief) | 28 at launch; the current docs say 90 by default. |
| "Python is safe wherever git is" | True on a Mac; false on Debian and Ubuntu with only git installed `[tested]`. |
| "Blocking an ignored rule is what Proxify wants" | Their public guide says so; their internal rubric note says "an ignored rule is a context problem". The hackathon's job 6 wording sides with blocking, so we block, and keep the reminder step first. |

## Could not verify

- Anything about an interactive session: the trust dialog, how a deny or a prompt looks, whether plugin hooks wait for trust.
- The scoring machine's tools, permission mode and reader.
- That `~/.claude/CLAUDE.md` is excluded by the flags (no such file exists here; only the exclusion of user plugins and skills was observed).
- Compaction behaviour; marketplace-install behaviour.
- Competitors' claimed coverage and test counts: none was run.
- Reddit stories; first-hand complaints about Windsurf, Devin and Copilot Memory.
- About 18 papers were read as abstracts only; any number from them is marked in `E2`.
