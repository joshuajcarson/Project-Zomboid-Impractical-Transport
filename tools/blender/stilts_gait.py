"""The stilts' clips: Bob_StiltsWalk{,Run,Sneak}{,T1,T2}, Bob_StiltsIdle{,Sneak}, Bob_StiltsStomp, Bob_StiltsOverStart and Bob_StiltsOver (striding over a low fence), Bob_StiltsMount and
Bob_StiltsDismount (between lying on the belly and standing), Bob_StiltsClimb (up from standing on the floor, after the game's way up from a seat) and
Bob_StiltsHeave (a zombie's way up from its back), Bob_StiltsZombieFall{Back,Front}.
Bob_StiltsZombie{Idle,Walk,Reach,ReachIdle,Bite,BiteEnd,Bang,Stagger}: the same legs with a zombie on top.
  blender -b -P tools/blender/stilts_gait.py        (then look at them: tools/blender/pose_preview.py)
Stiff straight legs, high slow steps, arms out like a tightrope walker and a wobbling sway."""
import math, pathlib, sys
from dataclasses import astuple, dataclass
from mathutils import Matrix, Vector
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from clipio import write_clip
from rig import HUNCH, METRE, STOMP_FRAMES, TIERS, Rig, lean, smooth, stomp_at, surge, travel
from stilts_model import RAISE    # the pole tips hang this far below the sole: the whole rider is lifted by it

rig = Rig(); up, fwd, side = rig.up, rig.fwd, rig.side
LEAN = lean(rig.pitch_axis, 3)
STRIDE = 0.10 * METRE         # short steps
CROUCH = 0.02 * METRE         # the small drop keeps the stretched leg able to reach its foot target
LIFT = 0.05 * METRE           # how high the swinging foot is carried
ROLL = 6                      # degrees the body rocks side to side
ARM = 0.10 * METRE            # arm flapping for balance
CYCLE = {"": 48, "Run": 30}                       # frames per stride cycle (both feet)
SPEED = {"": 0.55, "Run": 0.8}                    # tiles/s aimed for


@dataclass(frozen=True)
class Dead:
    """Degrees: bow from the hips, nod of the back, droop of the head on top of that, loll of the head to the side. left, right: the hand from its shoulder, metres forward and up."""
    bow: float = 4
    nod: float = 18
    droop: float = 14
    loll: float = 0
    left: tuple = (0.14, -0.48)
    right: tuple = (0.14, -0.48)


def pose(phase, stride=1.0, roll=1.0, lift=LIFT, out=0.0, hunch=0.0, dead=None, stomp=(0, 0, 0, 0, 0)):
    """phase: stride angle in turns; the left foot is farthest back at 0 and swings forward through the air until 0.5, the right foot half a turn behind it. stride 0 = standing still; roll: scale of the rocking;
    out: degrees each leg swings round the side in the air; both legs then move from the hip in one stiff piece with their poles.
    stomp: from rig.stomp_at. hunch: degrees, for sneaking; dead: a zombie from the hips up, see `Dead`."""
    wobble = math.sin(2 * math.pi * phase)
    body = lean(fwd, ROLL * roll * wobble) @ (lean(rig.pitch_axis, dead.bow) if dead else LEAN); turn = rig.turn(body)
    tall = rig.hip_z + RAISE; spread = math.asin(STRIDE * stride / tall) * math.cos(2 * math.pi * phase) if out else 0      # the angle of the legs, fore and aft
    sink = tall * (1 - math.cos(spread))
    kick, high, ahead, down, aside = stomp
    rig.start(rig.pelvis + up * (RAISE - CROUCH - sink - down) + side * (0.03 * METRE * roll * wobble + aside) + fwd * ahead, turn)
    if hunch: rig.loosen(body, hunch=hunch)
    if dead:
        for bone in ("Bip01_Spine", "Bip01_Spine1"): rig.bend(bone, lean(rig.pitch_axis, dead.nod / 2))
        rig.bend("Bip01_Neck", lean(fwd, dead.loll) @ lean(rig.pitch_axis, dead.droop))
    for lr, sgn in (("L", 1), ("R", -1)):
        ph = 2 * math.pi * (phase + (0.0 if lr == "L" else 0.5))
        c = -math.cos(ph)                            # -1 .. 1: back to forward
        air = max(0.0, math.sin(ph))
        foot = fwd * (0 if out else STRIDE * stride * c) + side * sgn * 0.11 * METRE + up * (rig.ankle + RAISE + lift * air * stride) + (fwd * kick + up * (0.24 * high) if lr == "R" else Vector()); swing = Matrix.Identity(3)
        if out:
            hip = rig.to_world @ rig.bones[f"Bip01_{lr}_Thigh"].matrix.translation
            swing = lean(fwd, -sgn * out * air ** 0.6) @ lean(rig.pitch_axis, math.degrees(spread) * sgn); foot = hip + swing @ (foot - up * sink - hip)
        rig.leg(lr, foot, swing @ (fwd * 1.0 + up * 0.2 + side * sgn * 0.1), rig.turn(swing @ LEAN))       # the soles stay on their rests
        flap = ARM * math.sin(2 * math.pi * (2 * phase + (0.0 if lr == "L" else 0.25))) * roll
        if dead:
            reach, height = dead.left if lr == "L" else dead.right
            rig.arm(lr, rig.within(lr, rig.shoulder(lr) + (side * sgn * 0.04 + fwd * reach + up * height) * METRE), side * sgn * 0.5 - fwd * 0.3 - up * 0.8); continue
        hand = rig.shoulder(lr) + side * sgn * 0.30 * METRE + fwd * (0.02 * METRE) + up * (-0.05 * METRE + flap)
        rig.arm(lr, hand, body @ (-fwd * 0.3 + side * sgn * 0.2 - up * 0.8))
    rig.props_in_hand()
    return rig.local_pose()


