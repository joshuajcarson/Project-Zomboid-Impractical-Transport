"""Shared modelling kit for the transports: low-poly parts, a baked and weathered 256 px texture, the .X mesh writer's data and the inventory icon.
    kit = Kit("Tricycle"); kit.tube(...); kit.lathe(...); obj = kit.finish()      build (contact points are the caller's business)
    bake(obj, texture_path)                                                      unwrap and paint the texture
    verts, norms, uvs, tris = arrays(obj, axes)                                  what goes in the .X file
    icon(obj, path, look, direction, roll, scale)
The look is the game's: few triangles, chunky silhouettes, muted colours, and all the detail (dirt, chipped edges, soft shadow in the corners) painted into
the texture, because the game lights held items almost flat. Works in Blender 4.1 or later, headless, on the CPU (the bake uses Cycles with a fixed seed)."""
import bpy, bmesh, math, pathlib
from mathutils import Matrix, Quaternion, Vector

TEXTURE_SIZE = 256
# name: (sRGB colour, colour under chipped edges, how much the edges chip, how blotchy the surface is)
STEEL, BLACK = (0.50, 0.50, 0.50), (0.20, 0.20, 0.20)
PAINTS = {
    "Red": ((0.56, 0.19, 0.16), STEEL, 0.9, 0.35), "Teal": ((0.22, 0.43, 0.43), STEEL, 0.9, 0.35), "Blue": ((0.24, 0.33, 0.50), STEEL, 0.9, 0.35),
    "Cream": ((0.74, 0.70, 0.60), (0.42, 0.30, 0.20), 0.6, 0.3), "Mustard": ((0.72, 0.56, 0.24), (0.42, 0.28, 0.16), 0.35, 0.25),
    "Orange": ((0.68, 0.37, 0.18), (0.55, 0.26, 0.10), 0.3, 0.15), "Chrome": ((0.60, 0.61, 0.61), (0.80, 0.80, 0.80), 0.4, 0.45),
    "Iron": ((0.33, 0.33, 0.35), STEEL, 0.6, 0.35), "Rubber": ((0.13, 0.13, 0.13), (0.24, 0.23, 0.22), 0.5, 0.2), "Vinyl": ((0.19, 0.18, 0.18), (0.36, 0.33, 0.30), 0.6, 0.2),
    "Wood": ((0.55, 0.40, 0.24), (0.36, 0.25, 0.15), 0.5, 0.35), "Suede": ((0.54, 0.18, 0.16), (0.68, 0.34, 0.28), 0.5, 0.3), "Lace": ((0.78, 0.74, 0.65), (0.7, 0.66, 0.58), 0.2, 0.2)}
METALS = {"Yellow": (0.74, 0.57, 0.17), "Green": (0.27, 0.43, 0.24), "Purple": (0.38, 0.26, 0.44), "Pink": (0.70, 0.41, 0.45), "Sky": (0.36, 0.52, 0.64), "Black": (0.17, 0.17, 0.18), "OrangeMetal": (0.70, 0.38, 0.15)}
SUEDES = {"SuedeBlue": (0.22, 0.32, 0.52), "SuedeCream": (0.76, 0.72, 0.63), "SuedeBlack": (0.20, 0.19, 0.20), "SuedePurple": (0.38, 0.24, 0.44)}
WOODS = {"WoodRed": (0.60, 0.20, 0.17), "WoodBlue": (0.24, 0.36, 0.56), "WoodYellow": (0.76, 0.59, 0.20), "WoodGreen": (0.28, 0.45, 0.27)}      # painted: bare wood shows at the edges
PAINTS |= {n: (c, STEEL, 0.9, 0.35) for n, c in METALS.items()} | {n: (c, tuple(v + 0.18 for v in c), 0.5, 0.3) for n, c in SUEDES.items()} | {n: (c, (0.50, 0.37, 0.22), 0.8, 0.35) for n, c in WOODS.items()}
RUSTY = {"Red", "Teal", "Blue", "Chrome", "Iron", "Cream", *METALS}      # painted or bare metal: rust blooms through it
linear = lambda c: tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


def fillet(points, radius, steps=2):
    """Round the inner corners of a polyline."""
    P = [Vector(p) for p in points]; out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        u, w = (a - b), (c - b); d = min(radius, u.length * 0.49, w.length * 0.49); p, q = b + u.normalized() * d, b + w.normalized() * d
        out += [(p.lerp(b, t)).lerp(b.lerp(q, t), t) for t in (i / steps for i in range(steps + 1))]
    return out + [P[-1]]


