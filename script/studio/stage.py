"""The studio set shared by the authored clips (triceps_dip.py) and the fitted renders (script/seven/render.py --studio):
seamless backdrop, round mat, four soft lights and prop colours. Blender only."""
import bpy, math
from mathutils import Vector

def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)

def mat(name, hexc, rough=0.55):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*lin(hexc), 1); b.inputs["Roughness"].default_value = rough
    return m

SEAT, LEGS = ("ffc23d", 0.4), ("2b2f4a", 0.3)

def build(heading, centre=(0.0, -0.3), mat_radius=0.92):
    """heading: radians about z, the way the camera looks from (0 = from -y). centre: (x, y) under the figure."""
    sc = bpy.context.scene
    cx, cy = centre
    turn = lambda x, y: (cx + x * math.cos(heading) - y * math.sin(heading), cy + x * math.sin(heading) + y * math.cos(heading))
    prof = ([(-6.0, -0.007), (2.6, -0.007)]
            + [(2.6 + 1.4 * math.sin(t), -0.007 + 1.4 * (1 - math.cos(t))) for t in [i * math.pi / 24 for i in range(1, 13)]]
            + [(4.0, 7.0)])
    vs = [(x, y, z) for y, z in prof for x in (-9.0, 9.0)]
    me = bpy.data.meshes.new("cyc")
    me.from_pydata(vs, [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(prof) - 1)]); me.update()
    for p in me.polygons: p.use_smooth = True
    cyc = bpy.data.objects.new("cyc", me); sc.collection.objects.link(cyc)
    cyc.rotation_euler = (0, 0, heading); cyc.location = (cx, cy, 0); me.materials.append(mat("sweep", "6a4bb0", 0.85))
    bpy.ops.mesh.primitive_cylinder_add(radius=mat_radius, depth=0.006, location=(cx, cy, -0.0033), vertices=160)
    bpy.context.object.data.materials.append(mat("mat", "18b8ae", 0.65))
    w = bpy.data.worlds.new("studio"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs["Color"].default_value = (*lin("8d74d6"), 1); bg.inputs["Strength"].default_value = 0.75
    # positions are relative to a camera looking from heading; the authored dip was lit at heading 76 degrees
    base = heading - math.radians(76)
    rot = lambda x, y: (cx + x * math.cos(base) - y * math.sin(base), cy + x * math.sin(base) + y * math.cos(base))
    for name, energy, size, (x, y, z), color in (
            ("key", 120, 1.6, (-2.2, -1.3, 2.6), (1.0, 0.91, 0.80)), ("fill", 35, 3.0, (2.4, -1.5, 1.0), (0.75, 0.82, 1.0)),
            ("rim", 110, 1.0, (1.2, 2.5, 2.0), (0.35, 0.9, 1.0)), ("kick", 30, 1.0, (-2.0, 1.7, 1.2), (0.72, 0.62, 1.0))):
        d = bpy.data.lights.new(name, "AREA"); d.energy = energy; d.size = size; d.color = color
        o = bpy.data.objects.new(name, d); sc.collection.objects.link(o)
        px, py = rot(x, y); o.location = (px, py, z)
        o.rotation_euler = (Vector((cx, cy + 0.1, 0.5)) - Vector((px, py, z))).to_track_quat("-Z", "Y").to_euler()

def box(centre, half, yaw, material, bevel=0.012):
    bpy.ops.mesh.primitive_cube_add(size=2, location=centre, rotation=(0, 0, yaw)); o = bpy.context.object
    o.scale = half; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    b = o.modifiers.new("round", "BEVEL"); b.width = bevel; b.segments = 3
    o.data.materials.append(material)
    for p in o.data.polygons: p.use_smooth = True
    return o
