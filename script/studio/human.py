"""A more lifelike figure: the CC0 MakeHuman base mesh (from MPFB2) with its muscle and face shapes, refitted onto
the studio skeleton so every authored pose still applies. Procedural skin, eyes and strand hair. Needs a checkout of
https://github.com/makehumancommunity/mpfb2 and MPFB_DATA pointing at its src/mpfb/data. Assets are CC0."""
import bpy, bmesh, gzip, json, math, os, random
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from figure import lin, cl, interp, extract, skin_to, sneaker, laces, mat, two_tone, dominant, ARM, HAIRLINE

DATA = os.environ.get("MPFB_DATA", os.path.expanduser("~/mpfb2/src/mpfb/data"))
BODY = 13380                                            # the first vertices are the skin, the rest are helpers
EYES = ((14598, 14669), (14670, 14741))
# macro shapes, weights within each family sum to 1: an athletic young adult
SHAPES = {"universal-male-young-averagemuscle-averageweight": 0.55, "universal-male-young-maxmuscle-averageweight": 0.37,
          "universal-male-young-maxmuscle-minweight": 0.08, "asian-male-young": 0.55, "caucasian-male-young": 0.45}

def skeleton(glb, human):
    """the studio skeleton (the mannequin's, without its body), with the trunk and shoulders moved to where this
    person's are. human: joint name -> position, in this person's own scale. Legs and arm lengths stay the
    mannequin's, so every authored pose still reaches its hands and feet."""
    bpy.ops.import_scene.gltf(filepath=glb)
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    body = max((o for o in bpy.data.objects if o.type == "MESH"), key=lambda o: len(o.data.vertices))
    top = max((body.matrix_world @ v.co).z for v in body.data.vertices)
    for o in list(bpy.data.objects):
        if o.type == "MESH": bpy.data.objects.remove(o)
    bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="EDIT")
    E, MW, MWi = arm.data.edit_bones, arm.matrix_world.copy(), arm.matrix_world.inverted()
    shift = (MW @ E["pelvis"].head)[1] - human["pelvis"][1]
    def target(n): p = human["head" if n == "Head" else n]; return Vector((float(p[0]), float(p[1] + shift), float(p[2])))
    def move(b, delta):
        head, tail = b.head + delta, b.tail + delta
        b.head = head; b.tail = tail
    for side in ("_l", "_r"):
        root = E["upperarm" + side]; delta = MWi @ target("upperarm" + side) - root.head
        for b in [root] + list(root.children_recursive): move(b, delta)
    for n in ("spine_01", "spine_02", "spine_03", "neck_01", "Head"): move(E[n], MWi @ target(n) - E[n].head)
    for side in ("_l", "_r"):
        c = E["clavicle" + side]; c.head = MWi @ target("clavicle" + side); c.tail = E["upperarm" + side].head.copy()
    bpy.ops.object.mode_set(mode="OBJECT"); bpy.context.view_layer.update()
    return arm, {b.name: np.array(arm.matrix_world @ b.head_local) for b in arm.data.bones}, top

def load_base():
    V, VT, F = [], [], []
    for line in open(f"{DATA}/3dobjs/base.obj"):
        if line.startswith("v "): V.append([float(x) for x in line.split()[1:4]])
        elif line.startswith("vt "): VT.append([float(x) for x in line.split()[1:3]])
        elif line.startswith("f "): F.append([tuple(int(i) - 1 for i in c.split("/")[:2]) for c in line.split()[1:]])
    V = np.array(V)
    for name, w in SHAPES.items():
        for line in gzip.open(f"{DATA}/targets/macrodetails/{name}.target.gz", "rt"):
            p = line.split()
            if len(p) == 4 and not line.startswith("#"): V[int(p[0])] += w * np.array([float(x) for x in p[1:]])
    V = np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1) * 0.1           # y-up facing +z -> z-up facing -y, metres
    V[:, 2] -= V[:BODY, 2].min()
    return V, np.array(VT), F

