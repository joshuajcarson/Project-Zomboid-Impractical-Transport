"""How each ride throws its rider: Bob_PogoFall, Bob_TrikeFall, Bob_UniFall, Bob_SkatesFall (the stilts use a clip of the game); and Bob_{Pogo,Trike,Uni}GetUp, since
in the game's own get-up the vehicle hangs in a hand that is on the floor, and so sinks into it. For the same reason Bob_{Pogo,Uni}Rest{In,,Out}: sitting on the
ground, the vehicle beside them. Bob_{Pogo,Uni}PickUp and LayDown: from stooping over the vehicle on the ground to where getting on begins, and back. Bob_Skates{GetUp,RestOut}:
up onto the wheels, since the game's own get-up ends on the soles and the rider would float up from there.
  blender -b -P tools/blender/falls.py              (after the clips of getting on, which the get-ups lead into; then look at them: tools/blender/pose_preview.py)
A fall is a list of keys (frame, easing towards it, Key): where the pelvis is, how far the body is pitched, and where hands and feet are, seen from the body.
Every fall ends the way the game lies a character on its back or its front, since the engine takes over from there. The pelvis stays over the character's
position: what it covers forward is the clip's travel, so the rider gets up where they landed. A held vehicle lies beside them until they take it up."""
import bpy, math, pathlib, sys
from dataclasses import astuple, dataclass, replace
from mathutils import Matrix, Vector
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from clipio import blend, write_clip
from pose_preview import MEDIA, attachment, load_x
from rig import METRE, Rig, lean, smooth
import pogo_stick, skates_model, tricycle, unicycle

rig = Rig(); up, fwd, side = rig.up, rig.fwd, rig.side
CLEAR = 0.035       # how far joints stay above the floor
def facing(model): return Matrix.Rotation(0.0 if model == "PogoStick" else math.pi, 4, "Z")      # the exported vehicles look towards -y, but the clips of the pogo stick hold it as it is
SETTLE = 7          # the last frames go over into the game's lying pose
EASE = {"soft": smooth, "even": lambda w: w, "drop": lambda w: w * w, "rise": lambda w: 1 - (1 - w) ** 2}


@dataclass(frozen=True)
class Key:
    """y, z: the pelvis, forward of the start and above the floor. pitch: degrees, 90 = on the front, -90 or 270 = on the back. Hands from the shoulders and feet
    from the hips, along the body: forward, up, outward. my, mz, mpitch: the held model's foot and its pitch, also from the start."""
    y: float = 0.0
    z: float = 0.49
    pitch: float = 0.0
    left_hand: tuple = (0.12, -0.16, 0.05)
    right_hand: tuple = (0.12, -0.16, 0.05)
    left_foot: tuple = (0.0, -0.42, 0.02)
    right_foot: tuple = (0.0, -0.42, 0.02)
    my: float = 0.0
    mz: float = 0.0
    mpitch: float = 0.0
    level: float = 0.0      # 1 = the feet stay level, 0 = they pitch with the body, below 0 = the toes lie back, as on the knees
    def but(self, hands=None, feet=None, **changes):
        if hands: changes |= dict(left_hand=hands, right_hand=hands)
        if feet: changes |= dict(left_foot=feet, right_foot=feet)
        return replace(self, **changes)


def between(a, b, w):
    mix = lambda p, q: tuple(mix(i, j) for i, j in zip(p, q)) if isinstance(p, tuple) else p + (q - p) * w
    return Key(*(mix(p, q) for p, q in zip(astuple(a), astuple(b))))


def show(k, model, lift=0.0):
    """The pose of a key; one with a limb in the ground is lifted out of it."""
    body = lean(rig.pitch_axis, k.pitch); turn = rig.turn(body)
    rig.start(Vector((rig.pelvis.x, 0, k.z + lift)), turn)
    reach = lambda p, sgn: body @ (fwd * p[0] + up * p[1] + side * sgn * p[2])
    for lr, sgn, hand, foot in (("L", 1, k.left_hand, k.left_foot), ("R", -1, k.right_hand, k.right_foot)):
        hip = rig.to_world @ rig.bones[f"Bip01_{lr}_Thigh"].matrix.translation
        rig.leg(lr, hip + reach(foot, sgn), body @ (fwd + side * sgn * 0.25), rig.turn(lean(rig.pitch_axis, k.pitch * (1 - k.level))))
        rig.arm(lr, rig.within(lr, rig.shoulder(lr) + reach(hand, sgn)), body @ (-fwd * 0.9 + side * sgn * 0.3 - up * 0.3))
    lowest = min((rig.to_world @ rig.bones[f"Bip01_{joint}"].matrix.translation).z for joint in ("L_Calf", "R_Calf", "L_Foot", "R_Foot", "L_Hand", "R_Hand", "Head"))
    if lift == 0 and lowest < CLEAR: return show(k, model, CLEAR - lowest)
    rig.props_in_hand()
    if model: rig.place_model(model, Matrix.Translation(fwd * (k.my - k.y) + up * k.mz) @ lean(rig.pitch_axis, k.mpitch).to_4x4() @ facing(model))
    return rig.local_pose()


