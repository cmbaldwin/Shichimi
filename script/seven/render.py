"""Stage 3 (Blender): fit dir -> frames.
usage: Blender -b -P render.py -- fit_dir out_dir [--final] [--studio [--swing 8]] [--samples 32] [--outfit outfit.json --tag style] [--size 512] [--still N] [--frames N] [--no-subsurf]
Mesh = MHR lod1 driven by a PC2 point cache (exact fitted vertices incl. pose correctives), the source camera
reproduced from the fit, solid props from props.json.
Default: Workbench QA render (vertex colours). --final: Cycles, soft light, one material per outfit part (skin, shirt,
shorts, hair from outfit.json) mixed by the painted masks, shadow-catcher floor composited over the source navy, so
the backdrop is seamless and only the contact shadows show. Swap the outfit by passing another outfit.json."""
import bpy, os, sys, json, math, numpy as np
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
fit, out = argv[0], argv[1]
opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
size = int(opt("--size", 512)); FINAL = "--final" in argv
STUDIO = "--studio" in argv; FINAL = FINAL or STUDIO; SWING = float(opt("--swing", 8))   # studio set + camera swing (deg)
if STUDIO: sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "studio")); import stage
OUTFIT = json.load(open(opt("--outfit", os.path.join(os.path.dirname(os.path.abspath(__file__)), "outfit.json"))))
V = np.load(f"{fit}/verts.npy"); Fc = np.load(f"{fit}/faces.npy")
cam = json.load(open(f"{fit}/cam.json")); N, NV = V.shape[:2]
TAG = ("_" + opt("--tag", "")) if "--tag" in argv else ""     # outfit variant made by `paint.py --tag`
M = np.load(f"{fit}/masks{TAG}.npy") if os.path.exists(f"{fit}/masks{TAG}.npy") else None     # (NV, 3) shirt, shorts, hair
PARTS = ("shirt", "shorts", "hair")
BG = (0.0075, 0.0105, 0.018)                           # source navy (sRGB 21,27,37) in linear

pc2 = os.path.abspath(f"{out}/verts.pc2")             # per render: concurrent renders of one fit never share a cache
with open(pc2, "wb") as fh:
    fh.write(b"POINTCACHE2\0"); np.array([1, NV], np.int32).tofile(fh); np.array([1, 1], np.float32).tofile(fh)
    np.array([N], np.int32).tofile(fh); V.astype(np.float32).tofile(fh)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
me = bpy.data.meshes.new("body"); me.from_pydata(V[0].tolist(), [], Fc.tolist()); me.update(); me.shade_smooth()
if M is not None:                                      # per-part masks (shader) + their blended colour (Workbench)
    col = np.tile(np.array(OUTFIT["skin"]["color"], np.float32), (NV, 1))
    for k, p in enumerate(PARTS):
        me.attributes.new("m_" + p, "FLOAT", "POINT").data.foreach_set("value", M[:, k])
        w = (M[:, k:k + 1] > 0.5).astype(np.float32); col = col * (1 - w) + w * np.array(OUTFIT[p]["color"], np.float32)
else:
    col = np.load(f"{fit}/colors.npy")
me.color_attributes.new("Col", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.concatenate([col, np.ones((NV, 1), np.float32)], 1).ravel())
body = bpy.data.objects.new("body", me); sc.collection.objects.link(body)
mc = body.modifiers.new("cache", "MESH_CACHE"); mc.cache_format = "PC2"; mc.filepath = pc2
mc.frame_start = 1; mc.forward_axis = "POS_Y"; mc.up_axis = "POS_Z"

