"""Builds the roller skates as a SKINNED clothing model: a quad skate (laced boot, plate, two trucks, four wheels, toe stop) for each foot, weighted 100 percent to
that foot's bone, and writes media/models_X/ImpracticalTransport/RollerSkates.X (the survivor's skeleton frames plus one top-level Mesh with SkinWeights, the
layout the game's own clothing models use), its baked texture and the inventory icon.
  blender -b -P tools/blender/skates_model.py            (then look at it: tools/blender/pose_preview.py)
The boot wraps the survivor's own foot (FOOT below, measured from MaleBody.x). The survivor's mesh space is x sideways, y up and TOES TOWARDS -z: the toe bone is
at z -0.015 and the ankle at +0.051. The wheels hang RAISE below the sole and the skating clips lift the rider by the same amount (skates_glide.py)."""
import bpy, math, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import meshkit as mk
import pogo_stick as ps
import zomboid_x as zx

MEDIA = ps.MEDIA
XFILE = MEDIA / "models_X/ImpracticalTransport/RollerSkates.X"
TEXTURE = MEDIA / "textures/ImpracticalTransport/RollerSkates_texture.png"
ICON = MEDIA / "textures/Item_RollerSkates.png"
RAISE = 0.048                       # how far the wheels hang below the sole (mesh units); skates_glide.py lifts the rider by this much
# The left foot's vertices in MaleBody.x lie inside this box (mesh units, x sideways, y the sole); toes at -z. The right foot mirrors it.
FOOT = dict(x=(0.0659, 0.1366), sole=-0.001, z=(-0.0599, 0.1071))


def build():
    """Both skates in Blender axes: x sideways, y forward (= -z of the mesh space), z up; 1 unit = 1 game unit."""
    k = mk.Kit("RollerSkates"); x0, x1 = FOOT["x"]; z0 = FOOT["sole"]; toe, heel = -FOOT["z"][0], -FOOT["z"][1]; L = toe - heel; hw = (x1 - x0) / 2 + 0.004
    for s in (-1, 1):
        cx = s * (x0 + x1) / 2; at = lambda f: heel + f * L                                               # f: 0 at the heel, 1 at the toe
        # boot: rings stacked from the sole to the collar, each an outline of (half width, heel, toe); the toe end drops away as it rises
        def outline(z, w, back, front, drop=0.0):
            pts = [(0.45, 0.0), (0.90, 0.09), (1.0, 0.30), (0.94, 0.62), (0.98, 0.82), (0.74, 0.96), (0.28, 1.0)]
            pts = pts + [(-x, f) for x, f in reversed(pts)]
            return [(cx + x * w, back + f * (front - back), z - drop * f * f) for x, f in pts]
        b, f = heel - 0.005, toe + 0.006
        k.loft([outline(z0 - 0.004, hw + 0.002, b - 0.002, f + 0.002), outline(z0 + 0.009, hw + 0.002, b - 0.002, f + 0.002)], "Lace")      # pale welt
        k.loft([outline(z0 + 0.008, hw, b, f), outline(z0 + 0.026, hw, b, f), outline(z0 + 0.043, hw * 0.93, b + 0.001, f - 0.006, 0.002),
                outline(z0 + 0.058, hw * 0.84, b + 0.004, at(0.75), 0.004), outline(z0 + 0.078, hw * 0.78, b + 0.006, at(0.61))], "Suede")
        k.loft([outline(z0 + 0.075, hw * 0.83, b + 0.003, at(0.63)), outline(z0 + 0.083, hw * 0.81, b + 0.004, at(0.62))], "Lace")         # padded collar
        k.loft([outline(z0 + 0.082, hw * 0.66, b + 0.012, at(0.57)), outline(z0 + 0.0836, hw * 0.66, b + 0.012, at(0.57))], "Vinyl")      # dark opening (the leg fills it when worn)
        for fy, z in ((0.815, 0.0490), (0.745, 0.0570), (0.680, 0.0680)): k.box((cx, at(fy), z0 + z), (0.040, 0.007, 0.005), "Lace")      # laces
        for side in (-1, 1): k.box((cx + side * (hw - 0.0005), at(0.36), z0 + 0.030), (0.004, 0.060, 0.010), "Lace")                       # side stripe
        k.box((cx, at(0.49), z0 - 0.0075), (0.036, L * 0.90, 0.007), "Iron", 0.002)                                                        # plate
        r = 0.0185; axle = z0 - RAISE + r + 0.001
        for fy in (0.19, 0.80):
            k.box((cx, at(fy), (axle + z0 - 0.008) / 2), (0.018, 0.020, z0 - 0.008 - axle), "Iron")                                        # truck
            k.tube([(cx - 0.034, at(fy), axle), (cx + 0.034, at(fy), axle)], 0.0045, "Chrome", 5)
            for side in (-1, 1):
                k.lathe((cx + side * 0.0245, at(fy), axle), (1, 0, 0), [(-0.0095, 0.012), (-0.0065, r), (0.0065, r), (0.0095, 0.012)], "Mustard", 9)
        k.lathe((cx, at(0.99), z0 - 0.006), (0, 1, -0.55), [(-0.004, 0.006), (0.006, 0.006), (0.008, 0.0105), (0.017, 0.0095)], "Rubber", 8)      # toe stop
    return k.finish()


