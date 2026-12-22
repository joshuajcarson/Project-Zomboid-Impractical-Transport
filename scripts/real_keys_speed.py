"""Speed with the REAL keys (W, Left Shift, Left Alt), which the bot cannot press: plain walking, then a transport. Needs a game left open by
`smoke_test.py play --keep`; do not touch the keyboard meanwhile.
  python scripts/real_keys_speed.py [item, or none] [place] [sledgehammers]     default: RollerSkates parking_lot 0; the hammers are extra weight, 6 each"""
import sys, time
import game, shoot

item, place, hammers = [*sys.argv[1:], *["RollerSkates", "parking_lot", "0"][len(sys.argv) - 1:]]


def measure(label):
    for gait, extra in (("walk", ()), ("run", (game.RUN,)), ("sprint", (game.SPRINT,))):
        game.teleport(place); shoot.raise_window()
        with game.keys(game.W, *extra): time.sleep(2.5); v = game.speed(2.5)
        print(f"{label:12} {gait:6} {v:5.2f} tiles/s", flush=True); time.sleep(1.5)


game.bot("smokegait", "walk"); game.bot("smokecalm", 1); game.bot("smokehold", 1)
for _ in range(int(hammers)): game.chat(f'/additem "{game.USER}" Base.Sledgehammer'); time.sleep(3)
measure("none")
if item != "none":
    with game.riding(item): measure(item)
if int(hammers): game.chat("/removeitem Base.Sledgehammer 0")
game.bot("smokehold"); game.bot("smokecalm", 0)
