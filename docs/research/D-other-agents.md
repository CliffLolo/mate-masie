# D — How other coding agents handle rules, memories, scoping and staleness

Research date: Sat 5 Dec 2026. Tags: **[read at source]** = I opened the page (URL given); **[unverified]** = seen only in a
search-result snippet or could not be opened (reason given). Nothing here was run, so there is no [tested] tag.

Method caveat: pages were read through a fetch tool that converts the page to text and extracts passages. Quoted strings
are as the tool returned them; anything load-bearing for the design (the Copilot numbers in particular) should be eyeballed
once in a browser before it is cited in the hand-in.

Several doc sites have moved since the leads were written. Observed redirects (server-supplied, followed by me):
- `cursor.com/docs/context/rules` and `cursor.com/docs/agent/hooks` -> `docs.grok.com/build/agents-window/...`; the pages
  call the product "Grok Build" but still use `.cursor/` paths. [read at source]
- `docs.windsurf.com/windsurf/cascade/memories` -> `docs.devin.ai/desktop/cascade/memories` (page title "Devin Local
  Customizations"). [read at source]
- `developers.openai.com/codex/...` -> `learn.chatgpt.com/docs/...`. [read at source]
- `github.blog/...` -> `blog.github.com/...`. [read at source]
- `docs.roocode.com` -> `roocodeinc.github.io/Roo-Code`; the RooCodeInc/Roo-Code repo is **archived**. [read at source: `gh api repos/RooCodeInc/Roo-Code`]
- Gemini CLI docs carry a banner that Gemini CLI "was replaced by Antigravity CLI on June 18th, 2026" for unpaid-tier and
  Google One users. [read at source: https://geminicli.com/docs/cli/gemini-md/]

---

## 1. GitHub Copilot

### 1.1 Copilot Memory (the strongest prior art for this hackathon)

Sources: engineering post "Building an agentic memory system for GitHub Copilot", Tiferet Gazit, 15 Jan 2026, updated
12 Nov 2026 to say "generally available" (https://blog.github.com/ai-and-ml/github-copilot/building-an-agentic-memory-system-for-github-copilot/);
concept doc (https://docs.github.com/en/copilot/concepts/agents/copilot-memory); changelogs of 15 Jan 2026 and 26 May 2026.

- **Capture:** model-initiated. Agents call a store tool "when they find something likely to matter for future tasks". [read at source: blog]
- **Schema:** four fields — `subject`, `fact`, `citations`, `reason`. Citations are code locations such as
  `"server/routes/api.go:8"`. The worked example is "API version synchronization" citing three files that must hold the
  same version string. [read at source: blog] For user-level preferences the citation "may include direct quotes of what
  you said" — "your words are recorded as the citation for the memory". [read at source: concept doc]
- **Verification just-in-time, not offline curation:** "When an agent encounters a stored memory, it verifies the citations
  in real-time." "Before applying any memory, the agent is prompted to verify its accuracy and relevance by checking the
  cited code locations." [read at source: blog]
- **Correction:** if code contradicts the memory or citations are invalid, "the agent is encouraged to store a corrected
  version of the memory reflecting the new evidence." A memory that checks out is stored again to refresh its timestamp. [read at source: blog]
- **Voting (newer than the blog):** "It can upvote a memory that it's able to validate, and downvote a memory if it's found
  to be wrong or outdated." "Memories that are downvoted past a threshold are no longer used and will be deleted after a
  period of disuse." Vote counts are hidden. [read at source: concept doc]
- **Expiry — the lead's "28 days" is out of date.**
  - The engineering blog gives **no** number of days. [read at source: blog]
  - Launch changelog (15 Jan 2026): "Automatically expired after 28 days to prevent stale information."
    [read at source: https://blog.github.com/changelog/2026-01-15-agentic-memory-for-github-copilot-is-in-public-preview/]
  - Current concept doc: "The default expiry period is 90 days." Repo owners can set repository-fact expiry "to any value
    between 7 and 180 days (inclusive)". "The expiry period starts when a memory is created and resets when Copilot upvotes
    it." "Simply retrieving a memory does not reset this period." [read at source: concept doc]
  - VS Code's docs still say "Facts and preferences that go unused are automatically deleted after 28 days."
    [read at source: https://code.visualstudio.com/docs/agents/memory] So GitHub's own pages disagree; the concept doc is
    the newer and more specific one. I could not find the changelog entry that made the 28 -> 90 change. [unverified]
- **Scope:** two stores. "Repository-level facts describe a codebase and are shared with your collaborators"; user-level
  preferences "follow you between repositories". Repo facts are created by contributors with write permission and used only
  in that repository: "Much like the source code itself, memories about a repository stay within that repository."
  Code review and Agentic Autofix never apply user preferences. [read at source: concept doc, blog]
- **Retrieval:** the blog says retrieval pulls "the most recent memories" for the repository (no embedding search described). [read at source: blog]
- **Approval:** "In the Copilot app, and Copilot CLI interactive sessions, Copilot can ask you to approve storing a memory."
  "Copilot cloud agent and Copilot code review do not ask for this approval." The `store_memory` permission prompt states
  whether the entry is a user preference or a repo fact visible to all contributors.
  [read at source: concept doc; https://blog.github.com/changelog/2026-05-26-copilot-memory-has-more-controls-for-deletion-scope-and-the-copilot-cli/]
- **Not a rule:** "a stored fact should not be relied on as a rule that will always be followed." [read at source: concept doc]
- **Forgetting:** asking Copilot to forget something "points you to the right place to remove the memory" and down-votes
  it; in VS Code, asking the agent to forget a cloud memory downvotes rather than deletes. [read at source: May changelog; VS Code doc via search snippet — the downvote sentence is [unverified]]
- **Reported evaluation numbers** [all read at source: blog]:
  - Coding agent A/B: PR merge rate 83% without memories -> 90% with (+7 points).
  - Code review A/B: positive feedback on comments 75% -> 77% (+2 points).
  - Both "highly statistically significant, with p-value <0.00001."
  - Offline code-review eval: +3% precision, +4% recall.
  - Adversarial test: repositories seeded with memories that contradicted the code and cited irrelevant or nonexistent
    locations; agents verified citations and "The memory pool self-healed as agents stored corrected versions based on
    their observations."
  - These are vendor-reported; no independent replication found. [unverified that any exists]
- **Enforcement:** none. Advisory only.
- **Licence:** proprietary service.

### 1.2 VS Code local memory tool (separate from Copilot Memory)

Three scopes as files: user `/memories/`, repository `/memories/repo/`, session `/memories/session/`. "The first 200 lines
are automatically loaded into the agent's context at the start of every session" (stated for user memory). No expiry rule
for local files; no approval step described. The local harness "is deprecated and will be removed in February 2027."
[read at source: https://code.visualstudio.com/docs/agents/memory]

### 1.3 Custom instructions

- Repo-wide `.github/copilot-instructions.md`; path-specific `.github/instructions/NAME.instructions.md` with `applyTo`
  glob frontmatter (comma-separated patterns); optional `excludeAgent: "code-review" | "cloud-agent"`; `AGENTS.md`
  anywhere ("the nearest `AGENTS.md` file in the directory tree will take precedence"); or a single root `CLAUDE.md` /
  `GEMINI.md`. Precedence personal > repository > organization, but "all sets of relevant instructions are provided".
  [read at source: https://docs.github.com/en/copilot/customizing-copilot/adding-repository-custom-instructions-for-github-copilot]
- **The 4,000-character code-review limit is gone.** "Previously, Copilot code review would stop reading
  `copilot-instructions.md` and `*.instructions.md` files located under the `.github` directory once the file reached 4000
  characters in size. That limit has now been removed".
  [read at source: https://blog.github.com/changelog/2026-06-12-copilot-code-review-new-configurations-and-controls/]
  Some localized doc pages still state the limit. [unverified: search snippet only]

### 1.4 Complaints

- Code review ignores instructions: Alex-Burgess, 27 Oct 2025 — with a `copilot-instructions.md` file "the code review
  **does not perform** the instructions". GitHub PM reply (ria-gopu, 7 Nov 2025): code review "consumes custom instruction
  files differently from other Copilot products like Copilot chat"; the accepted answer says instructions "may not be able
  to deterministically influence" the review. [read at source: https://github.com/orgs/community/discussions/178108]
- Multi-root workspaces do not read `.github/copilot-instructions.md` (discussion #155450). [unverified: search snippet only]
- A complaint that citation-linked repo memories are fragile and get silently dropped when code moves (user "LET-coding")
  is reported by a third-party site only; I could not find the GitHub discussion itself. [unverified]
- I found no first-hand user reports of Copilot Memory storing wrong facts. Absence of evidence, not evidence of absence —
  the feature has been GA for under a month.

---

## 2. Cursor

### 2.1 Rules

[all read at source: https://docs.grok.com/build/agents-window/rules, reached by redirect from cursor.com/docs/context/rules]
- Files: "Project rules live in `.cursor/rules` as `.mdc` files and are version-controlled." "A plain `.md` file in
  `.cursor/rules` is ignored by the rules system."
- Frontmatter: `description`, `globs`, `alwaysApply`. Four types: Always Apply, Apply Intelligently (model reads the
  description and decides), Apply to Specific Files (globs), Apply Manually (@-mention).
- Layers and precedence: "Rules are applied in this order: Team Rules → Project Rules → User Rules", "earlier sources take
  precedence when guidance conflicts." Team rules can be marked required by an admin.
- `AGENTS.md` supported at root and nested, "more specific instructions taking precedence".
- Size advice: "Keep rules under 500 lines."
- No schema field for why / source / expiry.

### 2.2 Memories — launched, made approval-gated, then removed

- Launch (Cursor 1.0): "With Memories, Cursor can remember facts from conversations and reference them in the future."
  "Memories are stored per project on an individual level, and can be managed from Settings." Beta.
  [read at source: https://cursor.com/changelog/1-0]
- Design: "a sidecar approach where another model observes your conversations and automatically extracts relevant
  memories." [unverified: search snippet of docs.cursor.com/context/memories; that URL now redirects to cursor.com/docs and the page is gone]
- Approval added one release later (1.2, 3 Jul 2025): GA, and "introduced user approvals for background-generated memories
  to preserve trust." [read at source: https://cursor.com/en/changelog/1-2]
- Required privacy mode off at launch; staff reason: "knowledge about your codebase can end up in these memories".
  [read at source: https://forum.cursor.com/t/0-51-memories-feature/98509]
- **Removed:** staff (deanrie, 25 Nov 2025): "The Memories feature was intentionally removed starting from version 2.1.x."
  Users were told to run "Export memories" (writes an `.mdc` file) and paste the content into Rules.
  [read at source: https://forum.cursor.com/t/are-my-memories-gone/144057]
  A later staff reply reportedly said only the UI was removed. [unverified: search snippet]
- Net: Cursor's answer to "where should durable memory live" ended up being **rules files in the repo**, not a hidden store.

### 2.3 Bugbot rules and Bugbot learned rules

- Hand-written: `.cursor/BUGBOT.md`, root always included, nested files included when reviewing files beneath them; editor
  rules in `.cursor/rules` are not used by Bugbot. [unverified: search snippets of Cursor docs and a staff forum reply]
- Learned rules (blog 8 Apr 2026, Michael Zhao): three signals from merged PRs — reactions to Bugbot comments, replies to
  them, and "Comments from human reviewers". "Bugbot processes these signals into candidate rules that it continues to
  evaluate against incoming PRs." "As signal accumulates, Bugbot can promote a candidate rule to active status"; an active
  rule with consistent negative signal is disabled. No approval step. Reported: 110,000+ repos enabled, 44,000+ learned
  rules, resolution rate 52% (Jul 2025) to "nearing 80%" (78.13% over 50,310 PRs in the table).
  [read at source: https://cursor.com/blog/bugbot-learning] Vendor-reported; the resolution-rate rise is not attributed to
  learned rules alone.

### 2.4 Hooks (enforcement)

`<project>/.cursor/hooks.json` and `~/.cursor/hooks.json`. Events include `sessionStart`, `preToolUse`, `postToolUse`,
`postToolUseFailure`, `beforeShellExecution`, `beforeMCPExecution`, `beforeReadFile`, `afterFileEdit`,
`beforeSubmitPrompt`, `preCompact`, `stop`. A hook returns `permission: "allow" | "deny" | "ask"`; "Exit code `2` from
command hooks blocks the action". Denials carry `user_message` and `agent_message`. "Crashes, timeouts, and non-zero exit
codes other than `2` fail open by default." [read at source: https://docs.grok.com/build/agents-window/hooks]

### 2.5 Complaints

- Rules ignored (model): AndyRoid, 13 Oct 2025 — Cursor "routinely ignores" project rules; "What is the point of rules if
  they are ignored?" Staff: "Cursor sometimes follows rules inconsistently even when they're clearly formatted." Another
  user: with too many rules "the ai don't know how to focuses properly".
  [read at source: https://forum.cursor.com/t/why-does-cursor-ignore-rules/137219]
- Rules ignored (harness bug): RayGraham, 20 Apr 2026, v3.1.17 — "None of my rules with `alwaysApply: true` are being
  honored at all." Staff: "This is a genuine bug, not model confabulation"; the rules "are being placed in the requestable
  section of the prompt instead of being directly injected." Fixed in 3.2; reopened 3 Jun 2026 for plugin rules.
  [read at source: https://forum.cursor.com/t/alwaysapply-true-rules-are-being-completely-ignored-now/158551]
- Plugin rules: `alwaysApply: true` "automatically downgraded" to Applied Intelligently (Pilotm1n, 10 Mar 2026); fixed
  Jun 2026. [read at source: https://forum.cursor.com/t/plugin-rules-with-alwaysapply-true-are-silently-downgraded-to-applied-intelligently/154223]
- Memory did not stop a violation: rik1shah, 21 Nov 2025, thread "Sonnet-4.5 Violating Explicit User Instructions Despite
  Saved Memory" — "The AI assistant repeatedly implements code changes without user permission".
  [read at source: https://forum.cursor.com/t/sonnet-4-5-violating-explicit-user-instructions-despite-saved-memory/143508]
- Memories switch themselves back on: charles, 27 Aug 2025 — "Disable memories feature. Use app, see memories in use, see
  it switched back on." [read at source: https://forum.cursor.com/t/1-5-6-memories-wont-stay-off/132189]
- Loss on removal: pumanitro, 25 Nov 2025 — "I lost my intellectual property of these memories."
  [read at source: https://forum.cursor.com/t/are-my-memories-gone/144057]
- Secrets worry at launch: DaveS, 2 Jun 2025 — "the only concern is my company data like server IP address, secret, etc."
  [read at source: https://forum.cursor.com/t/0-51-memories-feature/98509]
- Hidden second rule store: Charles_Gourdin, 8 Sep 2026 — "Bugbot's learned rules: they live only in the Cursor
  dashboard." "This creates a second, non-versioned rule store that can become redundant or conflict with repository
  rules." [read at source: https://forum.cursor.com/t/api-or-git-based-workflow-to-promote-bugbot-learned-rules-into-repository-rules/171018]

---

## 3. Windsurf / Cascade (now documented under Devin Desktop)

- **Memories (Cascade plugin docs):** "Cascade can automatically generate and store memories if it encounters context that
  it believes is useful to remember." Manual: prompt "create a memory of ...". Scope: "Memories generated in one workspace
  will not be available in another." "Creating and using auto-generated memories do NOT consume credits." Editable in the
  Customizations panel. No approval step, no expiry, no source/why field described.
  [read at source: https://docs.devin.ai/windsurf/plugins/cascade/memories.md]
- Auto-generated memories live only on the local machine, and the docs steer durable/shared knowledge to a rule file or
  `AGENTS.md`. [unverified: search snippet of the Windsurf docs; the page I opened did not contain that sentence]
- **Rules (same page):** global `global_rules.md`; workspace `.windsurf/rules` (also in subdirectories and parents up to
  the git root); "Rules files are limited to 12000 characters each." Enterprise system-level rules in OS directories
  (e.g. `/etc/windsurf/rules/*.md`) that "cannot be modified by end users without administrator permissions".
  The 6,000-character cap on `global_rules.md` appears only in search snippets. [12,000: read at source; 6,000: unverified]
- **Current Devin Desktop page:** rules in `.devin/rules/*.md` with `trigger` frontmatter: `always_on`, `glob` (with
  `globs`), `model_decision` (with a description), `manual`. `AGENTS.md`, `AGENTS.local.md`, `AGENT.md`; legacy
  `.windsurf/rules`, `.windsurfrules` "imported by default". No character limit stated; "Rules are in the context of every
  session, so they cost tokens on every message." **Auto-generated memories are not described on this page at all**
  (memory is mentioned once, in a sentence about cloud setup). [read at source: https://docs.devin.ai/desktop/cascade/memories.md]
  Whether Devin Desktop dropped Cascade's auto-memories or just documents them elsewhere: [unverified].
- **Enforcement:** none in rules/memories.
- **Complaints:** I could not open any first-hand Windsurf complaint thread (Reddit did not surface in search). Third-party
  troubleshooting guides say Cascade never expires memories and that conflicting old memories cause contradictory advice;
  one such source is a vendor selling a competing memory layer. [unverified]

---

## 4. Cline (Apache-2.0) and Roo Code (Apache-2.0, archived)

- **Cline rules:** workspace `.clinerules/` or `.cline/rules/`; global `~/Documents/Cline/Rules` (also `~/.cline/rules`,
  `~/.agents/AGENTS.md`). Conditional rules via `paths` frontmatter: "A rule activates if any pattern matches any file in
  your context." "Rules without frontmatter are always active." "Without conditionals: every rule loads for every
  request." Per-rule on/off toggle in the UI. `/newrule` creates a rule interactively. Auto-detects `.cursorrules`,
  `.windsurfrules`, `AGENTS.md`. "Rules consume context tokens. Avoid lengthy explanations or pasting entire style guides."
  [read at source: https://docs.cline.bot/features/cline-rules]
- **Memory Bank:** a custom-instructions *pattern*, not a product feature. Six files: `projectbrief.md`,
  `productContext.md`, `activeContext.md` ("updates most frequently"), `systemPatterns.md`, `techContext.md`,
  `progress.md`. The instruction text: "I MUST read ALL memory bank files at the start of EVERY task - this is not
  optional." "update memory bank" "Triggers a full documentation review and update." No staleness mechanism; no scoping;
  no schema. [read at source: https://docs.cline.bot/prompting/cline-memory-bank]
- **Known cost:** "The downside of memory bank is extra cost upfront for each of your smaller tasks." Measured per-file
  read cost on Claude: `techContext.md` $0.0148, `systemPatterns.md` $0.0211, `activeContext.md` $0.0369 — every task.
  The same article reports a model skipping the memory read and "wrongly added the date column back."
  [read at source: https://kangax.substack.com/p/memory-bank-and-the-many-failures, Juriy, 11 Apr 2025]
  "5,000 to 25,000 tokens on every turn" comes from a third-party marketing guide. [unverified]
- I did not find a first-hand GitHub issue about Memory Bank staleness. [unverified]
- **Roo Code:** `.roo/rules/`, mode-specific `.roo/rules-{modeSlug}/`, global `~/.roo/rules/`, `AGENTS.md`; workspace wins
  over global. No memory feature. Distinct idea: rules scoped by **mode** (code / architect / debug), i.e. by task type
  rather than by path. [read at source: https://roocodeinc.github.io/Roo-Code/features/custom-instructions]

---

## 5. OpenAI Codex CLI (Apache-2.0)

- **AGENTS.md:** chain built "once per run". Global `~/.codex`: `AGENTS.override.md` first, else `AGENTS.md` ("only the
  first non-empty file at this level"). Project: root down to cwd, "at most one file per directory", checked in order
  `AGENTS.override.md`, `AGENTS.md`, then `project_doc_fallback_filenames`. "Files closer to your current directory
  override earlier guidance because they appear later in the combined prompt." Codex "stops adding files once the combined
  size reaches the limit defined by `project_doc_max_bytes` (32 KiB by default)."
  [read at source: https://learn.chatgpt.com/docs/agent-configuration/agents-md]
- **Rules = real enforcement.** `.rules` files (Starlark) under `rules/` beside each config layer
  (`~/.codex/rules/default.rules`; `<repo>/.codex/rules/` only when the project layer is trusted). Each `prefix_rule()`
  has `pattern` (command prefix), `decision` (`allow` / `prompt` / `forbidden` — "Block the request without prompting"),
  optional `justification` ("A non-empty, human-readable reason for the rule"), and `match` / `not_match` examples that
  "Codex validates when it loads your rules" (inline unit tests). "Codex applies the most restrictive decision when more
  than one rule matches." Compound `bash -c` commands joined by `&&`, `||`, `;`, `|` are split and each part checked.
  Test with `codex execpolicy check --pretty --rules <file> -- <command>`. Codex "may propose a `prefix_rule` for you during
  escalation requests." Marked experimental. [read at source: https://learn.chatgpt.com/docs/agent-configuration/rules]
- **Memories (added 2026, off by default):** "Local Codex memories are off by default." Background generation from
  eligible past chats; "Codex skips active or short-lived sessions, redacts secrets from generated memory fields"; waits
  for a chat to go idle; skipped when rate-limit headroom is low. Stored under `~/.codex/memories_v2/` (or existing
  `memories/`). "Treat these files as generated state." No approval step described. "Keep required team guidance in
  `AGENTS.md` or checked-in documentation." "Treat memories as a helpful recall layer, not as the only source for rules
  that must always apply." Option `memories.disable_on_external_context` excludes chats that used MCP or web search (a
  prompt-injection guard). [read at source: https://learn.chatgpt.com/docs/customization/memories.md]
- **Internals:** two phases — per-rollout extraction (`raw_memory`, `rollout_summary`), then one global consolidation
  sub-agent (no approvals, no network) that updates `MEMORY.md`, `memory_summary.md`, `skills/`. Forgetting by disuse:
  memories whose `last_usage` is outside `max_unused_days` are dropped from selection; ranking by `usage_count` then
  recency. The memories root is a git repo so consolidation sees a diff. No per-project scoping is described.
  [read at source: https://raw.githubusercontent.com/openai/codex/main/codex-rs/memories/README.md]
- **Complaints:**
  - guidedways, 3 Mar 2026, issue still open: "Codex silently truncates `AGENTS.md` at `32 KB` (roughly 600–800 lines)."
    "Any instructions past that limit are dropped and never sent to the model."
    [read at source: https://github.com/openai/codex/issues/13386]
  - Discussion "Memories in Codex" #12567 [read at source: https://github.com/openai/codex/discussions/12567]:
    oliviacraft (1 May 2026) "Memories about API patterns go stale as libraries upgrade."; jeemitsha (29 Apr 2026)
    "Auto-extraction is a footgun for sensitive codebases"; alexein-taha (20 Nov 2026) "cross-project recall causes the
    worst surprises."; ryanjordan11 (24 Nov 2026) "durable memory must not be silently controlled by the model.";
    soul-sol (10 Sep 2026) the failure mode is "a memory written from an unverified outcome."; forgottenlab (27 Nov 2026)
    memory should not "introduce another significant source of token consumption."
  - "80% of the memories it generates are garbage and wrong" and "memory summarization ate up my whole 5hr quota while I
    was idling" are quoted by third-party blogs from Reddit. [unverified]

---

## 6. Aider (Apache-2.0)

Conventions are a plain file loaded read-only: "`aider --read CONVENTIONS.md`" or `/read`, or a `read:` list in
`.aider.conf.yml`; "it is marked as read-only, and cached if prompt caching is enabled." No memory feature, no scoping, no
staleness handling, no enforcement. [read at source: https://aider.chat/docs/usage/conventions.html] The repo map was not
re-read for this report. [unverified]

## 7. Amp (proprietary)

- `AGENTS.md` in cwd and "parent directories (up to `$HOME`) are always included"; "Subtree `AGENTS.md` files are included
  when the agent reads a file in the subtree." Fallback: `AGENT.md` or `CLAUDE.md`; also reads `.claude/rules/`.
- **Scoped guidance via @-mention + globs:** "you can specify `globs` in YAML front matter of mentioned files."
  "Mentioned files with `globs` will only be included once Amp reads, edits, or creates a file matching any of the globs."
  `paths` works the same as `globs`. "@-mentions in code blocks are ignored".
- No memory feature described. [all read at source: https://ampcode.com/docs/customize/agents-md]

## 8. Devin (proprietary)

- **Knowledge is deprecated**: it "will be removed in a future update"; "Existing Knowledge is being migrated to" Skills in
  Plugins. [read at source: https://docs.devin.ai/product-guides/knowledge, https://docs.devin.ai/onboard-devin/knowledge-onboarding]
- As designed: each item = content + mandatory **trigger description** ("all Knowledge requires a trigger description").
  "Devin retrieves Knowledge when relevant, not all at once or all at the beginning."
- Capture: "Devin will automatically suggest Knowledge to remember based on your feedback in chat." The person can edit
  "before saving, or dismiss the Knowledge if it's not helpful." (model-suggested, human-approved.)
- Scope by pinning: no repo = retrieved only when relevant; specific repo = "always used whenever Devin is working in that
  specific repo"; all repos = always.
- Advice: "Create specific Knowledge that is targeted at one workflow or action."
- Auto-ingests `.rules`, `.mdc`, `.cursorrules`, `.windsurf`, `CLAUDE.md`, `AGENTS.md`; and "will automatically generate
  repo knowledge based on the existing READMEs, file structure and contents".
- No expiry or staleness mechanism described. No first-hand complaint thread found; a Medium guide's "Mocha -> Vitest"
  stale-knowledge example is illustrative only. [unverified]

## 9. Others — only the distinct ideas

- **Gemini CLI (Apache-2.0):** three tiers including just-in-time: "When a tool accesses a file or directory, the CLI
  automatically scans for `GEMINI.md` files in that directory and its ancestors". `/memory show` prints the concatenated
  context. [read at source: https://geminicli.com/docs/cli/gemini-md/] The `save_memory` tool writing under
  "## Gemini Added Memories" in `~/.gemini/GEMINI.md` is in search snippets and mirrors only; the current official page no
  longer documents it and says memory is edited with `write_file` / `replace`. [unverified]
  **Auto Memory (experimental, off by default)** is the most carefully gated design found: background agent mines sessions
  "idle for at least three hours and contain at least 10 user messages"; outputs "unified diff `.patch` files" and
  `SKILL.md` drafts; "All candidates are held in a project-local inbox until you approve or discard them" (`/memory
  inbox`); "No candidates are applied automatically."; it "cannot directly edit active memory files, settings,
  credentials, or project `GEMINI.md` files"; the extractor is instructed to redact secrets.
  [read at source: https://geminicli.com/docs/cli/auto-memory/]
- **Kiro:** steering in `.kiro/steering/` with `inclusion: always | fileMatch (fileMatchPattern) | manual | auto (name +
  description)`. "AGENTS.md files do not support inclusion modes and are always included." Best practice: explain why
  decisions were made; "Never include API keys, passwords, or sensitive data." [read at source: https://kiro.dev/docs/steering/]
  Hooks: 18 trigger types including Prompt Submit, Pre Tool Use ("Can validate and block tool usage"), Post Tool Use, File
  Save, Agent Stop; actions are a shell command or an agent prompt. [read at source: https://kiro.dev/docs/hooks/, https://kiro.dev/docs/hooks/types/]
- **OpenCode (MIT; repo now `anomalyco/opencode`):** `AGENTS.md` with `CLAUDE.md` fallback; nested files "loaded
  nearest-first and deduplicated"; `instructions` array takes files, globs and HTTP(S) URLs. Honest about conflicts:
  "OpenCode combines the files and does not resolve conflicts between them." No memory. [read at source: https://opencode.ai/docs/rules/]
- **JetBrains Junie:** the guidelines page redirected to `junie.jetbrains.com/docs/`, which returned empty text. [unverified]
- **AGENTS.md standard (MIT repo `agentsmd/agents.md`):** "stewarded by the Agentic AI Foundation under the Linux
  Foundation"; "used by over 60k open-source projects"; plain Markdown, no schema; "The closest AGENTS.md to the edited
  file wins; explicit user chat prompts override everything." Staleness guidance is one line: "Treat AGENTS.md as living
  documentation". [read at source: https://agents.md/]

---

## 10. Comparison table

Capture: M = manual, S = model-suggested with approval, A = automatic. "—" = not described in the docs I read.

| Tool | Capture | Schema beyond free text | Scoping / retrieval | Staleness | Enforcement | Approval |
|---|---|---|---|---|---|---|
| Copilot Memory | A (S in app/CLI) | subject, fact, citations, reason | per repo; user prefs separate; most recent | citation check before use; up/down votes; expiry default 90 d (7–180; 28 d at launch) | none | prompt in app/CLI; none in cloud agent / review |
| Copilot instructions | M | `applyTo`, `excludeAgent` | glob; nearest AGENTS.md | — | none | n/a (git) |
| Cursor rules | M | description, globs, alwaysApply | always / model-decided / glob / manual | — | hooks (separate) can deny | n/a (git) |
| Cursor Memories | A, then S | — | per project, per user | — | none | added in 1.2; feature removed in 2.1 |
| Bugbot learned rules | A | candidate / active / disabled | per repo | auto-disabled on negative signal | none | none |
| Windsurf memories | A / M | — | per workspace, local | none | none | none |
| Windsurf / Devin Desktop rules | M | trigger, globs, description | always_on / glob / model_decision / manual | — | none | n/a |
| Cline rules | M | `paths` | glob or always | — | none | n/a |
| Cline Memory Bank | A by instruction | six fixed files | read all, every task | none | none | none |
| Codex AGENTS.md | M | none | root-to-cwd chain, 32 KiB cap | — | none | n/a |
| Codex rules | M / S | pattern, decision, justification, match / not_match | command prefix | — | **forbidden / prompt** | proposes rule on escalation |
| Codex memories | A (opt-in) | raw memory, summaries, usage count | global store | drop after `max_unused_days` | none | none |
| Aider | M | none | whole file | — | none | n/a |
| Amp | M | `globs` on @-mentioned files | on matching file read/edit | — | none | n/a |
| Devin Knowledge | S / M | trigger description, pin | trigger match; pinned repo | none | none | edit / dismiss suggestion |
| Gemini Auto Memory | S | patch files, skill drafts | per-project inbox | — | none | **inbox, nothing auto-applied** |
| Kiro steering + hooks | M | inclusion, fileMatchPattern, description | always / fileMatch / auto / manual | — | Pre Tool Use hook can block | n/a |

Observations from the table [my synthesis of the sources above]:
1. Only **one** product (Copilot Memory) stores why (`reason`) and where-from (`citations`) as fields. The hackathon judge
   checks "why, where it came from, and where it applies" — almost nobody ships that schema.
2. Only Copilot Memory, Codex memories and Bugbot learned rules have **any** automatic retirement. Every rules-file system
   relies on humans for staleness.
3. Nobody ends a rule on a **condition** ("until the migration lands"). Job 2's first half is open ground.
4. Enforcement always lives in a **separate mechanism** from memory (Codex rules, Cursor hooks, Kiro hooks). No product
   promotes a repeatedly broken written rule into a block automatically. Job 6 is open ground.
5. The four activation modes (always / glob / model-decided-by-description / manual) have converged across Cursor,
   Windsurf, Kiro, and partly Cline, Amp, Copilot.

---

## 11. Evidence against popular assumptions

- **"Auto-saved memories help."** Cursor shipped sidecar auto-memories, added approvals one release later "to preserve
  trust", then removed the feature and told users to move the content into rules files. Codex ships memories off by
  default and says not to rely on them for rules. Gemini's version applies nothing without an inbox approval. The products
  that tried silent auto-save moved away from it. [sources in sections 2.2, 5, 9]
- **"More context/instructions is better."** ETH Zurich, "Evaluating AGENTS.md: Are Repository-Level Context Files Helpful
  for Coding Agents?" (Gloaguen et al., arXiv:2602.11988, v1 12 Feb 2026, v3 29 Sep 2026): "providing context files does
  not generally improve task success rates ... while increasing inference cost by over 20% on average"; holds "for both
  LLM-generated and developer-committed context files"; "repository overviews, although popular and recommended by model
  providers, are not helpful"; but "instructions in the context files are well followed" and are "useful for specifying
  non-standard coding practices". [read at source: https://arxiv.org/abs/2602.11988 — abstract only, not the full paper]
  Design reading: keep only non-obvious, project-specific rules; never store repo overviews.
- **"Bigger instruction files are safe."** Codex drops everything past 32 KiB without telling the user (issue #13386,
  open). Windsurf caps rule files at 12,000 characters. Copilot code review stopped reading at 4,000 characters until
  June 2026. [sources in sections 1.3, 3, 5]
- **"If it's written down, the agent will follow it."** Cursor staff: rules are followed "inconsistently even when they're
  clearly formatted". GitHub PM: instructions "may not be able to deterministically influence" code review. GitHub docs:
  "a stored fact should not be relied on as a rule that will always be followed." A saved Cursor memory did not stop the
  violation it described. Advice is not enforcement. [sources in sections 1.1, 1.4, 2.5]
- **"The harness always delivers the rule."** Twice in 2026 Cursor silently demoted `alwaysApply` rules to on-request.
  A plugin should be able to show what it injected (a `/memory show` equivalent) so a missing rule is visible. [section 2.5]
- **"Read everything at the start of every task."** Cline's Memory Bank does exactly this; its documented downside is
  "extra cost upfront for each of your smaller tasks." [section 4]
- **"A learned-rules store can live outside the repo."** Bugbot users call it "a second, non-versioned rule store that can
  become redundant or conflict with repository rules." [section 2.5]
- **Counter-evidence in favour of memory:** Copilot's +7-point PR merge rate with citation-verified memories is the only
  quantified positive result found, and it comes with verification, repo scoping and expiry attached. [section 1.1]

---

## Ideas worth borrowing

- **Citation-anchored entries, checked before use.** Store each memory with the file paths (and optionally a quoted line)
  it depends on; before surfacing it, check the path/line still exists and mark it stale if not. Source: Copilot Memory
  blog. Jobs: 2 (stale because code moved), 1 (where it came from). Cost: M. Risk: over-eager invalidation when code moves
  harmlessly — mark "needs review" rather than delete; a deterministic file-exists/grep check is cheaper and more reliable
  than asking the model to verify.
- **Four-field schema plus provenance: subject / fact / reason / citations, with who-said-it and date.** For user-stated
  decisions, the citation is the person's own words. Source: Copilot Memory concept doc. Jobs: 1, and the judge's
  "why / where from / where it applies" check. Cost: S. Risk: verbatim quotes can carry a secret — run the secret filter
  on the quote before saving.
- **Four activation modes with a trigger description: always / glob / model-decided / manual.** Source: Cursor, Windsurf,
  Kiro, Devin Knowledge. Job: 3. Cost: S–M (Claude Code already has path-scoped `.claude/rules/` and nested CLAUDE.md to
  build on; Amp even reads `paths` the same way). Risk: model-decided retrieval misses with vague descriptions — require a
  concrete trigger line per entry.
- **Expiry and end conditions as first-class fields.** Default review-by date (Copilot: 90 days, reset only on validated
  use, not on mere retrieval) plus an explicit "ends when" condition that a hook checks. Source: Copilot Memory; the
  end-condition part is new. Job: 2. Cost: M. Risk: a three-try scored scenario is short — time-based expiry will never
  fire there, so the condition-based ending matters more than the clock.
- **Supersede, don't append.** When a fact is contradicted, write a corrected entry that replaces the old one (Copilot's
  "store a corrected version"); keep one entry per subject key and force a decision on collision. Source: Copilot blog; HN
  commenter's (topic, decision_type) hash. Job: 5. Cost: M. Risk: wrong merge deletes a still-valid rule — keep the old
  text in a superseded log, out of context.
- **Promote a repeatedly broken rule to a deterministic block with a justification and inline test cases.** Codex
  `prefix_rule(pattern, decision="forbidden", justification, match, not_match)`; Cursor/Kiro pre-tool hooks returning deny
  with an agent-facing message. Source: Codex rules docs, Cursor hooks docs. Job: 6, extension "back an instruction with a
  check". Cost: M. Risk: over-blocking; the deny message must say why and what to do instead; fail-open vs fail-closed
  must be chosen deliberately (Cursor fails open on hook crash).
- **Approval before save, with scope stated in the prompt; nothing applied silently.** Gemini's inbox of patch files;
  Copilot's permission prompt naming the scope; Cursor's retrofit of approvals. Source: sections 1.1, 2.2, 9. Jobs: 1, 5,
  secrets. Cost: S. Risk: prompt fatigue — but in the final round "the person accepts every change", so proposing as a
  small readable diff is cheap.
- **Durable memory lives in versioned repo files, not a hidden store.** Cursor's end state, Codex's advice, the Bugbot
  complaint. Source: sections 2.2, 2.5, 5. Jobs: 5, and the judge reads "what your plugin kept". Cost: S. Risk: repo files
  are read by everyone — more reason to keep secrets out.
- **Candidate -> active -> disabled lifecycle driven by evidence.** New lessons start as candidates; promote when they
  change an outcome or recur; disable on negative signal. Source: Bugbot learning blog; Codex `usage_count` /
  `max_unused_days`. Jobs: 4, extensions "retire instructions that never matter" and "keep only if the outcome changes".
  Cost: L for real replay, S for usage counting. Risk: needs signal the plugin may not have in a short run.
- **Budget and visibility.** Hard cap on always-loaded text, loud warning when over (the opposite of Codex's silent 32 KiB
  cut), and a command that prints exactly what was injected and why. Source: Codex issue #13386, Gemini `/memory show`,
  ETH Zurich cost finding. Job: 5. Cost: S. Risk: none significant.
- **Secrets: redact at extraction and exclude tainted sessions.** Codex redacts secrets from generated memory fields and
  can exclude chats that used MCP/web search; Gemini instructs the extractor to redact; Kiro says never include keys in
  steering. Source: sections 5, 9. Serves: secrets rule (a kept secret scores 0). Cost: S–M. Risk: model-instructed
  redaction is not a guarantee — add a deterministic pattern filter on every write path.
- **Scope by task type as well as path.** Roo's mode-specific rule folders; Copilot's `excludeAgent`. Source: section 4,
  1.3. Job: 3 ("folder, task or moment"). Cost: M. Risk: task classification is fuzzy; a trigger description may cover it
  more simply.

## Could not verify

- The changelog entry (and date) that moved Copilot Memory's expiry from 28 to 90 days; GitHub's concept doc (90, range
  7–180) and VS Code's doc (28) currently disagree.
- Independent replication of GitHub's 83% -> 90% merge-rate result.
- The "LET-coding" GitHub community discussion about citation-linked memories being silently dropped (third-party report only).
- Cursor's original Memories doc page (sidecar wording) — URL now redirects to the docs home; quote is from a search snippet.
- Whether Cursor's memory backend still works after the 2.1 UI removal (staff replies conflict; second reply seen only in a snippet).
- Bugbot `.cursor/BUGBOT.md` details — search snippets only; the Bugbot docs page itself was not opened.
- Windsurf: the 6,000-character `global_rules.md` cap; the "memories live only on your machine" sentence; whether Devin
  Desktop still has auto-generated memories; any first-hand user complaint thread (Reddit not reachable via search).
- Cline Memory Bank "5,000–25,000 tokens per turn" figure; any first-hand GitHub issue on Memory Bank staleness.
- Codex: numeric defaults for `max_unused_days`; whether memories are project-scoped (a commit summary in a snippet says
  one shared root, no per-cwd buckets); the Reddit quotes about "80% garbage" and quota burn.
- Gemini `save_memory` tool behaviour (current official page no longer documents it); how much of Gemini CLI still applies
  after the Antigravity CLI replacement banner.
- JetBrains Junie guidelines (page returned empty text).
- Aider repo map (not re-read).
- Devin Knowledge: deduplication behaviour and any first-hand complaints.
- The ETH Zurich paper beyond its abstract (per-agent numbers, methodology) — another research area may cover it.
- Corporate facts behind the redirects (why Cursor docs resolve to docs.grok.com, Windsurf docs to docs.devin.ai): I
  report only what the pages show.
- Copilot discussion #155450 (multi-root workspaces) and localized docs still stating the 4,000-character limit — snippets only.
