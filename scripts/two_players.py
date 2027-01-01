"""Two players on one PC: what each sees of the other. Needs the game that `python scripts/smoke_test.py play --keep` left open, and some 6 GB of free memory for a second client.
  python scripts/two_players.py [push] [icon] [aim] [zombie]      those checks, all without a name; zombie comes last, it costs the first player's life
The second client stays open: run it again for more, and close everything as after the game test."""
import contextlib, ctypes, math, os, re, shutil, subprocess, sys, time
from ctypes import wintypes
from PIL import Image
import game, shoot, smoke_test

FRIEND, CLIENT2 = "Friend1", game.PREVIEWS / "client2"
WINDOWS = CLIENT2 / "windows.txt"
u, gdi = ctypes.windll.user32, ctypes.windll.gdi32
for function in (u.GetDC, gdi.CreateCompatibleDC, gdi.CreateCompatibleBitmap, gdi.SelectObject): function.restype = ctypes.c_void_p


def fail(why): sys.exit(f"FAIL {why}")


def windows():
    found = []
    @ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    def each(h, _):
        title = ctypes.create_unicode_buffer(99); u.GetWindowTextW(h, title, 99)
        if title.value == "Project Zomboid": found.append(h)
        return True
    u.EnumWindows(each, 0); return found


@contextlib.contextmanager
def friend():
    """Every helper of game.py and shoot.py talks to the second player meanwhile."""
    was = game.USER, game.CLIENT, shoot.window
    game.USER, game.CLIENT, shoot.window = FRIEND, CLIENT2, lambda: int(WINDOWS.read_text().split()[1])
    try: yield
    finally: game.USER, game.CLIENT, shoot.window = was


def join():
    """Starts the second client, unless it is there already."""
    if WINDOWS.exists() and {int(h) for h in WINDOWS.read_text().split()} == set(windows()): print("second player: still there"); return
    from pzrl.launcher import _ps
    first = windows(); len(first) == 1 or fail(f"{len(first)} game windows are open instead of one")
    shutil.rmtree(CLIENT2, ignore_errors=True); (CLIENT2 / "Lua").mkdir(parents=True)
    shutil.copytree(game.CLIENT / "mods", CLIENT2 / "mods"); shutil.copy(game.CLIENT / "options.ini", CLIENT2)
    if (game.CLIENT / "Lua/rl_bot_cfg.txt").exists(): shutil.copy(game.CLIENT / "Lua/rl_bot_cfg.txt", CLIENT2 / "Lua")
    client = _ps(["-File", str(game.RL / "scripts/start-client.ps1"), "-Small", "-User", FRIEND, "-Pass", FRIEND, "-Hash", "0"], stdout=open(CLIENT2 / "client.log", "wb"), stderr=subprocess.STDOUT,
        env=dict(os.environ, PZ_RL_CLIENT_CACHE=str(CLIENT2), RL_AGENT_JAR=str(game.RL / "agent/rl-agent-client.jar")))
    deadline = time.time() + 600
    with friend():
        while True:
            try: game.pos(); break
            except (StopIteration, TimeoutError): client.poll() is None and time.time() < deadline or fail("the second player did not get into the world")
        WINDOWS.write_text(f"{first[0]} {next(h for h in windows() if h not in first)}")
        time.sleep(20); game.load_bot(); game.bot("god", 1); game.server("admin", FRIEND); game.bot("smokecalm", 1); game.teleport("dirt_field"); game.dress()
    print("second player: joined")


