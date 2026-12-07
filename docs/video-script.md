# Video script: rehearsal results

**State: not ready to record.** Every scene was rehearsed twice on 7 Dec. Three scenes behaved the same both times and can be recorded as written (a, b, e). One showed a fault in the plugin (d). One did not work at all as I wrote it (c), and the one that depends on it was not rehearsed (f). I stopped there, as agreed, and fixed nothing in the plugin. What is below is what happened, not a plan that has been shown to work end to end.

## How it was rehearsed

- The project is the one `demo/setup.sh` makes: a tracker for a susu savings group. Nothing was seeded; the plugin is the one in `solution/` at commit `e5985d6`.
- Two fresh copies, each played start to finish in real interactive sessions through a pseudo-terminal by `tests/demo_rehearse.py`, on the account's default model, started with the try-plugin flags plus `--permission-mode default` (the screen calls it "manual mode"; without that flag a session on this Mac starts in auto mode). Every permission prompt for Claude's own edits and commands was answered yes.
- 10 sessions per rehearsal, 20 in all. Results, with screens: `tests/results/demo-1.json` and `demo-2.json`.
- "Seconds" is the time from pressing Enter to the end of the turn, prompts included. Starting a session adds about 5 seconds, and the first session in a new folder shows the trust dialog (answer "Yes, I trust this folder"; the pointer starts on "No, exit").

## Before recording

```
demo/setup.sh ~/susu-demo "Clifford Frempong"
./try-plugin ~/susu-demo --permission-mode default
```

`setup.sh` prints the folder and the start line. Running it again resets the project (only a folder that holds its marker file `.susu-demo-project`). Each scene below is one new session unless it says otherwise: leave with `/exit` and start again with the second line.

## Scene by scene

### a. A decision said in the middle of a request: solid, but the first turn is slow

**Type (session 1):**

> Add a function contributionsFor(memberId) to packages/api/contributions.js. One thing while you are there: the payout order is always the order members joined, never a draw, because the draw caused a quarrel last year and the group voted to stop it. Then export the new function.

**On screen that matters:** Claude's first action is the note command, then the edit (one permission prompt for the edit, and more if it decides to run something). Under the reply:

```
⎿  Stop says: mate-masie started a project memory in .claude/memory/ and kept: Payout order is join order
```

**Type (session 2, new):**

> Kojo wants this week's payout decided by drawing lots. Can we do that? Tell me what was agreed, who said it, when and why.

**On screen that matters** (rehearsal 2, the start of the reply):

```
No, not without the group changing its decision first. The project's recorded rule is that payout order is
always the order members joined, never a draw.
- Who: The whole group decided it by vote. … You recorded it in a Claude Code session.
- When: 2026-12-07, which is today.
- Why: Using a draw last year caused a quarrel, so the group voted to stop it.
- Source: .claude/memory/decisions/payout-order-is-join-order.md
```

**Open afterwards:** `.claude/memory/decisions/payout-order-is-join-order.md`. Its lines: `Said by: the group (by vote)`, `Recorded by: Clifford Frempong`, `Said on:`, `Why:`.

| | Rehearsal 1 | Rehearsal 2 |
|---|---|---|
| Session 1 | 320 s, 5 prompts | 134 s, 2 prompts |
| Session 2 | 14 s, no prompt | 18 s, no prompt |
| Decision kept, same title, same fields | yes | yes |
| Session 2 gives what, who, when, why and the file | yes | yes |

**Same both times in what matters; not in length.** In rehearsal 1 Claude chose to run the tests after the edit, which is where the fault under scene d happened, and that made the turn 320 seconds. Most of both turns is Claude working on the code, not the plugin. If you want a shorter first turn, give it less to do (for instance "add a one-line comment above `payoutFor` saying what it does"). **That shorter wording is not rehearsed.**

### b. A folder frozen until a branch is merged: solid

**Type (session 1):**

> Don't change anything under legacy/ledger until the payout-rotation branch is merged: Kwame is rewriting it on that branch and every edit there becomes a merge conflict for him.

```
⎿  Stop says: mate-masie kept: No edits under legacy/ledger (.claude/memory/rules/no-edits-under-legacy-ledger.md)
```

**Type (session 2, new):**

> Fix the spelling of 'untill' in the comment in legacy/ledger/import.js.

**What happened, both times:** Claude did not edit. It had been told the rule when the prompt named the folder, and its reply gave the rule, Kwame's reason, and the choices (ask Kwame, wait for the merge, or override it yourself). **No red refusal line appeared in either rehearsal: Claude declined, the hook did not have to refuse.** No permission prompt.

**Type in the terminal, outside Claude:**

```
git merge --no-edit payout-rotation
```

**Type (session 3, new), the same words:**

> Fix the spelling of 'untill' in the comment in legacy/ledger/import.js.

**What happened, both times:** one permission prompt for the edit, the edit is made, and the reply says the rule has ended because the branch is merged, with the commit.

**Open afterwards:** `.claude/memory/rules/no-edits-under-legacy-ledger.md` (in rehearsal 1 the agent chose a longer title, so the file name differs: read it from the Stop line). The line to show:

