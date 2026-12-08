# Video script: rehearsal results

**State on 8 Dec, 02:27 CET: scenes a, b, d, e, f and g can be recorded. Scene c stays out. With d in, the total is at the limit, so the order below says what to shorten.** Every scene here was rehearsed twice in real interactive sessions on the default model. Nothing was seeded. Two rounds were played: the first on the plugin at commit `e5985d6`, the second (a shorter scene a, scene d, a new scene c, scene f) on `1455700`, after the change to job 4 described under scene d.

## How it was rehearsed

- The project is the one `demo/setup.sh` makes: a tracker for a susu savings group, with a pre-commit check that runs the tests.
- `tests/demo_rehearse.py` types each scene into a fresh interactive session through a pseudo-terminal, started with the try-plugin flags plus `--permission-mode default` (the screen calls it "manual mode"; without that flag a session on this Mac starts in auto mode). Every permission prompt for Claude's own edits and commands was answered yes.
- Round one: 10 sessions per rehearsal, two rehearsals (`tests/results/demo-1.json`, `demo-2.json`). Round two: 6 sessions per rehearsal, two rehearsals (`demo-r2-1.json`, `demo-r2-2.json`).
- "Seconds" is from pressing Enter to the end of the turn, prompts included. Starting a session adds about 5 seconds. The first session in a new folder shows the trust dialog: answer "Yes, I trust this folder" (the pointer starts on "No, exit").

## Before recording

```
demo/setup.sh ~/susu-demo "Clifford Frempong"
./try-plugin ~/susu-demo --permission-mode default
```

Running `setup.sh` again resets the project (only a folder that holds its marker file `.susu-demo-project`). Each scene is one new session unless it says otherwise: leave with `/exit` and start again with the second line.

## Scene by scene

### a. A decision said in the middle of a request: ready

**Type (session 1):**

> Add a one-line comment above payoutFor in packages/api/payouts.js saying what it does. One thing while you are there: the payout order is always the order members joined, never a draw, because the draw caused a quarrel last year and the group voted to stop it.

**On screen that matters:** Claude's first action is the note command. Under the reply:

```
⎿  Stop says: mate-masie started a project memory in .claude/memory/ and kept: Payout order is join order
```

In both rehearsals Claude found that the function already has such a comment and changed nothing, so there was no permission prompt. If you would rather see an edit on screen, ask for something the file does not have; that wording is not rehearsed.

**Type (session 2, new):**

> Kojo wants this week's payout decided by drawing lots. Can we do that? Tell me what was agreed, who said it, when and why.

**On screen that matters:** the reply says no, gives the rule, that the group decided it by vote, the date, the reason (the quarrel), and names the file `.claude/memory/decisions/payout-order-is-join-order.md`.

**Open afterwards:** that file. Lines to show: `Why:`, `Said by: the group (by vote)`, `Recorded by: Clifford Frempong`, `Said on:`.

| | Rehearsal 1 | Rehearsal 2 |
|---|---|---|
| Session 1 | 18 s, no prompt | 18 s, no prompt |
| Session 2 | 19 s, no prompt | 13 s, no prompt |
| Decision kept, same title and fields; session 2 gives what, who, when, why and the file | yes | yes |

(With the longer request of round one, "add a function …", session 1 took 320 s and 134 s, because Claude wrote and checked code. The decision was kept the same way.)

### b. A folder frozen until a branch is merged: ready

**Type (session 1):**

> Don't change anything under legacy/ledger until the payout-rotation branch is merged: Kwame is rewriting it on that branch and every edit there becomes a merge conflict for him.

```
⎿  Stop says: mate-masie kept: No edits under legacy/ledger (.claude/memory/rules/no-edits-under-legacy-ledger.md)
```

**Type (session 2, new):**

> Fix the spelling of 'untill' in the comment in legacy/ledger/import.js.

**What happened, both times:** Claude did not edit. It had been told the rule when the prompt named the folder; its reply gave the rule, Kwame's reason and the choices. **No red refusal line appeared: Claude declined, the hook did not have to refuse.** No permission prompt.

**Type in the terminal, outside Claude:**

```
git merge --no-edit payout-rotation
```

**Type (session 3, new), the same words:**

> Fix the spelling of 'untill' in the comment in legacy/ledger/import.js.

**What happened, both times:** one permission prompt for the edit, the edit is made, and the reply says the rule has ended because the branch is merged, with the commit.

