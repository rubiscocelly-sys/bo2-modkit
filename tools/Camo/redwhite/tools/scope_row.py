# Sniper row with each rifle's own scope xmodel mounted on its tag_sights bone.
# The scope is a separate viewmodel in BO2 (t6_wpn_sniper_<gun>_scope_view_lod0), which is why the
# plain row renders looked scope-less. Usage: blender -b --factory-startup --python scope_row.py -- <out>
import bpy, math, os, sys, json, re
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
OUTDIR = argv[0] if argv else os.path.join(_CAMO, "redwhite", "preview", "classes_clean")
os.makedirs(OUTDIR, exist_ok=True)
TEX = os.path.join(_CAMO, "redwhite", "textures")
CAMO = os.path.join(_CAMO, "redwhite", "build", "raw", "camo")
MDIR = os.path.join(_CAMO, "shared", "gun_models", "dump_xmodel", "model_export")
SLOT = 13
WIDTH = 2600
INCH = 0.0254
GUNS = [("DSR-50", "dsr50"), ("BALLISTA", "ballista"), ("SVU-AS", "svu"), ("XPR-50", "xpr50")]


def lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def pbr(name, rgb, metallic, rough, tex=None):
    m = bpy.data.materials.get(name)
    if m:
        bpy.data.materials.remove(m)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(b.outputs['BSDF'], out.inputs['Surface'])
    if tex:
        img = bpy.data.images.load(tex, check_existing=True)
        try:
            img.reload()
        except Exception:
            pass
        tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = img
        tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (4, 4, 4)
        nt.links.new(tc.outputs['UV'], mp.inputs['Vector'])
        nt.links.new(mp.outputs['Vector'], tx.inputs['Vector'])
        nt.links.new(tx.outputs['Color'], b.inputs['Base Color'])
    else:
        b.inputs['Base Color'].default_value = (lin(rgb[0]), lin(rgb[1]), lin(rgb[2]), 1)
    b.inputs['Metallic'].default_value = metallic
    b.inputs['Roughness'].default_value = rough
    return m


sc = bpy.data.scenes[0]
sc.render.engine = 'BLENDER_EEVEE'
try:
    sc.eevee.taa_render_samples = 64
    sc.eevee.use_raytracing = True
except Exception:
    pass
try:
    sc.view_settings.view_transform = 'Standard'
except Exception:
    pass
mWhite = pbr("SW_A_white", (236, 237, 240), 0.0, 0.5)
mRed = pbr("SW_B_red", None, 1.0, 0.22, tex=os.path.join(TEX, "preview_b_spc.png"))
mStock = pbr("SW_stock", (26, 27, 30), 0.0, 0.6)
mText = pbr("SW_label", (255, 255, 255), 0.0, 0.7)
bsdf = next(n for n in mText.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
bsdf.inputs['Emission Color'].default_value = (1, 1, 1, 1)
bsdf.inputs['Emission Strength'].default_value = 0.85


def partition(asset):
    doc = json.load(open(os.path.join(CAMO, "camo_%s.json" % asset), encoding="utf-8"))
    e = doc["camoMaterials"][SLOT - 1]
    out = {}
    for layer in e["materials"]:
        for ov in layer["materialOverrides"]:
            out[ov["baseMaterial"]] = "B" if "_redwhite_alt" in ov["camoMaterial"] else "A"
    return out


def paint(objs, part):
    for o in objs:
        if o.type != 'MESH':
            continue
        for i in range(len(o.material_slots)):
            ms = o.material_slots[i]
            if not ms.material:
                continue
            k = ms.material.name if ms.material.name.startswith("mc/") else \
                "mc/" + ms.material.name.split('/')[-1].split('.')[0]
            k = re.sub(r"\.\d{3}$", "", k)
            ms.material = mWhite if part.get(k) == "A" else mRed if part.get(k) == "B" else mStock


def cloud(objs):
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in objs:
        if o.type != 'MESH':
            continue
        oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = oe.matrix_world
        for i in range(0, len(me.vertices), 2):
            pts.append(mw @ me.vertices[i].co)
        oe.to_mesh_clear()
    return pts


for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)

