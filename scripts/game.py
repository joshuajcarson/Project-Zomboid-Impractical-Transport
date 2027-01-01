"""Talks to the running game: what every helper in this folder needs once `python scripts/smoke_test.py play --keep` has left one open.
  import game
  game.bot("goto", 5385, 10114)      one command of the client bot (the RL harness's own, or scripts/smoke_bot.lua); returns its answer
  game.server("heal", game.USER)     one command of the harness's server side
  game.chat("/startrain")            an admin chat command
  game.cruise(12)                    walk 12 tiles east and return the speed in tiles/s
  with game.keys(game.W, game.RUN):  real keys, for what the bot cannot do (run and sprint); keep your hands off the keyboard
The launch, login and channel code is the project-zomboid-rl-based-players repo's (set PZ_RL_REPO if it is elsewhere)."""
import contextlib, ctypes, functools, json, math, os, pathlib, re, sys, time
from ctypes import wintypes

ROOT = pathlib.Path(__file__).resolve().parent.parent
PREVIEWS = ROOT / "previews"      # git-ignored
RL = pathlib.Path(os.environ.get("PZ_RL_REPO", r"C:\bench\project-zomboid-rl-based-players"))
sys.path.insert(0, str(RL))
USER = os.environ.get("PZ_TESTER", "Smoke14")      # name a new one when a tester is hurt or loaded with an earlier session's things (the smoke test refuses both), or no longer sprints even without a transport (a much used one stopped)
PLACES = json.loads((ROOT / "scripts/test_places.json").read_text(encoding="utf-8"))
WORN = {"RollerSkates", "Stilts"}      # the other transports are held
CLIENT = RL / ".pzclient"      # the data folder of the game the helpers talk to; scripts/two_players.py has a second one
W, A, D, CLIMB, RUN, SPRINT, SHOVE = 0x11, 0x1E, 0x20, 0x12, 0x2A, 0x38, 0x39      # scancodes of the default bindings: W, A, D, E, Left Shift, Left Alt, Space; W and A together go west, W and D north


@functools.lru_cache
def channel():
    from pzrl.channel import ServerChannel
    return ServerChannel()


def server(*command): return channel().command("|".join(map(str, command)), timeout=15)


def bot(*command):
    """Fails if the command failed. The channel only acknowledges that the command was sent: its answer is a line of the client log."""
    text, start = "|".join(("bot", USER, *map(str, command))), len(log())
    try: channel().command(text, timeout=1.5 if '"' in text else 15)
    except TimeoutError:
        if '"' not in text: raise      # a double quote defeats the acknowledgement's match, but the command runs
    deadline = time.time() + 5
    while time.time() < deadline:
        answer = re.search(rf"RLBOT {re.escape(str(command[0]))} -> (\w+) (\w+) (.*?)\.?$", log()[start:], re.M)
        if answer: return answer[3] if answer[2] == "true" else sys.exit(f"bot {command}: {answer[3]}")
        time.sleep(0.1)
    sys.exit(f"bot {command}: no answer in the client log")


def chat(command): return bot("smokechat", command)


def load_bot():
    """(Re)load scripts/smoke_bot.lua in the client; starting a client puts the harness's own file back."""
    marker = "-- smoke_bot.lua:"
    lua = (ROOT / "scripts/smoke_bot.lua").read_text(encoding="utf-8"); assert lua.startswith(marker)
    bot_file = CLIENT / "Lua/rl_bot_dev.lua"
    bot_file.write_text(bot_file.read_text(encoding="utf-8").split(marker)[0].rstrip() + "\n" + lua, encoding="utf-8")
    bot("reload"); time.sleep(3)


def pos(): return next(p for p in channel().wait_obs(timeout=10)["p"] if p["u"] == USER)


def log():
    """The client's log; its newest file, since each start opens another."""
    return max((CLIENT / "Logs").glob("*DebugLog.txt"), key=lambda f: f.stat().st_mtime).read_text(encoding="utf-8", errors="replace")


def teleport(place):
    """To a place of test_places.json, with zombies cleared (one killed a tester through god mode) and the tester healed."""
    x, y = PLACES[place]["x"], PLACES[place]["y"]
    for _ in range(3):      # the server can put a character that has just joined back where it was
        bot("tp", x, y); time.sleep(12)      # the area has to load
        p = pos()
        if math.hypot(p["x"] - x, p["y"] - y) < 5: break
    else: sys.exit(f"teleport to {place} did not work: still at {p['x']:.0f},{p['y']:.0f}")
    server("zclear", x, y, 80); server("heal", USER)


