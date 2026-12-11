# One render per weapon class for the black-gold camo (A = marble, B = dark gold, grey = not covered). Fully headless: builds the scene, lays every
# gun of the class muzzle-+X in a row with its label floating ABOVE the gun (never in the floor),
# paints each from its own built camo_<asset>.json (slot 13) and renders.
# A base material is white when its camo material is ..._redwhite*, red when ..._redwhite_alt*.
# Usage: blender.exe -b --factory-startup --python class_row.py -- <out_dir>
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
OUTDIR = argv[0] if argv else os.path.join(_CAMO, "whitegold", "preview", "classes")
os.makedirs(OUTDIR, exist_ok=True)
TEX = os.path.join(_CAMO, "whitegold", "textures")
CAMO = os.path.join(_CAMO, "whitegold", "build", "raw", "camo")
MDIR = os.path.join(_CAMO, "shared", "gun_models", "dump_xmodel", "model_export")
SLOT = 9
DROP_MAT = "mtl_t6_attach_bullet"
# Attachment mounting is WIP and OFF by default: mounting by bone tag worked, but filtering the
# "spare magazine" mesh also removed magazines/stocks on some guns, and the sniper scopes are a
# separate xmodel that was never imported. Clean renders (no attachments, nothing dropped) are the
# accepted deliverable.
WITH_ATTACH = False
DROP_EXTRAS = False
WIDTH = 2600

# class key -> (title for log, [(label, camo asset, xmodel stem)])
CLASSES = {
    "ar": ("ASSAULT RIFLE", [
        ("MTAR", "x95l", "t6_wpn_ar_x95l"),
        ("TYPE 25", "type95", "t6_wpn_ar_type95"),
        ("SWAT-556", "sig556", "t6_wpn_ar_sig556"),
        ("FAL OSW", "sa58", "t6_wpn_ar_sa58"),
        ("M27", "hk416", "t6_wpn_ar_hk416"),
        ("SCAR-H", "scarh", "t6_wpn_ar_scarh"),
        ("SMR", "saritch", "t6_wpn_ar_saritch"),
        ("M8A1", "xm8", "t6_wpn_ar_xm8"),
        ("AN-94", "an94", "t6_wpn_ar_an94"),
    ]),
    "smg": ("SMG", [
        ("MP7", "mp7", "t6_wpn_smg_mp7"),
        ("MSMC", "msmc", "t6_wpn_smg_msmc"),
        ("PDW-57", "pdw57", "t6_wpn_smg_pdw57"),
        ("VECTOR K10", "vector", "t6_wpn_smg_vector"),
        ("CHICOM CQB", "chicom", "t6_wpn_smg_chicom"),
        ("SKORPION EVO", "scorpionevo", "t6_wpn_smg_scorpion"),
    ]),
    "lmg": ("LMG", [
        ("QBB LSW", "qbb", "t6_wpn_lmg_type95"),
        ("HAMR", "hamr", "t6_wpn_lmg_hamr"),
        ("LSAT", "lsat", "t6_wpn_lmg_lsat"),
        ("MK48", "mk48", "t6_wpn_lmg_mk48"),
    ]),
    "shotgun": ("SHOTGUN", [
        ("R870 MCS", "870mcs", "t6_wpn_shotty_870mcs"),
        ("S12", "saiga", "t6_wpn_shotty_saiga"),
        ("KSG", "ksg", "t6_wpn_shotty_ksg"),
        ("M1216", "srm1216", "t6_wpn_shotty_srm1216"),
    ]),
    "pistol": ("PISTOL", [
        ("FIVE-SEVEN", "fiveseven", "t6_wpn_pistol_fiveseven"),
        ("TAC-45", "fnp45", "t6_wpn_pistol_fnp45"),
        ("B23R", "b23r", "t6_wpn_pistol_b2023r"),
        ("KAP-40", "kard", "t6_wpn_pistol_kard"),
        ("EXECUTIONER", "judge", "t6_wpn_pistol_judge"),
    ]),
    "sniper": ("SNIPER", [
        ("DSR-50", "dsr50", "t6_wpn_sniper_dsr50"),
        ("BALLISTA", "ballista", "t6_wpn_sniper_ballista"),
        ("SVU-AS", "svu", "t6_wpn_sniper_svu"),
        ("XPR-50", "xpr50", "t6_wpn_sniper_xpr50"),
    ]),
    "rocket": ("LAUNCHER", [
        ("SMAW", "smaw", "t6_wpn_launch_smaw"),
        ("FHJ-18 AA", "fhj18", "t6_wpn_launch_fhj18"),
        ("RPG", "usrpg", "t6_wpn_launch_usrpg"),
    ]),
    "shield": ("SHIELD", [
        ("ASSAULT SHIELD", "riot_shield", "t6_wpn_shield"),
    ]),
    "sp": ("SPECIAL", [
        ("CROSSBOW", "crossbow", "t6_wpn_crossbow"),
        ("BALLISTIC KNIFE", "ballistic_knife", "t6_wpn_ballistic_knife"),
        ("COMBAT KNIFE", "knife", "t6_wpn_knife_base"),
    ]),
}
ORDER = ["ar", "smg", "lmg", "shotgun", "pistol", "sniper", "rocket", "shield", "sp"]