def picture(h):
    """A window as it paints itself, also while another covers it."""
    r = wintypes.RECT(); u.GetClientRect(h, ctypes.byref(r)); w, tall = r.right, r.bottom
    dc = u.GetDC(wintypes.HWND(h)); memory = gdi.CreateCompatibleDC(ctypes.c_void_p(dc)); bitmap = gdi.CreateCompatibleBitmap(ctypes.c_void_p(dc), w, tall); gdi.SelectObject(ctypes.c_void_p(memory), ctypes.c_void_p(bitmap))
    u.PrintWindow(wintypes.HWND(h), ctypes.c_void_p(memory), 3)      # PW_CLIENTONLY | PW_RENDERFULLCONTENT
    header = (ctypes.c_uint32 * 10)(40, w, 2 ** 32 - tall, 1 | 32 << 16, 0, 0, 0, 0, 0, 0); pixels = ctypes.create_string_buffer(w * tall * 4)
    gdi.GetDIBits(ctypes.c_void_p(memory), ctypes.c_void_p(bitmap), 0, tall, pixels, header, 0)
    gdi.DeleteObject(ctypes.c_void_p(bitmap)); gdi.DeleteDC(ctypes.c_void_p(memory)); u.ReleaseDC(wintypes.HWND(h), ctypes.c_void_p(dc))
    return Image.frombuffer("RGB", (w, tall), pixels, "raw", "BGRX", 0, 1)


