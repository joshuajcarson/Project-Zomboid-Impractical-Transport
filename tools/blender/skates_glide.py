"""The roller skates' clips: Bob_SkateGlide{,Run}{,T1,T2,F,S}, Bob_SkateGlideSneak{,T1,T2,F}, Bob_SkateIdle{,Sneak}, Bob_SkateShuffle and Bob_SkateStomp (the legs while aiming and stomping), Bob_SkateCoast{,Run}{,T1,T2,F,S}. S is the fight against sand, snow and water.
  blender -b -P tools/blender/skates_glide.py        (then look at them: tools/blender/pose_preview.py)
Feet that push out and glide with all wheels level, bent knees, the body leaning into it like a speed skater's. The back is not a board: the weight goes over
the gliding foot, the shoulders twist against the hips, and the arms swing across the chest a little after them."""
import math, pathlib, sys
from mathutils import Matrix, Vector
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from clipio import FPS, write_clip
from rig import HUNCH, METRE, STOMP_FRAMES, TILES_PER_TRAVEL_SECOND, Rig, lean, stomp_at, surge, travel
from rig import TIERS as SLOWER
from skates_model import RAISE    # the wheels hang this far below the sole: the whole rider is lifted by it

rig = Rig(); up, fwd, side = rig.up, rig.fwd, rig.side
FORWARD = {"": 26, "Run": 36}      # degrees the body leans forward while skating; 8 at rest
STRIDE = 0.22 * METRE     # how far a foot slides forward and back of the hips
CROUCH = 0.06 * METRE
ARM = 0.17 * METRE        # arm swing
CYCLE = {"": 36, "Run": 24}                       # frames per stride cycle (both feet)
SPEED = {"": 0.7, "Run": 1.0}                     # tiles/s aimed for
TIERS = SLOWER | {"F": 2.6, "S": 0.4}             # F: the fast clips for pavement, tier "3" in the Lua; S: stuck in loose ground, tier "4"


def pose(phase, forward, stride=1.0, loose=1.0, hunch=0.0, stomp=(0, 0, 0, 0, 0)):
    """phase: stride angle in turns; the left foot is farthest back at 0, swings forward through the air until 0.5, then glides back; the right foot is half a turn
    behind it. stride 0 = standing still. forward: the lean, in degrees. loose: how much the hips, back, shoulders and arms move. hunch: degrees, for sneaking; stomp: from rig.stomp_at."""
    wave = lambda at, times=1: math.cos(2 * math.pi * times * (phase - at)) * loose      # peaks at phase `at`; each part peaks a little after the one that drives it
    body = lean(rig.pitch_axis, forward + 2 * wave(0.1, 2))
    hips = lean(up, -6 * wave(0)) @ lean(fwd, -3 * wave(0.7)) @ body
    kick, high, ahead, down, aside = stomp
    rig.start(rig.pelvis + up * (RAISE - CROUCH + 0.012 * METRE * wave(0.2, 2) - down) + fwd * ((0.05 - forward * 0.003) * METRE + ahead) + side * (0.05 * METRE * wave(0.7) + aside), rig.turn(hips))      # the hips go back as the chest goes forward
    twist = 24 * wave(0.05)                          # the shoulders against the hips
    spine = body @ lean(up, twist / 2) @ lean(fwd, 5 * wave(0.74)) @ body.inverted()
    for bone in ("Bip01_Spine", "Bip01_Spine1"): rig.bend(bone, spine)
    rig.bend("Bip01_Neck", body @ lean(up, -0.7 * twist) @ body.inverted())      # the eyes stay on the road
    if hunch: rig.loosen(body, hunch=hunch)
    for lr, sgn in (("L", 1), ("R", -1)):
        own = phase + (0.0 if lr == "L" else 0.5)
        out = (0.5 + 0.5 * math.cos(2 * math.pi * (own - 0.92))) * stride      # widest at the end of the push
        foot = fwd * (-math.cos(2 * math.pi * own) * STRIDE * stride) + side * sgn * (0.08 + 0.09 * out) * METRE + up * (rig.ankle + RAISE + 0.045 * METRE * max(0.0, math.sin(2 * math.pi * own)) * stride) + (fwd * kick + up * (0.30 * high) if lr == "R" else Vector())
        rig.leg(lr, foot, body @ (fwd * 1.0 + up * 0.7 + side * sgn * 0.25), rig.turn(lean(up, -sgn * 14 * out)))      # the feet do not lean with the body, the toes turn out for the push
        swing = sgn * wave(0.08)                     # -1 .. 1: back to forward, against the foot of the same side
        rig.bend(f"Bip01_{lr}_Clavicle", lean(up, sgn * 9 * swing))
        hand = rig.shoulder(lr) + side * sgn * (0.09 - 0.10 * max(0.0, swing)) * METRE + fwd * (0.05 * METRE + swing * ARM) + up * ((-0.26 + 0.07 * swing * swing) * METRE)      # nearer than the arm is long, or it is a stick
        rig.arm(lr, hand, -fwd + side * sgn * (0.25 + 0.2 * swing) - up * (0.5 + 0.3 * swing))      # the elbow stays near the ribs and trails: a little out in front, close behind
    rig.look_up(forward * 0.7); rig.props_in_hand()      # last: here the arms come back along with the head, and the swing is set for that
    return rig.local_pose()


