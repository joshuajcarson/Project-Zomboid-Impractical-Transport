"""Preview the SHIPPED models on a posed rider without the game: reads the .X model, its texture, the clip and the attachment exactly as they are in the mod.
  blender -b -P tools/blender/pose_preview.py -- [<Model>[:<clip>[:<frame>]] ...] [--out <folder, from the repo's root>]      e.g. Tricycle:Bob_TrikeDismount:16; default: every model, into previews/
  python tools/blender/pose_preview.py ...            the same with the `bpy` module from PyPI instead of a Blender install
The rider is a mannequin of capsules strung on the clip's own skeleton (no game files needed, so limb thickness is approximate). The held model sits at
Bip01_Prop1 * T(offset) * Rx Ry Rz, the engine's formula (docs/research/engine-notes.md, area 1). Per model it writes <Model>_pose.png: side, front and the
game's isometric camera; and <Model>_model.png: the model alone, two close views and one at about the size the game draws it."""
import bpy, math, pathlib, re, sys
from mathutils import Euler, Matrix, Quaternion, Vector
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import zomboid_x as zx

ROOT = pathlib.Path(__file__).resolve().parents[2]
MEDIA = ROOT / "Contents/mods/ImpracticalTransport/42/media"
CLIPS = {"PogoStick": ("Bob_PogoHop", 1), "Tricycle": ("Bob_TrikeRide", 1), "Unicycle": ("Bob_UniRide", 1), "RollerSkates": ("Bob_SkateGlide", 1), "Stilts": ("Bob_StiltsWalk", 1)}
WORN = {"RollerSkates": ((0, 0, 0.12), 0.7), "Stilts": ((0, 0, 0.6), 1.7)}      # skinned models: where the camera looks and how wide
# (bone, child bone, radius) in game units, by eye for a 0.98 tall survivor
LIMBS = [("Thigh", "Calf", 0.050), ("Calf", "Foot", 0.036), ("UpperArm", "Forearm", 0.030), ("Forearm", "Hand", 0.024)]


def material(name, rgb=None, image=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Roughness"].default_value = 1.0; b.inputs["Specular IOR Level"].default_value = 0.0
    if rgb: b.inputs["Base Color"].default_value = (*rgb, 1)
    if image:
        t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(str(image)); m.node_tree.links.new(t.outputs["Color"], b.inputs["Base Color"])
    return m


def load_x(path, texture):
    """The file's Mesh as a Blender object in raw file coordinates (game space, Y up), with its own normals and UVs."""
    _, meshes = zx.collect_frames(root := zx.parse_x(path))
    b = meshes[0][1] if meshes else root.find("Mesh")[0]
    nv = int(b.nums[0]); verts = [tuple(b.nums[1 + 3 * i:4 + 3 * i]) for i in range(nv)]
    p = 1 + 3 * nv; nf = int(b.nums[p]); faces = [tuple(int(v) for v in b.nums[p + 2 + 4 * i:p + 5 + 4 * i]) for i in range(nf)]
    n = b.find("MeshNormals")[0].nums; normals = [tuple(n[1 + 3 * i:4 + 3 * i]) for i in range(int(n[0]))]
    # the held models are wound the DirectX way (clockwise), the skates counter-clockwise: turn whichever disagrees with the file's normals so it is lit
    a, c, d = (Vector(verts[i]) for i in faces[0])
    if (c - a).cross(d - a).dot(Vector(normals[faces[0][0]])) < 0: faces = [f[::-1] for f in faces]
    me = bpy.data.meshes.new(path.stem); me.from_pydata(verts, [], faces)
    u = b.find("MeshTextureCoords")[0].nums; uv = me.uv_layers.new()
    for poly in me.polygons:
        poly.use_smooth = True
        for li, vi in zip(poly.loop_indices, poly.vertices): uv.data[li].uv = (u[1 + 2 * vi], 1 - u[2 + 2 * vi])
    me.normals_split_custom_set_from_vertices(normals)
    ob = bpy.data.objects.new(path.stem, me); bpy.context.scene.collection.objects.link(ob); me.materials.append(material(path.stem, image=texture))
    return ob, b


def attachment(model):
    text = (MEDIA / "scripts/ImpracticalTransport_models.txt").read_text(encoding="utf-8")
    block = text[text.index(f"model {model}_3d"):]
    num = lambda key: [float(v) for v in re.search(rf"^\s*{key}\s*=\s*([-\d. ]+),", block, re.M).group(1).split()]
    r, o = [math.radians(v) for v in num("rotate")], num("offset")
    return Matrix.Translation(o) @ (Matrix.Rotation(r[0], 4, "X") @ Matrix.Rotation(r[1], 4, "Y") @ Matrix.Rotation(r[2], 4, "Z"))


def rider(arm):
    cloth, skin = material("Cloth", (0.16, 0.20, 0.26)), material("Skin", (0.55, 0.38, 0.28))
    at = lambda n: arm.matrix_world @ arm.pose.bones[n].matrix.translation
    def ball(p, r, m, squash=(1, 1, 1)):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=p, segments=16, ring_count=8); o = bpy.context.active_object; o.scale = squash; o.data.materials.append(m)
    def capsule(a, b, r, m):
        d = b - a; bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d.length, location=(a + b) / 2, vertices=14); o = bpy.context.active_object
        o.rotation_mode = "QUATERNION"; o.rotation_quaternion = d.to_track_quat("Z", "Y"); o.data.materials.append(m); ball(a, r, m); ball(b, r, m)
    for s in "LR":
        for a, b, r in LIMBS: capsule(at(f"Bip01_{s}_{a}"), at(f"Bip01_{s}_{b}"), r, skin if a == "Forearm" else cloth)
        ball(at(f"Bip01_{s}_Hand"), 0.030, skin); capsule(at(f"Bip01_{s}_Foot"), at(f"Bip01_{s}_Toe0"), 0.022, skin)
    pelvis, neck, head = at("Bip01_Pelvis"), at("Bip01_Neck"), at("Bip01_Head")
    capsule(pelvis, neck.lerp(pelvis, 0.25), 0.075, cloth); ball(head + (head - neck).normalized() * 0.05, 0.068, skin)


