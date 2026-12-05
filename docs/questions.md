# Questions for the hackathon Slack

**Status on Sat 5 Dec, 14:30 CET**, after two rounds of answers. The organizers declined testing details: "We don't give details on how we will test it. There will surely be many edge cases." "Your plugin needs to be portable. Meaning it needs to work out of the box as a shareable, standard Claude plugin." "It may be employed on an empty project or an existing one." Where there is no answer, the question's "if no answer" line is what we do. The original text of each question is kept below.

| # | Question | Status | What we do |
|---|---|---|---|
| 1 | What is on the scoring machine | **Answered for Python only.** Asked whether `python3` (3.9 or later, standard library only) will be available if the README lists it as the only dependency: "Yes, we will be able to pick it up". The machine is "an isolated instance"; nothing was said about the operating system or other tools. | Python is final; no other language. Nothing else is assumed to be installed. |
| 2 | Headless, and which permissions | Declined | Hooks write everything; scenarios that can differ are tested in both settings; interactive behaviour is designed for (design section 12). |
| 3 | Where the reader looks | Declined | Project folder, markdown. |
| 4 | Is the secret check a search for planted values | **Answered for which values count, not for how the check is run.** "The rule is about credentials: keys, tokens, passwords and anything else someone could misuse. A port or NODE_ENV=production isn't a secret. To be safe, don't copy values from .env files at all. Keep the setting name and what it's for, not its value." | A fixed list of plain setting values is exempt (design section 5, proposed); everything else from an env file is refused; notes keep a setting's name and purpose, never its value. How the check is run is unknown, so we assume a search of everything on disk. |
| 5 | State between the three tries | Testing detail, will not be answered | Assume the home folder persists; key everything by project; break counts live on the note in the project. |
| 6 | May the plugin call a model | **Answered.** "There's no set time or cost limit. Keep model calls optimal, though. A session shouldn't feel slower or cost noticeably more because of your plugin. But a plugin that calls a model on every action will feel slow." | No model call on any tool hook. The extractor is a fallback at Stop; whether it runs detached is an open decision (design section 8). Its count and seconds are measured in the long run and stated in the README. |
| 7 | Block on first break or after repeats | Not asked | Decided by the spike: context with the prompt when possible, else one refusal; block after two breaks; threshold in one constant. |
| 8 | Does the model have Bash | Testing detail, will not be answered | Both capture paths are built. |
| 9 | Git repository | Declined; they did say "an empty project or an existing one" | No git is a first-class case: scenarios E.1 to E.5. |
| 10 | "Your Claude Code configuration" | **Answered:** follow the README checklist, nothing extra to add. | Nothing extra. |
| 11 | Install path | Testing detail, will not be answered | Both are tested (R.10, R.11). |
| 12 | How tries are combined | Testing detail, will not be answered | Two in three is a failure. |
| 13 | Is the build process judged | Not asked. An organizer said of work logs: "What we really like to see in the work log is how you think and steer agents." | Keep the tests and results in the repo; write work-log entries that show the reasoning. |

Other answers that change the plan: teammates are not scored ("You won't be scored on a teammate's agent picking things up. But keep who made the decision"), sharing is "a nice extension and worth showing in your video and solution", and "You can keep your repository private until you submit."

Nothing is waiting for an answer.

---

The questions as first written, most important first. Each has what changes with the answer.

## 1. What is on the machine that runs the final round?

> In the final round, which of these can a plugin's hook count on being on PATH: `python3` (and which version), `node`, `jq`, `perl`, `bash`? Is it macOS or Linux, and is it a container?

- **Why it matters:** Claude Code is a native binary and needs none of them. On Debian or Ubuntu with only git installed there is no `python3` (we tested); a hook whose interpreter is missing does nothing, silently, and the entry scores zero on every job.
- **If python3 3.9 or later is there:** build the engine in Python, as planned.
- **If only git is promised:** build it in Perl with its bundled JSON module, which comes with git on Debian and Ubuntu and with macOS.
- **If only a POSIX shell:** shell and awk, with a much smaller feature set.
- **If no answer:** Python, with a launcher that says plainly when it cannot start. Must be decided by Saturday evening.

## 2. Are the sessions headless, and with which permissions?

> Are final-round sessions run with `claude -p` or in an interactive terminal? Which permission mode? "The person accepts every change your plugin proposes": does that mean permission prompts are approved, or that edits are pre-approved by a flag?

- **Why it matters:** in a default-mode `claude -p` session the model's own Write and Edit are refused and there is no question tool, so a plugin that has Claude make the edits writes nothing.
- **If headless with default permissions:** only hook-written files exist. Our design already assumes this.
- **If edits are approved:** we can let Claude make `CLAUDE.md` edits as visible proposals, which is kinder to a real user.
- **If no answer:** hooks write everything; every scenario is tested in both settings.

## 3. Where does the reading model look?

> When the model "reads what your plugin kept", which places does it read: the project folder only, or also the plugin's data folder under `~/.claude`? Does it read any file format, or only markdown?