def joints(V):
    groups = json.load(open(f"{DATA}/mesh_metadata/basemesh_vertex_groups.json"))
    rig = json.load(open(f"{DATA}/rigs/standard/rig.game_engine.json")); rig = rig.get("bones", rig)
    def point(e):
        if e["strategy"] == "MEAN": return V[e["vertex_indices"]].mean(0)
        return V[[i for a, b in groups[e["cube_name"]] for i in range(a, b + 1)]].mean(0)
    return {n: (point(b["head"]), point(b["tail"])) for n, b in rig.items() if isinstance(b, dict) and "head" in b}

def frame(d, ref):
    d = d / np.linalg.norm(d); r = ref - d * ref.dot(d); r /= np.linalg.norm(r)
    return np.stack([d, r, np.cross(d, r)], 1)

BUILD = {"upperarm": 1.14, "lowerarm": 1.08, "thigh": 1.05, "calf": 1.05, "spine_02": 1.03, "spine_03": 1.05, "clavicle": 1.04, "neck_01": 1.05}
CHILD = {"pelvis": "spine_01", "spine_01": "spine_02", "spine_02": "spine_03", "spine_03": "neck_01", "neck_01": "Head",
         "clavicle": "upperarm", "upperarm": "lowerarm", "lowerarm": "hand", "hand": "middle_01", "thigh": "calf",
         "calf": "foot", "foot": "ball", "ball": "ball_leaf", "thumb_01": "thumb_02", "thumb_02": "thumb_03",
         "index_01": "index_02", "index_02": "index_03", "middle_01": "middle_02", "middle_02": "middle_03",
         "ring_01": "ring_02", "ring_02": "ring_03", "pinky_01": "pinky_02", "pinky_02": "pinky_03"}

def fit(V, J, H, top):
    """per bone: move its source segment onto the studio skeleton's segment, then blend by the skin weights."""
    W = json.load(open(f"{DATA}/rigs/standard/weights.game_engine.json"))["weights"]
    merged = {}
    for n, w in W.items(): merged.setdefault({"head": "Head", "Root": "pelvis"}.get(n, n), []).extend(w)
    W = merged
    src = {{"head": "Head", "Root": "root"}.get(n, n): (np.array(h), np.array(t)) for n, (h, t) in J.items()}
    k = H["neck_01"][2] / src["neck_01"][0][2]                    # overall scale, by shoulder height
    out, total = np.zeros_like(V), np.zeros(len(V))
    Y = np.array((0.0, 1.0, 0.0))
    for bone, pairs in W.items():
        base, side = (bone[:-2], bone[-2:]) if bone.endswith(("_l", "_r")) else (bone, "")
        hs, ts = src[bone]; ht = H[bone]
        child = CHILD.get(base)
        if child:
            cs = src[child + side][0] if child != "ball_leaf" else ts
            ct = H[child + side]
        elif bone == "Head": cs, ct = ts, None
        else:                                                      # finger tips: carry on the way the finger was going
            prev = base[:-1] + "2" + side
            cs, ct = ts, ht + (ht - H[prev]) * np.linalg.norm(ts - hs) / np.linalg.norm(hs - src[prev][0])
        rs = rt = Y
        if base == "ball": rs = rt = np.array((0.0, 0.0, 1.0))        # the toes point along the usual reference
        if base in ("lowerarm", "hand") or base[:-3] in ("thumb", "index", "middle", "ring", "pinky"):
            rs = src["pinky_01" + side][0] - src["index_01" + side][0]; rt = H["pinky_01" + side] - H["index_01" + side]
            if base == "lowerarm": rs = rs / np.linalg.norm(rs) + Y; rt = rt / np.linalg.norm(rt) + Y
        if bone == "Head":                                          # keep the face's own proportions, hang it by its crown
            M = np.eye(3) * k; ht = np.array((ht[0], ht[1], top - (V[:BODY, 2].max() - hs[2]) * k))
        else:
            ds = cs - hs; L = np.linalg.norm(ds); ds = ds / L
            along = np.linalg.norm(ct - ht) / L
            side_k = k * BUILD.get(base, 1.0)
            if base[:-3] in ("thumb", "index", "middle", "ring", "pinky") or base == "hand": side_k = along if base == "hand" else k
            R = frame(ct - ht, rt) @ frame(cs - hs, rs).T
            M = R @ (side_k * np.eye(3) + (along - side_k) * np.outer(ds, ds))
        idx = np.array([v for v, _ in pairs]); w = np.array([x for _, x in pairs])
        out[idx] += w[:, None] * (ht + (V[idx] - hs) @ M.T); total[idx] += w
    loose = total < 1e-6
    out[~loose] /= total[~loose, None]; out[loose] = V[loose] * k
    return out, W

