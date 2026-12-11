# Preview what a gun actually looks like with the built camo: reads camoMaterials[SLOT] from the
# build's camo_<gun>.json and colours those base materials white (layer 0) / red (layer 1).
# Everything not listed stays dark grey (stock material, no camo).
# Usage: blender.exe -b --factory-startup --python preview_gun.py -- <out_dir>
import bpy, math, os, sys, json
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

RES = (1280, 760)
SLOT = 13
CAMO_JSON = os.path.join(CAMO, "redwhite", "build", "raw", "camo")
MDIR = os.path.join(CAMO, "shared", "gun_models", "dump_xmodel", "model_export")
WHITE = (236, 237, 240)
RED = (198, 26, 48)

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]
os.makedirs(OUT, exist_ok=True)
GUNS = [
    ("fn57", "fiveseven", MDIR + r"\t6_wpn_pistol_fiveseven_view_lod0.glb"),
    ("ballista", "ballista", MDIR + r"\t6_wpn_sniper_ballista_view_lod0.glb"),
    ("bscope", "ballista", MDIR + r"\t6_wpn_sniper_ballista_scope_view_lod0.glb"),
]


def lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def mat(name, rgb, metallic, rough):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(b.outputs['BSDF'], out.inputs['Surface'])
    b.inputs['Base Color'].default_value = (lin(rgb[0]), lin(rgb[1]), lin(rgb[2]), 1)
    b.inputs['Metallic'].default_value = metallic
    b.inputs['Roughness'].default_value = rough
    return m


import json
items = list(GUNS)

sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = RES
for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
    try:
        sc.render.engine = eng; break
    except Exception:
        pass
try:
    sc.eevee.taa_render_samples = 64; sc.eevee.use_raytracing = True
except Exception:
    pass
try:
    sc.view_settings.view_transform = 'Standard'
except Exception:
    pass

w = bpy.data.worlds.new("PG_W"); sc.world = w; w.use_nodes = True
wnt = w.node_tree; wnt.nodes.clear()
wo = wnt.nodes.new('ShaderNodeOutputWorld'); bg = wnt.nodes.new('ShaderNodeBackground')
tc = wnt.nodes.new('ShaderNodeTexCoord'); sep = wnt.nodes.new('ShaderNodeSeparateXYZ')
mr = wnt.nodes.new('ShaderNodeMapRange'); ramp = wnt.nodes.new('ShaderNodeValToRGB')
mr.inputs['From Min'].default_value = -1; mr.inputs['From Max'].default_value = 1
wnt.links.new(tc.outputs['Generated'], sep.inputs[0]); wnt.links.new(sep.outputs['Z'], mr.inputs['Value'])
wnt.links.new(mr.outputs['Result'], ramp.inputs['Fac'])
ramp.color_ramp.elements[0].color = (0.03, 0.03, 0.038, 1)
ramp.color_ramp.elements[1].color = (0.9, 0.93, 1.0, 1)
e = ramp.color_ramp.elements.new(0.55); e.color = (0.15, 0.16, 0.19, 1)
wnt.links.new(ramp.outputs['Color'], bg.inputs[0]); bg.inputs[1].default_value = 0.8
wnt.links.new(bg.outputs[0], wo.inputs['Surface'])

mA = mat("PG_white", WHITE, 0.0, 0.5)
mB = mat("PG_red", RED, 1.0, 0.22)
mX = mat("PG_stock", (26, 27, 30), 0.0, 0.6)

for tag, gun, glb in items:
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    doc = json.load(open(os.path.join(CAMO_JSON, "camo_%s.json" % gun), encoding="utf-8"))
    entry = doc["camoMaterials"][SLOT - 1]
    A = {o["baseMaterial"] for o in entry["materials"][0]["materialOverrides"]} if entry["materials"] else set()
    B = {o["baseMaterial"] for o in entry["materials"][1]["materialOverrides"]} if len(entry["materials"]) > 1 else set()
    print("PART %-12s A=%d B=%d" % (gun, len(A), len(B)))
    for n in sorted(A):
        print("   A", n)
    for n in sorted(B):
        print("   B", n)
    bpy.ops.import_scene.gltf(filepath=glb)
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    for o in meshes:
        for i in range(len(o.material_slots)):
            ms = o.material_slots[i]
            if not ms.material:
                continue
            key = ms.material.name
            key = key if key.startswith("mc/") else "mc/" + key.split('/')[-1].split('.')[0]
            ms.material = mA if key in A else mB if key in B else mX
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

    def area(nm, off, watts, sz, color=(1, 1, 1)):
        d = bpy.data.lights.new(nm, 'AREA'); d.energy = watts; d.size = sz; d.color = color
        o = bpy.data.objects.new(nm, d); bpy.context.collection.objects.link(o)
        o.location = ctr + off
        o.rotation_euler = (ctr - o.location).normalized().to_track_quat('-Z', 'Y').to_euler()

    area("K", side * L * 1.3 + up * L * 1.3 + long_axis * L * 0.5, 11, L * 0.9)
    area("F", side * L * 1.2 - up * L * 0.1 - long_axis * L * 1.0, 3, L * 1.4, (0.85, 0.9, 1.0))
    area("R", -side * L * 1.2 + up * L * 1.0 - long_axis * L * 0.3, 12, L * 0.6, (0.8, 0.88, 1.0))
    area("S1", side * L * 1.1 + up * L * 0.8 + long_axis * L * 0.15, 7, L * 0.26)
    cd = bpy.data.cameras.new("PG_Cam"); cd.lens = 70
    cam = bpy.data.objects.new("PG_Cam", cd); bpy.context.collection.objects.link(cam)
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

    for v, vdir in (("34", side * 1.0 + up * 0.34 + long_axis * 0.5), ("side", side * 1.0 + up * 0.08)):
        print("fit", tag, v, round(fit(vdir), 3))
        bpy.context.view_layer.update()
        sc.render.filepath = os.path.join(OUT, "%s_%s.png" % (tag, v))
        bpy.ops.render.render(write_still=True)
print("DONE")
