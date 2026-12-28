---
name: land-pr
description: Take a finished change in this repo from commit to merged on main through the game test and the independent reviewers, without the owner. Use whenever work on a branch is done and should be merged.
---
# Land a pull request

The rules of who decides what are in `CONTRIBUTING.md` ("Merging without the owner").

1. Merge `origin/main` into the branch, run the static checks, commit, push, open the pull request.
2. `python scripts/gate.py sync`: settles what this change does not need. The rest is still to do. Run it again after every push.
3. `engineer-review`: start the `principal-engineer` agent with the pull request number and nothing about why you think the change is good. Do it before the game test, since a fix means testing again.
4. `game-test`: `python scripts/gate.py game`, in the background. It takes the keyboard, mouse and screen: outside the agreed hours, ask first or leave it for the night.
5. With that game still open: start `ux-director` (it films what changed), then `exploratory-tester`. One after the other: they share one game. Then the harness's `cleanup.py`.
6. A reviewer said no: fix it, push, sync, run `gate.py game` again if that left `game-test` open (the open game is the old version), and ask the same kind of reviewer again. No force pushes. Never record a verdict for a reviewer, and never argue one into a pass. Two reviewers want opposite things, or the same problem is back a third time: `gate.py hold` with the options.
7. All green: `gh pr merge --auto --merge`. Do not upload: the Workshop gets an update only when the owner asks for one (`docs/dev/release.md`). If `Contents/` changed, tell the owner that it is merged and not on the Workshop yet.
8. Send the owner the GIFs of changed animations. Put what only a person can judge in `docs/human-testing-queue.md` before the merge, not after.
9. Merged: save what is only in your worktree and still matters, then remove it from the main checkout with `git worktree remove <folder>`, never with `--force`. First look at `git status --ignored -uall` in it: notes or unmerged work there mean it stays, and you tell the owner. Nothing may still run in it or have it as its folder: git deletes half of it before it fails, and git commands in the rest act on the main checkout. If git reports an error, look at what is left and tell the owner. The weekly round removes the ones that were missed.

`owner` pending: tell the owner the one question and go on with other work. Only their yes in chat allows `gate.py record owner <commit> pass "<what they said yes to>"`, with their words on stdin, so that the next reviewer reads them on the pull request.
