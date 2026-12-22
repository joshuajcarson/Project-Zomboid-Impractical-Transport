"""The stilts' clips: Bob_StiltsWalk{,Run}{,T1,T2}, Bob_StiltsIdle, Bob_StiltsOverStart and Bob_StiltsOver (striding over a low fence).
  blender -b -P tools/blender/stilts_gait.py        (then look at them: tools/blender/pose_preview.py)
Stiff straight legs, high slow steps, arms out like a tightrope walker and a wobbling sway."""
import math, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from clipio import write_clip
from rig import METRE, TIERS, Rig, lean, travel
from stilts_model import RAISE    # the pole tips hang this far below the sole: the whole rider is lifted by it

rig = Rig(); up, fwd, side = rig.up, rig.fwd, rig.side
LEAN = lean(rig.pitch_axis, 3); LEAN_TURN = rig.turn(LEAN)
STRIDE = 0.10 * METRE         # short steps
CROUCH = 0.02 * METRE         # the small drop keeps the stretched leg able to reach its foot target
LIFT = 0.05 * METRE           # how high the swinging foot is carried
ROLL = 6                      # degrees the body rocks side to side
ARM = 0.10 * METRE            # arm flapping for balance
CYCLE = {"": 48, "Run": 30}                       # frames per stride cycle (both feet)
SPEED = {"": 0.55, "Run": 0.8}                    # tiles/s aimed for


def pose(phase, stride=1.0, roll=1.0, lift=LIFT):
    """phase: stride angle in turns; the left foot is farthest back at 0, the right foot half a turn behind it. stride 0 = standing still; roll: scale of the rocking."""
    wobble = math.sin(2 * math.pi * phase)
    body = lean(fwd, ROLL * roll * wobble) @ LEAN; turn = rig.turn(body)
    rig.start(rig.pelvis + up * (RAISE - CROUCH) + side * (0.03 * METRE * roll * wobble), turn)
    for lr, sgn in (("L", 1), ("R", -1)):
        ph = 2 * math.pi * (phase + (0.0 if lr == "L" else 0.5))
        c = -math.cos(ph)                            # -1 .. 1: back to forward
        foot = fwd * (STRIDE * stride * c) + side * sgn * 0.11 * METRE + up * (rig.ankle + RAISE + lift * max(0.0, -math.sin(ph)) * stride)
        rig.leg(lr, foot, fwd * 1.0 + up * 0.2 + side * sgn * 0.1, LEAN_TURN)       # the feet stay level on their rests
        flap = ARM * math.sin(2 * math.pi * (2 * phase + (0.0 if lr == "L" else 0.25))) * roll
        hand = rig.shoulder(lr) + side * sgn * 0.30 * METRE + fwd * (0.02 * METRE) + up * (-0.05 * METRE + flap)
        rig.arm(lr, hand, body @ (-fwd * 0.3 + side * sgn * 0.2 - up * 0.8), turn)
    return rig.local_pose()


for gait, frames in CYCLE.items():
    walk = {f: pose(f / frames) for f in range(frames + 1)}
    for tier, factor in TIERS.items(): write_clip(f"Bob_StiltsWalk{gait}{tier}", walk, frames, travel(SPEED[gait], frames) * factor)
write_clip("Bob_StiltsIdle", {f: pose(f / 90, stride=0.0, roll=0.5) for f in range(91)}, 90, 0)      # a slow sway: never quite still

# over a low fence: one tall step with each foot, as far as the game's own vault carries (OVER, the Translation_Data of Bob_VaultOver_End)
OVER, OVER_FRAMES = 0.75, 40
step = lambda phase: pose(phase, stride=2.2, lift=0.26 * METRE)
write_clip("Bob_StiltsOverStart", {0: pose(0.0), 8: step(0.0)}, 8, 0)
write_clip("Bob_StiltsOver", {f: step(f / OVER_FRAMES) for f in range(OVER_FRAMES + 1)}, OVER_FRAMES, OVER)
