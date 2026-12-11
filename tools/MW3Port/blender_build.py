"""Blender side: build the editable MW3-port scene from make_scene.py's json.

Run inside Blender (Text editor or MCP):
    SCENE_JSON = r'...\\work\\acr\\scene.json'
    exec(open(r'...\\blender_build.py', encoding='utf-8').read())

Scene units: 1 Blender unit = 1 inch, COD axes (X forward, Y left, Z up).
Bone rest matrix = rest world transform of the COD bone, so
    pose_bone.matrix_basis = rest_local^-1 @ anim_local      (export: anim_local = rest_local @ basis)
Every animation becomes its own Action (slot 'MW3Rig'); the N-panel tab "MW3Port" switches them.
"""
import json

import bpy
from mathutils import Matrix, Quaternion, Vector

try:
    from bpy_extras.anim_utils import action_ensure_channelbag_for_slot
except ImportError:  # pragma: no cover
    action_ensure_channelbag_for_slot = None

COLL = 'MW3Port'


def tmat(qp):
    (x, y, z, w), p = qp
    return Matrix.Translation(Vector(p)) @ Quaternion((w, x, y, z)).to_matrix().to_4x4()


def get_coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(c)
    return c


def clear_old(gun):
    for nm in ('MW3Rig_' + gun,):
        o = bpy.data.objects.get(nm)
        if o:
            for ch in list(o.children):
                bpy.data.objects.remove(ch, do_unlink=True)
            arm = o.data
            bpy.data.objects.remove(o, do_unlink=True)
            bpy.data.armatures.remove(arm)
    for a in list(bpy.data.actions):
        if a.get('mw3port_gun') == gun:
            bpy.data.actions.remove(a)


def build_armature(S, coll):
    gun = S['gun']
    arm = bpy.data.armatures.new('MW3Rig_' + gun)
    obj = bpy.data.objects.new('MW3Rig_' + gun, arm)
    coll.objects.link(obj)
    arm.display_type = 'STICK'
    obj.show_in_front = True
    bpy.context.view_layer.objects.active = obj
    for o in bpy.context.selected_objects:
        o.select_set(False)
    obj.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    rest_w = {}
    for b in S['order']:
        p = S['parent'][b]
        rl = tmat(S['rest'][b])
        rest_w[b] = (rest_w[p] @ rl) if p else rl
        eb = arm.edit_bones.new(b)
        eb.head = (0, 0, 0)
        eb.tail = (0, 0.6 if b.startswith('j_') else 0.3, 0)
        eb.matrix = rest_w[b]
        if p:
            eb.parent = arm.edit_bones[p]
            eb.use_connect = False
    bpy.ops.object.mode_set(mode='OBJECT')
    for pb in obj.pose.bones:
        pb.rotation_mode = 'QUATERNION'
    # bone collections: arms / fingers / gun / tags
    groups = {'Gun': S['gun_bones'] + ['j_gun', 'tag_weapon'],
              'Fingers': [b for b in S['order'] if any(k in b for k in ('index', 'mid_', 'ring', 'pinky', 'thumb', 'webbing'))],
              'Arms': [b for b in S['order'] if b.startswith(('j_shoulder', 'j_elbow', 'j_wrist'))],
              'View': ['tag_view', 'tag_ads', 'tag_torso', 'tag_cambone', 'tag_camera']}
    for gname, names in groups.items():
        bc = arm.collections.new(gname)
        for n in names:
            if n in arm.bones:
                bc.assign(arm.bones[n])
    return obj, rest_w


