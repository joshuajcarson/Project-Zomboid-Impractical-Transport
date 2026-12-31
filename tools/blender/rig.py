"""The game's survivor as a posable skeleton, for the scripts that make the clips (pogo_hop, tricycle_ride, unicycle_ride, skates_glide, stilts_gait, falls).
  rig = Rig()                             loads the body and the standing pose of Bob_Idle
  rig.start(pelvis, turn)                 every bone back to rest, then the pelvis at a world position, turned
  rig.leg("L", target, knee, turn)        ankle to a world position; the knee bends towards `knee` (a world direction); without `turn` the foot follows the shin
  rig.arm("L", target, elbow, turn)       the same for a hand, which keeps the orientation it has in Bob_Idle, or without `turn` follows the forearm
  rig.hold("L", point, elbow, turn)       a hand on a handlebar, palm down, in line with its forearm
  rig.within("L", target)                 for a hand in the air: the target, drawn in where the arm would have to be straight for it
  rig.hold_props(...)                     the bones that held models hang off
  rig.place_model(model, where)           the held model exactly there (a world matrix), whatever the hands do
  rig.loosen(body, tilt, twist, nod)     the back gives while the head keeps still; hunch=HUNCH: sneaking
  rig.bend(bone, rotation)                a twist or bend of the back, the neck or a shoulder; before the limbs that hang off it
  pose = rig.local_pose()                 {bone: bone-local matrix}, what clipio.write_clip takes
Targets are world positions in game units: rig.fwd, rig.side (the rider's left) and rig.up are the axes, the floor is z = 0. `turn` comes from rig.turn(matrix).
A clip's travel decides how fast the rider moves (docs/research/engine-notes.md), so each speed is a clip of its own: a gait times a tier of TIERS."""
import bpy, math, pathlib, sys
from mathutils import Matrix, Vector
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import zomboid_x as zx
from clipio import BODY, FPS
from pogo_stick import GAME_UNITS_PER_METRE as METRE

TIERS = {"": 1.0, "T1": 0.6, "T2": 0.3}      # clip name suffix -> share of the full travel; the Lua picks the tier (loose ground, a tired rider)
TILES_PER_TRAVEL_SECOND = 1.45               # measured with the pogo: tiles/s in the game per (Translation_Data travel / clip seconds)
HUNCH = 32                                   # degrees, a sneaking rider: rig.loosen
ANKLE, WRIST = (15, 130), 105                # degrees the joints go: toes against the shin (0 = pointed), hand against forearm (scripts/check_poses.py has the game's own limits)
EASY, CURL = 20, 70                            # degrees a hand on a grip bends up against the forearm, and the fingers round the grip
PALM = 0.062, 0.030                            # from the wrist to the middle of the grip: along the hand, and out of the palm
PROP = {"Bip01_R_Hand": "Bip01_Prop1", "Bip01_L_Hand": "Bip01_Prop2"}      # held models are attached to these bones, not to the hands


def travel(tiles_per_second, frames): return tiles_per_second * (frames / FPS) / TILES_PER_TRAVEL_SECOND
def surge(distance, frames, speed):
    """Travel keys for write_clip that cover `distance` like an even pace would, but faster and slower on the way: speed(phase), 0 .. 1 through the clip, in any unit."""
    steps = [speed((f + 0.5) / frames) for f in range(frames)]
    return [(f, distance * sum(steps[:f]) / sum(steps)) for f in range(frames + 1)]
# A stomp for the legs of a rider, in time with the game's Bob_AttackFloorStamp, which moves the rest: up, down on frame 13 (when it hits), leaning on it, and back.
# (frame, right foot forward, its height 0 .. 1, hips forward, down and towards the left foot), distances in game units
STOMP_FRAMES = 38
STOMP = [(0, 0, 0, 0, 0, 0), (2, 0, 0, 0, 0, 0.02), (9, 0.13, 1, 0.01, 0, 0.045), (10, 0.15, 1, 0.02, 0, 0.045), (13, 0.23, 0, 0.09, 0.03, 0.035), (17, 0.23, 0, 0.11, 0.05, 0.02),
         (27, 0.23, 0, 0.10, 0.04, 0.025), (31, 0.10, 0.12, 0.03, 0.01, 0.03), (35, 0, 0, 0, 0, 0), (38, 0, 0, 0, 0, 0)]