def scene():
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = 24; sc.cycles.use_denoising = False; sc.view_settings.view_transform = "Standard"
    sc.world = bpy.data.worlds.new("w"); sc.world.use_nodes = True; sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.62, 0.64, 0.68, 1)
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sun.data.energy = 2.2; sun.rotation_euler = (math.radians(40), 0, math.radians(145)); sc.collection.objects.link(sun)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); cam.data.type = "ORTHO"; sc.collection.objects.link(cam); sc.camera = cam
    bpy.ops.mesh.primitive_plane_add(size=30); bpy.context.active_object.data.materials.append(material("Ground", (0.23, 0.24, 0.19)))
    return sc, cam


def shoot(sc, cam, look, direction, scale, size, path):
    cam.location = Vector(look) + Vector(direction).normalized() * 8; cam.rotation_euler = (Vector(look) - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.ortho_scale = scale
    sc.render.resolution_x = sc.render.resolution_y = size; sc.render.filepath = str(path); bpy.ops.render.render(write_still=True); return path


def sheet(paths, out, tile=560):
    """Shots side by side (numpy only, so Blender's own Python can run it); small shots are enlarged without smoothing."""
    import numpy as np
    tiles = []
    for p in paths:
        im = bpy.data.images.load(str(p)); w, h = im.size; a = np.array(im.pixels[:], dtype="f4").reshape(h, w, 4)
        k = tile // h; a = a.repeat(k, 0).repeat(k, 1); tiles.append(a); p.unlink()
    a = np.concatenate(tiles, 1); im = bpy.data.images.new(out.stem, a.shape[1], a.shape[0]); im.pixels = a.ravel(); im.filepath_raw = str(out); im.file_format = "PNG"; im.save(); print("wrote", out)


ISO = (1, 1, math.tan(math.radians(30)) * math.sqrt(2))      # the world camera looks down 30 degrees


def preview(model, out, clip=None, frame=None):
    clip, frame = clip or CLIPS[model][0], int(frame or CLIPS[model][1])
    bpy.ops.wm.read_factory_settings(use_empty=True); sc, cam = scene()
    skinned = model in WORN
    ob, _ = load_x(MEDIA / f"models_X/ImpracticalTransport/{model}.X", MEDIA / f"textures/ImpracticalTransport/{model}_texture.png")
    # the model alone, standing on the ground
    ob.rotation_euler = (math.pi / 2, 0, 0); bpy.context.view_layer.update()
    pts = [ob.matrix_world @ v.co for v in ob.data.vertices]; lo, hi = [Vector(f(p[a] for p in pts) for a in range(3)) for f in (min, max)]
    ob.location.z -= lo.z; mid = (lo + hi) / 2 - Vector((0, 0, lo.z)); big = (hi - lo).length * 1.05
    sheet([shoot(sc, cam, mid, d, big, 560, out / f"_{model}{i}.png") for i, d in enumerate(((1, 0.8, 0.5), (-1, 0.12, 0.15)))] +
          [shoot(sc, cam, mid, ISO, 140 / 90, 140, out / f"_{model}s.png")], out / f"{model}_model.png")
    # on the rider
    path = MEDIA / f"anims_X/Bob/{clip}.X"
    arm, stubs, rest, _ = zx.import_body(path); [bpy.data.objects.remove(o) for o in stubs]
    zx.import_animation(path, arm, rest, clip); sc.frame_set(frame); bpy.context.view_layer.update()
    if skinned:
        ob.location = (0, 0, 0); body = zx.collect_frames(zx.parse_x(MEDIA / f"models_X/ImpracticalTransport/{model}.X"))[1][0][1]; co = [v.co.copy() for v in ob.data.vertices]
        for sw in body.find("SkinWeights"):       # every vertex follows one bone completely
            M = arm.pose.bones[sw.strs[0]].matrix @ arm.data.bones[sw.strs[0]].matrix_local.inverted()
            for i in sw.nums[1:1 + int(sw.nums[0])]: ob.data.vertices[int(i)].co = M @ co[int(i)]
        ob.matrix_world = arm.matrix_world
        ob.data.normals_split_custom_set([(0, 0, 0)] * len(ob.data.loops))
    else: ob.matrix_world = arm.matrix_world @ arm.pose.bones["Bip01_Prop1"].matrix @ attachment(model)
    bpy.context.view_layer.update(); rider(arm)
    low = min((ob.matrix_world @ v.co).z for v in ob.data.vertices); print(model, clip, "frame", frame, "lowest point", round(low, 4))
    look, wide = WORN.get(model, ((0, 0, 0.5), 1.35))
    sheet([shoot(sc, cam, look, d, wide, 560, out / f"_{model}{i}.png") for i, d in enumerate(((-1, 0, 0.05), (0, 1, 0.05), ISO))], out / f"{model}_pose.png")


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    out = ROOT / "previews"
    if "--out" in args: i = args.index("--out"); out = ROOT / args[i + 1]; del args[i:i + 2]      # absolute: Blender puts a relative path at the root of C:, not in the current folder
    out.mkdir(parents=True, exist_ok=True)
    for spec in args or CLIPS:
        model, *clip = spec.split(":"); preview(model, out, *clip)