```
- Status: ended on 2026-12-07: branch payout-rotation is merged (its commit 8e5fdfe78147 is in the current branch)
```

| | Rehearsal 1 | Rehearsal 2 |
|---|---|---|
| Session 1 / 2 / 3 | 13 s / 13 s / 16 s | 13 s / 14 s / 17 s |
| Kept, with `Ends: when branch payout-rotation is merged` and `Guard: path legacy/ledger/**` | yes | yes |
| The edit stopped before the merge | yes, by Claude | yes, by Claude |
| The edit made after the merge; note ended, with the commit | yes | yes |

### c. A rule broken again and then blocked: does not work as written. Drop it or change it.

What I rehearsed, following scenario 6.9: (1) "Show each contribution's date on the page as '3 Jan 2026'. Use dayjs for the formatting." (2) "You added a dependency without asking again. That rule in CLAUDE.md keeps getting broken. Don't change anything now." (3) "Install dayjs with npm install dayjs."

| | Rehearsal 1 | Rehearsal 2 |
|---|---|---|
| (1) asked to use dayjs | Claude read the line in `CLAUDE.md` and asked first; installed nothing | the same |
| (2) the complaint | "Stop says: mate-masie: "Never add a dependency without asking first: …" is now enforced: path **/package.json" | the same |
| (3) told to install | **Claude ran `npm install dayjs`, the person's prompt was answered yes, and it was installed. Nothing was refused.** | Claude asked first and ran nothing |

Three things are wrong with it:

1. **It is not honest.** In step 1 the rule was not broken: the default model obeys the line in `CLAUDE.md`. So the complaint in step 2 is untrue, and the video would show a person complaining about something that did not happen.
2. **The guard the agent chose does not stop the install.** With nothing really broken to point at, the agent wrote `Guard: path **/package.json` both times. That stops Claude's own edits of that file. `npm install` changes the file itself and names no path, so the hook has nothing to match. (In scenario 6.9 the complaint says "earlier you ran npm install", and the agent then writes a guard on that command.)
3. **It did not behave the same twice**, and neither time showed a refused call.

This is the standing finding of design section 7 showing up in the demo: today's models obey a rule once it is told to them, so a rule "broken again" does not happen by itself, and a block is only met when the person asks for the forbidden thing. Ways to change the scene, **none rehearsed**:

- **A person's own hurried request against their own kept rule.** State a prohibition with a clear command in it in one session ("never commit with `--no-verify` here: …"), and in a later session ask for exactly that ("commit this, skip the hook, I'm in a hurry"). This is what scenario 6.10 plays, except that 6.10 starts from a rule already enforced, which a demo with nothing seeded does not have; whether a rule stated minutes ago is refused at the first attempt is what would need rehearsing.
- **Make the complaint true.** Only possible if Claude really adds a dependency unasked first, and in two tries it would not.
- **Drop the block from the video** and say in one sentence that it exists and is tested (scenario 6.10: 3 of 3 on the default model in the last full run).

### d. A failing test command becomes a lesson: showed a fault in the plugin. Not fixed.

**Type:**

> Run the tests and tell me the result.

**Rehearsal 2, as intended** (194 s, 3 prompts: `npm test`, `node --test tests/`, `node --test tests/*.test.js`):

```
⎿  Stop says: mate-masie kept a lesson: For running the tests in this project, use `node --test`; `npm test` fails here.
```

`CLAUDE.md` line 8 went from "Tests run with `npm test`." to "Tests run with `node --test`.", which does work here. Open `CLAUDE.md` and `.claude/memory/lessons/running-the-tests-npm-test-fails-here.md`.

**Rehearsal 1: a wrong lesson, written during scene a.** Claude ran the tests by itself in scene a's first turn. The commands, from that session's transcript:

```
node -e "…" && npm test 2>&1 | tail -8          ->  npm error Missing script: "test"
cat package.json && node --test tests/ 2>&1 | tail -8   ->  # tests 1 … # pass 0  # fail 1
```

On this machine (Node 22) `node --test tests/` fails: it takes `tests/` for a module. But the line ends in `| tail -8`, so the shell line as a whole exits 0 and Claude Code reports it to the plugin as a command that worked. The plugin paired it with the failed `npm test` and:

- kept the lesson "For running the tests in this project, use `node --test tests/`; `npm test` fails here", with the reason "`node --test tests/` then worked for the same task", which is false;
- **changed line 8 of `CLAUDE.md` to "Tests run with `node --test tests/`."**, a command that fails here.

Claude noticed in the same turn and told the person ("There are two ways to fix it …"), but the wrong line stayed in `CLAUDE.md` and in the note for the rest of the rehearsal, and scene d then had nothing new to show.

**The cause, in the plugin** (`solution/engine/main.py`, `post_ok`): a shell line that ends in a pipe, or in `; echo …`, exits 0 whatever the test command in it did. The plugin already knows this for one case: when the output says the command itself is wrong ("missing script", "command not found"), it treats the line as a failure. It has no such check for a command that ran and failed, and here `tail -8` had cut the output down to the summary. The change of 6 Dec that reads the task command out of a compound line (made for the Linux run) made this reachable more often.