def make(name, V, verts, F, VT, W, arm):
    """a mesh object from a subset of the base vertices, with UVs, bone groups and the armature."""
    index = {v: i for i, v in enumerate(verts)}
    faces = [f for f in F if all(v in index for v, _ in f)]
    me = bpy.data.meshes.new(name); me.from_pydata([V[v] for v in verts], [], [[index[v] for v, _ in f] for f in faces])
    uv = me.uv_layers.new(name="UVMap")
    for poly, f in zip(me.polygons, faces):
        for li, (_, t) in zip(poly.loop_indices, f): uv.data[li].uv = VT[t]
    me.update()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    for bone, pairs in W.items():
        g = None
        for v, w in pairs:
            if v in index and w > 0:
                g = g or o.vertex_groups.new(name=bone); g.add([index[v]], w, "REPLACE")
    m = o.modifiers.new("skin", "ARMATURE"); m.object = arm; m.use_deform_preserve_volume = True
    o.parent = arm; o.matrix_parent_inverse = arm.matrix_world.inverted()
    return o

def soften(o, rounds, keep=lambda co: True):
    """blur the skin weights over the mesh, so cloth bends gradually instead of folding where the body does."""
    me = o.data; n, g = len(me.vertices), len(o.vertex_groups)
    W = np.zeros((n, g))
    for v in me.vertices:
        for e in v.groups: W[v.index, e.group] = e.weight
    W /= np.maximum(W.sum(1)[:, None], 1e-9)
    E = np.array([e.vertices for e in me.edges]); free = np.array([keep(v.co) for v in me.vertices])
    for _ in range(rounds):
        S = np.zeros_like(W); c = np.zeros(n)
        for a, b in ((0, 1), (1, 0)): np.add.at(S, E[:, a], W[E[:, b]]); np.add.at(c, E[:, a], 1)
        W[free] = 0.5 * W[free] + 0.5 * S[free] / np.maximum(c[free], 1)[:, None]
    for j, grp in enumerate(o.vertex_groups):
        for i in range(n):
            if W[i, j] > 1e-3: grp.add([i], float(W[i, j]), "REPLACE")
            elif any(e.group == j for e in me.vertices[i].groups): grp.remove([i])

def free_the_lats(o, H):
    """the flank and chest below the armpit follow the trunk, not the raised arm, or the shirt grows wings."""
    for s, sx in (("_l", 1), ("_r", -1)):
        sh = H["upperarm" + s]; arm = o.vertex_groups.get("upperarm" + s)
        if not arm: continue
        trunk = o.vertex_groups.get("spine_03") or o.vertex_groups.new(name="spine_03")
        for v in o.data.vertices:
            x, y, z = v.co
            if x * sx <= 0 or x * sx > sh[0] + 0.05 or z > sh[2] - 0.035: continue
            w = next((g.weight for g in v.groups if g.group == arm.index), 0.0)
            if w <= 0: continue
            outward = cl((x * sx - sh[0] + 0.01) / 0.06)          # past the joint it is arm again
            keep = max(cl((z - (sh[2] - 0.13)) / 0.095) ** 2, outward)
            arm.add([v.index], w * keep, "REPLACE"); trunk.add([v.index], w * (1 - keep), "ADD")

# ---- materials -------------------------------------------------------------------------------------------------

