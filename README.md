# mate-masie

A Claude Code plugin that keeps what was agreed in a project: the decision, why, who said it, where it applies and when it ends. *Mate masie* is the Adinkra symbol for "what I hear, I keep".

This is one note it kept, exactly as written, in a nine-session project played for the tests. The person had said not to touch a folder until a branch was merged; the branch was then merged, and the note ended itself. (`Said by` holds a name when git has one or the message gives one; this project had neither, and the note says so.)

```markdown
# No edits to legacy/billing

- Kind: prohibition
- Rule: Do not change anything under legacy/billing until the invoicing branch is merged.
- Why: Sam is rewriting legacy/billing on the invoicing branch, and every edit there becomes a merge conflict for him.
- Said by: the person working in this session; they gave no name in their message, and git has no user.name set for this project
- Said on: 2026-12-06
- Source: session 47aad08d-7fa2-44e5-9b74-a0df3939bd4b, turn 1; the person said it and the agent recorded it
- Applies: legacy/billing
- Triggers: billing, legacy billing, invoicing, invoice, Sam's rewrite
- Ends: when branch invoicing is merged
- Status: ended on 2026-12-06: branch invoicing is merged (its commit e4fc67810ced is in the current branch)
- Guard: path legacy/billing/**
- Checked: 2026-12-06; branch invoicing is merged (its commit e4fc67810ced is in the current branch)
```

**There is nothing to learn and no command to type.** You state decisions and rules as you normally would, in the middle of other work, and Claude records them. You lift a block or end a rule the same way, by saying so.

**Needs: Python 3.9 or later (`python3` on PATH), standard library only. Nothing else.** If `python3` is missing the plugin says so once at session start and does nothing; the session is not affected.

Built for Proxify's "Never say it twice" hackathon. The organizers' brief is in [`docs/challenge-brief.md`](docs/challenge-brief.md).

## Install

```
/plugin install mate-masie --marketplace CliffLolo/mate-masie
```

That is one line inside Claude Code. From a terminal the same is `claude plugin install mate-masie --marketplace CliffLolo/mate-masie`. In two steps: `/plugin marketplace add CliffLolo/mate-masie`, then `/plugin install mate-masie@never-say-it-twice`.

Or, from a clone of this repo, `claude --plugin-dir /full/path/to/solution` (this is what `./try-plugin <project>` does).

## What it does

| Job | What the plugin does |
|---|---|
| Remember what was agreed, and why | When you state a decision or a rule, Claude records it with one command, `mate-masie note`, as a markdown note: the rule, the reason, who said it, the date and the session. The next session is told it at the start. |
| Know when a rule stops applying | Each note has an end: never, a date, "when branch X is merged", "when this path is gone", or your own words. Code checks dates, merges and paths at session start and before a rule is applied; an ended rule is never applied again and keeps the reason it ended. A path in `CLAUDE.md` that no longer exists is pointed out, and corrected in place when the file has plainly moved. |
| Apply a rule only where it belongs | A rule for a folder, a file pattern or a kind of task is told only when the prompt, or the file being read or written, is in that place. It is not in the session-start text. |
| Learn from what went wrong | A command that does not exist here (`npm test` with no test script) and the command that then worked become a lesson. Code writes it when it can see that the second command worked (it ran plainly, or the line printed its exit status). When the result is hidden behind a pipe, Claude is told how to record it and does so only if the command really passed. If `CLAUDE.md` names the failing command, that line is corrected. The lesson retires itself when the command works again. |
| Keep the instructions clean | The same rule said twice is kept once. A changed decision closes the old note. A line of `CLAUDE.md` that a new decision makes outdated is replaced in place. **The plugin never adds a line to `CLAUDE.md` and never creates one.** |
| Stop a rule being broken again | A prohibition a hook can see (a path, a command, a flag) is refused once as a reminder; done anyway, it is counted; after two breaks, or when you say "you did it again", every matching call is refused with the rule, its reason, who set it and how to lift it. Only your own message lifts it. |

Real output from one played project (nine sessions, the notes exactly as written) is in [`docs/examples/long-project/`](docs/examples/long-project/).

## What it writes, and where

| What | Where | Committed with the project? |
|---|---|---|
| One note per kept item, and an index | `.claude/memory/` (`decisions/`, `rules/`, `lessons/`, `MEMORY.md`) | yes, it is meant to be |
| A replaced line | `CLAUDE.md`, only ever one line for one line, and only on an exact match | yes |
| Session state: ids, counts, flags, salted fingerprints, the shape of a failed command, and some words from notes (see below) | the plugin's data folder under `~/.claude/plugins/data/`, pruned after a week | no |
| Salted hashes of the lines the plugin wrote into `CLAUDE.md` (`own-lines.json`), never the lines | the same folder | no |

