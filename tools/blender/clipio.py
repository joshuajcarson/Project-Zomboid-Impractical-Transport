"""Writes the text DirectX .X files that carry the survivor's skeleton: animation clips, and the frame tree of the worn (skinned) models.
  write_clip(name, samples, nframes, travel)    samples = {frame: {bone: bone-local Matrix}} (see rig.py), all bones, parents before children;
                                                travel = Translation_Data distance per clip, or a list of (frame, distance) keys
  blend(a, b, w)                                a pose between two poses
  export_worn(obj, name, bone_of)               a baked model that is worn: models_X/ImpracticalTransport/<name>.X
The game loads clips with Assimp and builds the clip's skeleton from the file, so each clip holds the whole Frame tree and a mesh whose SkinWeights name every
bone (without them ProcessedAiScene.applyToAnimation hits a null skeleton and the server aborts). Vanilla clips carry the whole body there; ours carry one triangle."""
import functools, os, pathlib, sys
from mathutils import Matrix
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import meshkit as mk
import pogo_stick
import zomboid_x as zx

BODY = pathlib.Path(os.environ.get("PZ_DIR", r"C:\Program Files (x86)\Steam\steamapps\common\ProjectZomboid")) / "media/models_X/Skinned/MaleBody.x"
CLIPS = pogo_stick.MEDIA / "anims_X/Bob"
FPS = 30
TICKS_PER_SECOND = 4800         # what the game's clips use

SKIN_TEMPLATES = """template Frame { <3d82ab46-62da-11cf-ab39-0020af71e433> [...] }
template Matrix4x4 { <f6f23f45-7686-11cf-8f52-0040333594a3> array FLOAT matrix[16]; }
template FrameTransformMatrix { <f6f23f41-7686-11cf-8f52-0040333594a3> Matrix4x4 frameMatrix; }
template XSkinMeshHeader { <3cf169ce-ff7c-44ab-93c0-f78f62d172e2> WORD nMaxSkinWeightsPerVertex; WORD nMaxSkinWeightsPerFace; WORD nBones; }
template SkinWeights { <6f0d123b-bad2-4167-a0d0-80224f25fabb> STRING transformNodeName; DWORD nWeights; array DWORD vertexIndices[nWeights]; array FLOAT weights[nWeights]; Matrix4x4 matrixOffset; }
"""
CLIP_TEMPLATES = """template Animation { <3d82ab4f-62da-11cf-ab39-0020af71e433> [...] }
template AnimationSet { <3d82ab50-62da-11cf-ab39-0020af71e433> [Animation <3d82ab4f-62da-11cf-ab39-0020af71e433>] }
template FloatKeys { <10dd46a9-775b-11cf-8f52-0040333594a3> DWORD nValues; array FLOAT values[nValues]; }
template TimedFloatKeys { <f406b180-7b3b-11cf-8f52-0040333594a3> DWORD time; FloatKeys tfkeys; }
template AnimationKey { <10dd46a8-775b-11cf-8f52-0040333594a3> DWORD keyType; DWORD nKeys; array TimedFloatKeys keys[nKeys]; }
template AnimTicksPerSecond { <9e415a43-7ba6-4a73-8743-b73d47e88476> DWORD AnimTicksPerSecond; }
"""


def numbers(values): return ",".join(f"{v:.6f}" for v in values)


def skin_weights(bone, vertices, offset):
    """A SkinWeights block: the vertices that follow `bone` completely; offset = the bone's 16 bind matrix numbers."""
    return f'SkinWeights {{\n"{bone}";\n{len(vertices)};\n{",".join(map(str, vertices))};\n{",".join("1.000000" for _ in vertices)};\n{numbers(offset)};;\n}}\n'


def frames_text(frames, meshes):
    """frames: (name, parent, local matrix) as zomboid_x.collect_frames gives them."""
    children = {}
    for name, parent, local in frames: children.setdefault(parent, []).append((name, local))
    def text(name, local, depth):
        pad = " " * depth
        m = local.transposed()                                   # .X is row-vector: translation in the last row
        inner = "".join(text(n, l, depth + 1) for n, l in children.get(name, [])) + meshes.get(name, "")
        return f"{pad}Frame {name} {{\n{pad} FrameTransformMatrix {{\n{pad}  {numbers(m[r][c] for r in range(4) for c in range(4))};;\n{pad} }}\n{inner}{pad}}}\n"
    return "".join(text(n, l, 0) for n, l in children[None])


