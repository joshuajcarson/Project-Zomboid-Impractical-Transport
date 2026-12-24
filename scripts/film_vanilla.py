"""Films the base game's own moves into previews/visual/vanilla_* (contact sheet and GIF), to compare ours with: tone, timing, how much moves. Game footage: never commit or publish it.
  python scripts/film_vanilla.py [scene ...]      default: all of them; needs the game left open by `smoke_test.py play --keep`
  scene     what                                                  hold it beside
  swing     a bat                                                 fights and shoves on skates
  hop       over a low fence from standing                        the stilts' step over a fence
  vault     over it at a run                                      the same
  trip      at a run, and falling over it                         our falls over a fence
  fall      stagger, fall and get up on open ground               every fall and get-up
  ground    sit down on the ground and get up again               the stilts' way up and down
  seat      sit down on a chair or sofa and stand up              on and off the tricycle
  equip     a bat out of the pack into the hand                   a ride taken in hand, up to the mount clip
  stow      three things into the bag, and out again              the same with a ride in hand
  pickup    three things from the ground                          the same with a ride in hand
  window, tallfence, ladder      climbing; the whole rider in view      the same with a ride in hand
No scene for a car: the game has no clip for getting in or out, the rider is just gone and back."""
import sys, threading, time
import game, shoot

OUT = game.PREVIEWS / "visual"
FPS, HALF = 12, 460


def film(scene, seconds, act, wide=False):
    """wide: one zoom step further out and nearly the whole window, for a climb, where the rider leaves the middle of the picture."""
    if wide: game.bot("smokeview", -1); time.sleep(1)
    failed = []
    def run():
        try: act()
        except SystemExit as e: failed.append(e)      # a thread swallows it, and the film would show a rider who does nothing
    shoot.raise_window(); acting = threading.Thread(target=run); acting.start()
    shoot.film(OUT / f"vanilla_{scene}", int(seconds * FPS), FPS, columns=8, half=480 if wide else HALF, sheet_half=345 if wide else 230)
    acting.join()
    if wide: game.bot("smokeview", 6)
    if failed: sys.exit(f"{scene}: {failed[0]}: delete vanilla_{scene}*, it shows nothing")


def then(*steps):
    """steps: seconds to wait, or something to do"""
    def act():
        for step in steps: time.sleep(step) if isinstance(step, (int, float)) else step()
    return act


def bot(*command): return lambda: game.bot(*command)


def west(seconds, *more):
    with game.keys(game.W, game.A, *more): time.sleep(seconds)


def hop():
    west(1)
    with game.keys(game.CLIMB): time.sleep(1.2)


scenes = sys.argv[1:] or ["swing", "hop", "vault", "trip", "fall", "ground", "seat", "equip", "stow", "pickup", "window", "tallfence", "ladder"]
game.server("settime", 12); game.nothing_left(); game.bot("smokeview", 6)
if "swing" in scenes:
    game.chat(f'/additem "{game.USER}" Base.BaseballBat'); time.sleep(3); game.bot("smokeequipaction", "BaseballBat"); time.sleep(3)
    film("swing", 4, game.swing); time.sleep(2)
    game.bot("smokeunequipaction"); time.sleep(3); game.chat("/removeitem Base.BaseballBat 0")
for scene, seconds, act in (("hop", 4, hop), ("vault", 4, lambda: west(2.5, game.RUN)), ("trip", 7, lambda: west(2.5, game.RUN))):
    if scene in scenes:
        game.teleport("low_fence")
        if scene != "hop": game.walk(4); time.sleep(4); game.stop()      # a run-up
        if scene == "trip": game.bot("smoketrip")
        film(scene, seconds, act)
if {"fall", "ground", "equip", "stow", "pickup"} & set(scenes): game.teleport("dirt_field")
if "fall" in scenes: film("fall", 6, bot("smokefall")); time.sleep(3)
if "ground" in scenes: film("ground", 9, then(bot("smokesit", 1), 5, bot("smokesit", 0))); time.sleep(2)
if {"equip", "stow", "pickup"} & set(scenes):
    things = ("BaseballBat", "Pencil", "Eraser", "Spoon")
    for thing in things: game.chat(f'/additem "{game.USER}" Base.{thing}'); time.sleep(1.5)
    small = [f"Base.{thing}" for thing in things[1:]]
    if "equip" in scenes: film("equip", 4, bot("smokeequipaction", "BaseballBat")); game.bot("smokeunequipaction"); time.sleep(3)
    if "stow" in scenes: film("stow", 11, then(bot("smokestow", *small), 5.5, bot("smokestow", *small))); time.sleep(1)
    if "pickup" in scenes: game.bot("smokefloor", *small); time.sleep(6); film("pickup", 7, bot("smokefloor")); time.sleep(1)
    for thing in things: game.chat(f"/removeitem Base.{thing} 0"); time.sleep(1)
for scene, place, seconds, act in (
        ("seat", "dining_room", 12, then(bot("smokemove", "seat"), 7, lambda: west(1))),
        ("window", "low_fence", 5, bot("smokemove", "window")),
        ("tallfence", "tall_fence", 9, bot("smokemove", "tallfence")),
        ("ladder", "ladder", 9, bot("smokemove", "ladder"))):
    if scene in scenes:
        game.teleport(place)
        if scene == "window": x, y = map(int, game.bot("smokewindow", "where").split()[:2]); game.bot("tp", x + 0.5, y + 0.5); time.sleep(5); game.bot("smokewindow") == "opening" or time.sleep(4) or game.bot("smokewindow"); time.sleep(4)
        film(scene, seconds, act, wide=True); time.sleep(2)
game.teleport("dirt_field"); game.bot("smokeview", 0)
