# Acceptance scene for the black-gold camo on the MP7. Builds a separate scene "BlackGold_MP7" + SFX
# and leaves every other scene alone. ASCII only.
# A = polished Nero Marquina marble (shipped colour map), B = dark gold metal (shipped specular map).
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
GLB = os.path.join(CAMO, "shared", "gun_models", "dump_xmodel", "model_export", "t6_wpn_smg_mp7_view_lod0.glb")
VARIANT = globals().get("VARIANT", "marquina")     # marquina / inkjade / granite / portoro
SFX = "" if VARIANT == "marquina" else "_" + VARIANT
TEX = os.path.join(CAMO, "blackgold", "textures" + SFX)
OUTDIR = os.path.join(CAMO, "blackgold", "preview")
BLEND = os.path.join(CAMO, "blackgold", "blackgold_mp7.blend")
ROUGH_A = {"marquina": 0.07, "inkjade": 0.04, "granite": 0.12, "portoro": 0.07}[VARIANT]
# camo_mp7.json camoMaterials[3] (diamond) partition, the one build.py copies for this gun
A_SLOTS = {"mtl_t6_wpn_smg_mp7_camo3", "mtl_t6_wpn_smg_mp7_camo4"}
B_SLOTS = {"mtl_t6_wpn_smg_mp7_camo1", "mtl_t6_wpn_smg_mp7_camo2"}
TILE_A, TILE_B = 3.0, 10.0

sc = bpy.data.scenes.get("BlackGold_MP7" + SFX) or bpy.data.scenes.new("BlackGold_MP7" + SFX)
bpy.context.window.scene = sc
for o in list(sc.collection.all_objects):
    bpy.data.objects.remove(o, do_unlink=True)

before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=GLB)
new = [o for o in bpy.data.objects if o not in before]
for r in [o for o in new if o.parent is None]:
    r.scale = [s * 0.0254 for s in r.scale]          # glb is in inches
bpy.context.view_layer.update()
meshes = [o for o in new if o.type == 'MESH']


def mat(name):
    name = name + SFX                                 # per-variant materials: never touch another scene's
    m = bpy.data.materials.get(name)
    if m:
        bpy.data.materials.remove(m)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()                                  # never look nodes up by (localized) name
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(b.outputs['BSDF'], out.inputs['Surface'])
    return m, nt, b


def tex(nt, png, tile):
    img = bpy.data.images.load(os.path.join(TEX, png), check_existing=True); img.reload()
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = img
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (tile, tile, 1)
    nt.links.new(tc.outputs['UV'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], tx.inputs['Vector'])
    return tx


# A: polished black marble / jade: dielectric, near-mirror, clear coat for the wet-stone depth
mA, nt, b = mat("BG_A_black_marble")
nt.links.new(tex(nt, "preview_a_col.png", TILE_A).outputs['Color'], b.inputs['Base Color'])
b.inputs['Metallic'].default_value = 0.0
b.inputs['Roughness'].default_value = ROUGH_A
for k, v in (('Coat Weight', 1.0), ('Coat Roughness', 0.03), ('IOR', 1.62)):
    if k in b.inputs:
        b.inputs[k].default_value = v

# B: dark gold. PBR stand-in for the game's fake metal: base colour = shipped specular map.
mB, nt, b = mat("BG_B_dark_gold")
nt.links.new(tex(nt, "preview_b_spc.png", TILE_B).outputs['Color'], b.inputs['Base Color'])
b.inputs['Metallic'].default_value = 1.0
b.inputs['Roughness'].default_value = 0.36

mX, nt, b = mat("BG_other_black")
b.inputs['Base Color'].default_value = (0.006, 0.006, 0.007, 1); b.inputs['Roughness'].default_value = 0.55

for o in meshes:
    for ms in o.material_slots:
        n = ms.material.name.split('/')[-1].split('.')[0] if ms.material else ''
        ms.material = mA if n in A_SLOTS else mB if n in B_SLOTS else mX

# bounds from the EVALUATED (skinned) meshes; raw vertices miss the posed stock.
dg = bpy.context.evaluated_depsgraph_get()
pts = []
for o in meshes:
    oe = o.evaluated_get(dg); me = oe.to_mesh()
    pts += [oe.matrix_world @ me.vertices[i].co for i in range(0, len(me.vertices), 3)]
    oe.to_mesh_clear()
lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
size = hi - lo; L = max(size); ctr = (lo + hi) / 2
ax = [Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))]
long_axis = ax[max(range(3), key=lambda i: size[i])]
up = Vector((0, 0, 1)) if abs(long_axis.z) < 0.9 else Vector((0, 1, 0))
side = long_axis.cross(up).normalized()

col = sc.collection


def link(o):
    col.objects.link(o)
    return o


def area(name, off, watts, sz, color=(1, 1, 1)):
    d = bpy.data.lights.new(name, 'AREA'); d.energy = watts; d.size = sz; d.color = color
    o = link(bpy.data.objects.new(name, d)); o.location = ctr + off
    o.rotation_euler = (ctr - o.location).normalized().to_track_quat('-Z', 'Y').to_euler()


# watts for a ~0.9 m gun in metres (the blue-white first try at 60/18/55/35 blew the white out)
area("BG_Key", side * L * 1.3 + up * L * 1.3 + long_axis * L * 0.5, 4.5, L * 0.9)
area("BG_Fill", side * L * 1.2 - up * L * 0.1 - long_axis * L * 1.0, 0.7, L * 1.4, (0.85, 0.9, 1.0))
area("BG_Rim", -side * L * 1.2 + up * L * 1.0 - long_axis * L * 0.3, 5, L * 0.6, (0.8, 0.88, 1.0))
area("BG_TopStrip", up * L * 1.6 + side * L * 0.3, 1.6, L * 1.8)
# two small hard sources: crisp specular streaks so the red metal reads as metal
area("BG_Spec1", side * L * 1.1 + up * L * 0.8 + long_axis * L * 0.15, 3.2, L * 0.26)
area("BG_Spec2", side * L * 1.3 + up * L * 0.45 - long_axis * L * 0.45, 2.2, L * 0.20)

