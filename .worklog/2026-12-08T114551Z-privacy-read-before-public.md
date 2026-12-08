# A privacy read of the tree and the whole history

**Their words:**

> Before I make the repo public, one privacy read. Change nothing under solution/.
>
> Search every tracked file and the whole git history, not only the current tree, for: e-mail addresses; absolute paths under a home folder; machine or login names; anything shaped like a key, token or password; the names of real people other than me, leaving out the made-up names in test projects; and the names of organisations or companies other than the hackathon's organizer, the maker of Claude and the code host. Tool and library names do not count. List every hit with its file and commit, and say for each whether it is in the current tree, in history only, or both. Do not print the value of anything that looks like a secret: give its place and its shape.
>
> Fix nothing yet. History cannot be rewritten, so I decide what to do about each hit after reading the list. The work-log entry for this reply and its commit are fine.

**What I did:**

- I dumped every commit's added lines (53 commits, all branches and both remotes' history) and searched them, and the current tree, with patterns for e-mail addresses, home-folder paths, the login and machine name, key and token shapes, values given to credential-like names, long random-looking runs, capitalised two-word names, GitHub handles and a list of company names. I also read the author and committer fields of every commit.
- I reported the hits to them with file, commit and whether each is in the tree, in history only, or both, without printing any value that looks like a secret or their own address.
- I fixed nothing.

**Files changed:**

- this entry

**Where it stands:** waiting for them to decide what to do about each hit.
