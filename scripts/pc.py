"""Keeps the game tests from using up the PC's memory, and shows what is left running.
  python scripts/pc.py            memory, disk, the biggest programs, test programs still running, which worktrees can go. Stops and deletes nothing.
  python scripts/pc.py watch      closes the test games when memory runs low (everything the harness's cleanup.py counts as its own), and ends when they are gone. Every game test starts one by itself.
  python scripts/pc.py clean      deletes worktrees whose work is in main, unused for two days and without files that may be nowhere else, and the main checkout's test pictures older than two weeks
Memory here is what Windows can still promise to programs (RAM and page file): when that is gone, programs die or the whole PC stands still."""
import ctypes, os, pathlib, re, shutil, subprocess, sys, tempfile, time
from game import ROOT, RL

NEEDED = 20      # GB free before a server and a client start: they take about 14, LOWEST has to stay, and some room. A second client brings them to about 23 and is not checked
LOWEST = 3       # GB free at which the games are closed
NOTE = ROOT / "previews/low-memory.txt"      # why the games disappeared
REMADE = re.compile(r'!! "?(previews/(.*\.(png|gif|log)|low-memory\.txt)|(.*/)?__pycache__/.*\.pyc)"?')      # files that git ignores and nobody misses. Anything else it ignores, such as handoffs/, may exist only there
LATEST = pathlib.Path(tempfile.gettempdir()) / "impractical-transport-watch.txt"


class Memory(ctypes.Structure):
    _fields_ = [("size", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(name, ctypes.c_ulonglong) for name in ("ram", "ram_free", "all", "all_free", "virtual", "virtual_free", "extended")]


def memory():
    m = Memory(); m.size = ctypes.sizeof(m)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)): raise ctypes.WinError()
    return m


def free(): return memory().all_free / 2 ** 30
def cleanup(*args): return subprocess.run([sys.executable, str(RL / "scripts/cleanup.py"), *args], cwd=RL, capture_output=True, text=True)      # it knows the test games from other programs


def start_watch():
    """Stops the test if there is too little memory for it; otherwise leaves a watch running that outlives the test, for as long as the games are open."""
    if free() < NEEDED: sys.exit(f"FAIL only {free():.0f} GB of memory free, a game test needs {NEEDED}: see `python scripts/pc.py`")
    subprocess.Popen([sys.executable, __file__, "watch"], cwd=RL, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)      # no output: it would keep the caller's pipe open; not in ROOT: a worktree in use cannot be removed


def watch(every=1, look=60):
    """One at a time: the newest watch writes its number into LATEST, and an older one that sees another number ends."""
    me, looked, quiet = str(os.getpid()), time.time(), 0
    LATEST.write_text(me)
    while not LATEST.exists() or LATEST.read_text() == me:
        left = free()
        if left < LOWEST:
            NOTE.parent.mkdir(exist_ok=True); NOTE.write_text(f"{time.strftime('%Y-%m-%d %H:%M:%S')}: only {left:.1f} GB of memory free, so the test games were closed\n", encoding="utf-8")
            if cleanup().returncode == 0: return
        if time.time() - looked > look:
            looked = time.time(); quiet = quiet + 1 if cleanup("--check").returncode == 0 else 0
            if quiet == 2: return      # twice: cleanup.py also finds nothing when its question to Windows fails
        time.sleep(every)


def why_gone(since):
    """The note of a watch that closed the games after `since`, or nothing."""
    return NOTE.read_text(encoding="utf-8") if NOTE.exists() and NOTE.stat().st_mtime >= since else ""


def selftest():
    """The watch with stand-ins for the memory, the clock's pace and cleanup.py: it stops programs, so it must stop at the right moment."""
    global NOTE, LATEST, free, cleanup
    real, calls = (NOTE, LATEST, free, cleanup), []
    def run(memory, codes, meanwhile=lambda: None, look=0.002):
        calls.clear(); left = iter(codes)
        globals().update(free=lambda: memory, cleanup=lambda *args: (calls.append(args), meanwhile(), subprocess.CompletedProcess(args, next(left)))[2])
        watch(0.001, look); return calls
    with tempfile.TemporaryDirectory() as folder:
        NOTE, LATEST = pathlib.Path(folder) / "note", pathlib.Path(folder) / "latest"
        try:
            assert run(20, [1, 0, 1, 0, 0]) == [("--check",)] * 5 and not why_gone(0)      # ends after two quiet looks in a row
            assert run(20, [1], lambda: LATEST.write_text("another")) == [("--check",)]      # a newer watch took over
            assert run(1, [1, 0], look=60) == [(), ()] and "1.0 GB" in why_gone(0)      # tries again until everything is closed
            assert not why_gone(time.time() + 9)      # an old note explains nothing
            try: start_watch()
            except SystemExit as stop: assert "only 1 GB" in str(stop)
            else: raise AssertionError("a test started without memory")
        finally: NOTE, LATEST, free, cleanup = real
        old, new, notes = files = [pathlib.Path(folder) / name for name in ("old.png", "new.png", "old.txt")]
        for f in files: f.touch()
        for f in (old, notes): os.utime(f, (0, 0))
        assert old_films(pathlib.Path(folder)) == [old]
    assert not why_keep("", ["!! previews/a.png", '!! "previews/a b.png"', "!! previews/low-memory.txt", "!! scripts/__pycache__/pc.pyc"], 3)
    assert all((why_keep("abc", [], 9), why_keep("", ["?? new.png"], 9), why_keep("", [" M a.py"], 9), why_keep("", ["!! handoffs/a.md"], 9), why_keep("", ["!! handoffs/a.png"], 9), why_keep("", ["!! dist/previews/a.png"], 9), why_keep("", [], 0)))