def film_both(name, pictures, fps, half=230):
    """Both windows at the same moments, the first player's on top: previews/two/<name>.png and .gif."""
    first, second = map(int, WINDOWS.read_text().split()); taken, start = [], time.time()
    for i in range(pictures): time.sleep(max(0, start + i / fps - time.time())); taken.append((picture(first), picture(second)))
    rate = pictures / (time.time() - start)
    def middle(image): x, y = image.width // 2, image.height // 2; return image.crop((x - half, y - half, x + half, y + half)).resize((360, 360))
    pages = []
    for pair in taken:
        page = Image.new("RGB", (360, 724)); [page.paste(middle(image), (0, i * 364)) for i, image in enumerate(pair)]; pages.append(page)
    folder = game.PREVIEWS / "two"; folder.mkdir(parents=True, exist_ok=True); columns = 8; shown = pages[::max(1, len(pages) // 24)]
    sheet = Image.new("RGB", (180 * columns, 362 * -(-len(shown) // columns)))
    for i, page in enumerate(shown): sheet.paste(page.resize((180, 362)), (i % columns * 180, i // columns * 362))
    sheet.save(folder / f"{name}.png"); pages[0].save(folder / f"{name}.gif", save_all=True, append_images=pages[1:], duration=int(1000 / rate), loop=0); print(f"film previews/two/{name}.png, {rate:.0f} pictures a second")


def peer(name): return game.bot("smokepeer", name)


def check_push():
    """Running pushes from standing: none may break off right at its start."""
    me, lasted = game.USER, []
    game.teleport("dirt_field")
    with game.riding("Tricycle"):
        for n in range(20):
            way = 1 if n % 2 == 0 else -1
            x, y = (math.floor(game.pos()[axis]) + 0.5 for axis in "xy"); game.bot("goto", x + way, y); time.sleep(5); game.stop(); game.bot("smokeface", 5 * way, 0); time.sleep(2); game.bot("smokeaside", (0, 0.4, -0.4)[n % 3]); time.sleep(1); x = game.pos()["x"]; start = len(game.log())      # walks end in the middle of a square: the friend comes up straight behind the rider, or 0.4 tiles to one side
            with friend(): game.bot("tp", x - 5 * way, y); time.sleep(4); game.bot("goto", x - 3 * way, y); time.sleep(2); game.bot("smokegait", "run"); game.bot("goto", x + 12 * way, y)
            if n == 0: time.sleep(1); film_both("push", 40, 8)
            time.sleep(6)
            with friend(): game.bot("stop"); game.bot("smokegait", "walk")
            time.sleep(2.5); told = [(int(h) * 3600 + int(m) * 60 + float(s), gait) for h, m, s, gait in re.findall(r"(\d+):(\d+):([\d.]+)\].*?ImpracticalTransport pushed (\w+)", game.log()[start:])]
            begun, ended = next((t for t, gait in told if gait != "nil"), None), [t for t, gait in told if gait == "nil"]
            lasted.append(ended[0] - begun if begun and ended else None)
    pushes = [s for s in lasted if s is not None]; print("pushes lasted:", " ".join("-" if s is None else f"{s:.1f}" for s in lasted), "s")
    len(pushes) >= 15 or fail(f"only {len(pushes)} of 20 pushes began: nothing is tested")
    min(pushes) > 1 or fail(f"{sum(s <= 1 for s in pushes)} of {len(pushes)} pushes broke off within a second")


def check_icon():
    """A ride the server adds to a window that is open has the icon of its look from the start."""
    wrong = []
    for item in ("PogoStick", "Tricycle", "Unicycle"):
        for _ in range(4): game.give(item)
        listed, right = game.bot("smokelooks", item, "as listed"), game.bot("smokelooks", item); game.take(item)
        if listed != right: wrong.append(f"{listed} should be {right}")
    wrong and fail(f"new rides show another look's icon: {wrong}")
    print("icons of new rides: right")


def check_aim():
    """Aiming on stilts: the friend sees the rider stay up on the poles."""
    me = game.USER; game.teleport("dirt_field"); p = game.pos()
    with friend(): game.bot("tp", f"{p['x'] + 2:.1f}", f"{p['y']:.1f}"); time.sleep(5)
    with game.riding("Stilts"):
        for thing, hand in (("BaseballBat", None), ("HuntingKnife", None), ("HandTorch", "left")):
            game.chat(f'/additem "{me}" Base.{thing}'); time.sleep(2); game.bot("smokeequipaction", thing, *([hand] if hand else [])); time.sleep(4)
            with game.aiming():
                time.sleep(1); mine = game.bot("smokewhere")
                with friend(): theirs = [(time.sleep(0.5), peer(me))[1] for _ in range(6)]
                film_both(f"aim_{thing}", 8, 4)
            time.sleep(2)
            with friend(): after = peer(me)
            print(thing, "| own:", "+".join(re.findall(r"Node: (\S+)", mine)), "| friend sees:", theirs[-1], "| afterwards:", after)
            all("stilts" in seen.split(" state=")[0] for seen in theirs + [after]) or fail(f"with {thing} in hand the friend does not see the rider up on the stilts: {theirs} / {after}")
            game.bot("smokeunequipaction"); time.sleep(3); game.chat(f"/removeitem Base.{thing} 0"); time.sleep(1)


def check_zombie():
    """A zombie on stilts falls at a doorway on both screens."""
    with friend(): game.teleport("carpet"); game.bot("tp", 7921.5, 11457.5)
    smoke_test.make_zombie(); time.sleep(25)
    (x, y) = smoke_test.DOOR
    with friend(): "ours=1" in game.bot("smokezombie") or fail("the friend does not see the zombie's stilts")
    game.bot("smokezombie", x, y - 4); seen, end = {game.USER: [], FRIEND: []}, time.time() + 25
    while time.time() < end:
        seen[game.USER].append(game.bot("smokezombie"))
        with friend(): seen[FRIEND].append(game.bot("smokezombie"))
    for who, states in seen.items(): print(who, "sees:", " > ".join(dict.fromkeys(re.search(r"nodes=(\S*)", s)[1] for s in states if "nodes=" in s)))
    for who, states in seen.items(): any("stilts_fall_front" in s for s in states) or fail(f"{who} does not see the zombie on stilts fall at the doorway")
    time.sleep(8)
    with friend(): game.bot("tp", x + 2.5, y - 3.5)
    time.sleep(3); game.bot("smokezombie", x, y + 3); film_both("zombie", 60, 4)      # and back through it


CHECKS = {"push": check_push, "icon": check_icon, "aim": check_aim, "zombie": check_zombie}
if __name__ == "__main__":
    join(); game.load_bot(); game.bot("smokecalm", 1); smoke_test.undress()
    for name in sys.argv[1:] or CHECKS: CHECKS[name]()
    print("PASS two players")
