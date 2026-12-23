"""The merge gate: records on GitHub, for one exact commit, what a pull request has passed. `main` requires all of CHECKS and the CI's `static`.
  python scripts/gate.py sync                                  settles every check that these changes do not need, or that passed before on the same files
  python scripts/gate.py game                                  the full game test (13 minutes, takes the keyboard and mouse), recorded; leaves the game open for the reviewers
  python scripts/gate.py record <check> pass|fail "<verdict>"  a reviewer's verdict; the review itself comes from stdin and goes on the pull request
  python scripts/gate.py hold "<question>"                     the owner has to decide: nothing merges until `record owner pass`, which needs their yes
  python scripts/gate.py show | selftest
Works on the pushed, clean HEAD of the pull request's branch. Two failed rounds of one review put the pull request on hold.
The statuses come from the owner's account, so this stops mistakes, not somebody who means to get around it."""
import json, os, pathlib, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
RULES = [".github", ".githooks", ".claude", "CLAUDE.md", "CONTRIBUTING.md", "scripts/gate.py", "scripts/upload.py", "docs/dev/style-guide.md"]
PAGE = ["workshop.txt", "preview.png"]
MEDIA = "Contents/mods/ImpracticalTransport/42/media"
LOOKS = [f"{MEDIA}/{folder}" for folder in ("AnimSets", "anims_X", "models_X", "textures", "clothing", "sound")]
CHECKS = {      # check: the files it is about. Its result stands for as long as they stay the same.
    "game-test": ["Contents", "scripts/smoke_test.py", "scripts/game.py", "scripts/smoke_bot.lua"],
    "engineer-review": ["."],
    "ux-review": LOOKS,
    "exploration": ["Contents"],
    "owner": RULES + PAGE,
}
COPIED, HELD = "Same files as ", "Held: "