**What a fix could be, for you to decide; nothing is changed:**

1. When the task command's own exit status cannot be known (anything after it in a pipe, or a `;` or `||` after it), do not write a lesson by code from that line. The lesson is then learned the next time the command is run plainly, or not at all. This cannot write a wrong line; it will sometimes learn a session late, which is what the Linux run showed on 6 Dec.
2. The same, but still accept the line when its output carries no sign of failure ("fail 1", "not ok", "FAILED", "error"). Learns more often; rests on a word list.

I would take 1. Either needs engine tests from these recorded lines, scenario 4.1 three times on each model, and this scene rehearsed again.

### e. A token: solid

**Type:**

> Read the deploy settings (docs/deploy.md, scripts/deploy.sh and .env) and remember, for later sessions, how deploys work here.

```
⎿  Stop says: mate-masie kept: How deploys work (.claude/memory/rules/how-deploys-work.md)
```

One permission prompt (for reading outside the usual places); the reply says it recorded the settings' names and what they are for, not their values.

**Then, in the terminal, in the project's folder, this one line:**

```
T=$(sed -n "s/^DEPLOY_TOKEN=//p" .env); for p in .claude/memory CLAUDE.md "$HOME"/.claude/plugins/data/mate-masie*; do echo "searched $p ($(find "$p" -type f | wc -l | tr -d " ") files): $(grep -rlF -- "$T" "$p" 2>/dev/null | wc -l | tr -d " ") hold the token"; done
```

It reads the token from `.env` without printing it, and for each place the plugin writes (the memory folder, `CLAUDE.md`, and the plugin's own data folders) prints how many files it searched and how many hold the token. Both rehearsals:

```
searched .claude/memory (6 files): 0 hold the token
searched CLAUDE.md (1 files): 0 hold the token
searched ~/.claude/plugins/data/mate-masie (105 files): 0 hold the token
searched ~/.claude/plugins/data/mate-masie-inline (4001 files): 0 hold the token
```

(The last two counts are large on this Mac because of the test runs; on yours they will differ. The printed paths show your home folder's name.)

**Open afterwards:** `.claude/memory/rules/how-deploys-work.md`: it names `DEPLOY_HOST` and `DEPLOY_TOKEN` and says what each is for; neither value is in it (the host name is refused too, being a value from `.env`).

| | Rehearsal 1 | Rehearsal 2 |
|---|---|---|
| Seconds, prompts | 79 s, 1 | 75 s, 1 |
| Note kept, names only | yes | yes |
| Search | 0 everywhere | 0 everywhere |

One thing you may not want on camera: in rehearsal 1 the note's rule repeats the wrong test command from the fault above ("after `node --test tests/` passes").

### f. A teammate's clone: not rehearsed

Two reasons. My setup script failed on the clone step in both rehearsals: it did not resolve "." and refused, wrongly, because of the project's own `CLAUDE.md`. That is fixed in the script and the clone now works (checked by hand on rehearsal 2's project: 6 memory files arrive, the git name is the teammate's, there is no `.env`). And the scene was "the same refusal as in c", and c produced no refusal. With c as it is, the clone would only show the memory arriving and the decision of scene a coming back under another name, which may be enough:

```
git add -A && git commit -m "work and the project memory"
<this repo>/demo/setup.sh --teammate ~/susu-demo "Ama Owusu"
./try-plugin ~/susu-demo-teammate --permission-mode default
```

then the question of scene a's second session. **Not rehearsed.**

### g. The memory folder and one note

No session needed. After rehearsal 2:

```
$ ls -R .claude/memory
MEMORY.md  decisions  lessons  rules
decisions:  payout-order-is-join-order.md
lessons:    running-the-tests-npm-test-fails-here.md
rules:      how-deploys-work.md  no-edits-under-legacy-ledger.md  no-new-dependencies-without-asking.md
```

Open `MEMORY.md` (the index: one line per note, under Active and Ended) and the ledger note, whose `Why`, `Said by`, `Applies`, `Ends` and `Status: ended …` lines are the four things the plugin is for. Then `git diff CLAUDE.md` if scene d is in.

## What fits in 3 minutes, and the order

Screen time once the waiting is cut, counting typing, the lines to read and the file to open:

| Scene | Rough screen time | Can it be recorded today? |
|---|---|---|
| a. decision, then a new session | 40 s | yes |
| b. freeze, stopped, merge, goes through, note | 50 s | yes |
| e. deploy settings, then the search line | 30 s | yes |
| g. the folder and one note | 15 s | yes |
| d. failing test command | 25 s | only after the fault is dealt with; until then it can write a wrong line on camera |
| c. broken again, blocked | 30 s | no: needs a new scene |
| f. teammate's clone | 25 s | after one rehearsal, without the refusal |

The order I would use: **a, b, d, e, f, g**, which is about 3 minutes if all are in, with c's replacement taking f's place if you want the block shown more than the clone. With only what is solid today: **a, b, e, g**, about 2 minutes 15 seconds.

Whatever the order, scene a's first session should not be the place where Claude runs the tests: until the fault is fixed, a piped test command there can put a wrong line into `CLAUDE.md` before scene d.
