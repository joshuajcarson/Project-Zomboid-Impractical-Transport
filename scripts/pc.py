"""Keeps the game tests from using up the PC's memory, and shows what is left running.
  python scripts/pc.py            memory, disk, the biggest programs, test programs still running, worktrees whose work is merged. Stops and deletes nothing.
  python scripts/pc.py watch      closes the test games (only those) when memory runs low, and ends when they are gone. Every game test starts one by itself.
Memory here is what Windows can still promise to programs (RAM and page file): when that is gone, programs die or the whole PC stands still."""
import ctypes, os, pathlib, shutil, subprocess, sys, time
from game import ROOT, RL

NEEDED = 14      # GB free before a server and a client start; a second client needs about 20 in all
LOWEST = 3       # GB free at which the games are closed
NOTE = ROOT / "previews/low-memory.txt"      # why the games disappeared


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
    NOTE.unlink(missing_ok=True)
    subprocess.Popen([sys.executable, __file__, "watch"], cwd=ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)      # no output: it would keep the caller's pipe open


def watch(every=1, look=60):
    looked = time.time()
    while True:
        time.sleep(every); left = free()
        if left < LOWEST:
            NOTE.parent.mkdir(exist_ok=True); NOTE.write_text(f"{time.strftime('%Y-%m-%d %H:%M:%S')}: {left:.1f} GB of memory free, the test games were closed\n", encoding="utf-8")
            cleanup(); return
        if time.time() - looked > look:
            looked = time.time()
            if cleanup("--check").returncode == 0: return


def report():
    m, disk = memory(), shutil.disk_usage(ROOT); gb = lambda n: f"{n / 2 ** 30:.0f}"
    print(f"memory: {gb(m.all_free)} of {gb(m.all)} GB free; RAM: {gb(m.ram_free)} of {gb(m.ram)} GB free; disk: {gb(disk.free)} of {gb(disk.total)} GB free")
    print("biggest programs (GB, how many, since):")
    print(subprocess.run(["powershell", "-NoProfile", "-Command", "Get-Process | Group-Object ProcessName | ForEach-Object { [pscustomobject]@{ n = $_.Name; c = $_.Count; "
        "g = ($_.Group | Measure-Object PrivateMemorySize64 -Sum).Sum / 1GB; s = ($_.Group | ForEach-Object { try { $_.StartTime } catch {} } | Sort-Object | Select-Object -First 1) } } | "
        "Sort-Object g -Descending | Select-Object -First 8 | ForEach-Object { '  {0:n1} {1} x{2} {3:yyyy-MM-dd HH:mm}' -f $_.g, $_.n, $_.c, $_.s }"], capture_output=True, text=True, check=True).stdout.rstrip())
    print("test programs:", cleanup("--check").stdout.strip())
    git = lambda *args: subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    git("fetch", "-q", "origin", "main")
    for tree in git("worktree", "list", "--porcelain").strip().split("\n\n")[1:]:      # the first one is the main checkout
        about = dict(line.partition(" ")[::2] for line in tree.splitlines()); folder = pathlib.Path(about["worktree"])
        if not folder.exists(): print("worktree without its folder:", folder.name); continue
        size = sum(os.lstat(pathlib.Path(at, f)).st_size for at, _, files in os.walk(folder) for f in files) / 2 ** 20
        merged = not git("rev-list", "-1", f"origin/main..{about['HEAD']}")
        dirty = subprocess.run(["git", "status", "--porcelain"], cwd=folder, capture_output=True, text=True).stdout.strip()
        print(f"worktree {folder.name}: {size:.0f} MB, {'merged' if merged else 'NOT merged'}{', uncommitted files' if dirty else ''}")


if __name__ == "__main__":
    if sys.argv[1:] == ["watch"]: watch()
    elif not sys.argv[1:]: report()
    else: print(__doc__)