# per-class tweaks: the shield is a flat plate (needs to face the camera and a dimmer key light)
CLASS_CFG = {
    "shield": {"rot_z": 90.0, "light": 3.0},
}

# attachments per class: (xmodel stem, tag preference list, per-gun stem template or None)
# a template containing "{gun}" gets the gun's own model stem suffix (sniper scopes are per gun).
ATTACH = {
    "ar": [("t6_attach_optic_reflex_view_lod0", ("tag_sights_on", "tag_sights", "tag_sights_off")),
           ("t6_attach_ar_silencer1_view_lod0", ("tag_flash",))],
    "smg": [("t6_attach_optic_holo_view_lod0", ("tag_sights_on", "tag_sights", "tag_sights_off")),
            ("t6_attach_smg_silencer1_view_lod0", ("tag_flash",))],
    "lmg": [("t6_attach_optic_acog_view_lod0", ("tag_sights_on", "tag_sights", "tag_sights_off"))],
    "shotgun": [("t6_attach_shotgun_silencer1_view_lod0", ("tag_flash",))],
    "pistol": [("t6_attach_pistol_silencer_view_lod0", ("tag_flash",))],
    "sniper": [("t6_attach_optic_vzoom_{s}_view_lod0", ("tag_sights_on", "tag_sights"))],
}


def lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def pbr(name, rgb, metallic, rough, tex=None, tile=4, coat=0.0):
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
        mp.inputs['Scale'].default_value = (tile, tile, 1)
        nt.links.new(tc.outputs['UV'], mp.inputs['Vector'])
        nt.links.new(mp.outputs['Vector'], tx.inputs['Vector'])
        nt.links.new(tx.outputs['Color'], b.inputs['Base Color'])
    else:
        b.inputs['Base Color'].default_value = (lin(rgb[0]), lin(rgb[1]), lin(rgb[2]), 1)
    b.inputs['Metallic'].default_value = metallic
    b.inputs['Roughness'].default_value = rough
    if coat and 'Coat Weight' in b.inputs:
        b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.03
    return m


sc = bpy.data.scenes[0]
sc.name = "WhiteGold_Classes"
for s in list(bpy.data.scenes):
    if s is not sc:
        bpy.data.scenes.remove(s)
try:
    bpy.context.window.scene = sc
except Exception:
    pass
sc.render.engine = 'BLENDER_EEVEE'
sc.render.resolution_percentage = 100
try:
    sc.eevee.taa_render_samples = 64
    sc.eevee.use_raytracing = True
