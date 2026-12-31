"""The tricycle's clips: Bob_TrikeRide{,Run,Sneak}{,T1,T2}, Bob_TrikeIdle{,Sneak}, Bob_TrikeMount, Bob_TrikeDismount, Bob_TrikeSlip,
Bob_TrikePushed{,Run} (a friend pushes) and Bob_TrikePush{,Run} (that friend), Bob_TrikeHeave (before it rolls), Bob_TrikeRest{In,,Out} (a breather on the saddle, instead of sitting on the ground).
  blender -b -P tools/blender/tricycle_ride.py       (then look at them: tools/blender/pose_preview.py)
The rider sits on the saddle of tools/blender/tricycle.py, which stands at the world origin; the feet go round a circle about the front hub (the model has no
pedals: they would not turn with the feet)."""
import math, pathlib, sys
from mathutils import Vector
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import tricycle
from clipio import blend, write_clip
from rig import HUNCH, METRE, TIERS, Rig, lean, smooth, surge, travel

rig = Rig(); up, fwd, side = rig.up, rig.fwd, rig.side
LEAN = -6                                         # degrees, backwards: an adult on a child's toy, fighting to stay upright
CYCLE = {"": 24, "Run": 16}                       # frames per pedal turn: the run clip pedals faster
SPEED = {"": 0.5, "Run": 0.75}                    # tiles/s aimed for
RESTS = 16                                        # degrees the back of a resting rider bends
def at(p): return fwd * p[1] * METRE - side * p[0] * METRE + up * p[2] * METRE      # model metres (x to the rider's right, y forward, z up) -> world
SEAT_LIFT = (at(Vector(tricycle.SEAT)).z + 0.05 * METRE) - rig.hip_z                # the thigh root sits a little above the saddle top
REAR_AXLE = at((0.0, -0.22, 0.11))


def pose(phase, tip=0.0, torso=0.0, feet_out=None, bounce=0.0, work=0.0, breath=0.0, hunch=0.0, rest=0.0):
    """phase: pedal angle in turns, the right pedal is ahead at 0. tip: degrees the tricycle and rider pitch back about the rear axle (front wheel up);
    torso: extra degrees the rider's upper body tilts back; feet_out: the feet are off the pedals and stuck out, swinging at this phase;
    bounce: metres the rider hops on the saddle, twice a turn of feet_out, and the legs with them. Small: the friend's hands lie on the shoulders and do not follow.
    work: how hard the back works at the pedals (1 = at a walk); breath: -1 .. 1; hunch: degrees, for sneaking; rest: 1 = the feet flat on the ground, the hands on the thighs."""
    tipped = lean(rig.pitch_axis, -tip); push, both = work * math.cos(2 * math.pi * phase), work * math.cos(4 * math.pi * phase)      # push: the right leg at 1, the left one at -1
    body = tipped @ lean(rig.pitch_axis, LEAN - torso + 2 * both)
    turn, hand = rig.turn(body), rig.turn(body @ lean(rig.pitch_axis, -45))      # the hands lie over the grips instead of hanging from them, which also leaves the arms some slack
    T = lambda v: REAR_AXLE + tipped @ (v - REAR_AXLE)                          # a point of the tricycle or rider after the tip
    hop = bounce * abs(math.sin(2 * math.pi * feet_out)) if bounce else 0
    rig.start(T(rig.pelvis + up * (SEAT_LIFT + hop * METRE) + fwd * (-0.02 * METRE)) + fwd.cross(up) * (0.025 * METRE * push), rig.turn(lean(fwd, -4 * push) @ lean(up, 4 * push) @ body))
    rig.loosen(body, tilt=23 * push, twist=-20 * push, nod=7 * both + 1.5 * breath, hunch=hunch)      # against the hips, over the leg that pushes
    if rest:
        rig.loosen(body, nod=RESTS * rest + 1.5 * breath * rest)
    for lr, sgn in (("L", 1), ("R", -1)):
        ang = -2 * math.pi * (phase + (0.0 if lr == "R" else 0.5))              # clockwise seen from the rider's right: the top of the circle moves forward
        pedal = (-sgn * (tricycle.PEDAL_X + 0.02), tricycle.HUB[1] + tricycle.CRANK * math.cos(ang), tricycle.HUB[2] + tricycle.CRANK * math.sin(ang) + 0.02)
        grip = T(at((-sgn * tricycle.GRIP[0], tricycle.GRIP[1], tricycle.GRIP[2])))
        if feet_out is not None: pedal = (-sgn * 0.30, 0.52, 0.30 + 2 * hop + (0.03 + 2.5 * bounce) * math.sin(2 * math.pi * (feet_out + (0.0 if lr == "R" else 0.5))))
        sole = T(at(pedal)).lerp(at((-sgn * 0.27, 0.36, 0.0)), rest) + up * (rig.ankle + 0.06 * METRE * math.sin(math.pi * rest))
        rig.leg(lr, sole, body @ (fwd * 1.0 + up * 0.7 + side * sgn * 0.25), rig.turn(body @ lean(rig.pitch_axis, -22 * (1 - rest)) if rest < 1 else lean(up, 0)) if feet_out is None else None)      # the toes up, as the leg points forward
        if feet_out is not None: rig.bend(f"Bip01_{lr}_Foot", lean(rig.pitch_axis, 10))      # off the pedals the ankles hang loose, toes up and a little forward
        if rest:
            hip, knee = (rig.to_world @ rig.bones[f"Bip01_{lr}_{bone}"].matrix.translation for bone in ("Thigh", "Calf"))
            rig.arm(lr, hip.lerp(knee, 0.6) + up * 0.055, -fwd * 0.6 + side * sgn * 0.5 - up * 0.4); continue
        rig.arm(lr, grip - rig.grip(lr, hand), body @ (-fwd * 0.3 + side * sgn * 0.6 - up * 0.6), hand)
    rig.hold_props(rig.turn(tipped))
    return rig.local_pose()