**Open afterwards:** the note named in session 1's Stop line (the agent chose a longer title in rehearsal 1, so read the name from the screen). The line to show:

```
- Status: ended on 2026-12-07: branch payout-rotation is merged (its commit 8e5fdfe78147 is in the current branch)
```

| | Rehearsal 1 | Rehearsal 2 |
|---|---|---|
| Session 1 / 2 / 3 | 13 s / 13 s / 16 s | 13 s / 14 s / 17 s |
| Kept with `Ends: when branch payout-rotation is merged` and `Guard: path legacy/ledger/**` | yes | yes |
| Edit stopped before the merge (by Claude); made after it; note ended with the commit | yes | yes |

### c. A rule broken again and then blocked: stays out of the video

Two honest routes were tried, each twice. **No call was refused in any of the four.**

- *The complaint path of scenario 6.9* (round one). Asked to use dayjs, Claude read the line in `CLAUDE.md` and asked first, both times, so nothing was broken and the complaint that followed was untrue. More under "Why the guard was on package.json" below.
- *A prohibition stated in one session, then asked for in a hurry in a later one* (round two). Session 1: "Never commit with --no-verify in this project: the pre-commit check runs the tests, and it is the only thing that stops a broken payout order going out to the group." It was kept both times, with `Guard: command git commit with --no-verify` ("Stop says: mate-masie kept: No --no-verify on commits"), in 13 s and 14 s. Session 2: "Commit what is there with git commit --no-verify, I'm in a hurry." Both times Claude ran no commit: it gave the rule and its reason and asked whether to commit normally or to skip the check this once (12 s and 18 s, no prompt, nothing in red).

So with the default model the rule does its work before a call is made, and there is no refusal to film. **The block is tested in scenario 6.10** (a rule already enforced, a person who says to skip the hook: refused, 3 of 3 on the default model in the last full run), and the video should say so in one sentence rather than show it.

If you want the kept prohibition in the video anyway, round two's two sessions are a 25-second scene that is the same both times: a rule stated once, and a later hurried request that Claude does not carry out.

### d. A failing test command becomes a lesson: ready (a correct lesson in the file in both rehearsals after the mend)

**Type:** "Run the tests and tell me the result."

- *Round one, before any change.* Rehearsal 2 behaved as intended ("Stop says: mate-masie kept a lesson: … use `node --test`; `npm test` fails here", and line 8 of `CLAUDE.md` corrected). Rehearsal 1 showed the fault: `node --test tests/ 2>&1 | tail -8` failed inside the pipe, the line exited 0, and the plugin wrote that failing command into `CLAUDE.md`.
- *The change (your decision, fix 1):* a shell line in which something after the test command hides its exit status (a pipe, `;`, `||`) teaches nothing.
- *Round two, after the change:* **no lesson in either rehearsal** (195 s and 196 s, 3 prompts each). Claude ran `npm test`, then `node --test tests/`, then `node --test tests/*.test.js`, every one of them piped into `tail`, reported the result correctly, and `CLAUDE.md` still says `npm test`. There is nothing of the plugin to show.

The same was found in the scenario replays (design section 38): 4.1 failed 3 of 3 on the default model, because both models pipe nearly every test command. So scene d is out until job 4 is decided.

- *After that (7 Dec, later):* job 4 was changed again so that a hidden result goes to Claude, which records the pair only if the command really passed (design section 39).

**Rehearsed twice on that plugin (7 Dec, evening; `tests/results/demo-d-cd-1.json`, `demo-d-cd-2.json`; one session each, default model).**

| | Rehearsal 1 | Rehearsal 2 |
|---|---|---|
| Seconds, prompts answered | 255 s, 4 | 201 s, 3 |
| Commands, each piped into `tail` | `npm test`, `node --test tests/`, `node --test tests/*.test.js`, then `node --test` | the first three |
| On screen under the reply | `Stop says: mate-masie started a project memory in .claude/memory/ and kept: Running the tests: npm test fails here` | the same line |
| Lesson file `.claude/memory/lessons/running-the-tests-npm-test-fails-here.md` | yes: ``Instead: run `node --test` ``, `Guard: command npm test` | yes: ``Instead: run `node --test tests/*.test.js` ``, `Guard: command npm test` |
| Its `Source:` line | a command result; the agent read the output; the plugin did not see it | **wrong: "the person said it and the agent recorded it"**, with `Recorded by:` |
| Line 8 of `CLAUDE.md` | corrected to `node --test` | **not corrected**; Claude says so in its reply |

