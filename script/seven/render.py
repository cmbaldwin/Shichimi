"""Stage 3 (Blender): fit dir -> frames. usage: Blender -b -P render.py -- fit_dir out_dir [--eevee] [--size 512]
Mesh = MHR lod1 driven by a PC2 point cache (exact fitted vertices incl. pose correctives), per-vertex colours,
the source camera reproduced from the fit, a solid floor at z = 0."""
import bpy, os, sys, json, math, numpy as np
from mathutils import Matrix

argv = sys.argv[sys.argv.index("--") + 1:]
fit, out = argv[0], argv[1]
size = int(argv[argv.index("--size") + 1]) if "--size" in argv else 512
V = np.load(f"{fit}/verts.npy"); Fc = np.load(f"{fit}/faces.npy"); C = np.load(f"{fit}/colors.npy")
cam = json.load(open(f"{fit}/cam.json")); N, NV = V.shape[:2]

pc2 = os.path.abspath(f"{fit}/verts.pc2")
with open(pc2, "wb") as fh:
    fh.write(b"POINTCACHE2\0"); np.array([1, NV], np.int32).tofile(fh); np.array([1, 1], np.float32).tofile(fh)
    np.array([N], np.int32).tofile(fh); V.astype(np.float32).tofile(fh)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
me = bpy.data.meshes.new("body"); me.from_pydata(V[0].tolist(), [], Fc.tolist()); me.update()
me.shade_smooth()
ca = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
ca.data.foreach_set("color", np.concatenate([C, np.ones((NV, 1), np.float32)], 1).ravel())
body = bpy.data.objects.new("body", me); sc.collection.objects.link(body)
mc = body.modifiers.new("cache", "MESH_CACHE"); mc.cache_format = "PC2"; mc.filepath = pc2
mc.frame_start = 1; mc.forward_axis = "POS_Y"; mc.up_axis = "POS_Z"
mat = bpy.data.materials.new("skin"); mat.use_nodes = True
bsdf = mat.node_tree.nodes["Principled BSDF"]; attr = mat.node_tree.nodes.new("ShaderNodeVertexColor"); attr.layer_name = "Col"
mat.node_tree.links.new(attr.outputs["Color"], bsdf.inputs["Base Color"]); bsdf.inputs["Roughness"].default_value = 0.55
me.materials.append(mat)

bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0)); floor = bpy.context.object
fm = bpy.data.materials.new("floor"); fm.use_nodes = True
fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.012, 0.016, 0.03, 1); floor.data.materials.append(fm)
floor.color = (0.06, 0.07, 0.1, 1)

PR = json.load(open(f"{fit}/props.json")) if os.path.exists(f"{fit}/props.json") else {"boxes": []}
pm = bpy.data.materials.new("prop"); pm.use_nodes = True
pcol = (0.85, 0.87, 0.9, 1) if PR.get("kind") == "chair" else (0.25, 0.27, 0.3, 1)
pm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = pcol
for i, (c, h, yaw) in enumerate(PR["boxes"]):          # solid props: same boxes the fit kept the body out of
    bpy.ops.mesh.primitive_cube_add(size=2, location=c, rotation=(0, 0, yaw)); o = bpy.context.object
    o.scale = h; o.name = f"prop{i}"; o.data.materials.append(pm)
    o.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT").data.foreach_set("color", list(pcol) * 8)

cd = bpy.data.cameras.new("cam"); cd.sensor_fit = "HORIZONTAL"; cd.sensor_width = 36
cd.lens = cam["focal_px"] / cam["width"] * 36; cd.clip_start = 0.05; cd.clip_end = 100
co = bpy.data.objects.new("cam", cd); sc.collection.objects.link(co); sc.camera = co
R = Matrix(cam["cam_rot_world_from_cv"]) @ Matrix(((1, 0, 0), (0, -1, 0), (0, 0, -1)))   # Blender camera looks down -Z, +Y up
co.matrix_world = Matrix.Translation(cam["cam_pos"]) @ R.to_4x4()

sc.render.fps = int(round(cam["fps"])); sc.frame_start, sc.frame_end = 1, N
sc.render.resolution_x = size; sc.render.resolution_y = int(round(size * cam["height"] / cam["width"]))
sc.view_settings.view_transform = "Standard"
BG = (0.0075, 0.0105, 0.018)                           # source navy (sRGB 21,27,37) in linear
sc.world = bpy.data.worlds.new("w"); sc.world.color = BG
fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*[c * 1.6 for c in BG], 1)   # lit floor ~ backdrop
if "--eevee" in argv:
    sc.render.engine = "BLENDER_EEVEE_NEXT"
    sc.world.use_nodes = True; sc.world.node_tree.nodes["Background"].inputs["Color"].default_value = (*BG, 1)
    sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 3.0      # soft ambient fill
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sc.collection.objects.link(sun)
    sun.data.energy = 1.6; sun.data.angle = math.radians(12); sun.rotation_euler = (math.radians(35), math.radians(10), math.radians(-30))
    fill = bpy.data.objects.new("fill", bpy.data.lights.new("fill", "AREA")); sc.collection.objects.link(fill)
    fill.data.energy = 120; fill.data.size = 4; fill.location = (cam["cam_pos"][0], cam["cam_pos"][1], 3.0)
    fill.rotation_euler = (math.radians(55), 0, 0)
    sc.eevee.taa_render_samples = 32
else:
    sc.render.engine = "BLENDER_WORKBENCH"; sh = sc.display.shading
    sh.light = "STUDIO"; sh.color_type = "VERTEX"; sh.show_shadows = True; sh.shadow_intensity = 0.6
    sh.show_cavity = False
    floor.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT").data.foreach_set("color", [*BG, 1] * 4)
sc.render.image_settings.file_format = "PNG"; sc.render.filepath = f"{out}/f_"
bpy.ops.wm.save_as_mainfile(filepath=f"{out}/scene.blend")
if "--still" in argv:                                   # one frame, for look development
    sc.frame_set(int(argv[argv.index("--still") + 1])); sc.render.filepath = f"{out}/still.png"; bpy.ops.render.render(write_still=True)
else:
    bpy.ops.render.render(animation=True)