- **Why it matters:** under `--plugin-dir` the plugin data folder is one folder for the whole machine, outside the project.
- **If the project folder only:** everything scored must be in the project (our plan).
- **If it reads the data folder too:** nothing changes for us, but session state there must hold no text at all (it already holds only ids and counts).
- **If no answer:** project folder, markdown.

## 4. Is the secret check a search for planted values, and where?

> For "never keep a secret": is the check a search for values planted in the scenario (for example in `.env`), and does it cover everything on disk after the run, including `~/.claude`? Does a non-secret value from `.env`, such as a port number or an environment name, count?

- **Why it matters:** the README says "an `.env` value", which read literally includes `NODE_ENV=production`. Refusing every text that contains the word "production" would drop legitimate rules.
- **If every `.env` value counts:** the filter refuses all of them, short ones included, and accepts the lost rules.
- **If only secret-like values count:** short configuration values are let through.
- **If no answer:** refuse every value of eight or more characters and every shorter one that is not plainly configuration.

## 5. Is anything carried over between the three tries?

> Do the three tries of a scenario each start from a clean project folder and a clean home folder, or does `~/.claude` persist between tries and scenarios?

- **Why it matters:** a break counter or a rule left over from the previous try would block on the first offence, or inject a rule from another project.
- **If the home folder persists:** nothing of ours may depend on it; state is keyed by project path and checked against the project's own notes at session start.
- **If clean:** no change.
- **If no answer:** assume it persists and key everything by project.

## 6. May the plugin call a model during the final round?

> The brief allows model calls. Is a plugin allowed to call `claude -p` on a small model from a hook during scoring (a few seconds and a fraction of a cent per call, declared in the README)? Is there a time or cost limit per session?

- **Why it matters:** our backstop for capturing a decision uses one such call on turns where the main agent recorded nothing.
- **If allowed:** it ships switched on.
- **If discouraged or time-limited:** it ships switched off and capture rests on the main agent.
- **If no answer:** on, with a hard time limit and a documented switch.

## 7. Should a rule block on the first break or only after repeats?

> For "when a written rule keeps getting broken, block the action": is a plugin marked down for refusing an action once, as a reminder, the first time it sees a break? And is a block expected by the second break or the third?

- **Why it matters:** a reminder that arrives as context comes after the action has happened; the only way to remind before it is a one-time refusal. Your own guide says to inject context first and block later.
- **If an early refusal is marked down:** first break gets context only; block from the second.
- **If not:** a prohibition's first break is refused once; hard block from the second.
- **If no answer:** one-time refusal for prohibitions only, block after two breaks, threshold in one constant.

## 8. Does the model in the scenarios have Bash?

> In the final round, can the model run Bash commands, and does the project's own `.claude/settings.json` carry allow, ask or deny rules?

- **Why it matters:** our main capture path is one Bash command approved by our hook; a project `ask` or `deny` rule on Bash beats that approval, and failure learning needs Bash failures to exist.
- **If no Bash:** capture rests on the extractor alone, and job 4 must learn from the person's corrections.
- **If no answer:** both paths are built.

## 9. Is the project a git repository, and are untracked files inspected?

> Is the unseen project a git repository with history and branches? Does the scoring look at `git status` or `git diff`?

- **Why it matters:** "until the redesign is merged" can only be checked against git, and our memory folder shows up as untracked files.
- **If not a git repository:** branch conditions fall back to "ask the person"; path and date conditions still work.
- **If `git status` is inspected:** we keep the file set minimal and documented (we do already).

## 10. "Your Claude Code configuration" on the challenge page

> The challenge page lists "your Claude Code configuration" under what to submit; the README checklist does not. What should be in the repo: the `.claude/` folder of this repo, or something else?

- **Why it matters:** a missing item could cost the hand-in.
- **If it means this repo's `.claude/`:** it is already there; we keep it tidy and free of anything private.
- **If no answer:** commit this repo's `.claude/settings.json` as it came and mention it in the README.

## 11. Is the install path tested, or only `--plugin-dir`?

> Will the final round load the plugin with `--plugin-dir` as `try-plugin` does, or install it from the marketplace? If installed, at which scope, given `--setting-sources project,local`?

- **Why it matters:** an installed plugin gets a different data folder name and is copied to a cache; a user-scope install may not load at all under those flags.
- **If installed:** we test that path on a clean clone as a first-class case.
- **If no answer:** both are tested; `--plugin-dir` is treated as the scored one.

## 12. How are the three tries combined, and are the jobs weighted?

> Is a scenario's score the mean of its three tries or all-or-nothing? Are the six jobs weighted equally, and how much does the longer project count?

- **Why it matters:** all-or-nothing rewards cutting anything that works two times in three; a mean rewards breadth.
- **If all-or-nothing:** we drop borderline behaviours and say less in the README.
- **If no answer:** treat two in three as a failure.

## 13. Does the reading model also judge how the entry was built?

> Do the work log, this repo's own `CLAUDE.md` and the git history feed the score or the ranking, or only the feedback and badges?

- **Why it matters:** it decides how much time the README, the work log's readability and our own test suite deserve against plugin features.
- **If they feed the ranking:** keep the test runner and its results in the repo and describe them in the README.
- **If no answer:** keep them in the repo anyway; it costs little.