class Vehicle:
    """A held model that comes to lie on the ground. right, ahead: where its foot is, seen from the lying rider; turn: how it lies;
    grip: where the right hand takes it, in the metres of the model's script."""
    def __init__(self, model, right, ahead, turn, grip):
        self.model = model
        mesh = load_x(MEDIA / f"models_X/ImpracticalTransport/{model}.X", MEDIA / f"textures/ImpracticalTransport/{model}_texture.png")[0]
        self.points = [v.co.copy() for v in mesh.data.vertices]; bpy.data.objects.remove(mesh)
        where = Matrix.Translation(fwd * ahead - side * right) @ turn.to_4x4(); rig.place_model(model, where @ facing(model))
        prop = rig.bones["Bip01_Prop1"].matrix.copy(); self.grip = prop.inverted() @ rig.to_armature @ where @ (Vector((-grip[0], *grip[1:])) * METRE)      # x is the rider's left
        self.lying = self.on_ground(prop, settle=True)
    def on_ground(self, prop, settle=False):
        """The matrix of Bip01_Prop1, raised so that no part of the model is in the floor; settle: also lowered onto it."""
        placed = rig.to_world @ prop @ attachment(self.model); low = min((placed @ p).z for p in self.points)
        return Matrix.Translation(rig.to_armature.to_3x3() @ (up * -low)) @ prop if low < 0 or settle else prop
    def between(self, start, end, w, aside):
        at = start.translation.lerp(end.translation, w) + rig.to_armature.to_3x3() @ aside
        return self.on_ground(Matrix.Translation(at) @ start.to_quaternion().slerp(end.to_quaternion(), smooth(w)).to_matrix().to_4x4())
    def by_grip(self, start, end, w):
        """The grip goes there in a flat curve, and the vehicle swings round it, its foot on the ground."""
        turn = start.to_quaternion().slerp(end.to_quaternion(), smooth(w)).to_matrix().to_4x4(); at = (start @ self.grip).lerp(end @ self.grip, w) + rig.to_armature.to_3x3() @ (fwd * 0.16 * math.sqrt(math.sin(math.pi * min(w, 1 - 1e-9))))      # past the shoulder, not through it
        return self.on_ground(Matrix.Translation(at - turn @ self.grip) @ turn)


def write_fall(name, keys, lies_on, vehicle=None, bounce=0):
    """The vehicle goes its own way from frame `bounce` on: two hops, the second one low, and it lies there."""
    model = vehicle and vehicle.model
    last = keys[-1][0]; poses, travel = {}, []
    for (f0, _, a), (f1, ease, b) in zip(keys, keys[1:]):
        for f in range(f0, f1 + 1): k = between(a, b, EASE[ease]((f - f0) / (f1 - f0))); poses[f] = show(k, model); travel.append((f, k.y))
    down = rig.lying(lies_on)
    for f in range(last - SETTLE, last + 1): poses[f] = blend(poses[f], down, smooth((f - last + SETTLE) / SETTLE))
    if vehicle:
        start = rig.held(poses[bounce])
        for f in range(bounce, last + 1):
            w = (f - bounce) / (last - bounce)
            poses[f] = rig.with_model_at(poses[f], vehicle.between(start, vehicle.lying, w, up * 0.22 * abs(math.sin(2 * math.pi * w)) * (1 - w)))
    write_clip(name, poses, last, sorted(dict(travel).items()))


def low(z, pitch, foot, **changes):
    """Close to the ground, the feet flat on it `foot` in front of the hips."""
    a = math.radians(pitch); down = rig.ankle - z
    return Key(z=z, pitch=pitch, level=1.0).but(**{"feet": (foot * math.cos(a) - down * math.sin(a), foot * math.sin(a) + down * math.cos(a), 0.05)} | changes)
