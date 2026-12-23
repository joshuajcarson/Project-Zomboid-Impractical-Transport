"""Uploads the mod to its Steam Workshop item with SteamCMD, from a clean and up-to-date main:
  python scripts/upload.py <Steam account name> "<change note>"
Log in once by hand first (`steamcmd`, then `login <account>`): SteamCMD remembers it. This script never sees a password and stops if one is needed.
Tags the commit workshop-<date>-<time>, so a bad release can be undone (CONTRIBUTING.md). Sends the mod files and the change note only; the page's title, description, picture, tags and visibility stay as they are."""
import os, pathlib, subprocess, sys, time

ROOT = pathlib.Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "dist" / "ImpracticalTransport"
STEAMCMD = pathlib.Path(os.environ["LOCALAPPDATA"]) / "steamcmd" / "steamcmd.exe"
APP = 108600      # Project Zomboid

if len(sys.argv) != 3 or '"' in sys.argv[2]: sys.exit(__doc__)
account, note = sys.argv[1:]
git = lambda *args: subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
git("fetch", "origin", "main")
if git("status", "--porcelain") or git("rev-parse", "HEAD") != git("rev-parse", "origin/main"): sys.exit("not uploading: this is not a clean, up-to-date main")
subprocess.run([sys.executable, ROOT / "scripts/package.py"], check=True)

item = next(line[3:].strip() for line in (ROOT / "workshop.txt").read_text(encoding="utf-8").splitlines() if line.startswith("id="))
vdf = ROOT / "dist" / "workshop.vdf"
values = {"appid": APP, "publishedfileid": item, "contentfolder": (PACKAGE / "Contents").as_posix(), "changenote": note}
vdf.write_text('"workshopitem"\n{\n' + "".join(f'\t"{key}" "{value}"\n' for key, value in values.items()) + "}\n", encoding="utf-8")
run = subprocess.run([STEAMCMD, "+@NoPromptForPassword", "1", "+login", account, "+workshop_build_item", vdf, "+quit"], stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace")
print(run.stdout[-2000:])
if "Success." not in run.stdout: sys.exit("the upload did not finish; if SteamCMD wants a password, log in by hand once and run this again")
tag = time.strftime("workshop-%Y%m%d-%H%M"); git("tag", tag); git("push", "origin", tag)
print(f"uploaded {tag} {git('rev-parse', '--short', 'HEAD')}: https://steamcommunity.com/sharedfiles/filedetails/?id={item}")