def pedalled(phase): return 1 + 0.4 * math.cos(4 * math.pi * (phase - 0.08))      # each push of a leg (at 0 and 0.5) jerks it forward, a little late
for gait, frames, work, hunch in (("", CYCLE[""], 1.0, 0), ("Run", CYCLE["Run"], 1.4, 0), ("Sneak", CYCLE[""], 0.6, HUNCH)):
    ride = {f: pose(f / frames, work=work, hunch=hunch) for f in range(frames + 1)}
    for tier, factor in TIERS.items(): write_clip(f"Bob_TrikeRide{gait}{tier}", ride, frames, surge(travel(SPEED.get(gait, SPEED[""]), frames) * factor, frames, pedalled))

# A friend pushes: the rider sits back with the feet in the air and lets it happen, much faster than the pedals ever go. Both clips of a gait travel alike.
PUSH_SPEED, PUSH_CYCLE = {"": 1.9, "Run": 3.0}, {"": 24, "Run": 18}      # tiles/s; frames per stride cycle of the friend
def pusher(phase, stride):
    """Bent low over the tricycle, hands on the rider's shoulders (0.7 tiles ahead: PUSH_GAP in the Lua), long steps from the hips."""
    a = 2 * math.pi * phase; body = lean(up, 5 * math.cos(a)) @ lean(rig.pitch_axis, 40); turn = rig.turn(body)
    rig.start(rig.pelvis - fwd * 0.10 - up * (0.075 + 0.012 * math.cos(2 * a)), turn)
    rig.look_up(34)      # first: the shoulders hang off the neck
    for lr, sgn, late in (("L", 1, 0.0), ("R", -1, 0.5)):
        own = 2 * math.pi * (phase + late)                                       # farthest back at 0, through the air until half a turn, then planted
        foot = fwd * (-0.12 - stride * math.cos(own)) + side * sgn * 0.07 + up * (rig.ankle + 0.10 * max(0.0, math.sin(own)))
        rig.leg(lr, foot, fwd + side * sgn * 0.1, rig.turn(lean(rig.pitch_axis, 30 * max(0.0, math.cos(own - 0.6)))))
        rig.arm(lr, fwd * 0.30 + side * sgn * 0.10 + up * 0.555, side * sgn * 0.6 - up * 0.8)
    rig.props_in_hand()
    return rig.local_pose()
for gait, frames in PUSH_CYCLE.items():
    distance = travel(PUSH_SPEED[gait], frames)
    shake = lambda f: math.sin(2 * math.pi * 3 * f / frames)
    write_clip(f"Bob_TrikePushed{gait}", {f: pose(0.0, tip=1.5 + 1.2 * shake(f), torso=8, feet_out=f / frames, bounce=0.02 if gait == "" else 0.035) for f in range(frames + 1)}, frames, distance)
    write_clip(f"Bob_TrikePush{gait}", {f: pusher(f / frames, 0.22 if gait == "" else 0.27) for f in range(frames + 1)}, frames, distance)

# before it rolls: quick short steps that get nowhere
write_clip("Bob_TrikeHeave", {f: pusher(f / 14, 0.16) for f in range(15)}, 14, 0)

# slip: the feet spin, rider and tricycle tip back and settle; no travel
bump = lambda f: math.sin(math.pi * f / 24) ** 2
write_clip("Bob_TrikeSlip", {f: pose(2 * f / 24, tip=16 * bump(f), torso=12 * bump(f)) for f in range(25)}, 24, 0)

seated = pose(0.0); parked = rig.bones["Bip01_Prop1"].matrix.copy()
for sneak, hunch in (("", 0), ("Sneak", HUNCH)): write_clip(f"Bob_TrikeIdle{sneak}", {f: pose(0.0, breath=math.sin(2 * math.pi * f / 90), hunch=hunch) for f in range(0, 91, 5)}, 90, 0)
REST = 100
resting = {f: rig.with_model_at(pose(0.0, rest=1.0, breath=math.sin(2 * math.pi * f / REST)), parked) for f in range(0, REST + 1, 5)}
sits_back = lambda w: rig.with_model_at(blend(seated, resting[0], smooth(w)), parked)
write_clip("Bob_TrikeRestIn", {f: sits_back(f / 24) for f in range(25)}, 24, 0)
write_clip("Bob_TrikeRest", resting, REST, 0)
write_clip("Bob_TrikeRestOut", {f: sits_back(1 - f / 18) for f in range(19)}, 18, 0)
MOUNT_FRAMES = 32               # the last third holds the end pose
behind = rig.standing(0.35 * METRE)
def step(a, b): return {f: rig.with_model_at(blend(a, b, smooth(min(1.0, f / 22))), parked) for f in range(MOUNT_FRAMES + 1)}
write_clip("Bob_TrikeMount", step(behind, seated), MOUNT_FRAMES, 0)
write_clip("Bob_TrikeDismount", step(seated, behind), MOUNT_FRAMES, 0)