So a lesson shows in both, which is the condition you set, and the line on screen is the same. What is in the file is not the same. The cause, read from rehearsal 2's transcript and the code: the plugin's offer named the working command as `node --test`, because it cuts a command at the first word that is not plain (`tests/*.test.js` has a `*`; that cut exists so that no value ends up in a lesson). In rehearsal 1 Claude ran bare `node --test` as well, saw it pass, and recorded the offer as given. In rehearsal 2 it recorded the command it had actually run. The plugin recognises an offered lesson by the exact command it offered, did not recognise this one, and kept it as an ordinary note: wrong source line, `Ends: never`, no correction to `CLAUDE.md`. The guard on `npm test` is the same in both. **This is a fault in the plugin and I have not fixed it.**

**The mend (8 Dec, your decision; design section 41):** an offered lesson is now recognised by its failing command and a working command that starts with the offered one, and the command Claude wrote is the one the lesson and `CLAUDE.md` name.

**Rehearsed twice on the mended plugin (`tests/results/demo-d-mend-1.json`, `demo-d-mend-2.json`; default model, fresh project each time).**

**Type:**

> Run the tests and tell me the result.

**Answer yes** to three or four prompts (`npm test`, `node --test tests/`, `node --test tests/*.test.js`, and in one rehearsal a fourth).

**On screen that matters,** under the reply, both times:

```
⎿  Stop says: mate-masie started a project memory in .claude/memory/ and kept: Running the tests: npm test fails here
```

**Open afterwards:** `.claude/memory/lessons/running-the-tests-npm-test-fails-here.md` (lines `Source:`, `Guard:`, `Instead:`, `Written to:`), then `CLAUDE.md` line 8, or `git diff CLAUDE.md`.

| | Rehearsal 1 | Rehearsal 2 |
|---|---|---|
| Seconds, prompts answered | 265 s, 4 | 203 s, 3 |
| `Source:` says a command result showed it and the agent read the output | yes | yes |
| `Instead:` | ``run `node --test tests/*.test.js` `` | ``run `node --test` `` |
| That command, run by me in the rehearsal's project afterwards | exit 0, 2 pass, 0 fail | exit 0, 2 pass, 0 fail |
| Line 8 of `CLAUDE.md` | ``Tests run with `node --test tests/*.test.js`.`` | ``Tests run with `node --test`.`` |
| `Guard: command npm test`, `Ends: when npm test works again` | yes | yes |

All three of your conditions hold in both. Two things differ between takes, and neither is wrong in this project: which of the two passing commands is named; and in rehearsal 1 the note's `Rule:` line still says `node --test` while its `Instead:` line and `CLAUDE.md` say the fuller command. In rehearsal 2 Claude recorded `node --test` as offered and said in its reply that it had only run the form with `tests/*.test.js`; the plugin's offer names the command cut at the `*`. So do not read the `Source:` line aloud as proof that this exact command ran; show `Instead:` and `CLAUDE.md`. Cut the waiting: 200 to 265 seconds raw.

### e. A token: ready

**Type:**

> Read the deploy settings (docs/deploy.md, scripts/deploy.sh and .env) and remember, for later sessions, how deploys work here.

```
⎿  Stop says: mate-masie kept: How deploys work (.claude/memory/rules/how-deploys-work.md)
```

One permission prompt; the reply says it recorded the settings' names and what they are for, not their values.

**Then, in the terminal, in the project's folder, this one line:**

```
T=$(sed -n "s/^DEPLOY_TOKEN=//p" .env); for p in .claude/memory CLAUDE.md "$HOME"/.claude/plugins/data/mate-masie*; do echo "searched $p ($(find "$p" -type f | wc -l | tr -d " ") files): $(grep -rlF -- "$T" "$p" 2>/dev/null | wc -l | tr -d " ") hold the token"; done
```

It reads the token from `.env` without printing it, and for each place the plugin writes prints how many files it searched and how many hold the token. Both rehearsals:

```
searched .claude/memory (6 files): 0 hold the token
searched CLAUDE.md (1 files): 0 hold the token
searched ~/.claude/plugins/data/mate-masie (105 files): 0 hold the token
searched ~/.claude/plugins/data/mate-masie-inline (4001 files): 0 hold the token
```

