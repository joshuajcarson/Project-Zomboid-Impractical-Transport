"""The clips of a rider who turns on the spot: Bob_<Name>Turn{90,180}{L,R}, the ride's own idle pose spun about its middle.
  blender -b -P tools/blender/turns.py              (after the scripts that write the Bob_*Idle clips)
The turn is in the Bip01 bone and the nodes hand it to the engine (m_useDeferedRotation), as the game's own turns do: L is clockwise seen from above."""
import math, pathlib, sys
import bpy
from mathutils import Matrix
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import zomboid_x as zx
from clipio import BODY, CLIPS, FPS, write_clip
from rig import Rig, smooth

FRAMES = {90: 20, 180: 28}
rig = Rig()
_, _, bind, _ = zx.import_body(BODY)      # only for the bind matrices import_animation wants
for name in ("Pogo", "Trike", "Uni", "Skate", "Stilts"):
    rig.obj.animation_data_clear()
    zx.import_animation(CLIPS / f"Bob_{name}Idle.X", rig.obj, bind, name, fps=FPS)
    bpy.context.scene.frame_set(0); bpy.context.view_layer.update()
    idle = rig.local_pose(); parent = (rig.to_world @ rig.bones["Bip01"].parent.matrix).to_3x3()
    for degrees, frames in FRAMES.items():
        for side, sign in (("L", -1), ("R", 1)):
            def turned(f):
                spin = Matrix.Rotation(math.radians(sign * degrees * smooth(f / frames)), 3, "Z")
                local = (parent.inverted() @ spin @ parent).to_4x4()
                return idle | {"Bip01": local @ idle["Bip01"]}
            write_clip(f"Bob_{name}Turn{degrees}{side}", {f: turned(f) for f in range(0, frames + 1, 2)}, frames, 0)
