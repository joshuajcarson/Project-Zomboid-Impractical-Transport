"""How each ride throws its rider: Bob_PogoFall, Bob_TrikeFall, Bob_UniFall, Bob_SkatesFall (the stilts use a clip of the game).
  blender -b -P tools/blender/falls.py              (then look at them: tools/blender/pose_preview.py)
A fall is a list of keys (frame, easing towards it, Key): where the pelvis is, how far the body is pitched, and where hands and feet are, seen from the body.
Every fall ends the way the game lies a character on its back or its front, since the engine takes over from there. The pelvis stays over the character's
position: what it covers forward is the clip's travel, so the rider gets up where they landed."""
import math, pathlib, sys
from dataclasses import astuple, dataclass, replace
from mathutils import Matrix, Vector
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from clipio import blend, write_clip
from rig import METRE, Rig, lean, smooth
import skates_model, tricycle, unicycle

rig = Rig(); up, fwd, side = rig.up, rig.fwd, rig.side
CLEAR = 0.035       # how far joints stay above the floor
FACING = Matrix.Rotation(math.pi, 4, "Z")      # the exported vehicles look towards -y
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
    level: float = 0.0      # 1 = the feet stay level, 0 = they pitch with the body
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
        rig.arm(lr, rig.shoulder(lr) + reach(hand, sgn), body @ (-fwd * 0.6 + side * sgn * 0.6 - up * 0.3))
    lowest = min((rig.to_world @ rig.bones[f"Bip01_{joint}"].matrix.translation).z for joint in ("L_Calf", "R_Calf", "L_Foot", "R_Foot", "L_Hand", "R_Hand", "Head"))
    if lift == 0 and lowest < CLEAR: return show(k, model, CLEAR - lowest)
    rig.props_in_hand()
    if model: rig.place_model(model, Matrix.Translation(fwd * (k.my - k.y) + up * k.mz) @ lean(rig.pitch_axis, k.mpitch).to_4x4() @ FACING)
    return rig.local_pose()


def write_fall(name, keys, lies_on, model=None, bounce=0):
    """The model ends in the hand of the lying rider, where the engine will hold it; it bounces there from frame `bounce` on."""
    last = keys[-1][0]; poses, travel = {}, []
    for (f0, _, a), (f1, ease, b) in zip(keys, keys[1:]):
        for f in range(f0, f1 + 1): k = between(a, b, EASE[ease]((f - f0) / (f1 - f0))); poses[f] = show(k, model); travel.append((f, k.y))
    down = rig.lying(lies_on)
    for f in range(last - SETTLE, last + 1): poses[f] = blend(poses[f], down, smooth((f - last + SETTLE) / SETTLE))
    if model:
        start, end = rig.held(poses[bounce]), rig.held(down)
        for f in range(bounce, last + 1):
            w = (f - bounce) / (last - bounce)
            hop = up * (0.22 * abs(math.sin(2 * math.pi * w)) * (1 - w))      # two hops, the second one low
            at = start.translation.lerp(end.translation, w) + rig.to_armature.to_3x3() @ hop
            poses[f] = rig.with_model_at(poses[f], Matrix.Translation(at) @ start.to_quaternion().slerp(end.to_quaternion(), smooth(w)).to_matrix().to_4x4())
    write_clip(name, poses, last, sorted(dict(travel).items()))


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
], "Back", "PogoStick", bounce=32)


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
], "Back", "Tricycle", bounce=38)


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
], "Front", "Unicycle", bounce=37)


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
    (21, "soft", split(0.13, 0.42, 8, hands=(0.20, -0.18, -0.02))),
    (29, "soft", split(0.13, 0.42, 14, hands=(0.20, -0.20, -0.02))),
    (36, "soft", split(0.12, 0.40, 52, y=0.04, back=0.10, level=0.5, hands=(0.24, 0.06, 0.04))),
    (43, "drop", split(0.08, 0.24, 86, y=0.10, back=0.32, level=0.0, hands=(0.08, 0.10, 0.14))),
    (54, "soft", split(0.06, 0.05, 90, y=0.12, back=0.42, level=0.0, hands=(0.04, 0.06, 0.16))),
], "Front")
