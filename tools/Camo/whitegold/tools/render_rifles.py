# Headless Blender preview for MW3 Rifles (10 ARs) White-Gold fine-partitioned camo.
# ASCII only.
import bpy
import os
import sys
from collections import defaultdict
from mathutils import Vector, Matrix

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
import paths
GAME = paths.GAME
sys.path.insert(0, os.path.join(paths.TOOLS, 'MW3Port'))
import iw5port as P

CAMO = paths.CAMO
TEX = os.path.join(CAMO, 'whitegold', 'textures')
OUTDIR = os.path.join(CAMO, 'whitegold', 'preview', 'rifles')
MW3_ROOT = paths.IW5
MW3_MOD = os.path.join(MW3_ROOT, 'model_export')

TILE_A, TILE_B = 3.0, 10.0
ROUGH_A = 0.06
SCALE = 0.0254  # inches -> metres

GUNS = {
    'acr': dict(
        model=os.path.join(MW3_ROOT, 'acr', 'model_export', 'viewmodel_remington_acr_iw5_lod0.xmodel_export'),
        drop_bones={'tag_sight_off'},
        a_shells={0, 1, 5, 13, 14, 25},
        x_shells=set(),
        # Split welded pistol grip & top rail in S00 -> B (gold)
        b_tri_fn=lambda c: (c[2] < -1.85 and -2.0 < c[0] < 3.5) or (c[2] > 1.38 and -1.5 < c[0] < 17.5),
    ),
    'm4': dict(
        model=os.path.join(MW3_MOD, 'viewmodel_m4_iw5_lod0.xmodel_export'),
        drop_bones={'tag_sight_off'},
        a_shells={0, 6, 10, 12, 19, 25, 27, 67},
        x_shells=set(),
    ),
    'ak47': dict(
        model=os.path.join(MW3_MOD, 'viewmodel_ak47_iw5_lod0.xmodel_export'),
        drop_bones=set(),
        a_shells={2, 3, 10, 16, 48, 52, 53},
        x_shells=set(),
    ),
    'g36c': dict(
        model=os.path.join(MW3_MOD, 'viewmodel_g36_iw5_lod0.xmodel_export'),
        drop_bones=set(),
        a_shells={0, 1, 2, 3, 10, 26, 27},
        x_shells=set(),
    ),
    'cm901': dict(
        model=os.path.join(MW3_MOD, 'viewmodel_cm901_lod0.xmodel_export'),
        drop_bones={'tag_sight_off'},
        a_shells={0, 8},
        x_shells=set(),
        # Split welded pistol grip & top rail in S00 -> B (gold); keep X > -4.0 so stock S08 is untouched
        b_tri_fn=lambda c: (c[2] < -0.15 and -4.0 < c[0] < 1.5) or (c[2] > 3.72 and -4.0 < c[0] < 16.0),
    ),
    'fad': dict(
        model=os.path.join(MW3_MOD, 'viewmodel_fad_iw5_lod0.xmodel_export'),
        drop_bones=set(),
        a_shells={0, 1, 3, 4},
        x_shells=set(),
    ),
    'm16': dict(
        model=os.path.join(MW3_MOD, 'viewmodel_m16_iw5_lod0.xmodel_export'),
        drop_bones=set(),
        a_shells={2, 4, 8, 17, 23, 24, 26},
        x_shells=set(),
    ),
    'scar': dict(
        model=os.path.join(MW3_MOD, 'viewmodel_scar_iw5_lod0.xmodel_export'),
        drop_bones={'tag_sight_off'},
        a_shells={0, 21},
        x_shells=set(),
        # Split welded pistol grip & top rail in S00 -> B (gold); keep X > -4.0 so stock S21 is untouched
        b_tri_fn=lambda c: (c[2] < -0.95 and -4.0 < c[0] < 2.2) or (c[2] > 2.95 and -3.0 < c[0] < 13.5),
    ),
    'type95': dict(
        model=os.path.join(MW3_MOD, 'viewmodel_type95_iw5_lod0.xmodel_export'),
        drop_bones=set(),
        a_shells={0, 1, 2, 3, 5, 7},
        x_shells=set(),
    ),
    'mk14': dict(
        model=os.path.join(MW3_MOD, 'viewmodel_m14_iw5_lod0.xmodel_export'),
        drop_bones=set(),
        a_shells={0, 2, 4, 24, 40, 56},
        x_shells={12, 13, 15, 19, 31, 34, 35, 38, 48},  # bipod (dark gunmetal)
        # Split welded top rail in S00 -> B (gold)
        b_tri_fn=lambda c: (c[2] > 3.68 and 5.0 < c[0] < 25.0),
    ),
}

