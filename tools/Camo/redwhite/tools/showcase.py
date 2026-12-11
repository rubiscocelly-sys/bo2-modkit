# Showcase scene for the red-white camo: M27 (hk416), FN57 and Ballista (+ its scope) in one row,
# each painted with its own built A/B partition (slot 13 of build\raw\camo\camo_<gun>.json).
# Creates a separate scene "RedWhite_Camo" and leaves every other scene alone. ASCII only.
# Usage: blender.exe -b --factory-startup --python showcase.py -- <out_dir>   (or run in the GUI)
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
_CAMO = paths.CAMO

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUTDIR = argv[0] if argv else os.path.join(_CAMO, "redwhite", "preview")
BLEND = os.path.join(_CAMO, "redwhite", "redwhite_guns.blend")
TEX = os.path.join(_CAMO, "redwhite", "textures")
CAMO = os.path.join(_CAMO, "redwhite", "build", "raw", "camo")
MDIR = os.path.join(_CAMO, "shared", "gun_models", "dump_xmodel", "model_export")
ANIM = os.path.join(paths.TOOLS, "AnimForge", "stock", "model_export")
SLOT = 13
RES = (1920, 1080)

ITEMS = [
    ("M27",     os.path.join(ANIM, "t6_wpn_ar_hk416_view_lod0.glb"),         "hk416",     0.0),
    ("FN57",    os.path.join(MDIR, "t6_wpn_pistol_fiveseven_view_lod0.glb"),  "fiveseven", 0.28),
    ("BALLISTA", os.path.join(MDIR, "t6_wpn_sniper_ballista_view_lod0.glb"), "ballista",  0.34),
    ("SCOPE",   os.path.join(MDIR, "t6_wpn_sniper_ballista_scope_view_lod0.glb"), "ballista", 0.0),
]
DROP_MAT = "mtl_t6_attach_bullet"      # the detached spare magazine shipped with the pistol


def lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def pbr(name, rgb, metallic, rough, tex=None):
    m = bpy.data.materials.get(name)
    if m:
        bpy.data.materials.remove(m)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()                                   # never look nodes up by (localized) name
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(b.outputs['BSDF'], out.inputs['Surface'])
    if tex:
        img = bpy.data.images.load(tex, check_existing=True)
        try:
            img.reload()
        except Exception:
            pass
        tx = nt.nodes.new('ShaderNodeTexImage')
        tx.image = img
        tc = nt.nodes.new('ShaderNodeTexCoord')
        mp = nt.nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (4, 4, 4)
        nt.links.new(tc.outputs['UV'], mp.inputs['Vector'])
        nt.links.new(mp.outputs['Vector'], tx.inputs['Vector'])
        nt.links.new(tx.outputs['Color'], b.inputs['Base Color'])
    else:
        b.inputs['Base Color'].default_value = (lin(rgb[0]), lin(rgb[1]), lin(rgb[2]), 1)
    b.inputs['Metallic'].default_value = metallic
    b.inputs['Roughness'].default_value = rough
    return m


mWhite = pbr("RW_A_white_paint", (236, 237, 240), 0.0, 0.5)
mRed = pbr("RW_B_baked_red", None, 1.0, 0.22, tex=os.path.join(TEX, "preview_b_spc.png"))
mStock = pbr("RW_stock", (24, 25, 28), 0.0, 0.6)

sc = bpy.data.scenes.get("RedWhite_Camo") or bpy.data.scenes.new("RedWhite_Camo")
try:
    bpy.context.window.scene = sc
except Exception:
    pass
try:
    bpy.context.view_layer.objects.active = None
except Exception:
    pass
for o in list(sc.collection.all_objects):
    bpy.data.objects.remove(o, do_unlink=True)


def partition(gun):
    doc = json.load(open(os.path.join(CAMO, "camo_%s.json" % gun), encoding="utf-8"))
    e = doc["camoMaterials"][SLOT - 1]
    A = {o["baseMaterial"] for o in e["materials"][0]["materialOverrides"]}
    B = {o["baseMaterial"] for o in e["materials"][1]["materialOverrides"]} if len(e["materials"]) > 1 else set()
    return A, B


