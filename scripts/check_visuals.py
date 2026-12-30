"""Films what a transport does in the game: per scene a contact sheet and a GIF in previews/visual/. The GIFs are for the owner: send them with every change of an
animation, so feedback does not have to wait for a playthrough. Needs one game (not two) left open by `smoke_test.py play --keep`.
  python scripts/check_visuals.py <item> [scene ...] [at=<place of test_places.json>] [snow]      default: every scene that fits the item, in the dirt field
  mount: get on    ride: a few frames of riding    slip: a forced slip    coast: gliding on after a stop    fall: a forced fall, getting up, getting on again
  turn: a quarter turn and back, then half a turn    read, eat: on the spot, then riding    fence: over the low fence of test_places.json
  dismount: get off    icon: the inventory with the item in it (one picture)"""
import atexit, contextlib, sys, threading, time
import game, shoot

item, *scenes = sys.argv[1:] or sys.exit(__doc__)
snowy = "snow" in scenes; place = next((s[3:] for s in scenes if s.startswith("at=")), None)
scenes = [s for s in scenes if s != "snow" and not s.startswith("at=")]
suffix = (f"_{place}" if place else "") + ("_snow" if snowy else "")
scenes = scenes or ["icon", "mount", "ride", *(["slip"] if item in ("Tricycle", "Unicycle") else []), *(["coast"] if item == "RollerSkates" else []), "turn", "read", "eat", "fall", "dismount"]
OUT = game.PREVIEWS / "visual"
GETTING_ON = (24, 4.5) if item == "Stilts" else (18, 8)      # pictures and pictures a second: the stilts take their time
side = 1


def film(scene, pictures, fps, start=lambda: None, half=290):
    shoot.raise_window(); start()      # the window first: a mount lasts under a second
    shoot.film(OUT / f"{item}_{scene}{suffix}", pictures, fps, half=half)


def off():
    global side
    side = -side; game.walk(14 * side); time.sleep(2)      # there and back, to stay on the field


unknown = set(scenes) - {"icon", "mount", "ride", "slip", "coast", "turn", "read", "eat", "fence", "fall", "dismount"}
if unknown: sys.exit(f"no such scene: {', '.join(sorted(unknown))}")
weather = contextlib.ExitStack(); atexit.register(weather.close)      # the snow ends with the script
if snowy: weather.enter_context(game.snow())
if place: game.teleport(place)
game.server("settime", 12); game.bot("smokecalm", 1); atexit.register(game.bot, "smokecalm", 0); game.give(item)      # noon: the evening is too dark to film
if "icon" in scenes: game.bot("smokeui"); time.sleep(1); shoot.shot(OUT / f"{item}_icon.png")
game.bot("smokeview", 4 if item == "Stilts" else 6)
if "mount" in scenes: film("mount", *GETTING_ON, lambda: game.bot("smokewear" if item in game.WORN else "smokeequipaction", item)); time.sleep(2)
else: game.ride(item)
if "ride" in scenes: off(); film("ride", 20, 6); game.stop()
if "slip" in scenes: off(); film("slip", 12, 5, lambda: game.bot("smokeslip")); game.stop()
if "coast" in scenes: off(); film("coast", 12, 8, lambda: game.bot("stop")); time.sleep(1)
def look(*ways):
    for dx, dy in ways: game.bot("smokeface", dx, dy); time.sleep(0.9)
if "turn" in scenes: game.bot("smokeface", 5, 0); time.sleep(2); film("turn", 24, 6, lambda: threading.Thread(target=look, args=((0, 5), (5, 0), (-5, 0))).start())
for scene, thing in (("read", "Base.Book"), ("eat", "Base.Apple")):
    if scene in scenes:
        game.chat(f'/additem "{game.USER}" {thing}'); time.sleep(2)
        film(scene, 6, 2, lambda: game.bot("smokeuse", scene, thing)); off(); film(f"{scene}_riding", 6, 6); game.stop(); game.chat(f"/removeitem {thing} 0")
if "fence" in scenes:
    def climb():
        with game.keys(game.W, game.A): time.sleep(2)      # west, at the fence; stilts need no more
        with game.keys(game.CLIMB): time.sleep(1.2)
    game.teleport("low_fence"); film("fence", 30, 6, lambda: threading.Thread(target=climb).start()); game.teleport("dirt_field")
if "fall" in scenes: off(); time.sleep(9); game.stop(); game.bot("smokeface", 5, 0); time.sleep(2); film("fall", 72, 12, lambda: game.bot("smokestumble"), half=460); game.stop()      # facing the camera, or the back hides the hands; after ten seconds of riding the fall also tells the time
if "dismount" in scenes: film("dismount", *GETTING_ON, lambda: game.bot(*(("smokeunwear", item) if item in game.WORN else ("smokeunequipaction",)))); time.sleep(3)
else: game.put_away(item)
game.take(item); game.bot("smokeview", 0)
if place: game.teleport("dirt_field")