def vaulted(phase): return 0.25 + abs(math.sin(2 * math.pi * phase))      # over the planted pole as fast as that foot goes back under the hips, nearly still when the next one lands
for gait, frames, hunch in (*((g, n, 0) for g, n in CYCLE.items()), ("Sneak", CYCLE[""], HUNCH)):
    walk = {f: pose(f / frames, hunch=hunch) for f in range(frames + 1)}
    for tier, factor in TIERS.items(): write_clip(f"Bob_StiltsWalk{gait}{tier}", walk, frames, surge(travel(SPEED.get(gait, SPEED[""]), frames) * factor, frames, vaulted))
for sneak, hunch in (("", 0), ("Sneak", HUNCH)): write_clip(f"Bob_StiltsIdle{sneak}", {f: pose(f / 90, stride=0.0, roll=0.5, hunch=hunch) for f in range(0, 91, 3 if hunch else 1)}, 90, 0)      # a slow sway: never quite still

write_clip("Bob_StiltsStomp", {f: pose(0, stride=0.0, roll=0.5, stomp=stomp_at(f)) for f in range(STOMP_FRAMES + 1)}, STOMP_FRAMES, 0)      # only the legs of it are used

# over a low fence: one tall step with each foot, as far as the game's own vault carries (OVER, the Translation_Data of Bob_VaultOver_End)
OVER, OVER_FRAMES = 0.75, 40
step = lambda phase: pose(phase, stride=OVER / 4 / STRIDE, lift=0.02, out=68)      # at this stride the planted pole ends the step where it began it (it slides a little in between)
write_clip("Bob_StiltsOverStart", {0: pose(0.0), 8: step(0.0)}, 8, 0)
write_clip("Bob_StiltsOver", {f: step(f / OVER_FRAMES) for f in range(OVER_FRAMES + 1)}, OVER_FRAMES, OVER)