FROM = {      # the keys between lying there and standing up
    "Back": [(14, low(0.10, -35, 0.30, hands=(-0.16, -0.26, 0.10))), (25, low(0.12, 12, 0.24, hands=(0.22, -0.12, 0.05))), (38, low(0.21, 38, 0.05, hands=(0.18, -0.26, 0.04)))],
    "Front": [(12, low(0.17, 74, -0.40, level=-1.2, hands=(0.36, 0.04, 0.08))), (25, low(0.24, 72, -0.14, level=-1.2, hands=(0.43, 0.0, 0.06))), (38, low(0.24, 38, 0.02, hands=(0.18, -0.26, 0.04)))],
}
ELBOW = -side - up * 0.5 - fwd * 0.2
def take_hold(pose, grip):
    """The pose with the right hand around `grip`, a point in the world, and how far the palm is off it: an arm is only so long."""
    rig.take(pose); hand = rig.bones["Bip01_R_Hand"]; palm = lambda: rig.to_world @ hand.matrix @ rig.prop_offset["Bip01_R_Hand"].translation
    for _ in range(24):      # the palm turns with the forearm, so it takes a few goes; half the way each time, or it swings to and fro
        before = palm(); rig.arm("R", rig.to_world @ hand.matrix.translation + (grip - before) * 0.5, ELBOW)
    if (palm() - before).length > 0.005: sys.exit("the hand does not come to rest at the grip")
    return rig.local_pose(), palm() - grip
def starting(lies_on): return seated(0) if lies_on == "Seat" else show(STOOP, None) if lies_on == "Stoop" else rig.lying(lies_on)
def write_get_up(name, lies_on, vehicle, take=32, stands=54, last=62, clip=None, by_grip=False):
    """From lying there (or sitting, lies_on="Seat", or bent over it, "Stoop") to the first pose of getting on. The right hand holds the vehicle from frame `take` until it `stands`."""
    up_again = rig.first_pose(MEDIA / f"anims_X/Bob/Bob_{name}Mount.X"); held = rig.held(up_again)
    keys = [(0, starting(lies_on)), *((f, show(k, None)) for f, k in FROM[lies_on]), (last, up_again)]; poses = {}
    for (f0, a), (f1, b) in zip(keys, keys[1:]):
        for f in range(f0, f1 + 1): poses[f] = blend(a, b, smooth((f - f0) / (f1 - f0)))
    for f in range(last + 1):
        w = smooth(max(0.0, min(1.0, (f - take) / (stands - take)))); prop = vehicle.by_grip(vehicle.lying, held, w) if by_grip else vehicle.between(vehicle.lying, held, w, (fwd - side * 0.6) * 0.28 * math.sin(math.pi * w))      # round the knees, not through them
        reach = smooth(max(0.0, min(1.0, (f - take + 10) / 10, (last - f) / 8)))
        if reach:
            holding, off = take_hold(poses[f], rig.to_world @ prop @ vehicle.grip); poses[f] = blend(poses[f], holding, reach)
            if f == take and off.length > 0.06: sys.exit(f"{name}: the vehicle lies {off.length:.2f} out of reach")
            if take <= f <= stands:      # the vehicle comes to the hand for the last bit
                follow = smooth(min(1.0, (f - take) / 4, (stands - f) / 4)); prop = vehicle.on_ground(Matrix.Translation(rig.to_armature.to_3x3() @ off * follow) @ prop)
        if last - 8 < f <= stands:      # the arm already goes over into the pose of getting on, and the hand stays on the grip
            rig.take(poses[f]); hand = rig.bones["Bip01_R_Hand"].matrix.copy(); palm = hand @ rig.prop_offset["Bip01_R_Hand"].translation
            elbow = rig.to_world @ rig.bones["Bip01_R_Forearm"].matrix.translation - rig.shoulder("R")
            fore = rig.bones["Bip01_R_Forearm"]; rolled, was = fore.matrix.to_3x3(), hand.translation - fore.matrix.translation
            rig.arm("R", rig.to_world @ (hand.translation + prop @ vehicle.grip - palm), elbow, hand.to_3x3() @ rig.idle_hand["Bip01_R_Hand"].inverted())
            placed = rig.bones["Bip01_R_Hand"].matrix.copy(); now = placed.translation - fore.matrix.translation      # the forearm keeps its roll (rig.hold), or it jumps where the two poses meet
            fore.matrix = Matrix.Translation(fore.matrix.translation) @ (was.rotation_difference(now).to_matrix() @ rolled).to_4x4(); bpy.context.view_layer.update()
            rig.bones["Bip01_R_Hand"].matrix = placed; bpy.context.view_layer.update(); poses[f] = rig.local_pose()
        poses[f] = rig.with_model_at(poses[f], prop)
    write_clip(clip or f"Bob_{name}GetUp", poses, last, 0.0)
    return poses