@contextlib.contextmanager
def snow():
    """Snow on the ground meanwhile. It shows only in areas loaded after this, so teleport into one; the bot command smokesnow|on tells whether there is some here."""
    def let_it_snow(on):
        server("lua", f"getCore():setForceSnow({str(on).lower()})"); server("settime", 11); time.sleep(1); server("settime", 12.5 if on else 12)      # the server looks at its snow when the clock enters another ten minutes: from 11 it always does
        bot("smokesnow", "on" if on else "off")
    try: let_it_snow(True); yield
    finally: let_it_snow(False)


def give(item): chat(f'/additem "{USER}" ImpracticalTransport.{item}'); time.sleep(3)      # by the server: an item only the client knows cannot be equipped or put away
def take(item): chat(f"/removeitem ImpracticalTransport.{item} 0"); time.sleep(2)
def nothing_left(): return bot("smokeleft")      # stops the script if any of our items is still on or around the tester
def dress():
    """Real clothes, warm enough for any month, and an empty bag, given by the server: what a client puts on by itself is gone again a moment later."""
    for item in ("Tshirt_Rock", "Trousers_Denim", "Jacket_Padded", "Bag_Schoolbag"):
        chat(f"/removeitem Base.{item} 0"); time.sleep(1); chat(f'/additem "{USER}" Base.{item}'); time.sleep(2); bot("smokewear", item); time.sleep(3)
def ride(item): bot("smokewear" if item in WORN else "smokeequipaction", item); time.sleep(7 if item in WORN else 5)      # getting up on the stilts takes a while
def put_away(item): bot(*(("smokeunwear", item) if item in WORN else ("smokeunequipaction",))); time.sleep(7 if item in WORN else 5)


@contextlib.contextmanager
def riding(item):
    """Only this item in the pack (weight slows the rider), and on it."""
    give(item); ride(item)
    try: yield
    finally: put_away(item); take(item)
    nothing_left()


def speed(seconds):
    """Tiles/s over the next seconds."""
    where = lambda: [float(n) for n in bot("smokeclock").split()]
    x0, y0, t0 = where(); time.sleep(seconds); x1, y1, t1 = where()
    return math.hypot(x1 - x0, y1 - y0) / (t1 - t0) * 1000


def walk(dx, dy=0): p = pos(); bot("goto", f"{p['x'] + dx:.1f}", f"{p['y'] + dy:.1f}")
def stop(): bot("stop"); time.sleep(1.5)      # a walk still going on would sit ahead of the next equip or unequip action


def cruise(dx, run_in=1.5, seconds=3.5):
    """Speed over the middle of a walk of dx tiles."""
    walk(dx); time.sleep(run_in); v = speed(seconds); stop(); return v


def expected():
    """The last speed the mod said it expects (its "pace" line), with the rest of that line as {name: text}."""
    line = [l for l in log().splitlines() if "ImpracticalTransport pace " in l][-1]
    pace = dict(word.split("=", 1) for word in line.split(" pace ", 1)[1].split() if "=" in word)
    return float(pace["expected"].rstrip(".")), pace


@contextlib.contextmanager
def keys(*scancodes):
    """Holds real keys, with the game window in front."""
    import shoot
    shoot.raise_window()
    press = lambda scan, up: ctypes.windll.user32.keybd_event(0, scan, 8 | (2 if up else 0), 0)      # KEYEVENTF_SCANCODE, KEYEVENTF_KEYUP
    try:
        for scan in scancodes: press(scan, False)
        yield
    finally:
        for scan in scancodes: press(scan, True)


@contextlib.contextmanager
def aiming():
    """The right mouse button held down; gives the function for more mouse events. The pointer is on the game window meanwhile, or the clicks go to another program."""
    import shoot
    u = ctypes.windll.user32; r, was = wintypes.RECT(), wintypes.POINT()
    u.GetCursorPos(ctypes.byref(was)); u.GetWindowRect(shoot.raise_window(), ctypes.byref(r))
    u.SetCursorPos((r.left + r.right) // 2 + 120, (r.top + r.bottom) // 2 + 60); time.sleep(0.5)
    mouse = lambda flags: u.mouse_event(flags, 0, 0, 0, 0)      # 8, 16: right down, up; 2, 4: left
    try: mouse(8); time.sleep(1.2); yield mouse
    finally: mouse(16); u.SetCursorPos(was.x, was.y)


def swing():
    """One real swing of the weapon in hand."""
    with aiming() as mouse: mouse(2); time.sleep(0.2); mouse(4); time.sleep(2.5)