def git(*args): return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()
def api(path, *args): return json.loads(subprocess.run(["gh", "api", f"repos/{{owner}}/{{repo}}/{path}", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True).stdout)


def is_about(check, changed):
    """Whether any of the changed files belongs to the check."""
    return any(path == "." or file == path or file.startswith(path + "/") for file in changed for path in CHECKS[check])


def files_of(check, commit): return git("ls-tree", commit, "--", *CHECKS[check])


def decide(check, changed, earlier):
    """(state, description) that sync gives a check, or None to leave it open. earlier: [(commit, whether its files are the same, its status or None)], newest first."""
    for commit, same, status in earlier:
        if not status: continue
        if status["description"].startswith(HELD): return "pending", status["description"]
        if same and status["state"] != "pending":
            text = status["description"]
            return status["state"], text if text.startswith(COPIED) else f"{COPIED}{commit[:7]}: {text}"
        break
    if not is_about(check, changed): return "success", "Not needed: no such files changed"
    if check == "owner": return "pending", "Changes the rules, the reviewers or the Workshop page: the owner decides"


def head():
    if git("status", "--porcelain"): sys.exit("commit first: the working tree is not clean")
    git("fetch", "origin")
    commit = git("rev-parse", "HEAD")
    if not git("branch", "-r", "--contains", commit): sys.exit("push first: GitHub does not know this commit")
    return commit


def branch_commits(): return git("rev-list", "--first-parent", "origin/main..HEAD").split()
def statuses(commit): return {s["context"]: s for s in api(f"commits/{commit}/status?per_page=100")["statuses"]}


def post(commit, check, state, description):
    api(f"statuses/{commit}", "-f", f"state={state}", "-f", f"context={check}", "-f", f"description={description[:140]}")
    print(f"{check}: {state}: {description}")


def comment(text): subprocess.run(["gh", "pr", "comment", "--body-file", "-"], cwd=ROOT, input=text, text=True, encoding="utf-8", check=True)


def sync():
    commit, known = head(), {}
    changed = git("diff", "--name-only", "origin/main...HEAD").splitlines()
    commits = branch_commits()
    for c in commits: known[c] = statuses(c)
    for check in CHECKS:
        if known.get(commit, {}).get(check, {}).get("state") in ("success", "failure"): continue
        result = decide(check, changed, [(c, files_of(check, c) == files_of(check, commit), known[c].get(check)) for c in commits])
        if result: post(commit, check, *result)
        else: print(f"{check}: still to do")


def hold(question): post(head(), "owner", "pending", HELD + question)


def record(check, verdict, summary, review=""):
    if check not in CHECKS or verdict not in ("pass", "fail"): sys.exit(__doc__)
    commit = head(); post(commit, check, "success" if verdict == "pass" else "failure", summary)
    if review.strip(): comment(f"**{check}: {verdict}** for {commit[:7]}, by the {check} agent (Claude)\n\n{review}")
    if verdict == "fail" and check != "game-test":
        rounds = sum(s["context"] == check and s["state"] == "failure" and not s["description"].startswith(COPIED) for c in branch_commits() for s in api(f"commits/{c}/statuses?per_page=100"))
        if rounds >= 2: hold(f"{check} failed {rounds} times, see the pull request")


def game_test():
    commit = head(); log = ROOT / "previews/gate" / f"{commit[:7]}.log"; log.parent.mkdir(parents=True, exist_ok=True)
    harness = pathlib.Path(os.environ.get("PZ_RL_REPO", r"C:\bench\project-zomboid-rl-based-players"))
    subprocess.run([sys.executable, harness / "scripts/cleanup.py"], cwd=harness, check=True)
    with open(log, "w", encoding="utf-8") as out:
        passed = subprocess.run([sys.executable, "-u", ROOT / "scripts/smoke_test.py", "play", "--keep", "--keys"], cwd=ROOT, stdout=out, stderr=subprocess.STDOUT).returncode == 0
    if git("rev-parse", "HEAD") != commit or git("status", "--porcelain"): sys.exit(f"not recorded: the files changed during the test, see {log}")
    lines = [l for l in log.read_text(encoding="utf-8", errors="replace").splitlines() if ":\\" not in l]      # no paths of this PC in public
    print("\n".join(lines[-15:]))
    record("game-test", "pass" if passed else "fail", lines[-1] if lines else "no output", "```\n" + "\n".join(lines[-40:]) + "\n```")
    sys.exit(not passed)


def selftest():
    lua, clip = f"{MEDIA}/lua/client/ImpracticalTransport.lua", f"{MEDIA}/anims_X/Bob/Bob_UniRide.X"
    ok, bad, held = ({"state": s, "description": d} for s, d in (("success", "fine"), ("failure", "no"), ("pending", HELD + "really?")))
    assert is_about("game-test", [lua]) and not is_about("game-test", ["README.md"]) and is_about("engineer-review", ["README.md"])
    assert is_about("ux-review", [clip]) and not is_about("ux-review", [lua])
    assert not is_about("owner", [".claudefoo", "docs/dev/journal.md"]) and is_about("owner", [".claude/agents/x.md"])
    assert decide("game-test", ["README.md"], [])[0] == "success" and decide("game-test", [lua], []) is None
    assert decide("owner", ["CLAUDE.md"], [])[0] == "pending"
    assert decide("game-test", [lua], [("b" * 40, True, None), ("a" * 40, True, ok)]) == ("success", COPIED + "aaaaaaa: fine")
    assert decide("game-test", [lua], [("a" * 40, False, ok)]) is None                                  # other files: test again
    assert decide("ux-review", [clip], [("a" * 40, True, bad)])[0] == "failure"                         # a failure cannot be pushed away
    assert decide("owner", ["README.md"], [("a" * 40, True, held)]) == ("pending", HELD + "really?")     # nor can a question
    assert decide("owner", ["CLAUDE.md"], [("b" * 40, True, ok), ("a" * 40, True, held)])[0] == "success"  # the owner answered
    print("gate selftest ok")


if __name__ == "__main__":
    match sys.argv[1:]:
        case ["sync"]: sync()
        case ["game"]: game_test()
        case ["record", check, verdict, summary]: record(check, verdict, summary, "" if sys.stdin.isatty() else sys.stdin.read())
        case ["hold", question]: hold(question)
        case ["show"]:
            for check, status in statuses(head()).items(): print(f"{check}: {status['state']}: {status['description']}")
        case ["selftest"]: selftest()
        case _: sys.exit(__doc__)