# Getting up on them in an open field, with nothing to sit on: from the belly to a push-up, the hips up and the poles tottering in like a newborn giraffe's
# legs, then a heave, too far back, and steady. Getting down is the way back, and the game's own Bob_GetUp_Front follows it. All positions are in the world.
def ground_pose(t, hip_y, hip_z, pitch, tip_y, tip_z, spread, hold, hand_y, flail, step=0.05):
    """hip, tip: where the pelvis and the pole tips are; pitch: 0 upright, 90 lying; hold: 1 = hands on the ground at hand_y, 0 = out for balance; flail: how wildly; step: how high the poles are lifted on their way."""
    body = lean(rig.pitch_axis, pitch); turn = rig.turn(body)
    rig.start(Vector((rig.pelvis.x, hip_y, hip_z)), turn)
    rig.look_up(pitch * 0.5)      # first: the shoulders hang off the neck, and the hands have to stay on the ground
    for lr, sgn, late in (("L", 1, 0.0), ("R", -1, 0.5)):
        totter = max(0.0, math.sin(2 * math.pi * (t / 9 + late))) * min(1.0, 4 * abs(tip_y) * abs(tip_y + 0.86))      # quick little steps, only while the poles are under way
        tip = Vector((sgn * spread, tip_y, tip_z + step * totter))
        hip = rig.to_world @ rig.bones[f"Bip01_{lr}_Thigh"].matrix.translation
        # the shin, foot and pole are one stiff piece, so solve the knee for thigh and that piece, then put the ankle on it
        d = min((tip - hip).length, (THIGH + SHIN + POLE) * 0.995); u = (tip - hip).normalized()
        a = (THIGH ** 2 - (SHIN + POLE) ** 2 + d * d) / (2 * d); knees = u.cross(rig.pitch_axis)      # the front of the leg, wherever it points
        knee = hip + u * a + (knees - knees.dot(u) * u).normalized() * math.sqrt(max(THIGH ** 2 - a * a, 0))
        down = (hip + u * d - knee).normalized()
        rig.leg(lr, knee + down * SHIN, knees, rig.turn((-up).rotation_difference(down).to_matrix()))
        spin = 2 * math.pi * (t / 16 + late * 0.7)
        air = rig.shoulder(lr) + side * sgn * 0.21 + up * (-0.04 + 0.13 * flail * math.cos(spin)) + fwd * (0.02 + 0.13 * flail * math.sin(spin))
        at, elbow = rig.within(lr, air).lerp(Vector((sgn * 0.17, hand_y, 0.03)), hold), (side * sgn * 0.2 - fwd * 0.5 - up * 0.6).lerp(side * sgn * 0.8 - fwd * 0.4 + up * 0.2, hold)      # never along the arm, or it spins
        rig.arm(lr, at, elbow)
        if hold:      # the palm goes flat on the ground
            hand = f"Bip01_{lr}_Hand"; free = rig.bones[hand].matrix.to_quaternion()
            rig.arm(lr, at, elbow, free.slerp(PALM[hand], hold).to_matrix() @ rig.idle_hand[hand].inverted())
            height = (rig.to_world @ rig.bones[hand].matrix.translation).z
            if hold == 1 and abs(height - 0.03) > 0.01: sys.exit(f"{hand} is {height:.3f} above the ground it pushes off from")
    rig.props_in_hand()
    return rig.local_pose()


length = lambda a, b: (rig.rest[a].translation - rig.rest[b].translation).length * rig.to_world.to_scale().x
def palm(lr):
    """The hand flat on the ground, fingers forward and a little inward. It hangs with the palm to the thigh in Bob_Idle (the pose Rig starts from), so turn it from there."""
    hand, inward = f"Bip01_{lr}_Hand", side * (-1 if rig.shoulder(lr).dot(side) > 0 else 1)
    fingers = (rig.to_world.to_3x3() @ rig.idle_hand[hand] @ (rig.rest[hand].inverted() @ rig.rest[f"Bip01_{lr}_Finger1"].translation)).normalized()
    def frame(ahead, face): face = (face - ahead * face.dot(ahead)).normalized(); return Matrix((ahead, face, ahead.cross(face))).transposed()
    return (rig.turn(frame((fwd + inward * 0.2).normalized(), -up) @ frame(fingers, inward).transposed()) @ rig.idle_hand[hand]).to_quaternion()
PALM = {f"Bip01_{lr}_Hand": palm(lr) for lr in "LR"}
THIGH, SHIN, POLE = length("Bip01_L_Thigh", "Bip01_L_Calf"), length("Bip01_L_Calf", "Bip01_L_Foot"), rig.ankle + RAISE
STAND = (rig.pelvis.y, rig.pelvis.z + RAISE - CROUCH, 3, 0.0, 0.0, 0.11 * METRE, 0, 0.2, 0)
#         hip y, hip z, pitch, tip y, tip z, spread, hold, hand y, flail
FLAT = (0.00, 0.06, 88, -0.84, 0.18, 0.12, 1, 0.30, 0)
PLANK = (0.00, 0.24, 80, -0.80, 0.06, 0.14, 1, 0.28, 0)
BRIDGE = (-0.06, 0.47, 152, -0.66, 0.045, 0.17, 1, 0.12, 0)
FLOOR = (rig.pelvis.y, rig.pelvis.z - CROUCH, 3, 0.0, -RAISE, 0.11 * METRE, 0, 0.2, 0)      # as the game leaves them, with the poles in the floor
FOLD = (-0.08, 0.50, 140, -0.35, 0.045, 0.15, 1, 0.14, 0)
RISE = (-0.02, 0.72, 70, -0.32, 0.03, 0.15, 0, 0.16, 0.6)