def skeleton():
    """The survivor's frames and the bind matrices of the feet: from the game when it is installed, else from the model already in the repo (it carries both)."""
    game = pathlib.Path(r"C:\Program Files (x86)\Steam\steamapps\common\ProjectZomboid\media\models_X\Skinned\MaleBody.x")
    frames, meshes = zx.collect_frames(zx.parse_x(game if game.exists() else XFILE))
    offsets = {}
    for sw in meshes[0][1].find("SkinWeights"):
        n = int(sw.nums[0]); offsets[sw.strs[0]] = sw.nums[1 + 2 * n:1 + 2 * n + 16]
    return frames, offsets


TEMPLATES = ps.X_TEMPLATES + """template Frame { <3d82ab46-62da-11cf-ab39-0020af71e433> [...] }
template Matrix4x4 { <f6f23f45-7686-11cf-8f52-0040333594a3> array FLOAT matrix[16]; }
template FrameTransformMatrix { <f6f23f41-7686-11cf-8f52-0040333594a3> Matrix4x4 frameMatrix; }
template XSkinMeshHeader { <3cf169ce-ff7c-44ab-93c0-f78f62d172e2> WORD nMaxSkinWeightsPerVertex; WORD nMaxSkinWeightsPerFace; WORD nBones; }
template SkinWeights { <6f0d123b-bad2-4167-a0d0-80224f25fabb> STRING transformNodeName; DWORD nWeights; array DWORD vertexIndices[nWeights]; array FLOAT weights[nWeights]; Matrix4x4 matrixOffset; }
"""


def export(obj):
    frames, offsets = skeleton(); data = mk.arrays(obj, mk.WORN); verts = data[0]
    fmt = lambda vals: ",".join(f"{v:.6f}" for v in vals)
    skin = "XSkinMeshHeader {\n1;\n3;\n2;\n}\n"
    for bone, sign in (("Bip01_L_Foot", 1), ("Bip01_R_Foot", -1)):          # the survivor's left foot is at +x
        idx = [i for i, v in enumerate(verts) if v[0] * sign > 0]
        skin += f'SkinWeights {{\n"{bone}";\n{len(idx)};\n{",".join(map(str, idx))};\n{",".join("1.000000" for _ in idx)};\n{fmt(offsets[bone])};;\n}}\n'
    mesh = mk.mesh_text("RollerSkates", data, "{ RollerSkatesMaterial }\n", skin)
    kids = {}
    for fname, fparent, flocal in frames: kids.setdefault(fparent, []).append((fname, flocal))
    root_name = kids[None][0][0]
    def frame_text(name, local, depth=0):
        pad = " " * depth
        m = local.transposed()
        flat = ",".join(f"{m[r][c]:.6f}" for r in range(4) for c in range(4))
        inner = "".join(frame_text(n, l, depth + 1) for n, l in kids.get(name, [])) + (mesh if name == root_name else "")
        return f"{pad}Frame {name} {{\n{pad} FrameTransformMatrix {{\n{pad}  {flat};;\n{pad} }}\n{inner}{pad}}}\n"
    material = 'Material RollerSkatesMaterial {\n1.0;1.0;1.0;1.0;;\n0.0;\n0.0;0.0;0.0;;\n0.0;0.0;0.0;;\nTextureFilename { "RollerSkates_texture.png"; }\n}\n'
    XFILE.parent.mkdir(parents=True, exist_ok=True)
    XFILE.write_text(TEMPLATES + material + "".join(frame_text(n, l) for n, l in kids[None]), encoding="latin-1", newline="\n")
    print("exported", XFILE, "triangles", len(data[3]), "vertices", len(verts))


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    obj = build(); mk.bake(obj, TEXTURE, unit=0.3); export(obj)              # unit: a skate is a third of the size of the other models, so finer dirt
    mk.icon(obj, ICON, (0, -0.02, 0.025), (1.5, 1.1, 0.9), scale=0.30)


if __name__ == "__main__":
    main()
