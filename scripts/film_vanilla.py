"""Films the base game's own moves into previews/visual/vanilla_* (contact sheet and GIF), to compare ours with: tone, timing, how much moves. Game footage: never commit or publish it.
  python scripts/film_vanilla.py [swing] [hop] [vault] [trip] [fall]      default: all of them; needs the game left open by `smoke_test.py play --keep`
  swing: a bat    hop: over a low fence from standing    vault: over it at a run    trip: at a run, and falling over it    fall: stagger and fall on open ground"""
import sys, threading, time
import game, shoot

OUT = game.PREVIEWS / "visual"
FPS, HALF = 12, 460


def film(scene, seconds, act):
    shoot.raise_window(); threading.Thread(target=act).start()
    folder = shoot.burst(OUT / f"vanilla_{scene}", int(seconds * FPS), FPS)
    shoot.sheet(sorted(folder.glob("*.png")), OUT / f"vanilla_{scene}.png", columns=8); shoot.gif(folder, OUT / f"vanilla_{scene}.gif", FPS, half=HALF)


def west(seconds, *more):
    with game.keys(game.W, game.A, *more): time.sleep(seconds)


def hop():
    west(1)
    with game.keys(game.CLIMB): time.sleep(1.2)


scenes = sys.argv[1:] or ["swing", "hop", "vault", "trip", "fall"]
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
if "fall" in scenes: game.teleport("dirt_field"); film("fall", 6, lambda: game.bot("smokefall")); time.sleep(3)
game.teleport("dirt_field"); game.bot("smokeview", 0)
