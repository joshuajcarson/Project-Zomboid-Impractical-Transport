"""Films what a transport does in the game, one contact sheet per scene in previews/visual/. Needs a game left open by `smoke_test.py play --keep`.
  python scripts/check_visuals.py <item> [scene ...]      default: every scene that fits the item
  mount: get on    ride: a few frames of riding    slip: a forced slip    coast: gliding on after a stop    fall: a forced fall, getting up, getting on again
  turn: a quarter turn and back, then half a turn    read, eat: on the spot, then riding    fence: over the low fence of test_places.json
  dismount: get off    icon: the inventory with the item in it (one picture)"""
import sys, threading, time
import game, shoot

item, *scenes = sys.argv[1:] or sys.exit(__doc__)
scenes = scenes or ["icon", "mount", "ride", *(["slip"] if item in ("Tricycle", "Unicycle") else []), *(["coast"] if item == "RollerSkates" else []), "turn", "read", "eat", "fall", "dismount"]
OUT = game.PREVIEWS / "visual"
side = 1


def film(scene, pictures, fps, start=lambda: None):
    shoot.raise_window(); start()      # the window first: a mount lasts under a second
    shoot.sheet(sorted(shoot.burst(OUT / f"{item}_{scene}", pictures, fps).glob("*.png")), OUT / f"{item}_{scene}.png", columns=6)


def off():
    global side
    side = -side; game.walk(14 * side); time.sleep(2)      # there and back, to stay on the field


game.bot("smokecalm", 1); game.give(item)
if "icon" in scenes: game.bot("smokeui"); time.sleep(1); shoot.shot(OUT / f"{item}_icon.png")
game.bot("smokeview", 6)
if "mount" in scenes: film("mount", 18, 8, lambda: game.bot("smokewear" if item in game.WORN else "smokeequipaction", item)); time.sleep(2)
else: game.ride(item)
if "ride" in scenes: off(); film("ride", 6, 6); game.stop()
if "slip" in scenes: off(); film("slip", 12, 5, lambda: game.bot("smokeslip")); game.stop()
if "coast" in scenes: off(); film("coast", 12, 8, lambda: game.bot("stop")); time.sleep(1)
def look(*ways):
    for dx, dy in ways: game.bot("smokeface", dx, dy); time.sleep(0.9)
if "turn" in scenes: game.bot("smokeface", 5, 0); time.sleep(2); film("turn", 24, 6, lambda: threading.Thread(target=look, args=((0, 5), (5, 0), (-5, 0))).start())
for scene, thing in (("read", "Base.Book"), ("eat", "Base.Apple")):
    if scene in scenes:
        film(scene, 6, 2, lambda: game.bot("smokeuse", scene, thing)); off(); film(f"{scene}_riding", 6, 6); game.stop()
if "fence" in scenes:
    def climb():
        with game.keys(game.W, game.A): time.sleep(2)      # west, at the fence; stilts need no more
        with game.keys(game.CLIMB): time.sleep(1.2)
    game.teleport("low_fence"); film("fence", 30, 6, lambda: threading.Thread(target=climb).start()); game.teleport("dirt_field")
if "fall" in scenes: off(); film("fall", 30, 5, lambda: game.bot("smokestumble")); game.stop()
if "dismount" in scenes: film("dismount", 18, 8, lambda: game.bot(*(("smokeunwear", item) if item in game.WORN else ("smokeunequipaction",)))); time.sleep(3)
else: game.put_away(item)
game.take(item); game.bot("smokeview", 0)
