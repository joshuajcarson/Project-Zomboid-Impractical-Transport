"""Speed of the transports on every ground class, against what the mod expects. Needs a game left open by `smoke_test.py play --keep`.
  python scripts/ground_speed.py [PogoStick,RollerSkates,...]     items to test (default: all); exit 1 when a reading is more than 30% off
The ground is forced (the bot's smokeground), so this checks the numbers, not the map: for that, teleport to real ground (live.py go, find_ground.py)."""
import sys
import game

CLASSES = ["neutral", "water", "sand", "snow", "dirt", "grass", "road_", "floor_carpet"]      # one label per different SURFACES entry of the Lua
items = sys.argv[1].split(",") if len(sys.argv) > 1 else ["PogoStick", "Tricycle", "Unicycle", "RollerSkates", "Stilts"]
bad = 0
game.bot("smokecalm", 1); game.bot("smokehold", 1)      # no random falls, endurance full: the readings are the ground's alone
print(f"{'item':12} {'ground':8} {'factor':>6} {'tier':>4} {'measured':>8} {'expected':>8}")
for item in items:
    with game.riding(item):
        for i, ground in enumerate(CLASSES):
            game.bot("smokeground", ground)
            v = game.cruise(-12 if i % 2 else 12)      # back and forth, so the walks stay in the arena
            want, pace = game.expected(); ok = want > 0 and abs(v - want) <= 0.3 * want; bad += not ok
            print(f"{item:12} {ground:8} {pace['ground']:>6} {pace['tier']:>4} {v:8.2f} {want:8.2f}  {'ok' if ok else 'OFF'}", flush=True)
        game.bot("smokeground", "off")
game.bot("smokehold"); game.bot("smokecalm", 0)
print("PASS" if not bad else f"{bad} readings off")
sys.exit(1 if bad else 0)