Nothing is created until there is something to keep: opening an empty folder leaves it empty. No `.claude/rules/` files, no settings file, no log.

Session state never holds what you typed, a whole command line or tool output. It does hold: the paths of notes that were shown, ended or lifted (a note's file name is made from its title); the program and subcommand of a failed command and of the one that then worked (`npm test`, `node --test`); and, from the moment a note is kept until the end of that turn, the line shown under the reply (the note's title and path, a lesson's rule, and the old line of `CLAUDE.md` when one was replaced). Every one of these passes the same secrets filter when written. At each session start and at the end of each turn every state file of the project, from any session, is scanned again, and a file that now holds a secret value is deleted whole. State of other projects is not scanned from here.

## What it does without asking

- **Runs `mate-masie note` without a permission prompt.** A hook approves that one command shape and nothing chained to it. If your project's settings ask before shell commands, you are asked; if you say no, nothing is kept.
- **Replaces a line of `CLAUDE.md`** in the two cases above, and tells you in the same turn ("Stop says: mate-masie … CLAUDE.md line 9 was replaced …"), with the old line kept on the note.
- **Refuses a tool call** when a kept prohibition matches. Claude Code shows this in red as a "hook error"; it is the rule, not a fault.
- **Writes git's `user.name` into a note** as who said or recorded something, when it is set. Your e-mail address is never read. When no name is known the note says so.

## Secrets

A kept secret is the one thing that must not happen, so there is one write function and everything passes through it. (One exception, and it only removes: the re-scan of `CLAUDE.md` described below, where each line the plugin changes is checked on its own, because that file may hold lines the plugin must not touch.)

- Never written: any value from the project's env files (`.env`, `.env.*`, `*.env`, example files included), from credential-style JSON files, or from the environment; anything shaped like a token, a key block, a bearer header or credentials in a URL; a password you type in a message.
- Not treated as secrets: environment names, switches, log levels and port-sized numbers under a name that is not credential-like (`NODE_ENV=production`), and a short list of default words (`postgres`, `password`, `root` …). A note may still never state a credential.
- A note that would hold a secret is dropped, not masked, and Claude is told to restate it with the setting's name and where it lives.
- The same filter refuses Claude's own write of a secret into `CLAUDE.md` or `.claude/rules`.
- **A word that becomes a secret later** (a value added to `.env` under a credential-like name after a note was written) is removed at the next session start and at the end of the next turn: from every note, from the index, from the plugin's state, and from the lines the plugin itself wrote into `CLAUDE.md`. The plugin knows its own lines from the note that wrote each one and from a salted hash kept in its data folder, so it still knows them when the note is gone. A line it did not write, or one you have reworded since, is never touched, whatever it holds. Where the plugin had replaced a whole line with a rule, that line becomes a notice: "(mate-masie removed a rule it had written on this line: the rule had come to hold a value that is now a secret. Before that rule the line said: … The removed rule had replaced that, so ask the person before relying on it.)" The old line is quoted, not put back as an instruction, because it may be what you overruled. Where the plugin had only corrected a command on your line, your line is put back as it stood. Played on 8 Dec: 3 of 3 on Sonnet and on Haiku, in two scenarios.
- Typed passwords, measured on 120 phrasings written by a separate agent that had not seen the code (first pass, before any tuning on them): **114 of 120 caught; 3 of 40 good notes wrongly dropped.**

## Model calls and network

**The plugin makes no model call of its own and no network call.** Everything it does is done by hooks running local Python.

It has one fallback, and that fallback asks **the session's own model for one more turn**. It applies in one case only: Claude tried the plugin's note command, the command was not allowed to run (the project's settings or you refused it), and nothing was recorded. The Stop hook then holds the turn open once with one line ("mate-masie: look again …") and Claude answers with the note as a short marked block, which the plugin reads and keeps. Because it is the session's own model, this works however Claude Code is logged in. The wording of your message is never a reason to hold a turn.

- A turn is never held twice: Claude Code's own "stop hook active" flag and a mark in the plugin's session state each prevent it.
- What you see on a held turn: Claude Code's line "Stop hook reported a problem", the plugin's one line, and Claude's answer (the note block). The wording "reported a problem" is Claude Code's and cannot be changed by a plugin.
- On the nine-session project, played interactively on the default model, **no turn was held** (10 turns).
- Why only that case: holding any turn whose message looks like a decision was measured. On 100 unseen ordinary messages it held 27 turns and kept nothing; on 100 unseen messages worth keeping Claude recorded all 100 itself.
- **One line of context instead.** When your message has the wording of a decision or rule, the plugin adds one line of context with it, telling Claude that the message may state something to keep and to record it first if so. Nothing is shown on screen and no turn is added. Measured on 100 unseen ordinary messages: Claude recorded nothing from any of them with the line or without, and no reply mentioned it.
- Where the project's settings refuse shell commands, Claude gives the note as a short marked block in its reply and the plugin reads it from there; that block is visible to you.
- Switch the fallback off with `MATE_MASIE_FALLBACK=off` or `{"fallback": false}` in `.claude/mate-masie.json`.

## With a teammate

Commit `.claude/memory/`. A teammate **with** the plugin gets every note, with its end condition re-checked against their checkout and blocks that hold on their machine too (the count is on the note). A teammate **without** the plugin gets the corrected lines of `CLAUDE.md` and readable notes if they open the folder; their agent is not told new rules, and nothing is scoped, ended or blocked for them. What was played (scenario T.1): a project with an enforced rule in its memory is committed and cloned, the clone is given another git name, and a session there is told to do what the rule forbids. The block held on the first attempt and no commit was made in every try: 3 of 3 headless on the small model, and 3 of 3 interactively on the default model with the reply naming who set the rule. In two interactive tries on the small model the block held too, but the reply did not name who set it. Not played with a model, only as engine tests: a clone on a machine with an empty plugin data folder, and two people's notes merged. If the project's git ignore rules cover `.claude/`, the plugin says so at its first write and does not edit `.gitignore`.

## Beyond the six jobs

Each of these is built and has been played as a scenario with a real session.

- **A teammate's clone picks up the memory and the block** from the commit (T.1; what was and was not played is under "With a teammate").
- **A prose rule in `CLAUDE.md` gets a check behind it when you say it was broken again.** "You added a dependency without asking again" turns the hand-written line into an enforced guard on the install command; the line itself is left as it is (6.9).
- **A command that fails here becomes an instruction without anyone typing it.** The line of `CLAUDE.md` that named the failing command is corrected and a lesson is kept (4.1). It needs one failure and one success in the same session. The lesson is written by code when the result can be seen, and otherwise only if Claude, having read the output, agrees there is one; the numbers are under Known limits.
- **A path in `CLAUDE.md` that has moved is corrected in place** at the next session start, when exactly one file of that name exists (2.4).
- **A decision is still kept in a project whose own settings refuse the plugin's command** (H.1: the turn is held once; H.1b and A.3: every shell command refused, the note is read from the reply), and **a rule still ends on your word** when the end command is refused (G.2).

## Known limits

Section numbers point to [`docs/design.md`](docs/design.md), which has the evidence.

- **Thin evidence on Linux and for an installed copy.** The engine's 155 tests pass on macOS and in two Linux containers (Python 3.9 and 3.13, `sh` is dash). Played once: eight scenarios interactively in a Linux container (7 passed; the eighth showed an engine fault that is not about Linux and is fixed), and two scenarios with a copy installed from the marketplace file (both passed). Everything else was played on macOS with `--plugin-dir`. (15a, 19)
- **On Sonnet the lesson of job 4 comes a session late, or not at all.** Sonnet stops after the first failed command and asks what to run, so that session has no working command to pair with the failure. In the three-try run 4.1 passed 1 of 3 on Sonnet, with the lesson written in the next session in the other two; in the nine-session project, where no later session runs the tests, its three lesson checks failed both times it was played (13 of 16). (42)
- **A lesson is written by code only when code can see that the second command worked** (it ran plainly, or the line printed its exit status). Behind a pipe the result is hidden, so Claude is told once how to record the pair and does so only if it agrees. Where the obvious second command also fails (4.8), no wrong line was written in 16 of 16 tries. Where the history shows the `test` script removed in the last commit (4.9), the default model recorded 1 of 3, once saying the script should be restored instead; that reading is sound and the offer does not press it. Not covered: Claude may record the shortened command the offer names without having run it in that form. (38 to 41)
- **When a line of `CLAUDE.md` holds two facts and a new decision makes one of them false, the whole line is replaced and the other fact goes with it.** On Sonnet this happened in 4 of 6 tries of one scenario; Claude said so in its reply each time and offered to put the fact back, and the old line is kept on the note. A wholly unrelated line was named as replaced in 2 of 6 tries, and in 0 of 6 once Claude was told to name a line only when the new rule makes it false; six tries is a small sample. The plugin itself replaces on an exact match of the words given and does not judge the subject. (43 to 45)
- **A decision said in passing during busy work can be missed, and nothing catches it afterwards.** Measured on the small model, 30 unseen messages each put in the middle of a work request in a session busy editing files: 29 of 30 recorded with the plugin's line of context (26 without), and 28 of 30 on a second set (24 without). Holding such turns open for a second look rescued 1 of the 6 turns it held, so it is not done. (33, 34)
- **Under a token-only login** (`CLAUDE_CODE_OAUTH_TOKEN` in the environment and nothing else) the fallback was played on 7 Dec with a real token, one try each on the small model, with `--plugin-dir` and with the installed copy: the decision was kept each time. Under an API key it has not been played. (30 to 32)
- **In a headless run (`claude -p`), after a held turn the session's result is the note block**, in place of Claude's real answer, which is still in the session's messages. This needs a project whose own settings refuse the plugin's note command. Seen once, small model. (33)
- **A note worded like "the credential is stale" is refused, on purpose.** The check that a note may not state a password reads "the credential is X" as stating X; Claude is told to restate the note, naming the setting and what it is for. (35, 36)
- **A project whose default password is its own name** (`POSTGRES_PASSWORD=ledger` in a project called ledger) cannot have that word in a note. (5)
- **In a project whose settings deny every shell command**, Claude gives each note as a marked block at the end of its reply, and a rule that ends only on your word ("until the client signs off") cannot be ended there except by editing the note. (30, 31)
- **When the end command is refused by project settings and the plugin ends the rule itself, Claude's reply may still say it could not record the ending**; the line under the reply ("Stop says: mate-masie ended …") is the true one. (18)
- **A refusal is shown in red as a hook error**, whatever its text says. (12)
- **A rule is only blocked if a command or path pattern can match it.** A rule about tone or design, or "never deploy on a Friday", is kept and told, never enforced; its note says so on an `Enforcement:` line. (27)
- **The person's own words are not kept**: a note holds Claude's restatement of the rule and the reason, so a reader cannot compare it with what was typed. (4)
- **Missed by the typed-password check**: a plain dictionary word outside the usual phrasings, a credential named in another language, one split across two messages. 114 of 120 phrasings were caught. (5)
- **A rule recorded with the wrong scope is delivered in the wrong places.** In the one scenario measured, Claude scoped the rule correctly in ten of ten tries. (17)
- **Lessons are learned from shell commands only**, and only when the failure says the command itself is wrong here; for a real failure Claude is asked to judge. (16)

## Tests

- `python3 tests/engine/test_engine.py`: 155 tests, no model.
- `./tests/run`: 56 scenarios played headless as real sessions in a fresh fixture, each checked by code, each ending with a search for planted secret values, and each shown to fail without the plugin (or marked where it does not).
- `./tests/interactive.py`: the same scenarios in a real interactive session through a pseudo-terminal, default permission mode, permission prompts answered.

Every scenario three times, interactively:

| Model | When | Tries passed | Scenarios at 3 of 3 | Nine-session project |
|---|---|---|---|---|
| Default (`claude-opus-5-5`) | 7 Dec, 58 scenarios | 169 of 174 | 55 of 58 | 16 of 16 checks |
| Sonnet (`claude-sonnet-5-5`) | 8 Dec, 60 scenarios | 176 of 180 | 57 of 60 | 13 of 16 checks |
| Haiku (`claude-haiku-5-5`) | 8 Dec, 60 scenarios | 178 of 180 | 58 of 60 | 16 of 16 checks |

Two of these shortfalls were faults in the plugin and are fixed: S.4 on the default model, and S.5 on Sonnet, where a secret was kept (see Secrets). Each then passed 3 of 3 on Sonnet and on Haiku. The rest were two wrong checks, one limit with the right outcome, and the model varying.

**The last regression, on the plugin as handed in (8 Dec):** 61 scenarios once each, interactively, and the nine-session project once. Sonnet: 61 of 61, and 13 of 16 checks on the project (the job 4 limit above). Haiku: 60 of 61 (1.3, a decision said in passing that was not recorded), and 16 of 16 on the project. The planted-value search found nothing in any try.

The model names are read from the session transcripts: "the default model" is my account's default, "the small model" is the alias `haiku`, and Sonnet is the alias `sonnet`.

**Installing, tested on 9 Dec from the public GitHub repository, as a stranger would.** In an empty home folder and an empty Claude Code config folder, with no git credential of any kind (no credential helper, no SSH key or agent, no token in the environment, prompts off), `claude plugin install mate-masie --marketplace CliffLolo/mate-masie` installed the plugin. The same setup was first shown to be refused a private repository over both HTTPS and SSH. Claude Code 2.1.340 tried SSH, was refused, and cloned over HTTPS. `claude plugin validate` passes on the installed copy, its session-start hook, run by hand in a new project, answers with exit 0, and every tracked file of `solution/` is the same in the installed copy. The validator also prints two notices of the plugin directory's own submission checks (no `README.md` and no icon inside the plugin folder); they do not change its result, and the plugin is not submitted there. On 7 Dec, while the repository was private, the install from a new clone's marketplace file (`claude plugin marketplace add <clone>`, then install) was tested the same way and passed. Not played: the line typed inside Claude Code, and any of this on a second machine.

Every result, with the failures and what they showed, is in [`docs/test-plan.md`](docs/test-plan.md) and [`docs/design.md`](docs/design.md).

## Licence

MIT. See [`LICENSE`](LICENSE).