bpy.ops.mesh.primitive_plane_add(size=L * 12, location=ctr - up * (size.dot(up) / 2 + 0.02))
fl = bpy.context.active_object; fl.name = "BG_Floor"
fm = bpy.data.materials.get("BG_backdrop") or bpy.data.materials.new("BG_backdrop")
fm.use_nodes = True
fb = next(n for n in fm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
fb.inputs['Base Color'].default_value = (0.02, 0.021, 0.024, 1); fb.inputs['Roughness'].default_value = 0.55
fl.data.materials.clear(); fl.data.materials.append(fm)

# world: vertical gradient so the metal has something to reflect
w = bpy.data.worlds.get("BG_World") or bpy.data.worlds.new("BG_World")
sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
out = nt.nodes.new('ShaderNodeOutputWorld'); bg = nt.nodes.new('ShaderNodeBackground')
tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
mr = nt.nodes.new('ShaderNodeMapRange'); ramp = nt.nodes.new('ShaderNodeValToRGB')
mr.inputs['From Min'].default_value = -1; mr.inputs['From Max'].default_value = 1
nt.links.new(tc.outputs['Generated'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
nt.links.new(mr.outputs['Result'], ramp.inputs['Fac'])
ramp.color_ramp.elements[0].color = (0.03, 0.03, 0.038, 1); ramp.color_ramp.elements[1].color = (0.9, 0.93, 1.0, 1)
e = ramp.color_ramp.elements.new(0.70); e.color = (0.05, 0.05, 0.06, 1)
nt.links.new(ramp.outputs['Color'], bg.inputs[0]); bg.inputs[1].default_value = 0.16
nt.links.new(bg.outputs[0], out.inputs['Surface'])

sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
cd = bpy.data.cameras.new("BG_Cam"); cd.lens = 70
cam = link(bpy.data.objects.new("BG_Cam", cd)); sc.camera = cam


def fit(direction, margin=1.15, look=None, cloud=None):
    """frame by projection, not by AABB; returns worst NDC (must be <= 1)"""
    P_all = cloud if cloud is not None else pts
    lk0 = (sum(P_all, Vector()) / len(P_all)) if look is None else look
    d = direction.normalized(); Z = d; Y = (up - Z * up.dot(Z)).normalized(); X = Y.cross(Z).normalized()
    th = 18.0 / cd.lens; tv = th * 1080 / 1920; lk = lk0.copy(); dist = L * 2.5; k = 9.9
    for _ in range(40):
        C = lk + d * dist; nx = []; ny = []
        for P in P_all:
            V = P - C; dep = -V.dot(Z); nx.append(V.dot(X) / (dep * th)); ny.append(V.dot(Y) / (dep * tv))
        k = max(max(map(abs, nx)), max(map(abs, ny))); dist *= (k * margin) ** 0.85
        lk += X * ((min(nx) + max(nx)) / 2 * dist * th) + Y * ((min(ny) + max(ny)) / 2 * dist * tv)
    loc = lk + d * dist
    cam.matrix_world = Matrix(((X.x, Y.x, Z.x, loc.x), (X.y, Y.y, Z.y, loc.y), (X.z, Y.z, Z.z, loc.z), (0, 0, 0, 1)))
    return k


for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
    try:
        sc.render.engine = eng
        break
    except TypeError:
        pass
try:
    sc.eevee.taa_render_samples = 96; sc.eevee.use_raytracing = True
except Exception as ex:
    print(ex)
try:
    sc.view_settings.view_transform = 'Standard'
except Exception as ex:
    print(ex)

SHOTS = [
    ("mp7_blackgold%s_34.png" % SFX, side * 1.0 + up * 0.36 + long_axis * 0.55, 1.15, None, None),
    ("mp7_blackgold%s_side.png" % SFX, side * 1.0 + up * 0.10, 1.10, None, None),
]
for fname, vdir, mg, look, cloud in SHOTS:
    print("worst_ndc", fname, round(fit(vdir, mg, look, cloud), 3))
    bpy.context.view_layer.update()
    sc.render.filepath = os.path.join(OUTDIR, fname)
    bpy.ops.render.render(write_still=True)

# closeup: frame only the points near the receiver (middle + top of the gun)
mid = ctr + long_axis * 0.0
cloud = [p for p in pts if (p - mid).length < L * 0.22]
if len(cloud) > 200:
    cd.lens = 85
    print("worst_ndc detail", round(fit(side * 0.85 + up * 0.55 - long_axis * 0.25, 1.05, mid, cloud), 3))
    bpy.context.view_layer.update()
    sc.render.filepath = os.path.join(OUTDIR, "mp7_blackgold%s_detail.png" % SFX)
    bpy.ops.render.render(write_still=True)
    cd.lens = 70

for vname, vdir in (("34", side * 1.0 + up * 0.36 + long_axis * 0.55),):
    fit(vdir, 1.15)
for win in bpy.context.window_manager.windows:      # show it live: rendered viewport through the camera
    for a in win.screen.areas:
        if a.type == 'VIEW_3D':
            a.spaces.active.shading.type = 'RENDERED'
            a.spaces.active.region_3d.view_perspective = 'CAMERA'
bpy.ops.wm.save_as_mainfile(filepath=BLEND, copy=True)
print("rendered", sc.render.engine, "scene", sc.name)
