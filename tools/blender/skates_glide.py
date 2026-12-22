"""The roller skates' clips: Bob_SkateGlide{,Run}{,T1,T2,F}, Bob_SkateIdle, Bob_SkateCoast{,Run}{,T1,T2,F}.
  blender -b -P tools/blender/skates_glide.py        (then look at them: tools/blender/pose_preview.py)
Feet that push out and glide, bent knees, arms swinging against the legs."""
import math, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from clipio import FPS, write_clip
from rig import METRE, TILES_PER_TRAVEL_SECOND, Rig, lean, travel
from rig import TIERS as SLOWER
from skates_model import RAISE    # the wheels hang this far below the sole: the whole rider is lifted by it

rig = Rig(); up, fwd, side = rig.up, rig.fwd, rig.side
LEAN = lean(rig.pitch_axis, 12); TURN = rig.turn(LEAN)
STRIDE = 0.22 * METRE     # how far a foot slides forward and back of the hips
CROUCH = 0.06 * METRE
ARM = 0.16 * METRE        # arm swing
CYCLE = {"": 36, "Run": 24}                       # frames per stride cycle (both feet)
SPEED = {"": 0.7, "Run": 1.0}                     # tiles/s aimed for
TIERS = SLOWER | {"F": 2.6}                       # F: the fast clips for pavement, tier "3" in the Lua


def pose(phase, stride=1.0, sway=0.0):
    """phase: stride angle in turns; the left foot is farthest back at 0, the right foot half a turn behind it. stride 0 = standing still."""
    rig.start(rig.pelvis + up * (RAISE - CROUCH) + fwd * (0.03 * METRE) + side * (sway * METRE), TURN)
    for lr, sgn in (("L", 1), ("R", -1)):
        ph = 2 * math.pi * (phase + (0.0 if lr == "L" else 0.5))
        c = -math.cos(ph)                            # -1 .. 1: back to forward
        push = max(0.0, math.sin(ph))                # the foot is pushing out and back during half the turn
        foot = fwd * (STRIDE * stride * c) + side * sgn * (0.09 + 0.07 * push * stride) * METRE + up * (rig.ankle + RAISE + 0.035 * METRE * max(0.0, -math.sin(ph)) * stride)
        rig.leg(lr, foot, LEAN @ (fwd * 1.0 + up * 0.7 + side * sgn * 0.25), TURN)
        swing = -c * ARM * stride                    # the arm opposite the forward foot swings forward
        hand = rig.shoulder(lr) + side * sgn * 0.16 * METRE + fwd * (0.10 * METRE + swing) + up * (-0.46 * METRE)
        rig.arm(lr, hand, LEAN @ (-fwd * 0.3 + side * sgn * 0.6 - up * 0.6), TURN)
    rig.hold_props()
    return rig.local_pose()


for gait, frames in CYCLE.items():
    glide = {f: pose(f / frames) for f in range(frames + 1)}
    for tier, factor in TIERS.items(): write_clip(f"Bob_SkateGlide{gait}{tier}", glide, frames, travel(SPEED[gait], frames) * factor)
write_clip("Bob_SkateIdle", {f: pose(0.0, stride=0.0, sway=0.012 * math.sin(2 * math.pi * f / 60)) for f in range(61)}, 60, 0)      # a slow sway: never quite still

# coast: the rider keeps gliding after the keys are released. It starts at the speed of the stride clip of that gait and tier and eases out to zero, so it is
# never faster than skating. The Lua plays each clip for exactly its length (profile.coast).
COAST_SECONDS = {"": 0.6, "Run": 1.2}
coasting = pose(0.5, stride=0.6)
for gait, seconds in COAST_SECONDS.items():
    frames = int(seconds * FPS)
    for tier, factor in TIERS.items():
        v0 = SPEED[gait] * factor / TILES_PER_TRAVEL_SECOND          # travel units per second at the start
        distances = [(f, v0 * (f / FPS - (f / FPS) ** 2 / (2 * seconds))) for f in range(0, frames + 1, 2)]
        write_clip(f"Bob_SkateCoast{gait}{tier}", {0: coasting, frames: coasting}, frames, distances)
