# Headless Blender preview: MW3 launchers (M320/SMAW/RPG-7/Javelin/Stinger/XM25) + L96A1(L118A)/Dragunov(SVD)/RSASS
# White-Gold fine-partitioned camo. Usage: blender -b -P render_launchers.py -- [gun ...]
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
OUTDIR = os.path.join(CAMO, 'whitegold', 'preview')
MW3_MOD = os.path.join(paths.IW5, 'model_export')

TILE_A, TILE_B = 3.0, 10.0
ROUGH_A = 0.06
SCALE = 0.0254  # inches -> metres

ME = os.path.join(P.MW3_ROOT, 'model_export')


def _m(n):
    return os.path.join(ME, n + '.xmodel_export')


# a_shells -> A white marble, x_shells -> X dark (own material), rest -> B dark gold.
# keep_mats: MW3 materials the build maps to their own T6 material (never camo'd) -> X / glass.
GUNS = {
    'm320': dict(model=_m('viewmodel_m320_gl_lod0'), a_shells={1, 10}, x_shells=set(),
                 keep_mats={'mc/mtl_weapon_m320_grenade'}),
    'smaw': dict(model=_m('viewmodel_smaw_lod0'), a_shells={2, 12}, x_shells=set()),
    'rpg': dict(model=_m('viewmodel_rpg7_lod0'), a_shells={1, 8, 16, 20}, x_shells=set(),
                rocket_model=_m('viewmodel_rpg7_rocket_lod0'), rocket_a_fn=lambda c: -5.6 <= c[0] <= 4.8),
    'javelin': dict(model=_m('viewmodel_javelin_lod0'), a_shells={0, 2}, x_shells=set()),
    'stinger': dict(model=_m('viewmodel_stinger_lod0'), a_shells={15}, x_shells=set(),
                    keep_mats={'mc/mtl_weapon_stinger_iw5_glass'}),
    'xm25': dict(model=_m('viewmodel_xm25_lod0'), a_shells={0, 1, 4}, x_shells=set()),
    'l96a1': dict(model=_m('viewmodel_l96a1_iw5_lod0'), scope_model=_m('viewmodel_l96a1_scope_iw5_lod0'),
                  scope_tag='tag_scope', scope_a_shells={0},
                  a_shells={0, 1, 4, 10, 13}, x_shells=set()),
    'dragunov': dict(model=_m('viewmodel_dragunov_iw5_lod0'), scope_model=_m('viewmodel_dragunov_scope_iw5_lod0'),
                     scope_tag='tag_dragunov_scope', scope_a_shells={0, 2},
                     a_shells={0, 3}, x_shells=set(),
                     keep_mats={'mc/mtl_weapon_ak47_iw5', 'mc/mtl_weapon_ak47_iw5_rail'}),
    'rsass': dict(model=_m('viewmodel_rsass_iw5_lod0'), scope_model=_m('viewmodel_rsass_scope_iw5_lod0'),
                  scope_tag='tag_rsass_scope', scope_a_shells={0, 3},
                  a_shells={0, 1, 3, 6, 8}, x_shells=set(), drop_bones={'j_bullet'},
                  keep_mats={'mc/mtl_weapon_remington_msr_bipod', 'mc/mtl_weapon_bullet_iw5'}),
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


def render_gun(name, cfg):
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

    mG, nt, b = make_mat('WG_Glass')
    b.inputs['Base Color'].default_value = (0.01, 0.03, 0.06, 1.0)
    b.inputs['Metallic'].default_value = 0.85
    b.inputs['Roughness'].default_value = 0.05

    mdata = P.read_xmodel_export(cfg['model'])
    shells, tri_slot = build_shells(mdata, cfg['a_shells'], cfg['x_shells'])
    b_tri_fn = cfg.get('b_tri_fn')
    if b_tri_fn:
        for ti, (_, vv, _, _) in enumerate(mdata['tris']):
            ps = [mdata['verts'][v][0] for v in vv]
            c = (sum(p[0] for p in ps) / 3.0, sum(p[1] for p in ps) / 3.0, sum(p[2] for p in ps) / 3.0)
            if b_tri_fn(c):
                tri_slot[ti] = 1
    print(name, 'shells:', len(shells), 'A:', sorted(cfg['a_shells']))

    keep = cfg.get('keep_mats', set())
    drop = cfg.get('drop_bones', set())
    verts = [tuple(c * SCALE for c in v[0]) for v in mdata['verts']]
    faces, face_uvs, face_nrms, face_slots = [], [], [], []
    for ti, (mat_i, vv, uu, nn) in enumerate(mdata['tris']):
        if len(set(vv)) < 3:
            continue
        if any(mdata['verts'][v][1][0][0] in drop for v in vv):
            continue
        mname = mdata['materials'][mat_i]
        if mname in keep:
            tri_slot[ti] = 3 if ('glass' in mname or 'lens' in mname) else 2
        faces.append((vv[2], vv[1], vv[0]))
        face_uvs.append((uu[2], uu[1], uu[0]))
        face_nrms.append((nn[2], nn[1], nn[0]))
        face_slots.append(tri_slot[ti])

    # RPG rocket: MW3 attaches it at tag_clip (rocket origin = tag_clip); A = warhead body, rest B
    if cfg.get('rocket_model'):
        rm = P.read_xmodel_export(cfg['rocket_model'])
        clip_p = {bname: t for bname, _, t in mdata['bones']}['tag_clip'].p
        v_off = len(verts)
        for pos, _ in rm['verts']:
            verts.append(tuple((a + b) * SCALE for a, b in zip(pos, clip_p)))
        for mat_i, vv, uu, nn in rm['tris']:
            if len(set(vv)) < 3:
                continue
            ps = [rm['verts'][v][0] for v in vv]
            c = tuple(sum(p[i] for p in ps) / 3.0 for i in range(3))
            faces.append((v_off + vv[2], v_off + vv[1], v_off + vv[0]))
            face_uvs.append((uu[2], uu[1], uu[0]))
            face_nrms.append((nn[2], nn[1], nn[0]))
            face_slots.append(0 if cfg['rocket_a_fn'](c) else 1)

    # Mount sniper scope onto scope_tag using exact world bone transforms (Shell 0 = A white tube, rest = B dark gold, glass/lens = glass)
    if cfg.get('scope_model'):
        sm = P.read_xmodel_export(cfg['scope_model'])
        _, scope_tri_slot = build_shells(sm, cfg.get('scope_a_shells', {0}), set())
        gt = {bname: t for bname, _, t in mdata['bones']}
        st = {bname: t for bname, _, t in sm['bones']}
        stag = cfg['scope_tag']
        base_t = gt[stag]
        v_off = len(verts)
        for pos, inf in sm['verts']:
            bn = inf[0][0] if inf else stag
            if bn in gt and bn in st:
                p = gt[bn].apply(st[bn].inv().apply(pos))
            else:
                p = base_t.apply(pos)
            verts.append(tuple(c * SCALE for c in p))
        for ti, (mat_i, vv, uu, nn) in enumerate(sm['tris']):
            if len(set(vv)) < 3:
                continue
            mname = sm['materials'][mat_i].lower()
            sl = 3 if ('glass' in mname or 'lens' in mname or 'xm25' in mname) else scope_tri_slot[ti]
            faces.append((v_off + vv[2], v_off + vv[1], v_off + vv[0]))
            face_uvs.append((uu[2], uu[1], uu[0]))
            face_nrms.append((nn[2], nn[1], nn[0]))
            face_slots.append(sl)

    me = bpy.data.meshes.new(name + '_View')
    me.from_pydata(verts, [], faces)
    me.materials.append(mA)
    me.materials.append(mB)
    me.materials.append(mX)
    me.materials.append(mG)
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

    pts = [obj.matrix_world @ v.co for v in me.vertices]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    size = hi - lo
    L = max(size)
    ctr = (lo + hi) / 2.0
    long_axis = Vector((1.0, 0.0, 0.0))
    up = Vector((0.0, 0.0, 1.0))
    side = long_axis.cross(up).normalized()

    # Scale watts proportionally to L^2 so longer snipers (~1.3m) get matching exposure
    wscale = (L / 0.9) ** 2

    def area(lname, off, watts, sz, color=(1, 1, 1)):
        d = bpy.data.lights.new(lname, 'AREA')
        d.energy = watts * wscale
        d.size = sz
        d.color = color
        o = link(bpy.data.objects.new(lname, d))
        o.location = ctr + off
        o.rotation_euler = (ctr - o.location).normalized().to_track_quat('-Z', 'Y').to_euler()

    # Lighting: symmetric hero lighting with strong key/spec on the left side (-side)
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

    # 2 left-side views (hero side in first-person) + 1 right-side view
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

    fit(-side * 1.0 + up * 0.32 + long_axis * 0.42, 1.12)
    blend_p = os.path.join(CAMO, 'whitegold', f'whitegold_{name}.blend')
    bpy.ops.wm.save_as_mainfile(filepath=blend_p)
    print('SAVED', blend_p)


def main():
    targets = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else list(GUNS)
    for name in targets:
        render_gun(name, GUNS[name])


if __name__ == '__main__':
    main()