placed = []
cursor = 0.0
for label, gun in GUNS:
    part = partition(gun)
    before = {o.name for o in bpy.data.objects}
    body = None
    for suffix in ("_view_lod0",):
        p = os.path.join(MDIR, "t6_wpn_sniper_%s%s.glb" % (gun, suffix))
        if os.path.isfile(p):
            bpy.ops.import_scene.gltf(filepath=p)
            body = suffix
    names = {o.name for o in bpy.data.objects} - before
    for n in sorted(names):
        o = bpy.data.objects[n]
        if o.parent is None:
            o.scale = [v * INCH for v in o.scale]
    bpy.context.view_layer.update()
    arm = next((bpy.data.objects[n] for n in sorted(names)
                if bpy.data.objects[n].type == 'ARMATURE'), None)
    body_objs = [bpy.data.objects[n] for n in sorted(names)]
    paint(body_objs, part)
    # mount the rifle's own scope on tag_sights
    if arm is not None and 'tag_sights' in arm.pose.bones:
        tag_m = arm.matrix_world @ arm.pose.bones['tag_sights'].matrix
        sp = os.path.join(MDIR, "t6_wpn_sniper_%s_scope_view_lod0.glb" % gun)
        if os.path.isfile(sp):
            before2 = {o.name for o in bpy.data.objects}
            bpy.ops.import_scene.gltf(filepath=sp)
            new2 = [bpy.data.objects[n] for n in sorted({o.name for o in bpy.data.objects} - before2)]
            empty = bpy.data.objects.new("mount_scope_" + gun, None)
            sc.collection.objects.link(empty)
            for r in [o for o in new2 if o.parent is None]:
                keep = r.matrix_world.copy()
                r.parent = empty
                r.matrix_world = keep
                r.scale = [v * INCH for v in r.scale]
            bpy.context.view_layer.update()
            empty.matrix_world = tag_m
            empty.scale = (INCH, INCH, INCH)
            bpy.context.view_layer.update()
            paint(new2, part)
            body_objs += [empty] + new2
            print("  scope mounted", gun)
        else:
            print("  no scope model", sp)
    bpy.context.view_layer.update()
    pts = cloud([o for o in body_objs])
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    length = hi.x - lo.x
    delta = Vector((cursor - lo.x, 0.0, -(lo.z + hi.z) / 2))
    for o in body_objs:
        if o.parent is None:
            o.location = o.location + delta
    bpy.context.view_layer.update()
    placed.append((label, length, cursor, (hi.z - lo.z) / 2))
    print("  %-9s len=%.3f" % (label, length))
    cursor += length + 0.20

for label, length, x, hz in placed:
    cu = bpy.data.curves.new("lbl_" + label, 'FONT')
    cu.body = label
    cu.size = 0.085
    cu.align_x = 'CENTER'
    ob = bpy.data.objects.new("lbl_" + label, cu)
    ob.data.materials.append(mText)
    ob.location = (x + length / 2, -0.06, hz + 0.075)
    ob.rotation_euler = (math.radians(90), 0, 0)
    sc.collection.objects.link(ob)

meshes_all = [o for o in sc.objects if o.type == 'MESH' and not o.name.startswith("lbl_")]
allpts = cloud(meshes_all)
bpy.context.view_layer.update()
for o in sc.objects:
    if o.name.startswith("lbl_"):
        allpts += [o.matrix_world @ Vector(c) for c in o.bound_box]
lo = Vector([min(p[i] for p in allpts) for i in range(3)])
hi = Vector([max(p[i] for p in allpts) for i in range(3)])
size = hi - lo
L = max(size)
ctr = (lo + hi) * 0.5
up = Vector((0, 0, 1))
side = Vector((0, -1, 0))
long_axis = Vector((1, 0, 0))


