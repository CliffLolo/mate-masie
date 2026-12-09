**Their words:**

The repo is public now. Repeat the install by name as a stranger would: in an empty config folder, and with my git credentials kept out of the commands, so that a private repo would fail. Run the README's terminal install line, validate the installed copy, and run its session-start hook by hand. If any of that fails, stop and tell me what failed before changing anything. Change nothing under solution/. If it all passes, update the README's install paragraph and the test plan with what was played, run ./check after the last commit, and push. Then confirm two things: that main on GitHub is your last commit, and that nothing under solution/ differs between that commit and the copy you installed.

**What I did:**

- I made a stranger's setup in my scratch folder: an empty home folder and an empty Claude Code config folder, git's global and system settings off, no token variable, prompts off, SSH with no key and no agent.
- I checked the setup first: a private repository of the same account was refused over HTTPS and over SSH (I found its name with the person's own login and wrote it nowhere), and GitHub's API answered 200 for the public repository without a login.
- I ran the README's terminal install line in that setup. It installed (SSH refused, then HTTPS), at commit 6a88f4e.
- I ran `claude plugin validate` on the installed copy: passed, exit 0. It also printed two notices of the plugin directory's submission checks (no README.md and no icon in the plugin folder). I changed nothing for them.
- I ran the installed session-start hook by hand in a new project: exit 0, one JSON answer.
- I compared `solution/` with the installed copy.
- I updated the README's install paragraph and added an entry to the test plan, committed, ran `./check`, and pushed.
- I noticed the clock read 09:26 CET on 9 Dec, after the 09:00 CET deadline written in docs/plan.md, and said so in my reply.

**Files changed:** README.md, docs/test-plan.md, this entry. Nothing under solution/.

**Where it stands:** done. Not played: the install line typed inside Claude Code, a second machine, Linux.