def seated(breath):
    """The way the game sits on the ground (joints measured in Bob_SitGround_Idle): the left leg folded under, the right knee up with the wrist hanging over it, the left hand on the floor."""
    turned = lambda pitch, yaw=0: rig.turn(lean(up, yaw) @ lean(rig.pitch_axis, pitch))
    rig.start(Vector((rig.pelvis.x, 0, 0.086)), turned(-26)); rig.loosen(lean(rig.pitch_axis, -26), tilt=20, nod=40 + 1.5 * breath)      # slouched, the left shoulder down
    at = lambda ahead, height, left: fwd * ahead + up * height + side * left
    rig.leg("L", at(0.11, 0.045, -0.10), fwd + side - up * 0.25, turned(0, -80)); rig.leg("R", at(0.23, 0.07, -0.08), up + fwd * 0.3 - side * 0.1, turned(0))
    rig.arm("L", at(-0.05, 0.09, 0.17), side * 0.3 - fwd, turned(-40, -50)); rig.arm("R", at(0.21, 0.29, -0.03), up * 0.3 - side, turned(-40))
    rig.props_in_hand()
    return rig.local_pose()
STOOP = low(0.18, 58, 0.06, hands=(0.12, -0.25, 0.03)); FROM["Stoop"] = []      # bent over the vehicle, hand on it
FROM["Seat"] = [(14, low(0.17, 52, 0.05, hands=(0.18, -0.26, 0.04)))]
def write_rest(name, vehicle):
    """Off the ride, down with it in the hand, a breather beside it, and up again to where getting on begins."""
    riding = rig.first_pose(MEDIA / f"anims_X/Bob/Bob_{name}Idle.X"); held = rig.held(riding); rises, last, off = write_get_up(name, "Seat", vehicle, take=12, stands=38, last=40, clip=f"Bob_{name}RestOut"), 40, 10
    beside = rig.held(rises[last])
    down = {f + off: rises[last - f] for f in range(last + 1)}      # the same way back
    for f in range(off): w = smooth(f / off); down[f] = rig.with_model_at(blend(riding, rises[last], w), vehicle.between(held, beside, w, Vector((0, 0, 0))))
    write_clip(f"Bob_{name}RestIn", down, last + off, 0.0)
    write_clip(f"Bob_{name}Rest", {f: rig.with_model_at(seated(math.sin(2 * math.pi * f / 100)), vehicle.lying) for f in range(0, 101, 5)}, 100, 0.0)


def write_pick_up(name, vehicle):
    last = 24; up = write_get_up(name, "Stoop", vehicle, take=0, stands=20, last=last, clip=f"Bob_{name}PickUp", by_grip=True)
    write_clip(f"Bob_{name}LayDown", {last - f: pose for f, pose in up.items()}, last, 0.0)