def build_mesh(md, rig):
    me = bpy.data.meshes.new(md['name'])
    me.from_pydata(md['verts'], [], md['tris'])
    me.update()
    ob = bpy.data.objects.new(md['name'], me)
    for c in rig.users_collection:
        c.objects.link(ob)
    if md.get('uvs'):
        uvl = me.uv_layers.new(name='UV')
        flat = []
        for tri in md['uvs']:
            for u, v in tri:
                flat += [u, 1.0 - v]
        uvl.data.foreach_set('uv', flat)
    for mi, mname in enumerate(md['materials']):
        mat = bpy.data.materials.get(mname) or bpy.data.materials.new(mname)
        mat.use_nodes = True
        bsdf = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        col = list(md['color']) + [1.0]
        if 'aimsight' in mname:
            col = [0.8, 0.3, 0.1, 1.0] if 'up' in mname else [0.1, 0.4, 0.8, 1.0]
        if bsdf:
            bsdf.inputs['Base Color'].default_value = col
            bsdf.inputs['Roughness'].default_value = 0.6
        mat.diffuse_color = col
        me.materials.append(mat)
    if md.get('tri_mat'):
        me.polygons.foreach_set('material_index', md['tri_mat'])
    for poly in me.polygons:
        poly.use_smooth = True
    for b, lst in md['groups'].items():
        vg = ob.vertex_groups.new(name=b)
        for vi, w in lst:
            vg.add([vi], w, 'REPLACE')
    ob.parent = rig
    mod = ob.modifiers.new('Armature', 'ARMATURE')
    mod.object = rig
    return ob


def make_action(rig, name, A, S, rest_inv):
    act = bpy.data.actions.new('%s_%s' % (S['gun'], name))
    act['mw3port_gun'] = S['gun']
    act['mw3port_anim'] = name
    act['mw3port_kind'] = A['kind']
    act['mw3port_looped'] = bool(A['looped'])
    act['mw3port_notes'] = json.dumps(A['notes'])
    act['mw3port_src_bones'] = json.dumps(A['src_bones'])
    act.use_fake_user = True
    nfr = A['frames'] + 1
    act.use_frame_range = True
    act.frame_start = 0
    act.frame_end = max(1, nfr - 1)
    slot = act.slots.new('OBJECT', 'MW3Rig')
    rig.animation_data_create()
    rig.animation_data.action = act
    rig.animation_data.action_slot = slot
    cb = action_ensure_channelbag_for_slot(act, slot)
    for b, frames in A['bones'].items():
        ri = rest_inv[b]
        locs, rots = [], []
        prev = None
        for qp in frames:
            m = ri @ tmat(qp)
            l, r, _ = m.decompose()
            if prev is not None and prev.dot(r) < 0:
                r.negate()
            prev = r
            locs.append(l); rots.append(r)
        dp = 'pose.bones["%s"]' % b
        for i in range(3):
            fc = cb.fcurves.new(dp + '.location', index=i, group_name=b)
            fc.keyframe_points.add(nfr)
            co = []
            for f in range(nfr):
                co += [f, locs[f][i]]
            fc.keyframe_points.foreach_set('co', co)
            fc.keyframe_points.foreach_set('interpolation', [1] * nfr)  # LINEAR
            fc.update()
        for i in range(4):
            fc = cb.fcurves.new(dp + '.rotation_quaternion', index=i, group_name=b)
            fc.keyframe_points.add(nfr)
            co = []
            for f in range(nfr):
                co += [f, rots[f][i]]
            fc.keyframe_points.foreach_set('co', co)
            fc.keyframe_points.foreach_set('interpolation', [1] * nfr)
            fc.update()
    return act


