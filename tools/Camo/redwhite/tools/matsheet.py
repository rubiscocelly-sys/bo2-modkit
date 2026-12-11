# Material-ID sheet: render BO2 weapon xmodels with every material in a distinct flat colour so
# the material->part mapping can be identified by eye (material names are positional: camo1/2/3).
# Usage: blender.exe -b --factory-startup --python matsheet.py -- <out_dir>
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
RES = (1100, 700)
MDIR = os.path.join(CAMO, "shared", "gun_models", "dump_xmodel", "model_export")

MODELS = [
    ("fn57", os.path.join(MDIR, "t6_wpn_pistol_fiveseven_view_lod0.glb"),
     ["34", "side"]),
    ("ballista", os.path.join(MDIR, "t6_wpn_sniper_ballista_view_lod0.glb"),
     ["34", "side"]),
    ("ballista_scope", os.path.join(MDIR, "t6_wpn_sniper_ballista_scope_view_lod0.glb"),
     ["34"]),
]
# distinct flat colours, assigned in sorted material-name order
PALETTE = [(220, 40, 40), (40, 150, 220), (230, 200, 40), (40, 200, 90),
           (200, 60, 200), (240, 130, 30), (90, 220, 220), (150, 150, 255)]


def lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def clear():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)


def flat(name, rgb):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(b.outputs['BSDF'], out.inputs['Surface'])
    b.inputs['Base Color'].default_value = (lin(rgb[0]), lin(rgb[1]), lin(rgb[2]), 1)
    b.inputs['Roughness'].default_value = 0.65
    b.inputs['Metallic'].default_value = 0.0
    return m


sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = RES
for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
    try:
        sc.render.engine = eng
        break
    except Exception:
        pass
try:
    sc.eevee.taa_render_samples = 32
except Exception:
    pass
try:
    sc.view_settings.view_transform = 'Standard'
except Exception:
    pass

# world: even grey so flat colours read cleanly
w = bpy.data.worlds.new("MS_W"); sc.world = w; w.use_nodes = True
wnt = w.node_tree; wnt.nodes.clear()
wo = wnt.nodes.new('ShaderNodeOutputWorld'); bg = wnt.nodes.new('ShaderNodeBackground')
bg.inputs[0].default_value = (0.25, 0.26, 0.28, 1); bg.inputs[1].default_value = 1.0
wnt.links.new(bg.outputs[0], wo.inputs['Surface'])

for tag, glb, views in MODELS:
    clear()
    bpy.ops.import_scene.gltf(filepath=glb)
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    names = {}
    for o in meshes:
        for ms in o.material_slots:
            if ms.material:
                names.setdefault(ms.material.name.split('/')[-1].split('.')[0], ms.material.name)
    order = sorted(names)
    legend = {}
    for i, n in enumerate(order):
        rgb = PALETTE[i % len(PALETTE)]
        m = flat("MS_%s_%d" % (tag, i), rgb)
        legend[n] = (rgb, i)
    print("LEGEND", tag)
    for n in order:
        rgb, i = legend[n]
        print("  %-52s rgb(%3d,%3d,%3d)" % (n, rgb[0], rgb[1], rgb[2]))
    for o in meshes:
        for ms in o.material_slots:
            if ms.material:
                n = ms.material.name.split('/')[-1].split('.')[0]
                rgb, i = legend[n]
                ms.material = bpy.data.materials["MS_%s_%d" % (tag, i)]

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

    area("K", side * L * 1.4 + up * L * 1.4 + long_axis * L * 0.6, 12, L * 1.2)
    area("F", side * L * 1.2 + up * L * 0.2 - long_axis * L * 1.2, 5, L * 1.6)
    area("R", -side * L * 1.4 + up * L * 1.2, 9, L * 1.0)

    cd = bpy.data.cameras.new("MS_Cam"); cd.lens = 70
    cam = bpy.data.objects.new("MS_Cam", cd); bpy.context.collection.objects.link(cam)
    sc.camera = cam

    def fit(direction, margin=1.12):
        d = direction.normalized(); Z = d
        Y = (up - Z * up.dot(Z)).normalized(); X = Y.cross(Z).normalized()
        th = 18.0 / cd.lens; tv = th * RES[1] / RES[0]
        look = ctr.copy(); dist = L * 2.2; k = 9.9
        for _ in range(40):
            C = look + d * dist; nx = []; ny = []
            for P in pts:
                V = P - C; dep = -V.dot(Z)
                nx.append(V.dot(X) / (dep * th)); ny.append(V.dot(Y) / (dep * tv))
            k = max(max(map(abs, nx)), max(map(abs, ny))); dist *= (k * margin) ** 0.85
            look += X * ((min(nx) + max(nx)) / 2 * dist * th) + Y * ((min(ny) + max(ny)) / 2 * dist * tv)
        loc = look + d * dist
        cam.matrix_world = Matrix(((X.x, Y.x, Z.x, loc.x), (X.y, Y.y, Z.y, loc.y),
                                   (X.z, Y.z, Z.z, loc.z), (0, 0, 0, 1)))
        return k

    for v in views:
        vdir = (side * 1.0 + up * 0.32 + long_axis * 0.5) if v == "34" else (side * 1.0 + up * 0.06)
        print("fit", tag, v, round(fit(vdir), 3))
        bpy.context.view_layer.update()
        sc.render.filepath = os.path.join(OUT, "%s_%s.png" % (tag, v))
        bpy.ops.render.render(write_still=True)
print("DONE")
