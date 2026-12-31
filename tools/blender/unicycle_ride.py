"""The unicycle's clips: Bob_UniRide{,Run,Sneak}{,T1,T2}, Bob_UniIdle{,Sneak}, Bob_UniMount, Bob_UniDismount, Bob_UniSlip.
  blender -b -P tools/blender/unicycle_ride.py       (then look at them: tools/blender/pose_preview.py)
The rider sits on the saddle of tools/blender/unicycle.py, which stands at the world origin; the feet go round a circle about the hub (the model has no pedals:
they would not turn with the feet), the arms are out for balance."""
import bpy, math, pathlib, sys
from mathutils import Matrix, Vector
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import unicycle
from clipio import blend, write_clip
from rig import HUNCH, METRE, TIERS, Rig, lean, smooth, surge, travel

rig = Rig(); up, fwd, side = rig.up, rig.fwd, rig.side
LEAN = lean(rig.pitch_axis, 3); TURN = rig.turn(LEAN)
SWAY, WAVE = 0.025 * METRE, 0.045 * METRE         # the rider rocks from side to side as the wheel turns, the arms drift gently
CYCLE = {"": 24, "Run": 16}                       # frames per pedal turn: the run clip pedals faster
SPEED = {"": 0.56, "Run": 0.86}                   # tiles/s aimed for
def at(p): return fwd * p[1] * METRE - side * p[0] * METRE + up * p[2] * METRE      # model metres (x to the rider's right, y forward, z up) -> world
SEAT_LIFT = (at(Vector(unicycle.SEAT)).z + 0.05 * METRE) - rig.hip_z                # the thigh root sits a little above the saddle top


def pose(phase, hold=0.0, drift=None, sway=SWAY, wave=WAVE, flail=False, work=0.0, hunch=0.0):
    """phase: pedal angle in turns, the right pedal is ahead at 0. hold: 1 = the right hand is on the saddle handle, 0 = both arms out.
    drift: the phase of the arms and the sway when it is not the pedals' (at rest only the arms move). flail: the arms go as far as they can.
    work: how far the back gives to the pedals; hunch: degrees, for sneaking."""
    a = 2 * math.pi * (phase if drift is None else drift)
    rig.start(rig.pelvis + up * SEAT_LIFT + fwd * (-0.02 * METRE) + side * (sway * math.sin(a)), TURN)
    rig.loosen(LEAN, tilt=9 * work * math.cos(a), twist=-10 * work * math.cos(a), nod=2.5 * work * math.cos(2 * a), hunch=hunch)      # over the leg that pushes
    for lr, sgn in (("L", 1), ("R", -1)):
        ang = -2 * math.pi * (phase + (0.0 if lr == "R" else 0.5))              # clockwise seen from the rider's right: the top of the circle moves forward
        pedal = (-sgn * (unicycle.PEDAL_X + 0.02), unicycle.HUB[1] + unicycle.CRANK * math.cos(ang), unicycle.HUB[2] + unicycle.CRANK * math.sin(ang) + 0.02)
        hand = rig.shoulder(lr) + at((-sgn * 0.24, 0.12, -0.12)) + side * (wave * math.sin(a * sgn)) + up * (wave * math.cos(a + (0 if lr == "L" else math.pi / 2)))      # nearer than the arm is long, or the elbow locks and snaps
        if flail: hand = rig.within(lr, hand)
        if lr == "R": hand = (1 - hold) * hand + hold * (at((-sgn * unicycle.GRIP[0], unicycle.GRIP[1], unicycle.GRIP[2])) - rig.grip(lr, TURN))
        rig.leg(lr, at(pedal) + up * rig.ankle, LEAN @ (fwd * 1.0 + up * 0.7 + side * sgn * 0.25), TURN)
        rig.arm(lr, hand, LEAN @ (-fwd * 0.3 + side * sgn * 0.6 - up * 0.6), TURN if lr == "R" and hold else None)      # a free hand follows the forearm
    rig.hold_props(right_at=at(unicycle.GRIP))      # the unicycle hangs off the right prop bone: it stays under the rider however far the arm goes out
    rig.bones["Bip01_Prop2"].matrix = rig.bones["Bip01_L_Hand"].matrix @ rig.prop_offset["Bip01_L_Hand"]      # the left hand is always free
    bpy.context.view_layer.update()
    return rig.local_pose()


