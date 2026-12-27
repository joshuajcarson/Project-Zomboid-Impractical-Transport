"""Builds the stilts as a SKINNED clothing model (like skates_model.py): for each leg a wooden pole that hangs RAISE below a foot rest, a strut up the outside of the
lower leg and two straps round the calf. The strut and the straps follow the calf bone, everything below follows the foot. Also writes the baked texture and the icon.
  blender -b -P tools/blender/stilts_model.py            (then look at it: tools/blender/pose_preview.py)
The parts are placed around the survivor's own foot and calf vertices (MaleBody.x, mesh space: x sideways, y up, toes towards -z)."""
import bpy, math, pathlib, sys
from mathutils import Matrix, Vector
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import meshkit as mk
import pogo_stick as ps
import zomboid_x as zx
from clipio import BODY, export_worn

VIEW = (0, 0, 0.02), (1.5, 1.6, 0.6), 20, 0.95      # the icon: where to look, from where, roll, width

RAISE = 0.35                    # how far the pole tips hang below the sole (mesh units); stilts_gait.py lifts the rider by this much


TILT = math.radians(-13)         # how far a stilt on the ground tips, so that it lies on a strap and the tip of the pole


def limb_boxes():
    """{bone: ((x0, x1), (y0, y1), (z0, z1))} of the vertices that mostly follow each foot and calf bone."""
    body = zx.collect_frames(zx.parse_x(BODY))[1][0][1]; boxes = {}
    for sw in body.find("SkinWeights"):
        if not sw.strs[0].endswith(("_Foot", "_Calf")): continue
        n = int(sw.nums[0]); points = [body.nums[1 + 3 * int(i):4 + 3 * int(i)] for i, weight in zip(sw.nums[1:1 + n], sw.nums[1 + n:]) if weight > 0.5]
        boxes[sw.strs[0]] = tuple((min(p[a] for p in points), max(p[a] for p in points)) for a in range(3))
    return boxes


def build(boxes):
    """Both stilts in Blender axes: x sideways, y forward (= -z of the mesh space), z up."""
    k = mk.Kit("Stilts")
    def box(x, y, z, paint, bevel=0.0):      # ranges in mesh space
        k.box(((x[0] + x[1]) / 2, -(z[0] + z[1]) / 2, (y[0] + y[1]) / 2), (x[1] - x[0], z[1] - z[0], y[1] - y[0]), paint, bevel)
    around = lambda centre, half: (centre - half, centre + half)
    for lr in "LR":
        (fx0, fx1), (sole, _), (fz0, fz1) = boxes[f"Bip01_{lr}_Foot"]
        (cx0, cx1), (knee0, knee1), (cz0, cz1) = boxes[f"Bip01_{lr}_Calf"]
        x, z, strut_z = (fx0 + fx1) / 2, (fz0 + fz1) / 2, (cz0 + cz1) / 2
        strut_x = cx1 + 0.010 if x > 0 else cx0 - 0.010                                                              # just outside the calf
        box((fx0 - 0.010, fx1 + 0.010), (sole - 0.014, sole + 0.002), (fz0 - 0.010, fz1 + 0.010), "Wood", 0.004)     # foot rest
        box(around(x, 0.016), (sole - RAISE, sole - 0.014), around(z, 0.016), "Wood", 0.004)                         # pole
        box(around(x, 0.020), (sole - RAISE, sole - RAISE + 0.035), around(z, 0.020), "Rubber", 0.005)               # tip
        box((min(strut_x, x) - 0.008, max(strut_x, x) + 0.008), (sole - 0.014, sole - 0.002), around(strut_z, 0.008), "Iron")      # arm from the rest to the strut
        box(around(strut_x, 0.008), (sole - 0.014, knee0), around(strut_z, 0.008), "Wood")                           # strut up to the ankle
        box(around(strut_x, 0.008), (knee0, knee1 - 0.01), around(strut_z, 0.008), "Wood")                           # and along the calf
        for t in (0.25, 0.75):
            y = knee0 + (knee1 - knee0) * t; box((cx0 - 0.010, cx1 + 0.010), around(y, 0.012), (cz0 - 0.010, cz1 + 0.010), "Suede", 0.004)      # straps
    return k.finish()


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    boxes = limb_boxes(); obj = build(boxes); mk.bake(obj, ps.MEDIA / "textures/ImpracticalTransport/Stilts_texture.png", unit=0.5)
    calf_from = boxes["Bip01_L_Calf"][1][0] - 1e-5
    export_worn(obj, "Stilts", lambda v: f"Bip01_{'L' if v[0] > 0 else 'R'}_{'Calf' if v[1] > calf_from else 'Foot'}")
    ground = obj.copy(); ground.data = obj.data.copy(); ground.data.transform(Matrix.Rotation(math.pi / 2 + TILT, 4, "X"))      # lying on their backs, side by side
    low, high = (Vector([pick(v.co[a] for v in ground.data.vertices) for a in range(3)]) for pick in (min, max))
    ground.data.transform(Matrix.Translation((0, -(low.y + high.y) / 2, -low.z)))
    ps.export_x(ground, ps.MEDIA / "models_X/ImpracticalTransport/Stilts_Ground.X", scale=1, texture=ps.MEDIA / "textures/ImpracticalTransport/Stilts_texture.png")
    mk.icon(obj, ps.MEDIA / "textures/Item_Stilts.png", *VIEW)


if __name__ == "__main__":
    main()