def ponytail(spec, rings=10, seg=16):
    """tapered hair tail rebuilt every frame from the head's own vertices (back of head, crown, nape) and written to
    its own point cache: it follows the head exactly, no parenting and no physics."""
    ref = np.load(f"{fit}/head_ref{TAG}.npy"); L, r0 = spec.get("length", 0.22), spec.get("radius", 0.03)
    t = np.linspace(0, 1, rings); rad = r0 * (1 - t) ** 0.7 * (0.6 + 0.4 * np.sin(np.pi * np.minimum(t * 1.6, 1)))
    ang = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    pts = np.zeros((N, rings * seg + 1, 3), np.float32)
    for f in range(N):
        anc, crown, nape = V[f, ref[0]], V[f, ref[3]], V[f, ref[4]]
        up = crown - nape; up /= np.linalg.norm(up); back = anc - (crown + nape) / 2; back -= up * (back @ up); back /= np.linalg.norm(back)
        d = back * 0.35 - up * 0.35 + np.array([0, 0, -0.8]); d /= np.linalg.norm(d)   # hangs: head axes + gravity
        if d @ back < 0.15: d = d + back * (0.15 - d @ back); d /= np.linalg.norm(d)        # ...but never into the neck
        e1 = np.cross(up, back); e1 /= np.linalg.norm(e1); e2 = np.cross(d, e1)
        ring = anc[None, None] - back * 0.01 + (t * L)[:, None, None] * d + rad[:, None, None] * (np.cos(ang)[None, :, None] * e1 + np.sin(ang)[None, :, None] * e2)
        pts[f, :-1] = ring.reshape(-1, 3); pts[f, -1] = anc - back * 0.01 + d * L
    faces = [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(rings - 1) for j in range(seg)]
    faces += [((rings - 1) * seg + j, (rings - 1) * seg + (j + 1) % seg, rings * seg) for j in range(seg)]
    pm_ = bpy.data.meshes.new("ponytail"); pm_.from_pydata(pts[0].tolist(), [], faces); pm_.update(); pm_.shade_smooth()
    o = bpy.data.objects.new("ponytail", pm_); sc.collection.objects.link(o)
    pth = os.path.abspath(f"{out}/ponytail{TAG}.pc2")
    with open(pth, "wb") as fh:
        fh.write(b"POINTCACHE2\0"); np.array([1, pts.shape[1]], np.int32).tofile(fh); np.array([1, 1], np.float32).tofile(fh)
        np.array([N], np.int32).tofile(fh); pts.tofile(fh)
    c = o.modifiers.new("cache", "MESH_CACHE"); c.cache_format = "PC2"; c.filepath = pth; c.frame_start = 1
    c.forward_axis = "POS_Y"; c.up_axis = "POS_Z"; o.modifiers.new("smooth", "SUBSURF").render_levels = 1
    m = bpy.data.materials.new("ponytail"); m.use_nodes = True
    m.node_tree.links.new(principled(m.node_tree, OUTFIT["hair"]), m.node_tree.nodes["Material Output"].inputs["Surface"])
    pm_.materials.append(m); pm_.color_attributes.new("Col", "FLOAT_COLOR", "POINT").data.foreach_set(
        "color", np.tile([*OUTFIT["hair"]["color"], 1], pts.shape[1]).astype(np.float32).ravel())

def principled(nt, spec):
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = (*spec["color"], 1); b.inputs["Roughness"].default_value = spec.get("roughness", 0.6)
    if spec.get("subsurface"):
        b.inputs["Subsurface Weight"].default_value = spec["subsurface"]; b.inputs["Subsurface Radius"].default_value = (0.4, 0.2, 0.1)
        b.inputs["Subsurface Scale"].default_value = 0.02
    if spec.get("sheen"): b.inputs["Sheen Weight"].default_value = spec["sheen"]          # performance-fabric sheen
    # ponytail: plain colours only; a user photo / garment texture becomes an Image Texture on `spec["image"]` here
    return b.outputs[0]

mat = bpy.data.materials.new("outfit"); mat.use_nodes = True; nt = mat.node_tree
for n in list(nt.nodes):
    if n.type != "OUTPUT_MATERIAL": nt.nodes.remove(n)
shader = principled(nt, OUTFIT["skin"])
if M is not None:
    for p in ("shorts", "shirt", "hair"):              # layer order: skin < shorts < shirt < hair
        at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "m_" + p
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.45; mr.inputs["From Max"].default_value = 0.55
        nt.links.new(at.outputs["Fac"], mr.inputs["Value"])                           # sharpen: crisp border inside triangles
        mx = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(mr.outputs["Result"], mx.inputs[0])
        nt.links.new(shader, mx.inputs[1]); nt.links.new(principled(nt, OUTFIT[p]), mx.inputs[2]); shader = mx.outputs[0]
nt.links.new(shader, nt.nodes["Material Output"].inputs["Surface"])
me.materials.append(mat)