def build_camera(rig, rest_w, coll):
    cam = bpy.data.objects.get('MW3Cam')
    if cam is None:
        cd = bpy.data.cameras.new('MW3Cam')
        cam = bpy.data.objects.new('MW3Cam', cd)
    for c in list(cam.users_collection):
        c.objects.unlink(cam)
    coll.objects.link(cam)
    cd = cam.data
    cd.sensor_fit = 'VERTICAL'
    cd.angle = 0.8919  # 51.1 deg vertical = cg_fov 65 at 4:3
    cd.clip_start = 0.5
    cd.clip_end = 2000
    cam.parent = rig
    cam.parent_type = 'BONE'
    cam.parent_bone = 'tag_camera'
    R = Matrix(((0, 0, -1, 0), (-1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    bpy.context.view_layer.update()
    cam.matrix_world = rig.matrix_world @ rest_w['tag_camera'] @ R
    bpy.context.scene.camera = cam
    sc = bpy.context.scene
    sc.render.resolution_x = 1600
    sc.render.resolution_y = 900
    return cam


def run(path):
    S = json.load(open(path, encoding='utf-8'))
    clear_old(S['gun'])
    root = get_coll(COLL)
    coll = get_coll('%s_%s' % (COLL, S['gun']), root)
    rig, rest_w = build_armature(S, coll)
    rest_inv = {}
    for b in S['order']:
        rest_inv[b] = tmat(S['rest'][b]).inverted()
    for md in S['meshes']:
        ob = build_mesh(md, rig)
        ob.color = list(md['color']) + [1.0]
        if md['name'] == 'arms_mw3':
            ob.color = (0.2, 0.8, 0.3, 1.0)   # MW3 reference arms: green, hidden by default
            ob.hide_set(True); ob.hide_render = True
        if 'tag_sight_off' in ob.vertex_groups:
            # folded backup sights are only for optics: hide them (iron sights = tag_sight_on)
            m = ob.modifiers.new('HideFolded', 'MASK')
            m.vertex_group = 'tag_sight_off'
            m.invert_vertex_group = True
            ob.modifiers.move(ob.modifiers.find('HideFolded'), 0)
    build_camera(rig, rest_w, coll)
    acts = {}
    for name, A in S['actions'].items():
        acts[name] = make_action(rig, name, A, S, rest_inv)
    sc = bpy.context.scene
    sc.render.fps = 30
    first = acts.get('reload') or acts.get('reload_empty') or next(iter(acts.values()))
    rig.animation_data.action = first
    rig.animation_data.action_slot = first.slots[0]
    sc.frame_start, sc.frame_end = int(first.frame_start), int(first.frame_end)
    sc.frame_set(0)
    rig['mw3port_scene'] = path
    import os
    pp = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(path))), 'blender_panel.py')
    if os.path.exists(pp):
        src = open(pp, encoding='utf-8').read()
        t = bpy.data.texts.get('mw3port_panel.py') or bpy.data.texts.new('mw3port_panel.py')
        t.clear(); t.write(src); t.use_module = True
        exec(compile(src, 'mw3port_panel.py', 'exec'), {'__name__': 'mw3port_panel'})
    for a in bpy.context.screen.areas if bpy.context.screen else []:
        if a.type == 'VIEW_3D':
            a.spaces[0].shading.color_type = 'OBJECT'
    print('built', rig.name, len(S['order']), 'bones,', len(acts), 'actions')
    return rig


def add_actions(path, replace=True):
    """add actions from another json (bo2_only.py) to the existing rig without rebuilding it"""
    S = json.load(open(path, encoding='utf-8'))
    rig = bpy.data.objects['MW3Rig_' + S['gun']]
    base = json.load(open(rig['mw3port_scene'], encoding='utf-8'))
    rest_inv = {b: tmat(base['rest'][b]).inverted() for b in base['order']}
    base['gun'] = S['gun']
    keep = (rig.animation_data.action, rig.animation_data.action_slot)
    done = []
    for name, A in S['actions'].items():
        old = bpy.data.actions.get('%s_%s' % (S['gun'], name))
        if old is not None:
            if not replace:
                continue
            bpy.data.actions.remove(old)
        make_action(rig, name, A, base, rest_inv)
        done.append(name)
    rig.animation_data.action, rig.animation_data.action_slot = keep
    print('added', done)


if globals().get('ADD_JSON'):
    add_actions(ADD_JSON)  # noqa: F821
else:
    rig = run(SCENE_JSON)  # noqa: F821
