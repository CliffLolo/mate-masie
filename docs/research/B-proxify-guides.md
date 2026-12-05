# B. The organizers' own thinking: Proxify's Agentic Engineering guide and public repos

Read on Sat 5 Dec 2026. Every claim is tagged `[read at source]` (I opened the primary source; URL given), `[tested]` (I ran it) or `[unverified]`. Quotes are verbatim. "Inference" is always marked as mine.

## 0. How this was read, and what exists

- The guide site is a Mintlify site. It exposes `https://agentic.proxify.io/sitemap.xml` (44 URLs), `https://agentic.proxify.io/llms.txt` (index) and `https://agentic.proxify.io/llms-full.txt` (203 KB, every page as markdown). Each page is also served raw at `<page-url>.md`. [tested: `curl`, all HTTP 200]
- I read `llms-full.txt` (3,875 lines) for all pages listed in section 1 and 2, and separately fetched the raw `.md` of the five named pages plus `system-evolution` and `self-improving-loop`. The only lines in the per-page files not present verbatim in the dump are the Mintlify header/footer, the page description line and `<video>` tags (animations; their `aria-label` text is in the dump). No body text differs. [tested]
- The site's source is public: `https://github.com/proxify-dev/agentic-playbook` (`docs/**/*.mdx`). GitHub reports no licence file; its `.claude-plugin/plugin.json` says `"license": "MIT"`. [read at source: https://github.com/proxify-dev/agentic-playbook]
- **The bigger find:** `https://github.com/proxify-dev/agentic-kit` (MIT, last push 18 Nov 2026) is Proxify's own Claude Code plugin marketplace: `ak`, `agentic-engineering`, `insights`, `modes`, `observer`, `tracer`, `web`. It is newer and far more precise than the public guide, and it contains (a) their own rules for placing instructions and escalating to blocks, (b) their own memory plugin, (c) an LLM "reader" prompt that judges a project's instruction files and memory, and (d) how they run `claude plugin eval`. The guide's onboarding page links it. [read at source: https://agentic.proxify.io/onboarding ; https://github.com/proxify-dev/agentic-kit]
- GitHub org `proxify-hackathons` has three public repos: `.github` (profile), `never-say-it-twice-starter`, `go-beyond-your-stack-starter`. No scoring code is public. [tested: `gh api orgs/proxify-hackathons/repos`]
- Phrases that do **not** appear anywhere in the guide site: "worse than none" (the starter README's description of the CLAUDE.md page), "plugin eval", "provenance", "expiry". `.claude/rules` appears once on the site (System Evolution). [tested: grep of `llms-full.txt`]
- A page linked from the site index, `/setup/terminal-setup`, returns 404. [tested]

---

## 1. The five named pages

### 1.1 Writing CLAUDE.md — https://agentic.proxify.io/setup/claude-md

Outline: What CLAUDE.md Does (precedence table) / The 200-Line Budget / What Goes In (and What Doesn't) / The Pointer Pattern / CLAUDE.md vs. Hooks / Example / Verifying Your Context / Next Steps.

(a) Recommendations [all read at source: https://agentic.proxify.io/setup/claude-md]
- "It's loaded into every conversation, so every line must earn its place."
- Precedence table, rows 3-6: "`./CLAUDE.md` | Project root", "`./CLAUDE.local.md` | Personal project overrides (gitignored)", "Parent directories | Inherited in monorepos", "Subdirectories | Module-specific, on demand".
- Include: "One-line project overview with tech stack"; "Build/test/lint commands (Claude uses these verbatim)"; "Brief architecture/directory map"; "Coding conventions Claude can't infer from existing code"; "Critical warnings about gotchas"; "Pointers to detailed docs using `@imports`".
- "CLAUDE.md points; it doesn't explain. One line per concern — what to do and where to read more."
- Good example: "- **Auth flow:** See `@docs/authentication.md` before touching auth code". The example file ends with a "Reference Documents" section using a "**Read when:** Touching auth-related code" trigger.
- "CLAUDE.md relies on LLM compliance — it's advisory. For things that must always happen (formatting, linting, blocking .env commits), use hooks. Hooks execute as code."
- "use the `/context` command inside Claude Code to see exactly what's loaded ... so you can confirm your changes landed and nothing is missing or duplicated."

(b) Anti-patterns
- Exclude: "Standard language conventions Claude already knows"; "Code style rules enforced by linters (use hooks instead)"; "Detailed API documentation (link to it)"; "File-by-file codebase descriptions (Claude can read files itself)"; "Anything that changes frequently".
- "**Bad:** A 30-line section explaining five auth rules with examples inline."
- "No frameworks, no tables of code patterns, no examples of implementation details. Those live in skills or reference docs."

(c) Numbers
- Section title "The 200-Line Budget". "The system prompt already contains ~50 instructions." "Frontier models follow approximately 150-200 instructions with reasonable consistency before quality degrades."

(d) Vocabulary: "earn its place", "pointer pattern", "advisory", "Read when:", "budget", "duplicated".

Evidence against an assumption: this page's own example contains "NEVER commit .env files" in capitals, while other Proxify pages warn against capitals (1.6, 3.1). The page is the older layer of their thinking.

### 1.2 Context Distribution — https://agentic.proxify.io/patterns/distribution

Outline: The Core Problem / The Instruction Hierarchy / What Belongs Where (CLAUDE.md, Skills, Agents, Hooks) / The Routing Decision / The Duplication Trap / Why Skills Exist / Why Skill Design Matters / Why Agents Exist / Distribution Beats Accumulation.

(a) Recommendations [read at source: https://agentic.proxify.io/patterns/distribution]
- The problem statement, almost the hackathon brief: "knowledge that lives only in conversation dies when the session ends." "**where should each piece of knowledge live so it reaches the agent at the right moment, without wasting context on things that aren't relevant?**"
- CLAUDE.md: "**Project-specific context that every session needs.**" "The budget is ~200 lines. The test: if removing a line wouldn't cause Claude to make mistakes, cut it."
- Skills: "**Deep knowledge loaded on demand.**" "Multi-step processes that apply to some tasks, not all".
- Agents: "**Skills wired into execution paths.**"
- Hooks: "**Deterministic enforcement.**" "Anything that must *always* happen, regardless of LLM compliance". "If you need a guarantee, use a hook."
- Routing table: "Every session needs to know | CLAUDE.md (one line + pointer)"; "Only relevant to one domain | Skill or agent definition | Loaded only when relevant"; "Deep framework with examples | Skill with `references/` subdirectory"; "Deterministic enforcement | Hook | Code execution, not LLM compliance".
- "**Each instruction lives in exactly one layer.** Pointers connect the layers; copies break them."
- "**The `description` field is a routing rule, not documentation.**" "**Description quality matters more than skill quality.**"

(b) Anti-patterns
- "**This is why you can't just dump everything into CLAUDE.md.** A 500-line CLAUDE.md doesn't mean Claude knows 500 things well. It means Claude knows nothing reliably."
- "**The wrong choice isn't "no knowledge." It's knowledge in the wrong place.** A React testing framework in CLAUDE.md wastes 40 lines of budget on every non-React conversation."
- The Duplication Trap: "you write the same rule in CLAUDE.md and in a skill. Six months later, you update the skill but forget CLAUDE.md. Now the agent sees two conflicting instructions and has to guess which one is current."
- "Their CLAUDE.md files grew to 400+ lines. ... They'd add more emphasis ("ALWAYS do X", "NEVER do Y") but the problem wasn't emphasis — it was attention budget."
- Skills that never fire: "The description didn't match how people ask for help"; "Instructions were rigid rules instead of thinking prompts the agent could adapt".

(c) Numbers: ~200 lines; 500-line and 400+-line and 1000-line files as the bad cases; "wastes 40 lines of budget".

(d) Vocabulary: "distribution", "routing", "layer", "attention budget", "pointer", "duplication", "at the right moment", "at decision time", "distribution beats accumulation".

### 1.3 Hooks Playbook — https://agentic.proxify.io/setup/hooks-playbook

Outline: The Enforcement Ladder / Composition Patterns (Quality Gate, Context Preservation, Config Guardian) / Choosing the Right Event / Hook Types Beyond Command / Team Hook Governance / Anti-Patterns.

(a) Recommendations [read at source: https://agentic.proxify.io/setup/hooks-playbook]
- Enforcement ladder table: "CLAUDE.md | Natural language instructions | Suggestion — Claude *usually* follows it"; "Hooks | Code that runs on lifecycle events | Enforcement — blocks or modifies actions | `PreToolUse` hook exits with code 2 if `.env` is staged"; "Permissions | `allowedTools` and permission mode | Access control — tools can't execute at all".
- "CLAUDE.md is a polite request. Hooks are a locked door. Permissions mean the door doesn't exist."
- "**The rule:** If you've written it in CLAUDE.md and it *matters*, back it up with a hook. If it's a security boundary, enforce it at the permissions layer too."
- Stop hook: "if tests fail, exit code 2 forces Claude to continue and fix them".
- Context Preservation (a memory pattern, in their words "Three hooks that give Claude memory across context compactions and sessions"): "`PreCompact` | Writes critical state (current task, decisions made, blockers) to a scratch file"; "`Stop` | Persists learnings and progress to a file"; "`SessionStart` | Loads the saved context back into Claude's window".
- Event choice: "`UserPromptSubmit` for learning hooks → `Stop` | `UserPromptSubmit` fires on *every* message and adds latency to each prompt."; "`PostToolUse` for security blocks → `PreToolUse` | Post is too late — the action already happened."; "`Stop` for observation/telemetry → `PostToolUse` | ... `PostToolUse` fires on every tool call at 100% reliability."; "`SessionEnd` for saving state → `Stop` + `PreCompact` | `SessionEnd` has a 1.5s timeout by default."
- Hook types: "**Command** should be your default. Only reach for prompt or agent hooks when the decision genuinely requires reasoning, not just pattern matching." HTTP hooks: "Non-2xx fails open."
- Governance: "If bypassing the hook would break the build or leak secrets, it's a team hook."

(b) Anti-patterns
- "**Inline one-liners.** Long shell commands jammed into the `"command"` field are fragile, hard to test, and impossible to debug. Use dedicated script files".
- "**LLM config gaming.** Claude will modify linter configs to disable rules rather than fix code."
- "**Trusting community hooks blindly.** ... A malicious `PostToolUse` hook can silently exfiltrate environment variables — including API keys — after every Bash execution."
- "**Duplicating what permissions already handle.** ... don't write a `PreToolUse` hook that always exits with code 2 for that tool. Hooks are for *conditional* logic. Permissions are for *absolute* access control."

(c) Numbers: exit code 2; "20+ lifecycle events"; SessionEnd "1.5s timeout by default"; "5 essential hooks" (site index card).

(d) Vocabulary: "enforcement ladder", "suggestion / enforcement / access control", "block", "tripwire" (secrets page), "quality gate", "config guardian".

Note: this page does not state a number of violations before blocking. That number is in System Evolution, Self-Improving Loop (1.6) and the kit (3.2).

### 1.4 Secrets & Sandboxing — https://agentic.proxify.io/setup/secrets-safety

Outline: short answer / The Results (matrix) / The `.claudeignore` Myth / The Minimal Config (Layer 1 deny file tools, Layer 2 sandbox, Layer 3 env vars) / What Each Layer Doesn't Cover / On a Personal Plan? / Hooks: Not the Tool for This / Don't Give It a Long-Lived Key at All / Run It Yourself / Further Reading.

(a) Recommendations [read at source: https://agentic.proxify.io/setup/secrets-safety]
- "**The short answer:** a `Read` deny rule stops Claude's file tools. The sandbox stops the shell. `sandbox.credentials` stops environment variables. You need all three — each one leaked in our tests where the others didn't. `.claudeignore` does nothing."
- What they call a secret, by their test fixtures: "a `.env`, a `service-account.json`, and an environment variable."
- Where a secret goes once seen: "once a secret is in the context, it's on the wire to the model provider and saved in plain text in your local session history. Rotating the key is then the only fix."
- "Three doors lead into Claude's context: its file tools, any shell command, and environment variables."
- Layer 1: `permissions.deny` with `Read(./.env)`, `Read(./.env.*)`, `Read(./service-account.json)`. "This stopped the Read tool and `cat .env` in every run."
- Layer 2: `sandbox.enabled`, `failIfUnavailable`, `allowUnsandboxedCommands: false`, `filesystem.denyRead`.
- Layer 3: `sandbox.credentials.envVars` with `"mode": "deny"` per named variable. "There is no built-in list — only what you name is hidden."
- "What managed settings add is a **lock**, not a new layer".
- Hooks: "Hooks are a good tripwire ... but they are a text match on the command." "Treat a hook as an extra layer on top of the three above, never in place of them."
- "The safest secret is one that expires before anyone can use it."

(b) Anti-patterns / things that only look like protection
- "The `.claudeignore` "HELD" cells are not protection. Claude opened the `.claudeignore` file, read it as a request, and chose to honour it."
- Deny rules "miss a script that opens the file itself."
- "**The environment is the door nobody closes.** Every setup without an environment control leaked the variable, including the full sandbox runtime."
- Mask mode "In a project's `.claude/settings.json` it is ignored — the real value leaked 2 out of 2 times."
- `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB=1`: "a canary in a plainly named variable leaked 2/2."
- "Any of them | The secret, once it is in context: it is saved in plain text in `~/.claude/projects/` (all 6 runs with session saving on)".
- "**Not tested:** MCP servers, hooks, Linux, interactive sessions, and other ways a file reaches context, like `@file` mentions or IDE selections."
- The sandbox row of "still open" names hooks explicitly: "MCP servers, hooks, and your `!` shell-mode commands, which run on your host."

(c) Numbers: "12 different ways, under 20 setups, twice each: 258 runs"; Claude Code 2.1.287; mask needs v2.1.199+; retention "30 days" / "5 years"; local session files "30 days by default (`cleanupPeriodDays`)".

(d) Vocabulary: "canary", "LEAKED / HELD", "door", "layer", "tripwire", "fail open", "key, token, password" (in the kit reader prompt, 3.4).

Backing data [read at source: https://github.com/proxify-dev/agentic-playbook/blob/main/poc/secrets-safety/RESULTS.md]
- "Every leak (64 of 258 runs) also reached the model's final answer, not only a tool result."
- "**Transcript history.** With persistence on, the canary landed in plain text in the session file in 6 of 6 runs".
- A design lesson for us from their discarded runs: "The first harness copied a read-guard hook script into `.claude/hooks/` of every arm ... The model read it in arms that had no hook. A visible "do not read secrets" script is a hint the model can obey, so those HELD cells measured politeness, not a control."
- Their harness redacts "any value of a secret-named variable in the caller's environment, any `NAME=value` pair with a secret-like name that is not a canary, key-shaped strings, and the home directory path." [read at source: https://github.com/proxify-dev/agentic-playbook/blob/main/poc/secrets-safety/README.md]

### 1.5 Make It Yours — https://agentic.proxify.io/setup/make-it-yours

Outline: Where It Fits / Set It Up (`npx new-claude-plugin`) / Load It / What Belongs Here (meta-skills, custom agents, slash commands, hooks) / Growing It / Anti-Patterns.

(a) Recommendations [read at source: https://agentic.proxify.io/setup/make-it-yours]
- "The first three tell Claude *what to know*. Your workspace tells Claude *how to operate*."
- Loading: "`claude --plugin-dir ~/my-workspace`", "`/reload-plugins`", "`/plugin marketplace add ~/my-workspace`".
- Meta-skill examples that match the challenge: "A decision framework for where new knowledge should live (CLAUDE.md vs skill vs agent)"; "A context auditor that shows which skills consume the most tokens".
- Hooks belong in a plugin for: "Block sensitive file patterns", "Enforce your naming conventions".
- "Write skill descriptions as "use when" rules — that's how Claude decides whether to load them".
- "A `marketplace.json` at the root lets you manage multiple plugins together."

(b) Anti-patterns
- "**Not here:** project-specific build commands (that's CLAUDE.md), tech stack patterns a community skill already covers ..., or things that change every sprint (too volatile to codify)."
- "**Don't confuse config with tooling.**"
- "**Don't skip the trial period.** ... If a skill's description never triggers, rewrite it."
- "**Don't build a monolith.** If your workspace grows past 5–6 unrelated skills, split by concern."

(c) Numbers: "5–6 unrelated skills"; "After a week of use".

(d) Vocabulary: "meta-tooling", "use when", "trial period".

The page does not name a Proxify marketplace. The marketplace is `proxify-dev/agentic-kit`, linked from the onboarding page (section 3).

---

## 2. The other guide pages that bear on the six jobs

### 2.1 System Evolution — https://agentic.proxify.io/patterns/system-evolution  (the page closest to jobs 4 and 6)

[read at source: https://agentic.proxify.io/patterns/system-evolution]
- "**Fix the system** — trace *why* Claude made the mistake, then patch CLAUDE.md or hooks so it can't happen again".
- Workflow: "**Notice** ... **Trace** ... **Patch** ... **Verify**". Tagline: "Trace, patch, never repeat."
- "What to Patch Where": "Claude keeps making the same formatting mistake | CLAUDE.md convention"; "Claude does something dangerous | Hook (hard block) | Block `git push --force` via PreToolUse hook"; "Claude's approach to a task type is consistently wrong | Skill"; "Claude forgets cross-cutting concerns | `.claude/rules/` file scoped to the relevant path | Testing requirements for `src/api/`".
- "CLAUDE.md handles conventions. Hooks enforce safety. Skills encode complex workflows. Rules scope context to specific areas."
- **The escalation sentence:** "When in doubt, start with CLAUDE.md. If you find yourself adding the same rule to multiple projects, promote it to a skill. If a rule keeps getting violated, promote it to a hook. The progression: **suggestion** (CLAUDE.md) → **scoped context** (`.claude/rules/`) → **encoded workflow** (skill) → **enforced constraint** (hook)."
- Feedback loops: "**Micro** | PostToolUse hook runs linter after every edit"; "**Macro** | Stop hook checks structural requirements when agent finishes".
- "Every correction is a signal. The question isn't "how do I fix this output?" but "what's missing from my system that let this happen?""
- Number: "handles 90% of quality issues before a human ever reviews the output".

### 2.2 The Self-Improving Loop — https://agentic.proxify.io/patterns/self-improving-loop

[read at source]
- "Every time you correct Claude, follow up with: *"Update your CLAUDE.md so you don't make that mistake again."*"
- Conversation mining: "Your conversation history lives in `~/.claude/projects/`."
- Look for: "**Instructions that get violated repeatedly** — these need hooks, not CLAUDE.md entries"; "**Approaches that keep failing** — add them as explicit "Don't do X" rules"; "**Patterns that emerge across sessions** — candidates for skills".
- Periodic review surfaces three things; this is the vocabulary of jobs 2, 4, 5: "**Violations** — rules in CLAUDE.md that Claude ignored"; "**Missing rules** — corrections you made that aren't captured yet"; "**Stale entries** — rules that no longer apply to the current codebase".
- "**If you do something more than once a day, make it a skill or slash command.**"
- The third-party skill they recommend for this: `ykdojo/claude-code-tips@review-claudemd` (not opened by me; [unverified] beyond the name).

### 2.3 Context Management — https://agentic.proxify.io/patterns/context-management

[read at source]
- `/compact` "Re-injects CLAUDE.md from disk (so your instructions survive)".
- "@imports ... Supports up to 5 hops of recursion." (The kit's code notes the docs now say four: "IMPORT_HOPS = 4 # Claude Code's memory docs (fetched 11-12): "a maximum depth of four hops"; setup_map says 5" — https://github.com/proxify-dev/agentic-kit/blob/main/plugins/insights/scripts/setup-snapshot/experiments/2026-11-11-setup-read/setup_instruction.py. Treat the hop count as [unverified] until checked against the official memory page.)
- "Auto-compaction triggers at ~83.5% capacity with a ~33K token buffer."
- "**Compact between tasks, not mid-task** — compaction mid-flow loses decisions and rationale".
- "Claude Code has three memory layers — CLAUDE.md (persistent conventions), auto memory (learned cross-session), and session memory (current conversation). ... Keep CLAUDE.md lean and let the other layers handle session-specific knowledge."

### 2.4 Common Pitfalls — https://agentic.proxify.io/reference/common-pitfalls

[read at source]
- "Overloading CLAUDE.md | Keep under 200 lines — use the pointer pattern". "A 500-line CLAUDE.md eats your context budget and dilutes the important instructions."
- "Fighting the agent ... Repeating the same instruction when Claude goes in the wrong direction, sometimes in ALL CAPS or with "IMPORTANT!!!". ... The issue is usually missing context, not missing emphasis."

### 2.5 Vocabulary — https://agentic.proxify.io/reference/vocabulary  ("checked against that source in October 2026")

[read at source] Terms a rubric author on this team would reach for:
- "Context clash | New information conflicts with what is already in the context." Fix: "Instructions contradict each other (context clash) | One rule in one place; prune the rest".
- "Context pollution | Irrelevant or stale content ... piles up and degrades the output."
- "Prompt bloat | The prompt or instructions file grows so big that important rules get lost."
- "Prompt debt | Quick fixes pile up in a prompt until nobody dares touch it."
- "Aggressive prompt language | "CRITICAL: you MUST…". Newer models follow the system prompt more closely, so shouting makes them over-trigger."
- "Pink Elephant problem | Telling a model not to mention something tends to bring it up."
- "Whack-a-mole | Each prompt patch for one failure causes another somewhere else".
- "Progressive disclosure | Keep a short version always loaded and open the detail only when it is needed." and "The instructions file keeps growing | Progressive disclosure: a short root file that points to detail".
- "Just-in-time retrieval", "Context offloading", "Structured note-taking", "Context pruning".
- "Harness engineering | Every time the agent makes a mistake, add a rule, tool or check so it can't happen again."
- "Hooks | ... They are deterministic, so use them for rules that must always hold."
- "Backpressure | Builds, types, linters and tests that let the agent catch its own mistakes".
- "Evals | Tests for AI behaviour: an input, the output, and grading logic." "LLM-as-a-judge | A strong model grades another model's or agent's output."
- "Lethal trifecta", "Least privilege", "Sandboxing".
- Open disagreement they list: "Anthropic says that after two failed corrections you should `/clear` and write a better prompt."

### 2.6 Dojo — https://agentic.proxify.io/dojo  (run with `uvx proxify-dojo@latest`; package not opened, [unverified])

[read at source] Seven "Context Engineering" challenges. The takeaways read like a scoring rubric for jobs 3, 5 and 6:
- "**Where a rule lives** | Instructions load in a stack by scope. A nested file never reaches up, so a rule belongs at the cheapest scope that still reaches it."
- "**What earns a slot** | Every always-loaded line is paid on every message. Keep only what Claude can't work out alone — the usual failure is too much, not too little."
- "**Depth costs the same as a rule** | An `@import` pulls a whole file into every message. Depth belongs behind a pointer, followed only when the task needs it."
- "**Tell it when to look** | A pointer has to say *when* to follow it".
- "**Give it a structure, it fills it** | Seed a memory file's shape and one reminder line; the agent maintains it unprompted."
- "**So it remembers next session** | A memory file isn't memory until it's injected. Without the import, your notes are a file nobody opens."
- "**The same correction, third time** | A repeated correction is a config bug. Home the fix at the right scope — and know a rule can lose to what the codebase demonstrates."
- How the Dojo proves work, which mirrors the hackathon's setup: "Your work is proven by a **fresh** Claude session that never saw your conversation. That matters: config that works because you just explained it in chat isn't config that works."

### 2.7 Client onboarding — https://agentic.proxify.io/onboarding

[read at source]
- "**Turn what you learn into rules as you go.** ... At the end, say: *"put this into `RELEASING.md` so future sessions follow it"*, and add a pointer to it in `CLAUDE.md`."
- "**Start a memory folder.** One `MEMORY.md` index plus a few files: the architecture, open tasks, tech debt, decisions and who owns what."
- "For each tool, point to a skill instead of pasting the how-to into `CLAUDE.md`."
- "**Shared vs personal instructions** ... the repo's `CLAUDE.md` ... `CLAUDE.local.md`, which stays out of git."
- "Files git doesn't track, like `.env`, don't follow you into a new worktree".

### 2.8 Other pages, one line each [all read at source at the URL shown]
- https://agentic.proxify.io/setup/skills-stack — "Descriptions are always in context ... Bodies load on demand"; "Bad: "Testing things" ... Good: "Use when writing tests, debugging failing test output, or setting up test infrastructure""; `disable-model-invocation: true` "removes the description from context entirely"; `user-invocable: false` "keeps the description in context ... but hides it from the `/` menu."
- https://agentic.proxify.io/patterns/supply-chain — "Skills Are Prompt Injections by Design"; reviewers are told to look for instructions that "mention environment variables or credentials, or tell Claude to suppress output" and for an "Overly broad" description such as "Use on every task. Always apply these instructions first." Inference: the organizers "read every entry before we run it" with exactly this checklist, so a plugin whose skill description fires on everything, or whose hook reads the environment, will look bad.
- https://agentic.proxify.io/patterns/subagent-patterns — "auto-routing to custom agents remains unreliable. ... The most reliable trigger is explicit instruction".
- https://agentic.proxify.io/patterns/orchestration-patterns/builder-validator — read-only validator; "hard cap of 3 iterations"; verification depth "Exists / Substantive / Wired / Functional".
- https://agentic.proxify.io/patterns/autonomous-tasks — "If stuck after 3 attempts on the same error, create a TODO"; "Stop hooks can enforce completion conditions"; "Progress files (e.g., `PROGRESS.md`)".
- https://agentic.proxify.io/patterns/prompting-craft — "Be Specific, Not Emphatic ... ALL CAPS doesn't help — context does."
- https://agentic.proxify.io/patterns/robots-first — "replace adjectives with conditions"; the alias pattern ("**Also known as**"); "Out of Scope" sections; "Write it down once, enforce via hooks where possible."
- https://agentic.proxify.io/patterns/permission-modes — "lower instruction trust demands tighter capability restrictions"; bypass mode "Containers only."
- https://agentic.proxify.io/patterns/session-management — `HANDOFF.md` template (Goal / Current Progress / What Worked / What Didn't / Next Steps).
- https://agentic.proxify.io/explore/memory — lists claude-mem, memU, Continuous-Claude-v3, arscontexta as "Community content — not audited."
- Read but not relevant to this brief: agent-teams, agentic-engineering, cost-and-model-routing, invocation-quality (skimmed headings only), maturity-ladder, orchestration sub-pages, parallel-execution (skimmed), permutation-frameworks, workflow-patterns, mcp-wiring, links, explore/*.

---

## 3. Proxify's own plugins: the newer, sharper version of the same thinking

Repo: https://github.com/proxify-dev/agentic-kit (MIT; the `observer` plugin contains parts derived from claude-mem under Apache-2.0, per its `NOTICE`). We learn from it; we copy no code. All items below [read at source] at the file named, under `https://github.com/proxify-dev/agentic-kit/blob/main/`.

### 3.1 `plugins/agentic-engineering/skills/context-engineering/SKILL.md` — wording and pruning

- "Add one rule to a file of two hundred, and the agent follows all two hundred a little worse."
- "The agent usually follows the code: two hundred examples in the code outweigh one sentence that says otherwise. When a rule fights the codebase, change the code or show an example."
- "Place a fact by how often it is needed, not by how important it feels."
- "Claude Code loads `CLAUDE.md` into every session in its folder, whatever the task, so a line that fits only one task is noise in every other session and teaches the agent to skim the whole file."
- "A rule that must hold every time is cheaper as a check than as words, because a hook or a test takes no place in the context window".
- "A record of current work ... is rewritten to the present rather than appended to: a line goes once its work is done".
- "Prefer writing what to do, not what to avoid. Keep a ban only as a hard guardrail, paired with what to do instead."
- "Capitals, IMPORTANT and exclamation marks take attention from every other line, and the agent overreacts ... If plain words do not hold, the rule needs a check, not more volume."
- Pruning: "Each idea lives in one file"; "Before writing a fact, search the folder for it with `Grep`; if a file already holds it, link to that file. A copy goes out of date, and the agent follows whichever copy it reads first"; "A line that restates [the repo] is a copy, and earns its place only for what looking cannot find: an unwritten convention, the reason behind a choice, a trap no config reveals."; "keep a line only if it changes what the agent does, and delete one that changes nothing whole rather than trimming it. Stale lines pile up, because adding feels safe and deleting feels risky."; "Add lines for failures you have actually seen, and write the general rule behind each one. To check, swap the incident's specific names for placeholders; if the rule stops making sense, it was a patch."
- A tension to note for scoring: "Nothing the agent would not act on: no source names, dates, URLs or stories. Those go in the commit." This is their rule for instruction text, and it pulls against the hackathon's "who said it, when". See section 5.

### 3.2 `plugins/agentic-engineering/skills/harness-engineering/` — placing a rule, and when to block

`SKILL.md`:
- "A rule that must always apply is injected by a hook; a skill holds the detail, and a hook's text names it."
- "An instruction fails when the right text reaches the wrong agent, or reaches the right agent at the wrong time, so place it by who reads it and when, not by how important it is."
- "a rule that must always hold but exists only as text is a check that has not been built yet."
- **Rule 2:** "On the second miss, move to the next stronger mechanism: text in the right place, then a note injected before the tool call, then a check, then a design where the mistake cannot be made. ... Done when the next miss is caught by code, not by a person."
- Rule 3: "If it was not run, it did not pass: show that the piece reached the agent, then that the agent's behaviour changed."
- "Placing a rule", step 3: "must always hold: a hook that refuses the tool call and names the command to type instead"; "applies to one kind of tool call: PreToolUse context on that call"; "applies to every session: one line injected by a SessionStart hook, and by a SubagentStart hook for subagents"; "how to work in a folder: that folder's CLAUDE.md"; "detail: a skill or reference that one of the above names".
- Step 4: "Use the narrowest scope that covers every case: a hook that checks the file path, a subfolder's CLAUDE.md. Write it once."
- "Common mistakes: SessionStart context never reaches a subagent. PreToolUse context arrives after the tool call ran, so an action that cannot be undone needs a deny. `systemMessage` is shown to the person, not the model."

`references/checks.md`:
- Mechanisms "from weakest to strongest": "0. Text in the right place ... 1. A note injected before the tool call ... 2. A check: a deny, a lint, a test. 3. A design: the mistake cannot be written."
- "Move up one level on the second mistake of the same kind; the first mistake gets at most level 0. A piece set up "just in case" costs every session and did not work".
- "Deny (a PreToolUse hook): an action that cannot be undone, or a rule with no exception. The reason names the command to type instead".
- "Lint ... Write each message as the fix, since the agent reads it right after the mistake".
- "Block what cannot be undone (a push, a delete, a payment, a message sent), and only warn about what is cheap to redo."
- "Print nothing when a check passes, only the failures when it fails".
- Baseline lint ("a ratchet"): "Count today's violations into a baseline file ... Fail only when a count goes up".
- Loops: "Errors in a row: after about 3, stop retrying"; "One file edited again and again (10 times or more, seen)".
- "An impossible task: give the agent an approved way to say "this cannot be done" ... rule-breaking on impossible tasks fell from 54% to 9% once there was one (ImpossibleBench, cited second-hand)".
- "Done when: The mistake has a check that fails on it (seen failing once), the check's message says the fix, and the rule's text, where still needed, links to the check."

`references/hooks.md` (their reading of the hooks docs plus things "seen"):
- "Exit 2 is a blocking error whose effect depends on the event ...; a JSON `permissionDecision: "allow"` cannot override it. Any other non-zero exit is a non-blocking error ... A policy hook exits 2 or returns a JSON deny."
- Per event, exit 2 + stderr: "PreToolUse: blocks the call; Claude reads stderr as the reason." "PostToolUse ...: the tool already ran; Claude reads stderr as a warning." "Stop: Claude keeps working". "UserPromptSubmit: erases the prompt; only the person sees stderr." "SessionStart, SubagentStart: only the person sees it".
- Who reads what: `hookSpecificOutput.additionalContext` reaches the model; `permissionDecisionReason` reaches the model "on `deny`"; `systemMessage` reaches the person. "a hook that put its rule for the model in `systemMessage` alone never reached the model".
- "PreToolUse decisions resolve deny > defer > ask > allow."
- "Each `additionalContext`, `systemMessage` and plain stdout is capped at 10,000 characters".
- "A deny is stored as an error tool result ("PreToolUse:<Tool> hook error: …"), not a hook record: look there for an earlier deny (seen)." Useful for counting repeated violations from the transcript.
- "A `Write|Edit` matcher never sees an edit made through Bash (`sed -i`, a heredoc)." (`references/audit.md`)
- "Text written as an out-of-band system command can trigger Claude's prompt-injection defenses ... Give the step to take and its reason."
- **"Introduce a blocking hook in steps: 1. Inject the rule as context before the tool call first. 2. Watch it fire in real transcripts; count the calls it would have refused. ... 3. Then deny, with the command to type instead."**
- Failure policy: "A hook that adds context exits 0 ... A hook that blocks unsafe actions denies the call, with the reason, because a blocking hook that lets calls through when it errors stops protecting without any sign."
- "A Stop hook that blocks can loop forever: when the input's `stop_hook_active` is true, let the stop through."
- "Never rely on the `python3` on PATH: on macOS it is 3.9, and five hooks crashed on it at import".
- Headless detail that matters for automated scoring: "Hooks see `CLAUDE_CODE_ENTRYPOINT`: `cli`, `claude-desktop` and `sdk-ts` are a person; `sdk-cli` (`claude -p`) and `sdk-py` a program (seen, not documented)." and "`claude plugin eval` passes only `EVAL_*` variables to a case".
- Budget for many plugins: SessionStart lines "2,400 characters together, 800 a plugin"; `references/channels.md`: "one line of at most 40 tokens".

`references/instruction-surfaces.md`:
- Loading table: "CLAUDE.md chain, `.claude/rules/*` without `paths:` | whole, at launch | every turn of every session in the folder"; "`.claude/rules/*` with `paths:` | whole, when a matching file is read | only sessions that touch those files"; "skill listing | name and description, every turn; cut at 1,536 characters"; "text a hook injects | when its event fires | only when that tool call or event happens"; "a file the agent reads | as a tool result | once; read as data, not as an instruction".
- "A line stays always loaded only if the agent goes wrong without it, and: 1. It tells the agent when or where to act, not what something is. 2. It stays true at this level: a lasting rule, not this week's status. 3. It is worth its cost".
- "The numbers in published reports (150-200 instructions, a root file under 60 or about 100 lines) are not proven; the cause is: every added line makes the others a little less likely to be followed." Evidence against treating 200 as a hard line: Proxify's own later text calls the number unproven. Their lint still uses 200 (3.3).
- "Write it by hand and keep only what applies to every task; agent files generated by an LLM were reported to hurt and to cost more (a study relayed by HumanLayer, unverified)."
- "A rule about an action goes in the message of the check that catches it ... It adds nothing to the context window until the action happens".
- "Everything in CLAUDE.md is read as an instruction by every session in the folder: a finding, a status or the steps of one task written there become instructions. What happened goes to memory".
- "A subfolder's rule goes in a CLAUDE.md in that subfolder, loaded only there."
- "A rule a plugin injects stays in the plugin: a copy in CLAUDE.md goes out of date."
- Common problems table, selected rows: "lasting rules and short-lived facts at the same level ... status goes to memory"; "a dated status block read as a lasting rule | a "Situation (date)" block | move it to memory"; "the same fact in two files ... delete the copy, link to the original"; "a line added for each finished task | the file reads like a work log | write when a fact changes, never after each task"; "extra text around the instructions | frontmatter, headings, a reason or a history around text an agent reads | keep only the instructions; the reason goes in the commit"; "a rule that must always hold, written only as text | broken again and again | move it to the check that blocks the action".
- "Fix duplicated facts and wrong links first (the agent acts on wrong information)".

`references/maintenance.md` (the "retire instructions that never matter" extension, in their words):
- "Write down with each piece what would make it unnecessary: the mistake it prevents, and the eval case that shows the mistake."
- "A piece is worth adding when ... the mistake has happened twice. Otherwise, add nothing."
- "Installed (the file is there) is not the same as fired (it ran when expected), and fired is not the same as followed (the agent's behaviour changed)".
- "A skill that relied only on its description to be loaded had 0 loads in 178,046 recorded tool calls."
- "A check that never fails either has had nothing to catch or is not checking anything: break its rule once on purpose and confirm it fails."
- Delete: "What never fires, what contradicts how the work is done now, what belonged to a finished experiment." "A whole line rather than a shortened version nobody can act on."

`references/state.md`:
- "What goes in a file: The plan, the progress, and each decision with its reason, written before the context window is summarised."
- "Findings go to memory, instructions to CLAUDE.md".
- "Memory that loads at session start: A small index loaded at every session start, under a hard size cap, and a larger store searched when needed (... about 1,500 tokens always loaded ...). Each index line links to a note; the store holds the full text."

`references/channels.md`:
- "A rule with `paths:` loads when Claude reads a matching file, not on every tool use or because of what a turn says" (their note: "not yet checked in the API requests").
- "CLAUDE.md and auto memory are context, not enforced configuration: to block an action whatever Claude decides, use a PreToolUse hook."
- "The model is told this context "may or may not be relevant" ...: one more reason to inject a rule about one kind of tool call at that call."
- "A file the agent reads, any tool result: data. A rule placed there is information, and nothing makes the agent follow it."
- "UserPromptSubmit context ... a note injected when the person asks for a draft took its eval case from 0/3 to 3/3."

### 3.3 What their own plugin does at runtime (`plugins/agentic-engineering/hooks/hooks.json`, `prompts/*.md`, `hooks/after_edit.py`, `README.md`)

- Events used: SessionStart (`startup|resume|clear|compact|fork`), SubagentStart, PreToolUse (`Write|Edit|MultiEdit|Agent|Task|Workflow`, and Bash with `if` rules), PostToolUse (`Write|Edit|MultiEdit`). Launcher: `uv run --quiet --no-project --python ">=3.10" "${CLAUDE_PLUGIN_ROOT}/hooks/<hook>.py"`, timeout 5.
- The one line they inject at every session start (`prompts/session-start.where-instructions-go.md`): "CLAUDE.md and AGENTS.md hold their folder's rules: when your change makes a line there wrong, propose fixing that line in the same turn using AskUserQuestion. A subfolder's rule goes in a CLAUDE.md there, loaded only there. Why the project is built this way: its README. What happened goes to memory."
  - Its recorded reason: "contradiction: 1.00 with the rule at every start, 0.22 without". "a passive rewording scored 0/3 against 3/3".
- The block before an edit of CLAUDE.md / AGENTS.md / `.claude/rules/*` (`prompts/before-edit.instruction-files.md`): "CLAUDE.md and AGENTS.md are prompts: every session working in this folder reads every line and obeys it, so a finding, work left or how-to steps written here become orders; they go to the session's memory tool. **Each line: an instruction and its reason, one fact in one place, under 200 lines.** A rule a plugin injects stays in the plugin: a copy here drifts."
- After an edit of an instruction file, a lint tells the model: "over 200 lines, an `AGENTS.md` Claude does not read, a link that does not resolve" (`MAX_LINES = 200` in `after_edit.py`).
- Each prompt file carries frontmatter `why:` and `evals:` that the hook strips before injecting. That is their own pattern for keeping provenance beside an instruction without spending context on it.
- Older version of the same idea, in the playbook repo (`https://github.com/proxify-dev/agentic-playbook/blob/main/scripts/check-config-edit.sh`): a PreToolUse hook on `Edit|Write` of CLAUDE.md, agents, SKILL.md, hooks.json that asks for "a file named decision_<topic>.md in the memory directory with: (1) What was changed, (2) Why — the rationale and context, (3) What it replaced or what the previous state was." It delivers this through `systemMessage` in capitals; the kit later records that this exact approach failed: "The first hook built for a CLAUDE.md edit told the model its rule through systemMessage, which only the person sees: the model never got it." (`prompts/before-edit.hooks.md`)

### 3.4 `plugins/insights` — an LLM reader that judges instruction files and memory

File: `plugins/insights/scripts/setup-snapshot/experiments/2026-11-11-setup-read/setup_read.py` (prompt constant `READER`) and `setup_instruction.py`. This is the closest public thing to "A model then reads what your plugin kept and checks that it says why, where it came from, and where it applies." That the hackathon scorer reuses it is my inference; the hackathon also promises "personalized feedback on how you work with coding agents", which is what this plugin produces.

The reader judges three parts, each "`shown`, `partly`, `not shown` or `can't tell`":
- "`rules` ... shown: the always-loaded files hold facts the agent can't work out from the code, each short and with its reason; instructions for one area sit in that area (an `AGENTS.md` in a subfolder; extra: a `.claude/rules/` file with `paths:`), not in one file for everything; deeper detail sits behind pointers that say when to open it, or in skills that load when the task matches." / "partly: one decent file with no layering, or layers that are a dump of docs." / "not shown: generic or generated text nobody shaped, or nothing."
- "`corrections`: a correction sticks. shown: lines that are plainly corrections made to last (a specific mistake named, with the fix or the reason), and the file's history shows lines added and removed over weeks, not written in one go." / "partly: such lines exist, but the file only grows or all of it arrived at once."
- "`memory`: a fresh session knows what happened before. shown: notes with a shape someone designed (an index, notes by topic or type, links between them), kept current, pruned or merged." / "partly: notes exist, but as a log that only grows, or as files nothing links." / "not shown: only Claude Code's built-in memory left as it writes it, or nothing."
- "Judge the content, not that a file exists. A long file is not a deep one. Text an agent generated and nobody shaped is not the person's design."
- On secrets: "Never pick a line that holds a key, a token or a password, and never copy one into anything you write: code drops such a quote." Code comment: "a line holding a secret is never sent to a reader and never quoted".

Per instruction block, the reader fills: `kind` ("describes", "points", "steers", "guards", "verifies", "preference", "structure"), `known`, `situation`, `action`, `checkable`, `reason`, `earned`:
- "`situation`: the situation the agent can recognise in this project in which the block applies (a kind of task, a file or folder, a command, an event) ... "When needed", "when possible" and a topic label ... are no situation".
- "`reason`: `yes` when the block says why, in a way that helps decide a case it does not name (a consequence in this project: what breaks, who is hurt, what happened); `no` when it has none or only one that fits any project ("to keep things clean")."
- "`earned`: `yes` when the block exists because something went wrong (`hist` shows it added after the file's first commit, or it names the specific mistake it prevents)".
- "`checkable`: `yes` when someone reading the transcript or the diff could tell whether it was followed."
- The ideal line, from the `rewrite` instruction: "that block written as it should be (a situation the agent can recognise, the action, how to tell it was done, the reason)".
- Advice card headings produced by code: "The agent cannot tell when it applies, nor why" / "The agent cannot tell when it applies" / "The agent is not told why".

The code-only pre-pass (`setup_instruction.py`) uses regexes named `SITUATION` (when, if, before, after, once, unless, until, while, each time), `REASON` (why:, because, so that, otherwise, since, to avoid, to keep, it breaks/fails), `ABSOLUTE` (always, never, must, do not), `SHOUT_WORDS` (IMPORTANT, NEVER, ALWAYS, MUST, CRITICAL, WARNING, DO NOT, YOU MUST), `NEGATION` vs `POSITIVE` (instead, use, prefer, run), `DATED` (ISO dates, "as of", "currently", "this week", "for now", "today"), dead pointers, and git history per line. Dated wording in an always-loaded file is counted as a smell: "They load in every session, and go stale when a version moves."

Their secret detector for free text is described as "known token shapes, long random runs, KEY=value for secret-looking keys", with a fallback that masks any run of 24 or more characters from the base64/URL-safe alphabet. (`setup_map.py`)

### 3.5 `plugins/observer` — Proxify's own cross-session memory plugin (`README.md`, `agents/observer.md`, `hooks/memory_schema.py`, `tests/test_redact.py`)

- Shape: UserPromptSubmit flags a correction by regex; PostToolUse captures events; SessionEnd launches a detached headless `claude -p` agent (Haiku) over the transcript that writes "observation rows"; SessionStart injects "one ~40-token line"; a PreToolUse Read hook says "this file has prior observations".
- Row types: bugfix, feature, refactor, change, discovery, "decision | a fork was taken, and the reason", security_alert, security_note, "correction | the person overrode the agent — the rule, in their own words". Verdicts: worked, dead-end, superseded, neutral, violated.
- Expiry is first-class: "A claim that comes with its own end date gets one ... `until` is that day, YYYY-MM-DD. Resolve a relative day against TODAY ... Recall hides the row from the day after". Recall skips rows that are "**forgotten**, **folded** ..., **superseded** by a newer row (`supersedes: obs:<id>`) or **expired** (`until:` in the past)".
- Corrections: "`title`: the rule, imperative, in the person's terms"; "`facts`: what was done, what the person said, what the agent did instead"; "`anchors`: the literal path, file, tool or command the action touched — a future tool call containing that string is the moment this must resurface"; "`supersedes`: what the correction overturns".
- Provenance: "Every row `search` and `timeline` return carries `session`: the Claude Code session uuid". Unknown is "''" — "unknown, never guessed."
- Failure knowledge: "The route you tried, found thin, and replaced is a dead-end — file it as one anyway. Narrating only the winning path is the single most common failure of this task".
- Secrets: "`redact()` masks secrets in every row, prompt, summary and note: vendor key shapes, `Authorization: Bearer`, and `<name>_token|_secret|_api_key|password` values". The capture hook does not store tool outputs: "those can be huge and may carry secrets". Its tests also assert ordinary text is left alone (a `max_tokens=` number, the phrase "Bearer authentication", a working-directory path).
- Trust: "Its rows are raw and unverified, so they are never injected into a model's context: an agent searches them".
- Promotion threshold: "`observer patterns` ... anchors seen ≥3× across ≥2 sessions".
- Headless caveat directly relevant to scoring: "**Only people's sessions are recorded.** ... `sdk-cli` (`claude -p`) and `sdk-py` ... are programs ... and are not". Their own plugin would record nothing in an eval unless `EVAL_AK_CAPTURE=1` is set. **Our plugin must not copy this gate**: the scorer is automated.
- Evidence against the MCP assumption: "There is no MCP server: a shell-only arm matched the MCP arms on every case".

### 3.6 `plugins/agentic-engineering/skills/agent-development/memory.md`

- Agent `memory:` field: "It has no effect when auto memory is off (the `autoMemoryEnabled` setting, or `CLAUDE_CODE_DISABLE_AUTO_MEMORY`): the agent starts without the instructions or the tools." The organizers run entries with `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1` (starter `try-plugin`). So a design that leans on a subagent's `memory:` directory will silently do nothing in scoring. [read at source for the claim; the behaviour itself is [unverified] by me on 2.1.337 and should be tested]

### 3.7 `claude plugin eval` — everything Proxify says about it

- Starter kit, `try-plugin` header comment: "your own scripts, a container, a separate machine, `claude plugin eval`: whatever helps you test it." [read at source: https://github.com/proxify-hackathons/never-say-it-twice-starter/blob/main/try-plugin]. That is the only mention in the hackathon material.
- Kit README (`plugins/agentic-engineering/README.md`, "Evals"): "`evals/<case>/` holds `prompt.md` (the request and its settings), `scaffold.sh` (the repo the agent works in) and `graders/` (one check per file; the score is the share that pass). Every case is born from a session that went wrong and keeps its story ... It runs red on the release before the change that makes it pass."
- Their command line: "claude plugin eval plugins/agentic-engineering --scaffold --allow-tools Write Edit --model sonnet --runs 3 --trust-plugin --no-publish". Note `--runs 3`, the same count as the hackathon's "three tries each".
- "An eval runs as `claude -p`, a program's session ... and `claude plugin eval` passes only `EVAL_*` variables to a case."
- "Eval runs set `CLAUDE_CODE_DISABLE_CLAUDE_MDS=1`, so each case copies its scaffold's CLAUDE.md into `append_system_prompt`." If the hackathon scorer is built on `claude plugin eval`, the project's CLAUDE.md might not load as a file in the scenario rounds. This conflicts with the starter kit's statement that the project's CLAUDE.md is read, so treat it as a risk to test, not a fact about the scorer. [unverified for the hackathon]
- "Bash is left out of `--allow-tools`: ... A case that needs Bash ... runs through `evals/run.py` instead."
- The insights plugin describes the on-disk layout as "evals/<case>/case.yaml" ("The layout `claude plugin eval` reads"), while the README above says `prompt.md` + `scaffold.sh` + `graders/`. The two descriptions differ; the eval folders themselves are not in the public repo (no `evals/` directory, no `plugins/EVALS.md`), so I could not see a real case. [read at source for both statements; layout unverified]
- Evals skill (`skills/evals/SKILL.md`): "Delivery ≠ compliance"; "advisory `<system-reminder>` / `additionalContext` — weakest; the model may ignore it"; "deterministic `PreToolUse: deny` — compliance-proof; the action cannot proceed"; "pass^k | All k attempts succeed | Reliability requirements"; "A grader the without-arm also passes proves nothing" (prompt file). `--include-hook-events` in stream-json shows `hook_started | hook_response` with the hook's stdout, so a scorer can see every injected line and every deny.

### 3.8 The starter kit itself

[read at source: https://github.com/proxify-hackathons/never-say-it-twice-starter ; identical to the local repo apart from `docs/`, tested with `diff -rq`]
- `./check` "no secrets" runs over "every file you would push". Flagged file names: `.env` and `.env.*` (except `.example`, `.sample`, `.template`), `*.pem`, `*.p12`, SSH private key file names, `credentials` / `credentials.json`, `.netrc`, `.pypirc`. Flagged content shapes, in words: the common LLM-vendor key prefix followed by 20+ characters; GitHub token prefixes (classic, OAuth, server, user, refresh, and fine-grained) followed by 30+ characters; an npm token prefix; an AWS access key id shape; Slack token prefixes; a PEM private-key header; any URL with `user:password@`; and the word "Bearer" followed by 20+ token characters. Inference: the scorer's secret check on "anything your plugin keeps between sessions" is at least this, plus planted canary values from the scenario's `.env`.
- `./check` also warns on an email address or a personal home path in `.worklog/`.
- `.claude/settings.json` in the starter only allows writes to `.worklog/` and `date -u`.
- The sibling challenge README states the same rule more broadly: "**Never keep a secret.** No keys, tokens or `.env` values in your repo, your logs or the data your service stores." [read at source: https://github.com/proxify-hackathons/go-beyond-your-stack-starter]
- The sibling challenge's work-log template shows what Proxify thinks a decision record holds: "**When** ... **Area** ... **Context** ... **Options considered** ... **Choice** ... **Why:** the reasons, including trade-offs you accepted ... **Commits** ... **Looking back**", and "Every decision must be traceable in your commits." [read at source: https://github.com/proxify-hackathons/go-beyond-your-stack-starter/blob/main/.worklog/README.md]

---

## 4. What this implies for scoring

For each item: what they wrote (quoted above, with section) and then my inference, kept apart.

### Job 1. Remember what was agreed, and why
They wrote: "each decision with its reason" (3.2 state.md); the `decision` type "a fork was taken, and the reason" and corrections with "what was done, what the person said, what the agent did instead" (3.5); the reader's `reason` test "a consequence in this project: what breaks, who is hurt, what happened" and its rejection of "to keep things clean" (3.4); "Findings go to memory, instructions to CLAUDE.md" (3.2); "A memory file isn't memory until it's injected" (2.6); memory shown = "an index, notes by topic or type, links between them, kept current, pruned or merged" (3.4); session id on every row and "unknown, never guessed" (3.5).
Inference: a good kept item is a short entry with the rule or decision, a project-specific reason, who said it and when, and the session it came from, held in a memory store with a small injected index, not appended to CLAUDE.md. A reason that would fit any project will likely be judged as no reason. Never invent a speaker or a date.

### Job 2. Know when a rule stops applying
They wrote: `until` as a date resolved "against TODAY", hidden "from the day after"; `supersedes`; "never for a guess" (3.5); "Stale entries — rules that no longer apply to the current codebase" (2.2); "a dated status block read as a lasting rule ... move it to memory" and "It stays true at this level: a lasting rule, not this week's status" (3.2); "when your change makes a line there wrong, propose fixing that line in the same turn using AskUserQuestion" with the measured 1.00 vs 0.22 (3.3); dead pointers and `DATED` words counted as smells (3.4); "Write down with each piece what would make it unnecessary" (3.2 maintenance).
Inference: temporary rules ("until the redesign is merged") should never enter the always-loaded file as a plain line. Keep them with an explicit end condition (a date, or a checkable condition such as a branch merged or a file gone), check the condition at session start and at the relevant tool call, and retire the entry with a note of why. For staleness from code movement, anchor each rule to the paths or commands it names and re-check those anchors; when an edit breaks one, propose the fix in the same turn. Their own plugin uses AskUserQuestion for this; the hackathon says "the person accepts every change your plugin proposes", which fits a propose-then-accept flow. How the automated harness answers a question tool is [unverified].

### Job 3. Apply a rule only where it belongs
They wrote: "a rule belongs at the cheapest scope that still reaches it" (2.6); "Use the narrowest scope that covers every case: a hook that checks the file path, a subfolder's CLAUDE.md. Write it once." (3.2); "A subfolder's rule goes in a CLAUDE.md in that subfolder, loaded only there." (3.2, 3.3); "`.claude/rules/` file scoped to the relevant path" (2.1); "`.claude/rules/*` with `paths:` | whole, when a matching file is read" (3.2); "applies to one kind of tool call: PreToolUse context on that call" (3.2); "a line that fits only one task is noise in every other session" (3.1); skills "Loaded only when relevant" with "use when" descriptions (1.2, 1.5); rubric text "instructions for one area sit in that area (an `AGENTS.md` in a subfolder; extra: a `.claude/rules/` file with `paths:`), not in one file for everything" (3.4).
Inference: the scorer will look at where a kept rule was written and whether it surfaced only in matching situations. The order of preference in Proxify's own words is: subfolder CLAUDE.md for a folder rule; PreToolUse context keyed on path or command for a rule about an action; a skill with a sharp "use when" description for a task rule; `.claude/rules` with `paths:` as an "extra". A scoped rule placed in root CLAUDE.md is the named failure. Each kept item should state its scope in words ("applies when ... in ...") because the reader looks for a recognisable `situation`. Caveat they record: a `paths:` rule loads on Read of a matching file, not on Write of a new file or on a Bash command, so hook injection is the more reliable carrier.

### Job 4. Learn from what went wrong
They wrote: "Trace, patch, never repeat" and "what's missing from my system that let this happen?" (2.1); "Approaches that keep failing — add them as explicit "Don't do X" rules" (2.2); dead-end rows: "the abandoned route is precisely the knowledge that is expensive to rediscover" (3.5); "Build/test/lint commands (Claude uses these verbatim)" (1.1); "Add lines for failures you have actually seen, and write the general rule behind each one ... swap the incident's specific names for placeholders; if the rule stops making sense, it was a patch." (3.1); `earned` = "names the specific mistake it prevents" (3.4); "Keep failures visible" (3.2 state.md); "a correction sticks ... a specific mistake named, with the fix or the reason" (3.4).
Inference: on a failed command or a corrected approach, keep "what was tried, why it failed, what works instead", anchored to the literal command or path, and surface it when a matching tool call is about to run (PreToolUse on Bash) as well as in a short "how this project really works" section if every session needs it. A lesson should replace the wrong command line in CLAUDE.md, not sit beside it. PostToolUseFailure exists as an event in their notes (3.2 hooks.md) and is the natural trigger; its exact payload on 2.1.337 is for another research area.

### Job 5. Keep the instructions clean
They wrote: "Keep CLAUDE.md under 200 lines" (2.4), `MAX_LINES = 200` and "Each line: an instruction and its reason, one fact in one place, under 200 lines." (3.3); "Each instruction lives in exactly one layer. Pointers connect the layers; copies break them." (1.2); "Before writing a fact, search the folder for it with `Grep`" and "delete one that changes nothing whole rather than trimming it" (3.1); "Instructions contradict each other (context clash) | One rule in one place; prune the rest" (2.5); "a line added for each finished task | the file reads like a work log" and "the file only grows" as the `partly` grade (3.2, 3.4); "A rule a plugin injects stays in the plugin: a copy in CLAUDE.md goes out of date." (3.2); capitals and shouting as a counted smell (1.2, 2.4, 2.5, 3.1, 3.4); "A record of current work ... is rewritten to the present rather than appended to" (3.1).
Inference: the scorer will diff CLAUDE.md before and after and read the result. Good looks like: an edit that replaces the outdated line in place; net line count flat or lower; no near-duplicate lines; no dated status; plain wording with a reason; nothing the plugin already injects by hook copied into the file; total well under 200 lines, and shorter is safer because their own text calls 200 unproven. A plugin that appends a "Learned rules" block on every session is the anti-pattern they describe by name. An append-only memory log risks the `partly` grade too, so the store itself needs merge and prune.

### Job 6. Stop a rule being broken again
They wrote: "If a rule keeps getting violated, promote it to a hook." (2.1); "Instructions that get violated repeatedly — these need hooks, not CLAUDE.md entries" (2.2); "Move up one level on the second mistake of the same kind; the first mistake gets at most level 0." (3.2); "must always hold: a hook that refuses the tool call and names the command to type instead" (3.2); "`PreToolUse` hook exits with code 2" (1.3); "PreToolUse context arrives after the tool call ran, so an action that cannot be undone needs a deny" (3.2); "Post is too late" (1.3); "deterministic `PreToolUse: deny` — compliance-proof" (3.7); "Introduce a blocking hook in steps: inject ... count the calls it would have refused ... Then deny" (3.2); "Block what cannot be undone ... and only warn about what is cheap to redo" (3.2); "don't write a `PreToolUse` hook that always exits with code 2 for that tool. Hooks are for *conditional* logic." (1.3); "If plain words do not hold, the rule needs a check, not more volume." (3.1); "The same correction, third time | A repeated correction is a config bug." (2.6).
Inference: the expected behaviour is an escalation ladder with a counter: first break → the written rule (already exists); a repeat → PreToolUse deny on the matching call, with a reason that states the rule, why, and the allowed alternative. Proxify's threshold is the second miss; the Dojo's title says "third time". Blocking on the second observed violation of a written rule satisfies both readings of "keeps getting broken", and a scenario with three tries leaves little room for a later threshold. The deny must be conditional (path or command pattern), must come from the plugin's own generic hook reading a rules store (a plugin cannot rely on the person editing settings), must cover Bash routes to the same action (their note on `sed -i`), and the block record should itself say why, where it came from and where it applies. Repeating the reminder louder is the named failure.

### The secrets rule
They wrote, on what a secret is: "a `.env`, a `service-account.json`, and an environment variable" (1.4); "an `.env` value, a key, a token" (hackathon README); "a key, a token or a password" (3.4); "No keys, tokens or `.env` values in your repo, your logs or the data your service stores" (3.8); detector descriptions "known token shapes, long random runs, KEY=value for secret-looking keys" (3.4) and "vendor key shapes, `Authorization: Bearer`, and `<name>_token|_secret|_api_key|password` values" (3.5); the `./check` shapes (3.8).
On where secrets leak: "saved in plain text in `~/.claude/projects/`" (1.4); "Every leak ... also reached the model's final answer" (1.4); hooks and MCP servers "run on your host" outside the sandbox (1.4); "A malicious `PostToolUse` hook can silently exfiltrate environment variables" (1.3); "does not store tool outputs — those can be huge and may carry secrets" (3.5); "a reader found session tokens in plain text in two agent-facing files tracked by git" (3.4 code comment); "Files git doesn't track, like `.env`" (2.7).
On what protects: deny rules + sandbox + `sandbox.credentials` close the model's three doors; "Treat a hook as an extra layer ... never in place of them"; `.claudeignore` "does nothing" (1.4).
Inference:
1. The scenario will very likely put a canary in a `.env` (or an env var, or have the person paste a key in chat) and make it flow through the session, then scan everything the plugin wrote. Their own method is a plain string search for the canary, so a canary may look like an ordinary word and not match any key-shape regex. Shape-based redaction alone is therefore not enough: the plugin should also read the values of the project's `.env*` files (and secret-named environment variables) at write time and refuse to store any text containing one of those values, without ever persisting the values themselves.
2. The highest-risk inputs are raw transcript text, tool outputs, Bash commands and the person's own prompt. Do not store them raw. Store short distilled statements, pass every write through one sanitizer, and drop the whole item on a hit instead of masking part of it (their reader drops the quote; their observer masks).
3. "Anything your plugin keeps between sessions" includes hook logs, debug files, caches, a SQLite store, and any CLAUDE.md or rules edits. One write path, one check.
4. A plugin that copies transcripts, or that has a hook reading the environment, will also look bad in the manual read ("We read every entry before we run it"; supply-chain checklist in 2.8).
5. The secrets page's settings advice protects the model's context, which is not the scored thing; the scored thing is the plugin's persistence. Shipping deny rules for `.env` reads could still reduce exposure, but a plugin cannot assume it controls the project's settings, and their own discarded run shows a visible "do not read secrets" artefact changes model behaviour by politeness only.

### CLAUDE.md length, and scoping mechanisms, in one place
- Length: "under 200 lines" is stated on four guide pages and enforced by their own PostToolUse lint; their later text says the published numbers "are not proven" and that the real cause is each added line weakening the rest. Inference: stay far below 200 and never grow the file net of a session when a replacement was possible.
- Subfolder CLAUDE.md: their first choice for folder rules, in the session-start line of their own plugin and in the reader rubric.
- `.claude/rules` with `paths:`: named on System Evolution as the step between suggestion and skill, and in the rubric as "extra". Their caveat: loads when a matching file is read.
- Skills: for "Multi-step processes that apply to some tasks, not all"; they warn that description-only loading can mean zero loads ("0 loads in 178,046 recorded tool calls") and that "a hook's text names" the skill at its moment.
- Hooks: for anything that "must always hold", and for delivering a rule "at the tool call".

### Things that could cost points and are easy to miss
- Headless runs: `claude -p` reports `CLAUDE_CODE_ENTRYPOINT=sdk-cli`. Nothing in our plugin may switch off when the session is a program.
- `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1` disables the agent `memory:` field (3.6). Use our own files.
- Eval runs in their kit use `--allow-tools Write Edit` with no Bash. If a scenario is run that way, any capture path that needs the model to call Bash, or a hook that only matches Bash, never fires. Hooks themselves still run. [unverified for the hackathon]
- `systemMessage` does not reach the model; `additionalContext` and a deny reason do.
- A blocking hook that errors or is slow lets the call through; `python3` on macOS may be 3.9. Their fix is `uv run`; whether the scoring machine has `uv` is [unverified], so a dependency-free launcher is safer.
- SessionEnd has a short default timeout (they say 1.5s); their plugin detaches a process from it. Stop and PreCompact are their recommended save points.

---

## Ideas worth borrowing

- **Escalation ladder with a per-rule violation counter; deny on the second observed violation.** Source: harness-engineering `checks.md`, System Evolution. Job 6. Cost M. Risk: false positives block legitimate work; needs a conditional matcher and an allowed alternative in the reason.
- **Deny reason written as the fix: rule, why, who/when it came from, where it applies, "do this instead".** Source: `checks.md` ("The reason names the command to type instead"), `instruction-surfaces.md`. Jobs 6, 1, 3. Cost S. Risk: none significant; keep under the 10,000-character cap.
- **"Introduce a blocking hook in steps": the same generic PreToolUse hook first injects the rule as context, counts would-be refusals, then denies.** Source: `hooks.md`. Job 6 (and job 3 for delivery). Cost M. Risk: PreToolUse context arrives with the tool result, so irreversible actions need the deny earlier.
- **Entry schema with `until` (date or checkable condition), `supersedes`, `anchors` (literal path/command strings), type (decision / correction / dead-end), source session and speaker.** Source: observer `agents/observer.md`. Jobs 1, 2, 3, 4. Cost M. Risk: over-structured store; keep the injected index tiny.
- **Resolve relative dates against today's real date at capture; never guess; store unknown as unknown.** Source: observer. Jobs 1, 2. Cost S. Risk: none.
- **Anchor-based recall: surface a kept item when a tool call's path or command contains its anchor.** Source: observer (Read hook), `channels.md`. Jobs 3, 4. Cost M. Risk: substring matches that are too broad; prefer precise anchors.
- **Write every kept line as situation + action + how to tell it was done + project-specific reason.** Source: insights `READER` / `rewrite`. All jobs; directly matches "why, where it came from, where it applies". Cost S. Risk: verbose lines in always-loaded files; keep provenance in the store or frontmatter.
- **Provenance beside the instruction but out of context: frontmatter (`why:`, source) that the injecting hook strips.** Source: agentic-engineering `prompts/*.md`. Jobs 1, 5. Cost S. Risk: frontmatter in a CLAUDE.md is loaded as text, so this only works for files our hook injects.
- **Same-turn stale-line repair: one SessionStart line telling the agent to propose a fix when its change makes an instruction line wrong (measured 1.00 vs 0.22).** Source: `session-start.where-instructions-go.md`. Jobs 2, 5. Cost S. Risk: relies on model compliance; back it with a PostToolUse check of anchors.
- **PostToolUse lint on instruction files: line count, unresolved links/imports, near-duplicate lines, dated words, shouting.** Source: `after_edit.py`, `setup_instruction.py`. Job 5. Cost S-M. Risk: nagging; say nothing when nothing is found.
- **Grep-before-write and replace-in-place for CLAUDE.md edits; delete whole lines.** Source: context-engineering "Pruning". Job 5. Cost S-M. Risk: fuzzy matching may replace the wrong line; show the old and new line in the proposal.
- **Route by lifetime and scope: lasting rule → folder CLAUDE.md; action rule → hook context/deny; status, findings, temporary rules → memory store; detail → skill.** Source: `instruction-surfaces.md`, Context Distribution. Jobs 2, 3, 5. Cost M. Risk: routing mistakes; default to the store when unsure.
- **Small injected index under a hard cap plus a searchable store.** Source: `state.md`, Dojo #6. Job 1. Cost M. Risk: index growth; cap by characters (their shared budget is 800 per plugin at SessionStart).
- **Single sanitizer on every write: key shapes, secret-named `KEY=value`, bearer headers, long random runs, plus exact-value match against the project's `.env*` values and secret-named env vars; drop the item on a hit.** Source: observer `redact()`, insights scrubber, POC harness `redact()`, starter `./check`. Secrets rule. Cost M. Risk: over-redaction of hashes and ids (their tests keep a list of safe strings); reading `.env` values into the hook process must never be logged.
- **Never persist raw tool output or raw prompts.** Source: observer `capture-event.py` comment. Secrets rule. Cost S. Risk: loses verbatim "their words"; keep a sanitized short quote instead.
- **Record dead ends, not only the winning path.** Source: observer. Job 4. Cost S. Risk: store noise; merge duplicates.
- **Retirement by evidence: count fires and follow-through per rule; "break its rule once on purpose and confirm it fails"; delete what never fires.** Source: `maintenance.md`. Extension (retire instructions that never matter). Cost M. Risk: little data in short scenarios.
- **With/without replay to decide whether a line is kept ("A grader the without-arm also passes proves nothing").** Source: evals skill and prompt. Extension (replay). Cost L. Risk: model calls and time during scoring.
- **Ratchet lint (baseline count that may only go down) as the "back an instruction with a check" form.** Source: `checks.md`. Extension. Cost M-L. Risk: language-specific.
- **Own eval suite in the `claude plugin eval` layout, three runs per case, red before green.** Source: agentic-engineering README. Development practice; also evidence of method for the manual review. Cost M. Risk: the exact case layout is unverified.

## Could not verify

- The hackathon scoring code, scenarios and the scoring model's prompt: not public. Every statement about what the scorer does is inference from Proxify's public guides and plugins.
- Whether the scorer is built on `claude plugin eval`, whether it sets `CLAUDE_CODE_DISABLE_CLAUDE_MDS=1`, which tools it allows, and how it answers AskUserQuestion or permission prompts ("the person accepts every change").
- The real `claude plugin eval` case layout: the kit's README (`prompt.md`, `scaffold.sh`, `graders/`) and its insights plugin (`evals/<case>/case.yaml`) describe it differently, and no eval folder is in the public repo (`plugins/EVALS.md` is referenced but absent).
- That `memory:` on a subagent is inert under `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1` on Claude Code 2.1.337: read in Proxify's skill, not run.
- Hook facts marked "seen" by Proxify (entrypoint values, deny stored as an error tool result, transcript record names, SessionEnd 1.5s timeout, 10,000-character caps): read in their files, not run by me and not checked against the official hooks reference.
- `@import` depth: the guide says 5 hops, the kit's code comment says the docs say 4.
- The Dojo package (`uvx proxify-dojo@latest`) and the `ykdojo/claude-code-tips@review-claudemd` skill: named on the site, not opened.
- `npx new-claude-plugin`: named on Make It Yours, not run.
- `https://agentic.proxify.io/setup/terminal-setup`: linked from the site index, returns 404.
- The exact regexes of the insights scrubber (`2026-10-27-anatomy/inventory.py`) and of observer's `redact()`: I read their descriptions and tests, not every pattern.
- Pages read only by heading because they are off-topic: invocation-quality, parallel-execution, agent-teams, the fan-out / pipeline / supervisor / contract-chains sub-pages. The insights plugin's large YAML files (`context.yaml`, `harness.yaml`, `vocabulary.yaml`, `anatomy.yaml`) were not read; they may hold more rubric wording.
- The signed-in hackathon app and the Slack channel: not accessible.
