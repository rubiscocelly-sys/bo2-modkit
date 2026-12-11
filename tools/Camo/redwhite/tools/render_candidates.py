# Red-white camo look-dev on the M27 (hk416): 4 crimson "baked red" metal candidates for layer B.
# Usage: blender.exe -b --factory-startup --python render_candidates.py -- <out_dir>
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

GLB = os.path.join(paths.TOOLS, "AnimForge", "stock", "model_export", "t6_wpn_ar_hk416_view_lod0.glb")
OUT = sys.argv[sys.argv.index("--") + 1]
RES = (1280, 720)
os.makedirs(OUT, exist_ok=True)

# gold-camo partition on the hk416 (camo_hk416.json camoMaterials[1]) -- same as the shipped blue-white mod
A_SLOTS = {"mtl_t6_wpn_ar_hk416", "mtl_t6_wpn_ar_hk416_camo3", "mtl_t6_wpn_ar_hk416_grip"}
B_SLOTS = {"mtl_t6_wpn_ar_hk416_camo2", "mtl_t6_wpn_ar_hk416_grip_camo2", "mtl_t6_wpn_ar_hk416_camo4"}

# name: (sRGB 0-255 of the B-layer metal colour, roughness)
CANDS = {
    "1_litcrimson": ((222, 38, 62), 0.16),   # brightest, hardest reflection
    "2_bakedred":   ((198, 26, 48), 0.22),   # baked-red enamel, mid-high value
    "3_deepcrimson": ((172, 20, 42), 0.26),  # deeper crimson
    "4_burntred":   ((150, 16, 34), 0.20),   # darkest, oxidised look
}

def lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
bpy.ops.import_scene.gltf(filepath=GLB)
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
names = sorted({ms.material.name for o in meshes for ms in o.material_slots if ms.material})
print("GLB_MATERIALS", names)

def pbr(name, rgb, metallic, rough):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(b.outputs['BSDF'], out.inputs['Surface'])
    b.inputs['Base Color'].default_value = (lin(rgb[0]), lin(rgb[1]), lin(rgb[2]), 1)
    b.inputs['Metallic'].default_value = metallic
    b.inputs['Roughness'].default_value = rough
    return m

white = pbr("RW_white_paint", (236, 237, 240), 0.0, 0.42)
other = pbr("RW_other", (14, 14, 15), 0.0, 0.55)
reds = {k: pbr("RW_" + k, v[0], 1.0, v[1]) for k, v in CANDS.items()}

def base(n):
    return n.split('/')[-1].split('.')[0]

SLOTS = []
for o in meshes:
    for i, ms in enumerate(o.material_slots):
        n = base(ms.material.name) if ms.material else ''
        SLOTS.append((o, i, 'A' if n in A_SLOTS else 'B' if n in B_SLOTS else 'X'))
print("SLOT_KINDS", [(base(o.material_slots[i].material.name), k) for o, i, k in SLOTS])

def apply(red):
    for o, i, k in SLOTS:
        o.material_slots[i].material = white if k == 'A' else red if k == 'B' else other

sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = RES
sc.render.resolution_percentage = 100
for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE', 'CYCLES'):
    try:
        sc.render.engine = eng
        break
    except Exception:
        continue
print("ENGINE", sc.render.engine)
try:
    sc.eevee.taa_render_samples = 64
    sc.eevee.use_raytracing = True
except Exception as e:
    print("eevee opt", e)
try:
    sc.view_settings.view_transform = 'Standard'
except Exception:
    pass

# world: soft studio gradient for reflections, flat dark backdrop for the camera
world = bpy.data.worlds.new("W"); sc.world = world; world.use_nodes = True
wnt = world.node_tree; wnt.nodes.clear()
wout = wnt.nodes.new('ShaderNodeOutputWorld')
tc = wnt.nodes.new('ShaderNodeTexCoord')
sep = wnt.nodes.new('ShaderNodeSeparateXYZ')
ramp = wnt.nodes.new('ShaderNodeValToRGB')
mr = wnt.nodes.new('ShaderNodeMapRange')
bg1 = wnt.nodes.new('ShaderNodeBackground')
bg2 = wnt.nodes.new('ShaderNodeBackground')
mix = wnt.nodes.new('ShaderNodeMixShader')
lp = wnt.nodes.new('ShaderNodeLightPath')
wnt.links.new(tc.outputs['Generated'], sep.inputs[0])
mr.inputs['From Min'].default_value = -1.0
mr.inputs['From Max'].default_value = 1.0
wnt.links.new(sep.outputs['Z'], mr.inputs['Value'])
wnt.links.new(mr.outputs['Result'], ramp.inputs['Fac'])
ramp.color_ramp.elements[0].color = (0.02, 0.02, 0.025, 1)
ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.05, 1)
e = ramp.color_ramp.elements.new(0.5); e.color = (0.16, 0.17, 0.19, 1)
wnt.links.new(ramp.outputs['Color'], bg1.inputs[0]); bg1.inputs[1].default_value = 1.1
bg2.inputs[0].default_value = (0.045, 0.048, 0.055, 1); bg2.inputs[1].default_value = 1.0
wnt.links.new(lp.outputs['Is Camera Ray'], mix.inputs[0])
wnt.links.new(bg1.outputs[0], mix.inputs[1]); wnt.links.new(bg2.outputs[0], mix.inputs[2])
wnt.links.new(mix.outputs[0], wout.inputs['Surface'])

