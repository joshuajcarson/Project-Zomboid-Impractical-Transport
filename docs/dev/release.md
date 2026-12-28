# Releasing to the Steam Workshop

An ordinary upload after a merge is step 7 of the skill `land-pr` ("Upload" below). The rest is for a new page text, picture or visibility, which the owner decides.

## Before
1. Re-read the Indie Stone [Terms](https://projectzomboid.com/blog/support/terms-conditions/) and [Modding Policy](https://projectzomboid.com/blog/modding-policy/) (NOTICE.md records the dates last checked: Terms 2022-10-06, Policy 2022-04-10). If either date changed, re-check NOTICE.md and `workshop.txt`'s credit line.
2. `python scripts/smoke_test.py static` and, since `Contents/` is what ships, the full `python scripts/smoke_test.py play` (see CONTRIBUTING.md). Before the page goes public the owner also closes the `needs-human-test` issues of the release; an ordinary upload does not wait for them.
3. If the art changed: `python tools/make_preview.py` (writes `preview.png` and `42/poster.png`).

## Build the folder
`python scripts/package.py` builds `dist/ImpracticalTransport` (git-ignored) from tracked files only and lists what it contains: `workshop.txt`, `preview.png` (256x256), `Contents/mods/ImpracticalTransport/{42,common}`. It refuses to build if `scripts/check_assets.py` finds a game-asset-shaped file that is not in `scripts/asset_allowlist.txt`.

## Upload (after a PR that changed `Contents/` is merged)
From an up-to-date `main`: `python scripts/upload.py <Steam account name> "<what changed>"`. It builds the package and sends the mod files with SteamCMD; the page's text, pictures, tags and visibility stay as they are. The owner logs in to SteamCMD by hand once (`steamcmd`, then `login <account>`), and again when the script says so. Never put the account name or a password in the repo.

## Upload by hand (page text, pictures, tags or visibility)
The public page (text, pictures, Steam's limits) is in [workshop-page.md](workshop-page.md).
1. Copy `dist/ImpracticalTransport` into `%USERPROFILE%\Zomboid\Workshop\` (so `...\Workshop\ImpracticalTransport\workshop.txt` exists). Do not edit it in place; rebuild instead.
2. Start the game (Steam running, logged in), Main Menu > Workshop > Create/Update Item, pick `ImpracticalTransport`, check the preview and description, accept the Steam Workshop legal agreement (first upload only), Upload.
3. `workshop.txt` holds the item's `id=` (3861038810, first uploaded 2026-12-22), so an upload updates that item, and `visibility=public` (since 2026-12-27). The live preview is a GIF sent with SteamCMD (`previewfile`); the game's uploader would replace it with `preview.png`, so change text and pictures on Steam's website instead and copy the text back into `workshop.txt`. If you change title, tags or visibility in the game's upload screen, copy them back from `Zomboid\Workshop\ImpracticalTransport\workshop.txt`.
4. Subscribe from another Steam account or a clean profile and start a game to confirm the mod loads.

## A later GitHub Action
Only a sketch, nothing is set up. The upload needs SteamCMD (`workshop_build_item`) with a Steam account, and the game's own uploader cannot run on a runner. That means Steam credentials (and a Steam Guard bypass or a dedicated account without 2FA) stored as repository secrets. Risk: a leaked or abused secret lets anyone publish to the Workshop item and possibly lock the account. If done: a dedicated Steam account that owns nothing else, secrets only in a protected `release` environment with required reviewer, triggered by a tag, running `package.py` first. Until then `scripts/upload.py` runs on the PC that is logged in to SteamCMD.