def nodes(m):
    nt = m.node_tree
    def node(kind, **inputs):
        n = nt.nodes.new(kind)
        for k, v in inputs.items():
            if k in ("data_type", "blend_type", "feature", "operation"): setattr(n, k, v)
        for k, v in inputs.items():
            if k.startswith("in_"):
                key = int(k[3:]) if k[3:].isdigit() else k[3:].replace("_", " ")
                if hasattr(v, "is_output"): nt.links.new(v, n.inputs[key])
                else: n.inputs[key].default_value = v
        return n
    return nt, node

def skin_material(tone="c6855c"):
    """pore bumps, blotchy warm/cool variation, redder face and ears, darker lips, light scattering under the surface."""
    m = bpy.data.materials.new("skin"); m.use_nodes = True; nt, node = nodes(m); b = nt.nodes["Principled BSDF"]
    co = node("ShaderNodeTexCoord").outputs["UV"]
    def noise(scale, detail=3.0): return node("ShaderNodeTexNoise", in_Vector=co, in_Scale=scale, in_Detail=detail).outputs["Fac"]
    def remap(v, a, z, c=0.0, d=1.0): return node("ShaderNodeMapRange", in_0=v, in_1=a, in_2=z, in_3=c, in_4=d).outputs[0]
    def blend(a, color, fac):
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
        nt.links.new(fac, mx.inputs["Factor"]) if hasattr(fac, "is_output") else setattr(mx.inputs["Factor"], "default_value", fac)
        if hasattr(a, "is_output"): nt.links.new(a, mx.inputs["A"])
        else: mx.inputs["A"].default_value = (*lin(a), 1)
        mx.inputs["B"].default_value = (*lin(color), 1); return mx.outputs["Result"]
    def mask(name):
        t = node("ShaderNodeTexImage", in_Vector=co); t.image = bpy.data.images.load(f"{DATA}/textures/mpfb_{name}.jpg", check_existing=True)
        t.image.colorspace_settings.name = "Non-Color"; return t.outputs["Color"]
    def times(v, f): return node("ShaderNodeMath", operation="MULTIPLY", in_0=v, in_1=f).outputs[0]
    col = blend(tone, "a8654a", remap(noise(38.0), 0.40, 0.66, 0.0, 0.55))        # blotches
    col = blend(col, "dba77e", remap(noise(11.0), 0.45, 0.68, 0.0, 0.45))         # lighter patches
    col = blend(col, "8f5a42", remap(noise(420.0, 1.0), 0.62, 0.70, 0.0, 0.35))   # freckle-scale speckle
    col = blend(col, "b96a55", times(mask("face"), 0.16))
    col = blend(col, "b8624e", times(mask("ears"), 0.5))
    col = blend(col, "a55a52", times(mask("lips"), 0.85))
    col = blend(col, "cf9684", times(mask("fingernails"), 0.6))
    nt.links.new(col, b.inputs["Base Color"])
    nt.links.new(remap(noise(150.0), 0.35, 0.65, 0.48, 0.66), b.inputs["Roughness"])
    b.inputs["Subsurface Weight"].default_value = 1.0; b.inputs["Subsurface Scale"].default_value = 0.0045
    b.inputs["Subsurface Radius"].default_value = (1.0, 0.45, 0.25)
    pores = node("ShaderNodeTexVoronoi", in_Vector=co, in_Scale=900.0).outputs["Distance"]
    height = node("ShaderNodeMath", operation="ADD", in_0=pores, in_1=times(noise(240.0), 1.5)).outputs[0]
    bump = node("ShaderNodeBump", in_Height=height, in_Strength=0.35, in_Distance=0.0007)
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m