def moves(keys):
    """{frame: pose} through (frame, values) keys, easing in and out of each."""
    out = {}
    for (f0, a), (f1, b) in zip(keys, keys[1:]):
        for f in range(f0, f1 + 1): w = smooth((f - f0) / (f1 - f0)); out[f] = ground_pose(f, *(x + (y - x) * w for x, y in zip(a, b)))
    return out


sway = lambda pitch, flail: (*STAND[:2], pitch, *STAND[3:8], flail)
write_clip("Bob_StiltsMount", moves([(0, FLAT), (10, FLAT), (24, PLANK), (30, PLANK), (48, BRIDGE), (56, BRIDGE), (68, RISE), (78, sway(-14, 1)), (88, sway(12, 0.8)), (96, STAND)]) | {102: pose(0.0, stride=0.0, roll=0.5)}, 102, 0)
write_clip("Bob_StiltsClimb", moves([(0, FLOOR), (4, FLOOR), (20, FOLD), (24, FOLD), (36, BRIDGE), (42, BRIDGE), (54, RISE), (64, sway(-14, 1)), (74, sway(12, 0.8)), (82, STAND)]) | {88: pose(0.0, stride=0.0, roll=0.5)}, 88, 0)
write_clip("Bob_StiltsDismount", {0: pose(0.0, stride=0.0, roll=0.5)} | moves([(5, STAND), (13, sway(-9, 0.6)), (26, RISE), (36, BRIDGE), (42, BRIDGE), (54, PLANK), (62, FLAT), (66, FLAT)]), 66, 0)
# a zombie pushed over backwards: it sits up, drags the poles in under itself and heaves, with no hand on the ground
BACK = (0.00, 0.06, -88, 0.84, 0.06, 0.12, 0, 0.2, 0)
SIT = (0.00, 0.09, -5, 0.80, 0.04, 0.13, 0, 0.2, 0.3)
HAUL = (0.02, 0.18, 30, 0.56, 0.03, 0.15, 0, 0.2, 0.6)
HEAVE = (0.00, 0.70, 58, 0.10, 0.02, 0.15, 0, 0.2, 1)
write_clip("Bob_StiltsHeave", moves([(0, BACK), (6, BACK), (22, SIT), (28, SIT), (42, HAUL), (46, HAUL), (60, HEAVE), (72, sway(-14, 1)), (82, sway(12, 0.8)), (90, STAND)]) | {96: pose(0.0, stride=0.0, roll=0.5)}, 96, 0)


# How a zombie falls: like a felled tree, the pole tips where they were until the body hits the ground, then the poles bounce once
LEG, HIT, LIES = STAND[1], 24, 36
def topple(f, way, flat):
    """way: 1 onto the face, -1 onto the back; flat: how it lies in the end. Returns the pose and how far the body has gone."""
    w = smooth(min(f / HIT, 1.0)); fallen = min(f / HIT, 1.0) ** 2.2; bounce = 0.22 * math.sin(math.pi * (f - HIT) / (LIES - 4 - HIT)) if HIT < f < LIES - 4 else 0.0
    long = LEG + 0.02 * w      # the legs stretch as it goes
    away = way * long * math.sin(math.radians(90 * fallen)); settled = smooth(max(0.0, (f - HIT) / (LIES - HIT)))
    to = lambda i, share: STAND[i] + (flat[i] - STAND[i]) * share
    return ground_pose(f, to(0, w), max(long * math.cos(math.radians(90 * fallen)), flat[1]), to(2, fallen), -away + (flat[3] + away) * settled, 0.05 * fallen + (flat[4] - 0.05) * settled + bounce, to(5, w),
                       flat[6] * smooth(max(0.0, min(1.0, (f - HIT + 4) / 12))), flat[7], math.sin(math.pi * min(f / LIES, 1.0)), step=0), away
