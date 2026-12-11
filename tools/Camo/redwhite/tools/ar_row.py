# All assault rifles wearing the red-white camo, in one clean scene, muzzle facing +X, in a row.
# Each gun is painted from its own built camo_<gun>.json (slot 13): a base material is white when its
# camo material is ..._redwhite*, red when it is ..._redwhite_alt* -- that works no matter which camo
# layer the override sits in. ASCII only.
# Usage: blender.exe -b --factory-startup --python ar_row.py -- <out_dir>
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
BLEND = os.path.join(_CAMO, "redwhite", "redwhite_ars.blend")
TEX = os.path.join(_CAMO, "redwhite", "textures")
CAMO = os.path.join(_CAMO, "redwhite", "build", "raw", "camo")
MDIR = os.path.join(_CAMO, "shared", "gun_models", "dump_xmodel", "model_export")
SLOT = 13
DROP_MAT = "mtl_t6_attach_bullet"

# label shown under the gun, xmodel stem, camo asset
GUNS = [
    ("MTAR",     "x95l"),
    ("TYPE 25",  "type95"),
    ("SWAT-556", "sig556"),
    ("FAL OSW",  "sa58"),
    ("M27",      "hk416"),
    ("SCAR-H",   "scarh"),
    ("SMR",      "saritch"),
    ("M8A1",     "xm8"),
    ("AN-94",    "an94"),
]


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
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    b = nt.nodes.new('ShaderNodeBsdfPrincipled')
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


mWhite = pbr("RW_A_white_paint", (236, 237, 240), 0.0, 0.5)
mRed = pbr("RW_B_baked_red", None, 1.0, 0.22, tex=os.path.join(TEX, "preview_b_spc.png"))
mStock = pbr("RW_stock", (26, 27, 30), 0.0, 0.6)
mText = pbr("RW_label", (235, 235, 240), 0.0, 0.7)

# ---- clean slate: one scene, nothing else ----
for s in list(bpy.data.scenes):
    if len(bpy.data.scenes) > 1:
        bpy.data.scenes.remove(s)
sc = bpy.data.scenes[0]
sc.name = "RedWhite_AR"
try:
    bpy.context.window.scene = sc
except Exception:
    pass
for o in list(sc.collection.all_objects):
    bpy.data.objects.remove(o, do_unlink=True)
sc.render.engine = 'BLENDER_EEVEE'
sc.render.resolution_x, sc.render.resolution_y = 2560, 1000
sc.render.resolution_percentage = 100
sc.render.film_transparent = False
try:
    sc.eevee.taa_render_samples = 64
    sc.eevee.use_raytracing = True
except Exception:
    pass
try:
    sc.view_settings.view_transform = 'Standard'
except Exception:
    pass


def partition(gun):
    doc = json.load(open(os.path.join(CAMO, "camo_%s.json" % gun), encoding="utf-8"))
    e = doc["camoMaterials"][SLOT - 1]
    out = {}
    for layer in e["materials"]:
        for ov in layer["materialOverrides"]:
            cm = ov["camoMaterial"]
            out[ov["baseMaterial"]] = "B" if "_redwhite_alt" in cm else "A"
    return out


def gun_points(meshes):
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in meshes:
        oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = oe.matrix_world
        for i in range(0, len(me.vertices), 3):
            pts.append(mw @ me.vertices[i].co)
        oe.to_mesh_clear()
    return pts


