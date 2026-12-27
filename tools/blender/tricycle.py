"""Build the child's tricycle, bake its texture and write models_X/ImpracticalTransport/Tricycle.X and the inventory icon.
  blender -b -P tools/blender/tricycle.py            (then look at it: tools/blender/pose_preview.py)
Blender metres, x sideways, y forward, z up; the origin is on the ground between the wheels. The model is deliberately too small for an adult: the saddle is
0.30 m up and the feet go round the front hub, so the rider sits with knees up around the handlebar. No pedals: they would not turn with the feet."""
import bpy, math, pathlib, sys
from mathutils import Vector
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import meshkit as mk
import pogo_stick as ps

ROOT = ps.ROOT
MEDIA = ps.MEDIA
XFILE = MEDIA / "models_X/ImpracticalTransport/Tricycle.X"
TEXTURE = MEDIA / "textures/ImpracticalTransport/Tricycle_texture.png"
ICON = MEDIA / "textures/Item_Tricycle.png"
VIEW = (0, 0.06, 0.345), (1.8, 1.5, 1.0), 0, 0.95      # the icon: where to look, from where, roll, width

# key points the ride clip and the attachment depend on (metres, model frame)
HUB = (0.0, 0.40, 0.20)             # front wheel hub: the feet go round it
CRANK = 0.075                        # radius of the circle the feet go round (no pedals are modelled)
PEDAL_X = 0.115                      # the feet ride this far to each side of the hub
SEAT = (0.0, -0.12, 0.30)            # top of the saddle
# Right handlebar grip (the left one mirrors it). This is where the survivor's hands really are in the ride clips: the old grip, (0.24, 0.30, 0.70), was out of
# reach of its short arms, and because the model hangs off the hand the whole tricycle sat 0.1 m behind its rider.
GRIP = (0.214, 0.223, 0.680)


def build():
    k = mk.Kit("Tricycle")
    k.wheel(HUB, 0.20, 0.036, 0.032, 18, "Cream", "Red")
    k.lathe((HUB[0] - 0.070, *HUB[1:]), (1, 0, 0), [(0, 0.014), (0.006, 0.020), (0.030, 0.020), (0.042, 0.027), (0.098, 0.027), (0.110, 0.020), (0.134, 0.020), (0.140, 0.014)], "Chrome", 8)
    steer = lambda z: HUB[1] - 0.2 * (z - HUB[2])                                                         # the raked steering axis: y at height z
    for s in (-1, 1):
        k.tube(mk.fillet([(s * 0.050, HUB[1], HUB[2]), (s * 0.050, steer(0.445), 0.445), (0, steer(0.460), 0.460)], 0.03), 0.0125, "Chrome", 6)      # fork
        k.wheel((s * 0.240, -0.22, 0.11), 0.11, 0.030, 0.026, 12, "Red", "Cream")
        k.lathe((s * 0.262, -0.22, 0.11), (s, 0, 0), [(0, 0.020), (0.010, 0.017), (0.015, 0.008)], "Chrome", 8)      # hub cap
        k.tube(mk.fillet([(0, steer(0.655), 0.655), (s * 0.060, steer(0.655), 0.660), (s * 0.120, 0.272, 0.692), (s * 0.165, GRIP[1], GRIP[2]), (s * 0.262, GRIP[1], GRIP[2])], 0.035), 0.0115, "Chrome", 5)      # swept-back bar
        k.lathe((s * 0.166, GRIP[1], GRIP[2]), (s, 0, 0), [(0, 0.026), (0.008, 0.026), (0.011, 0.018), (0.090, 0.019), (0.098, 0.022), (0.104, 0.014)], "Cream", 6)
        for y, z, paint in ((-0.016, -0.085, "Red"), (0.004, -0.105, "Mustard"), (0.022, -0.080, "Cream")):          # streamers
            tip = Vector((s * 0.268, GRIP[1], GRIP[2])); k.tube([tip, tip + Vector((s * 0.022, y * 0.6, z * 0.35)), tip + Vector((s * 0.026, y * 1.4, z))], [0.004, 0.006, 0.005], paint, 3)
        k.tube([(0, -0.10, 0.205), (s * 0.150, -0.215, 0.125)], 0.011, "Red", 6)                           # rear stays
    k.tube([(0, steer(0.45), 0.45), (0, steer(0.665), 0.665)], 0.013, "Chrome", 6)                        # steerer
    k.tube([(0, steer(0.495), 0.495), (0, steer(0.600), 0.600)], 0.022, "Red", 8)                         # head tube
    # front mudguard: a curved strip over the tyre
    rings = []
    for a in (math.radians(v) for v in (28, 52, 76, 100, 124, 148)):
        o, n = Vector(HUB), Vector((0, math.cos(a), math.sin(a)))
        rings.append([o + n * r + Vector((x, 0, 0)) for x, r in ((-0.040, 0.208), (-0.024, 0.222), (0.024, 0.222), (0.040, 0.208), (0.022, 0.216), (-0.022, 0.216))])
    k.loft(rings, "Red")
    k.tube(mk.fillet([(0, steer(0.555), 0.555), (0, 0.150, 0.300), (0, 0.020, 0.215), (0, -0.215, 0.195)], 0.09), 0.0185, "Red", 8)       # backbone
    k.tube([(0, -0.11, 0.20), (0, -0.12, 0.275)], 0.016, "Chrome", 6)                                     # seat post
    k.tube([(-0.235, -0.22, 0.11), (0.235, -0.22, 0.11)], 0.011, "Iron", 6)                               # rear axle
    k.box((0, -0.255, 0.172), (0.320, 0.150, 0.018), "Red", 0.007)                                        # step deck with two grip strips
    for y in (-0.300, -0.258): k.box((0, y, 0.183), (0.270, 0.018, 0.006), "Cream")
    for s in (-1, 1): k.box((s * 0.120, -0.22, 0.140), (0.020, 0.040, 0.060), "Red")                      # axle brackets
    # moulded seat: narrow nose, wide back, turned-up tail. Rows of (y, half width, top z)
    rings = []
    for y, w, z in ((0.020, 0.030, 0.292), (-0.010, 0.048, 0.300), (-0.090, 0.075, 0.298), (-0.170, 0.108, 0.300), (-0.225, 0.110, 0.318), (-0.248, 0.095, 0.336)):
        rings.append([(x * w, y, z + dz) for x, dz in ((-1, -0.012), (-0.86, 0.002), (0, -0.004), (0.86, 0.002), (1, -0.012), (0.8, -0.028), (-0.8, -0.028))])
    k.loft(rings, "Mustard")
    return k.finish()


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    obj = build(); mk.bake(obj, TEXTURE); ps.export_x(obj, XFILE, texture=TEXTURE)
    mk.icon(obj, ICON, *VIEW)


if __name__ == "__main__":
    main()