# The spring is pressed much too far and throws the rider into a somersault, flat on the back; the stick hops once more and falls over.
ON_PADS = Key(z=0.72, pitch=12, mpitch=12).but(hands=(0.22, -0.20, 0.0), feet=(0.10, -0.38, 0.03))
BALL = dict(hands=(0.22, -0.18, 0.0), feet=(0.22, -0.14, 0.03))
write_fall("Bob_PogoFall", [
    (0, "", ON_PADS),
    (7, "soft", ON_PADS.but(y=0.02, z=0.56, pitch=24, feet=(0.16, -0.24, 0.05), mpitch=16)),
    (11, "drop", ON_PADS.but(y=0.12, z=0.95, pitch=40, hands=(0.18, 0.10, 0.08), feet=(-0.04, -0.42, 0.03), mz=0.10, mpitch=20)),
    (21, "rise", Key(y=0.50, z=1.45, pitch=175, my=0.10, mz=0.28, mpitch=45).but(**BALL)),
    (32, "drop", Key(y=0.95, z=0.12, pitch=268, my=0.30, mz=0.05, mpitch=80).but(hands=(0.05, 0.10, 0.22), feet=(0.36, -0.12, 0.08))),
    (37, "rise", Key(y=1.00, z=0.17, pitch=272, my=0.40, mz=0.10, mpitch=84).but(hands=(0.12, 0.08, 0.24), feet=(0.30, -0.25, 0.12))),
    (42, "drop", Key(y=1.02, z=0.09, pitch=270, my=0.45, mz=0.03, mpitch=90).but(hands=(0.02, 0.05, 0.24), feet=(0.05, -0.42, 0.06))),
    (50, "soft", Key(y=1.02, z=0.08, pitch=270, my=0.50, mz=0.03, mpitch=90).but(hands=(0.02, 0.05, 0.24), feet=(0.0, -0.42, 0.06))),
], "Back", POGO := Vehicle("PogoStick", 0.58, -0.50, lean(up, -40) @ lean(rig.pitch_axis, 90), pogo_stick.GRIP), bounce=32)
write_rest("Pogo", Vehicle("PogoStick", 0.56, -0.50, lean(up, -32) @ lean(rig.pitch_axis, 90), pogo_stick.GRIP))      # further ahead than after a fall: within reach of the hand
write_pick_up("Pogo", Vehicle("PogoStick", -0.02, 0.94, lean(rig.pitch_axis, -90), pogo_stick.GRIP))      # its handlebar at the rider's feet
write_get_up("Pogo", "Back", POGO, stands=61)      # the hand stays on the stick, so it comes up along with the rider


# The front wheel comes up, hangs there while the rider paddles with the arms, and over it goes: on the back, still seated, feet in the air.
AXLE = Vector((0, -0.22, 0.11)) * METRE
SEATED = Vector((0, -0.02 * METRE, tricycle.SEAT[2] * METRE + 0.05 * METRE - 0.015))
def tipped(tip, y=0.0, **limbs):
    turned = lambda v: AXLE + lean(rig.pitch_axis, -tip) @ (v - AXLE)
    hips, foot = turned(SEATED), turned(Vector((0, 0, 0)))
    return Key(y=hips.y + y, z=max(hips.z, 0.09), pitch=-6 - tip, my=foot.y + y, mz=foot.z, mpitch=-tip).but(**{"hands": (0.30, -0.12, 0.0), "feet": (0.33, -0.18, 0.04)} | limbs)
write_fall("Bob_TrikeFall", [
    (0, "", tipped(0)),
    (9, "soft", tipped(34)),
    (13, "soft", tipped(30, hands=(0.26, 0.10, 0.06))),
    (17, "soft", tipped(40, left_hand=(0.10, 0.28, 0.08), right_hand=(0.28, -0.05, 0.10), feet=(0.38, -0.12, 0.10))),
    (21, "soft", tipped(37, left_hand=(0.28, -0.05, 0.10), right_hand=(0.10, 0.28, 0.08), feet=(0.36, -0.16, 0.12))),
    (31, "drop", tipped(88, hands=(0.12, 0.20, 0.18), feet=(0.42, -0.02, 0.10))),
    (35, "rise", tipped(82, hands=(0.18, 0.10, 0.20), left_foot=(0.40, 0.05, 0.14), right_foot=(0.36, -0.16, 0.14))),
    (40, "soft", tipped(90, hands=(0.05, 0.10, 0.24), left_foot=(0.34, -0.18, 0.14), right_foot=(0.42, 0.0, 0.14))),
    (52, "soft", tipped(90, z=0.08, pitch=-90, hands=(0.02, 0.05, 0.24), feet=(0.0, -0.42, 0.06))),
], "Back", TRIKE := Vehicle("Tricycle", 0.80, 0.05, lean(fwd, 90), tricycle.GRIP), bounce=38)
write_get_up("Trike", "Back", TRIKE)


# Back, forward, back again with the arms going round, and then like a felled tree, stiff, flat on the face.
SADDLE, WHEEL = 0.62, unicycle.HUB[2] * METRE
def leaning(pitch, **changes):
    a = math.radians(pitch); return Key(y=SADDLE * math.sin(a), z=max(SADDLE * math.cos(a), 0.07), pitch=pitch, mz=WHEEL * (1 - math.cos(a)), mpitch=pitch).but(**{"feet": (0.14, -0.36, 0.04)} | changes)