def pedalled(phase): return 1 + 0.3 * math.cos(4 * math.pi * (phase - 0.08))      # each push of a leg (at 0 and 0.5) rolls it forward, a little late
for gait, frames, work, hunch in (("", CYCLE[""], 1.0, 0), ("Run", CYCLE["Run"], 1.3, 0), ("Sneak", CYCLE[""], 0.6, HUNCH)):
    ride = {f: pose(f / frames, work=work, hunch=hunch) for f in range(frames + 1)}
    for tier, factor in TIERS.items(): write_clip(f"Bob_UniRide{gait}{tier}", ride, frames, surge(travel(SPEED.get(gait, SPEED[""]), frames) * factor, frames, pedalled))
for sneak, hunch in (("", 0), ("Sneak", HUNCH)): write_clip(f"Bob_UniIdle{sneak}", {f: pose(0.0, drift=f / 60, hunch=hunch) for f in range(0, 61, 3)}, 60, 0)

# slip: the rider rocks and both arms flail while the wheel goes on at half pace (a unicycle loses its balance, it does not stall)
write_clip("Bob_UniSlip", {f: pose(f / 24, sway=0.07 * METRE, wave=0.11 * METRE, flail=True) for f in range(25)}, 24, travel(SPEED[""], 24) * 0.5)

MOUNT_FRAMES, STEP = 32, 24
balanced, seated = pose(0.0), pose(0.0, hold=1.0); parked = rig.bones["Bip01_Prop1"].matrix.copy()
behind = rig.standing(0.30 * METRE)
REACH = sum((rig.rest[f"Bip01_R_{a}"].translation - rig.rest[f"Bip01_R_{b}"].translation).length for a, b in (("UpperArm", "Forearm"), ("Forearm", "Hand"))) * 0.97
BEND, DRAW = 24, 10      # degrees
def off(f):
    """Getting off, f = 0 .. STEP: the right hand goes to the handle and stays there while the rider steps back off the saddle, or the unicycle would stand by itself.
    The arm is too short for that, so the rider bends forward and draws the saddle after them, the wheel stays where it is. Getting on is the same backwards."""
    if f <= 10: return rig.with_model_at(blend(balanced, seated, smooth(f / 10)), parked)
    w = smooth((f - 10) / (STEP - 10)); tip, ground = lean(rig.pitch_axis, -DRAW * w), at((0, unicycle.HUB[1], 0))
    rig.take(blend(seated, behind, w)); rig.bend("Bip01_Spine1", lean(rig.pitch_axis, BEND * w))
    turn = rig.turn(tip @ lean(rig.pitch_axis, -45 * w) @ LEAN); hand = ground + tip @ (at(unicycle.GRIP) - ground) - rig.grip("R", turn)
    assert (hand - rig.shoulder("R")).length < REACH, "the hand cannot stay on the saddle"
    rig.arm("R", hand, -fwd * 0.3 - side * 0.6 - up * 0.6, turn)
    about = Matrix.Translation(ground) @ tip.to_4x4() @ Matrix.Translation(-ground)
    return rig.with_model_at(rig.local_pose(), rig.to_armature @ about @ rig.to_world @ parked)
write_clip("Bob_UniMount", {f: off(max(0, STEP - f)) for f in range(MOUNT_FRAMES + 1)}, MOUNT_FRAMES, 0)
write_clip("Bob_UniDismount", {f: off(min(STEP, f)) for f in range(MOUNT_FRAMES + 1)}, MOUNT_FRAMES, 0)
