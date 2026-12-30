"""LIVE attachment tuner: tries several (offset, rotate) values for a held model in the running game, no reboot, and makes a contact sheet.
Needs a game left open by `smoke_test.py play --keep`. The values are set on the model script in memory (the objects the game's debug attachment editor edits),
nothing is written to disk: copy the numbers of the winner into all four looks of the model (X_3d, _B, _C, _D) in ImpracticalTransport_models.txt.
  python scripts/attach_tune.py <item> <model> "ox,oy,oz,rx,ry,rz" ["..." ...]
  e.g.  python scripts/attach_tune.py Unicycle Unicycle_3d "-0.1734,-0.105,-0.5744,-90,0,-163.2" "-0.1734,-0.105,-0.5744,-90,0,-175"
One row per variant; columns = the four facings on screen (straight at the camera, right, left, away). The sheet is previews/tune.png."""
import atexit, sys, time
import game, shoot

if len(sys.argv) < 4: sys.exit(__doc__)
item, model, *variants = sys.argv[1:]
FACINGS = ((1.5, 1.5), (1.5, -1.5), (-1.5, 1.5), (-1.5, -1.5))      # southeast, northeast, southwest, northwest
pictures = []
game.bot("smokecalm", 1); atexit.register(game.bot, "smokecalm", 0); game.bot("smokeview", 3)
with game.riding(item):
    for v, variant in enumerate(variants):
        print(game.bot("smokeattach", model, variant))
        for f, step in enumerate(FACINGS):
            game.walk(*step); time.sleep(2.2); game.stop()
            pictures.append(shoot.shot(game.PREVIEWS / "tune" / f"{v}_{f}.png"))
shoot.sheet(pictures, game.PREVIEWS / "tune.png")