def report():
    m, disk = memory(), shutil.disk_usage(ROOT); gb = lambda n: f"{n / 2 ** 30:.0f}"
    print(f"memory: {gb(m.all_free)} of {gb(m.all)} GB free; RAM: {gb(m.ram_free)} of {gb(m.ram)} GB free; disk: {gb(disk.free)} of {gb(disk.total)} GB free")
    print("biggest programs (GB of their own, how many, since; the test games use several GB more of shared memory):")
    print(subprocess.run(["powershell", "-NoProfile", "-Command", "Get-Process | Group-Object ProcessName | ForEach-Object { [pscustomobject]@{ n = $_.Name; c = $_.Count; "
        "g = ($_.Group | Measure-Object PrivateMemorySize64 -Sum).Sum / 1GB; s = ($_.Group | ForEach-Object { try { $_.StartTime } catch {} } | Sort-Object | Select-Object -First 1) } } | "
        "Sort-Object g -Descending | Select-Object -First 8 | ForEach-Object { '  {0:n1} {1} x{2} {3:yyyy-MM-dd HH:mm}' -f $_.g, $_.n, $_.c, $_.s }"], capture_output=True, text=True, check=True).stdout.rstrip())
    print("test programs:", cleanup("--check").stdout.strip())
    for folder, why in worktrees():
        size = sum(f.lstat().st_size for at, _, files in os.walk(folder) for f in (pathlib.Path(at, name) for name in files) if f.exists()) / 2 ** 20
        print(f"worktree {folder.name}: {size:.0f} MB, {'stays: ' + why if why else 'can go'}")


def git(*args, at=ROOT): return subprocess.run(["git", *args], cwd=at, capture_output=True, text=True, encoding="utf-8", check=True).stdout


def why_keep(unmerged, status, idle_days):
    """Why a worktree has to stay, or nothing. status: `git status --porcelain --ignored -uall`, one line for each file."""
    if unmerged: return "not merged"
    only_here = [line[3:] for line in status if not REMADE.fullmatch(line)]
    if only_here: return f"{len(only_here)} files that may be nowhere else, such as {only_here[0]}"
    if idle_days < 2: return "used in the last two days"      # a new one without a commit looks merged too


def worktrees():
    """(folder, why it has to stay or nothing) for every worktree but the main checkout, which git lists first."""
    git("fetch", "-q", "origin", "main")
    for tree in git("worktree", "list", "--porcelain").strip().split("\n\n")[1:]:
        about = dict(line.partition(" ")[::2] for line in tree.splitlines()); folder = pathlib.Path(about["worktree"])
        if not folder.exists(): print("worktree without its folder:", folder.name); continue
        used = max(f.stat().st_mtime for f in [pathlib.Path(git("rev-parse", "--absolute-git-dir", at=folder).strip(), "logs/HEAD"), *folder.rglob("*")] if f.is_file())      # its last commit, or the newest film or log
        yield folder, "locked" if "locked" in about else "this command runs in it" if folder.samefile(ROOT) else why_keep(git("rev-list", "-1", f"origin/main..{about['HEAD']}"), git("status", "--porcelain", "--ignored", "-uall", at=folder).splitlines(), (time.time() - used) / 86400)


def old_films(folder): return [f for f in folder.rglob("*") if f.suffix in (".png", ".gif") and time.time() - f.stat().st_mtime > 14 * 86400]


def clean():
    for folder, why in worktrees():
        if why: print(f"kept {folder.name}: {why}"); continue
        try: away = folder.rename(folder.with_name(folder.name + "-going")); away.rename(folder)      # Windows refuses while a program is in it; git would delete half of it and then fail
        except OSError: print(f"kept {folder.name}: in use"); continue
        done = subprocess.run(["git", "worktree", "remove", str(folder)], cwd=ROOT, capture_output=True, text=True)      # without --force git also refuses changed and new files
        print("removed" if done.returncode == 0 else "NOT removed", folder.name, done.stderr.strip())
    films = old_films(pathlib.Path(git("worktree", "list", "--porcelain").splitlines()[0].partition(" ")[2]) / "previews")
    for film in films: film.unlink()
    print(f"deleted {len(films)} test pictures older than two weeks")


if __name__ == "__main__":
    if sys.argv[1:] == ["watch"]: watch()
    elif sys.argv[1:] == ["clean"]: clean()
    elif not sys.argv[1:]: report()
    else: print(__doc__)
