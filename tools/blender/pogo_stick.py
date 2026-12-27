"""Build the pogo stick, bake its texture and write models_X/ImpracticalTransport/PogoStick.X and the inventory icon.
  blender -b -P tools/blender/pogo_stick.py            (then look at it: tools/blender/pose_preview.py)
Metres, z up, foot of the stick at z = 0. The parts, the paint and the bake come from meshkit.py; this file also holds what every held model shares
(paths, the size of a metre in the game, export_x)."""
import bpy, math, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import meshkit as mk

ROOT = pathlib.Path(__file__).resolve().parents[2]
MEDIA = ROOT / "Contents/mods/ImpracticalTransport/42/media"
TEXTURE = MEDIA / "textures/ImpracticalTransport/PogoStick_texture.png"
ICON = MEDIA / "textures/Item_PogoStick.png"
VIEW = (0, 0, 0.46), (2, -2.4, 1.0), -40, 1.15      # the icon: where to look, from where, roll, width
XFILE = MEDIA / "models_X/ImpracticalTransport/PogoStick.X"
PREVIEW = ROOT / "previews"
GAME_UNITS_PER_METRE = 0.75  # the survivor is ~0.9 units tall and its arms are short, so the stick is larger than life: hands at the grips, feet on the pads

# what the hop clip and the attachment depend on: feet at x = +-0.17 on pads whose top is at 0.30, hands at the grips
GRIP = (0.14, 0.0, 0.92)      # the right one, its top; the left one mirrors it
PAD_X, PAD_TOP, BAR_Z = 0.17, 0.30, 0.90


def build():
    k = mk.Kit("PogoStick")
    k.lathe((0, 0, 0), (0, 0, 1), [(0, 0.030), (0.008, 0.038), (0.026, 0.038), (0.034, 0.028), (0.060, 0.020)], "Rubber", 10)
    k.tube([(0, 0, 0.055), (0, 0, 0.27)], 0.013, "Chrome", 8)                                              # the plunger
    k.lathe((0, 0, 0.215), (0, 0, 1), [(0, 0.018), (0.01, 0.026), (0.05, 0.026)], "Iron", 8)
    k.box((0, 0, 0.268), (0.30, 0.055, 0.032), "Teal", 0.008)                                              # step beam
    for s in (-1, 1):
        k.box((s * PAD_X, 0, 0.282), (0.150, 0.130, 0.014), "Teal", 0.006)                                 # pad: painted plate, rubber mat with three ribs
        k.box((s * PAD_X, 0, 0.2925), (0.130, 0.112, 0.009), "Rubber", 0.004)
        for y in (-0.036, 0, 0.036): k.box((s * PAD_X, y, 0.2985), (0.118, 0.014, 0.007), "Rubber")
        k.box((s * 0.246, 0, 0.294), (0.010, 0.120, 0.030), "Teal", 0.004)                                 # raised outer lip
        k.tube(mk.fillet([(s * 0.058, 0, 0.27), (s * 0.058, 0, 0.75), (s * 0.026, 0, 0.83), (s * 0.026, 0, 0.90)], 0.05), 0.0125, "Teal", 6)      # side rails
        k.lathe((s * 0.082, 0, BAR_Z), (s, 0, 0), [(0, 0.029), (0.010, 0.029), (0.013, 0.020), (0.040, 0.023), (0.062, 0.020), (0.084, 0.023), (0.106, 0.021), (0.114, 0.014)], "Orange", 8)      # grips
    coil, turns, per = [], 8, 9
    for i in range(turns * per + 1):
        a = 2 * math.pi * i / per; coil.append((0.034 * math.cos(a), 0.034 * math.sin(a), 0.300 + 0.375 * i / (turns * per)))
    k.tube(coil, 0.0085, "Mustard", 4)                                                                     # one real spring
    k.tube([(0, 0, 0.28), (0, 0, 0.90)], 0.011, "Chrome", 6)
    k.lathe((0, 0, 0.675), (0, 0, 1), [(0, 0.040), (0.012, 0.040), (0.020, 0.018)], "Iron", 10)            # spring cup
    k.box((0, 0, 0.735), (0.146, 0.034, 0.030), "Teal", 0.007)
    k.tube([(-0.085, 0, BAR_Z), (0.085, 0, BAR_Z)], 0.0125, "Chrome", 8)
    k.box((0, 0, BAR_Z), (0.080, 0.040, 0.038), "Teal", 0.008)                                             # handlebar clamp
    return k.finish()


X_TEMPLATES = """xof 0303txt 0032
template ColorRGBA { <35ff44e0-6c7c-11cf-8f52-0040333594a3> FLOAT red; FLOAT green; FLOAT blue; FLOAT alpha; }
template ColorRGB { <d3e16e81-7835-11cf-8f52-0040333594a3> FLOAT red; FLOAT green; FLOAT blue; }
template Material { <3d82ab4d-62da-11cf-ab39-0020af71e433> ColorRGBA faceColor; FLOAT power; ColorRGB specularColor; ColorRGB emissiveColor; [...] }
template TextureFilename { <a42790e1-7810-11cf-8f52-0040333594a3> STRING filename; }
template Vector { <3d82ab5e-62da-11cf-ab39-0020af71e433> FLOAT x; FLOAT y; FLOAT z; }
template MeshFace { <3d82ab5f-62da-11cf-ab39-0020af71e433> DWORD nFaceVertexIndices; array DWORD faceVertexIndices[nFaceVertexIndices]; }
template Mesh { <3d82ab44-62da-11cf-ab39-0020af71e433> DWORD nVertices; array Vector vertices[nVertices]; DWORD nFaces; array MeshFace faces[nFaces]; [...] }
template MeshNormals { <f6f23f43-7686-11cf-8f52-0040333594a3> DWORD nNormals; array Vector normals[nNormals]; DWORD nFaceNormals; array MeshFace faceNormals[nFaceNormals]; }
template MeshMaterialList { <f6f23f42-7686-11cf-8f52-0040333594a3> DWORD nMaterials; DWORD nFaceIndexes; array DWORD faceIndexes[nFaceIndexes]; [Material <3d82ab4d-62da-11cf-ab39-0020af71e433>] }
template Coords2d { <f6f23f44-7686-11cf-8f52-0040333594a3> FLOAT u; FLOAT v; }
template MeshTextureCoords { <f6f23f40-7686-11cf-8f52-0040333594a3> DWORD nTextureCoords; array Coords2d textureCoords[nTextureCoords]; }
"""


def export_x(obj, path, scale=GAME_UNITS_PER_METRE, texture=None):
    """Static mesh as a text DirectX .X file in the game's units, y up (the format vanilla item models use). texture: the PNG meshkit.bake wrote."""
    data = mk.arrays(obj, mk.HELD, scale)
    material = f'Material {obj.name}Material {{\n1.0;1.0;1.0;1.0;;\n0.0;\n0.0;0.0;0.0;;\n0.0;0.0;0.0;;\nTextureFilename {{ "{(texture or TEXTURE).name}"; }}\n}}\n'
    pathlib.Path(path).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(path).write_text(X_TEMPLATES + mk.mesh_text(obj.name, data, material), encoding="latin-1", newline="\n")
    print("exported", path, "triangles", len(data[3]), "vertices", len(data[0]))


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    obj = build(); mk.bake(obj, TEXTURE); export_x(obj, XFILE)
    mk.icon(obj, ICON, *VIEW)


if __name__ == "__main__":
    main()