except Exception:
    pass
try:
    sc.view_settings.view_transform = 'Standard'
except Exception:
    pass

mWhite = pbr("RW_A_black_marble", None, 0.0, 0.07, tex=os.path.join(TEX, "preview_a_col.png"), tile=3, coat=1.0)
mRed = pbr("RW_B_dark_gold", None, 1.0, 0.36, tex=os.path.join(TEX, "preview_b_spc.png"), tile=10)
mStock = pbr("RW_stock", (70, 72, 78), 0.0, 0.75)
mText = pbr("RW_label", (255, 255, 255), 0.0, 0.7)
try:                                     # make the labels self-lit so they never go dark
    bsdf = next(n for n in mText.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Emission Color'].default_value = (1, 1, 1, 1)
    bsdf.inputs['Emission Strength'].default_value = 0.85
except Exception as e:
    print("emission", e)


def partition(asset):
    doc = json.load(open(os.path.join(CAMO, "camo_%s.json" % asset), encoding="utf-8"))
    e = doc["camoMaterials"][SLOT - 1]
    out = {}
    for layer in e["materials"]:
        for ov in layer["materialOverrides"]:
            out[ov["baseMaterial"]] = "B" if "_whitegold_alt" in ov["camoMaterial"] else "A"
    return out


def cloud_of(objs):
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in objs:
        oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = oe.matrix_world
        for i in range(0, len(me.vertices), 2):
            pts.append(mw @ me.vertices[i].co)
        oe.to_mesh_clear()
    return pts


def clear():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)


