# Research notes, as the research agents wrote them

These are the full notes behind `docs/research.md`, one file per area, written on Sat 5 Dec 2026 by helper agents and kept unedited apart from local paths being shortened (`<scratchpad>` is the session's temporary folder, which no longer exists; `~` is the home folder).

| File | Area | How it was done |
|---|---|---|
| `A1-hooks-plugins.md` | Hooks and plugin mechanics | About 30 headless runs on Claude Code 2.1.337 with the try-plugin flags, plus the official docs |
| `A2-memory-skills-settings.md` | CLAUDE.md, rules, skills, subagents, settings, portable tooling | Headless runs, Docker images, the official docs |
| `B-proxify-guides.md` | Proxify's guide site and public repos | Read in full from the site's own text dump and GitHub |
| `C1-named-plugins.md` | Eight named memory and learning plugins | Source read at named commits; nothing run |
| `C1b-competitor-entries.md` | 18 public entries to this hackathon | Source read; nothing run; coverage is the authors' own claims |
| `C2-guardrails-sweep.md` | Rule, guardrail and learning plugins | Source and issue trackers read; nothing run |
| `D-other-agents.md` | Cursor, Copilot, Codex, Windsurf, Cline, Amp, Devin and others | Official docs and blogs through a fetch tool |
| `E1-memory-systems.md` | Mem0, Letta, Zep/Graphiti, LangMem, Anthropic, Karpathy | Docs, repos, posts |
| `E2-papers.md` | Research papers | arXiv pages through a fetch tool; about 18 papers abstract only |
| `F-outside-ai.md` | ADRs, expiry tools, policy-as-code, secret scanners | Project docs and default configs |
| `G-user-pain.md` | About 80 user stories and a bug table | GitHub issues, Hacker News, blogs; Reddit could not be fetched |
| `H-harness-evidence.md` | Proxify's `agentic-kit` in depth, and `claude plugin eval` | Clone read at commit `164bae1`; one tested eval case; a three-session headless comparison |
| `X1-challenge-platform.md` | Challenge pass: platform claims re-tested | 52 headless runs |
| `X2-challenge-sources.md` | Challenge pass: sources re-read as raw text | arXiv HTML, raw GitHub, doc pages |

**Where the files disagree, the two challenge files win.** They were written last, to re-check the claims the design rests on. The known corrections:

- `E2-papers.md` misreads the Memory Trust Gap paper, joins two different studies into one ("485 words" and "74% of directives give no reason"), and states several numbers without the model or benchmark they belong to. The corrected wording is in `X2-challenge-sources.md`, section "Corrections the docs must carry".
- `A2-memory-skills-settings.md` says the InstructionsLoaded hook fired for every load. `X1-challenge-platform.md` found it does not fire at session start when only a root `CLAUDE.md` exists.
- `A1` and `A2` call the plugin's `bin/` folder a good home for a CLI. `X1` found `claude plugin validate --strict` fails on it and that it is the last entry on the Bash tool's PATH.
- Statements in `B` and `H` about what the hackathon scorer does are inference from Proxify's public code. No scoring code is public.

Tags used throughout: `[tested]` the agent ran it; `[read at source]` or `[docs only]` it opened the primary source and did not run it; `[unverified]` it could not confirm.
