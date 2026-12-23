---
name: maintenance
description: The weekly round for this repo - does the mod still work on the installed Zomboid build, is the repo tidy, what should be automated. Use for the scheduled weekly run or when Zomboid has updated.
---
# Weekly round

Check the weekly usage limit first (the owner's rule: nothing new from 90%). Stop if somebody is using the PC or another game test is running.

1. **Zomboid.** On an up-to-date `main` in its own worktree: the harness's `cleanup.py`, then `python scripts/smoke_test.py play --keep --keys`. Its first lines name the game build and whether it changed. On a failure find out whether the game, the harness or the mod changed; an update's own notes and the game's Lua say what moved. Fix it on a branch and use `land-pr`, or open an issue with the build number and the log lines.
2. **Exploration.** With that game open, one round of the `exploratory-tester` on what has been explored least (see its earlier comments on pull requests). It records nothing here: findings become issues. Then `cleanup.py`.
3. **Tidiness.** The `principal-engineer` reads the whole repo, not a diff, and records nothing: what has no purpose, what is done twice, docs that are no longer true, steps done by hand that a script or skill should do.
4. Fix the best one to three findings as small pull requests (`land-pr`); the rest become issues, unless there is one already.
5. **The owner's queue.** Drop rows of `docs/human-testing-queue.md` that no longer apply, keep it in order of importance, at most about ten rows that matter now. Never fill in a result.
6. **The PC.** `python scripts/pc.py`: memory, disk, the biggest programs, test programs left running, which worktrees can go. Compare with the numbers of the last round in the journal and write this round's there. Leftover test games: `cleanup.py`, unless another session's test is running. Then `python scripts/pc.py clean` from the main checkout; tell the owner what it kept and why. Everything else you only report: never stop a program this project did not start, and delete nothing that `clean` keeps, nor anything outside this project, without the owner's yes.
7. Tell the owner in a few lines: works on build X or not, what merged, what waits for them, what on the PC grows or was left behind.