for onto, way, flat in (("Back", -1, BACK), ("Front", 1, FLAT)):
    fall = {f: topple(f, way, flat) for f in range(LIES + 1)}
    write_clip(f"Bob_StiltsZombieFall{onto}", {f: k for f, (k, _) in fall.items()}, LIES, [(f, y) for f, (_, y) in fall.items()])


# A zombie on stilts. The legs are the ones above; the rest is slack, or reaches. The game's own clip runs beneath these (tools/make_gait_nodes.py) and times the bite and the blows.
wave = lambda t, turns=1, late=0.0: math.sin(2 * math.pi * (turns * t + late))
slack = lambda t, turns: Dead(nod=20 + 4 * wave(t, turns), loll=13 + 6 * wave(t, turns, 0.2), left=(0.12 + 0.08 * wave(t, turns, 0.3), -0.49), right=(0.30 + 0.05 * wave(t, turns, 0.6), -0.36 + 0.05 * wave(t, turns, 0.1)))
grasp = lambda t, turns: Dead(bow=9, nod=14 + 3 * wave(t, turns), droop=-6, loll=7 * wave(t, turns, 0.3), left=(0.50, 0.02 + 0.07 * wave(t, turns)), right=(0.50, -0.05 + 0.07 * wave(t, turns, 0.4)))
WALK = CYCLE[""]
for name, arms in (("Walk", slack), ("Reach", grasp)):
    write_clip(f"Bob_StiltsZombie{name}", {f: pose(f / WALK, dead=arms(f / WALK, 1)) for f in range(WALK + 1)}, WALK, travel(SPEED[""], WALK))
for name, arms in (("Idle", slack), ("ReachIdle", grasp)):
    write_clip(f"Bob_StiltsZombie{name}", {f: pose(f / 90, stride=0.0, roll=0.5, dead=arms(f / 90, 1)) for f in range(91)}, 90, 0)


def acts(keys, back=False):
    """{frame: pose} through (frame, Dead) keys, standing, or tottering in small steps if it is driven back."""
    out, last = {}, keys[-1][0]
    mix = lambda a, b, w: tuple(mix(x, y, w) for x, y in zip(a, b)) if isinstance(a, tuple) else a + (b - a) * w
    for (f0, a), (f1, b) in zip(keys, keys[1:]):
        for f in range(f0, f1 + 1): out[f] = pose(-2 * f / last if back else 0.0, stride=0.8 if back else 0.0, roll=0.5, dead=Dead(*mix(astuple(a), astuple(b), smooth((f - f0) / (f1 - f0)))))
    return out


# the head has to come down to somebody who stands on the ground
REACH, DOWN = grasp(0, 1), Dead(bow=58, nod=38, droop=-34, left=(0.34, -0.36), right=(0.34, -0.36))
GNAW = Dead(bow=62, nod=44, droop=-30, loll=22, left=(0.26, -0.40), right=(0.26, -0.40))
write_clip("Bob_StiltsZombieBite", acts([(0, REACH), (10, DOWN)]), 10, 0)
write_clip("Bob_StiltsZombieBiteEnd", acts([(0, DOWN), (5, GNAW), (10, DOWN), (15, GNAW), (30, REACH)]), 30, 0)
RAISED = Dead(bow=-4, nod=4, droop=-4, left=(0.22, 0.42), right=(0.40, -0.05)); BLOW = Dead(bow=16, nod=20, droop=6, left=(0.50, -0.05), right=(0.22, 0.42))
write_clip("Bob_StiltsZombieBang", acts([(0, RAISED), (12, BLOW), (24, RAISED)]), 24, 0)
KNOCKED = Dead(bow=-24, nod=-8, droop=-12, loll=-12, left=(0.42, 0.20), right=(0.36, 0.30))
write_clip("Bob_StiltsZombieStagger", acts([(0, REACH), (7, KNOCKED), (16, Dead(bow=16, nod=22, loll=14, left=(0.10, -0.45), right=(0.38, -0.2))), (30, REACH)], back=True), 30, -0.9)
