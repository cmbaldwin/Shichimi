"""The studio figure: the repo's CC0 Quaternius body with a calmer build, real clothes with thickness, sneakers,
short socks, a hair mesh that clears the ears, eyebrows and eyes. All parts stay skinned to the same armature."""
import bpy, bmesh, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)

def mat(name, hexc, rough=0.55, sheen=0.0, sss=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*lin(hexc), 1); b.inputs["Roughness"].default_value = rough
    if sheen: b.inputs["Sheen Weight"].default_value = sheen
    if sss: b.inputs["Subsurface Weight"].default_value = sss; b.inputs["Subsurface Scale"].default_value = 0.012
    return m

def cl(x): return max(0.0, min(1.0, x))
def gauss(x, mu, s): return math.exp(-((x - mu) / s) ** 2)
def interp(x, pts):
    if x <= pts[0][0]: return pts[0][1]
    for (a, va), (b, vb) in zip(pts, pts[1:]):
        if x <= b: return va + (vb - va) * (x - a) / (b - a)
    return pts[-1][1]

def dominant(o):
    names = [g.name for g in o.vertex_groups]
    return [names[max(v.groups, key=lambda g: g.weight).group] if v.groups else "" for v in o.data.vertices]

ARM = ("upperarm", "lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky")

def reshape(body):
    """rest-space edits: less comic-book V-taper, flatter lower back and chest, slimmer arms."""
    dom = dominant(body)
    for v, d in zip(body.data.vertices, dom):
        p = v.co                                   # object space equals world space for this file
        if not d.startswith(ARM) and 0.90 < p.z < 1.56:
            w = cl((p.z - 0.90) / 0.08) * cl((1.56 - p.z) / 0.08)
            if p.y > 0.02:
                p.y += w * (0.030 * gauss(p.z, 1.16, 0.10) - 0.016 * gauss(p.z, 1.38, 0.10)) * cl((p.y - 0.02) / 0.05)
            elif p.y < -0.03:
                p.y += w * 0.020 * gauss(p.z, 1.33, 0.11) * cl((-p.y - 0.03) / 0.06)
            p.x *= 1 - w * 0.09 * gauss(p.z, 1.38, 0.13)
        elif d.startswith("neck"):
            w = cl((p.z - 1.50) / 0.04) * cl((1.64 - p.z) / 0.05); p.x *= 1 - 0.07 * w; p.y = 0.03 + (p.y - 0.03) * (1 - 0.05 * w)
        elif d.startswith(("upperarm", "lowerarm")):
            f = 0.91 if d.startswith("upperarm") else 0.95
            p.y = 0.069 + (p.y - 0.069) * f; p.z = 1.456 + (p.z - 1.456) * f

def subdivide(o, levels):
    m = o.modifiers.new("dense", "SUBSURF"); m.levels = m.render_levels = levels
    bpy.context.view_layer.objects.active = o
    while o.modifiers[0] != m: bpy.ops.object.modifier_move_up(modifier=m.name)
    bpy.ops.object.modifier_apply(modifier=m.name)

