"""Draws the mod's picture from our own five models, no game art: 42/poster.png (512, the game's mod list) and preview.png (256, the Workshop folder).
  blender -b -P tools/blender/poster.py"""
import math, pathlib, sys
import bpy
from mathutils import Matrix, Vector
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from pose_preview import MEDIA, ROOT, load_x, material, scene, shoot

# model, where it stands (x to the right, y away from the camera), turned by (degrees)
RIDES = [("Stilts", (-0.46, 0.40), 20), ("PogoStick", (0.04, 0.46), 20), ("Unicycle", (0.46, 0.34), 60), ("Tricycle", (-0.20, -0.22), 50), ("RollerSkates", (0.32, -0.30), 35)]

bpy.ops.wm.read_factory_settings(use_empty=True); sc, cam = scene()
sc.cycles.samples = 256; bpy.data.objects["sun"].rotation_euler = (math.radians(40), 0, math.radians(-35)); bpy.data.lights["sun"].energy = 3.2      # from behind the camera, on the left
bpy.context.active_object.data.materials[0] = material("Dusk", (0.10, 0.15, 0.12))
for model, (x, y), turn in RIDES:
    ob, _ = load_x(MEDIA / f"models_X/ImpracticalTransport/{model}.X", MEDIA / f"textures/ImpracticalTransport/{model}_texture.png")
    ob.matrix_world = Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X"); bpy.context.view_layer.update()
    points = [ob.matrix_world @ v.co for v in ob.data.vertices]; low, high = [Vector(f(p[a] for p in points) for a in range(3)) for f in (min, max)]
    ob.matrix_world = Matrix.Translation((x - (low.x + high.x) / 2, y - (low.y + high.y) / 2, -low.z)) @ ob.matrix_world
    print(model, "size", [round(v, 2) for v in high - low])
for size, path in ((512, MEDIA.parent / "poster.png"), (256, ROOT / "preview.png")): shoot(sc, cam, (0, 0.05, 0.27), (0, -1, 0.42), 1.36, size, path)