os.makedirs(OUTDIR, exist_ok=True)


def build_shells(m, a_shells, x_shells):
    pos_key = [tuple(round(c, 4) for c in v[0]) for v in m['verts']]
    pk_to_tris = defaultdict(list)
    for ti, (_, vv, _, _) in enumerate(m['tris']):
        for v in vv:
            pk_to_tris[pos_key[v]].append(ti)
    vis = [False] * len(m['tris'])
    shells = []
    for ti in range(len(m['tris'])):
        if vis[ti]:
            continue
        stack = [ti]
        vis[ti] = True
        comp = []
        while stack:
            u = stack.pop()
            comp.append(u)
            for v in m['tris'][u][1]:
                for nb in pk_to_tris[pos_key[v]]:
                    if not vis[nb]:
                        vis[nb] = True
                        stack.append(nb)
        shells.append(comp)
    shells.sort(key=len, reverse=True)
    tri_slot = [1] * len(m['tris'])
    for idx, comp in enumerate(shells):
        s = 0 if idx in a_shells else 2 if idx in x_shells else 1
        for ti in comp:
            tri_slot[ti] = s
    return shells, tri_slot


def make_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(b.outputs['BSDF'], out.inputs['Surface'])
    return m, nt, b


def add_tex(nt, png, tile):
    img = bpy.data.images.load(os.path.join(TEX, png), check_existing=True)
    img.reload()
    tx = nt.nodes.new('ShaderNodeTexImage')
    tx.image = img
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (tile, tile, 1.0)
    nt.links.new(tc.outputs['UV'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], tx.inputs['Vector'])
    return tx


