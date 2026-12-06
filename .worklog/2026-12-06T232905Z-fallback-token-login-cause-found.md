# Why the fallback fails under a token-only login: found without a token

**Their words:**

I ran python3 tests/installed.py in the token shell and have revoked the token. Read tests/results/installed.json.

Case P failed, and so did A. In every case, P and A to D, the hook said "the small model call did not succeed. Nothing was kept", after 0.7 s. The outer sessions worked on the same token (the install and both R.10 scenarios passed), so the token was good. So under a token-only login the fallback's nested call fails. If the organizers' account is logged in that way, the fallback never works for them.

1. Find out why, without a token: look at exactly how the nested call is started (its flags, the environment passed on, its config folder) and say which of those would stop it using the login the outer session has. 0.7 s suggests it fails before reaching the model.
2. Make the script capture the nested call's exit code and error text, with any token value redacted, so the next run shows the cause.
3. Fix it so the nested call uses whatever login the outer session uses: a token or an API key in the environment, or the keychain. Tell me which of those three you can test and which you cannot.
4. Tomorrow I will make one more token and run the script in that shell, twice if needed. Give me the command.

Until this is fixed and shown working, the README must not claim the fallback works in every setup.

**What I did:**

I worked alone this turn; no helper agents.

- Read their result file: as they said, every fallback case failed in 0.7 s; R.10 passed.
- Read how the nested call is started and judged that none of its flags decides where a login comes from. So I tested the step before it: what a hook process is given. With a throwaway plugin that records names and lengths only, in sessions started with made-up values, I found that Claude Code does not pass `CLAUDE_CODE_OAUTH_TOKEN` to hook processes, while it does pass `ANTHROPIC_API_KEY`, the config folder and ordinary variables. Then I ran the nested command by hand both ways with a made-up value: with the variable it reaches the server and gets a 401; without it, "Not logged in" in half a second, which matches their 0.7 s.
- Their point 3 as asked cannot be done for a token, and I said so instead of working around it: the variable is withheld from hooks on purpose, and taking it from the parent process by another route would defeat that. I did not do it. I wrote which logins work (keychain: tested), should work (API key: not tested, I have none) and cannot work (token only: tested, fails).
- I described a different fallback that needs no login of its own (the session's own model does the work when the Stop hook holds the turn open once) and did not build it: it changes what a person sees and costs a turn on the main model, so it is their decision.
- The script now starts by showing the cause on the machine it runs on, with the nested call's exit code and output, the token redacted. A small test-only probe plugin for this lives under `tests/`, not in `solution/`.
- The engine's on-screen line for this failure now says what is wrong.
- README: the fallback no longer reads as working in every setup; the token-only failure is the first known limit.
- 119 engine tests pass on Python 3.15 and 3.9. Model sessions this turn: none succeeded and none was needed; a handful of calls with made-up values failed at login.
- Committed locally. Did not push.

**Files changed:**

- solution/engine/extractor.py
- tests/installed.py; tests/probe-env/ (new, test only)
- README.md; docs/design.md
- this entry

**Where it stands:**

Waiting for them on one decision: build the fallback that needs no login of its own, or leave the limit as written. The command for tomorrow's run is `python3 tests/installed.py`.