def stomp_at(f):
    """The row of STOMP at a frame, without the frame."""
    a, b = next((a, b) for a, b in zip(STOMP, STOMP[1:]) if f <= b[0]); w = smooth((f - a[0]) / (b[0] - a[0]))
    return tuple(p + (q - p) * w for p, q in zip(a[1:], b[1:]))


def smooth(w): return w * w * (3 - 2 * w)
def lean(axis, degrees): return Matrix.Rotation(math.radians(degrees), 3, axis)


class Rig:
    def __init__(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.obj, _, self.bind, _ = zx.import_body(BODY)
        bpy.context.view_layer.update()
        self.bones = self.obj.pose.bones
        self.order = [b.name for b in self.obj.data.bones]          # parents come before children
        # The models' attachments were measured against the hands of Bob_Idle, so riders must keep that hand orientation and the props' offset from the hand.
        self._show("Bob/Bob_Idle.X")
        self.idle_hand = {hand: self.bones[hand].matrix.to_3x3().copy() for hand in PROP}
        self.prop_offset = {hand: self.bones[hand].matrix.inverted() @ self.bones[prop].matrix for hand, prop in PROP.items()}
        self.idle = self.local_pose()                               # standing: where mount clips start and dismount clips end
        self._hide()
        self.rest = {b.name: b.matrix_local.copy() for b in self.obj.data.bones}
        self.to_world, self.to_armature = self.obj.matrix_world, self.obj.matrix_world.inverted()
        world = lambda bone: self.to_world @ self.rest[bone].translation
        self.up = Vector((0, 0, 1))
        self.fwd = world("Bip01_L_Toe0") - world("Bip01_L_Foot"); self.fwd.z = 0; self.fwd.normalize()
        self.side = self.up.cross(self.fwd)
        if (world("Bip01_L_Hand") - world("Bip01_R_Hand")).dot(self.side) < 0: self.side = -self.side
        self.pitch_axis = self.up.cross(self.fwd)                   # a positive turn about it tips the rider forward (`side` may be flipped, do not use it)
        self.pelvis, self.hip_z, self.ankle = world("Bip01"), world("Bip01_L_Thigh").z, world("Bip01_L_Foot").z

    def _show(self, clip):
        """The first frame of one of the game's clips, or of any clip by its full path."""
        zx.import_animation(BODY.parents[2] / "anims_X" / clip, self.obj, self.bind, "shown", fps=FPS)
        bpy.context.scene.frame_set(0); bpy.context.view_layer.update()

    def _hide(self):
        self.obj.animation_data_clear()
        for p in self.bones: p.rotation_mode = "QUATERNION"

    def lying(self, side):
        """How a fallen character lies, side = "Back" or "Front": where fall clips end, because the engine goes on from there."""
        return self.first_pose(next((BODY.parents[2] / "anims_X/Zombie").glob(f"Zombie_Idle_FloorOn{side}.[xX]")))

    def first_pose(self, clip):
        """The pose a clip file starts with, the held model included."""
        self._show(clip); pose = self.local_pose(); self._hide(); return pose

    def turn(self, rotation):
        """A world rotation in the armature's axes."""
        return self.to_armature.to_3x3() @ rotation @ self.to_world.to_3x3()

    def start(self, pelvis, turn):
        for p in self.bones: p.matrix_basis = Matrix.Identity(4)
        bpy.context.view_layer.update()
        self.bones["Bip01"].matrix = Matrix.Translation(self.to_armature @ pelvis) @ (turn @ self.rest["Bip01"].to_3x3()).to_4x4()
        bpy.context.view_layer.update()

    def leg(self, lr, target, knee, turn=None):
        foot = f"Bip01_{lr}_Foot"
        self._limb(f"Bip01_{lr}_Thigh", f"Bip01_{lr}_Calf", foot, target, knee, turn and turn @ self.rest[foot].to_3x3())

    def arm(self, lr, target, elbow, turn=None):
        hand = f"Bip01_{lr}_Hand"
        self._limb(f"Bip01_{lr}_UpperArm", f"Bip01_{lr}_Forearm", hand, target, elbow, turn and turn @ self.idle_hand[hand])

    def grip(self, lr, turn):
        """From the hand bone to the model it holds, in the world: put the hand at (grip point - this)."""
        hand = f"Bip01_{lr}_Hand"
        return self.to_world.to_3x3() @ (turn @ self.idle_hand[hand]) @ self.prop_offset[hand].translation

    def hold(self, lr, point, elbow, turn):
        """A hand on a bar that runs across the rider, its axis at the world position `point`: the palm on top, the fingers round it. turn: a world rotation, the bar's.
        The hand follows the forearm, and the forearm takes half of the turn from thumb up to palm down, or the wrist is wrung."""
        fore, hand, finger, thumb = (f"Bip01_{lr}_{bone}" for bone in ("Forearm", "Hand", "Finger1", "Finger0"))
        square = lambda v, to: (v - v.dot(to) * to).normalized()
        axes = lambda along, inward: Matrix((along, inward, along.cross(inward))).transposed()
        rest = lambda bone: self.to_world @ self.rest[bone].translation
        inward = turn @ (self.side * (-1 if lr == "L" else 1)); down = 1 if lr == "R" else -1      # along x inward is the palm's side on the right, its back on the left
        flat = (rest(finger) - rest(hand)).normalized(); flat = axes(flat, square(rest(thumb) - rest(hand), flat))
        along = turn @ self.fwd
        for _ in range(5):      # the forearm moves with the hand
            palm = along.cross(inward) * down
            rotation = self.turn(axes(along, inward) @ flat.transposed()) @ self.rest[hand].to_3x3()
            self._limb(f"Bip01_{lr}_UpperArm", fore, hand, point - along * PALM[0] - palm * PALM[1], elbow, rotation)
            limb = self.to_world.to_3x3() @ (self.bones[hand].matrix.translation - self.bones[fore].matrix.translation)
            along = lean(palm.cross(along), EASY) @ square(limb, inward)      # knuckles up
        placed = self.bones[hand].matrix.copy(); limb.normalize()
        bent = placed.to_3x3() @ (self.bones[fore].matrix.to_3x3() @ self.rest[fore].to_3x3().inverted() @ self.rest[hand].to_3x3()).inverted()      # against a hand that just hangs on the forearm
        q = (self.to_world.to_3x3() @ bent @ self.to_armature.to_3x3()).to_quaternion(); twist = 2 * math.atan2(Vector(q[1:]).dot(limb), q.w); twist = (twist + math.pi) % (2 * math.pi) - math.pi
        self.bend(fore, Matrix.Rotation(twist / 2, 3, limb)); self.bones[hand].matrix = placed; bpy.context.view_layer.update()
        self.bend(finger, lean(along.cross(palm), CURL)); self.bend(thumb, lean(along.cross(palm), CURL / 2))

    def within(self, lr, target):
        """Never quite straight, and slowing down towards it: an elbow that reaches full stretch locks, and snaps when it leaves it."""
        joints = [self.rest[f"Bip01_{lr}_{bone}"].translation for bone in ("UpperArm", "Forearm", "Hand")]
        arm = (joints[1] - joints[0]).length + (joints[2] - joints[1]).length; soft, most = 0.85 * arm, 0.97 * arm
        reach = target - self.shoulder(lr); d = reach.length
        return target if d <= soft else self.shoulder(lr) + reach / d * (soft + (most - soft) * (1 - math.exp((soft - d) / (most - soft))))

    def shoulder(self, lr): return self.to_world @ self.bones[f"Bip01_{lr}_UpperArm"].matrix.translation

    def props_in_hand(self):
        """The prop bones as they sit in the hands of Bob_Idle: for free hands, which may carry anything."""
        for hand, prop in PROP.items(): self.bones[prop].matrix = self.bones[hand].matrix @ self.prop_offset[hand]
        bpy.context.view_layer.update()

    def hold_props(self, turn=None, right_at=None):
        """The prop bones follow the hands but keep the orientation of Bob_Idle, turned by `turn`. right_at: hold the right one at this world position instead."""
        for hand, prop in PROP.items():
            at = (self.bones[hand].matrix @ self.prop_offset[hand]).translation
            if right_at is not None and prop == "Bip01_Prop1": at = self.to_armature @ right_at
            rotation = self.idle_hand[hand] if turn is None else turn @ self.idle_hand[hand]
            self.bones[prop].matrix = Matrix.Translation(at) @ (rotation @ self.prop_offset[hand].to_3x3()).to_4x4()
        bpy.context.view_layer.update()

    def place_model(self, model, where):
        """Holds the model (PogoStick, ...) at `where`: a world matrix for the model as its script builds it, z up. Call it after hold_props."""
        from pose_preview import attachment
        upright = Matrix.Rotation(math.pi / 2, 4, "X")               # the .X files are y up
        self.bones["Bip01_Prop1"].matrix = self.to_armature @ where @ upright @ attachment(model).inverted()
        bpy.context.view_layer.update()

    def bend(self, bone, rotation):
        """Turns a bone where it is by a world rotation; whatever hangs off it comes along."""
        b = self.bones[bone]; at = b.matrix.translation.copy()
        b.matrix = Matrix.Translation(at) @ (self.turn(rotation) @ b.matrix.to_3x3()).to_4x4()
        bpy.context.view_layer.update()

    def loosen(self, body, tilt=0.0, twist=0.0, nod=0.0, hunch=0.0):
        """The back is not a board. In degrees, on top of `body`: the shoulders tilt to the right, twist to the left and nod forward, and the head mostly does not;
        hunch: a round back with the eyes on the road, for sneaking (HUNCH). Before the arms: they hang off the neck."""
        def about(t, w, n): return body @ lean(self.up, w) @ lean(self.fwd, t) @ lean(self.pitch_axis, n) @ body.inverted()
        for bone in ("Bip01_Spine", "Bip01_Spine1"): self.bend(bone, about(tilt / 2, twist / 2, (nod + hunch) / 2))
        self.bend("Bip01_Neck", about(-0.7 * tilt, -0.7 * twist, -0.7 * nod - 0.8 * hunch))

    def look_up(self, degrees):
        """Tips the head back, so a rider who leans forward still sees where they are going. Before the arms: they hang off the neck."""
        self.bend("Bip01_Neck", lean(self.pitch_axis, -degrees))

    def local_pose(self):
        local = {}
        for bone in self.order:
            parent = self.bones[bone].parent
            local[bone] = (parent.matrix.inverted() @ self.bones[bone].matrix) if parent else self.bones[bone].matrix.copy()
        return local

    def standing(self, back):
        """Bob_Idle, stepped back by `back`."""
        pose = {bone: m.copy() for bone, m in self.idle.items()}
        to_parent = (self.to_world @ self.bones["Bip01"].parent.matrix).to_3x3().inverted()      # Bip01 is keyed in its parent's axes, which are turned 90 degrees about x
        pose["Bip01"].translation = pose["Bip01"].translation + to_parent @ (-self.fwd * back)
        return pose

    def take(self, pose):
        """Puts the skeleton in a pose that local_pose gave."""
        for bone in self.order:
            parent = self.bones[bone].parent
            self.bones[bone].matrix = (parent.matrix @ pose[bone]) if parent else pose[bone].copy()
            bpy.context.view_layer.update()

    def held(self, pose):
        """The matrix of Bip01_Prop1, which with_model_at takes, in a pose."""
        self.take(pose); return self.bones["Bip01_Prop1"].matrix.copy()

    def with_model_at(self, pose, model):
        """The pose with the held model left at `model` (a matrix of Bip01_Prop1) however the hand moves: the rider gets on and off, the vehicle stays."""
        self.take(pose)
        self.bones["Bip01_Prop1"].matrix = model; bpy.context.view_layer.update()
        return pose | {"Bip01_Prop1": self.bones["Bip01_Prop1"].parent.matrix.inverted() @ model}

    def _limb(self, root, mid, end, target, pole, end_rotation):
        """Two-bone solver in armature space: bends the limb towards `pole` so that `end` reaches the target (or as far as the limb goes). end_rotation None: in line with `mid`."""
        target, pole = self.to_armature @ target, self.to_armature.to_3x3() @ pole
        rest = self.rest; hip = self.bones[root].matrix.translation
        upper, lower = (rest[mid].translation - rest[root].translation).length, (rest[end].translation - rest[mid].translation).length
        d = min(max((target - hip).length, 0.05), (upper + lower) * 0.995)
        u = (target - hip).normalized(); target = hip + u * d
        a = (upper * upper - lower * lower + d * d) / (2 * d); h = math.sqrt(max(upper * upper - a * a, 0))
        joint = hip + u * a + (pole - pole.dot(u) * u).normalized() * h
        hinge = (pole - pole.dot(u) * u).cross(u).normalized()
        self._aim(root, mid, (joint - hip).normalized(), hinge, hip)
        self._aim(mid, end, (target - joint).normalized(), hinge, joint)
        if end_rotation is None: end_rotation = self.bones[mid].matrix.to_3x3() @ rest[mid].to_3x3().inverted() @ rest[end].to_3x3()
        else: end_rotation = self._joint_limit(end, end_rotation, (target - joint).normalized(), hinge)
        self.bones[end].matrix = Matrix.Translation(target) @ end_rotation.to_4x4()
        bpy.context.view_layer.update()

    def _joint_limit(self, end, rotation, limb, hinge):
        """The rotation asked for a foot or a hand, or the nearest one its joint can take against the shin or forearm it hangs on."""
        tip = end.replace("Hand", "Finger1").replace("Foot", "Toe0"); points = rotation @ self.rest[end].to_3x3().inverted() @ (self.rest[tip].translation - self.rest[end].translation)
        if end.endswith("Hand"): over, axis = max(0, math.degrees(limb.angle(points)) - WRIST), points.cross(limb)
        else:
            front = limb.cross(hinge); now = math.degrees(math.atan2(points.dot(front), points.dot(limb)))
            over, axis = min(max(now, ANKLE[0]), ANKLE[1]) - now, limb.cross(front)
        return lean(axis, over) @ rotation if over else rotation

    def _aim(self, bone, child, direction, hinge, head):
        """Points the limb along `direction` and turns it about its own length so that it bends about `hinge`. The game's knees and elbows bend about the y axis of
        their bones; any other turn wrings the skin, or puts the kneecap at the back."""
        def axes(along, y): y = (y - y.dot(along) * along).normalized(); return Matrix((along, y, along.cross(y))).transposed()
        along = (self.rest[bone].to_3x3().inverted() @ (self.rest[child].translation - self.rest[bone].translation)).normalized()
        self.bones[bone].matrix = Matrix.Translation(head) @ (axes(direction, hinge) @ axes(along, Vector((0, 1, 0))).inverted()).to_4x4()
        bpy.context.view_layer.update()
