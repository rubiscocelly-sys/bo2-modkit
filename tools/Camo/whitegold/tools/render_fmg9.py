# Headless Blender preview for MW3 FMG9 White-Gold fine-partitioned camo.
# ASCII only.
import bpy
import math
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
BLEND = os.path.join(CAMO, 'whitegold', 'whitegold_fmg9.blend')
MODEL = os.path.join(paths.IW5, 'model_export', 'viewmodel_fmg_iw5_lod0.xmodel_export')

# v2 partition (shell indices sorted by triangle count descending): A includes mag (17, 26)
A_SHELLS = {0, 1, 2, 3, 17, 26}
X_SHELLS = {34}
# everything else -> B_SHELLS

TILE_A, TILE_B = 3.0, 10.0
ROUGH_A = 0.06
SCALE = 0.0254  # inches -> metres

os.makedirs(OUTDIR, exist_ok=True)


def build_shells(m):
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
        s = 0 if idx in A_SHELLS else 2 if idx in X_SHELLS else 1
        for ti in comp:
            tri_slot[ti] = s
    return shells, tri_slot


def make_mat(name):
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


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.name = 'WhiteGold_FMG9'
    col = sc.collection

    def link(o):
        col.objects.link(o)
        return o

    # Materials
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
    b.inputs['Base Color'].default_value = (0.008, 0.008, 0.010, 1.0)
    b.inputs['Roughness'].default_value = 0.55

    # Build mesh from xmodel_export
    mdata = P.read_xmodel_export(MODEL)
    shells, tri_slot = build_shells(mdata)
    print('shells:', len(shells), 'A:', sorted(A_SHELLS), 'X:', sorted(X_SHELLS))

    verts = [tuple(c * SCALE for c in v[0]) for v in mdata['verts']]
    faces = []
    face_uvs = []
    face_nrms = []
    face_slots = []
    for ti, (_, vv, uu, nn) in enumerate(mdata['tris']):
        if len(set(vv)) < 3:
            continue
        # xmodel_export winding reversed for Blender outward normals
        faces.append((vv[2], vv[1], vv[0]))
        face_uvs.append((uu[2], uu[1], uu[0]))
        face_nrms.append((nn[2], nn[1], nn[0]))
        face_slots.append(tri_slot[ti])

    me = bpy.data.meshes.new('FMG9_View')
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

    obj = link(bpy.data.objects.new('FMG9_View', me))
    bpy.context.view_layer.update()

    pts = [obj.matrix_world @ v.co for v in me.vertices]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    size = hi - lo
    L = max(size)
    ctr = (lo + hi) / 2.0
    long_axis = Vector((1.0, 0.0, 0.0))
    up = Vector((0.0, 0.0, 1.0))
    side = long_axis.cross(up).normalized()  # (0, -1, 0) -> right side of gun; -side is (0, 1, 0) left side

    def area(name, off, watts, sz, color=(1, 1, 1)):
        d = bpy.data.lights.new(name, 'AREA')
        d.energy = watts
        d.size = sz
        d.color = color
        o = link(bpy.data.objects.new(name, d))
        o.location = ctr + off
        o.rotation_euler = (ctr - o.location).normalized().to_track_quat('-Z', 'Y').to_euler()

    # Lighting scaled to gun size L (~0.58 m)
    area('WG_Key', side * L * 1.3 + up * L * 1.3 + long_axis * L * 0.5, 4.5, L * 0.9)
    area('WG_Fill', side * L * 1.2 - up * L * 0.1 - long_axis * L * 1.0, 0.9, L * 1.4, (0.85, 0.9, 1.0))
    area('WG_Rim', -side * L * 1.2 + up * L * 1.0 - long_axis * L * 0.3, 5.0, L * 0.6, (0.8, 0.88, 1.0))
    area('WG_TopStrip', up * L * 1.6 + side * L * 0.3, 1.6, L * 1.8)
    area('WG_Spec1', side * L * 1.1 + up * L * 0.8 + long_axis * L * 0.15, 3.2, L * 0.26)
    area('WG_Spec2', side * L * 1.3 + up * L * 0.45 - long_axis * L * 0.45, 2.2, L * 0.20)
    # Extra subtle fill on left side so left-side shot is well-lit too
    area('WG_LeftFill', -side * L * 1.3 + up * L * 0.9 + long_axis * L * 0.4, 3.0, L * 1.0)

    # Backdrop floor
    bpy.ops.mesh.primitive_plane_add(size=L * 14, location=ctr - up * (size.dot(up) / 2.0 + 0.02))
    fl = bpy.context.active_object
    fl.name = 'WG_Floor'
    fm = bpy.data.materials.new('WG_backdrop')
    fm.use_nodes = True
    fb = next(n for n in fm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    fb.inputs['Base Color'].default_value = (0.02, 0.021, 0.024, 1.0)
    fb.inputs['Roughness'].default_value = 0.55
    fl.data.materials.append(fm)

    # World vertical gradient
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

    def fit(direction, margin=1.15, look=None, cloud=None):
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
    except Exception as ex:
        print(ex)
    try:
        sc.view_settings.view_transform = 'Standard'
    except Exception as ex:
        print(ex)

    shots = [
        ('fmg9_whitegold_34.png', side * 1.0 + up * 0.36 + long_axis * 0.55, 1.15, None, None),
        ('fmg9_whitegold_side.png', side * 1.0 + up * 0.10, 1.12, None, None),
        ('fmg9_whitegold_left.png', -side * 1.0 + up * 0.32 + long_axis * 0.45, 1.15, None, None),
    ]
    for fname, vdir, mg, look, cloud in shots:
        print('worst_ndc', fname, round(fit(vdir, mg, look, cloud), 3))
        bpy.context.view_layer.update()
        sc.render.filepath = os.path.join(OUTDIR, fname)
        bpy.ops.render.render(write_still=True)

    mid = ctr + long_axis * 0.08 + up * 0.02
    cloud = [p for p in pts if (p - mid).length < L * 0.25]
    if len(cloud) > 100:
        cd.lens = 85
        print('worst_ndc detail', round(fit(side * 0.85 + up * 0.50 - long_axis * 0.20, 1.08, mid, cloud), 3))
        bpy.context.view_layer.update()
        sc.render.filepath = os.path.join(OUTDIR, 'fmg9_whitegold_detail.png')
        bpy.ops.render.render(write_still=True)
        cd.lens = 70

    fit(side * 1.0 + up * 0.36 + long_axis * 0.55, 1.15)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    print('DONE', sc.render.engine, BLEND)


if __name__ == '__main__':
    main()