placed = []
cursor = 0.0
for label, stem in GUNS:
    glb = os.path.join(MDIR, "t6_wpn_ar_%s_view_lod0.glb" % stem)
    if not os.path.isfile(glb):
        print("MISSING", glb)
        continue
    part = partition(stem)
    before = {o.name for o in bpy.data.objects}
    bpy.ops.import_scene.gltf(filepath=glb)
    names = {o.name for o in bpy.data.objects} - before
    roots = [bpy.data.objects[n] for n in sorted(names) if bpy.data.objects[n].parent is None]
    for r in roots:
        r.scale = [s * 0.0254 for s in r.scale]
    bpy.context.view_layer.update()
    drop = {n for n in names if any(ms.material and DROP_MAT in ms.material.name
                                    for ms in bpy.data.objects[n].material_slots)}
    # also drop parts that float away from the main body (the spare magazine each viewmodel ships
    # with): keep only objects whose X range overlaps the biggest object's X range (+/- 8%).
    meshes0 = [bpy.data.objects[n] for n in sorted(names) if bpy.data.objects[n].type == 'MESH']
    if len(meshes0) > 1:
        # split into X clusters (gap > 3% of the whole span) and keep the biggest one: the spare
        # magazine that every viewmodel ships with sits to the side as its own cluster.
        spans = []
        for o in meshes0:
            xs = [(o.matrix_world @ Vector(c) ).x for c in o.bound_box]
            spans.append((min(xs), max(xs), o))
        spans.sort(key=lambda t: t[0])
        total = max(t[1] for t in spans) - min(t[0] for t in spans)
        gap = max(total * 0.03, 1e-4)
        clusters = [[spans[0]]]
        for prev, cur in zip(spans, spans[1:]):
            if cur[0] - max(c[1] for c in clusters[-1]) > gap:
                clusters.append([cur])
            else:
                clusters[-1].append(cur)
        best = max(clusters, key=lambda c: sum(len(t[2].data.vertices) for t in c))
        for c in clusters:
            if c is best:
                continue
            for _, _, o in c:
                drop.add(o.name)
    for n in sorted(drop):
        if n in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[n], do_unlink=True)
    names = {n for n in names if n in bpy.data.objects}
    meshes = [bpy.data.objects[n] for n in sorted(names) if bpy.data.objects[n].type == 'MESH']
    for o in meshes:
        for i in range(len(o.material_slots)):
            ms = o.material_slots[i]
            if not ms.material:
                continue
            key = ms.material.name if ms.material.name.startswith("mc/") else \
                "mc/" + ms.material.name.split('/')[-1].split('.')[0]
            ms.material = mWhite if part.get(key) == "A" else mRed if part.get(key) == "B" else mStock
    bpy.context.view_layer.update()
    pts = gun_points(meshes)
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    # muzzle end = the end whose cross-section (Y/Z extent) is smaller
    x0, x1 = lo.x, hi.x
    span = max(x1 - x0, 1e-6)
    def girth(pick_hi):
        sel = [p for p in pts if (p.x > x1 - span * 0.08) if pick_hi] or \
              [p for p in pts if (p.x < x0 + span * 0.08) and not pick_hi]
        if not sel:
            return 1e9
        return max(max(p.y for p in sel) - min(p.y for p in sel),
                   max(p.z for p in sel) - min(p.z for p in sel))
    muzzle_at_hi = girth(True) < girth(False)
    print("GUN %-9s muzzle=%s  hi_girth=%.3f lo_girth=%.3f" %
          (label, "+X" if muzzle_at_hi else "-X", girth(True), girth(False)))
    roots = [bpy.data.objects[n] for n in sorted(names) if bpy.data.objects[n].parent is None]
    if not muzzle_at_hi:
        for r in roots:
            r.rotation_euler = (0.0, 0.0, math.pi)          # flip so the muzzle points +X
        bpy.context.view_layer.update()
        pts = gun_points(meshes)
        lo = Vector([min(p[i] for p in pts) for i in range(3)])
        hi = Vector([max(p[i] for p in pts) for i in range(3)])
    length = hi.x - lo.x
    delta = Vector((cursor - lo.x, 0.0, -(lo.z + hi.z) / 2))
    roots = [bpy.data.objects[n] for n in sorted(names) if bpy.data.objects[n].parent is None]
    for r in roots:
        r.location = r.location + delta
    bpy.context.view_layer.update()
    placed.append((label, length, pts[0].copy(), cursor))
    cursor += length + 0.16
    print("PLACED %-9s len=%.3f" % (label, length))

# ---- labels under each gun ----
for label, length, _, x in placed:
    cu = bpy.data.curves.new("lbl_" + label, 'FONT')
    cu.body = label
    cu.size = 0.075
    cu.align_x = 'CENTER'
    ob = bpy.data.objects.new("lbl_" + label, cu)
    ob.data.materials.append(mText)
    ob.location = (x + length / 2, -0.12, -0.205)
    ob.rotation_euler = (math.radians(90), 0, 0)
    sc.collection.objects.link(ob)

allpts = []
for n in {o.name for o in bpy.data.objects}:
    o = bpy.data.objects[n]
    if o.type == 'MESH' and not o.name.startswith("RW_"):
        allpts += gun_points([o])
lo = Vector([min(p[i] for p in allpts) for i in range(3)])
hi = Vector([max(p[i] for p in allpts) for i in range(3)])
size = hi - lo
L = max(size)
ctr = (lo + hi) * 0.5
up = Vector((0, 0, 1))
side = Vector((0, -1, 0))
long_axis = Vector((1, 0, 0))
print("ROW BBOX", tuple(round(v, 2) for v in lo), tuple(round(v, 2) for v in hi))


def area(name, off, watts, sz, color=(1, 1, 1)):
    d = bpy.data.lights.new(name, 'AREA'); d.energy = watts; d.size = sz; d.color = color
    o = bpy.data.objects.new(name, d); o.location = ctr + off
    o.rotation_euler = (ctr - o.location).normalized().to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(o)


area("RW_Key", side * L * 0.55 + up * L * 0.55, 90, L * 0.5)
area("RW_Fill", side * L * 0.5 - up * L * 0.08 - long_axis * L * 0.25, 26, L * 0.8, (0.85, 0.9, 1.0))
area("RW_Rim", -side * L * 0.5 + up * L * 0.45, 90, L * 0.35, (0.8, 0.88, 1.0))
area("RW_Top", up * L * 0.7 + side * L * 0.1, 40, L * 1.0)
area("RW_Spec", side * L * 0.45 + up * L * 0.35 + long_axis * L * 0.08, 45, L * 0.12)