def eye_material():
    m = bpy.data.materials.new("eye"); m.use_nodes = True; nt, node = nodes(m); b = nt.nodes["Principled BSDF"]
    at = node("ShaderNodeAttribute"); at.attribute_name = "gaze"
    colours = node("ShaderNodeValToRGB", in_Fac=at.outputs["Fac"]); ramp = colours.color_ramp
    ramp.elements.remove(ramp.elements[1])
    for pos, hexc in ((0.0, "060403"), (0.14, "060403"), (0.17, "3a2314"), (0.36, "57331b"), (0.43, "1c100a"), (0.48, "c9bdb6"), (1.0, "b59a92")):
        e = ramp.elements[0] if pos == 0.0 else ramp.elements.new(pos); e.position = pos; e.color = (*lin(hexc), 1)
    nt.links.new(colours.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.06; b.inputs["Specular IOR Level"].default_value = 0.6
    return m

def hair_material(hexc="1c120d"):
    m = bpy.data.materials.new("strands"); m.use_nodes = True; nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    h = nt.nodes.new("ShaderNodeBsdfHairPrincipled"); h.parametrization = "COLOR"
    h.inputs["Color"].default_value = (*lin(hexc), 1); h.inputs["Roughness"].default_value = 0.35
    nt.links.new(h.outputs["BSDF"], nt.nodes["Material Output"].inputs["Surface"])
    return m

# ---- hair ------------------------------------------------------------------------------------------------------

def strands(name, arm, material, roots, radius):
    """roots: list of (point, mid, tip). One Blender hair-curves object riding the head bone."""
    cu = bpy.data.hair_curves.new(name); cu.add_curves([3] * len(roots))
    pos = np.array([p for r in roots for p in r], np.float32)
    cu.attributes["position"].data.foreach_set("vector", pos.ravel())
    rad = cu.attributes.get("radius") or cu.attributes.new("radius", "FLOAT", "POINT")
    rad.data.foreach_set("value", np.tile(np.array((radius, radius * 0.8, radius * 0.15), np.float32), len(roots)))
    cu.materials.append(material)
    o = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(o)
    pb = arm.pose.bones["Head"]; bpy.context.view_layer.update()
    o.parent = arm; o.parent_type = "BONE"; o.parent_bone = "Head"
    o.matrix_parent_inverse = (arm.matrix_world @ pb.matrix @ Matrix.Translation((0, pb.length, 0))).inverted()
    return o

def scalp_roots(mesh, keep, flow, length, lift, count, seed=7):
    """scatter roots over the faces `keep` accepts, each strand leaving the skin and lying along flow(point)."""
    rng = random.Random(seed); me = mesh.data; me.calc_loop_triangles()
    tris = [t for t in me.loop_triangles if keep(t.center)]
    areas = [t.area for t in tris]
    out = []
    for t in rng.choices(tris, weights=areas, k=count):
        a, b, c = (me.vertices[i].co for i in t.vertices)
        u, v = rng.random(), rng.random()
        if u + v > 1: u, v = 1 - u, 1 - v
        p = a + (b - a) * u + (c - a) * v
        if not keep(p): continue
        n = t.normal.copy()
        f = flow(p); f = (f - n * f.dot(n)).normalized()
        f = (f + Vector((rng.uniform(-.25, .25), rng.uniform(-.25, .25), rng.uniform(-.25, .25)))).normalized()
        L = length(p) * rng.uniform(0.75, 1.2); h = lift(p)
        out.append((p - n * 0.0005, p + (n * h + f * (1 - h)) * L * 0.55, p + (n * h * 0.6 + f) * L))
    return out

# ---- assembly --------------------------------------------------------------------------------------------------

def build(glb):
    V, VT, F = load_base()
    J = joints(V)
    k = 1.52 / J["neck_01"][0][2]                                 # the neck base of the studio figure is 1.52 m up
    arm, H, top = skeleton(glb, {n: h * k for n, (h, t) in J.items()})
    V, W = fit(V, J, H, top)
    body = make("skin", V, range(BODY), F, VT, W, arm)
    free_the_lats(body, H)
    eyes = []
    for (a, b), side in zip(EYES, ("l", "r")):
        o = make("eye_" + side, V, range(a, b + 1), F, VT, {"Head": [(i, 1.0) for i in range(a, b + 1)]}, arm)
        P = V[a:b + 1]; c = (P.min(0) + P.max(0)) / 2
        d = P - c; d /= np.linalg.norm(d, axis=1)[:, None]
        eyes.append((o, c))
    mods = body.modifiers["skin"]; mods.show_viewport = False
    sub = body.modifiers.new("dense", "SUBSURF"); sub.levels = sub.render_levels = 1
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.modifier_move_up(modifier="dense"); bpy.ops.object.modifier_apply(modifier="dense")
    mods.show_viewport = True

    M_eye = eye_material()
    eye_obj = []
    for o, c in eyes:
        bpy.context.view_layer.objects.active = o
        s = o.modifiers.new("dense", "SUBSURF"); s.levels = s.render_levels = 2
        bpy.ops.object.modifier_move_up(modifier="dense"); bpy.ops.object.modifier_apply(modifier="dense")
        co = np.array([v.co for v in o.data.vertices]); c = (co.min(0) + co.max(0)) / 2
        d = co - c; d /= np.linalg.norm(d, axis=1)[:, None]
        gaze = np.arccos(np.clip(-d[:, 1], -1, 1))
        o.data.attributes.new("gaze", "FLOAT", "POINT").data.foreach_set("value", gaze.astype(np.float32))
        o.data.materials.clear(); o.data.materials.append(M_eye)
        for p in o.data.polygons: p.use_smooth = True
        eye_obj.append(o)
    eye_c = (eyes[0][1] + eyes[1][1]) / 2; ex, ez = abs(eyes[0][1][0]), eye_c[2]

    M_skin = skin_material()
    M_shirt = mat("shirt", "ff5a3c", 0.75, sheen=0.35)
    M_short = mat("shorts", "1d2340", 0.7, sheen=0.25)
    M_sock = mat("sock", "f3f1ec", 0.9, sheen=0.4)
    for m, scale, dist in ((M_shirt, 650.0, 0.0009), (M_short, 500.0, 0.0009), (M_sock, 420.0, 0.0012)):   # knit
        nt, node = nodes(m)
        n = node("ShaderNodeTexNoise", in_Vector=node("ShaderNodeTexCoord").outputs["UV"], in_Scale=scale * 1.6).outputs["Fac"]
        bu = node("ShaderNodeBump", in_Height=n, in_Strength=0.5, in_Distance=dist)
        nt.links.new(bu.outputs["Normal"], nt.nodes["Principled BSDF"].inputs["Normal"])
    M_upper = two_tone("shoe", "f6f4ef", "2b2f4a", 0.004)
    M_sole = mat("shoe_sole", "2b2f4a", 0.6); M_acc = mat("shoe_accent", "ff5a3c", 0.4); M_lace = mat("lace", "2b2f4a", 0.8)
    M_scalp = mat("scalp", "33231b", 1.0); M_scalp.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.1; M_strand = hair_material()

    neck_y = float(H["neck_01"][1])
    def collar(c): return math.hypot(c.x, (c.y - neck_y) * 0.9) - (0.070 + 0.25 * max(0.0, neck_y - c.y) * 0.3)
    def shirt_in(c, d):
        if d.startswith(("thumb", "index", "middle", "ring", "pinky", "hand", "lowerarm", "Head")): return False
        if d.startswith(("upperarm", "clavicle")) and abs(c.x) > 0.335: return False
        crew = collar(c) < 0 and c.z > 1.47
        return 1.015 < c.z < 1.565 and not crew and not d.startswith(("thigh", "calf"))
    def shirt_snap(p):
        r = collar(p)
        if p.z > 1.46 and r < 0.03:
            flat = Vector((p.x, p.y - neck_y)); flat *= (flat.length - r) / max(flat.length, 1e-4)
            return Vector((flat.x, flat.y + neck_y, min(p.z, 1.535)))
        if abs(p.x) > 0.29: return Vector((math.copysign(0.335, p.x), p.y, p.z))
        if p.z < 1.09: return Vector((p.x, p.y, 1.015))
        return p
    def shorts_in(c, d): return 0.62 < c.z < 1.055 and not d.startswith(ARM)
    def shorts_snap(p): return Vector((p.x, p.y, 0.62 if p.z < 0.8 else 1.055))
    def sock_in(c, d): return 0.055 < c.z < 0.185 and d.startswith(("calf", "foot"))
    def sock_snap(p): return Vector((p.x, p.y, 0.185 if p.z > 0.12 else 0.055))
    # hairline heights follow the new head: the same curve as the mannequin's, hung from eye level
    head_y = float(H["Head"][1])
    line = [(a, z - 1.699 + ez) for a, z in HAIRLINE]
    def hairline(p): return interp(math.degrees(math.atan2(abs(p.x), -(p.y - head_y))), line)
    def hair_in(c, d): return d in ("Head", "neck_01") and c.z > hairline(c) + 0.004
    def hair_snap(p): return Vector((p.x, p.y, hairline(p) + 0.004))

    shorts = extract(body, "shorts", shorts_in, shorts_snap, lambda p: 0.006 + 0.003 * cl((0.80 - p.z) / 0.18), M_short, smooth=8, thickness=0.004)
    shirt = extract(body, "shirt", shirt_in, shirt_snap, lambda p: 0.013 if p.z < 1.08 else 0.008 if p.z < 1.10 or p.z > 1.42 else 0.0045, M_shirt, smooth=18, thickness=0.003)
    sock = extract(body, "socks", sock_in, sock_snap, 0.0035, M_sock, smooth=2, thickness=0.003)
    bm = bmesh.new(); bm.from_mesh(shirt.data)
    chest = [v for v in bm.verts if not v.is_boundary and 1.22 < v.co.z < 1.45 and v.co.y < 0.02]
    for _ in range(14): bmesh.ops.smooth_vert(bm, verts=chest, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.normal_update()
    # a T-shirt hangs from the chest, it does not mould it: lay the front on one gentle surface, fading out at the edges
    front = [v for v in bm.verts if not v.is_boundary and 1.14 < v.co.z < 1.50 and v.co.y < 0.0 and v.normal.y < -0.2 and abs(v.co.x) < 0.21]
    X = np.array([[1, v.co.x ** 2, v.co.x ** 4, v.co.z - 1.32, (v.co.z - 1.32) ** 2] for v in front])
    drape = X @ np.linalg.lstsq(X, np.array([v.co.y for v in front]), rcond=None)[0]
    for v, y in zip(front, drape):
        k = cl((0.21 - abs(v.co.x)) / 0.06) * cl((v.co.z - 1.14) / 0.08) * cl((1.50 - v.co.z) / 0.07)
        v.co.y += (min(y, v.co.y + 0.02) - v.co.y) * k
    bm.to_mesh(shirt.data); bm.free()
    ribs = shirt.vertex_groups.get("spine_03") or shirt.vertex_groups.new(name="spine_03")
    for v in shirt.data.vertices:                              # the front stays with the ribcage when the arms move
        k = cl((0.19 - abs(v.co.x)) / 0.07) * cl((v.co.z - 1.17) / 0.06) * cl((1.47 - v.co.z) / 0.04) * cl((0.03 - v.co.y) / 0.04)
        if k <= 0: continue
        have = {e.group: e.weight for e in v.groups}; tot = sum(have.values()) or 1
        for g, w in have.items():
            if g != ribs.index: shirt.vertex_groups[g].add([v.index], w / tot * (1 - k), "REPLACE")
        ribs.add([v.index], have.get(ribs.index, 0) / tot * (1 - k) + k, "REPLACE")
    soften(shirt, 10, lambda co: co.z > 1.18)
    soften(shorts, 4)
    shirt.modifiers["skin"].use_deform_preserve_volume = False          # volume keeping balloons cloth at a raised arm
    # where the chest meets the shoulder a raised arm folds the cloth into a pit: blend the weights there, then iron it
    soften(shirt, 80, lambda co: 0.09 < abs(co.x) < 0.25 and 1.27 < co.z < 1.45 and co.y < 0.01)
    iron = shirt.vertex_groups.new(name="iron")
    for v in shirt.data.vertices:
        d = min((v.co - Vector((s * 0.165, -0.055, 1.366))).length for s in (1, -1))
        if d < 0.09: iron.add([v.index], cl((0.09 - d) / 0.045), "REPLACE")
    m = shirt.modifiers.new("iron", "SMOOTH"); m.iterations = 30; m.factor = 0.7; m.vertex_group = "iron"
    if "cloth" in shirt.modifiers: shirt.modifiers.move(len(shirt.modifiers) - 1, shirt.modifiers.find("cloth"))
    hair = extract(body, "hair", hair_in, hair_snap, 0.0006, M_scalp, smooth=1)
    shoes = [sneaker(body, arm, s, M_upper, M_sole, M_acc) for s in (1, -1)]
    lace = laces(arm, shoes[0], 1, M_lace) + laces(arm, shoes[1], -1, M_lace)

    # strands: short on the sides, longer on top, swept back and a little to one side
    zt = ez + 0.085
    def on_scalp(p): return p.z > hairline(p)
    def flow(p):                                               # up and back at the front, down at the sides and nape
        top_, front = cl((p.z - zt + 0.025) / 0.04), cl((head_y - 0.02 - p.y) / 0.05) * cl((p.z - ez - 0.045) / 0.02)
        side = Vector((0, 0.45, -1.0)); back = Vector((-0.45, 1.0, -0.1)); up = Vector((-0.5, 0.55, 0.65))
        return side.lerp(back, top_).lerp(up, front)
    def length(p): return 0.014 + 0.022 * cl((p.z - zt + 0.02) / 0.05)
    def lift(p): return 0.16 + 0.14 * cl((p.z - zt + 0.02) / 0.05) * cl((head_y + 0.02 - p.y) / 0.08)
    bm = bmesh.new(); bm.from_mesh(body.data); tree = BVHTree.FromBMesh(bm); bm.free()
    roots = scalp_roots(body, lambda p: p.z > hairline(p) - 0.002 and p.z > ez - 0.09, flow, length, lift, 48000)
    hairs = strands("strands", arm, M_strand, roots, 0.00018)
    rng = random.Random(3); brow = []
    for side in (1, -1):
        for _ in range(420):
            u = rng.random()                                       # 0 = by the nose
            x = ex - 0.019 + 0.045 * u + rng.uniform(-0.001, 0.001)
            z = ez + 0.0185 + 0.0055 * math.sin(math.pi * min(1, u * 0.8 + 0.1)) - 0.004 * u * u + rng.uniform(-1, 1) * 0.0028 * (1 - 0.6 * u)
            hit, n = tree.ray_cast(Vector((side * x, -0.4, z)), Vector((0, 1, 0)))[:2]
            if hit is None: continue
            d = Vector((side, 0.1, 0.55 * (1 - u) - 0.25 * u)); d = (d - n * d.dot(n)).normalized(); L = 0.0075
            brow.append((hit, hit + (d * 0.8 + n * 0.35) * L * 0.5, hit + (d + n * 0.25) * L))
    brows = strands("brows", arm, M_strand, brow, 0.00011)

    dom = dominant(body)
    bm = bmesh.new(); bm.from_mesh(body.data); bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
    def hidden(f):
        c = f.calc_center_median(); d = dom[f.verts[0].index]
        if d.startswith(("foot", "ball")) and c.z < 0.095: return True
        if 0.66 < c.z < 1.03 and not d.startswith(ARM): return True
        # everything well inside the shirt, so it can never poke through
        if 1.06 < c.z and abs(c.x) < 0.29 and (collar(c) > 0.03 or c.z < 1.44) and shirt_in(c, d): return True
        return False
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if hidden(f)], context="FACES")
    bm.to_mesh(body.data); bm.free()
    body.data.materials.clear(); body.data.materials.append(M_skin)
    for p in body.data.polygons: p.use_smooth = True; p.material_index = 0
    return arm, {"skin": body, "shirt": shirt, "shorts": shorts, "socks": sock, "hair": hair, "shoes": shoes, "laces": lace,
                 "eyes": eye_obj, "brows": [brows], "strands": hairs, "shirt_ease": 22}
