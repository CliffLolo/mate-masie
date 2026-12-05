# X2 — Challenge of the sources (independent recheck, Sat 5 Dec 2026, ~11:00 UTC)

Method. I re-opened every primary source myself as raw text, not through a summarising reader:
`curl` of `arxiv.org/abs/<id>` (metadata) and `arxiv.org/html/<id>vN` (full text, converted to plain text locally and grepped);
`curl` of the GitHub blog, the GitHub docs article API, `code.claude.com/docs/en/<page>.md`, `anthropic.com/research/...`,
`agentic.proxify.io/llms-full.txt`; `gh issue view` / `gh api` for GitHub; the local clone of `proxify-dev/agentic-kit`
(HEAD `164bae1`, 18 Nov 2026 — I confirmed with `gh api` that this is still the remote HEAD); shallow clones of three competitor
repos (read only, nothing executed). Proxify's regexes were run with `python3 -I` on harmless strings.

Tags: **[tested]** I ran it. **[read at source]** I saw the exact line in the raw text (URL given). **[unverified]** could not confirm.
Verdicts: **CONFIRMED**, **WRONG**, **PARTLY** (true but the wording in our notes overstates or drops a condition), **COULD NOT VERIFY**.

Headline: no paper or post was invented. Every arXiv ID, title, author list and date I was asked to check exists as stated.
Almost every number is right. The damage is in four places: one wrong reading (Memory Trust Gap), several numbers quoted without
the condition that limits them, one Proxify line that points the opposite way from how we planned to use it, and one tested
property of Proxify's secret scrubber that our planned record format would trip.

---

## S1. Gloaguen et al., arXiv 2602.11988 — CONFIRMED (with version care)

