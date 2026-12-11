# Acceptance scene for the blue-white camo on the M27 (hk416). Run inside the user's live
# Blender (MCP execute_blender_code, or Text Editor > Run Script). Builds a separate scene
# "BlueWhite_M27" and leaves every other scene alone. ASCII only.
# Final values are the ones the user accepted on 2026-11-15.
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
TEX = os.path.join(CAMO, "bluewhite", "textures")
OUT = os.path.join(CAMO, "bluewhite", "preview", "m27_bluewhite_34.png")
# camo_hk416.json camoMaterials[1] (gold) partition, the one build.py copies for this gun
A_SLOTS = {"mtl_t6_wpn_ar_hk416", "mtl_t6_wpn_ar_hk416_camo3", "mtl_t6_wpn_ar_hk416_grip"}
B_SLOTS = {"mtl_t6_wpn_ar_hk416_camo2", "mtl_t6_wpn_ar_hk416_grip_camo2", "mtl_t6_wpn_ar_hk416_camo4"}

sc = bpy.data.scenes.get("BlueWhite_M27") or bpy.data.scenes.new("BlueWhite_M27")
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


def lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def mat(name):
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


# A: white spray paint. Base colour 0.80 instead of the texture's 238/255 so shading survives.
mA, nt, b = mat("BlueWhite_A_white_paint")
b.inputs['Base Color'].default_value = (0.80, 0.81, 0.83, 1)
b.inputs['Metallic'].default_value = 0.0
b.inputs['Roughness'].default_value = 0.5
nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 900; nz.inputs['Detail'].default_value = 2
bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.035
nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])

# B: navy metal. PBR stand-in for the game's fake metal: base colour = shipped specular map.
mB, nt, b = mat("BlueWhite_B_navy_metal")
img = bpy.data.images.load(os.path.join(TEX, "preview_b_spc.png"), check_existing=True); img.reload()
tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = img
tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
mp.inputs['Scale'].default_value = (4, 4, 4)
nt.links.new(tc.outputs['UV'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], tx.inputs['Vector'])
nt.links.new(tx.outputs['Color'], b.inputs['Base Color'])
b.inputs['Metallic'].default_value = 1.0
b.inputs['Roughness'].default_value = 0.26

mX, nt, b = mat("BlueWhite_other_black")
b.inputs['Base Color'].default_value = (0.006, 0.006, 0.007, 1); b.inputs['Roughness'].default_value = 0.55

for o in meshes:
    for ms in o.material_slots:
        n = ms.material.name.split('/')[-1].split('.')[0] if ms.material else ''
        ms.material = mA if n in A_SLOTS else mB if n in B_SLOTS else mX

# bounds from the EVALUATED (skinned) meshes; raw vertices miss the posed stock.
# bpy collections do not support slice steps -> index with range().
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


# watts for a ~0.9 m gun in metres; the first try (60/18/55/35) blew the white out completely
area("BW_Key", side * L * 1.3 + up * L * 1.3 + long_axis * L * 0.5, 11, L * 0.9)
area("BW_Fill", side * L * 1.2 - up * L * 0.1 - long_axis * L * 1.0, 3, L * 1.4, (0.85, 0.9, 1.0))
area("BW_Rim", -side * L * 1.2 + up * L * 1.0 - long_axis * L * 0.3, 12, L * 0.6, (0.8, 0.88, 1.0))
area("BW_TopStrip", up * L * 1.6 + side * L * 0.3, 5, L * 1.8)

bpy.ops.mesh.primitive_plane_add(size=L * 12, location=ctr - up * (size.dot(up) / 2 + 0.02))
fl = bpy.context.active_object; fl.name = "BW_Floor"
fm = bpy.data.materials.get("BlueWhite_backdrop") or bpy.data.materials.new("BlueWhite_backdrop")
fm.use_nodes = True
fb = next(n for n in fm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
fb.inputs['Base Color'].default_value = (0.035, 0.038, 0.045, 1); fb.inputs['Roughness'].default_value = 0.6
fl.data.materials.clear(); fl.data.materials.append(fm)

# world: vertical gradient so the metal has something to reflect
w = bpy.data.worlds.get("BlueWhite_World") or bpy.data.worlds.new("BlueWhite_World")
sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
out = nt.nodes.new('ShaderNodeOutputWorld'); bg = nt.nodes.new('ShaderNodeBackground')
tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
mr = nt.nodes.new('ShaderNodeMapRange'); ramp = nt.nodes.new('ShaderNodeValToRGB')
mr.inputs['From Min'].default_value = -1; mr.inputs['From Max'].default_value = 1
nt.links.new(tc.outputs['Generated'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
nt.links.new(mr.outputs['Result'], ramp.inputs['Fac'])
ramp.color_ramp.elements[0].color = (0.01, 0.01, 0.014, 1); ramp.color_ramp.elements[1].color = (0.9, 0.93, 1.0, 1)
e = ramp.color_ramp.elements.new(0.52); e.color = (0.08, 0.09, 0.11, 1)
nt.links.new(ramp.outputs['Color'], bg.inputs[0]); bg.inputs[1].default_value = 0.45
nt.links.new(bg.outputs[0], out.inputs['Surface'])

sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
cd = bpy.data.cameras.new("BW_Cam"); cd.lens = 70
cam = link(bpy.data.objects.new("BW_Cam", cd)); sc.camera = cam


def fit(direction, margin=1.15):
    """frame by projection, not by AABB; returns worst NDC (must be <= 1)"""
    d = direction.normalized(); Z = d; Y = (up - Z * up.dot(Z)).normalized(); X = Y.cross(Z).normalized()
    th = 18.0 / cd.lens; tv = th * 1080 / 1920; look = ctr.copy(); dist = L * 2.5; k = 9.9
    for _ in range(40):
        C = look + d * dist; nx = []; ny = []
        for P in pts:
            V = P - C; dep = -V.dot(Z); nx.append(V.dot(X) / (dep * th)); ny.append(V.dot(Y) / (dep * tv))
        k = max(max(map(abs, nx)), max(map(abs, ny))); dist *= (k * margin) ** 0.85
        look += X * ((min(nx) + max(nx)) / 2 * dist * th) + Y * ((min(ny) + max(ny)) / 2 * dist * tv)
    loc = look + d * dist
    cam.matrix_world = Matrix(((X.x, Y.x, Z.x, loc.x), (X.y, Y.y, Z.y, loc.y), (X.z, Y.z, Z.z, loc.z), (0, 0, 0, 1)))
    return k


print("worst_ndc", round(fit(side * 1.0 + up * 0.36 + long_axis * 0.55), 3))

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
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
for win in bpy.context.window_manager.windows:      # show it live: rendered viewport through the camera
    for a in win.screen.areas:
        if a.type == 'VIEW_3D':
            a.spaces.active.shading.type = 'RENDERED'
            a.spaces.active.region_3d.view_perspective = 'CAMERA'
print("rendered", sc.render.engine)