def light(kind, name, energy, rot=None, loc=None, size=None):
    d = bpy.data.lights.new(name, kind); d.energy = energy
    if size: d.size = size
    o = bpy.data.objects.new(name, d)
    if rot: o.rotation_euler = [math.radians(a) for a in rot]
    if loc: o.location = loc
    bpy.context.collection.objects.link(o)
    return o

cam_data = bpy.data.cameras.new("CAM"); cam_data.lens = 62
cam = bpy.data.objects.new("CAM", cam_data)
bpy.context.collection.objects.link(cam); sc.camera = cam

pts = []
dg = bpy.context.evaluated_depsgraph_get()
for o in meshes:
    oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = oe.matrix_world
    for i in range(0, len(me.vertices), 3):
        pts.append(mw @ me.vertices[i].co)
    oe.to_mesh_clear()
lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
size = hi - lo
L = max(size)
ctr = (lo + hi) * 0.5
axes = [(Vector((1, 0, 0)), size.x), (Vector((0, 1, 0)), size.y), (Vector((0, 0, 1)), size.z)]
long_axis = max(axes, key=lambda a: a[1])[0]
up0 = Vector((0, 0, 1))
if abs(long_axis.dot(up0)) > 0.9:
    up0 = Vector((0, 1, 0))
side = long_axis.cross(up0).normalized()
print("BBOX", tuple(round(v, 3) for v in lo), tuple(round(v, 3) for v in hi), "LONG", tuple(long_axis))

def aim(o, target):
    d = (target - o.location).normalized()
    o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

def area(name, off, energy, sz):
    o = light('AREA', name, energy, loc=ctr + off, size=sz)
    aim(o, ctr)

SIDE = float(os.environ.get("BW_SIDE", "1"))
side = side * SIDE
area("KEY", side * L * 1.6 + up0 * L * 1.5 + long_axis * L * 0.6, 2.2 * L * L * 10, L * 1.2)
area("FILL", side * L * 1.2 - up0 * L * 0.2 - long_axis * L * 1.2, 0.7 * L * L * 10, L * 1.6)
area("RIM", -side * L * 1.4 + up0 * L * 1.2 - long_axis * L * 0.4, 1.6 * L * L * 10, L * 0.8)
area("STRIP", side * L * 0.6 + up0 * L * 2.0, 1.2 * L * L * 10, L * 2.0)
# two small hard sources: crisp specular streaks so the B-layer metal reads as metal
area("SPEC1", side * L * 1.1 + up0 * L * 0.9 + long_axis * L * 0.2, 3.4 * L * L * 10, L * 0.30)
area("SPEC2", side * L * 1.3 + up0 * L * 0.5 - long_axis * L * 0.5, 2.2 * L * L * 10, L * 0.22)

def fit(direction, margin=1.12, lens=62):
    d = Vector(direction).normalized(); fwd = -d
    up = up0
    Z = -fwd; Y = (up - Z * up.dot(Z)).normalized(); X = Y.cross(Z).normalized()
    th = 18.0 / lens; tv = th * RES[1] / RES[0]
    look = ctr.copy(); dist = L * 2.2; k = 9.9
    for _ in range(40):
        C = look + d * dist
        nx = []; ny = []
        for P in pts:
            V = P - C; dep = V.dot(fwd)
            nx.append(V.dot(X) / (dep * th)); ny.append(V.dot(Y) / (dep * tv))
        k = max(max(abs(v) for v in nx), max(abs(v) for v in ny))
        dist *= (k * margin) ** 0.85
        cx = (min(nx) + max(nx)) / 2; cy = (min(ny) + max(ny)) / 2
        look = look + X * (cx * dist * th) + Y * (cy * dist * tv)
    loc = look + d * dist
    cam.matrix_world = Matrix(((X.x, Y.x, Z.x, loc.x), (X.y, Y.y, Z.y, loc.y), (X.z, Y.z, Z.z, loc.z), (0, 0, 0, 1)))
    return k

VIEWS = {"34": side * 1.0 + up0 * 0.38 + long_axis * 0.55, "side": side * 1.0 + up0 * 0.08}
for cname, red in reds.items():
    apply(red)
    for vname, vdir in VIEWS.items():
        k = fit(vdir)
        bpy.context.view_layer.update()
        sc.render.filepath = os.path.join(OUT, "m27_%s_%s.png" % (cname, vname))
        bpy.ops.render.render(write_still=True)
        print("RENDER", cname, vname, "worst_ndc=%.3f" % k)
print("DONE")