class Kit:
    look = {}      # paint -> the paint to use instead, or a list of paints that successive parts take in turn (colours.py)

    def __init__(self, name):
        self.name, self.verts, self.faces, self.paint, self.paints, self.turn = name, [], [], [], [], {}

    def _add(self, verts, faces, paint):
        """One closed or open shell; its faces are turned outwards as a group."""
        bm = bmesh.new(); vs = [bm.verts.new(v) for v in verts]
        for f in faces: bm.faces.new([vs[i] for i in f])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.verts.index_update()
        to = self.look.get(paint, paint)
        if isinstance(to, list): i = self.turn.get(paint, 0); self.turn[paint] = i + 1; to = to[i % len(to)]
        paint, base = to, len(self.verts); self.verts += [tuple(v.co) for v in bm.verts]
        if paint not in self.paints: self.paints.append(paint)
        for f in bm.faces: self.faces.append([base + v.index for v in f.verts]); self.paint.append(self.paints.index(paint))
        bm.free()

    def loft(self, rings, paint, caps=True, closed=False):
        """Skin a list of equally long rings of points."""
        n, m = len(rings[0]), len(rings); verts = [p for r in rings for p in r]
        faces = [(i * n + k, i * n + (k + 1) % n, ((i + 1) % m) * n + (k + 1) % n, ((i + 1) % m) * n + k) for i in range(m if closed else m - 1) for k in range(n)]
        if caps and not closed: faces += [tuple(range(n)), tuple(range((m - 1) * n, m * n))]
        self._add(verts, faces, paint)

    def tube(self, points, radius, paint, sides=6, caps=True):
        """A pipe along a polyline; radius is one number or one per point."""
        P = [Vector(p) for p in points]; R = radius if isinstance(radius, (list, tuple)) else [radius] * len(P)
        T = [(P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized() for i in range(len(P))]
        side = T[0].orthogonal().normalized(); rings = []
        for i, (p, t, r) in enumerate(zip(P, T, R)):
            if i: side = T[i - 1].rotation_difference(t) @ side
            side = (side - side.dot(t) * t).normalized(); up = t.cross(side)
            rings.append([p + (side * math.cos(a) + up * math.sin(a)) * r for a in ((k + 0.5) * 2 * math.pi / sides for k in range(sides))])
        self.loft(rings, paint, caps)

    def lathe(self, centre, axis, profile, paint, segments=12, closed=False, caps=True):
        """Turn a profile of (distance along the axis, radius) about an axis through centre."""
        c, q = Vector(centre), Vector((0, 0, 1)).rotation_difference(Vector(axis))
        self.loft([[c + q @ Vector((r * math.cos(a), r * math.sin(a), h)) for a in (k * 2 * math.pi / segments for k in range(segments))] for h, r in profile], paint, caps, closed)

    def box(self, centre, size, paint, bevel=0.0, turn=None):
        """A box with chamfered upright edges and a chamfered top and bottom."""
        x, y, z = (v / 2 for v in size); b = min(bevel, x * 0.9, y * 0.9, z * 0.9); c, q = Vector(centre), turn or Quaternion()
        def ring(h, k):
            X, Y = x - k, y - k
            pts = [(X, Y - b), (X - b, Y), (b - X, Y), (-X, Y - b), (-X, b - Y), (b - X, -Y), (X - b, -Y), (X, b - Y)] if b else [(X, Y), (-X, Y), (-X, -Y), (X, -Y)]
            return [c + q @ Vector((u, v, h)) for u, v in pts]
        self.loft([ring(-z, b), ring(b - z, 0), ring(z - b, 0), ring(z, b)] if b else [ring(-z, 0), ring(z, 0)], paint)

    def wheel(self, centre, radius, tyre, half, segments, rim, disc):
        """A wheel that turns about x: rounded tyre, painted rim and a pressed disc: the game cannot turn a part of a held model, and spokes would show that it stands still. half = half the tyre's width."""
        r, t = radius, tyre
        self.lathe(centre, (1, 0, 0), [(-half * 0.45, r), (half * 0.45, r), (half, r - t * 0.45), (half * 0.7, r - t), (-half * 0.7, r - t), (-half, r - t * 0.45)], "Rubber", segments, closed=True)
        w = half * 0.62; ri, ro = r - t - 0.012, r - t + 0.002
        self.lathe(centre, (1, 0, 0), [(-w, ro), (w, ro), (w * 0.7, ri), (-w * 0.7, ri)], rim, segments, closed=True)
        self.lathe(centre, (1, 0, 0), [(-half * 0.9, r * 0.16), (-half * 0.3, r * 0.38), (-half * 0.3, ri + 0.003), (half * 0.3, ri + 0.003), (half * 0.3, r * 0.38), (half * 0.9, r * 0.16)], disc, max(8, segments - 4))

    def finish(self, smooth_angle=42):
        me = bpy.data.meshes.new(self.name); me.from_pydata(self.verts, [], self.faces)
        for p in self.paints:
            m = bpy.data.materials.get(p) or bpy.data.materials.new(p); m.diffuse_color = (*linear(PAINTS[p][0]), 1); me.materials.append(m)
        me.polygons.foreach_set("material_index", self.paint); me.polygons.foreach_set("use_smooth", [True] * len(self.faces))
        me.update(); me.set_sharp_from_angle(angle=math.radians(smooth_angle))
        o = bpy.data.objects.new(self.name, me); bpy.context.scene.collection.objects.link(o)
        return o


def _paint_nodes(m, spec, unit, floor, rusty):
    """The bake shader: colour x blotches and rust x corner shadow x a little top light, chipped edges, and dust that rises from the ground."""
    colour, under, chip, blotch = spec
    m.use_nodes = True; T = m.node_tree; T.nodes.clear(); N, L = T.nodes.new, T.links.new
    def node(kind, **kw):
        n = N(kind)
        for k, v in kw.items():
            if k in n.bl_rna.properties: setattr(n, k, v)
            else: n.inputs[k.replace("_", " ")].default_value = v
        return n
    def math_(op, a, b):
        n = node("ShaderNodeMath", operation=op, use_clamp=op != "ADD")
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L(v, n.inputs[i])
        return n.outputs[0]
    def remap(v, lo, hi, a, b):
        n = node("ShaderNodeMapRange"); L(v, n.inputs[0])
        for i, x in enumerate((lo, hi, a, b), 1): n.inputs[i].default_value = x
        return n.outputs[0]
    def mix(f, a, b, blend="MIX"):
        n = node("ShaderNodeMixRGB", blend_type=blend)
        for i, v in enumerate((f, a, b)):
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            elif isinstance(v, tuple): n.inputs[i].default_value = (*v, 1)
            else: L(v, n.inputs[i])
        return n.outputs[0]
    pos = node("ShaderNodeNewGeometry"); xyz = node("ShaderNodeSeparateXYZ"); L(pos.outputs["Position"], xyz.inputs[0])
    def noise(scale, detail=3.0):
        n = node("ShaderNodeTexNoise", Scale=scale / unit, Detail=detail); L(pos.outputs["Position"], n.inputs["Vector"]); return n.outputs[0]
    col = mix(remap(noise(9), 0.35, 0.65, 0, blotch), linear(colour), tuple(v * 0.45 for v in linear(colour)))
    if rusty: col = mix(math_("MULTIPLY", remap(noise(16, 6.0), 0.57, 0.66, 0, 0.8), remap(noise(5), 0.42, 0.58, 0.15, 1)), col, linear((0.34, 0.21, 0.14)))
    # chipped edges: where a rounded normal differs from the real one
    bev = node("ShaderNodeBevel", samples=8, Radius=0.007 * unit); dot = node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
    L(bev.outputs[0], dot.inputs[0]); L(pos.outputs["Normal"], dot.inputs[1])
    edge = math_("MULTIPLY", remap(dot.outputs["Value"], 0.98, 0.85, 0, 1), remap(noise(30), 0.42, 0.6, 0, chip)); col = mix(edge, col, linear(under))
    ao = node("ShaderNodeAmbientOcclusion", samples=16, Distance=0.09 * unit); col = mix(1.0, col, remap(ao.outputs["AO"], 0.2, 0.95, 0.34, 1.0), "MULTIPLY")
    nz = node("ShaderNodeSeparateXYZ"); L(pos.outputs["Normal"], nz.inputs[0]); col = mix(1.0, col, remap(nz.outputs[2], -1, 1, 0.68, 1.12), "MULTIPLY")
    dust = math_("MULTIPLY", remap(xyz.outputs[2], floor, floor + 0.22 * unit, 0.55, 0.0), remap(noise(14), 0.3, 0.7, 0.25, 1)); col = mix(dust, col, linear((0.40, 0.33, 0.24)))
    em = node("ShaderNodeEmission"); L(col, em.inputs[0]); out = node("ShaderNodeOutputMaterial"); L(em.outputs[0], out.inputs[0])
    return T


def bake(obj, path, unit=1.0):
    """Unwrap obj and bake its paints into one PNG; afterwards obj shows that texture. unit = scene units per metre (it scales the dirt and the shadows)."""
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 48; sc.cycles.seed = 1; sc.view_settings.view_transform = "Standard"
    bpy.ops.object.select_all(action="DESELECT"); obj.select_set(True); bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.006, area_weight=0.0); bpy.ops.object.mode_set(mode="OBJECT")
    img = bpy.data.images.new(obj.name + "Paint", TEXTURE_SIZE, TEXTURE_SIZE, alpha=False); floor = min((obj.matrix_world @ v.co).z for v in obj.data.vertices)
    for m in obj.data.materials:
        T = _paint_nodes(m, PAINTS[m.name], unit, floor, m.name in RUSTY); t = T.nodes.new("ShaderNodeTexImage"); t.image = img; T.nodes.active = t
    bpy.ops.object.bake(type="EMIT", margin=16, use_clear=True)
    path = pathlib.Path(path); path.parent.mkdir(parents=True, exist_ok=True); img.filepath_raw = str(path); img.file_format = "PNG"; img.save()
    m = bpy.data.materials.new(obj.name + "Baked"); m.use_nodes = True; T = m.node_tree
    t = T.nodes.new("ShaderNodeTexImage"); t.image = img; b = next(n for n in T.nodes if n.type == "BSDF_PRINCIPLED"); T.links.new(t.outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.8
    obj.data.materials.clear(); obj.data.materials.append(m)


HELD = lambda v: (v[0], v[2], v[1])           # Blender (x, y forward, z up) -> the held models' file axes: a mirror, so faces come out clockwise, the DirectX way
WORN = lambda v: (v[0], v[2], -v[1])          # -> the survivor's mesh space (y up, toes towards -z): a rotation, faces stay counter-clockwise


def arrays(obj, axes, scale=1.0):
    """Triangles with shared vertices: (positions, normals, uvs with v down as DirectX wants it, index triples)."""
    me = obj.data; me.calc_loop_triangles(); normals = me.corner_normals; uv = me.uv_layers.active.data
    seen, verts, norms, uvs, tris = {}, [], [], [], []
    for t in me.loop_triangles:
        tri = []
        for l in t.loops:
            key = (me.loops[l].vertex_index, *(round(x, 3) for x in normals[l].vector), *(round(x, 5) for x in uv[l].uv))
            if key not in seen:
                seen[key] = len(verts); verts.append(tuple(c * scale for c in axes(me.vertices[key[0]].co))); norms.append(axes(normals[l].vector)); uvs.append((uv[l].uv[0], 1 - uv[l].uv[1]))
            tri.append(seen[key])
        tris.append(tri)
    return verts, norms, uvs, tris


def mesh_text(name, data, material, extra=""):
    """The Mesh block. material: a Material block or a { reference }; extra: skin blocks."""
    verts, norms, uvs, tris = data; end = lambda i, n: "," if i < n - 1 else ";"
    vec = lambda rows: "".join(f"{x:.6f};{y:.6f};{z:.6f};{end(i, len(rows))}\n" for i, (x, y, z) in enumerate(rows))
    faces = "".join(f"3;{a},{b},{c};{end(i, len(tris))}\n" for i, (a, b, c) in enumerate(tris))
    return (f"Mesh {name} {{\n{len(verts)};\n{vec(verts)}{len(tris)};\n{faces}MeshNormals {{\n{len(norms)};\n{vec(norms)}{len(tris)};\n{faces}}}\n"
            f"MeshTextureCoords {{\n{len(uvs)};\n" + "".join(f"{u:.6f};{v:.6f};{end(i, len(uvs))}\n" for i, (u, v) in enumerate(uvs)) + "}\n"
            f"MeshMaterialList {{\n1;\n{len(tris)};\n" + ",".join("0" for _ in tris) + f";;\n{material}}}\n{extra}}}\n")


def icon(obj, path, look, direction, roll=0.0, scale=1.15):
    """The 64 px inventory icon: the baked model on a transparent background, rolled so long things run diagonally like the vanilla tools."""
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = 64; sc.render.film_transparent = True; sc.render.resolution_x = sc.render.resolution_y = 64
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
    w = bpy.data.worlds.new("icon"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.9, 0.92, 1, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.9; sc.world = w
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = "ORTHO"; cam.data.ortho_scale = scale
    look = Vector(look); cam.location = look + Vector(direction).normalized() * 6
    cam.rotation_euler = ((look - cam.location).to_track_quat("-Z", "Y") @ Quaternion((0, 0, 1), math.radians(roll))).to_euler()
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sun.data.energy = 3; sc.collection.objects.link(sun); sun.rotation_euler = (cam.matrix_basis.to_quaternion() @ Quaternion((1, -1, 0), math.radians(-35))).to_euler()
    sc.render.filepath = str(path); bpy.ops.render.render(write_still=True)