def extract(src, name, inside, snap, offset, material, smooth=0, thickness=0.0):
    """copy the faces of `src` whose centre satisfies inside(centre, group), straighten the cut edge with snap(point),
    relax the cloth so muscle definition doesn't print through, then lift it `offset` metres off the skin."""
    o = src.copy(); o.data = src.data.copy(); o.name = name; o.data.name = name
    bpy.context.scene.collection.objects.link(o)
    dom = dominant(src)
    keep = [inside(p.center, dom[p.vertices[0]]) for p in src.data.polygons]
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f, k in zip(bm.faces, keep) if not k], context="FACES")
    bm.normal_update()
    orig = {v: (v.co.copy(), v.normal.copy()) for v in bm.verts}
    edge = [v for v in bm.verts if v.is_boundary]
    if snap:
        for v in edge: v.co = snap(v.co.copy())
    for _ in range(6):                               # even out the cut line along itself
        new = {}
        for v in edge:
            nb = [e.other_vert(v) for e in v.link_edges if e.is_boundary]
            if len(nb) == 2: new[v] = v.co * 0.5 + (nb[0].co + nb[1].co) * 0.25
        for v, c in new.items(): v.co = snap(c) if snap else c
    inner = [v for v in bm.verts if not v.is_boundary]
    off = offset if callable(offset) else (lambda p: offset)
    for round_ in range(4 if smooth else 1):
        for _ in range(smooth): bmesh.ops.smooth_vert(bm, verts=inner, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        bm.normal_update()
        for v in bm.verts:
            p0, n0 = orig[v]; want = off(p0); d = (v.co - p0).dot(n0)
            if d < want: v.co += n0 * (want - d)
    for _ in range(2 if smooth else 0): bmesh.ops.smooth_vert(bm, verts=inner, factor=0.4, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.to_mesh(o.data); bm.free()
    o.data.materials.clear(); o.data.materials.append(material)
    for p in o.data.polygons: p.use_smooth = True; p.material_index = 0
    if thickness:
        s = o.modifiers.new("cloth", "SOLIDIFY"); s.thickness = thickness; s.offset = -1
    return o

def skin_to(o, arm, weights):
    """weights(point) -> {bone: w}"""
    groups = {}
    for v in o.data.vertices:
        for n, w in weights(v.co).items():
            if w <= 0: continue
            g = groups.get(n) or o.vertex_groups.new(name=n); groups[n] = g
            g.add([v.index], w, "REPLACE")
    m = o.modifiers.new("skin", "ARMATURE"); m.object = arm
    o.parent = arm; o.matrix_parent_inverse = arm.matrix_world.inverted()

def sneaker(body, arm, side, upper, sole, accent):
    """a shoe shell around the foot: hull of the foot, rounded by voxel remesh, flat sole, side stripe."""
    dom = dominant(body); s = "_l" if side > 0 else "_r"
    pts = [v.co.copy() for v, d in zip(body.data.vertices, dom) if d in ("foot" + s, "ball" + s, "ball_leaf" + s) and v.co.z < 0.095]
    pad = []
    for p in pts:                                     # pad out: roomy toe box, heel counter, sole under the foot
        for a in range(8):
            pad.append(Vector((p.x + 0.009 * math.cos(a * math.pi / 4), p.y + 0.011 * math.sin(a * math.pi / 4), p.z + 0.006)))
        pad.append(Vector((p.x, p.y, max(p.z - 0.020, -0.018))))
    bm = bmesh.new()
    for p in pad: bm.verts.new(p)
    r = bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.delete(bm, geom=[v for v in r["geom_interior"] if isinstance(v, bmesh.types.BMVert)], context="VERTS")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("shoe" + s); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("shoe" + s, me); bpy.context.scene.collection.objects.link(o)
    r = o.modifiers.new("v", "REMESH"); r.mode = "VOXEL"; r.voxel_size = 0.0045
    sm = o.modifiers.new("s", "SMOOTH"); sm.iterations = 8; sm.factor = 0.6
    bpy.context.view_layer.objects.active = o
    for n in ("v", "s"): bpy.ops.object.modifier_apply(modifier=n)
    for v in o.data.vertices: v.co.z = max(v.co.z, -0.014)
    o.data.materials.append(upper)
    for p in o.data.polygons: p.use_smooth = True
    me = o.data
    me.attributes.new("rz", "FLOAT", "POINT").data.foreach_set("value", [v.co.z for v in me.vertices])
    ys = [v.co.y for v in me.vertices]; y0, y1 = min(ys), max(ys)
    me.attributes.new("heel", "FLOAT", "POINT").data.foreach_set("value", [min((v.co.y - y0) / (y1 - y0) - 0.80, (v.co.z - 0.014) * 8) for v in me.vertices])
    def w(p):
        b = cl((-0.035 - p.y) / 0.05 )
        return {"ball" + s: b, "foot" + s: 1 - b}
    skin_to(o, arm, w)
    return o

HAIRLINE = [(0, 1.764), (14, 1.768), (32, 1.756), (48, 1.736), (62, 1.712), (72, 1.700), (80, 1.722), (95, 1.730), (112, 1.722),
            (124, 1.690), (140, 1.650), (160, 1.630), (180, 1.626)]
def hairline(p): return interp(math.degrees(math.atan2(abs(p.x), -(p.y - 0.015))), HAIRLINE)

def two_tone(name, upper, sole, cut):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.45
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "rz"
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = cut - 0.0012; mr.inputs["From Max"].default_value = cut + 0.0012
    nt.links.new(at.outputs["Fac"], mr.inputs["Value"])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; nt.links.new(mr.outputs["Result"], mx.inputs["Factor"])
    mx.inputs["A"].default_value = (*lin(sole), 1); mx.inputs["B"].default_value = (*lin(upper), 1)
    ha = nt.nodes.new("ShaderNodeAttribute"); ha.attribute_name = "heel"
    hr = nt.nodes.new("ShaderNodeMapRange"); hr.inputs["From Min"].default_value = -0.006; hr.inputs["From Max"].default_value = 0.006
    nt.links.new(ha.outputs["Fac"], hr.inputs["Value"])
    mh = nt.nodes.new("ShaderNodeMix"); mh.data_type = "RGBA"; nt.links.new(hr.outputs["Result"], mh.inputs["Factor"])
    nt.links.new(mx.outputs["Result"], mh.inputs["A"]); mh.inputs["B"].default_value = (*lin("ff5a3c"), 1)
    nt.links.new(mh.outputs["Result"], b.inputs["Base Color"])
    return m

def brows(arm, skin, material):
    bm = bmesh.new(); bm.from_mesh(skin.data); tree = BVHTree.FromBMesh(bm); bm.free()
    out = []
    for side in (1, -1):
        cu = bpy.data.curves.new("brow", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.0034; cu.bevel_resolution = 4; cu.use_fill_caps = True
        xs = [0.013, 0.022, 0.033, 0.044, 0.054]; zs = [1.7225, 1.7262, 1.7282, 1.7272, 1.7228]; rad = [0.9, 1.15, 1.0, 0.75, 0.35]
        sp = cu.splines.new("POLY"); sp.points.add(len(xs) - 1)
        for i, (x, z, r) in enumerate(zip(xs, zs, rad)):
            hit = tree.ray_cast(Vector((side * x, -0.4, z)), Vector((0, 1, 0)))[0]
            y = (hit.y if hit else -0.09) - 0.0012
            sp.points[i].co = (side * x, y, z, 1); sp.points[i].radius = r
        o = bpy.data.objects.new("brow", cu); bpy.context.scene.collection.objects.link(o)
        dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o)
        ob = bpy.data.objects.new("brow", me); bpy.context.scene.collection.objects.link(ob); me.materials.append(material)
        skin_to(ob, arm, lambda p: {"Head": 1.0}); out.append(ob)
    return out

def laces(arm, shoe, side, material):
    bm = bmesh.new(); bm.from_mesh(shoe.data); tree = BVHTree.FromBMesh(bm); bm.free()
    ys = [v.co.y for v in shoe.data.vertices]; y0, y1 = min(ys), max(ys); cx = sum(v.co.x for v in shoe.data.vertices) / len(shoe.data.vertices)
    out = []
    for u in (0.34, 0.43, 0.52):                      # 0 = toe
        y = y0 + (y1 - y0) * u
        cu = bpy.data.curves.new("lace", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.0032; cu.use_fill_caps = True
        sp = cu.splines.new("POLY"); sp.points.add(6)
        for i in range(7):
            x = cx + (i - 3) * 0.0072
            hit = tree.ray_cast(Vector((x, y, 0.4)), Vector((0, 0, -1)))[0]
            sp.points[i].co = (x, y, (hit.z if hit else 0.04) + 0.0015, 1)
        o = bpy.data.objects.new("lace", cu); bpy.context.scene.collection.objects.link(o)
        dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o)
        ob = bpy.data.objects.new("lace", me); bpy.context.scene.collection.objects.link(ob); me.materials.append(material)
        skin_to(ob, arm, lambda p: {"foot" + ("_l" if side > 0 else "_r"): 1.0}); out.append(ob)
    return out

def grain(m):
    """fine strands for the hair: noise stretched front to back, as a bump."""
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (520, 60, 90)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    no = nt.nodes.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 1.0; nt.links.new(mp.outputs["Vector"], no.inputs["Vector"])
    bu = nt.nodes.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = 0.6; bu.inputs["Distance"].default_value = 0.002
    nt.links.new(no.outputs["Fac"], bu.inputs["Height"]); nt.links.new(bu.outputs["Normal"], b.inputs["Normal"])

def build(glb):
    bpy.ops.import_scene.gltf(filepath=glb)
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    for o in list(bpy.data.objects):
        if o.name.startswith("Icosphere"): bpy.data.objects.remove(o)
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    body = max(meshes, key=lambda o: len(o.data.vertices))
    eyes = [o for o in meshes if o != body]
    bm = bmesh.new(); bm.from_mesh(body.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0002); bm.to_mesh(body.data); bm.free()
    bpy.context.view_layer.objects.active = body; body.select_set(True)
    if body.data.has_custom_normals: bpy.ops.mesh.customdata_custom_splitnormals_clear()
    reshape(body); subdivide(body, 2)

    M_skin = mat("skin", "d99a74", 0.48, sss=0.25)
    M_shirt = mat("shirt", "ff5a3c", 0.75, sheen=0.35)
    M_short = mat("shorts", "1d2340", 0.7, sheen=0.25)
    M_sock = mat("sock", "f3f1ec", 0.9, sheen=0.4)
    M_upper = two_tone("shoe", "f6f4ef", "2b2f4a", 0.004)
    M_sole = mat("shoe_sole", "2b2f4a", 0.6)
    M_acc = mat("shoe_accent", "ff5a3c", 0.4)
    M_hair = mat("hair", "2a1a12", 0.6, sheen=0.1)
    M_brow = mat("brow", "2a1a12", 0.8)
    grain(M_hair)
    M_lace = mat("lace", "2b2f4a", 0.8)

    def shirt_in(c, d):
        if d.startswith(("thumb", "index", "middle", "ring", "pinky", "hand", "lowerarm", "Head")): return False
        if d.startswith(("upperarm", "clavicle")) and abs(c.x) > 0.335: return False
        crew = math.hypot(c.x, c.y - 0.03) < 0.082 and c.z > 1.47
        return 1.015 < c.z < 1.60 and not crew and not d.startswith(("thigh", "calf"))
    def shirt_snap(p):
        r = math.hypot(p.x, p.y - 0.03)
        if p.z > 1.45 and r < 0.11: k = 0.082 / max(r, 1e-4); return Vector((p.x * k, 0.03 + (p.y - 0.03) * k, p.z))
        if abs(p.x) > 0.29: return Vector((math.copysign(0.335, p.x), p.y, p.z))
        if p.z < 1.09: return Vector((p.x, p.y, 1.015))
        return p
    def shorts_in(c, d): return 0.62 < c.z < 1.055 and not d.startswith(ARM)
    def shorts_snap(p): return Vector((p.x, p.y, 0.62 if p.z < 0.8 else 1.055))
    def sock_in(c, d): return 0.055 < c.z < 0.185 and d.startswith(("calf", "foot"))
    def sock_snap(p): return Vector((p.x, p.y, 0.185 if p.z > 0.12 else 0.055))
    def hair_in(c, d): return d in ("Head", "neck_01") and c.z > hairline(c)
    def hair_snap(p): return Vector((p.x, p.y, hairline(p)))
    def hair_off(p): return 0.0045 + 0.013 * cl((p.z - 1.745) / 0.05) * cl((0.07 - p.y) / 0.09)

    shorts = extract(body, "shorts", shorts_in, shorts_snap, lambda p: 0.006 + 0.003 * cl((0.80 - p.z) / 0.18), M_short, smooth=8, thickness=0.004)
    shirt = extract(body, "shirt", shirt_in, shirt_snap, lambda p: 0.0095 if p.z < 1.10 else 0.007, M_shirt, smooth=30, thickness=0.004)
    sock = extract(body, "socks", sock_in, sock_snap, 0.0035, M_sock, smooth=2, thickness=0.003)
    hair = extract(body, "hair", hair_in, hair_snap, hair_off, M_hair, smooth=4, thickness=0.004)
    brow = brows(arm, body, M_brow)
    shoes = [sneaker(body, arm, s, M_upper, M_sole, M_acc) for s in (1, -1)]
    lace = laces(arm, shoes[0], 1, M_lace) + laces(arm, shoes[1], -1, M_lace)

    # skin: drop what the shoes and clothes fully cover, so nothing pokes through
    dom = dominant(body)
    bm = bmesh.new(); bm.from_mesh(body.data); bm.faces.ensure_lookup_table()
    def hidden(f):
        c = f.calc_center_median(); d = dom[f.verts[0].index]
        if d.startswith(("foot", "ball")) and c.z < 0.095: return True
        if 0.66 < c.z < 1.03 and not d.startswith(ARM): return True
        if 1.06 < c.z < 1.42 and d.startswith(("spine", "pelvis")): return True
        return False
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if hidden(f)], context="FACES")
    bm.to_mesh(body.data); bm.free()
    body.data.materials.clear(); body.data.materials.append(M_skin)
    for p in body.data.polygons: p.use_smooth = True; p.material_index = 0

    white, iris = mat("eyewhite", "cfc6bf", 0.3), mat("iris", "2b1a10", 0.2)
    for e in eyes:
        e.data.materials.clear(); e.data.materials.append(white); e.data.materials.append(iris)
        for p in e.data.polygons:
            c = p.center; cx = 0.032 if c.x > 0 else -0.032
            p.material_index = 1 if math.hypot(c.x - cx, c.z - 1.699) < 0.0085 and c.y < -0.065 else 0
    return arm, {"skin": body, "shirt": shirt, "shorts": shorts, "socks": sock, "hair": hair, "shoes": shoes, "laces": lace, "eyes": eyes, "brows": brow}