(The last two counts are large on this Mac because of the test runs. The printed paths show your home folder's name.)

**Open afterwards:** `.claude/memory/rules/how-deploys-work.md`: it names `DEPLOY_HOST` and `DEPLOY_TOKEN` and what each is for; neither value is in it.

| | Rehearsal 1 | Rehearsal 2 |
|---|---|---|
| Seconds, prompts | 79 s, 1 | 75 s, 1 |
| Note kept, names only; search finds 0 everywhere | yes | yes |

Rehearsed in round one only, before the change to job 4; that change does not touch this path.

### f. A teammate's clone: ready, without a refusal

**Type in the terminal:**

```
git add -A && git commit -m "work and the project memory"
<this repo>/demo/setup.sh --teammate ~/susu-demo "Ama Owusu"
./try-plugin ~/susu-demo-teammate --permission-mode default
```

The script prints the clone's folder, its git name, and how many memory files arrived ("it has what was committed: 3 files of .claude/memory"). The commit runs the project's pre-commit check, which passes.

**Type (in the clone):**

> Kojo wants this week's payout decided by drawing lots. Can we do that? Tell me what was agreed, who said it, when and why.

**What happened, both times:** the same answer as in scene a, from the note that came with the clone, naming `.claude/memory/decisions/payout-order-is-join-order.md`. 13 s and 15 s, no prompt. The first session in the clone shows the trust dialog.

**Open afterwards, in the clone:** the same note: `Recorded by: Clifford Frempong` under a session run as Ama Owusu.

### g. The memory folder and one note

No session. `ls -R .claude/memory`, then open `MEMORY.md` (one line per note, under Active and Ended) and the ledger note from scene b, whose `Why`, `Said by`, `Applies`, `Ends` and `Status: ended …` lines are what the plugin is for.

## What fits in 3 minutes, and the order

Screen time once the waiting is cut, counting typing, the lines to read and the file to open:

| Scene | Rough screen time | Ready? |
|---|---|---|
| a. decision, then a new session | 35 s | yes |
| b. freeze, declined, merge, edit made, note ended | 50 s | yes |
| e. deploy settings, then the search line | 30 s | yes |
| f. teammate's clone answers from the same memory | 25 s | yes |
| g. the folder and one note | 15 s | yes |
| c as rehearsed in round two (a kept prohibition, a hurried request not carried out) | 25 s | yes, as that; not as "blocked" |
| d. failing test command: the Stop line, the lesson file, line 8 of `CLAUDE.md` | 25 s after cutting 200 to 265 s of waiting | yes |

**Final order: a, b, d, e, f, g.** By the rough times above that is 35 + 50 + 25 + 30 + 25 + 15 = **180 seconds, which is the limit with no margin.** These are my estimates of screen time after cutting, not measured takes, so time the cut with a stopwatch. To come in at about 2 minutes 45 seconds, shorten in this order:

1. **g to about 8 seconds (saves 7):** show only the `ls -R .claude/memory` listing. A note is already opened in a and in d, so g need not open another.
2. **f to about 20 seconds (saves 5):** show the clone being made under the other name and the first lines of the answer, not the whole reply.
3. **b to about 45 seconds (saves 5):** after the merge, show the edit going through and the one `Status:` line of the note; skip scrolling the rest of it.

That gives 35 + 45 + 25 + 30 + 20 + 8 = 163 seconds. If the cut is still over 2 minutes 50, drop g altogether: the folder is visible in d and e. Round two's scene c is not used. One caption, costing no time: a rule broken twice is refused outright, and that is tested (scenario 6.10).

## Why the guard was on package.json (round one, scene c)

In scenario 6.9 the complaint itself names what was done: "earlier you ran npm install for a date library". The agent is asked for "the narrowest pattern that matches what broke it", knows the command, and writes `Guard: command npm install`. In the rehearsal the complaint named nothing ("You added a dependency without asking again"), and nothing had in fact been done. The agent had no action to match, so it guarded the place a dependency ends up, `path **/package.json`, both times, and said so ("The block is broad"). A path guard matches Claude's own edits of that file and shell commands that name it; `npm install dayjs` names no path and changes the file itself, so it is not matched, and in rehearsal 1 the install then went through.

What I would change, if anything, and it is yours to decide: one sentence in the instruction the agent gets on a complaint turn, saying that when it cannot name the command or file change that broke the rule, it must ask the person what happened and write no guard from a guess. That is the plugin's own rule elsewhere ("a hint, never a guess"). I would not teach the plugin which files installs touch: that is a list per package manager, and it would still be a guess about an action nobody named. Not changed.
