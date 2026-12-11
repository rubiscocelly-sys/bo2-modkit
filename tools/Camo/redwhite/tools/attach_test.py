# Calibration: mount attachments on their bone tags and render one gun so the offsets can be checked.
# Usage: blender.exe -b --factory-startup --python attach_test.py -- <out_dir>
import bpy, math, os, sys
from mathutils import Vector, Matrix

try:
    _HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    _HERE = None
if _HERE:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(_HERE))))
import paths
GAME = paths.GAME
CAMO = paths.CAMO

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUTDIR = argv[0] if argv else os.path.join(CAMO, "redwhite", "preview", "classes")
MDIR = os.path.join(CAMO, "shared", "gun_models", "dump_xmodel", "model_export")
INCH = 0.0254

CASES = [
    ("hk416", "t6_wpn_ar_hk416_view_lod0",
     [("t6_attach_optic_reflex_view_lod0", "tag_sights"),
      ("t6_attach_ar_silencer1_view_lod0", "tag_flash")]),
    ("fiveseven", "t6_wpn_pistol_fiveseven_view_lod0",
     [("t6_attach_optic_rmr_view_lod0", "tag_clip_full"),
      ("t6_attach_pistol_silencer_view_lod0", "tag_flash")]),
    ("mp7", "t6_wpn_smg_mp7_view_lod0",
     [("t6_attach_optic_holo_view_lod0", "tag_sights"),
      ("t6_attach_smg_silencer1_view_lod0", "tag_flash"),
      ("t6_attach_grip_view_lod0", "tag_grip_on")]),
]


def lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def mat(name, rgb, metallic, rough):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(b.outputs['BSDF'], out.inputs['Surface'])
    b.inputs['Base Color'].default_value = (lin(rgb[0]), lin(rgb[1]), lin(rgb[2]), 1)
    b.inputs['Metallic'].default_value = metallic
    b.inputs['Roughness'].default_value = rough
    return m


sc = bpy.data.scenes[0]
sc.render.engine = 'BLENDER_EEVEE'
try:
    sc.eevee.taa_render_samples = 32
except Exception:
    pass
try:
    sc.view_settings.view_transform = 'Standard'
except Exception:
    pass
mWhite = mat("T_white", (236, 237, 240), 0.0, 0.5)
mRed = mat("T_red", (198, 26, 48), 1.0, 0.22)
mStock = mat("T_stock", (30, 31, 34), 0.0, 0.6)


def clear():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)


def import_glb(name):
    before = {o.name for o in bpy.data.objects}
    bpy.ops.import_scene.gltf(filepath=os.path.join(MDIR, name + ".glb"))
    names = {o.name for o in bpy.data.objects} - before
    return [bpy.data.objects[n] for n in sorted(names)]


def tag_matrix(arm, tag):
    pb = arm.pose.bones.get(tag)
    if not pb:
        return None
    return arm.matrix_world @ pb.matrix


for tag, gun_model, attaches in CASES:
    clear()
    gun_objs = import_glb(gun_model)
    gun_roots = [o for o in gun_objs if o.parent is None]
    for r in gun_roots:
        r.scale = [v * INCH for v in r.scale]
    bpy.context.view_layer.update()
    arm = next(o for o in gun_objs if o.type == 'ARMATURE')
    for o in gun_objs:
        if o.type == 'MESH':
            for i in range(len(o.material_slots)):
                ms = o.material_slots[i]
                if ms.material:
                    nm = ms.material.name
                    ms.material = mRed if ('camo2' in nm or 'camo3' in nm) else mWhite
    for att, tag_name in attaches:
        m = tag_matrix(arm, tag_name)
        if m is None:
            print("  NO TAG", tag_name, "on", gun_model)
            continue
        objs = import_glb(att)
        roots = [o for o in objs if o.parent is None]
        empty = bpy.data.objects.new("mount_" + att, None)
        sc.collection.objects.link(empty)
        for r in roots:
            keep = r.matrix_world.copy()
            r.parent = empty
            r.matrix_world = keep
            r.scale = [v * INCH for v in r.scale]
        bpy.context.view_layer.update()
        empty.matrix_world = m
        empty.scale = (INCH, INCH, INCH)
        bpy.context.view_layer.update()
        print("  MOUNTED %-38s on %-14s" % (att, tag_name))
    pts = []
    dg = bpy.context.evaluated_depsgraph_get()
    for o in [x for x in bpy.data.objects if x.type == 'MESH']:
        oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = oe.matrix_world
        for i in range(0, len(me.vertices), 3):
            pts.append(mw @ me.vertices[i].co)
        oe.to_mesh_clear()
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    size = hi - lo; L = max(size); ctr = (lo + hi) * 0.5
    up = Vector((0, 0, 1)); side = Vector((0, -1, 0)); long_axis = Vector((1, 0, 0))

    def area(nm, off, watts, sz, color=(1, 1, 1)):
        d = bpy.data.lights.new(nm, 'AREA'); d.energy = watts; d.size = sz; d.color = color
        o = bpy.data.objects.new(nm, d); o.location = ctr + off
        o.rotation_euler = (ctr - o.location).normalized().to_track_quat('-Z', 'Y').to_euler()
        sc.collection.objects.link(o)

    area("K", side * L * 0.6 + up * L * 0.6, 60, L * 0.5)
    area("F", side * L * 0.5 - up * L * 0.1 - long_axis * L * 0.3, 20, L * 0.8, (0.85, 0.9, 1.0))
    area("R", -side * L * 0.5 + up * L * 0.5, 60, L * 0.4, (0.8, 0.88, 1.0))
    w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    wo = nt.nodes.new('ShaderNodeOutputWorld'); bg = nt.nodes.new('ShaderNodeBackground')
    bg.inputs[0].default_value = (0.3, 0.31, 0.34, 1); bg.inputs[1].default_value = 0.9
    nt.links.new(bg.outputs[0], wo.inputs['Surface'])
    sc.render.resolution_x, sc.render.resolution_y = 1600, 900
    cd = bpy.data.cameras.new("C"); cd.lens = 70
    cam = bpy.data.objects.new("C", cd); sc.collection.objects.link(cam); sc.camera = cam
    d = (side * 1.0 + up * 0.22 + long_axis * 0.25).normalized()
    Z = d; Y = (up - Z * up.dot(Z)).normalized(); X = Y.cross(Z).normalized()
    th = 18.0 / cd.lens; tv = th * 900 / 1600
    lk = ctr.copy(); dist = L * 1.6; k = 9.9
    for _ in range(50):
        C = lk + d * dist; nx = []; ny = []
        for p in pts:
            V = p - C; dep = -V.dot(Z)
            nx.append(V.dot(X) / (dep * th)); ny.append(V.dot(Y) / (dep * tv))
        k = max(max(map(abs, nx)), max(map(abs, ny)))
        dist *= (k * 1.04) ** 0.85
        lk += X * ((min(nx) + max(nx)) / 2 * dist * th) + Y * ((min(ny) + max(ny)) / 2 * dist * tv)
    loc = lk + d * dist
    cam.matrix_world = Matrix(((X.x, Y.x, Z.x, loc.x), (X.y, Y.y, Z.y, loc.y),
                               (X.z, Y.z, Z.z, loc.z), (0, 0, 0, 1)))
    sc.render.filepath = os.path.join(OUTDIR, "attach_%s.png" % tag)
    bpy.ops.render.render(write_still=True)
    print("RENDER", tag, "ndc", round(k, 3))
print("DONE")