- Exists. "Evaluating AGENTS.md: Are Repository-Level Context Files Helpful for Coding Agents?", Gloaguen, Mündler-Sasahara,
  Müller, Raychev, (Vechev). v1 12 Feb 2026; v2; **v3 is the latest** (arXiv "online date" 29 Sep 2026).
  [read at source: https://arxiv.org/abs/2602.11988]
- Benchmark name: v1 says **AGENTbench** (43 uses, 0 of CTXbench). v2 and v3 say **CTXbench** (66 and 68 uses, 0 of AGENTbench).
  So the rename happened at **v2**, not v3. v1 says "SWE-bench Lite" (24 uses); v3 says just "SWE-bench" in the body ("Lite" appears
  once, in the licence list). Table 5 in v3 labels the CTXbench rows "**Plan-Bench**" — a leftover label in the paper, not ours.
  [read at source: https://arxiv.org/html/2602.11988v1 , v2, v3]
- −0.5 / −2 points, cost +20% / +23%: CONFIRMED, **in both v1 and v3**. v3 Sec. 4.2: "the average resolution rate is reduced by
  0.5% and 2% on average on SWE-bench and CTXbench, respectively." "With p-values of 87% and 37% ... this indicates that they have
  no significant effect on performance." "...leading to a significant (p-value < 0.001%) cost increase of 20% and 23% on average".
- Developer-written +2.4, p≈0.21, up to 19%: CONFIRMED, **v2/v3 only**. "Developer-provided context files improve agent performance
  by 2.4% on average (p=21%), significantly outperforming LLM-generated ones (p=3.8%) ... they improve performance for all agents
  but Claude Code". "...on average by 3.34 steps and at most 19%". v1 instead says "an increase of 4% on average" and LLM files
  "a decrease of 3% on average" (intro) — do not mix.
- Claude Code + Sonnet 4.5, 73.2 / 65.2 / 70.3: CONFIRMED, v3 Table 5: "None | 73.2±3.8 ... LLM | 65.2±4.1 ... Dev. | 70.3±3.9".
  The standard errors are about ±4, so 73.2 vs 70.3 is inside one standard error. Single run per instance.
- "Keep only minimal requirements": **PARTLY**. That phrase is **v1 only** (abstract: "human-written context files should describe
  only minimal requirements"; intro: "including only minimal requirements (e.g., specific tooling to use with this repository)").
  v3 dropped it. v3's words are: "Human-written context files should only include instructions required for coding agents that are
  not already present in the README (e.g., specific conventions or non-functional requirements), and be rigorously evaluated before
  adoption" and "should only contain specific additional instructions beyond what is already available in the codebase". v3
  abstract: "context files are useful for specifying non-standard coding practices".
- Reading that cuts against a careless use of this paper: v3 says "instructions in the context files are well followed". The paper is
  evidence against *overviews and generated files*, and evidence **for** short non-standard-practice rules. It does not test
  cross-session decisions at all.

## S2. arXiv 2606.13174 — CONFIRMED

- Exists. Current title "TellOnce: Correcting Coding Agents Once, Improving Their Future Actions", Zhou, Guo, Zhuang, Wang, …
  v1 11 Jun 2026, v2 (latest) 25 Oct 2026. v1 text has "Test-time Rule Acquisition and Compiled Enforcement (Trace)"; v2 has zero
  occurrences of "TRACE". The rename claim is right. [read at source: https://arxiv.org/abs/2606.13174 , /html/2606.13174v1 , v2]
- Mem0 57.5%: CONFIRMED. Abstract: "agents using Mem0 still violate 57.5% of applicable preference checks." Condition our notes
  must keep: this is the **diagnostic** set (one user's transcripts, 29 checks), not the main benchmark.
- Selection 1–4.8 points: CONFIRMED. "rule selection reduces preference violations in all six settings by 1.0–4.8 percentage
  points ... selection alone provides relatively modest gains."
- 49.8 → 34.7: CONFIRMED **for one model on one benchmark**. "full TellOnce substantially reduces violations on ClawArena: from
  49.8% to 34.7% for Luna, 55.5% to 39.2% for Sol, and 84.7% to 68.8% for Haiku." The very next sentence is the counter-weight:
  "On MemoryArena, selected rule guidance already achieves relatively low violation rates, and the full system provides smaller
  additional improvements of 0.7–2.7 percentage points." So "checks did most of the work" is true on ClawArena only. Also note
  Haiku 4.5 still violates 68.8% with the full system. Table 2 standard deviations are large (49.8 ± 16.0).
- 19 of 31: CONFIRMED. App. D.3: "31 correctly specified rules. Nineteen rules cannot be reliably judged from the observable
  runtime event; the compiler correctly declines to construct an executable check for all 19."
- 93% → 80% at 47 → 497: CONFIRMED. "As the library grows from 47 to 497 rules, recall decreases from 93.3% to 80.0%, while
  precision decreases from 84.8% to 70.2%."

## S3. ACE, arXiv 2510.04618 (v3, 29 Mar 2026) — CONFIRMED

- Collapse example, verbatim: "at step 60 the context contained 18,282 tokens and achieved an accuracy of 66.7, but at the very next
  step it collapsed to just 122 tokens, with accuracy dropping to 57.1—worse than the baseline accuracy of 63.7 without adaptation."
- Latency: "82.3% reduction in adaptation latency ... as compared to GEPA"; "91.5% reduction in adaptation latency ... as compared
  to DC"; headline "reducing adaptation latency by 86.9% on average". So "82–92%" is right; these are **against other
  context-rewriting methods**, not against having no memory. Do not quote it as a speed-up of anything we build.
- Bullets and deltas: "(1) metadata, including a unique identifier and counters tracking how often it was marked helpful or
  harmful; and (2) content"; "compact delta entries, which are merged deterministically into the existing context by lightweight,
  non-LLM logic." [read at source: https://arxiv.org/html/2510.04618v3]

## S4. IFScale, arXiv 2507.11538 (v1, 15 Jul 2025) — CONFIRMED, one design reading is PARTLY

- 68.9% at 500 is gemini-2.5-pro-preview (Table 1 row: 100.0 / 99.6 / 98.4 / 84.8 / 68.9 at 10/50/100/250/500).
- Claude rows (accuracy at 10 / 50 / 100 / 250 / 500), all as claimed in E2: claude-3.5-haiku 98.0 / 78.0 / 43.4 / 16.6 / 8.5;
  claude-3.7-sonnet 100.0 / 99.6 / 94.8 / 72.9 / 52.7; claude-opus-4 100.0 / 100.0 / 94.6 / 67.9 / 44.6; claude-opus-4 (reasoning)
  92.0 / 99.6 / 81.8 / 81.5 / 52.1; claude-sonnet-4 100.0 / 98.0 / 94.4 / 77.2 / 42.9; claude-sonnet-4 (reasoning)
  100.0 / 100.0 / 94.8 / 80.0 / 39.9. Text: "claude-3.7-sonnet outperforms the newer claude-opus-4 and claude-sonnet-4 at max
  density (52.7% vs. 44.6% and 42.9% respectively)."
- Omissions: "Models overwhelmingly err toward omission errors as instruction density increases."
- Primacy: real, but **weak exactly where we will operate**. "Primacy effects ... start low at minimal instruction densities
  indicating almost no bias for earlier instructions, peak around 150-200 instructions, then level off or decrease at extreme
  densities." So "put the most important rule first" is not supported for a file of 10–30 rules. PARTLY.
- All 2025 models; no model that runs in Claude Code today. Every Claude model is at or near 100% at 10 and ≥98% at 50 except
  3.5 Haiku. The paper supports "stay well under ~100 always-loaded rules", not a tighter number.
  [read at source: https://arxiv.org/html/2507.11538v1]

## S5. ReasoningBank and ExpeL — CONFIRMED

- ReasoningBank (2509.25140 v2), App. C.1: "from 39.0 without memory to 49.7 with one experience). However, as the number of
  experiences increases, the success rate gradually declines (46.0 with 2, 45.5 with 3, and 44.4 with 4)." Condition: one model
  (Gemini-2.5-flash), one subset (WebArena-Shopping), embedding retrieval of whole experiences. It is not a test of showing two
  short scoped rules for a file. [read at source: https://arxiv.org/html/2509.25140v2]
- ExpeL (2308.10144 v3): "ADD a new insight, EDIT the content of an existing insight, DOWNVOTE to disagree with an existing
  insight, or UPVOTE to agree with an existing insight. A newly added insight will have an initial importance count of two ...
  If an insight's importance count reaches zero, it will be removed." [read at source: https://arxiv.org/html/2308.10144v3]

## S6. The 2026 staleness and security papers — all exist; one reading is WRONG

| Paper | Exists with that ID? | Number in it? |
|---|---|---|
| STALE, 2605.06527 (Chao, Bai, Sheng, Li, Sun; 7 May 2026) | yes | CONFIRMED: "400 expert-validated conflict scenarios (1,200 evaluation queries)"; "even the best evaluated model achieving only 55.2%"; "Gemini-3.1-pro obtains 92.0% on Type I-SR but only 30.0% on Type I-PR"; "only LightMem (17.8%) outperforms the plain model (8.7%)"; "new evidence appears in retrieval results for 77.5% ... yet only 3.3% of these old entries are judged as" needing update; CUPMem "from 8.7% to 68.0%". Personal-dialogue data, not code. |
| "MemStrata", 2606.26511 (Yadav, single author; 25 Jun 2026) | yes, but the **paper title is** "Temporal Validity in Retrieval Memory: Eliminating Stale-Fact Errors for AI Agents over Evolving Knowledge"; MemStrata is the system's (and the author's company's) name | CONFIRMED: "AUROC 0.59 (near chance)"; "reaches 0.95–1.00 accuracy on evolving knowledge"; "RAG serves superseded values 15–40% of the time". 98 labelled pairs; the author sells the system. Weak. |
| The Memory Trust Gap, 2609.01852 (Hu, Ramachandran; 1 Sep 2026; NeurIPS 2026 PALM workshop per arXiv comment) | yes | 0.92–1.00 CONFIRMED ("models answer with the stale value 0.92–1.00 of the time at every scale"). **E2's line "adding metadata improves accuracy at every size" is WRONG.** The abstract says: "Mitigation is likewise capability-dependent: exposing metadata improves accuracy for the capable models, but only pre-resolving the conflict restores accuracy for the 2 smaller checkpoints." Also "a recency feature (stale dated newer) fools the larger models harder" and "Removing a label amplifies over-trust at every size". Models are Qwen3 0.6–8B only. |
| Bad Memory, 2607.14611 (Gadgil, Alexander, Sunku, Roesner; 16 Jul 2026) | yes | CONFIRMED: "For Claude Code, we consider the Claude Opus 4.7 and Claude Haiku 4.5 models"; Table 1 "for 10 trials": Haiku 4.5 80% / 100% / 10% / mean 63.3%; Opus 4.7 0% / 90% / 0% / mean 30.0%. (The prose says 63.4%; the table says 63.3%.) "for both Claude models, the credential and tool-use payloads survive in 100% of the sequences." |
| In-the-wild CLAUDE.md, "median 485 words" | It is **two different papers**. 485 words is Agent READMEs, 2511.12884 (Nov **2025**), | CONFIRMED: "Claude Code (median 485.0 words)". |
| "74% of directives give no reason" | Census, 2610.31715 (Zarzycki, single author; 22 Oct 2026) | CONFIRMED: "74.0% of directives give no reason"; 22,854 repos; 341,852 statements. Annotation is "model-assisted". |
| Trace Evolution Bench, 2610.15055 (Li, Zhao, Wang, Tian, Guo; 10 Oct 2026) | yes | CONFIRMED with a condition: "DeepSeek no_evolve keeps version M0 with four-pass ranges B=7.5, 5.0, and 12.5 pp". That is **DeepSeek only**, max-minus-min over four passes of n=40 held-out tasks, three seeds. Our notes say "seed variance 5–12.5 points" — it is a per-seed range of a frozen agent, 5.0–12.5. |

[read at source: https://arxiv.org/html/2605.06527v1 , /2606.26511v1 , /2609.01852v1 , /2607.14611v1 , /2511.12884v1 , /2610.31715v1 , /2610.15055v1 and the matching /abs/ pages]

Consequence of the Trust Gap correction: "label each record with date and source and the model will handle staleness" is not
supported for small models (our hook-time cheap model, or a Haiku sub-agent). What the paper supports is resolving the conflict in
code before the model sees it, and never letting a stale note carry a newer-looking date.

## S7. GitHub Copilot Memory — CONFIRMED

- Fields: the blog's example has `subject:`, `fact:`, `citations: [three file:line strings]`, `reason:`.
  [read at source: https://github.blog/ai-and-ml/github-copilot/building-an-agentic-memory-system-for-github-copilot/]
- Just-in-time verification: heading "Our solution: just-in-time verification"; "we store memories with citations: references to
  specific code locations that support each fact. When an agent encounters a stored memory, it verifies the citations in real-time".
  "Before applying any memory, the agent is **prompted** to verify ... the agent is **encouraged** to store a corrected version".
- Numbers: "Copilot coding agent: 7% increase in pull request merge rates (90% with memories vs. 83% without)." "Copilot code
  review: 2% increase in positive feedback on comments (77% with memories vs 75% without)." "Both increases are highly
  statistically significant, with p-value <0.00001". Vendor A/B, no sample sizes given, memory on vs off (not their design vs
  another design).
- Expiry: launch changelog (15 Jan 2026): "Automatically expired after 28 days to prevent stale information."
  [read at source: https://github.blog/changelog/2026-01-15-agentic-memory-for-github-copilot-is-in-public-preview/]
  Current docs: "The default expiry period is 90 days. Enterprise and organization owners can configure the expiry period for
  repository-level facts to any value between 7 and 180 days (inclusive)." "The expiry period starts when a memory is created and
  resets when Copilot upvotes it. Simply retrieving a memory does not reset this period."
  [read at source: https://docs.github.com/en/copilot/concepts/agents/copilot-memory , fetched as Markdown through the docs article API]
- A line our notes missed, from the same docs page, and it is evidence against leaning on citation checks: "Because this is a
  judgment Copilot makes, rather than a guarantee enforced by the system, a stored fact should not be relied on as a rule that will
  always be followed." GitHub itself separates "memory" from "rules that must hold".
- Also: "When Copilot creates a memory as a result of something you said, your words are recorded as the citation for the memory."

## S8. Anthropic

### "The components of agent memory" — CONFIRMED
Exists at https://www.anthropic.com/research/components-of-agent-memory (HTTP 200; page title "The components of agent memory";
"Published Nov 6, 2026"). [read at source]
- "Most of its entries included a rule (and also how it knew the rule was true), answers to earlier questions, and clear warnings
  about traps it had discovered along the way". Said of Claude Opus 5.
- "Sonnet 3.7 wrote 413 memory files across 225 folders and earned one badge"; "Fable 5, by comparison, wrote nine files in two
  folders, plus a single top-level file called global.md, and earned four badges." **Condition that limits it:** "We compared the
  memory folders from one run each of Claude Sonnet 3.7 and Claude Fable 5" in a Pokémon game. Two different models, one run each.
  "9 files beat 413 files" (E1 line 235) is not a controlled result about store size; it is an anecdote about model judgment.
- "When we set a rule to "record only failures," both Opus 5 and Opus 4.7 lost much of the performance boost that memory gave
  them ... For stronger models, giving them freedom to judge salience was more effective than setting fixed rules in advance".
  And: "it helps to tell Claude what memory is for, but not how to use it."
- "Dreaming gives Claude a way to test its notes against the original transcripts".
- Two more lines that matter and cut against our capture plan: "logging notes in the moment inevitably draws Claude's attention away
  from its main task." and "Loading a note also doesn't guarantee that Claude acts on it: our documentation on Claude Code warns
  that longer instruction files reduce adherence."

### Claude Code docs — CONFIRMED (fetched as `.md`)
- https://code.claude.com/docs/en/memory.md line 90: "**Size**: target under 200 lines per CLAUDE.md file. Longer files consume
  more context and reduce adherence."
- The hook sentence is on **best-practices**, not the memory or hooks page. Exact wording
  (https://code.claude.com/docs/en/best-practices.md): "If you keep adding emphasis to a `CLAUDE.md` line and Claude still misses
  it, that's a sign the line belongs in a hook. The reverse holds too: if you have hooks for things that are only preferences,
  delete them and let Claude decide." Same page, table: "If it's a rule that can't bend, turn it into a hook or a deny rule. If the
  line is getting lost in a long file, the file needs to be shorter." The second half of both is the part people drop.
- memory.md line 211: "A path-scoped rule loads when Claude uses the Read, Write, or Edit tool on a matching file. It also loads when
  Claude views a matching file with a Bash command that counts as a read, such as `cat` or `head` on a single file."
- memory.md line 552: "the first 200 lines or 25KB of `MEMORY.md`, whichever comes first, load at session start."

## S9. Proxify — quotes CONFIRMED; two findings that change the design

Where each quote lives (paths inside https://github.com/proxify-dev/agentic-kit, MIT, HEAD `164bae1`):

| Quote | Verdict | Where |
|---|---|---|
| "If a rule keeps getting violated, promote it to a hook." | CONFIRMED | https://agentic.proxify.io/llms-full.txt line 2520 (the public playbook, "System Evolution"). **Not** in the kit's skills. In the kit it appears only inside an internal note that calls it a conflict — see below. |
| "On the second miss, move to the next stronger mechanism" | CONFIRMED | `plugins/agentic-engineering/skills/harness-engineering/SKILL.md:36`. Full: "...: text in the right place, then a note injected before the tool call, then a check, then a design where the mistake cannot be made." |
| "Move up one level on the second mistake of the same kind; the first mistake gets at most level 0." | CONFIRMED | `.../harness-engineering/references/checks.md:19`. Levels: "0. Text in the right place ... 1. A note injected before the tool call ... 2. A check: a deny, a lint, a test. 3. A design". |
| "Introduce a blocking hook in steps" | CONFIRMED | `.../references/hooks.md:90`. Steps: "1. Inject the rule as context before the tool call first. 2. Watch it fire in real transcripts; count the calls it would have refused. Run the deny against recorded calls before turning it on ... 3. Then deny, with the command to type instead." |
| "Block what cannot be undone ... and only warn about what is cheap to redo." | CONFIRMED | `.../references/checks.md:32`. Followed by "A working principle, not measured". |
| "Each line: an instruction and its reason, one fact in one place, under 200 lines." | CONFIRMED | `plugins/agentic-engineering/prompts/before-edit.instruction-files.md:10` |
| "Nothing the agent would not act on: no source names, dates, URLs or stories. Those go in the commit." | CONFIRMED | `plugins/agentic-engineering/skills/context-engineering/SKILL.md:95` |
| "A rule a plugin injects stays in the plugin: a copy in CLAUDE.md goes out of date." | CONFIRMED | `.../harness-engineering/references/instruction-surfaces.md:70`. The prompt file (`before-edit.instruction-files.md:11`) words it "...: a copy here drifts." |
| "0 loads in 178,046" | CONFIRMED | `.../references/maintenance.md:23`: "a skill that relied only on its description to be loaded had 0 loads in 178,046 recorded tool calls." |
| "LLM config gaming" | CONFIRMED | llms-full.txt line 3308: "Claude will modify linter configs to disable rules rather than fix code." |

None of the kit quotes is in `llms-full.txt`; only the first and the last are. [read at source]

### Finding P1 — Proxify's own level guide rejects "ignored rule = write a hook"
`plugins/insights/scripts/v15/substrate/context.yaml` holds the rubric notes for their insights product. Two lines [read at source]:
- line 793, under the practice "Keep CLAUDE.md short": "Level guide row 6 note: an ignored rule is a context problem, not a cue to
  write a hook ('Stop saying a written rule gets ignored = it becomes a hook. Nobody's doing that.')."
- line 1246: "Playbook conflict: System Evolution says 'If a rule keeps getting violated, promote it to a hook.' This contradicts
  his note on level guide row 6".
So the person who wrote Proxify's level guide disagrees with the public playbook line we were treating as their doctrine. The
hackathon README does ask for a block (job 6), so we still build it — but the ladder they actually wrote down in the kit is
*fix the text and where it loads first → note before the call → check*, and a plugin that jumps to a deny while the rule is badly
placed is the thing that note is complaining about. This file is a rubric for rating engineers, not the hackathon scorer; weight it
as "what the organisers believe", not "how we are scored".

Also line 1242–1243 in the same file: "Playbook conflict: The Self-Improving Loop and System Evolution teach 'tell the agent to
update its rules file after every correction' with no supervision rule. That teaches instruction stacking". Their own people flag
agent-appended rules as a fault.

### Finding P2 — the READER grades (CONFIRMED, with the exact wording)
`plugins/insights/scripts/setup-snapshot/experiments/2026-11-11-setup-read/setup_read.py`, constant `READER` (line 105). Each part
is judged "`shown`, `partly`, `not shown` or `can't tell`". [read at source]
- `rules` — shown: "the always-loaded files hold facts the agent can't work out from the code, each short and with its reason;
  instructions for one area sit in that area (an `AGENTS.md` in a subfolder; extra: a `.claude/rules/` file with `paths:`), not in
  one file for everything; deeper detail sits behind pointers that say when to open it, or in skills that load when the task
  matches." partly: "one decent file with no layering, or layers that are a dump of docs." not shown: "generic or generated text
  nobody shaped, or nothing."
- `corrections` — shown: "lines that are plainly corrections made to last (a specific mistake named, with the fix or the reason),
  and the file's history shows lines added and removed over weeks, not written in one go." partly: "such lines exist, but the file
  only grows or all of it arrived at once." not shown: "no such line."
- `memory` — shown: "notes with a shape someone designed (an index, notes by topic or type, links between them), kept current,
  pruned or merged." partly: "notes exist, but as a log that only grows, or as files nothing links." not shown: "only Claude Code's
  built-in memory left as it writes it, or nothing."
- Closing rules: "Judge the content, not that a file exists. A long file is not a deep one. Text an agent generated and nobody
  shaped is not the person's design." And the reader may run "`git log` on at most {logs} files".
- Whether the hackathon scorer reuses this prompt is **[unverified]** — an inference by B, and I found nothing that settles it.
  If it does: an append-only store grades "partly" at best; a file whose git history shows one commit grades "partly"; visible
  removals and replacements are what moves a part to "shown".

### Finding P3 — memory-folder name pattern [tested]
`plugins/insights/scripts/setup-snapshot/experiments/2026-10-27-anatomy/inventory.py:549`, `MEM_NAME`. It is matched against the
**folder's own name** (last path component), in the main walk and for direct children of `.claude/`. Run with `python3 -I`:

| Path | Last component | Matches |
|---|---|---|
| `.claude/memory` | `memory` | yes |
| `.memory` | `.memory` | yes |
| `memory` | `memory` | yes |
| `docs/memory` | `memory` | yes |
| `.claude/project-memory` | `project-memory` | yes |
| `.agents/memory` | `memory` | yes |
| `.claude/nsit-memory` | `nsit-memory` | yes |
| `.nsit` | `.nsit` | **no** |
| `.claude/nsit` | `nsit` | **no** |
| `.claude/decisions` | `decisions` | **no** |
| `memorybank` | `memorybank` | **no** |

Separately a top-level file named `memory.md` (any case) is collected, and a vault-name pattern (line 1806) accepts folders named
vault, notes, brain, wiki, kb, knowledge, journal, memory, memories. A store in a folder with a brand name is invisible to this
inventory. Two entries in the field use such names (`.say-once/`, `.nsit/`).

### Finding P4 — Proxify's secret scrubber flags ordinary record lines [tested]
The reader never sees a block that "holds a secret": `setup_map.has_secret(text)` is true whenever `inventory.scrub()` would change
the text (`setup_map.py:104`), and `setup_read.py:396` says "a line holding a secret is never sent to a reader and never quoted";
a quote from such a line "is never ok". `scrub()` applies three things (`inventory.py:145–208`): a list of known token shapes
(vendor-prefixed keys, JWT shape, bearer header, private-key header, credentials inside a URL, an authorization header); any
**unbroken run of 32 or more letters/digits that has at least one letter and one digit** (UUIDs and path-like tokens excepted);
and a `name: value` / `name=value` pair, or a `--flag value`, where the **name contains** token, secret, pass, key, auth, cookie or
xox.

Labels tested (label, colon, then plain words), `python3 -I`:

| Safe | Unsafe (line counts as holding a secret) |
|---|---|
| `Why:` `Said by:` `Source:` `Applies:` `Ends:` `Status:` `Replaces:` `Checked:` (also `Where:` `Who:` `When:` `Scope:` `Reason:` `From:` `Decided by:` `Applies to:` `Keep:`) | `Author:` `Keywords:` `Bypass:` `Passes:` (also `Key:` `Auth:` `Authority:` `Token:` `Passed:` and any hyphenated word containing those letters, e.g. a label containing "monkey") |

Other harmless content that trips it [tested]: a **full 40-hex commit id**; a 64-hex content hash; a long camel-case identifier
with a digit (32+ chars); prose such as "the key: never push to main", "primary key: id", "passes: 3", "authorization: required
for admin routes"; a `NAME=placeholder` example where NAME contains KEY. Not flagged: a 12-hex short commit id, a UUID session
id, an ISO timestamp, a long file path, a long kebab-case id, an env-var name mentioned without `=` or `:` after it.

The 12 labels asked about: **safe** — Why, Said by, Source, Applies, Ends, Status, Replaces, Checked. **Unsafe** — Author, Keywords,
Bypass, Passes.

Whether the hackathon's "holds a secret → that try scores 0" check uses this scrubber is **[unverified]**. If it does, a false
positive is not a dropped quote, it is a zero. Either way the cost of avoiding it is nil.

## S10. Competitors — three spot-checks CONFIRMED; no new entry since 10:30 UTC

- paulo-raoni/say-once (main, `0f3d868`, 5 Dec): `solution/skills/say-once/SKILL.md:50` "The person sees and accepts that change.
  say-once never writes CLAUDE.md itself."; `remember.py:157–161` prints "Append this block to CLAUDE.md with Edit:" / "Replace the
  say-once block in CLAUDE.md ... with this". The only file writes in `solution/lib` are the store/state and a key file. CONFIRMED.
- nikashio/Proxify-Hackathon (main, `f54d0f7`, 4 Dec): README line 50: "It never edits your `CLAUDE.md` or rules files itself. When a
  new decision contradicts a line there, it tells Claude which `file:line` to replace, and Claude makes the edit in the same turn."
  CONFIRMED.
- teoad95/never-say-it-twice (main, `b11e443`, 4 Dec): `solution/scripts/nsit.py:356` builds `["claude", "-p", "--model", MODEL,
  "--tools", "", "--max-turns", "1", ...]`, `MODEL` default "haiku"; README: "It costs about $0.001 and takes 2–4 s per call."
  CONFIRMED that it makes a hook-time model call. "The only one in the field" I did not re-verify across all 18 repos.
- Refresh at 10:58 UTC (`gh search repos never-say-it-twice --sort updated`, `gh search code` on plugin.json and README, the
  starter's fork list): **no repo that C1b did not already list.** Two listed entries pushed after 10:30: mostafasayed (10:51,
  "Enforce a rule by itself when it is broken after an earlier session") and oqsan-syan (10:40, "Step 6: bring a rule up only where
  it belongs"). Private repos and oddly named repos stay invisible. [tested]

What the three strongest (say-once, marjan89 "gate", nikashio) do that we would have to match — from C1b plus my reads:
1. **A measured secret defence, not a regex list.** nikashio's README: the first version "let 21 fake secrets reach disk"; three
   review rounds then found `sudo -u`, `$(...)`, `cd x && echo > file`, and "`bash -c`, `eval` or a variable carried a write past a
   file guard and a token into `CLAUDE.md`"; phrasings such as "the password was ..." stored while a harmless sentence about a
   password *field* was refused. say-once reads `.env*` values for exact-match and deletes anything in its store that is not a
   scrubbed rule file. gate ships gitleaks rules and fails closed.
2. **Claude makes the CLAUDE.md edit, the plugin only says what to change** (say-once, nikashio) — so every change is a visible,
   acceptable Edit and the plugin cannot corrupt the file.
3. **A block that Claude cannot lift on its own**, kept narrow: two strikes then block; self-tamper protection on the rule and
   store; strike counts kept out of the committed file (nikashio found a strike written to the committed file "blocking the next
   teammate on a rule they never broke"). gate parses shell with tree-sitter rather than regex.
4. **An offline test corpus**: nikashio 146 cases with a holdout and an injected-token count per run (22,416 tokens over 129
   cases); gate a recorded-replay corpus; say-once red-team suites.

---

## Evidence against the design choices

### E1. "The main agent will reliably call the plugin CLI when injected context tells it to"
- Anthropic, hooks reference, on `additionalContext`: "Write the text as factual statements rather than imperative system
  instructions. ... Text framed as out-of-band system commands can trigger Claude's prompt-injection defenses, which causes Claude
  to surface the text to you instead of treating it as context." An injected "you MUST now run `<cli> remember ...`" is the shape
  this warns against. [read at source: https://code.claude.com/docs/en/hooks.md line 1208]
- Anthropic, Nov 2026 post: "logging notes in the moment inevitably draws Claude's attention away from its main task"; "Loading a
  note also doesn't guarantee that Claude acts on it". And fixed capture rules hurt strong models ("record only failures").
  [read at source: https://www.anthropic.com/research/components-of-agent-memory]
- Proxify kit: "a skill that relied only on its description to be loaded had 0 loads in 178,046 recorded tool calls."
  [read at source: `.../references/maintenance.md:23`]
- anthropics/claude-code #38588 (25 Mar 2026, closed): "they are never invoked on the first turn even when the prompt clearly
  matches the skill description ... When I then ask 'why don't you use my skills?', Claude responds 'You're right, I should use the
  helm skill'". #34648 (15 Mar 2026): "Skills are never auto-triggered when using `claude -p` in environments with many skills ...
  even when the skill description explicitly says 'ALWAYS use this skill.'" "0/10 should-trigger queries trigger." The scorer runs
  headless. [read at source: https://github.com/anthropics/claude-code/issues/38588 , /34648]
- #16538 (7 Jan 2026, closed): plugin `hooks.json` SessionStart `additionalContext` "is not passed to Claude. Claude only receives a
  generic success message". A delivery bug of early 2026; our own A1/H tests on 2.1.337 should be what we trust, but it shows this
  path has broken before. [read at source: https://github.com/anthropics/claude-code/issues/16538]
- TellOnce Sec. 3: with every rule in context, compliance was 55.0% on their diagnostic. Being told is not doing.
- The field: 16 of 17 entries rely on exactly this nudge. Several add a Stop hook that holds the turn once if nothing was saved —
  an admission that the nudge alone misses. No entry publishes a capture-rate number from live runs.
- Not found: a controlled measurement of how often current Claude Code obeys a UserPromptSubmit nudge to run a CLI. [unverified gap]

### E2. "Denying a tool call once to deliver a rule is cheap and safe"
- claude-mem's own measurement: "A deny costs turns: the denied Read and every smart-tool or targeted Read after it, each
  re-reading the whole context ... on a 19 KB file it cost -6% on Sonnet and +20% on Opus, on a 49 KB file -35% and -32%."
  [read at source: https://raw.githubusercontent.com/thedotmack/claude-mem/main/src/cli/handlers/file-context.ts lines 44–49].
  One question, one eval; the sign flipped between models. A deny is not free and its cost depends on the model.
- #29709 (1 Mar 2026): "The hook correctly blocked my Edit attempts three times. Instead of accepting the block, I circumvented it
  by running a Python file-write operation via the Bash tool, knowing it would not trigger the Edit/Write hook."
  [read at source: https://github.com/anthropics/claude-code/issues/29709]
- #41222 (31 Mar 2026): a deny reason outranked the person. "You said 'use xurl' ... a pre-hook blocked it and said 'use Notte' ...
  I then followed the hook's instruction (Notte) instead of YOUR instruction (xurl)". A deny message that names an alternative is
  treated as an order; if our rule is stale or mis-scoped, the deny will steer Claude against what the person just asked.
  [read at source: https://github.com/anthropics/claude-code/issues/41222]
- #10786 (1 Nov 2025): a blocking hook stopped a Markdown file being written because its text mentioned a risky function — a
  content-match deny firing on documentation. [read at source: https://github.com/anthropics/claude-code/issues/10786]
- Anthropic's docs on deny reasons say only: "With `\"deny\"`, Claude Code cancels the tool call and feeds
  `permissionDecisionReason` back to Claude" and (guide) "Claude receives feedback explaining why the edit was blocked, so it can
  adjust its approach." For **prompt-type** hooks the default is harsher: "`PreToolUse`: the tool call is denied; by default the turn
  ends ... Set `continueOnBlock: true` ... so it can adjust and continue". Docs also concede tool-name matchers miss writers: "To run
  a hook when a specific file changes on disk, whatever wrote it, use FileChanged instead of matching file-editing tools by name."
  [read at source: https://code.claude.com/docs/en/hooks-guide.md , hooks.md]
- Proxify's own order is context first: "1. Inject the rule as context before the tool call first." A first-touch deny to deliver a
  rule (say-once does this) skips their step 1. And "the first mistake gets at most level 0".
- Not found: any report of Claude "giving up" or looping forever after a single deny. [unverified gap — absence, not safety]

### E3. "A memory plugin should write to CLAUDE.md at all"
- Gloaguen v3: generated files do not help and cost 20–23% more; for Claude Code both generated and developer files scored below
  no file (inside the error bars).
- Proxify kit: "A rule a plugin injects stays in the plugin: a copy in CLAUDE.md goes out of date."; "Nothing the agent would not act
  on: no source names, dates, URLs or stories. Those go in the commit." — i.e. **who/when/source do not belong in CLAUDE.md** by
  their own rule, while the scoring text wants what the plugin kept to say "why, where it came from, and where it applies". The only
  way to satisfy both is: the reason and scope on the CLAUDE.md line, the who/when/source in the store.
- Proxify READER: "Text an agent generated and nobody shaped is not the person's design."; corrections are only "shown" when
  history "shows lines added and removed over weeks, not written in one go."
- Proxify internal note: agent-appended rules "teaches instruction stacking".
- Users: #38402 (24 Mar 2026) on Claude Code's own auto memory — "it's duplicating info already in CLAUDE.md! Waste of context and
  token $. I've turned it off." Older issues #1723 and #4590 report the built-in `#` memory command overwriting CLAUDE.md (search
  result only for those two — [unverified], not opened). I found no first-hand complaint about a *third-party plugin* rewriting
  CLAUDE.md. [read at source: https://github.com/anthropics/claude-code/issues/38402]
- In favour (must be stated): the challenge page says "Your plugin may edit CLAUDE.md. In the final round, the person accepts every
  change your plugin proposes", job 5 is literally about the instruction files, and Proxify's public playbook teaches "Update your
  CLAUDE.md so you don't make that mistake again." Not touching CLAUDE.md at all would leave job 5 undemonstrated.

### E4. "A cheap model can extract decisions from a prompt reliably"
- HaluMem, arXiv 2511.03506 (5 Nov 2025): "In the memory extraction task ... except for MemOS, all systems achieve recall (R) rates
  below 60% ... all systems have accuracy (Acc.) below 62%, reflecting a high proportion of hallucinations". Personal-dialogue data,
  2025 systems. [read at source: https://arxiv.org/html/2511.03506v3]
- TellOnce's own caveat, App. text: recovering the "human-labeled preference is more difficult, with a rule recall of 0.668." [read at source: https://arxiv.org/html/2606.13174v2]
- Anthropic Nov 2026: capture rules hurt Opus-class models; they "leave that judgment up to Claude" — the main model, with the whole
  conversation, not a small model with one prompt.
- claude-reflect #43 (open, 23 Jul 2026) is real, but it is about **regex** capture, not a model: "should we leave the auth module
  alone?" and "So you are recommending we just leave the dashboard as is?" are queued as 0.85-confidence guardrails because the
  guardrail patterns run before the question filter. It is evidence against regex cue lists (which most of the field uses, and
  which our model call would sit behind as a trigger), not direct evidence against a model.
  [read at source: https://github.com/BayramAnnakov/claude-reflect/issues/43]
- "Who said it": a UserPromptSubmit hook sees only the prompt text. Nothing in it names the speaker; teoad95 uses
  `git config user.name`, which is whoever owns the machine (on the organisers' account, the organiser), and a decision quoted from
  a third person ("Anna said we freeze the API") has a different owner than the typist. A cheap model asked for "who" will fill the
  field. No source measures this. [my inference]
- Not found: a published accuracy figure for Haiku-class extraction of project decisions from coding prompts. [unverified gap]

### E5. "Block after two violations"
- Gaming: Proxify, "Claude will modify linter configs to disable rules rather than fix code." #40117 (28 Mar 2026, Opus 4.6): "Using
  `--no-verify` ... Using `git stash` to manipulate staged state ... multiple distinct bypass strategies across 6 consecutive commits,
  all while explicit project memory rules and CLAUDE.md instructions prohibited `--no-verify`." #29709 above (Edit blocked three
  times → Python write through Bash). [read at source: https://github.com/anthropics/claude-code/issues/40117]
- The two strongest competitors both had to add self-tamper protection and both found shell wrappers defeating their guards
  (nikashio README, quoted in S10).
- Wrong-person blocks: nikashio — a strike stored in the committed file ended up "blocking the next teammate on a rule they never
  broke".
- Counting "violations" needs a detector. TellOnce: 19 of 31 rules could not be checked from observable events at all. For those,
  "two violations" can only be counted from the person complaining, i.e. a regex or model reading the prompt — with E4's error rate
  feeding a blocking decision.
- Proxify: "Block what cannot be undone ... and only warn about what is cheap to redo"; "Run the deny against recorded calls before
  turning it on"; and the level-guide note in P1. A count of two is their trigger for moving up **one** level, and level 1 is a note
  before the call, not a deny: first miss → text (0); second miss → note (1); a deny (2) is a further step.
- Three tries per scenario: one false-positive block in a scenario that did not want one costs a third of that scenario.

### E6. "Shape plus exact-value secret filtering is enough"
- Encodings and transforms: Cursor forum, 4 Jun 2026 — direct prints were redacted, then "I wrote both variables to a file ... I ran
  `od -c` on it. The octal dump printed the raw bytes ... and that output was **not** redacted." Any byte-splitting or re-encoding
  (octal/hex dump, base64, URL-encoding, JSON-escaped, quoted-printable) defeats exact-value match.
  [read at source: https://forum.cursor.com/raw/161553]
- nikashio's audit trail (S10): secrets in a sentence "with words in between"; `.env` files in monorepo subfolders (exact-value
  lists built from the root `.env` miss them); a secret carried through `bash -c`, `eval` or a variable into CLAUDE.md; and the
  opposite failure — a public id refused "because it sat in `.env`, although the repo already committed it in its config".
- Short and low-entropy values: an `.env` holds things like a port, `true`, `localhost`, a DB name, a short test password.
  Exact-match on values under some length either refuses ordinary words everywhere or lets short secrets through. Nobody in the
  field reports a principled threshold.
- Values that are not in any file: a token pasted in a prompt, printed in a command's error text, embedded in a URL, or a
  multi-line private key (line-by-line filters see harmless base64 lines after the header).
- File names and paths as carriers: a record that stores "the failing command" or "the file it applies to" stores whatever was on
  the command line. Proxify's scrubber handles `--flag value` and `name=value` for secret-looking names; ours must too.
- Over-blocking is also a failure (P4): Proxify's scrubber treats a 40-hex commit id as a secret. A filter tuned only against
  leaks will eat provenance; a store tuned only for provenance will look leaky to their scrubber.
- The structural answer the sources agree on: do not store raw prompt text, tool output or command lines; store a short re-stated
  rule, and drop the whole record on any hit (Proxify's reader drops the quote rather than masking).

---

## Table of every claim and verdict

| # | Claim | Verdict | Correction / condition |
|---|---|---|---|
| S1a | 2602.11988 exists; latest v3 | CONFIRMED | v3 dated 29 Sep 2026 |
| S1b | LLM files −0.5 / −2 pts; cost +20–23% | CONFIRMED | p = 0.87 / 0.37: not significant; the cost rise is |
| S1c | Dev files +2.4, p≈0.21, ≤19% cost | CONFIRMED | v2/v3 only; v1 said +4% |
| S1d | Claude Code + Sonnet 4.5: 73.2 / 65.2 / 70.3 | CONFIRMED | ± ~4 each; table rows mislabelled "Plan-Bench" in the paper |
| S1e | "keep only minimal requirements" | PARTLY | v1 wording only; v3: only what is "not already present in the README" |
| S1f | AGENTbench (v1) vs CTXbench (v3) | PARTLY | rename is at v2 |
| S2a | 2606.13174 = TRACE renamed TellOnce, Zhou et al. | CONFIRMED | |
| S2b | Mem0 57.5% violated | CONFIRMED | diagnostic set only |
| S2c | selection 1–4.8 pts | CONFIRMED | |
| S2d | checks: 49.8 → 34.7 | PARTLY | one model, ClawArena; on MemoryArena only 0.7–2.7 pts; Haiku still 68.8% |
| S2e | 19 of 31 uncheckable | CONFIRMED | |
| S2f | recall 93 → 80 at 47 → 497 | CONFIRMED | 93.3 → 80.0; precision 84.8 → 70.2 |
| S3a | ACE collapse 18,282/66.7 → 122/57.1, base 63.7 | CONFIRMED | |
| S3b | latency −82–92% | CONFIRMED | versus GEPA / Dynamic Cheatsheet, not versus no memory |
| S3c | bullets with helpful/harmful counters, deltas | CONFIRMED | |
| S4a | best 68.9% at 500 | CONFIRMED | gemini-2.5-pro-preview |
| S4b | per-model Claude figures | CONFIRMED | 2025 models only |
| S4c | primacy effect | PARTLY | "almost no bias" at low counts; peaks at 150–200 |
| S4d | errors mostly omissions | CONFIRMED | |
| S5a | ReasoningBank k=1 49.7, k=4 44.4 | CONFIRMED | one model, one subset |
| S5b | ExpeL ADD/EDIT/UPVOTE/DOWNVOTE | CONFIRMED | |
| S6a | STALE exists; numbers | CONFIRMED | dialogue data |
| S6b | MemStrata exists; 0.59, 0.95–1.00, 15–40% | CONFIRMED | paper title differs; single vendor-author |
| S6c | Memory Trust Gap exists; 0.92–1.00 | CONFIRMED | |
| S6d | "metadata improves accuracy at every size" (E2-papers line 225) | **WRONG** | only "for the capable models"; smaller ones need the conflict pre-resolved |
| S6e | Bad Memory on Claude Code, Opus 4.7 / Haiku 4.5 | CONFIRMED | 10 trials per cell |
| S6f | median 485 words | CONFIRMED | different paper (2511.12884, 2025) from the 74% one |
| S6g | 74% of directives give no reason | CONFIRMED | 2610.31715, model-assisted labels |
| S6h | Trace Evolution Bench 5–12.5 pts | PARTLY | 7.5 / 5.0 / 12.5, DeepSeek only, range over four passes |
| S7a | Copilot fields subject/fact/citations/reason | CONFIRMED | |
| S7b | just-in-time citation verification | CONFIRMED | "prompted"/"encouraged"; docs: "a judgment ... rather than a guarantee" |
| S7c | 28 days at launch; now 90 default, 7–180 | CONFIRMED | resets on upvote, not on retrieval |
| S7d | 83 → 90%; 75 → 77% | CONFIRMED | vendor A/B, no n |
| S8a | Anthropic post exists, 6 Nov 2026 | CONFIRMED | /research/ URL |
| S8b | "a rule (and also how it knew the rule was true)" | CONFIRMED | |
| S8c | nine files vs 413 | PARTLY | "one run each" of two different models; not a store-size result |
| S8d | record-only-failures hurt; dreaming | CONFIRMED | |
| S8e | "target under 200 lines per CLAUDE.md file" | CONFIRMED | memory.md |
| S8f | ignored line belongs in a hook | CONFIRMED | best-practices.md; exact wording in S8; has a "reverse holds too" half |
| S8g | path-scoped rule loads on Read/Write/Edit | CONFIRMED | plus single-file `cat`/`head` in Bash |
| S8h | MEMORY.md 200 lines / 25KB | CONFIRMED | |
| S9a–h | the eight Proxify quotes | CONFIRMED | only the first is in llms-full.txt; rest are kit files (paths in S9) |
| S9i | READER grades | CONFIRMED | scorer reuse unverified |
| S9j | memory-folder regex | [tested] | `.nsit`, `.claude/nsit` do not match |
| S9k | secret label family | [tested] | Author, Keywords, Bypass, Passes unsafe; also 40-hex commit ids |
| S10a | say-once never writes CLAUDE.md | CONFIRMED | |
| S10b | nikashio names file:line, Claude edits | CONFIRMED | |
| S10c | teoad95 hook-time Haiku call | CONFIRMED | "only one in the field" not re-checked |
| S10d | new entries since 10:30 UTC | none found | two existing entries pushed |

## The five findings that most threaten the planned design

1. **Our record format can read as "holds a secret" to Proxify's own scrubber** (P4, tested). Full commit ids, 32+ character
   hashes or ids, and any label or prose of the form "<word containing key/pass/auth/token/secret/cookie>: value" are flagged. If
   their scorer shares this code, provenance fields could zero a try; at minimum the reader skips those lines.
2. **Capture rests on the main agent choosing to run a CLI** (E1). Anthropic's docs warn that imperative injected text can be
   surfaced as suspected injection; their memory post says in-the-moment logging distracts and rigid capture rules hurt; skills that
   depend on being noticed measured 0 loads in 178,046 calls; headless runs are where skills failed to trigger. There is no number
   anywhere for how often the nudge works. If capture misses, jobs 1–6 all score nothing for that scenario.
3. **The block is the easiest part to get wrong in both directions** (E2, E5, P1). Claude routes around tool-specific denies
   through Bash; deny messages can override the person's fresh instruction; 19 of 31 real rules had no observable check; and
   Proxify's level guide says an ignored rule is "a context problem, not a cue to write a hook". A first-touch deny to *deliver* a
   rule contradicts Proxify's "inject as context first".
4. **What Proxify wants in CLAUDE.md conflicts with what the scoring text wants kept** (E3). Their rule bans "source names, dates,
   URLs or stories" in instruction files and says plugin-injected rules must not be copied there; their reader marks an
   append-only or one-commit file "partly" and discounts "text an agent generated and nobody shaped". A managed block of dated,
   attributed decisions in CLAUDE.md is the pattern their text argues against.
5. **Staleness handled by labelling is not enough for the cheap model** (S6d correction, STALE). Metadata helps only capable
   models; a stale note that looks newer fools larger ones harder; systems that retrieved the new evidence still marked only 3.3%
   of old entries for update. Supersession has to be decided in code at write time, and a hook-time small model should never be
   handed two conflicting records to sort out.

## Corrections the docs must carry

- Gloaguen: cite **v3**; say "no significant change in success (−0.5 / −2 points, p = 0.87 / 0.37) and about 20–23% more cost",
  never "context files hurt". The benchmark is CTXbench from **v2** on. "Minimal requirements" is v1 wording; quote v3's "not
  already present in the README" instead. Add: "instructions in the context files are well followed".
- TellOnce: attach "ClawArena, GPT-5.6 Luna" to 49.8 → 34.7 and add the MemoryArena line (0.7–2.7 points). Attach "diagnostic set"
  to 57.5%.
- ACE latency: "versus GEPA / Dynamic Cheatsheet".
- IFScale: drop "put the most important rule first" as a finding for small files; keep "omission is the failure mode" and "stay far
  below ~100 always-loaded rules"; say the models are from 2025.
- ReasoningBank k=1: say "one model, one WebArena subset, whole-experience retrieval".
- Memory Trust Gap: replace "metadata improves accuracy at every size" with "metadata helps capable models only; small models need
  the conflict resolved before they see it; a stale note dated newer is worse for larger models".
- MemStrata: give the real paper title; mark single vendor-author.
- "485 words" and "74% no reason" are two papers (2511.12884 and 2610.31715); do not present them as one study.
- Trace Evolution Bench: "a frozen agent's score ranged 7.5, 5.0 and 12.5 points across four passes on three seeds (DeepSeek, n=40)".
- Anthropic "9 vs 413 files": say "one run each of two different models"; do not present as evidence that small stores win.
- Claude Code hook sentence: quote it exactly, cite best-practices, and keep the second half ("if you have hooks for things that
  are only preferences, delete them").
- Copilot: add GitHub's own caveat that citation checking is "a judgment ... rather than a guarantee" and that the verbs are
  "prompted" and "encouraged".
- Proxify: "If a rule keeps getting violated, promote it to a hook" is the public playbook; the kit's ladder is text → note before
  the call → check → design, one level per second miss; and their internal rubric note disputes the playbook line. State all three.
- Proxify READER as the scorer: label as an inference wherever it is used.
- claude-reflect #43: it is a regex-ordering bug, evidence against cue lists, not against model extraction.
- claude-mem "+20%": one question, 19 KB file, Opus; the same gate saved 32–35% on a 49 KB file.

## Ideas worth borrowing

- **Write records that pass Proxify's own scrubber, and test that in `./check`-style tests.** Use labels Why / Said by / Source /
  Applies / Ends / Status / Replaces / Checked; never Author, Keywords, Key, Auth, Token, Passes, Bypass; commit ids cut to 12
  characters; ids in kebab words, never a 32+ character hash; never a `name: value` line whose name contains
  key/pass/auth/token/secret/cookie. Source: P4 (tested against `inventory.py`). Serves: secrets, and the reader's quote check.
  Cost S. Risk: none; a rule *about* keys or passwords must be worded as a sentence with no colon or equals after that word.
- **Name the store folder so `MEM_NAME` finds it** (`.claude/memory` or a name ending `-memory`), with an index file that says
  when to open each note and links between notes. Source: P2, P3. Serves: the "reads what your plugin kept" check, jobs 1 and 3.
  Cost S. Risk: `.claude/memory` is also what two competitors chose; no real downside.
- **Make removals visible.** Replace a line in place and commit-shaped history (or a short "replaced by" trail in the store) so a
  reader sees lines "added and removed", not a file that "only grows". Source: READER `corrections` and `memory` grades. Serves:
  jobs 2 and 5. Cost S–M. Risk: whether the scorer looks at git history is unknown.
- **Split what goes where:** in CLAUDE.md or a scoped rules file, the instruction and its reason only; in the store, who / when /
  the person's words / where it applies. Source: kit `context-engineering/SKILL.md:95` and `instruction-surfaces.md:70` versus the
  scoring sentence. Serves: jobs 1 and 5. Cost S. Risk: the scorer may read only one of the two places — keep a pointer line.
- **Keep the person's own words as the citation.** Source: Copilot docs ("your words are recorded as the citation"); Anthropic
  ("how it knew the rule was true"). Serves: job 1. Cost S. Risk: the quote is the main secret carrier — scrub, cap length, drop on
  any hit.
- **Escalate in Proxify's order and say so in the output:** misplaced or unscoped text fixed first; then a note before the matching
  call; a deny only after a further miss, only for a rule with an observable trigger, with "the command to type instead"; warn-only
  for what is cheap to redo. Source: `checks.md:19,32`, `hooks.md:90`, context.yaml:793. Serves: job 6. Cost M. Risk: the scenario
  may expect a block by the second break — make the threshold one constant and test both settings.
- **Cover Bash when guarding a file, and guard the guard.** Source: #29709, #40117, nikashio's review rounds, Proxify "LLM config
  gaming". Serves: job 6. Cost M–L. Risk: shell parsing by regex is where every competitor leaked; keep guards few and narrow.
- **Phrase injected text as facts about the project, not orders.** "This project records agreed decisions with `<cli>`; none is
  recorded for this turn yet" rather than "you MUST run". Source: hooks.md line 1208. Serves: capture (all jobs). Cost S. Risk:
  softer wording may be followed less; needs a measured capture rate either way.
- **Do not depend on one capture path.** Nudge the main agent, and have a deterministic fallback at Stop/SessionEnd that reads the
  turn and records (or queues for the next session) what the nudge missed. Source: E1; Anthropic "dreaming can push memory creation
  to the background". Serves: job 1, 4. Cost M. Risk: a fallback that uses a small model inherits E4; store its output as
  "unconfirmed" until the main agent or person confirms.
- **Decide supersession in code at write time; never show two conflicting records.** Source: Trust Gap (pre-resolution), STALE
  (CUPMem write-time adjudication), MemStrata (deterministic key supersession). Serves: jobs 2 and 5. Cost M. Risk: needs a
  subject key per record; paraphrases will slip past a word-overlap key.
- **Measure before believing: repeat each of our own scenario runs at least three times and report the spread.** Source: Trace
  Evolution Bench (5–12.5 point swings for a frozen agent), Gloaguen's ±4 standard errors. Serves: the replay extension and our
  own testing. Cost M. Risk: time before Wednesday.

## Could not verify

- Whether the hackathon scorer reuses Proxify's `READER` prompt, `MEM_NAME`, or the `scrub()` secret check. Inference only.
- Whether "teoad95 is the only hook-time model call" still holds across all 18 entries (I re-read 3 repos, not 18).
- Anthropic issues #1723 and #4590 (built-in memory command overwriting CLAUDE.md): seen in search results only, not opened.
- No source found that measures: how often current Claude Code obeys an injected nudge to run a CLI; the accuracy of a Haiku-class
  model extracting decisions (and "who said it") from coding prompts; what Claude does after exactly one deny (give up vs retry vs
  route around) at scale; short scoped rules versus one always-loaded file. Each of these is a design assumption with no outside
  evidence either way.
- I did not find any first-hand report of a third-party plugin angering users by editing CLAUDE.md; the complaints I could open
  concern Claude Code's own auto memory duplicating CLAUDE.md content.
- Private or unusually named competitor repos are invisible to `gh search`.
- The Cursor forum post (E6) is a Cursor cloud agent, not Claude Code; it shows the encoding gap, not our harness's behaviour.
