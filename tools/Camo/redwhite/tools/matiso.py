# Single-material isolation renders: one material bright red, everything else grey, side view.
# Usage: blender.exe -b --factory-startup --python matiso.py -- <out_dir>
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

OUT = sys.argv[sys.argv.index("--") + 1]
os.makedirs(OUT, exist_ok=True)
RES = (1000, 620)
D = os.path.join(CAMO, "shared", "gun_models", "dump_xmodel", "model_export")
MODELS = [
    ("fn57", D + r"\t6_wpn_pistol_fiveseven_view_lod0.glb",
     ["mtl_t6_wpn_pistol_fiveseven_camo1", "mtl_t6_wpn_pistol_fiveseven_camo2", "mtl_t6_wpn_pistol_fiveseven_camo3"]),
    ("ballista", D + r"\t6_wpn_sniper_ballista_view_lod0.glb",
     ["mtl_t6_wpn_sniper_ballista_camo1", "mtl_t6_wpn_sniper_ballista_camo2",
      "mtl_t6_wpn_sniper_ballista_camo3", "mtl_t6_wpn_sniper_ballista_sights"]),
    ("scope", D + r"\t6_wpn_sniper_ballista_scope_view_lod0.glb",
     ["mtl_t6_wpn_sniper_ballista_scope_camo1", "mtl_t6_wpn_sniper_ballista_scope_camo2",
      "mtl_t6_wpn_sniper_ballista_camo3"]),
    ("fn57world", D + r"\t6_wpn_pistol_fiveseven_world_lod0.glb",
     ["mtl_t6_wpn_pistol_fiveseven_camo1", "mtl_t6_wpn_pistol_fiveseven_camo2", "mtl_t6_wpn_pistol_fiveseven_camo3"]),
    ("ballistaworld", D + r"\t6_wpn_sniper_ballista_world_lod0.glb",
     ["mtl_t6_wpn_sniper_ballista_camo1", "mtl_t6_wpn_sniper_ballista_camo2",
      "mtl_t6_wpn_sniper_ballista_camo3", "mtl_t6_wpn_sniper_ballista_sights"]),
    ("scopeworld", D + r"\t6_wpn_sniper_ballista_scope_world_lod0.glb",
     ["mtl_t6_wpn_sniper_ballista_scope_camo1", "mtl_t6_wpn_sniper_ballista_scope_camo2"]),
]

def lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def mat(name, rgb):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(b.outputs['BSDF'], out.inputs['Surface'])
    b.inputs['Base Color'].default_value = (lin(rgb[0]), lin(rgb[1]), lin(rgb[2]), 1)
    b.inputs['Roughness'].default_value = 0.7
    return m

sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = RES
for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
    try:
        sc.render.engine = eng; break
    except Exception:
        pass
try:
    sc.eevee.taa_render_samples = 24
except Exception:
    pass
try:
    sc.view_settings.view_transform = 'Standard'
except Exception:
    pass
w = bpy.data.worlds.new("IS_W"); sc.world = w; w.use_nodes = True
wnt = w.node_tree; wnt.nodes.clear()
wo = wnt.nodes.new('ShaderNodeOutputWorld'); bg = wnt.nodes.new('ShaderNodeBackground')
bg.inputs[0].default_value = (0.22, 0.23, 0.25, 1); bg.inputs[1].default_value = 1.0
wnt.links.new(bg.outputs[0], wo.inputs['Surface'])

for tag, glb, focus in MODELS:
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    bpy.ops.import_scene.gltf(filepath=glb)
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    grey = mat("IS_grey", (120, 122, 126))
    hot = mat("IS_hot", (235, 30, 45))
    orig = {}
    for o in meshes:
        for ms in o.material_slots:
            if ms.material:
                orig[ms.material.name] = True
    # colour every material grey, keep a handle so we can flip one to red
    byname = {}
    for n in sorted(orig):
        key = n.split('/')[-1].split('.')[0]
        m = mat("IS_" + key, (120, 122, 126))
        byname[key] = m
    # remember each slot's ORIGINAL key before any reassignment
    slots = [(o, i, o.material_slots[i].material.name.split('/')[-1].split('.')[0])
             for o in meshes for i in range(len(o.material_slots)) if o.material_slots[i].material]
    for o, i, key in slots:
        o.material_slots[i].material = byname[key]
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in meshes:
        oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = oe.matrix_world
        for i in range(0, len(me.vertices), 3):
            pts.append(mw @ me.vertices[i].co)
        oe.to_mesh_clear()
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    size = hi - lo; L = max(size); ctr = (lo + hi) * 0.5
    ax = [Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))]
    long_axis = ax[max(range(3), key=lambda i: size[i])]
    up = Vector((0, 0, 1)) if abs(long_axis.z) < 0.9 else Vector((0, 1, 0))
    side = long_axis.cross(up).normalized()

    def area(nm, off, watts, sz):
        d = bpy.data.lights.new(nm, 'AREA'); d.energy = watts; d.size = sz
        o = bpy.data.objects.new(nm, d); bpy.context.collection.objects.link(o)
        o.location = ctr + off
        o.rotation_euler = (ctr - o.location).normalized().to_track_quat('-Z', 'Y').to_euler()

    area("K", side * L * 1.3 + up * L * 1.3 + long_axis * L * 0.4, 10, L * 1.2)
    area("F", side * L * 1.1 + up * L * 0.3 - long_axis * L * 1.1, 5, L * 1.6)
    cd = bpy.data.cameras.new("IS_Cam"); cd.lens = 70
    cam = bpy.data.objects.new("IS_Cam", cd); bpy.context.collection.objects.link(cam)
    sc.camera = cam
    d = (side * 1.0 + up * 0.10).normalized(); Z = d
    Y = (up - Z * up.dot(Z)).normalized(); X = Y.cross(Z).normalized()
    th = 18.0 / cd.lens; tv = th * RES[1] / RES[0]
    look = ctr.copy(); dist = L * 2.2; k = 9.9
    for _ in range(40):
        C = look + d * dist; nx = []; ny = []
        for P in pts:
            V = P - C; dep = -V.dot(Z)
            nx.append(V.dot(X) / (dep * th)); ny.append(V.dot(Y) / (dep * tv))
        k = max(max(map(abs, nx)), max(map(abs, ny))); dist *= (k * 1.10) ** 0.85
        look += X * ((min(nx) + max(nx)) / 2 * dist * th) + Y * ((min(ny) + max(ny)) / 2 * dist * tv)
    loc = look + d * dist
    cam.matrix_world = Matrix(((X.x, Y.x, Z.x, loc.x), (X.y, Y.y, Z.y, loc.y),
                               (X.z, Y.z, Z.z, loc.z), (0, 0, 0, 1)))
    print("SLOTS", tag, sorted({k for _, _, k in slots}))
    for want in focus:
        for o, i, key in slots:
            o.material_slots[i].material = hot if key == want else byname[key]
        bpy.context.view_layer.update()
        sc.render.filepath = os.path.join(OUT, "%s__%s.png" % (tag, want.replace("mtl_t6_", "")))
        bpy.ops.render.render(write_still=True)
        print("RENDER", tag, want)
print("DONE")
