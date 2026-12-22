"""The tricycle's clips: Bob_TrikeRide{,Run}{,T1,T2}, Bob_TrikeIdle, Bob_TrikeMount, Bob_TrikeDismount, Bob_TrikeSlip.
  blender -b -P tools/blender/tricycle_ride.py       (then look at them: tools/blender/pose_preview.py)
The rider sits on the saddle of tools/blender/tricycle.py, which stands at the world origin; the feet go round a circle about the front hub (the model has no
pedals: they would not turn with the feet)."""
import math, pathlib, sys
from mathutils import Vector
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import tricycle
from clipio import blend, write_clip
from rig import METRE, TIERS, Rig, lean, smooth, travel

rig = Rig(); up, fwd, side = rig.up, rig.fwd, rig.side
LEAN = -6                                         # degrees, backwards: an adult on a child's toy, fighting to stay upright
CYCLE = {"": 24, "Run": 16}                       # frames per pedal turn: the run clip pedals faster
SPEED = {"": 0.5, "Run": 0.75}                    # tiles/s aimed for
def at(p): return fwd * p[1] * METRE - side * p[0] * METRE + up * p[2] * METRE      # model metres (x to the rider's right, y forward, z up) -> world
SEAT_LIFT = (at(Vector(tricycle.SEAT)).z + 0.05 * METRE) - rig.hip_z                # the thigh root sits a little above the saddle top
REAR_AXLE = at((0.0, -0.22, 0.11))


def pose(phase, tip=0.0, torso=0.0):
    """phase: pedal angle in turns, the right pedal is ahead at 0. tip: degrees the tricycle and rider pitch back about the rear axle (front wheel up);
    torso: extra degrees the rider's upper body tilts back."""
    tipped = lean(rig.pitch_axis, -tip); body = tipped @ lean(rig.pitch_axis, LEAN - torso)
    turn = rig.turn(body)
    T = lambda v: REAR_AXLE + tipped @ (v - REAR_AXLE)                          # a point of the tricycle or rider after the tip
    rig.start(T(rig.pelvis + up * SEAT_LIFT + fwd * (-0.02 * METRE)), turn)
    for lr, sgn in (("L", 1), ("R", -1)):
        ang = -2 * math.pi * (phase + (0.0 if lr == "R" else 0.5))              # clockwise seen from the rider's right: the top of the circle moves forward
        pedal = (-sgn * (tricycle.PEDAL_X + 0.02), tricycle.HUB[1] + tricycle.CRANK * math.cos(ang), tricycle.HUB[2] + tricycle.CRANK * math.sin(ang) + 0.02)
        grip = T(at((-sgn * tricycle.GRIP[0], tricycle.GRIP[1], tricycle.GRIP[2])))
        rig.leg(lr, T(at(pedal)) + up * rig.ankle, body @ (fwd * 1.0 + up * 0.7 + side * sgn * 0.25), turn)
        rig.arm(lr, grip - rig.grip(lr, turn), body @ (-fwd * 0.3 + side * sgn * 0.6 - up * 0.6), turn)
    rig.hold_props(rig.turn(tipped))
    return rig.local_pose()


for gait, frames in CYCLE.items():
    ride = {f: pose(f / frames) for f in range(frames + 1)}
    for tier, factor in TIERS.items(): write_clip(f"Bob_TrikeRide{gait}{tier}", ride, frames, travel(SPEED[gait], frames) * factor)

# slip: the feet spin, rider and tricycle tip back and settle; no travel
bump = lambda f: math.sin(math.pi * f / 24) ** 2
write_clip("Bob_TrikeSlip", {f: pose(2 * f / 24, tip=16 * bump(f), torso=12 * bump(f)) for f in range(25)}, 24, 0)

seated = pose(0.0); parked = rig.bones["Bip01_Prop1"].matrix.copy()
write_clip("Bob_TrikeIdle", {0: seated, 12: seated}, 12, 0)
MOUNT_FRAMES = 32               # the last third holds the end pose
behind = rig.standing(0.35 * METRE)
def step(a, b): return {f: rig.with_model_at(blend(a, b, smooth(min(1.0, f / 22))), parked) for f in range(MOUNT_FRAMES + 1)}
write_clip("Bob_TrikeMount", step(behind, seated), MOUNT_FRAMES, 0)
write_clip("Bob_TrikeDismount", step(seated, behind), MOUNT_FRAMES, 0)