OUT, HIGH, LOW, FRONT = (0.02, 0.0, 0.32), (0.05, 0.28, 0.12), (0.05, -0.24, 0.16), (0.30, 0.0, 0.08)
write_fall("Bob_UniFall", [
    (0, "", leaning(3, hands=OUT)),
    (6, "soft", leaning(-13, left_hand=HIGH, right_hand=LOW)),
    (12, "soft", leaning(17, left_hand=FRONT, right_hand=HIGH)),
    (17, "soft", leaning(-9, left_hand=LOW, right_hand=FRONT)),
    (22, "soft", leaning(12, hands=HIGH, feet=(0.02, -0.42, 0.02))),
    (26, "soft", leaning(14, hands=LOW, feet=(0.0, -0.43, 0.01))),
    (37, "drop", leaning(90, hands=LOW, feet=(0.0, -0.43, 0.01))),
    (40, "rise", leaning(86, z=0.12, hands=(0.02, -0.20, 0.20), feet=(-0.10, -0.40, 0.05))),
    (44, "drop", leaning(90, hands=(0.02, 0.05, 0.24), feet=(0.0, -0.43, 0.05))),
    (52, "soft", leaning(90, z=0.05, hands=(0.02, 0.05, 0.24), feet=(0.0, -0.43, 0.05))),
], "Front", UNI := Vehicle("Unicycle", 0.76, 0.04, lean(fwd, 90), unicycle.GRIP), bounce=37)
write_rest("Uni", UNI)
write_get_up("Uni", "Front", UNI)
write_pick_up("Uni", Vehicle("Unicycle", 0.10, 0.88, lean(up, -90) @ lean(fwd, 90), unicycle.GRIP))


# The skates roll apart sideways, all the way down. A moment to take that in, hands on the floor, then the chest goes down between them and the legs swing in
# behind: flat on the belly, where the push-up of getting up begins.
SOLE = rig.ankle + skates_model.RAISE - 0.015      # the ankle above the floor, seen from the hip joint
def split(z, apart, pitch=0, back=0.0, level=1.0, **changes):
    """apart: each foot from its hip, sideways; back: how far behind it. Both feet on the floor, however far the body is pitched."""
    a = math.radians(pitch); down = SOLE - z
    return Key(z=z, pitch=pitch, level=level).but(**{"feet": (-back * math.cos(a) - down * math.sin(a), down * math.cos(a) - back * math.sin(a), apart)} | changes)
write_fall("Bob_SkatesFall", [
    (0, "", split(0.48, 0.04, 8)),
    (5, "soft", split(0.45, 0.14, 12, hands=(0.10, 0.02, 0.24))),
    (15, "drop", split(0.13, 0.42, 6, hands=(0.02, 0.24, 0.18))),
    (18, "rise", split(0.16, 0.41, 10, hands=(0.06, 0.16, 0.22))),
    (21, "soft", split(0.13, 0.42, 8, hands=(0.20, -0.02, 0.10))),
    (25, "soft", split(0.13, 0.42, 11, hands=(0.20, -0.18, -0.02))),
    (29, "soft", split(0.13, 0.42, 14, hands=(0.20, -0.20, -0.02))),
    (36, "soft", split(0.12, 0.40, 52, y=0.04, back=0.10, level=0.5, hands=(0.24, 0.06, 0.04))),
    (43, "drop", split(0.08, 0.24, 86, y=0.10, back=0.32, level=0.0, hands=(0.08, 0.10, 0.14))),
    (54, "soft", split(0.06, 0.05, 90, y=0.12, back=0.42, level=0.0, hands=(0.04, 0.06, 0.16))),
], "Front")


def write_up_on_wheels(clip, lies_on, last):
    """Up again with the skates on: the keys of the other get-ups, but with the feet a wheel's height above the floor."""
    end = rig.first_pose(MEDIA / "anims_X/Bob/Bob_SkateIdle.X")
    wheels = lambda k: k.but(z=k.z + skates_model.RAISE) if k.level > 0 else k      # not on the knees; the feet are seen from the hips and come along
    keys = [(0, starting(lies_on)), *((f, show(wheels(k), None)) for f, k in FROM[lies_on]), (last, end)]; poses = {}
    for (f0, a), (f1, b) in zip(keys, keys[1:]):
        for f in range(f0, f1 + 1): poses[f] = blend(a, b, smooth((f - f0) / (f1 - f0)))
    write_clip(clip, poses, last, 0.0)
write_up_on_wheels("Bob_SkatesGetUp", "Front", 58)
write_up_on_wheels("Bob_SkatesRestOut", "Seat", 34)
