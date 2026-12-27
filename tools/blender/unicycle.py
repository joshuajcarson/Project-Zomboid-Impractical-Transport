"""Build the unicycle, bake its texture and write models_X/ImpracticalTransport/Unicycle.X and the inventory icon.
  blender -b -P tools/blender/unicycle.py            (then look at it: tools/blender/pose_preview.py)
Blender metres, x sideways, y forward, z up; the origin is on the ground under the wheel. One wheel, a fork, a thin saddle with a grab handle at the front
(the right hand holds it while mounting) and no cranks or pedals (they would not turn with the feet, which just ride beside the tyre)."""
import bpy, math, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import meshkit as mk
import pogo_stick as ps

ROOT = ps.ROOT
MEDIA = ps.MEDIA
XFILE = MEDIA / "models_X/ImpracticalTransport/Unicycle.X"
TEXTURE = MEDIA / "textures/ImpracticalTransport/Unicycle_texture.png"
ICON = MEDIA / "textures/Item_Unicycle.png"
VIEW = (0, 0.0, 0.40), (1.0, -0.15, 0.3), -35, 0.95      # the icon: where to look, from where (side on: the single wheel reads as a circle), roll, width

# key points the ride clip and the attachment depend on (metres, model frame)
HUB = (0.0, 0.0, 0.25)               # wheel hub: the feet go round it
CRANK = 0.09                         # radius of the circle the feet go round (no pedals are modelled)
PEDAL_X = 0.065                      # the feet ride this far to each side of the hub, close to the tyre
SEAT = (0.0, -0.02, 0.76)            # top of the saddle
GRIP = (0.0, 0.14, 0.80)             # the grab handle at the front of the saddle (the right hand holds it; x = 0 so the offset is the same for any x)


def build():
    k = mk.Kit("Unicycle")
    k.wheel(HUB, HUB[2], 0.038, 0.030, 24, "Chrome", "Cream")
    k.lathe((-0.062, *HUB[1:]), (1, 0, 0), [(0, 0.016), (0.006, 0.024), (0.024, 0.024), (0.030, 0.018), (0.094, 0.018), (0.100, 0.024), (0.118, 0.024), (0.124, 0.016)], "Chrome", 8)
    for s in (-1, 1):
        k.tube(mk.fillet([(s * 0.050, 0, 0.245), (s * 0.050, 0, 0.545), (0, 0, 0.560)], 0.035), 0.0135, "Blue", 6)      # fork legs into a round crown
    k.lathe((0, 0, 0.535), (0, 0, 1), [(0, 0.018), (0.012, 0.024), (0.045, 0.024), (0.060, 0.0165), (0.125, 0.0165)], "Blue", 8)      # crown and neck
    k.lathe((0, 0, 0.648), (0, 0, 1), [(0, 0.022), (0.022, 0.022)], "Iron", 8)                            # seat clamp and its lever
    k.tube([(0.018, 0, 0.659), (0.052, -0.012, 0.654)], [0.006, 0.004], "Iron", 4)
    k.tube([(0, 0, 0.660), (0, -0.015, 0.742)], 0.0125, "Chrome", 8)                                      # seat post
    k.box((0, -0.018, 0.738), (0.036, 0.090, 0.008), "Iron")                                              # saddle plate
    # saddle: a thin padded banana. Rows of (y, half width, top z)
    rings = []
    for y, w, z in ((-0.142, 0.024, 0.792), (-0.128, 0.040, 0.786), (-0.075, 0.045, 0.767), (-0.010, 0.033, 0.760), (0.050, 0.030, 0.767), (0.098, 0.031, 0.784), (0.112, 0.020, 0.791)):
        rings.append([(x * w, y, z + dz) for x, dz in ((-1, -0.010), (-0.7, -0.001), (0, 0.002), (0.7, -0.001), (1, -0.010), (0.75, -0.021), (-0.75, -0.021))])
    k.loft(rings, "Vinyl")
    k.box((0, -0.140, 0.780), (0.062, 0.016, 0.026), "Red", 0.006)                                        # rear bumper
    for s in (-1, 1): k.tube([(s * 0.018, 0.090, 0.772), (s * 0.034, GRIP[1], GRIP[2])], 0.006, "Chrome", 4)
    k.lathe((-0.050, *GRIP[1:]), (1, 0, 0), [(0, 0.010), (0.004, 0.014), (0.096, 0.014), (0.100, 0.010)], "Red", 8)      # grab handle
    return k.finish()


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    obj = build(); mk.bake(obj, TEXTURE); ps.export_x(obj, XFILE, texture=TEXTURE)
    mk.icon(obj, ICON, *VIEW)


if __name__ == "__main__":
    main()
