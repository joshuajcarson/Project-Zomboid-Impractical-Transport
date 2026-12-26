"""The pogo stick's clips: Bob_PogoHop{,Run,Sprint,Sneak}{,T1,T2}, Bob_PogoIdle{,Sneak}, Bob_PogoMount, Bob_PogoDismount.
  blender -b -P tools/blender/pogo_hop.py            (then look at them: tools/blender/pose_preview.py)
Feet on the pads, hands on the grips of tools/blender/pogo_stick.py, which stands at the world origin; stick and rider lean about its tip."""
import math, pathlib, sys
from mathutils import Matrix
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import pogo_stick
from clipio import write_clip
from rig import HUNCH, METRE, TIERS, Rig, lean

rig = Rig(); up, fwd, side = rig.up, rig.fwd, rig.side
FRAMES = 24                     # one hop = 0.8 s (the Lua's noise.period)
DISTANCE = 0.44                 # travel per hop: 0.86 tiles/s in the game
GAITS = {"": 1.0, "Run": 1.7, "Sprint": 2.2, "Sneak": 1.0}      # clip name suffix -> travel factor
HIPS_BACK = 0.17                # metres, riding: keeps the handlebar out of the stomach
FACING = Matrix.Identity(4)     # the stick looks the same from the front and from behind
GRIP_Z, PAD_Z = pogo_stick.GRIP[2] * METRE, 0.3 * METRE

length = lambda a, b: (rig.rest[a].translation - rig.rest[b].translation).length
arm_length = length("Bip01_L_UpperArm", "Bip01_L_Forearm") + length("Bip01_L_Forearm", "Bip01_L_Hand")
shoulder_above_hip = (rig.to_world @ rig.rest["Bip01_L_UpperArm"].translation).z - rig.hip_z
RIDING_LIFT = (GRIP_Z + 0.8 * arm_length - shoulder_above_hip) - rig.hip_z     # grips 0.8 of an arm below the shoulders: nearly straight arms, knees moderately bent

# (frame, stick lift, body sink relative to the stick): crouch, push off, airborne, descend, land
KEYS = [(0, 0.0, 0.01), (4, 0.0, 0.045), (8, 0.012, -0.012), (12, 0.075, 0.0), (18, 0.02, 0.01), (21, 0.0, 0.03), (24, 0.0, 0.01)]


def pose(stick_lift=0.0, sink=0.0, forward=12.0, sway=0.0, back=0.0, on=(1.0, 1.0), step=(0.0, 0.0), hunch=0.0):
    """The stick leans `forward` and `sway` degrees about its tip and the rider goes along with it.
    on: how far the left and the right foot are up on their pads, 0 = on the ground; the hips rise with them. step: how high that foot swings on its way.
    back: how far behind the stick the rider's hips and the feet on the ground are, in metres. hunch: degrees, for sneaking."""
    rotation = lean(rig.fwd, sway) @ lean(rig.pitch_axis, forward)
    turn = rig.turn(rotation); tip = up * stick_lift
    tilt = lambda v: tip + rotation @ (v - tip)
    rig.start(tilt(rig.pelvis + up * (RIDING_LIFT * sum(on) / 2 + stick_lift - sink)) - fwd * (back + HIPS_BACK * sum(on) / 2) * METRE, turn)
    rig.loosen(rotation, nod=160 * sink * (sum(on) == 2), hunch=hunch)      # the back gives as the spring does
    for lr, sgn, up_there, swing in (("L", 1, on[0], step[0]), ("R", -1, on[1], step[1])):
        ground = side * sgn * 0.12 * METRE + up * rig.ankle - fwd * back * METRE
        pad = tilt(side * sgn * 0.17 * METRE + up * (PAD_Z + rig.ankle + stick_lift) - fwd * 0.05 * METRE)      # the ball of the foot on the pad, not the ankle
        grip = tilt(side * sgn * pogo_stick.GRIP[0] * METRE + up * (GRIP_Z + stick_lift))
        hand = rig.turn(rotation @ lean(rig.pitch_axis, -45 * (1 - sum(on) / 2)))      # from the ground the grips are high: the hands turn round them, up to the forearms
        rig.leg(lr, ground.lerp(pad, up_there) + up * swing * METRE, rotation @ (fwd + side * sgn * 0.15), turn if up_there == 1 else rig.turn(Matrix.Identity(3)))
        rig.arm(lr, grip - rig.grip(lr, hand), rotation @ (-fwd * 0.5 + side * sgn * 0.3 - up * 0.8), hand)
    rig.hold_props(turn)
    rig.place_model("PogoStick", Matrix.Translation(tip) @ rotation.to_4x4() @ FACING)
    return rig.local_pose()


for gait, gait_factor in GAITS.items():
    hop = {frame: pose(lift, sink, hunch=HUNCH if gait == "Sneak" else 0) for frame, lift, sink in KEYS}
    for tier, tier_factor in TIERS.items(): write_clip(f"Bob_PogoHop{gait}{tier}", hop, FRAMES, DISTANCE * gait_factor * tier_factor)

# standing still: both feet on the pads, teetering
IDLE_FRAMES = 60
def teeter(f, hunch=0):
    a = 2 * math.pi * f / IDLE_FRAMES
    return pose(0.0, 0.012 + 0.010 * math.cos(2 * a), forward=4 + 2.5 * math.sin(2 * a), sway=3.5 * math.sin(a), hunch=hunch)
for sneak, hunch in (("", 0), ("Sneak", HUNCH)): write_clip(f"Bob_PogoIdle{sneak}", {f: teeter(f, hunch) for f in range(0, IDLE_FRAMES + 1, 3)}, IDLE_FRAMES, 0)

# getting on: stand behind the stick, one foot on its pad, push off, land with both; the last frames hold, and the dismount is the same motion backwards
MOUNT = {0: pose(forward=0, back=0.16, on=(0, 0)), 5: pose(forward=0, back=0.13, on=(0, 0.5), step=(0, 0.10)), 10: pose(forward=1, sink=0.02, back=0.08, on=(0, 1)),
         14: pose(forward=2, sink=0.045, back=0.06, on=(0, 1)), 19: pose(0.02, -0.01, forward=5, back=0.02, on=(0.6, 1), step=(0.06, 0)), 23: pose(0.03, 0.0, forward=6),
         27: pose(0.0, 0.05, forward=6), 31: teeter(0), 36: teeter(0)}
write_clip("Bob_PogoMount", MOUNT, 36, 0)
write_clip("Bob_PogoDismount", {max(0, 31 - f): p for f, p in MOUNT.items() if f < 36} | {36: MOUNT[0]}, 36, 0)