bpy.ops.mesh.primitive_plane_add(size=L * 2.2, location=ctr - up * (size.z / 2 + 0.015))
fl = bpy.context.active_object; fl.name = "RW_Floor"
fm = bpy.data.materials.get("RW_backdrop") or bpy.data.materials.new("RW_backdrop")
fm.use_nodes = True
fb = next(n for n in fm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
fb.inputs['Base Color'].default_value = (0.05, 0.052, 0.06, 1); fb.inputs['Roughness'].default_value = 0.6
fl.data.materials.clear(); fl.data.materials.append(fm)

w = bpy.data.worlds.new("RW_World")
sc.world = w; w.use_nodes = True
nt = w.node_tree; nt.nodes.clear()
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

cd = bpy.data.cameras.new("RW_Cam"); cd.lens = 85
cam = bpy.data.objects.new("RW_Cam", cd)
sc.collection.objects.link(cam); sc.camera = cam


def fit(cloud, direction, margin=1.05, look=None):
    lk0 = look if look is not None else ctr
    d = direction.normalized(); Z = d
    Y = (up - Z * up.dot(Z)).normalized(); X = Y.cross(Z).normalized()
    th = 18.0 / cd.lens; tv = th * sc.render.resolution_y / sc.render.resolution_x
    lk = lk0.copy(); dist = L * 1.6; k = 9.9
    for _ in range(60):
        C = lk + d * dist; nx = []; ny = []
        for p in cloud:
            V = p - C; dep = -V.dot(Z)
            nx.append(V.dot(X) / (dep * th)); ny.append(V.dot(Y) / (dep * tv))
        k = max(max(map(abs, nx)), max(map(abs, ny)))
        dist *= (k * margin) ** 0.85
        lk += X * ((min(nx) + max(nx)) / 2 * dist * th) + Y * ((min(ny) + max(ny)) / 2 * dist * tv)
    loc = lk + d * dist
    cam.matrix_world = Matrix(((X.x, Y.x, Z.x, loc.x), (X.y, Y.y, Z.y, loc.y),
                               (X.z, Y.z, Z.z, loc.z), (0, 0, 0, 1)))
    return k


def shoot(name, cloud, direction, margin=1.05, look=None, lens=None, res=None):
    if lens:
        cd.lens = lens
    if res:
        sc.render.resolution_x, sc.render.resolution_y = res
    print("fit %-18s worst_ndc=%.3f" % (name, fit(cloud, direction, margin, look)))
    bpy.context.view_layer.update()
    sc.render.filepath = os.path.join(OUTDIR, name)
    bpy.ops.render.render(write_still=True)


def shoot(name, cloud, direction, margin=1.03, look=None, lens=None, width=2000):
    """resolution is derived from the cloud's own aspect so the frame has no dead space."""
    lo2 = Vector([min(p[i] for p in cloud) for i in range(3)])
    hi2 = Vector([max(p[i] for p in cloud) for i in range(3)])
    ext_x = max(hi2.x - lo2.x, 1e-3)
    ext_z = max(max(hi2.z - lo2.z, hi2.y - lo2.y), 1e-3)
    aspect = ext_x / (ext_z * 1.28)
    h = int(min(max(width / aspect, 340), 1300))
    sc.render.resolution_x, sc.render.resolution_y = width, h
    if lens:
        cd.lens = lens
    print("fit %-16s %dx%d worst_ndc=%.3f" % (name, width, h, fit(cloud, direction, margin, look)))
    bpy.context.view_layer.update()
    sc.render.filepath = os.path.join(OUTDIR, name)
    bpy.ops.render.render(write_still=True)


d_all = side * 1.0 + up * 0.30 + long_axis * 0.10
shoot("ars_row.png", allpts, d_all, 1.02, lens=110, width=4600)
# three group shots, three guns each -- big enough to judge the A/B split per gun
ordered = sorted(placed, key=lambda t: t[3])
for gi in range(0, len(ordered), 3):
    grp = ordered[gi:gi + 3]
    cloud = []
    for label, length, _, x in grp:
        for n in {o.name for o in bpy.data.objects}:
            o = bpy.data.objects[n]
            if o.type == 'MESH' and not o.name.startswith("RW_"):
                xs = [(o.matrix_world @ o.data.vertices[i].co).x
                      for i in range(0, len(o.data.vertices), 7)]
                if xs and min(xs) >= x - 0.02 and max(xs) <= x + length + 0.02:
                    cloud += gun_points([o])
    shoot("ars_group%d.png" % (gi // 3 + 1), cloud,
          side * 1.0 + up * 0.20 + long_axis * 0.04, 1.02, lens=100, width=2200)

try:
    bpy.context.view_layer.objects.active = None
    for o in sc.collection.all_objects:
        o.select_set(False)
except Exception:
    pass
bpy.ops.wm.save_as_mainfile(filepath=BLEND, copy=True)
print("saved", BLEND)
