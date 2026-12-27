"""The other looks of every transport (B, C, D; look A is what the model scripts paint): the same mesh with other paints, so only a texture and an icon each.
    blender -b -P tools/blender/colours.py [-- tricycle pogo_stick ...]
Run it again after a change to a model. The owner picked these looks on 2026-12-26 (issue 148)."""
import bpy, importlib, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import meshkit as mk
from mathutils import Vector
from mathutils.kdtree import KDTree
from pogo_stick import MEDIA

# model script: (item, mesh file, scene units per metre, look -> paint changes; see Kit.look)
RIDES = {
    "tricycle": ("Tricycle", "Tricycle", 1.0, {
        "B": {"Red": "Blue", "Mustard": "Red"},
        "C": {"Red": "Yellow", "Mustard": "Black", "Cream": "Red"},
        "D": {"Red": ["Red", "Blue", "Yellow", "Green"], "Cream": ["Yellow", "Red", "Sky", "OrangeMetal"], "Mustard": "Purple"}}),
    "pogo_stick": ("PogoStick", "PogoStick", 1.0, {
        "B": {"Teal": "Red", "Mustard": "Cream"},
        "C": {"Teal": "Yellow", "Mustard": "Blue", "Orange": "Blue"},
        "D": {"Teal": ["Red", "Yellow", "Blue", "Green"], "Mustard": "Purple"}}),
    "unicycle": ("Unicycle", "Unicycle", 1.0, {
        "B": {"Blue": "Red", "Red": "Mustard"},
        "C": {"Blue": "Yellow", "Red": "Blue", "Cream": "Blue"},
        "D": {"Blue": ["Red", "Green"], "Red": ["Yellow", "Blue"], "Cream": "Yellow", "Vinyl": "Purple", "Iron": ["Blue", "Iron", "OrangeMetal"]}}),
    "skates_model": ("RollerSkates", "RollerSkates_Ground", 0.3, {
        "B": {"Suede": "SuedeBlue", "Mustard": "Red"},
        "C": {"Suede": "SuedeCream", "Mustard": "Pink", "Lace": "Pink", "Vinyl": "Cream"},
        "D": {"Suede": ["SuedeBlue", "Suede"], "Mustard": ["Red", "Yellow", "Blue", "Green"], "Lace": ["Yellow", "Lace"]}}),      # an odd pair
    "stilts_model": ("Stilts", "Stilts_Ground", 0.5, {
        "B": {"Wood": "WoodBlue", "Suede": "SuedeCream"},
        "C": {"Wood": "WoodYellow", "Suede": "SuedeBlack"},
        "D": {"Wood": ["WoodRed", "WoodYellow", "WoodBlue", "WoodGreen"], "Suede": ["SuedePurple", "SuedeCream"]}}),
}


def check_uvs(obj, mesh):
    """The looks share the exported mesh, so the paint must lie where that file's UVs point."""
    text = (MEDIA / f"models_X/ImpracticalTransport/{mesh}.X").read_text(); block = re.search(r"MeshTextureCoords \w* ?\{\s*\d+;([^}]*)", text)[1]
    there = [Vector((float(u), float(v), 0)) for u, v in re.findall(r"(-?[\d.]+);\s*(-?[\d.]+);\s*[,;]", block)]; tree = KDTree(len(there))
    for i, uv in enumerate(there): tree.insert(uv, i)
    tree.balance(); off = max(tree.find((*uv, 0))[2] for uv in mk.arrays(obj, mk.HELD)[2])
    assert off * mk.TEXTURE_SIZE < 1, f"{mesh}.X was made from another shape (paint {off * mk.TEXTURE_SIZE:.1f} pixels off): run its model script first"


for script in sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else RIDES:
    item, mesh, unit, looks = RIDES[script]; model = importlib.import_module(script)
    for letter, look in looks.items():
        bpy.ops.wm.read_factory_settings(use_empty=True); mk.Kit.look = look
        obj = model.build(model.limb_boxes()) if script == "stilts_model" else model.build()
        mk.bake(obj, MEDIA / f"textures/ImpracticalTransport/{item}_{letter}_texture.png", unit=unit); check_uvs(obj, mesh)
        mk.icon(obj, MEDIA / f"textures/Item_{item}_{letter}.png", *model.VIEW)
        print("PAINTED", item, letter)