if os.path.exists(f"{fit}/hair_shell{TAG}.npy") and OUTFIT["garment"].get("hair_thickness"):
    hs = np.load(f"{fit}/hair_shell{TAG}.npy")             # hair volume: the scalp pushed out along its normals, same animation
    hm = me.copy(); hm.name = "hair"; hair = bpy.data.objects.new("hair", hm); sc.collection.objects.link(hair)
    vg = hair.vertex_groups.new(name="hair")
    for i in np.flatnonzero(hs > 0.02): vg.add([int(i)], float(hs[i]), "REPLACE")
    c2 = hair.modifiers.new("cache", "MESH_CACHE"); c2.cache_format = "PC2"; c2.filepath = pc2; c2.frame_start = 1
    c2.forward_axis = "POS_Y"; c2.up_axis = "POS_Z"
    dp = hair.modifiers.new("volume", "DISPLACE"); dp.direction = "NORMAL"; dp.mid_level = 0.0
    dp.strength = OUTFIT["garment"]["hair_thickness"]; dp.vertex_group = "hair"
    mk = hair.modifiers.new("only", "MASK"); mk.vertex_group = "hair"; mk.threshold = 0.05
    hmat = bpy.data.materials.new("hair"); hmat.use_nodes = True; nt2 = hmat.node_tree
    nt2.links.new(principled(nt2, OUTFIT["hair"]), nt2.nodes["Material Output"].inputs["Surface"])
    hm.materials.clear(); hm.materials.append(hmat)
    hm.color_attributes["Col"].data.foreach_set("color", np.tile([*OUTFIT["hair"]["color"], 1], NV).astype(np.float32).ravel())

if OUTFIT["garment"].get("ponytail") and os.path.exists(f"{fit}/head_ref{TAG}.npy"): ponytail(OUTFIT["garment"]["ponytail"])
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0)); floor = bpy.context.object
fm = bpy.data.materials.new("floor"); fm.use_nodes = True
fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*BG, 1); floor.data.materials.append(fm)

PR = json.load(open(f"{fit}/props.json")) if os.path.exists(f"{fit}/props.json") else {"boxes": []}
pm = bpy.data.materials.new("prop"); pm.use_nodes = True
pcol = (0.85, 0.87, 0.9, 1) if PR.get("kind") == "chair" else (0.25, 0.27, 0.3, 1)
pm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = pcol
pm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.5
for i, (c, h, yaw) in enumerate(PR["boxes"]):          # solid props: same boxes the fit kept the body out of
    bpy.ops.mesh.primitive_cube_add(size=2, location=c, rotation=(0, 0, yaw)); o = bpy.context.object
    o.scale = h; o.name = f"prop{i}"
    top = PR.get("kind") == "chair" and i in (0, len(PR["boxes"]) - 1)     # seat and backrest (props.chair order)
    o.data.materials.append(stage.mat(f"studio{i}", *(stage.SEAT if top else stage.LEGS)) if STUDIO else pm)
    if PR.get("kind") == "chair":                       # moulded look: rounded edges (render only; physics stays boxes)
        bpy.ops.object.transform_apply(scale=True); bv = o.modifiers.new("round", "BEVEL"); bv.width = 0.008; bv.segments = 3
        o.data.shade_smooth()
    o.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT").data.foreach_set("color", list(pcol) * 8)

cd = bpy.data.cameras.new("cam"); cd.sensor_fit = "HORIZONTAL"; cd.sensor_width = 36
cd.lens = cam["focal_px"] / cam["width"] * 36; cd.clip_start = 0.05; cd.clip_end = 100
co = bpy.data.objects.new("cam", cd); sc.collection.objects.link(co); sc.camera = co
R = Matrix(cam["cam_rot_world_from_cv"]) @ Matrix(((1, 0, 0), (0, -1, 0), (0, 0, -1)))   # Blender camera looks down -Z, +Y up
co.matrix_world = Matrix.Translation(cam["cam_pos"]) @ R.to_4x4()

