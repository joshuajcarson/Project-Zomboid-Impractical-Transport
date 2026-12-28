# Working on this repo

Flow: branch from `main` (`claude/...` or `feature/...`), commit small verified steps, push, open a pull request into `main`. It merges once every check is green (below).

One-time setup per clone: `pip install -r requirements-dev.txt` (lupa, an embedded Lua 5.1, for the Lua syntax check) and `git config core.hooksPath .githooks` (a pre-push hook that runs the same checks as CI, so a failing push is stopped locally).

Before every push
1. `python scripts/smoke_test.py static` (it runs `scripts/check_repo.py` too; seconds; CI runs the same on the pull request, and the pre-push hook runs them automatically).
2. After a merge start the next branch from the new `main`, so history does not fork again.

## Merging without the owner
`main` takes only pull requests with these checks green, for admins too. Apart from `static` (CI) they run on the PC that has the game and are recorded on the commit with `scripts/gate.py`; the skill `land-pr` has the steps.

| Check | Needed when these change | Who |
|---|---|---|
| `static` | always | CI |
| `engineer-review` | always | agent `principal-engineer` |
| `game-test` | `Contents/`, the test itself and what it uses | `gate.py game` (13 minutes, takes keyboard, mouse and screen) |
| `ux-review` | clips, nodes, models, textures, sounds, item scripts | agent `ux-director`, by `docs/dev/style-guide.md` |
| `exploration` | `Contents/` | agent `exploratory-tester` |
| `owner` | the rules, the reviewers, the style guide, the Workshop page; or any pull request put on hold | the owner |

- **Merges by itself:** fixes, tests, docs, tuning, clips, new features. What only a person can judge goes into `docs/human-testing-queue.md` and does not stop the merge.
- **Waits for the owner:** every upload to the Workshop (players get each one as an update, so changes are collected and go out together when the owner asks), its visibility or page, anything that could lose players' saved data, new permissions or accounts, and these rules and the reviewers. A failed review alone does not: the change is fixed until the same kind of reviewer passes it, unless the reviews are stuck (below).
- **Also waits for the owner,** put on hold with `gate.py hold "<question>"` by the reviewer or the author, whoever sees it first. The reviewer still records the fail; after the owner's yes that point no longer blocks:
  1. It goes against something the owner has said (`docs/dev/style-guide.md`, the journal, an issue).
  2. It weakens the checks to get a change through: a test removed or loosened, a reviewer skipped. Changing a test because the behaviour it describes was meant to change is not that.
  3. The reviews are stuck: two reviewers want opposite things, or the same problem comes back a third time. The question names the options, not only the change.
- A result stands as long as the files it is about stay the same, so a docs change does not repeat the game test. A failure stands the same way.
- The one who wrote a change never records a reviewer's verdict.

**Undo a release:** every upload is a tag `workshop-<date>-<time>`. `git revert -m 1 <merge commit>` on a branch, land it, upload again (the owner's word, as for every upload). The mod's files go back; players' saves are not touched.

Generated files: everything in `Contents/.../anims_X`, `models_X` and the model textures and icons comes from the scripts in `tools/blender/` (Blender 4.1 or later, headless), and the anim nodes in `AnimSets/player` from `tools/make_gait_nodes.py`. Change the script and regenerate, never edit the output. The `.X` files are marked generated in `.gitattributes` (collapsed diffs, conflicts take the regenerated copy). The repo is a few MB, so no Git LFS is used; revisit only if it passes ~100 MB.

Never commit: `previews/` (screenshots and bursts, git-ignored), game files, anything copied from the Project Zomboid install.
