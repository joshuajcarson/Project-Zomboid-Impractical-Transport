"""The roller skates' clips: Bob_SkateGlide{,Run}{,T1,T2,F,S}, Bob_SkateIdle, Bob_SkateCoast{,Run}{,T1,T2,F,S}. S is the fight against sand, snow and water.
  blender -b -P tools/blender/skates_glide.py        (then look at them: tools/blender/pose_preview.py)
Feet that push out and glide with all wheels level, bent knees, the body leaning into it like a speed skater's, arms swinging against the legs."""
import math, pathlib, sys
from mathutils import Matrix
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from clipio import FPS, write_clip
from rig import METRE, TILES_PER_TRAVEL_SECOND, Rig, lean, travel
from rig import TIERS as SLOWER
from skates_model import RAISE    # the wheels hang this far below the sole: the whole rider is lifted by it

rig = Rig(); up, fwd, side = rig.up, rig.fwd, rig.side
FORWARD = {"": 26, "Run": 36}      # degrees the body leans forward while skating; 8 at rest
STRIDE = 0.22 * METRE     # how far a foot slides forward and back of the hips
CROUCH = 0.06 * METRE
ARM = 0.16 * METRE        # arm swing
CYCLE = {"": 36, "Run": 24}                       # frames per stride cycle (both feet)
SPEED = {"": 0.7, "Run": 1.0}                     # tiles/s aimed for
TIERS = SLOWER | {"F": 2.6, "S": 0.4}             # F: the fast clips for pavement, tier "3" in the Lua; S: stuck in loose ground, tier "4"


def pose(phase, forward, stride=1.0, sway=0.0):
    """phase: stride angle in turns; the left foot is farthest back at 0, the right foot half a turn behind it. stride 0 = standing still. forward: the lean, in degrees."""
    body = lean(rig.pitch_axis, forward); turn = rig.turn(body)
    rig.start(rig.pelvis + up * (RAISE - CROUCH) + fwd * ((0.05 - forward * 0.003) * METRE) + side * (sway * METRE), turn)      # the hips go back as the chest goes forward
    for lr, sgn in (("L", 1), ("R", -1)):
        ph = 2 * math.pi * (phase + (0.0 if lr == "L" else 0.5))
        c = -math.cos(ph)                            # -1 .. 1: back to forward
        push = max(0.0, math.sin(ph))                # the foot is pushing out and back during half the turn
        foot = fwd * (STRIDE * stride * c) + side * sgn * (0.09 + 0.07 * push * stride) * METRE + up * (rig.ankle + RAISE + 0.035 * METRE * max(0.0, -math.sin(ph)) * stride)
        rig.leg(lr, foot, body @ (fwd * 1.0 + up * 0.7 + side * sgn * 0.25), rig.turn(Matrix.Identity(3)))      # the feet do not lean with the body
        swing = -c * ARM * stride                    # the arm opposite the forward foot swings forward
        hand = rig.shoulder(lr) + side * sgn * 0.16 * METRE + fwd * (0.10 * METRE + swing) + up * (-0.46 * METRE)
        rig.arm(lr, hand, body @ (-fwd * 0.3 + side * sgn * 0.6 - up * 0.6), turn)
    rig.look_up(forward * 0.7); rig.hold_props()
    return rig.local_pose()


def struggle(phase):
    """Up to the ankles in sand: tug at a stuck foot, yank it out much too high, slap it down again, arms windmilling all the while. Two steps per turn."""
    a = 2 * math.pi * phase
    body = lean(rig.fwd, 11 * math.sin(a)) @ lean(rig.pitch_axis, 16 + 17 * math.sin(2 * a + 0.6)); turn = rig.turn(body)
    rig.start(rig.pelvis + up * (RAISE - CROUCH - 0.05 * METRE + 0.03 * METRE * math.cos(2 * a)) - side * (0.05 * METRE * math.sin(a)), turn)
    for lr, sgn, own in (("L", 1, phase % 1), ("R", -1, (phase + 0.5) % 1)):
        # own: 0 to 0.5 planted and sliding back, to 0.62 tugging, to 0.85 out and up, then the slap
        out = 0.0 if own < 0.62 else math.sin(math.pi * (own - 0.62) / 0.38)
        along = 0.5 - 2 * own if own < 0.5 else -0.5 if own < 0.62 else -0.5 + (own - 0.62) / 0.38
        tug = 0.02 * math.sin(6 * 2 * math.pi * own) if 0.5 <= own < 0.62 else 0.0
        foot = fwd * (0.26 * along * METRE) + side * sgn * 0.12 * METRE + up * (rig.ankle + RAISE + (0.30 * out + tug - 0.03 * (1 - out)) * METRE)
        rig.leg(lr, foot, fwd * 1.0 + up * 0.7 + side * sgn * 0.35, rig.turn(lean(rig.pitch_axis, 35 * out)))
        w = 2 * a + (0.0 if lr == "L" else 2.3)      # the arms go round out of step
        hand = rig.shoulder(lr) + side * sgn * 0.24 * METRE + (fwd * math.sin(w) + up * math.cos(w)) * 0.36 * METRE
        rig.arm(lr, hand, side * sgn * 0.8 - up * 0.5, turn)
    rig.look_up(12); rig.hold_props()
    return rig.local_pose()


STRUGGLE_FRAMES = {"": 60, "Run": 40}
for gait, frames in CYCLE.items():
    glide = {f: pose(f / frames, FORWARD[gait]) for f in range(frames + 1)}
    for tier, factor in TIERS.items():
        if tier == "S": clip, length = {f: struggle(f / STRUGGLE_FRAMES[gait]) for f in range(STRUGGLE_FRAMES[gait] + 1)}, STRUGGLE_FRAMES[gait]
        else: clip, length = glide, frames
        write_clip(f"Bob_SkateGlide{gait}{tier}", clip, length, travel(SPEED[gait], length) * factor)
write_clip("Bob_SkateIdle", {f: pose(0.0, 8, stride=0.0, sway=0.012 * math.sin(2 * math.pi * f / 60)) for f in range(61)}, 60, 0)      # a slow sway: never quite still

# coast: the rider keeps gliding after the keys are released. It starts at the speed of the stride clip of that gait and tier and eases out to zero, so it is
# never faster than skating. The Lua plays each clip for exactly its length (profile.coast).
COAST_SECONDS = {"": 0.6, "Run": 1.2}
for gait, seconds in COAST_SECONDS.items():
    frames = int(seconds * FPS); coasting = pose(0.5, FORWARD[gait] * 0.7, stride=0.6)
    for tier, factor in TIERS.items():
        v0 = SPEED[gait] * factor / TILES_PER_TRAVEL_SECOND          # travel units per second at the start
        distances = [(f, v0 * (f / FPS - (f / FPS) ** 2 / (2 * seconds))) for f in range(0, frames + 1, 2)]
        write_clip(f"Bob_SkateCoast{gait}{tier}", {0: coasting, frames: coasting}, frames, distances)
