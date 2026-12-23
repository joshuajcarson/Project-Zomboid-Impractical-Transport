# Working agreement for Claude in this repo

- Read `CONTRIBUTING.md` first (branch, checks, PR flow) and `docs/dev/journal.md` for the history and decisions. How the mod works: `docs/dev/architecture.md`.
- Tasks, bugs and ideas live in **GitHub issues** (`gh issue list`), not in the README. When you start one, comment or reference it in commits (`refs #n`); close it from the PR (`Closes #n`). New ideas found while working become issues with a label (`transport`, `design`, `tooling`, `needs-human-test`).
- A human test is an issue labelled `needs-human-test` (or a row in `docs/human-testing-queue.md`); do not mark it done yourself.
- Before every push: `python scripts/smoke_test.py static` (the pre-push hook runs it).
- Finished work lands through the skill `land-pr`: independent reviewers, the game test, then it merges by itself. What still waits for the owner is in `CONTRIBUTING.md`. Decide the rest yourself and note why in the journal; taste goes by `docs/dev/style-guide.md`. When the owner says how something looks or feels, add it there.
- Never edit generated files: `.X` files come from `tools/blender/`, anim nodes (`AnimSets/player`) from `tools/make_gait_nodes.py`. Never commit `previews/` or anything copied from the game install.
- New live test helpers are written on `scripts/game.py`, new clips on `tools/blender/rig.py`; the table of helpers is in `docs/dev/architecture.md`. A one-off probe stays out of the repo.
- Never leave resume state only in your head: put it in `docs/dev/journal.md` before stopping.