def render_gun(name, cfg, save_blend=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.name = 'WhiteGold_' + name.upper()
    col = sc.collection

    def link(o):
        col.objects.link(o)
        return o

    mA, nt, b = make_mat('WG_A_white_marble')
    nt.links.new(add_tex(nt, 'preview_a_col.png', TILE_A).outputs['Color'], b.inputs['Base Color'])
    b.inputs['Metallic'].default_value = 0.0
    b.inputs['Roughness'].default_value = ROUGH_A
    for k, v in (('Coat Weight', 1.0), ('Coat Roughness', 0.03), ('IOR', 1.62)):
        if k in b.inputs:
            b.inputs[k].default_value = v

    mB, nt, b = make_mat('WG_B_dark_gold')
    nt.links.new(add_tex(nt, 'preview_b_spc.png', TILE_B).outputs['Color'], b.inputs['Base Color'])
    b.inputs['Metallic'].default_value = 1.0
    b.inputs['Roughness'].default_value = 0.36

    mX, nt, b = make_mat('WG_X_dark')
    b.inputs['Base Color'].default_value = (0.018, 0.019, 0.022, 1.0)
    b.inputs['Metallic'].default_value = 0.45
    b.inputs['Roughness'].default_value = 0.48

    mdata = P.read_xmodel_export(cfg['model'])
    shells, tri_slot = build_shells(mdata, cfg['a_shells'], cfg['x_shells'])
    b_tri_fn = cfg.get('b_tri_fn')
    if b_tri_fn:
        for ti, (_, vv, _, _) in enumerate(mdata['tris']):
            ps = [mdata['verts'][v][0] for v in vv]
            c = (sum(p[0] for p in ps) / 3.0, sum(p[1] for p in ps) / 3.0, sum(p[2] for p in ps) / 3.0)
            if b_tri_fn(c):
                tri_slot[ti] = 1
    drop = cfg.get('drop_bones', set())
    print(name, 'shells:', len(shells), 'A:', sorted(cfg['a_shells']))

    verts = [tuple(c * SCALE for c in v[0]) for v in mdata['verts']]
    faces, face_uvs, face_nrms, face_slots = [], [], [], []
    used_verts = set()
    for ti, (_, vv, uu, nn) in enumerate(mdata['tris']):
        if len(set(vv)) < 3:
            continue
        bones = [mdata['verts'][v][1][0][0] for v in vv]
        if any(bname in drop for bname in bones):
            continue
        faces.append((vv[2], vv[1], vv[0]))
        face_uvs.append((uu[2], uu[1], uu[0]))
        face_nrms.append((nn[2], nn[1], nn[0]))
        face_slots.append(tri_slot[ti])
        used_verts.update(vv)

    me = bpy.data.meshes.new(name + '_View')
    me.from_pydata(verts, [], faces)
    me.materials.append(mA)
    me.materials.append(mB)
    me.materials.append(mX)
    uv_layer = me.uv_layers.new(name='UVMap')
    loop_nrms = [(0.0, 0.0, 1.0)] * len(me.loops)
    for poly, uvs, nrms, sl in zip(me.polygons, face_uvs, face_nrms, face_slots):
        poly.material_index = sl
        poly.use_smooth = True
        for li, uv, nrm in zip(poly.loop_indices, uvs, nrms):
            uv_layer.data[li].uv = (uv[0], 1.0 - uv[1])
            loop_nrms[li] = nrm
    me.normals_split_custom_set(loop_nrms)
    me.update()

    obj = link(bpy.data.objects.new(name + '_View', me))
    bpy.context.view_layer.update()

    pts = [obj.matrix_world @ me.vertices[vi].co for vi in used_verts]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    size = hi - lo
    L = max(size)
    ctr = (lo + hi) / 2.0
    long_axis = Vector((1.0, 0.0, 0.0))
    up = Vector((0.0, 0.0, 1.0))
    side = long_axis.cross(up).normalized()

    wscale = (L / 0.9) ** 2

    def area(lname, off, watts, sz, color=(1, 1, 1)):
        d = bpy.data.lights.new(lname, 'AREA')
        d.energy = watts * wscale
        d.size = sz
        d.color = color
        o = link(bpy.data.objects.new(lname, d))
        o.location = ctr + off
        o.rotation_euler = (ctr - o.location).normalized().to_track_quat('-Z', 'Y').to_euler()

    area('WG_LeftKey', -side * L * 1.3 + up * L * 1.2 + long_axis * L * 0.45, 5.2, L * 0.9)
    area('WG_LeftFill', -side * L * 1.2 - up * L * 0.1 - long_axis * L * 1.0, 1.1, L * 1.4, (0.88, 0.92, 1.0))
    area('WG_LeftSpec1', -side * L * 1.1 + up * L * 0.75 + long_axis * L * 0.15, 3.6, L * 0.26)
    area('WG_LeftSpec2', -side * L * 1.3 + up * L * 0.40 - long_axis * L * 0.45, 2.6, L * 0.20)
    area('WG_RightKey', side * L * 1.3 + up * L * 1.3 + long_axis * L * 0.5, 4.5, L * 0.9)
    area('WG_RightSpec', side * L * 1.1 + up * L * 0.75 + long_axis * L * 0.15, 3.0, L * 0.26)
    area('WG_TopStrip', up * L * 1.6, 1.8, L * 1.8)

    bpy.ops.mesh.primitive_plane_add(size=L * 14, location=ctr - up * (size.dot(up) / 2.0 + 0.02))
    fl = bpy.context.active_object
    fl.name = 'WG_Floor'
    fm = bpy.data.materials.new('WG_backdrop')
    fm.use_nodes = True
    fb = next(n for n in fm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    fb.inputs['Base Color'].default_value = (0.02, 0.021, 0.024, 1.0)
    fb.inputs['Roughness'].default_value = 0.55
    fl.data.materials.append(fm)

    w = bpy.data.worlds.new('WG_World')
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld')
    bg = nt.nodes.new('ShaderNodeBackground')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    mr = nt.nodes.new('ShaderNodeMapRange')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    mr.inputs['From Min'].default_value = -1.0
    mr.inputs['From Max'].default_value = 1.0
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], ramp.inputs['Fac'])
    ramp.color_ramp.elements[0].color = (0.03, 0.03, 0.038, 1.0)
    ramp.color_ramp.elements[1].color = (0.9, 0.93, 1.0, 1.0)
    e = ramp.color_ramp.elements.new(0.70)
    e.color = (0.05, 0.05, 0.06, 1.0)
    nt.links.new(ramp.outputs['Color'], bg.inputs[0])
    bg.inputs[1].default_value = 0.16
    nt.links.new(bg.outputs[0], out.inputs['Surface'])

    sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
    cd = bpy.data.cameras.new('WG_Cam')
    cd.lens = 70
    cam = link(bpy.data.objects.new('WG_Cam', cd))
    sc.camera = cam

    def fit(direction, margin=1.12, look=None, cloud=None):
        P_all = cloud if cloud is not None else pts
        lk0 = (sum(P_all, Vector()) / len(P_all)) if look is None else look
        d = direction.normalized()
        Z = d
        Y = (up - Z * up.dot(Z)).normalized()
        X = Y.cross(Z).normalized()
        th = 18.0 / cd.lens
        tv = th * 1080.0 / 1920.0
        lk = lk0.copy()
        dist = L * 2.5
        k = 9.9
        for _ in range(40):
            C = lk + d * dist
            nx, ny = [], []
            for pt in P_all:
                V = pt - C
                dep = -V.dot(Z)
                nx.append(V.dot(X) / (dep * th))
                ny.append(V.dot(Y) / (dep * tv))
            k = max(max(map(abs, nx)), max(map(abs, ny)))
            dist *= (k * margin) ** 0.85
            lk += X * ((min(nx) + max(nx)) / 2.0 * dist * th) + Y * ((min(ny) + max(ny)) / 2.0 * dist * tv)
        loc = lk + d * dist
        cam.matrix_world = Matrix((
            (X.x, Y.x, Z.x, loc.x),
            (X.y, Y.y, Z.y, loc.y),
            (X.z, Y.z, Z.z, loc.z),
            (0, 0, 0, 1),
        ))
        return k

    for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
        try:
            sc.render.engine = eng
            break
        except TypeError:
            pass
    try:
        sc.eevee.taa_render_samples = 64
        sc.eevee.use_raytracing = True
    except Exception:
        pass
    try:
        sc.view_settings.view_transform = 'Standard'
    except Exception:
        pass

    shots = [
        (f'{name}_whitegold_left34.png', -side * 1.0 + up * 0.32 + long_axis * 0.42, 1.12),
        (f'{name}_whitegold_leftside.png', -side * 1.0 + up * 0.08, 1.10),
        (f'{name}_whitegold_right34.png', side * 1.0 + up * 0.34 + long_axis * 0.45, 1.12),
    ]
    for fname, vdir, mg in shots:
        print('worst_ndc', fname, round(fit(vdir, mg), 3))
        bpy.context.view_layer.update()
        sc.render.filepath = os.path.join(OUTDIR, fname)
        bpy.ops.render.render(write_still=True)

    if save_blend:
        fit(-side * 1.0 + up * 0.32 + long_axis * 0.42, 1.12)
        blend_p = os.path.join(CAMO, 'whitegold', f'whitegold_{name}.blend')
        bpy.ops.wm.save_as_mainfile(filepath=blend_p)
        print('SAVED', blend_p)


def main():
    targets = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else list(GUNS.keys())
    for name in targets:
        render_gun(name, GUNS[name])


if __name__ == '__main__':
    main()
