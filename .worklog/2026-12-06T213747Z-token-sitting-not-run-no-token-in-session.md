# Token sitting: not run, the token is not in this session's environment

**Their words:**

The session is restarted with the token. Run the token sitting now, nothing else, and tell me the moment it ends.

**What I did:**

- Checked whether the login variable is present in my shell, without printing it, and ran `sh tests/token-sitting.sh`. The variable is not present in the environment my commands run in, so the script stopped at its first check and ran nothing: no clone, no install, no session, no container.
- I did nothing else, as they asked. I do not know why the variable is missing (not exported in the shell that started the session, or not passed on to my commands); I did not guess.

**Files changed:**

- this entry

**Where it stands:**

Blocked. The token was not used by anything I ran. Waiting for them: either restart with the variable exported, or run the script themselves in the shell that holds it.