def build_class(key):
    title, guns = CLASSES[key]
    cfg = CLASS_CFG.get(key, {})
    rot_z = math.radians(cfg.get("rot_z", 0.0))
    light_scale = cfg.get("light", 1.0)
    clear()
    placed = []
    cursor = 0.0
    for label, asset, stem in guns:
        glb = os.path.join(MDIR, stem + "_view_lod0.glb")
        if not os.path.isfile(glb):
            print("MISSING", glb)
            continue
        part = partition(asset)
        before = {o.name for o in bpy.data.objects}
        bpy.ops.import_scene.gltf(filepath=glb)
        names = {o.name for o in bpy.data.objects} - before
        for n in sorted(names):
            o = bpy.data.objects[n]
            if o.parent is None:
                o.scale = [v * 0.0254 for v in o.scale]
                if rot_z:
                    o.rotation_mode = 'XYZ'      # glTF roots come in as quaternions: euler was ignored
                    o.rotation_euler = (0.0, 0.0, rot_z)
        bpy.context.view_layer.update()
        drop = set()
        if DROP_EXTRAS:
            drop = {n for n in names if any(ms.material and DROP_MAT in ms.material.name
                                            for ms in bpy.data.objects[n].material_slots)}
        meshes = [bpy.data.objects[n] for n in sorted(names)
                  if bpy.data.objects[n].type == 'MESH' and n not in drop]
        for n in sorted(drop):
            if n in bpy.data.objects:
                bpy.data.objects.remove(bpy.data.objects[n], do_unlink=True)
        names = {n for n in names if n in bpy.data.objects}      # drop() invalidated old refs
        for o in meshes:
            for i in range(len(o.material_slots)):
                ms = o.material_slots[i]
                if not ms.material:
                    continue
                k = ms.material.name if ms.material.name.startswith("mc/") else \
                    "mc/" + ms.material.name.split('/')[-1].split('.')[0]
                k = re.sub(r"\.\d{3}$", "", k)      # Blender's .001 duplicate suffix
                ms.material = mWhite if part.get(k) == "A" else mRed if part.get(k) == "B" else mStock
        bpy.context.view_layer.update()
        pts = cloud_of(meshes)
        lo = Vector([min(p[i] for p in pts) for i in range(3)])
        hi = Vector([max(p[i] for p in pts) for i in range(3)])
        # muzzle direction from the authoritative tag_flash bone, not from a silhouette guess
        arm0 = next((bpy.data.objects[n] for n in sorted(names)
                     if bpy.data.objects[n].type == 'ARMATURE'), None)
        flash_x = None
        if arm0 is not None and 'tag_flash' in arm0.pose.bones:
            flash_x = (arm0.matrix_world @ arm0.pose.bones['tag_flash'].matrix).to_translation().x
        # Native orientation is already muzzle-+X for every BO2 viewmodel (verified on the earlier
        # batch), and the attachments are mounted with the same tags, so no flipping at all.
        need_flip = False
        if need_flip:
            for n in sorted(names):
                o = bpy.data.objects[n]
                if o.parent is None:
                    o.rotation_euler = (0.0, 0.0, math.pi)
            bpy.context.view_layer.update()
            pts = cloud_of(meshes)
            lo = Vector([min(p[i] for p in pts) for i in range(3)])
            hi = Vector([max(p[i] for p in pts) for i in range(3)])
        length = hi.x - lo.x
        # ---- attachments: mount on the gun's own bone tags (tag_sights*, tag_flash, ...) ----
        mount_objs = []
        arm = next((bpy.data.objects[n] for n in sorted(names)
                    if bpy.data.objects[n].type == 'ARMATURE'), None)
        if WITH_ATTACH and arm is not None:
            gun_short = stem.split('_')[-1]
            for att_tmpl, tags in ATTACH.get(key, []):
                att = att_tmpl.replace("{s}", gun_short)
                tag = next((t for t in tags if t in arm.pose.bones), None)
                if tag is None:
                    print("    no tag %s for %s" % (tags, att))
                    continue
                tag_m = arm.matrix_world @ arm.pose.bones[tag].matrix
                before2 = {o.name for o in bpy.data.objects}
                bpy.ops.import_scene.gltf(filepath=os.path.join(MDIR, att + ".glb"))
                new2 = [bpy.data.objects[n] for n in sorted({o.name for o in bpy.data.objects} - before2)]
                empty = bpy.data.objects.new("mount_" + att, None)
                sc.collection.objects.link(empty)
                for r in [o for o in new2 if o.parent is None]:
                    keep = r.matrix_world.copy()
                    r.parent = empty
                    r.matrix_world = keep
                    r.scale = [v * 0.0254 for v in r.scale]
                bpy.context.view_layer.update()
                empty.matrix_world = tag_m
                empty.scale = (0.0254, 0.0254, 0.0254)
                bpy.context.view_layer.update()
                mount_objs.append(empty)
                for o in new2:
                    if o.type == 'MESH':
                        for i in range(len(o.material_slots)):
                            if o.material_slots[i].material:
                                o.material_slots[i].material = mStock
        bpy.context.view_layer.update()
        delta = Vector((cursor - lo.x, 0.0, -(lo.z + hi.z) / 2))
        for n in sorted(names):
            o = bpy.data.objects[n]
            if o.parent is None:
                o.location = o.location + delta
        for o in mount_objs:
            o.location = o.location + delta
        bpy.context.view_layer.update()
        placed.append((label, length, cursor, pts[0].copy(), (hi.z - lo.z) / 2.0))
        print("  %-14s len=%.3f" % (label, length))
        cursor += length + 0.20 + max(0.0, 0.55 - length) * 0.9   # short items need more room for labels

    # labels ABOVE each gun (was: below -> they sank into the floor)
    for label, length, x, _, hz in placed:
        cu = bpy.data.curves.new("lbl_" + label, 'FONT')
        cu.body = label
        cu.size = 0.085
        cu.align_x = 'CENTER'
        cu.align_y = 'BOTTOM'
        ob = bpy.data.objects.new("lbl_" + label, cu)
        ob.data.materials.append(mText)
        ob.location = (x + length / 2, -0.06, hz + 0.075)     # clear of the gun, never in the floor
        ob.rotation_euler = (math.radians(90), 0, 0)    # face -Y (the camera side)
        sc.collection.objects.link(ob)

    meshes_all = [o for o in sc.objects if o.type == 'MESH' and not o.name.startswith("lbl_")
                  and not o.name.startswith("RW_")]
    allpts = cloud_of(meshes_all)
    bpy.context.view_layer.update()
    for o in sc.objects:                       # labels must be inside the frame too
        if o.name.startswith("lbl_"):
            allpts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = Vector([min(p[i] for p in allpts) for i in range(3)])
    hi = Vector([max(p[i] for p in allpts) for i in range(3)])
    size = hi - lo
    L = max(size)
    ctr = (lo + hi) * 0.5
    up = Vector((0, 0, 1))
    side = Vector((0, -1, 0))         # camera on -Y: readable labels; world +X lands on screen-left
    long_axis = Vector((1, 0, 0))

    light_scale = light_scale * (L / 3.3) ** 2 * 0.6      # lights sit at distances ~L: keep irradiance constant
    print("ROW_L %.2f" % L)
    def area(name, off, watts, sz, color=(1, 1, 1)):
        d = bpy.data.lights.new(name, 'AREA'); d.energy = watts; d.size = sz; d.color = color
        o = bpy.data.objects.new(name, d); o.location = ctr + off
        o.rotation_euler = (ctr - o.location).normalized().to_track_quat('-Z', 'Y').to_euler()
        sc.collection.objects.link(o)

    area("RW_Key", side * L * 0.55 + up * L * 0.6, 34 * light_scale, L * 0.5)
    area("RW_Fill", side * L * 0.5 - up * L * 0.05 - long_axis * L * 0.2, 7 * light_scale, L * 0.8, (0.85, 0.9, 1.0))
    area("RW_Rim", -side * L * 0.5 + up * L * 0.5, 36 * light_scale, L * 0.35, (0.8, 0.88, 1.0))
    area("RW_Top", up * L * 0.75, 14 * light_scale, L * 1.0)
    area("RW_Spec", side * L * 0.45 + up * L * 0.4, 20 * light_scale, L * 0.12)

    bpy.ops.mesh.primitive_plane_add(size=L * 2.4, location=ctr - up * (size.z / 2 + 0.015))
    fl = bpy.context.active_object; fl.name = "RW_Floor"
    fm = bpy.data.materials.get("RW_backdrop") or bpy.data.materials.new("RW_backdrop")
    fm.use_nodes = True
    fb = next(n for n in fm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    fb.inputs['Base Color'].default_value = (0.03, 0.031, 0.036, 1); fb.inputs['Roughness'].default_value = 0.6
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
    nt.links.new(ramp.outputs['Color'], bg.inputs[0]); bg.inputs[1].default_value = 0.2
    nt.links.new(bg.outputs[0], out.inputs['Surface'])

    aspect = (hi.x - lo.x) / (max(size.z, 1e-3) * 1.9)
    h = int(min(max(WIDTH / aspect, 420), 1500))
    sc.render.resolution_x, sc.render.resolution_y = WIDTH, h
    cd = bpy.data.cameras.new("RW_Cam"); cd.lens = 100
    cam = bpy.data.objects.new("RW_Cam", cd)
    sc.collection.objects.link(cam); sc.camera = cam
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
    print("CLASS %-8s %dx%d ndc=%.3f guns=%d" % (title, WIDTH, h, k, len(placed)))
    out_png = os.path.join(OUTDIR, "class_%s.png" % key)
    try:
        if os.path.isfile(out_png):
            os.remove(out_png)
    except Exception as e:
        print("could not remove old png", e)
    sc.render.filepath = out_png
    bpy.ops.render.render(write_still=True)


for key in (argv[1:] or ORDER):
    build_class(key)
print("DONE")