@functools.lru_cache(maxsize=None)
def clip_header():
    """Everything in a clip before its keys: one triangle that names every skinned bone with the body's own bind offsets, so no vertex data of the game is copied."""
    frames, meshes = zx.collect_frames(zx.parse_x(BODY))
    weights = [sw for _, mesh in meshes for sw in mesh.find("SkinWeights") if int(sw.nums[0]) > 0]
    skin = f"XSkinMeshHeader {{\n4;\n12;\n{len(weights)};\n}}\n"
    for i, sw in enumerate(weights):
        n = int(sw.nums[0]); skin += skin_weights(sw.strs[0], [i % 3], sw.nums[1 + 2 * n:1 + 2 * n + 16])
    mesh = ("Mesh Body {\n3;\n0.0;0.0;0.0;,\n0.01;0.0;0.0;,\n0.0;0.01;0.0;;\n1;\n3;0,1,2;;\n"
            "MeshMaterialList {\n1;\n1;\n0;;\n{ Pogo }\n}\n" + skin + "}\n")
    material = "Material Pogo {\n1.0;1.0;1.0;1.0;;\n0.0;\n0.0;0.0;0.0;;\n0.0;0.0;0.0;;\n}\n"
    return pogo_stick.X_TEMPLATES + CLIP_TEMPLATES + SKIN_TEMPLATES + material + frames_text(frames, {"Body": mesh}) + f"AnimTicksPerSecond {{\n {TICKS_PER_SECOND};\n}}\n"


def tick(frame): return int(frame / FPS * TICKS_PER_SECOND)


def key_block(kind, rows):
    """kind: 0 rotation, 1 scale, 2 translation; rows: (tick, values)."""
    keys = "\n".join(f"   {t};{len(values)};{numbers(values)};;{',' if i < len(rows) - 1 else ';'}" for i, (t, values) in enumerate(rows))
    return f"  AnimationKey {'RST'[kind]} {{\n   {kind};\n   {len(rows)};\n{keys}\n  }}"


def bone_keys(samples, bone):
    rotations, translations, previous = [], [], None
    for frame in sorted(samples):
        m = samples[frame][bone]; q = m.to_quaternion()
        if previous is not None and q.dot(previous) < 0: q.negate()        # stay in one hemisphere so keys interpolate the short way
        previous = q.copy()
        rotations.append((tick(frame), [q.w, -q.x, -q.y, -q.z]))           # .X rotation keys are conjugated relative to Blender's
        translations.append((tick(frame), list(m.translation)))
    return rotations, translations


def travel_keys(travel, nframes):
    """The bone that moves the character: forward along its local axis, with the rotation the game's Bob_Walk clip has."""
    keys = travel if isinstance(travel, list) else [(0, 0.0), (nframes, travel)]
    return [(t, [-0.5, -0.5, 0.5, 0.5]) for t in (0, tick(nframes))], [(tick(frame), [0.0, 0.0, -d]) for frame, d in keys]


def write_clip(name, samples, nframes, travel):
    animations = []
    for bone in next(iter(samples.values())):
        rotations, translations = travel_keys(travel, nframes) if bone == "Translation_Data" else bone_keys(samples, bone)
        scales = [(t, [1, 1, 1]) for t in (0, tick(nframes))]
        animations.append(f" Animation {{\n  {{ {bone} }}\n{key_block(1, scales)}\n{key_block(0, rotations)}\n{key_block(2, translations)}\n }}")
    CLIPS.mkdir(parents=True, exist_ok=True)
    (CLIPS / f"{name}.X").write_text(clip_header() + f"AnimationSet {name} {{\n" + "\n".join(animations) + "\n}\n", encoding="latin-1", newline="\n")
    print("wrote", name, "keys", len(samples))


def blend(a, b, w):
    return {bone: Matrix.Translation(a[bone].translation.lerp(b[bone].translation, w)) @ a[bone].to_quaternion().slerp(b[bone].to_quaternion(), w).to_matrix().to_4x4() for bone in a}


def export_worn(obj, name, bone_of):
    """Write a baked meshkit model as clothing: the survivor's frames plus one Mesh whose vertices each follow one bone completely, the layout of the game's own
    clothing models. bone_of(position) names the bone of a vertex (mesh space: x sideways with the rider's left at +x, y up, toes towards -z)."""
    path = pogo_stick.MEDIA / f"models_X/ImpracticalTransport/{name}.X"
    frames, meshes = zx.collect_frames(zx.parse_x(BODY))
    bind = {sw.strs[0]: sw.nums[1 + 2 * int(sw.nums[0]):][:16] for sw in meshes[0][1].find("SkinWeights")}
    data = mk.arrays(obj, mk.WORN); followers = {}
    for i, position in enumerate(data[0]): followers.setdefault(bone_of(position), []).append(i)
    skin = f"XSkinMeshHeader {{\n1;\n3;\n{len(followers)};\n}}\n" + "".join(skin_weights(bone, followers[bone], bind[bone]) for bone in sorted(followers))
    material = f'Material {name}Material {{\n1.0;1.0;1.0;1.0;;\n0.0;\n0.0;0.0;0.0;;\n0.0;0.0;0.0;;\nTextureFilename {{ "{name}_texture.png"; }}\n}}\n'
    root = next(frame for frame, parent, _ in frames if parent is None)
    path.write_text(pogo_stick.X_TEMPLATES + SKIN_TEMPLATES + material + frames_text(frames, {root: mk.mesh_text(name, data, f"{{ {name}Material }}\n", skin)}), encoding="latin-1", newline="\n")
    print("exported", path, "triangles", len(data[3]), "vertices", len(data[0]))