def struggle(phase):
    """Up to the ankles in sand: tug at a stuck foot, yank it out much too high, slap it down again, arms out to catch the balance. Two steps per turn."""
    a = 2 * math.pi * phase
    body = lean(rig.fwd, 11 * math.sin(a)) @ lean(rig.pitch_axis, 16 + 17 * math.sin(2 * a + 0.6)); turn = rig.turn(body)
    rig.start(rig.pelvis + up * (RAISE - CROUCH - 0.05 * METRE + 0.03 * METRE * math.cos(2 * a)) - side * (0.05 * METRE * math.sin(a)), turn)
    for bone in ("Bip01_Spine", "Bip01_Spine1"): rig.bend(bone, lean(up, 12 * math.sin(a - 0.5)) @ lean(fwd, -7 * math.sin(a - 0.5)))
    rig.look_up(12)      # before the arms: the shoulders hang off the neck
    for lr, sgn, own in (("L", 1, phase % 1), ("R", -1, (phase + 0.5) % 1)):
        # own: 0 to 0.5 planted and sliding back, to 0.62 tugging, to 0.85 out and up, then the slap
        out = 0.0 if own < 0.62 else math.sin(math.pi * (own - 0.62) / 0.38)
        along = 0.5 - 2 * own if own < 0.5 else -0.5 if own < 0.62 else -0.5 + (own - 0.62) / 0.38
        tug = 0.02 * math.sin(6 * 2 * math.pi * own) if 0.5 <= own < 0.62 else 0.0
        foot = fwd * (0.26 * along * METRE) + side * sgn * 0.12 * METRE + up * (rig.ankle + RAISE + (0.30 * out + tug - 0.03 * (1 - out)) * METRE)
        rig.leg(lr, foot, fwd * 1.0 + up * 0.7 + side * sgn * 0.35, rig.turn(lean(rig.pitch_axis, 35 * out)))
        w = a + (0.0 if lr == "L" else 2.6)          # out for balance, below the shoulders, each catching the body as it tips
        hand = rig.shoulder(lr) + side * sgn * (0.20 + 0.05 * math.cos(2 * w)) * METRE + fwd * (0.08 + 0.13 * math.sin(w)) * METRE + up * (-0.16 + 0.10 * math.cos(w)) * METRE
        rig.arm(lr, rig.within(lr, hand), -fwd * 0.5 + side * sgn * 0.5 - up * 0.7)
    rig.props_in_hand()
    return rig.local_pose()


def push(phase): return 1 + 0.3 * math.cos(4 * math.pi * (phase - 0.97))      # fastest right after each foot has pushed out (0.92 and 0.42), then the glide runs down
def lunge(phase): return 1 + 0.8 * math.cos(4 * math.pi * (phase - 0.83))      # stuck until the foot comes free, then forward with it
STRUGGLE_FRAMES = {"": 60, "Run": 40}
for gait, like, hunch in (("", "", 0), ("Run", "Run", 0), ("Sneak", "", HUNCH)):
    frames = CYCLE[like]; glide = {f: pose(f / frames, FORWARD[like], hunch=hunch) for f in range(frames + 1)}
    for tier, factor in TIERS.items():
        if tier == "S": clip, length = {f: struggle(f / STRUGGLE_FRAMES[like]) for f in range(STRUGGLE_FRAMES[like] + 1)}, STRUGGLE_FRAMES[like]
        else: clip, length = glide, frames
        if gait != "Sneak" or tier != "S": write_clip(f"Bob_SkateGlide{gait}{tier}", clip, length, surge(travel(SPEED[like], length) * factor, length, lunge if tier == "S" else push))      # nobody sneaks out of sand
for sneak, hunch in (("", 0), ("Sneak", HUNCH)): write_clip(f"Bob_SkateIdle{sneak}", {f: pose(f / 90, 8, stride=0.0, loose=0.25, hunch=hunch) for f in range(0, 91, 3 if hunch else 1)}, 90, 0)      # a slow sway: never quite still

write_clip("Bob_SkateShuffle", {f: pose(f / 24, 8, stride=0.4, loose=0.3) for f in range(0, 25, 2)}, 24, 0)      # only the legs of it are used: the game's clip carries the rider, any way

write_clip("Bob_SkateStomp", {f: pose(0, 8, stride=0.0, loose=0.0, stomp=stomp_at(f)) for f in range(STOMP_FRAMES + 1)}, STOMP_FRAMES, 0)      # the same

# coast: the rider keeps gliding after the keys are released. It starts at the speed of the stride clip of that gait and tier and eases out to zero, so it is
# never faster than skating. The Lua plays each clip for exactly its length (profile.coast).
COAST_SECONDS = {"": 0.6, "Run": 1.2}
for gait, seconds in COAST_SECONDS.items():
    frames = int(seconds * FPS)
    coasting = {f: pose(0.5 + 0.12 * f / frames, FORWARD[gait] * (0.9 - 0.4 * f / frames), stride=0.6, loose=0.8 - 0.6 * f / frames) for f in range(frames + 1)}      # straightening up
    for tier, factor in TIERS.items():
        v0 = SPEED[gait] * factor / TILES_PER_TRAVEL_SECOND          # travel units per second at the start
        distances = [(f, v0 * (f / FPS - (f / FPS) ** 2 / (2 * seconds))) for f in range(0, frames + 1, 2)]
        write_clip(f"Bob_SkateCoast{gait}{tier}", coasting, frames, distances)
