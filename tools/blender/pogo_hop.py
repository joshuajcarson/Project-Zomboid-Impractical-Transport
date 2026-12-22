"""The pogo stick's clips: Bob_PogoHop{,Run,Sprint}{,T1,T2}, Bob_PogoIdle, Bob_PogoMount, Bob_PogoDismount.
  blender -b -P tools/blender/pogo_hop.py            (then look at them: tools/blender/pose_preview.py)
Feet on the pads, hands on the grips of tools/blender/pogo_stick.py, which stands at the world origin; the whole rider leans forward about its tip."""
import pathlib, sys
from mathutils import Matrix
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from clipio import blend, write_clip
from rig import METRE, TIERS, Rig, lean

rig = Rig(); up, fwd, side = rig.up, rig.fwd, rig.side
FRAMES = 24                     # one hop = 0.8 s (the Lua's bounce.period)
DISTANCE = 0.44                 # travel per hop: 0.86 tiles/s in the game
GAITS = {"": 1.0, "Run": 1.7, "Sprint": 2.2}      # clip name suffix -> travel factor
LEAN = lean(rig.pitch_axis, 12)
GRIP_Z, PAD_Z = 0.92 * METRE, 0.3 * METRE

length = lambda a, b: (rig.rest[a].translation - rig.rest[b].translation).length
arm_length = length("Bip01_L_UpperArm", "Bip01_L_Forearm") + length("Bip01_L_Forearm", "Bip01_L_Hand")
shoulder_above_hip = (rig.to_world @ rig.rest["Bip01_L_UpperArm"].translation).z - rig.hip_z
RIDING_LIFT = (GRIP_Z + 0.8 * arm_length - shoulder_above_hip) - rig.hip_z     # grips 0.8 of an arm below the shoulders: nearly straight arms, knees moderately bent

# (frame, stick lift, body sink relative to the stick): crouch, push off, airborne, descend, land
KEYS = [(0, 0.0, 0.01), (4, 0.0, 0.045), (8, 0.012, -0.012), (12, 0.075, 0.0), (18, 0.02, 0.01), (21, 0.0, 0.03), (24, 0.0, 0.01)]


def pose(stick_lift, sink, standing=False):
    """standing: both feet on the ground astride the stick and no lean, hands on the grips; otherwise feet on the pads and the forward lean."""
    rotation = Matrix.Identity(3) if standing else LEAN
    turn = rig.turn(rotation); tip = up * stick_lift
    tilt = lambda v: tip + rotation @ (v - tip)
    rig.start(tilt(rig.pelvis + up * ((0 if standing else RIDING_LIFT) + stick_lift - sink)), turn)
    for lr, sgn in (("L", 1), ("R", -1)):
        foot = tilt(side * sgn * (0.12 if standing else 0.17) * METRE + up * ((0 if standing else PAD_Z) + rig.ankle + stick_lift))
        grip = tilt(side * sgn * 0.14 * METRE + up * (GRIP_Z + stick_lift))
        rig.leg(lr, foot, rotation @ (fwd + side * sgn * 0.15), turn)
        rig.arm(lr, grip - rig.grip(lr, turn), rotation @ (-fwd * 0.5 + side * sgn * 0.3 - up * 0.8), turn)
    rig.hold_props()            # no lean here: the stick's own lean is in its attachment (ImpracticalTransport_models.txt), carried by this bone it showed up sideways
    return rig.local_pose()


hop = {frame: pose(lift, sink) for frame, lift, sink in KEYS}
for gait, gait_factor in GAITS.items():
    for tier, tier_factor in TIERS.items(): write_clip(f"Bob_PogoHop{gait}{tier}", hop, FRAMES, DISTANCE * gait_factor * tier_factor)
stand = pose(0.0, 0.0, standing=True)
write_clip("Bob_PogoIdle", {0: stand, 12: stand}, 12, 0)
MOUNT_FRAMES = 24               # from standing with the stick in hand to the first crouch of a hop; the dismount is the same motion backwards
write_clip("Bob_PogoMount", {0: stand, MOUNT_FRAMES // 2: blend(stand, hop[0], 0.5), MOUNT_FRAMES: hop[0]}, MOUNT_FRAMES, 0)
write_clip("Bob_PogoDismount", {0: hop[FRAMES], MOUNT_FRAMES // 2: blend(hop[FRAMES], stand, 0.5), MOUNT_FRAMES: stand}, MOUNT_FRAMES, 0)