sc.render.fps = int(round(cam["fps"])); sc.frame_start, sc.frame_end = 1, min(N, int(opt("--frames", N)))   # --frames: timing tests
sc.render.resolution_x = size; sc.render.resolution_y = int(round(size * cam["height"] / cam["width"]))
sc.view_settings.view_transform = "Standard"
sc.world = bpy.data.worlds.new("w"); sc.world.color = BG
if FINAL:
    sc.render.engine = "CYCLES"
    if sys.platform == "darwin":                              # elsewhere Cycles stays on the CPU
        pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "METAL"; pr.get_devices()
        for d in pr.devices: d.use = True
        sc.cycles.device = "GPU"
    sc.cycles.samples = int(opt("--samples", 32)); sc.cycles.adaptive_threshold = 0.02; sc.cycles.use_denoising = True
    for o in (body, bpy.data.objects.get("hair")):
        if o and "--no-subsurf" not in argv: o.modifiers.new("smooth", "SUBSURF").render_levels = 1
    if STUDIO:                                               # our set instead of Seven's navy backdrop
        bpy.data.objects.remove(floor)
        fwd = Matrix(cam["cam_rot_world_from_cv"]) @ Vector((0, 0, 1))
        cxy = V[..., :2].reshape(-1, 2).mean(0); reach = float(np.linalg.norm(V[..., :2].reshape(-1, 2) - cxy, axis=1).max())
        stage.build(math.atan2(-fwd.x, fwd.y), centre=(float(cxy[0]), float(cxy[1])), mat_radius=max(0.7, reach + 0.12))
        pivot = Vector((float(cxy[0]), float(cxy[1]), 0)); home = co.matrix_world.copy(); n = sc.frame_end
        co.rotation_mode = "QUATERNION"
        for f in range(1, n + 1):                            # one slow swing per loop, so the seam stays invisible
            ang = math.radians(SWING) * math.sin(2 * math.pi * (f - 1) / n)
            M2 = Matrix.Translation(pivot) @ Matrix.Rotation(ang, 4, "Z") @ Matrix.Translation(-pivot) @ home
            co.location, co.rotation_quaternion = M2.translation, M2.to_quaternion()
            co.keyframe_insert("location", frame=f); co.keyframe_insert("rotation_quaternion", frame=f)
    else:
        sc.render.film_transparent = True; floor.is_shadow_catcher = True
        sc.world.use_nodes = True
        bgn = sc.world.node_tree.nodes["Background"]; bgn.inputs["Color"].default_value = (0.35, 0.38, 0.45, 1); bgn.inputs["Strength"].default_value = 0.35
        def area(name, energy, size_, loc, rot):
            o = bpy.data.objects.new(name, bpy.data.lights.new(name, "AREA")); sc.collection.objects.link(o)
            o.data.energy = energy; o.data.size = size_; o.location = loc; o.rotation_euler = [math.radians(r) for r in rot]
        cx, cy = cam["cam_pos"][0], cam["cam_pos"][1]
        area("key", 420, 3.0, (cx - 2.0, cy + 0.5, 3.5), (40, -25, 0))                      # big soft key, camera left, high
        area("fill", 110, 4.0, (cx + 2.5, cy, 1.6), (70, 35, 0))                            # wraps the shadow side
        area("rim", 220, 2.0, (cx, cy + 6.0, 3.0), (-50, 0, 180))                           # separates the figure from navy
        sc.use_nodes = True; ct = sc.node_tree
        for n in list(ct.nodes): ct.nodes.remove(n)
        rl = ct.nodes.new("CompositorNodeRLayers"); rgb = ct.nodes.new("CompositorNodeRGB"); rgb.outputs[0].default_value = (*BG, 1)
        ov = ct.nodes.new("CompositorNodeAlphaOver"); comp = ct.nodes.new("CompositorNodeComposite")
        ct.links.new(rgb.outputs[0], ov.inputs[1]); ct.links.new(rl.outputs["Image"], ov.inputs[2]); ct.links.new(ov.outputs[0], comp.inputs[0])
else:
    sc.render.engine = "BLENDER_WORKBENCH"; sh = sc.display.shading
    sh.light = "STUDIO"; sh.color_type = "VERTEX"; sh.show_shadows = True; sh.shadow_intensity = 0.6
    sh.show_cavity = False
    floor.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT").data.foreach_set("color", [*BG, 1] * 4)
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGB"; sc.render.filepath = f"{out}/f_"
bpy.ops.wm.save_as_mainfile(filepath=f"{out}/scene.blend")
if "--still" in argv:                                   # one frame, for look development
    sc.frame_set(int(opt("--still", 1))); sc.render.filepath = f"{out}/still.png"; bpy.ops.render.render(write_still=True)
else:
    bpy.ops.render.render(animation=True)