placed = []                                   # (label, [objects], cloud points)
cursor = 0.0
before_all = set(bpy.data.objects)
for label, glb, gun, gap in ITEMS:
    A, B = partition(gun)
    before_names = {o.name for o in bpy.data.objects}
    bpy.ops.import_scene.gltf(filepath=glb)
    new_names = {o.name for o in bpy.data.objects} - before_names
    roots = [bpy.data.objects[n] for n in sorted(new_names) if bpy.data.objects[n].parent is None]
    for r in roots:
        r.scale = [s * 0.0254 for s in r.scale]        # xmodels come out in inches
    bpy.context.view_layer.update()
    # drop the detached spare magazine (it is modelled next to the gun)
    drop = {n for n in new_names
            if any(ms.material and DROP_MAT in ms.material.name
                   for ms in bpy.data.objects[n].material_slots)}
    for n in sorted(drop):
        bpy.data.objects.remove(bpy.data.objects[n], do_unlink=True)
    new_names = {n for n in new_names if n in bpy.data.objects}
    meshes = [bpy.data.objects[n] for n in sorted(new_names) if bpy.data.objects[n].type == 'MESH']
    for o in meshes:
        for i in range(len(o.material_slots)):
            ms = o.material_slots[i]
            if not ms.material:
                continue
            key = ms.material.name if ms.material.name.startswith("mc/") else \
                "mc/" + ms.material.name.split('/')[-1].split('.')[0]
            ms.material = mWhite if key in A else mRed if key in B else mStock
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in meshes:
        oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = oe.matrix_world
        for i in range(0, len(me.vertices), 3):
            pts.append(mw @ me.vertices[i].co)
        oe.to_mesh_clear()
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    length = max(hi - lo)
    delta = Vector((cursor + length / 2 - (lo.x + hi.x) / 2, 0.0, -(lo.z + hi.z) / 2))
    roots = [bpy.data.objects[n] for n in sorted(new_names) if bpy.data.objects[n].parent is None]
    for o in roots:
        o.location = o.location + delta
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in meshes:
        oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = oe.matrix_world
        for i in range(0, len(me.vertices), 3):
            pts.append(mw @ me.vertices[i].co)
        oe.to_mesh_clear()
    placed.append((label, meshes, pts))
    print("PLACED %-9s x=%.3f len=%.3f A=%d B=%d" % (label, cursor, length, len(A), len(B)))
    cursor += length + gap

allpts = [p for _, _, cloud in placed for p in cloud]
lo = Vector([min(p[i] for p in allpts) for i in range(3)])
hi = Vector([max(p[i] for p in allpts) for i in range(3)])
size = hi - lo
L = max(size)
ctr = (lo + hi) * 0.5
up = Vector((0, 0, 1))
long_axis = Vector((1, 0, 0))
side = Vector((0, -1, 0))
print("SCENE BBOX", tuple(round(v, 3) for v in lo), tuple(round(v, 3) for v in hi))

col = sc.collection


def link(o):
    col.objects.link(o)
    return o


def area(name, off, watts, sz, color=(1, 1, 1)):
    d = bpy.data.lights.new(name, 'AREA'); d.energy = watts; d.size = sz; d.color = color
    o = link(bpy.data.objects.new(name, d)); o.location = ctr + off
    o.rotation_euler = (ctr - o.location).normalized().to_track_quat('-Z', 'Y').to_euler()


area("RW_Key", side * L * 1.1 + up * L * 1.1 + long_axis * L * 0.35, 26, L * 0.8)
area("RW_Fill", side * L * 1.0 - up * L * 0.15 - long_axis * L * 0.8, 7, L * 1.2, (0.85, 0.9, 1.0))
area("RW_Rim", -side * L * 1.0 + up * L * 0.9 - long_axis * L * 0.25, 26, L * 0.55, (0.8, 0.88, 1.0))
area("RW_Top", up * L * 1.3 + side * L * 0.2, 12, L * 1.6)
area("RW_Spec1", side * L * 0.9 + up * L * 0.7 + long_axis * L * 0.1, 16, L * 0.22)
area("RW_Spec2", side * L * 1.1 + up * L * 0.4 - long_axis * L * 0.35, 11, L * 0.18)

