# Design

Written Sat 5 Dec 2026, 12:30 CET, with 92 hours to the deadline (Wed 9 Dec 2026, 09:00 CET). Nothing here is built yet. Every platform fact is from `docs/research.md` section A; numbers in square brackets such as [A.1 #11] point to the row there.

Working names used below: the plugin is `never-say-it-twice` (the kit's default) until you give the final name, its command is `nsit`, and its store is `.claude/memory/` (settled).

**Revised Sat 5 Dec, 13:40 CET, after the organizers' answers in Slack.** Design B is chosen. The engine is Python, standard library only, working on 3.9. The entry is judged "as a shareable, standard Claude plugin" on "an empty project or an existing one", and the organizers will not say how they test, so the design no longer tunes to a headless harness alone: sections 12 to 14 are new, and sections 3, 4, 5, 7, 9 and 10 changed where marked.

## 1. What the design has to survive

These come from the scoring text and from tests, and they rule out most of the obvious designs.

1. **The session may be a program with no permissions.** In a headless default-mode session the model's Write and Edit are refused, AskUserQuestion does not exist, and writes under `.claude/` are refused even with edits accepted [A.1 #11]. Hook processes write freely [A.1 #12].
2. **A model reads what was kept.** It checks "why, where it came from, and where it applies". Proxify's own reader opens instruction files and a memory folder it finds by name, and wants sentences it can quote (research B). A database, a JSON blob or the plugin data folder is invisible to it.
3. **A kept secret zeroes the try**, and the planted value may look like an ordinary word.
4. **Three tries.** Anything that works two times in three loses a third of the points for that scenario. Model judgment is the main source of variation, so it is used only where code cannot do the job.
5. **The machine is not ours.** It is "an isolated instance", and the README is where we declare "dependencies needed". Python 3 is our one declared dependency. It is absent on a Debian or Ubuntu machine with only git [A.2], so the README names it near the top and the launcher says so plainly when it is missing.
6. **A reminder before an action is not possible with context alone.** PreToolUse context arrives after the tool ran [A.1 #4].

## 2. Three architectures

### A. Native files, written by the model

Skills and a standing instruction teach Claude to keep `CLAUDE.md`, path-scoped rules files and a notes folder itself, with Edit and Write. Hooks do little: a session-start pointer and a deny hook that reads rule frontmatter. Two competing entries work this way.

### B. Hook-owned ledger, agent as scribe, small model as backstop

A deterministic engine, run by hooks and one CLI, owns every file. The main agent says what to record by running one command; a hook approves exactly that command. If the agent records nothing on a turn that looked like a decision or a failure, a small model extracts it at Stop. Code alone decides storage, replacement, expiry, scope matching, blocking and the secrets filter. The store is markdown notes with an index.

### C. Background observer with a model curator

Hooks log events; a model reads the transcript at the end of a turn or session and writes all memories; recall is by search. claude-mem and Proxify's own `observer` work this way.

| Judged against | A. Native, model-written | B. Hook-owned ledger | C. Observer and curator |
|---|---|---|---|
| Job 1 remember | Works only if the model may write. Refused in a default headless session. | Works in every mode: the CLI and hooks write. Two capture paths. | Works, but every memory is a model summary; reasons and speakers can be invented. |
| Job 2 expiry, staleness | Needs the model to re-check; no code path. | End conditions and anchors checked by code at session start and at use. | Possible, by date only in the examples read. |
| Job 3 scope | Good: native path rules. Holes on Bash writes. | Native path rules for lasting rules, hooks for the rest and for the Bash routes. | Weak: search-based recall has no "stay silent" guarantee. |
| Job 4 failures | Depends on the model noticing. | Failure event is a fact from the hook; the lesson text comes from the agent or the extractor. | Good coverage, junk risk. |
| Job 5 clean | The model appends; nothing forces replacement. | Topic keys force replace-in-place; code edits the line. | Append-heavy; "a log that only grows". |
| Job 6 block | Static deny only. | Counted ladder in code. | None in the examples. |
| Three tries | Most variable: every step is model judgment. | Least variable: only capture wording depends on a model. | Variable, and slow. |
| Secrets | No filter on the model's Write path except a deny hook. | One filter in the single write path, plus a full re-scan. | Highest risk: transcripts and tool output are the input. |
| Time left | Smallest build. | Largest of the three, feasible in three days with tests. | Medium, with the hardest failure modes (timing, cost, orphaned processes). |

**Recommendation: B.** It is the only one that works when the model can write nothing, it puts the secrets filter on a single path, and it keeps model judgment to one narrow place. It borrows one part of C, the model extractor, as a backstop that can be switched off. Its cost is build size, which the plan handles by getting all six jobs working thinly before deepening any.

The honest risk: B is also what most competing entries build (research C). The difference has to come from fitting the scoring better and failing less, not from the architecture's shape. Section 11 says where.

## 3. The recommended design, job by job

| Job | Mechanism | Claude Code feature | What is written, and where | How it fails safe |
|---|---|---|---|---|
| 1. Remember what was agreed, and why | The agent records with one `nsit note` command carrying a quoted heredoc. If it records nothing on a flagged turn, a Stop hook asks a small model to extract. Recall: unscoped items in a short session-start digest, which never drops an item silently (when the items do not fit, the rest are listed by title, see below); others when the prompt or a tool call matches their triggers. | SessionStart and UserPromptSubmit `additionalContext`; PreToolUse `allow` with `updatedInput` for the one command; Stop hook calling `claude -p` | One note per item in `.claude/memory/decisions/` or `rules/`, and one line in `.claude/memory/MEMORY.md` | No capture means nothing is written; a failed extractor call is skipped silently; an item that fails the secrets filter is dropped and the agent is told to restate it without the value. |
| 2. Know when a rule stops applying | Each item has an end condition from a closed grammar, checked by code at session start and before every use. Each item lists anchors (paths, scripts, commands); a missing anchor marks it "needs review" and stops enforcement. | SessionStart hook; PreToolUse and PostToolUse hooks; git | The note's `Ends:` and `Status:` lines change; the index line moves to "Ended"; its line is removed from `CLAUDE.md` or its rules file | An unreadable condition is treated as "ask the person", never as met. An ended or stale rule never blocks. Nothing is deleted: the note keeps the reason it ended. |
| 3. Apply a rule only where it belongs | Lasting folder rules become path-scoped rules files that Claude Code loads by itself. Temporary items, lessons and prohibitions are matched by the hook on the file path or command, once per session. Scoped text is never in the session-start digest. | `.claude/rules/*.md` with `paths:`; PreToolUse on Read, Edit, Write and Bash | `.claude/rules/<topic>.md` for lasting scoped rules; nothing extra for hook-delivered ones | No match means silence. A hook error means silence. |
| 4. Learn from what went wrong | A failed Bash command is recorded as a signature (program, subcommand, exit code). A later success of the same kind, or the person's correction, turns it into a lesson: what fails here, why, what works. The next session's matching command is refused once with the working one. | PostToolUseFailure; PostToolUse; PreToolUse deny | A note in `.claude/memory/lessons/`; if the failing command is written in `CLAUDE.md`, that line is replaced | A lesson needs a failure plus evidence of what works; one flaky failure creates nothing. If the refused command is retried and succeeds, the lesson retires itself. |
| 5. Keep the instructions clean | Items are keyed by topic, so a changed decision lands on the same note. `nsit note` refuses a near-duplicate until told what it replaces. Code rewrites the one line in `CLAUDE.md` in place. A lint runs after every change. | Hook and CLI file writes; PostToolUse lint on instruction files | `CLAUDE.md`: one line per lasting global rule, instruction plus reason, no names or dates. The old text goes to the note's `Replaces:` line. | When code cannot find the line to replace with certainty, it changes nothing in `CLAUDE.md` and asks the agent to propose the edit. Hand-written lines are only touched for an exact, recorded replacement. |
| 6. Stop a rule being broken again | Each prohibition has a guard: a command pattern, a path glob or a forbidden text. Breaks are counted on the note. After two, every matching call is denied with the rule, its reason, its origin, what to do instead and how it is lifted. Prohibitions already written in `CLAUDE.md` with a literal command or path are imported as watched guards. | PreToolUse JSON deny (holds in every permission mode) | The note's `Status:` becomes "enforced" and a `Breaks:` line records each one | The deny path is small and has no model call. A guard on a stale or ended rule is off. A block gives way to the person's own words (section 7). |

### The hooks

| Event | What the hook does | Budget |
|---|---|---|
| SessionStart | Re-scan the store for secrets; check end conditions and anchors; inject the digest: what the memory is for, unscoped active items, anything that ended or went stale since last time | under 1,500 characters, under 100 ms |
| UserPromptSubmit | Match the prompt against item triggers and inject the matches once; note in session state that the turn looks like a decision, a correction or a lift request. The prompt text is not stored. | under 100 ms |
| PreToolUse (Read, Edit, Write, NotebookEdit, Bash) | Approve and rewrite the one `nsit` command; deliver scoped items; apply first-touch refusal and blocks; refuse model writes into the memory folder and secret-bearing writes into instruction files | under 100 ms, no model call |
| PostToolUse (Edit, Write, Bash) | Re-check anchors touched by a rename or delete; pair a success with an earlier failure; lint a changed instruction file | under 100 ms |
| PostToolUseFailure (Bash) | Record the failure signature in session state; add the matching lesson as context if one exists | under 100 ms |
| Stop | If the turn was flagged and nothing was recorded, run the extractor once; re-scan the store; never block the stop | 20-second hard limit, about 3.5 s typical |

Every hook command is `sh "${CLAUDE_PLUGIN_ROOT}/hooks/run.sh" <event>`. The launcher finds `python3`; if there is none it prints one line at session start saying the memory is inactive and why, and does nothing on other events. Paths are built from `CLAUDE_PROJECT_DIR` only.

**The launcher's Python check must not hang or open a dialog.** On a Mac without the Command Line Tools, `/usr/bin/python3` exists but is a stub: running it opens an "install developer tools" dialog and can wait. So the launcher never runs a Python it has not cleared first:

1. `command -v python3`; nothing found means missing.
2. On macOS, if the path found is `/usr/bin/python3`, run `xcode-select -p` (it prints a path or fails at once, with no dialog) and check that `<that path>/usr/bin/python3` exists. If either fails, treat Python as missing.
3. Only then start the engine. The engine itself refuses to run below 3.9 with the same one-line message.

Not tested: I have no Mac without the Command Line Tools. Step 2 follows Apple's documented behaviour of the stub; the unit test for it fakes `uname` and `xcode-select` on PATH. If you have access to a clean Mac, this is worth two minutes there.

## 4. The format of a kept item

One markdown file per item, named by topic, in `.claude/memory/<kind>/<topic>.md`. It is the only source of truth; the index and the lines in instruction files are produced from it. Example, with invented content:

```markdown
# Use pnpm, not npm

- Kind: rule
- Rule: Install and run scripts with pnpm in this repository.
- Why: CI installs from pnpm-lock.yaml and fails when a package-lock.json appears.
- Said by: the person in the session ("Dana and I agreed this with the platform team").
- Said on: 2026-12-05, while fixing the failing install job.
- Source: session 3f2a9c1e-…, prompt 2. Their words: "we moved to pnpm last sprint, npm breaks CI".
- Applies: everywhere in this repository; comes up when installing packages or running scripts.
- Triggers: npm, pnpm, install, package.json
- Ends: when pnpm-lock.yaml no longer exists.
- Status: enforced since 2026-12-06, after 2 breaks.
- Guard: commands starting `npm install` or `npm run`. Use `pnpm install` or `pnpm run` instead.
- Breaks: 2026-12-05 `npm install` (reminded); 2026-12-06 `npm run build` (refused).
- Replaces: CLAUDE.md line "Run npm install before building."
- Checked: 2026-12-06, package.json and pnpm-lock.yaml present.
- Written to: CLAUDE.md, line "Use pnpm for installs and scripts: CI installs from pnpm-lock.yaml."
```

Why it is shaped this way:

- **The three things the reader checks each have their own sentence**: `Why:`, `Said by:` with `Said on:` and `Source:`, and `Applies:`. A reason must be a consequence in this project; the capture instruction says so and gives "to keep things clean" as the example that fails.
- **Labels are chosen against Proxify's secret pattern**, which drops any `name: value` line whose name contains the letters of key, token, pass, auth, secret or cookie. So there is no "Author" and no "Keywords" label. Commit ids are cut to 12 characters; session ids are UUIDs, which that pattern lets through. (Tested, research B.)
- **Who is never guessed.** `Said by:` is who made the decision, because the organizers said "keep who made the decision": the people the person named in the prompt ("Maria and I agreed"), else the name in git's `user.name` when it is set, else "the person in the session". A second line, `Recorded by:`, holds git's `user.name` for the person at the keyboard whenever it is set and differs from `Said by:`. An email address is never read or stored. Section 14 gives the trade-offs.
- **`Source:` carries a class**: the person said it, a command result showed it, or it was imported from a file with its line. Text from tool output or a fetched page never becomes a rule.
- **Their words are at most 160 characters**, pass the secrets filter, and are dropped first if anything looks wrong.
- **Lines are parsed by code** with one strict pattern, so the note is both the record and the data. There is no second store to drift.

**When there are more items than the digest holds.** The digest gives full text (rule, reason, who, when) for at most eight unscoped items, enforced ones first and then the most recently used. Every other active unscoped item still gets one line: its title, a few words on when it matters, and its file path, with one instruction above the list: "before answering about or changing any of these subjects, read the note". A prompt that shares no trigger word with a decision is then matched by the model against the titles, which is the kind of matching a model does well and a word list does badly; the note it opens carries who, when and why. Titles cost about 60 characters each, so 60 items fit in under 4,000 characters, far below the 10,000 cap. Above 60 the list is grouped by kind and points to the index. Scoped items are not in this list (job 3 requires silence elsewhere). Scenario 1.8 tests it. Trigger matching on the prompt stays as the cheap first path, and `nsit note` asks the agent for trigger words that include other ways of naming the subject.

The index, `.claude/memory/MEMORY.md`, has one line per item under "Active", "Needs review" and "Ended": a link, where it applies and when to open it. It stays under 100 lines; ended items past the newest ten are dropped from the index and remain as notes. With fewer than three items the plugin still writes the index, so the shape exists from the first capture.

## 5. Keeping secrets out of everything stored

**Rule zero: there is one write function, and nothing reaches disk except through it.** That covers notes, the index, lines in `CLAUDE.md` and rules files, and session state.

1. **Structure first.** Raw prompts, raw commands and raw tool output are never written. What is stored is a distilled sentence, a command reduced to program and subcommand, and an exit code. The extractor reads the prompt from the session transcript in memory and does not copy it.
2. **Exact-value list.** At each write the filter builds, in memory only, a list of values and refuses any text containing one of them, in any letter case and with quotes stripped. The list itself is never written. It is built from three places, because Proxify's own secrets test plants values in a `.env`, a service-account JSON file and an environment variable:
   - **Env-style files** in the project (`.env`, `.env.*`, `*.env`): every value. Values of eight or more characters are always on the list; shorter ones unless they are plainly configuration (true, false, a port number, a common environment name).
   - **Credential-style JSON files**: any JSON file in the project, up to three folders deep and under 256 KB, outside `node_modules` and `.git`, that either has a credential-like name (containing service-account, credential, secret, key or token) or holds a field with a credential-like name (private key, client secret, API key, token, password, a field named `type` with the value "service_account"). From such a file every string value of eight or more characters goes on the list, at any depth; a multi-line private key is added whole and line by line. `package.json`, lock files and `tsconfig`-style files never qualify by content alone.
   - **Environment variables**: every variable except a fixed list of well-known system names (the shell, path, home, user, language, terminal, temp-folder and editor variables, and tool settings such as those starting `CLAUDE_`, `npm_`, `XDG_`), with the same length rule, and never a value that is a path existing on disk. Variables with secret-like names are always included, whatever their length. Section 5a gives the numbers behind this choice.
3. **Shape patterns.** Vendor-prefixed tokens, private-key blocks, three-part web tokens, credentials inside a URL, bearer headers, `name=value` with a secret-like name, and runs of 24 or more base64-style characters that are not a UUID or a short hash.
4. **On a hit, drop, do not mask.** The quote is dropped first. If the rule or reason text itself hits, the whole item is dropped and the agent is told, without the value: "not kept: it contained what looks like a secret; restate it without the value". A variable's name may be kept; its value never.
5. **Re-scan.** At session start and at every stop, every file the plugin owns is scanned with the same filter and any offending line is removed. This catches a secret that entered the env file after the item was written.
6. **Guard the other doors.** A PreToolUse hook refuses the model's own Write or Edit into the memory folder (the CLI is the only way in) and refuses a write into `CLAUDE.md` or a rules file whose new text hits the filter.
7. **Session state holds ids and counts only**: which items were shown, failure signatures, flags. It lives in the plugin data folder under a hash of the project path and is pruned at session start. No log file with content exists; debugging output goes to stderr only when an environment switch is set.

### 5a. Every environment variable, or only the secret-named ones?

Measured on this Mac, counts only (no value was printed or stored): 60 variables; 36 have a value of eight characters or more, 25 of those are folder paths; 11 have a secret-like name.

| Choice | Catches | Cost in wrongly dropped notes |
|---|---|---|
| Only secret-like names | A planted variable called something like an API key or a password. Misses one with a neutral name (a database address, `STRIPE_SK`, a made-up name). | Almost none. |
| Every variable | Everything planted. | High. The user name, the language setting, the editor and the terminal type become forbidden words: a note with "Said by: dana" is dropped on a machine whose user is dana, and any note naming the editor or shell is dropped. |
| **Every variable except known system names, eight characters or more, not an existing path (chosen)** | A planted variable under any name not on the system list. | Low: on this machine 7 variables remain beyond the system list, 2 of them not paths. A wrongly dropped note needs the whole value of one of those to appear in it. The remaining risk is a short planted value under a neutral name, which only the shape patterns can catch. |

The unit suite measures the real cost: every example note in the tests must survive the filter under this machine's environment and under a Linux container's.

### 5b. A password the person types that is in no file

The exact-value list cannot know it and it has no token shape. Your default (no verbatim quote from a turn that mentions a credential; tell the agent and the extractor never to write a value) is in the design, and it is not enough by itself: the agent can still put the value into the rule text ("the staging password is …"), where no quote rule applies and an instruction to a model holds most of the time, not three times in three. So one deterministic step is added.

1. **Credential turns are marked.** UserPromptSubmit checks the prompt for credential words (password, passphrase, passcode, pwd, token, secret, key, credential, login, PIN, and their common short forms). If one is there, the turn is a credential turn.
2. **Candidate values are fingerprinted, not stored.** In a credential turn, the hook picks candidate values from the prompt: the few words that follow a credential word and a linking word ("is", ":", "=", "use … as"), anything in quotes or backticks, and any word containing a digit or a symbol or mixed case inside it. For each it keeps only a salted hash in session state, with a salt made new for each session. The value itself is not written anywhere.
3. **The write function checks every write against the fingerprints** for the rest of the session: each word and each run of two or three joined words in the outgoing text is hashed the same way; a match drops the item, and the agent is told to restate it without the value. This catches the value in the rule text, the reason, a trigger word, anywhere.
4. **No verbatim quote** is kept from a credential turn (your default), and the capture instruction and the extractor prompt both say: record where a credential lives (the variable name, the file), never its value.
5. **Fingerprints end with the session**: state is pruned at session start, and at stop when the session is over.

Costs, stated plainly: a salted hash of a short password could be guessed by someone who has the state file, the salt and patience, so it is weaker than storing nothing; it lives in the plugin data folder, never in the project. A planted-value search finds nothing. An ordinary word after "password is" (for example "the password is rotated weekly") is fingerprinted too, so a note in that session containing "rotated" would be dropped; the linking-word rule keeps this rare, and the unit suite counts it. A password given in one session and repeated by the model in a later one from its own transcript is out of reach of this step; nothing of ours carries it there. Scenario S.10 tests this case.

What this does not cover, stated plainly: a secret split across two lines, an encoded form we do not test, and a short value that looks like configuration. Point 1 is the real defence for those: the less raw text is stored, the less there is to miss.

## 6. Keeping instructions clean

- **Route by lifetime and scope.** A lasting rule for every session: one line in `CLAUDE.md`. A lasting rule for a folder or file type: `.claude/rules/<topic>.md` with `paths:`. Anything temporary, conditional or learned from a failure: memory only, delivered by a hook after its condition is re-checked. Decisions (a choice and its reason, not an instruction): memory only.
- **One home per instruction.** A rule delivered from an instruction file is not also injected by a hook; the hook only applies its guard. This also avoids a known duplicate-delivery problem (research G).
- **A line in an instruction file is an instruction and its reason.** No names, dates or sources: those are in the note. This follows Proxify's own rule for instruction text.
- **Replacing a stale line.** A new item with the same topic closes the old note and rewrites its recorded line in place. For a hand-written line the agent names what is replaced (`Replaces:` with the line's text); code replaces it only on an exact match and records the old text in the note. If the match is not exact, code leaves the file alone and tells the agent which line to fix.
- **Removing duplicates.** `nsit note` compares the new rule with existing items in the same scope by topic and by word overlap, and refuses until the call says "replaces" or "separate". The extractor is shown topic names, never two full records to reconcile; supersession is decided in code at write time.
- **Keeping files short.** After any change a lint checks: lines added by the plugin against lines removed, total length against 200 lines with a soft limit of 100, dead paths, and near-duplicate lines. It reports only when something is wrong.
- **`AGENTS.md` projects.** If the project has `AGENTS.md` and no `CLAUDE.md`, the plugin does not create a `CLAUDE.md` (that would silently stop `AGENTS.md` being read); global rules stay in memory and the digest.

## 7. From reminder to block, and back

| Step | When | What happens |
|---|---|---|
| 0. Written | The rule exists as text | Nothing else. |
| 1. Reminder | The first time the rule matters in a session | If the prompt names the rule's folder, file or task: the rule is added as context with the prompt, and nothing is refused. Otherwise, at the first matching call: the call is refused once, with the rule, the reason and its origin; a retry passes. (Spike: refusal 12 of 12, context at the call 10 of 12 with both misses on a prohibition. Refusing a convention's first write is provisional until the interactive check.) Reads are never refused. |
| 2. Break counted | A matching action goes through in the same turn as the reminder, or the person says the rule was broken | A line is added to `Breaks:`. |
| 3. Block | Two breaks, in any sessions | Every matching call is denied. The reason gives the rule, why, who said it and when, what to do instead, and how to lift it. `Status:` becomes "enforced". |

- **Guards cover the side doors.** A path guard also checks Bash commands that name the path (redirects, `sed -i`, `rm`, `mv`); a command guard is matched on parsed words, including the short forms of a flag and commands inside `sh -c`. This is where a tool-specific deny gets routed around (research G).
- **Only what has a guard can be blocked.** A rule with no observable pattern stays at step 1; the note says so. One study found 19 of 31 real rules could not be turned into a check.
- **Lifting a block.** It lifts by itself when the end condition is met or an anchor goes missing. The person lifts it by saying so: an end or loosen request for an enforced rule is honoured only in a turn whose own prompt asks for it, and `/never-say-it-twice:allow <topic>` lets one action through. The model cannot lift its own block. Every lift is written on the note with the date and reason.
- **A retry after the person has answered is not a break.** A retry in a later turn is presumed allowed by what the person said in between.

**From "you did it again" to a guard (prose rules in `CLAUDE.md`).** A prohibition written as prose, naming no command or path, cannot be imported as a guard at session start. It gets one when the person complains:

1. UserPromptSubmit sees complaint wording (again, keeps, told you, stop doing, I said) and flags the turn. It adds one instruction as context: "The person says a rule was broken. If it is written in `CLAUDE.md` or the memory, record the break: name the rule's line, the action of yours that broke it, and the narrowest command or path pattern that would have matched that action."
2. The agent runs `nsit note` with the kind "break", the rule's line quoted from `CLAUDE.md`, and a guard. It knows what it just did; the hook does not, which is why this step needs the agent. The extractor is the backstop when it records nothing.
3. Code checks that the quoted line really is in `CLAUDE.md` (exact match after trimming), creates a note for the existing rule with `Source: CLAUDE.md, line N, written by hand`, and leaves the line in `CLAUDE.md` untouched: one home per instruction.
4. Code checks the guard against the closed grammar and refuses one that is too wide (a program with no subcommand or flag, a glob that matches the whole project). A refused guard leaves the rule recorded as "cannot be enforced yet", as in 6.8.
5. The break is counted. A break the person had to point out counts as one; when their words say it is a repeat ("again", "keeps", "second time"), the rule goes straight to enforced. The README's wording is "keeps getting broken", and the person saying so is the strongest evidence of that there can be.
6. The next matching call, in this or any later session, is denied with the rule's own line, the person's complaint as the origin, and how to lift it.

Scenario 6.9 tests the whole path. The honest limit: a break that is not an action a hook can see (a reply's tone, a design choice) gets a note and a session-start reminder, never a block.

The threshold of two follows Proxify's "on the second miss, move to the next stronger mechanism". It is one constant.

## 8. What is deterministic, and where a model is worth it

| Deterministic, always | Why |
|---|---|
| Every file write, the secrets filter, the re-scan | A zero is not recoverable. |
| End-condition and anchor checks | Facts about the repository. |
| Scope matching and what is injected | "Leave it out everywhere else" must hold three times in three. |
| Counting breaks and deciding to block | A wrong block stalls the work. |
| Replacement by topic | Models rarely mark an old entry stale even when shown the new one (research E). |

| A model call | Worth it because | Risk and its limit |
|---|---|---|
| The main agent wording an item (rule, reason, scope, end condition, guard) | It has the whole conversation and costs nothing extra | It may not record at all. The extractor covers that. |
| The small-model extractor at Stop | Fixed cue lists reached only 56–78% recall on unseen wording in one competitor's measurement, and scenarios are unseen | About 3.5 seconds and a small charge on the organizers' account per flagged turn; may invent a reason or speaker. Its output goes through the same validation; "who" is restricted to what appears in the prompt; it runs at most once per turn; it has a switch. |

No model is called on any tool hook.

**The extractor cannot start itself.** The nested call is made with hooks disabled, no setting sources, no tools and no session file (tested, research A). That was only ever tested with `--plugin-dir`, which a nested call does not inherit. A plugin installed from a marketplace may load in the nested call too, so two more guards hold even if that flag set stops working: the child gets an environment variable and the launcher exits on its first line when it sees it; and the nested call runs in a temporary folder holding a marker file, and a Stop hook that finds the marker in its working folder does nothing. (The hook input's "stop hook active" field is no guard here: a nested call is a new session and reports it as false.) Both guards were tested in the spike with the plugin loaded into the nested call on purpose (`docs/spike-results.md` section 3). Scenario R.11 repeats it on a real marketplace install.

## 9. Extensions

In build order, each only after the six jobs pass the test plan:

1. **A command that keeps failing becomes an instruction.** A failure signature seen in two sessions with a known working alternative is promoted to a lesson without anyone typing it. Small: it reuses job 4.
2. **Retire instructions that never matter.** Count deliveries and matches per item in session state; after a set number of idle sessions, mark the item "needs review" and offer retirement at session start. Blocks are exempt. Small.
3. **Back an instruction with a check.** `nsit verify` tests every guard's forbidden text and paths against the working tree and exits non-zero, for use in a pre-commit hook or CI. Medium.
4. **Replay with and without.** `nsit replay <topic> "<task>"` runs the task in two throwaway worktrees several times each and reports whether the outcome changes. Large and costly; manual only; built last or not at all.

5. **Sharing with a teammate.** Named by an organizer as "a nice extension and worth showing in your video and solution". Mostly a property of the design, plus a small amount of code; section 14. It is built first among the extensions because it costs least and was asked for.

Build order after this revision: 5 (teammate sharing), 1, 2, 3, then 4.

Left out: vector or graph search, an MCP server, a background worker, a session-end summarizer, generated repository overviews, memory shared across projects, and blocking reads of env files. Reasons are in `docs/ideas.md`.

## 10. Open design choices

Status on Sat 5 Dec, 13:40 CET:

1. Engine language: **settled, Python**, standard library, 3.9 or later. No Perl fallback unless the organizers say Python will not be there.
2. Whether the extractor ships switched on: **decided by the spike (`docs/spike-results.md`): the agent path is the default; the extractor is a gated fallback.** Both paths captured 12 of 12 on both models, so the extractor is not needed in a normal session. It runs at Stop only when the note command was refused or unavailable in the session, or when a flagged turn ended with nothing recorded. The per-prompt nudge is dropped.
3. First-reminder style: **decided by the spike.** Context with the prompt when the prompt names the rule's scope; otherwise the first matching call is refused once. For prohibitions that is firm (context at the tool call let the small model edit a frozen file in 2 of 3 tries). For conventions it is provisional until your interactive check.
4. Who edits `CLAUDE.md`: **settled, code does**, and says so (section 12).
5. Store folder: **settled, `.claude/memory/`**. Plugin name: yours, before the spine.
6. New, yours: whether `Said by:` falls back to git's `user.name` (section 14; my recommendation is yes).

## 11. What makes this entry different, honestly

No single mechanism here is new. Typed end conditions, anchors, scoped injection, a break counter and an env-value filter all appear in several of the 18 competing entries read on 5 Dec, and three of those entries are larger and more tested than this one will be. What is different is narrower:

- **It works with no model permissions.** Every file is written by a hook or the CLI. Three of the strongest entries tell Claude to edit `CLAUDE.md`, which is refused in a default headless session, and any entry that has Claude write under `.claude/` fails even with edits accepted. If the final round runs with generous permissions, this advantage disappears.
- **The kept text is written for the reader.** Notes are sentences with the reason, origin and scope each on a labelled line, in a folder a Proxify-style reader recognises, with labels and ids tested against their secret pattern. Most entries keep JSON or a folder name that pattern does not match. This rests on an inference that the hackathon reader resembles Proxify's public one.
- **Capture does not depend on a cue list alone.** The extractor backstop is used by one other entry.
- **Lessons retire themselves**, and a failing command that is written in `CLAUDE.md` gets that line replaced.
- **Our own three-try, multi-session runner** measures each job with and without the plugin before hand-in.

What is not better: shell-command parsing (one entry uses a real parser), the size of the secrets test suite, dependency-version anchors, and the number of extensions.

## 12. What a person in an interactive session sees

The first version of this design assumed a headless run. The organizers judge it "as a shareable, standard Claude plugin", so every choice made for the headless case is listed here with what it does to a person at a terminal. Hooks keep doing the writes: that worked in every permission mode tested. How each message actually looks on screen is **not tested** (research had no terminal); your 20-minute check covers the rows marked "check".

| Choice made for headless | What would surprise or annoy a person | Keep? | How the person sees what happened |
|---|---|---|---|
| Code edits `CLAUDE.md` with no approval prompt | A tracked file they own changes without a diff to approve. | Keep (settled). | The hook's `systemMessage`, which Claude Code shows to the person: "memory: added 1 line to CLAUDE.md (use pnpm …); note: .claude/memory/rules/pnpm.md". The agent is also told and asked to mention it in one sentence. `git diff` shows it; `/…:memory undo` reverts the last change. Only one line per lasting global rule ever goes there. Check. |
| Code replaces a hand-written `CLAUDE.md` line | Their own words are rewritten. | Keep, narrowed: only on an exact match of a line the person's new statement contradicts; otherwise the agent proposes the edit through the normal prompt. | Same message, with the old line quoted; the old text is on the note's `Replaces:` line. |
| New files appear under `.claude/memory/` and `.claude/rules/` | Untracked files in `git status` that they did not ask for. | Keep. | The first time the plugin writes anything in a project, one message says what the folder is, that it is meant to be committed, and how to turn the plugin off. Never again after that. |
| The `nsit note` command is approved by the hook | A Bash command runs without the permission prompt they expect. | Keep. It is one exact command shape, with no chaining, and a project `ask` or `deny` rule still wins (tested). | It is visible in the transcript as a normal Bash call with a readable description. The README says so in the "what it does without asking" list. |
| A prohibition's first reminder is a one-time refusal | A tool call fails with what looks like an error, for something they may have just asked for. | Spike decides. If kept: prohibitions only, once per rule per session, and never when the turn's own prompt asks for that action. | The refusal text starts with the plugin's name and reads as a reminder, not an error: the rule, why, who said it, and "retry if this is still what you want". Check. |
| A known-failing command is refused once (job 4) | Same as above. | Same decision as the row above. | Same wording, with the command that worked last time. |
| The hard block, lifted only by the person's words | They are stopped by a rule they have forgotten. | Keep: this is job 6. | The deny text gives the rule, why, who and when, the breaks, and both ways out: say so in a prompt, or `/…:allow <topic>`. |
| The model may not write into `.claude/memory/` | "Edit that note" is refused when they ask Claude to. | Keep for the model (it is the secrets door). The person may edit any note by hand at any time; notes are parsed afresh at each use. | The refusal tells the agent to use `nsit note` to change the item, so the request still succeeds by the other route. |
| The extractor runs at Stop | A pause of about 3.5 seconds after some replies, and a model call they did not ask for. | Spike decides. If on: only on flagged turns where the agent recorded nothing; a setting turns it off. | When it keeps something, one `systemMessage` line says what and where. The README states the call, the model and the cost. Check the pause. |
| Nothing is ever asked (no question tool in headless) | In a terminal a question would sometimes be better: an end condition code cannot read, or a duplicate. | Keep hooks question-free, and let the agent ask in plain text when a person is there: the hook's message says "ask the person" for these cases. | An ordinary question from Claude. |
| The session-start digest is invisible context | They cannot tell what Claude was told, or why it acts on something. | Keep. | `/…:memory` shows the digest and the index; every item names its note file, so Claude can say where a rule came from. |
| An item that fails the secrets filter is dropped | Something they said was not kept. | Keep: a zero is not recoverable. | The agent is told (without the value) and says it was not kept and why. |
| `CLAUDE.md` is read once at session start | A line the plugin adds mid-session does not reach the model until the next session. | Keep. | The same text is delivered once as context in the session that wrote it. |
| Session state is in the plugin data folder under the home folder | A file outside the project. | Keep. Ids, counts and salted fingerprints only; pruned at each session start. | Listed in the README under "what it writes and where". |
| The speaker defaults to "the person in the session" | Notes that do not name them. | Changed: section 14. | |

Two rules follow from this table and apply everywhere: **every write the plugin makes outside `.claude/memory/` is announced in the session that makes it**, and **nothing is announced when nothing changed**.

## 13. An empty project

A folder with no `CLAUDE.md`, no `.claude/`, no git and no `package.json`. The rule is that the plugin creates nothing until there is something to keep.

| Moment | What the plugin creates | Notes |
|---|---|---|
| Session start, nothing kept yet | Nothing. No folder, no file, no context added. | A new project must not get a memory folder just for being opened. |
| First decision | `.claude/memory/MEMORY.md` and `.claude/memory/decisions/<topic>.md`. | `Said by:` falls back to the person's own words or "the person in the session": there is no git to ask. `Source:` holds the session id and date. |
| First lasting global rule | The note under `.claude/memory/rules/`, and a new `CLAUDE.md` holding a one-line heading and the rule's line, announced as in section 12. | If an `AGENTS.md` exists, no `CLAUDE.md` is created (section 6). |
| First folder rule | The note, and `.claude/rules/<topic>.md` with `paths:`. | The folder named need not exist yet; the anchor check treats "does not exist yet" at creation as normal and starts watching once it appears. |
| First block | No new file: the note's `Status:` and `Breaks:` lines change. | The break count is on the note, so it holds without git and without the data folder. |
| A condition that needs git ("until the branch is merged") | Nothing extra. | With no repository the condition is recorded in the person's words and ends only when the person says so; date and path conditions work as usual. If git appears later, the condition is re-read and becomes checkable. |
| Session state | A small file in the plugin data folder, keyed by the project path. | Not in the project. |

Nothing else is created: no `.gitignore` entry, no settings file, no log. Scenarios E.1 to E.4 test this.

## 14. Sharing with a teammate, and who "said" it

**Is everything a teammate needs in files that can be committed? Yes, by design, with two conditions.**

| What | Where | Travels by commit |
|---|---|---|
| Every decision, rule and lesson, with reason, origin, scope, end condition, guard, break history and status | `.claude/memory/` notes | yes |
| The index | `.claude/memory/MEMORY.md` | yes (and it is rebuilt from the notes) |
| Lasting rules | `CLAUDE.md`, `.claude/rules/*.md` | yes; these reach a teammate with no plugin at all, as the organizer said |
| Which items were shown this session, failure signatures seen once, credential fingerprints, the first-write notice flag | Plugin data folder | no, and it should not: it is per session or per machine, and nothing in it is needed to rebuild the memory |

The two conditions, and the code they need:

1. **The project must not ignore the folder.** If `.claude/` or `.claude/memory/` is matched by the project's git ignore rules, notes do not travel. The plugin checks once (`git check-ignore`) at its first write and says so in that message; it does not edit `.gitignore`.
2. **Two people changing the memory must not corrupt it.** One file per item keeps conflicts rare. The index is the file most likely to conflict in a merge, so it is rebuilt from the notes at session start whenever it disagrees with them or contains conflict markers. A note that itself contains conflict markers is marked "needs review" and never enforced until fixed. Break lines from two people are both kept: a `Breaks:` entry is one line per break, which merges cleanly.

What a teammate with the plugin gets on `git pull`: at their next session start the new notes are scanned with their machine's secrets filter, end conditions are re-checked against their checkout, and the digest marks items as new since their last session with who recorded them. A block earned on one machine holds on the other, because the count is on the note. What a teammate without the plugin gets: `CLAUDE.md` and the rules files, and readable notes.

Per the organizers this is not scored ("You won't be scored on a teammate's agent picking things up"), so it is an extension: scenario T.1, one README paragraph and about 20 seconds of the video.

**Using git's `user.name` for `Said by:` when it is set.**

| For | Against |
|---|---|
| A real name with no model judgment: the same three times in three. | It names who was typing, which is not always who decided. "Maria and I agreed" typed by Dana must not become "Said by: Dana". |
| With several people's notes in one folder, "the person in the session" stops meaning anything. | On a fresh instance it is often unset, or a machine default such as a CI or root name, and "Said by: root" reads worse to a grader than an honest "the person in the session". |
| It is already public in the project's commits, so writing it to a committed file reveals nothing new. | It is still a person's name written to a file without asking; a handle or a work alias may be what is set. |
| It costs one `git config` read in the hook. | It does not exist in a project without git, so the fallback is still needed. |

**Recommendation: use it, as a fallback and as a second line, never as the first source.** `Said by:` is the people named in the prompt; if the prompt names nobody, git's `user.name`; if that is unset or looks like a machine default (root, runner, a CI name, the same as the login name with no space), "the person in the session". `Recorded by:` carries `user.name` when it differs. Only `user.name` is read; `user.email` never is. The README says the name is written to the notes and how to turn that off.