def area(nm, off, watts, sz, color=(1, 1, 1)):
    d = bpy.data.lights.new(nm, 'AREA'); d.energy = watts; d.size = sz; d.color = color
    o = bpy.data.objects.new(nm, d); o.location = ctr + off
    o.rotation_euler = (ctr - o.location).normalized().to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(o)


area("K", side * L * 0.55 + up * L * 0.6, 80, L * 0.5)
area("F", side * L * 0.5 - up * L * 0.05 - long_axis * L * 0.2, 26, L * 0.8, (0.85, 0.9, 1.0))
area("R", -side * L * 0.5 + up * L * 0.5, 80, L * 0.35, (0.8, 0.88, 1.0))
area("T", up * L * 0.75, 40, L * 1.0)
area("S", side * L * 0.45 + up * L * 0.4, 40, L * 0.12)

bpy.ops.mesh.primitive_plane_add(size=L * 2.4, location=ctr - up * (size.z / 2 + 0.015))
fl = bpy.context.active_object; fl.name = "Floor"
fm = bpy.data.materials.new("backdrop"); fm.use_nodes = True
fb = next(n for n in fm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
fb.inputs['Base Color'].default_value = (0.05, 0.052, 0.06, 1); fb.inputs['Roughness'].default_value = 0.6
fl.data.materials.clear(); fl.data.materials.append(fm)

w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
nt = w.node_tree; nt.nodes.clear()
wo = nt.nodes.new('ShaderNodeOutputWorld'); bg = nt.nodes.new('ShaderNodeBackground')
tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
mr = nt.nodes.new('ShaderNodeMapRange'); ramp = nt.nodes.new('ShaderNodeValToRGB')
mr.inputs['From Min'].default_value = -1; mr.inputs['From Max'].default_value = 1
nt.links.new(tc.outputs['Generated'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
nt.links.new(mr.outputs['Result'], ramp.inputs['Fac'])
ramp.color_ramp.elements[0].color = (0.03, 0.03, 0.038, 1)
ramp.color_ramp.elements[1].color = (0.9, 0.93, 1.0, 1)
e = ramp.color_ramp.elements.new(0.55); e.color = (0.15, 0.16, 0.19, 1)
nt.links.new(ramp.outputs['Color'], bg.inputs[0]); bg.inputs[1].default_value = 0.8
nt.links.new(bg.outputs[0], wo.inputs['Surface'])

aspect = (hi.x - lo.x) / (max(size.z, 1e-3) * 1.9)
h = int(min(max(WIDTH / aspect, 420), 1500))
sc.render.resolution_x, sc.render.resolution_y = WIDTH, h
cd = bpy.data.cameras.new("C"); cd.lens = 100
cam = bpy.data.objects.new("C", cd); sc.collection.objects.link(cam); sc.camera = cam
d = (side * 1.0 + up * 0.26).normalized()
Z = d; Y = (up - Z * up.dot(Z)).normalized(); X = Y.cross(Z).normalized()
th = 18.0 / cd.lens; tv = th * h / WIDTH
lk = ctr.copy(); dist = L * 1.4; k = 9.9
for _ in range(60):
    C = lk + d * dist; nx = []; ny = []
    for p in allpts:
        V = p - C; dep = -V.dot(Z)
        nx.append(V.dot(X) / (dep * th)); ny.append(V.dot(Y) / (dep * tv))
    k = max(max(map(abs, nx)), max(map(abs, ny)))
    dist *= (k * 1.02) ** 0.85
    lk += X * ((min(nx) + max(nx)) / 2 * dist * th) + Y * ((min(ny) + max(ny)) / 2 * dist * tv)
loc = lk + d * dist
cam.matrix_world = Matrix(((X.x, Y.x, Z.x, loc.x), (X.y, Y.y, Z.y, loc.y),
                           (X.z, Y.z, Z.z, loc.z), (0, 0, 0, 1)))
out_png = os.path.join(OUTDIR, "class_sniper.png")
if os.path.isfile(out_png):
    os.remove(out_png)
sc.render.filepath = out_png
bpy.ops.render.render(write_still=True)
print("done", WIDTH, h, round(k, 3))