bpy.ops.mesh.primitive_plane_add(size=L * 6, location=ctr - up * (size.z / 2 + 0.02))
fl = bpy.context.active_object; fl.name = "RW_Floor"
fm = bpy.data.materials.get("RW_backdrop") or bpy.data.materials.new("RW_backdrop")
fm.use_nodes = True
fb = next(n for n in fm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
fb.inputs['Base Color'].default_value = (0.055, 0.058, 0.066, 1); fb.inputs['Roughness'].default_value = 0.55
fl.data.materials.clear(); fl.data.materials.append(fm)

w = bpy.data.worlds.get("RW_World") or bpy.data.worlds.new("RW_World")
sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
out = nt.nodes.new('ShaderNodeOutputWorld'); bg = nt.nodes.new('ShaderNodeBackground')
tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
mr = nt.nodes.new('ShaderNodeMapRange'); ramp = nt.nodes.new('ShaderNodeValToRGB')
mr.inputs['From Min'].default_value = -1; mr.inputs['From Max'].default_value = 1
nt.links.new(tc.outputs['Generated'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
nt.links.new(mr.outputs['Result'], ramp.inputs['Fac'])
ramp.color_ramp.elements[0].color = (0.03, 0.03, 0.038, 1)
ramp.color_ramp.elements[1].color = (0.9, 0.93, 1.0, 1)
e = ramp.color_ramp.elements.new(0.55); e.color = (0.15, 0.16, 0.19, 1)
nt.links.new(ramp.outputs['Color'], bg.inputs[0]); bg.inputs[1].default_value = 0.8
nt.links.new(bg.outputs[0], out.inputs['Surface'])

sc.render.resolution_x, sc.render.resolution_y = RES
sc.render.resolution_percentage = 100
cd = bpy.data.cameras.new("RW_Cam"); cd.lens = 80
cam = link(bpy.data.objects.new("RW_Cam", cd)); sc.camera = cam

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


def fit(cloud, direction, margin=1.10, look=None):
    P = cloud
    lk0 = look if look is not None else sum(P, Vector()) / len(P)
    d = direction.normalized(); Z = d
    Y = (up - Z * up.dot(Z)).normalized(); X = Y.cross(Z).normalized()
    th = 18.0 / cd.lens; tv = th * RES[1] / RES[0]
    lk = lk0.copy(); dist = L * 2.0; k = 9.9
    for _ in range(50):
        C = lk + d * dist; nx = []; ny = []
        for p in P:
            V = p - C; dep = -V.dot(Z)
            nx.append(V.dot(X) / (dep * th)); ny.append(V.dot(Y) / (dep * tv))
        k = max(max(map(abs, nx)), max(map(abs, ny)))
        dist *= (k * margin) ** 0.85
        lk += X * ((min(nx) + max(nx)) / 2 * dist * th) + Y * ((min(ny) + max(ny)) / 2 * dist * tv)
    loc = lk + d * dist
    cam.matrix_world = Matrix(((X.x, Y.x, Z.x, loc.x), (X.y, Y.y, Z.y, loc.y),
                               (X.z, Y.z, Z.z, loc.z), (0, 0, 0, 1)))
    return k


def shoot(name, cloud, direction, margin=1.10, look=None, lens=None):
    if lens:
        cd.lens = lens
    print("fit %-22s %s worst_ndc=%.3f" % (name, "", fit(cloud, direction, margin, look)))
    bpy.context.view_layer.update()
    sc.render.filepath = os.path.join(OUTDIR, name)
    bpy.ops.render.render(write_still=True)


by = {label: cloud for label, _, cloud in placed}
shoot("guns_all.png", allpts, side * 1.0 + up * 0.42 + long_axis * 0.30, 1.06)
shoot("guns_m27.png", by["M27"], side * 1.0 + up * 0.34 + long_axis * 0.5, 1.10)
shoot("guns_fn57.png", by["FN57"], side * 1.0 + up * 0.30 + long_axis * 0.45, 1.10)
shoot("guns_ballista.png", by["BALLISTA"] + by["SCOPE"],
      side * 1.0 + up * 0.30 + long_axis * 0.45, 1.10)

for win in bpy.context.window_manager.windows:
    for a in win.screen.areas:
        if a.type == 'VIEW_3D':
            a.spaces.active.shading.type = 'RENDERED'
            a.spaces.active.region_3d.view_perspective = 'CAMERA'
            try:
                with bpy.context.temp_override(window=win, area=a, region=a.regions[0]):
                    bpy.ops.view3d.view_camera()
            except Exception as ex:
                print("view_camera", ex)
try:
    bpy.context.view_layer.objects.active = None
    for o in sc.collection.all_objects:
        o.select_set(False)
except Exception as ex:
    print("deselect", ex)
bpy.ops.wm.save_as_mainfile(filepath=BLEND, copy=True)
print("rendered", sc.render.engine, "scene", sc.name)
