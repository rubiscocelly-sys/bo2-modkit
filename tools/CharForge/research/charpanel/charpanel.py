"""Blender N-panel "CharPose": action demo for CharForge player characters (same idea as MW3Port panel).

Load in Blender (execute_blender_code or Text editor -> Run):
    exec(open(r'<CharForge>\\research\\charpanel\\charpanel.py', encoding='utf-8').read())
    charpanel_build(['mychar', ...])              # reads work/<name>/panel.pkl written by prep.py

What it does
  * builds each character (LOD0 body + attachments, real textures, skin weights) on its own armature, placed in a row
  * every BO2 stock full-body player animation (pb_*, mp_mantle_*) plus weapon overlays (pt_* reload / raise on top of
    a stance) is a button; click -> all visible characters play it in sync (skinning is live: Armature modifier)
  * focus buttons (All / each character), cameras Front / Side / Back / 3-4 / Close-up head-torso, speed 1x/0.5x/0.25x
  * "Play all" tour (each animation twice).  Units: 1 BO2 inch = 0.0254 m, characters face +X.
"""
import math
import os
import pickle
import sys

try:
    _HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    _HERE = None
if _HERE:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(_HERE))))
import paths
GAME = paths.GAME

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

TAB = 'CharPose'
S = 0.0254
CM3 = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], dtype=np.float64)   # glTF (x,y,z) -> Blender (x,-z,y)
SPACING = 0.95
CAMS = ('FRONT', 'SIDE', 'BACK', 'THREEQ', 'CLOSE')
CAM_LABEL = {'FRONT': 'Front', 'SIDE': 'Side', 'BACK': 'Back', 'THREEQ': '3/4', 'CLOSE': 'Upper body'}
STATE = {'chars': {}, 'anim': None, 'tour': [], 'loops': 0}      # chars: name -> dict(rig, data, basis cache)
CF_DIR = None


# ----------------------------------------------------------------------------- math helpers (xyzw numpy quats)
def qmul(a, b):
    ax, ay, az, aw = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    bx, by, bz, bw = b[..., 0], b[..., 1], b[..., 2], b[..., 3]
    return np.stack((aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
                     aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz), axis=-1)


def qconj(q):
    return q * np.array([-1, -1, -1, 1.0])


def qrot_vec(q, v):
    """rotate vectors v (...,3) by unit quats q (...,4 xyzw)"""
    qv = q[..., :3]
    t = 2 * np.cross(qv, v)
    return v + q[..., 3:4] * t + np.cross(qv, t)


def q2mat(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


# ----------------------------------------------------------------------------- build
def _material(prefix, m, pmxdir, cache):
    key = (prefix, m['mat'])
    if key in cache:
        return cache[key]
    mat = bpy.data.materials.new('%s_%s' % (prefix, m['mat']))
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(bsdf.outputs[0], out.inputs[0])
    bsdf.inputs['Roughness'].default_value = 0.55
    if m['tex']:
        p = os.path.join(pmxdir, m['tex'])
        if os.path.isfile(p):
            img = bpy.data.images.load(p, check_existing=True)
            tn = nt.nodes.new('ShaderNodeTexImage')
            tn.image = img
            nt.links.new(tn.outputs['Color'], bsdf.inputs['Base Color'])
            if m['alpha'] in ('blend', 'test'):
                nt.links.new(tn.outputs['Alpha'], bsdf.inputs['Alpha'])
                try:
                    mat.surface_render_method = 'BLENDED' if m['alpha'] == 'blend' else 'DITHERED'
                except Exception:
                    pass
                try:
                    mat.blend_method = 'BLEND' if m['alpha'] == 'blend' else 'CLIP'
                except Exception:
                    pass
    mat.use_backface_culling = False
    cache[key] = mat
    return mat


def build_char(name, index):
    d = pickle.load(open(os.path.join(CF_DIR, 'work', name, 'panel.pkl'), 'rb'))
    coll = bpy.data.collections.get('CharPose') or bpy.data.collections.new('CharPose')
    if coll.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(coll)
    # ---- armature
    bones = d['bones']
    n = len(bones)
    Rw, tw = [None] * n, [None] * n
    for i, b in enumerate(bones):                       # glTF world rest (parents come first? not guaranteed)
        pass
    done = [False] * n

    def world(i):
        if done[i]:
            return
        b = bones[i]
        R = q2mat(b['q'])
        t = np.array(b['t'], dtype=np.float64)
        if b['parent'] >= 0:
            world(b['parent'])
            R, t = Rw[b['parent']] @ R, Rw[b['parent']] @ t + tw[b['parent']]
        Rw[i], tw[i], done[i] = R, t, True

    for i in range(n):
        world(i)
    arm = bpy.data.armatures.new('CP_%s_arm' % name)
    rig = bpy.data.objects.new('CP_%s' % name, arm)
    coll.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    ebs = []
    for i, b in enumerate(bones):
        eb = arm.edit_bones.new(b['name'])
        R = CM3 @ Rw[i] @ CM3.T
        t = CM3 @ tw[i] * S
        M = Matrix([[R[0][0], R[0][1], R[0][2], t[0]], [R[1][0], R[1][1], R[1][2], t[1]],
                    [R[2][0], R[2][1], R[2][2], t[2]], [0, 0, 0, 1]])
        eb.head = Vector(t)
        eb.tail = Vector(t) + Vector((M[0][1], M[1][1], M[2][1])) * 0.04
        # roll so that the bone matrix equals M
        eb.matrix = M
        ebs.append(eb)
    for i, b in enumerate(bones):
        if b['parent'] >= 0:
            ebs[i].parent = ebs[b['parent']]
    bpy.ops.object.mode_set(mode='OBJECT')
    rig.show_in_front = False
    arm.display_type = 'STICK'
    rig.hide_viewport = False
    # ---- meshes
    cache = {}
    for mi, m in enumerate(d['meshes']):
        pos = np.frombuffer(m['pos'], dtype=np.float32).reshape(-1, 3).astype(np.float64)
        pos = (pos @ CM3.T) * S
        uv = np.frombuffer(m['uv'], dtype=np.float32).reshape(-1, 2)
        idx = np.frombuffer(m['idx'], dtype=np.uint32).reshape(-1, 3)
        jj = np.frombuffer(m['jj'], dtype=np.uint16).reshape(-1, 4)
        ww = np.frombuffer(m['ww'], dtype=np.float32).reshape(-1, 4)
        me = bpy.data.meshes.new('CP_%s_%s' % (name, m['mat']))
        me.vertices.add(len(pos))
        me.vertices.foreach_set('co', pos.astype(np.float32).ravel())
        me.loops.add(len(idx) * 3)
        me.polygons.add(len(idx))
        me.loops.foreach_set('vertex_index', idx.ravel().astype(np.int32))
        me.polygons.foreach_set('loop_start', np.arange(0, len(idx) * 3, 3, dtype=np.int32))
        me.polygons.foreach_set('loop_total', np.full(len(idx), 3, dtype=np.int32))
        me.update()
        ua = me.uv_layers.new(name='UVMap')
        luv = uv[idx.ravel()].copy()
        luv[:, 1] = 1.0 - luv[:, 1]
        ua.data.foreach_set('uv', luv.astype(np.float32).ravel())
        me.polygons.foreach_set('use_smooth', np.ones(len(idx), dtype=bool))
        ob = bpy.data.objects.new('CP_%s_%s' % (name, m['mat']), me)
        coll.objects.link(ob)
        ob.parent = rig
        me.materials.append(_material('CP_' + name, m, d['pmxdir'], cache))
        groups = {}
        for jname in m['jn']:
            groups[jname] = ob.vertex_groups.new(name=jname)
        for k in range(4):
            for j in np.unique(jj[:, k]):
                sel = np.nonzero((jj[:, k] == j) & (ww[:, k] > 1e-5))[0]
                for vi in sel:
                    groups[m['jn'][j]].add([int(vi)], float(ww[vi, k]), 'ADD')
        mod = ob.modifiers.new('Armature', 'ARMATURE')
        mod.object = rig
    rig.location = (0, index * SPACING, 0)
    return rig, d


def charpanel_build(names, cf_dir=None):
    global CF_DIR
    CF_DIR = cf_dir or CF_DIR or os.path.join(paths.TOOLS, 'CharForge')
    for o in list(bpy.data.objects):          # previous build (STATE is lost when the script is exec'd again)
        if o.name.startswith('CP_') and o.name not in ('CP_floor', 'CP_sun', 'CP_cam'):
            bpy.data.objects.remove(o, do_unlink=True)
    STATE['chars'].clear()
    for i, nm in enumerate(names):
        rig, d = build_char(nm, i)
        STATE['chars'][nm] = {'rig': rig, 'data': d, 'cache': {}, 'idx': i}
    _scene_setup()
    bpy.context.scene['cp_focus'] = 'ALL'
    bpy.context.scene['cp_cam'] = 'FRONT'
    play_anim(_first_anim(), play=False)
    return list(STATE['chars'])


def _clear(nm):
    c = STATE['chars'].get(nm)
    if not c:
        return
    rig = c['rig']
    for o in list(rig.children):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.objects.remove(rig, do_unlink=True)


def _scene_setup():
    sc = bpy.context.scene
    sc.render.fps = 30
    sc.render.fps_base = 1.0
    if bpy.data.objects.get('CP_floor') is None:
        bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0))
        fl = bpy.context.active_object
        fl.name = 'CP_floor'
        fl.scale = (12, 12, 1)
        m = bpy.data.materials.new('CP_floor_mat')
        m.use_nodes = True
        bs = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        bs.inputs['Base Color'].default_value = (0.35, 0.37, 0.40, 1)
        bs.inputs['Roughness'].default_value = 0.9
        fl.data.materials.append(m)
    if bpy.data.objects.get('CP_sun') is None:
        ld = bpy.data.lights.new('CP_sun', 'SUN')
        ld.energy = 3.0
        lo = bpy.data.objects.new('CP_sun', ld)
        bpy.context.scene.collection.objects.link(lo)
        lo.rotation_euler = (math.radians(50), math.radians(10), math.radians(35))
    w = sc.world or bpy.data.worlds.new('CP_world')
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    bg = nt.nodes.new('ShaderNodeBackground')
    wo = nt.nodes.new('ShaderNodeOutputWorld')
    bg.inputs['Color'].default_value = (0.6, 0.65, 0.72, 1)
    bg.inputs['Strength'].default_value = 0.8
    nt.links.new(bg.outputs[0], wo.inputs[0])
    _install_handler()


# ----------------------------------------------------------------------------- animation
def _basis(c, key):
    """per-bone basis arrays for animation `key` of character c: {bone: (quat wxyz (n,4), loc (n,3))} cached"""
    if key in c['cache']:
        return c['cache'][key]
    A = c['data']['anims'][key]
    n = A['frames']
    out = {}
    for b in c['data']['bones']:
        nm = b['name']
        q0 = np.array(b['q'], dtype=np.float64)
        t0 = np.array(b['t'], dtype=np.float64)
        tr = A['bones'].get(nm)
        q = np.tile(q0, (n, 1)) if not tr or tr[0] is None else np.frombuffer(tr[0], dtype=np.float32).reshape(-1, 4).astype(np.float64)
        t = np.tile(t0, (n, 1)) if not tr or tr[1] is None else t0 + np.frombuffer(tr[1], dtype=np.float32).reshape(-1, 3)
        q = q / np.linalg.norm(q, axis=1, keepdims=True)
        bq = qmul(np.tile(qconj(q0), (n, 1)), q)
        bl = qrot_vec(np.tile(qconj(q0), (n, 1)), t - t0)
        # conjugate by the axis swap (x,y,z)->(x,-z,y), scale to metres
        bq[:, :3] = bq[:, :3] @ CM3.T
        bl = (bl @ CM3.T) * S
        out[nm] = (np.stack((bq[:, 3], bq[:, 0], bq[:, 1], bq[:, 2]), axis=1), bl)
    c['cache'][key] = out
    return out


def apply_frame(scene):
    key = STATE.get('anim')
    if not key:
        return
    for nm, c in STATE['chars'].items():
        rig = c['rig']
        if rig.hide_get() or key not in c['data']['anims']:
            continue
        B = _basis(c, key)
        n = c['data']['anims'][key]['frames']
        f = (scene.frame_current - scene.frame_start) % n
        pb = rig.pose.bones
        for bn, (q, l) in B.items():
            p = pb.get(bn)
            if p is None:
                continue
            p.rotation_mode = 'QUATERNION'
            p.rotation_quaternion = q[f]
            p.location = l[f]


def on_frame(scene, depsgraph=None):
    try:
        apply_frame(scene)
        _tour_tick(scene)
    except Exception as e:          # never break playback
        STATE['err'] = repr(e)


def _install_handler():
    hs = bpy.app.handlers.frame_change_pre
    for h in list(hs):
        if getattr(h, '__name__', '') == 'on_frame' and getattr(h, '__module__', '') == 'charpanel_mod':
            hs.remove(h)
    on_frame.__module__ = 'charpanel_mod'
    hs.append(on_frame)


def _first_anim():
    for c in STATE['chars'].values():
        for title, key, label in c['data']['order']:
            return key


def play_anim(key, play=True):
    sc = bpy.context.scene
    STATE['anim'] = key
    n = max((c['data']['anims'][key]['frames'] for c in STATE['chars'].values() if key in c['data']['anims']),
            default=1)
    sc.frame_start, sc.frame_end = 0, n - 1
    sc.frame_set(0)
    apply_frame(sc)
    update_view()
    try:
        scr = bpy.context.screen
        if scr is not None:
            if play and not scr.is_animation_playing:
                bpy.ops.screen.animation_play()
            elif not play and scr.is_animation_playing:
                bpy.ops.screen.animation_cancel(restore_frame=False)
    except Exception:
        pass


def _tour_tick(scene):
    t = STATE.get('tour')
    if not t or scene.frame_current < scene.frame_end:
        return
    cur = STATE.get('anim')
    if cur in t:
        i = t.index(cur)
        STATE['loops'] += 1
        if STATE['loops'] >= 2:
            STATE['loops'] = 0
            if i + 1 < len(t):
                bpy.app.timers.register(lambda k=t[i + 1]: (play_anim(k), None)[1], first_interval=0.05)
            else:
                STATE['tour'] = []


# ----------------------------------------------------------------------------- focus / cameras
def update_view():
    sc = bpy.context.scene
    focus = sc.get('cp_focus', 'ALL')
    for nm, c in STATE['chars'].items():
        vis = focus in ('ALL', nm)
        c['rig'].hide_set(not vis)
        c['rig'].hide_render = not vis
        for o in c['rig'].children:
            o.hide_set(not vis)
            o.hide_render = not vis
    update_camera()


def _targets():
    sc = bpy.context.scene
    focus = sc.get('cp_focus', 'ALL')
    rs = [c['rig'] for nm, c in STATE['chars'].items() if focus in ('ALL', nm)]
    return rs


def update_camera():
    sc = bpy.context.scene
    rs = _targets()
    if not rs:
        return
    kind = sc.get('cp_cam', 'FRONT')
    ys = [r.location.y for r in rs]
    cy = (min(ys) + max(ys)) / 2
    width = (max(ys) - min(ys)) + 1.2
    cam = bpy.data.objects.get('CP_cam')
    if cam is None:
        cd = bpy.data.cameras.new('CP_cam')
        cam = bpy.data.objects.new('CP_cam', cd)
        bpy.context.scene.collection.objects.link(cam)
    cd = cam.data
    cd.clip_start, cd.clip_end = 0.05, 100
    cd.type = 'PERSP'
    cd.sensor_fit = 'AUTO'
    cd.lens = 50
    h = sc.get('cp_h', 0.95)
    if kind == 'CLOSE':
        tgt = Vector((0, cy, 1.25))
        pos = tgt + Vector((2.2, 0, 0.1))
        cd.lens = 70
    elif kind == 'FRONT':
        tgt = Vector((0, cy, h))
        dist = max(3.4, width * 2.0)
        pos = tgt + Vector((dist, 0, 0.2))
        cd.lens = 50
    elif kind == 'BACK':
        tgt = Vector((0, cy, h))
        pos = tgt + Vector((-max(3.4, width * 2.0), 0, 0.2))
    elif kind == 'SIDE':
        tgt = Vector((0, cy, h))
        pos = tgt + Vector((0, -max(3.4, width * 2.0) if len(rs) == 1 else -9.0, 0.2))
    else:
        tgt = Vector((0, cy, h))
        d = max(4.6, width * 1.8)
        pos = tgt + Vector((d * 0.8, -d * 0.7, 0.9))
    cam.location = pos
    cam.rotation_euler = (tgt - pos).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = cam
    for win in bpy.context.window_manager.windows:
        for a in win.screen.areas:
            if a.type == 'VIEW_3D':
                r3 = a.spaces[0].region_3d
                if r3 is not None:
                    r3.view_perspective = 'CAMERA'
                a.spaces[0].shading.type = 'MATERIAL'


# ----------------------------------------------------------------------------- UI
class CP_OT_anim(bpy.types.Operator):
    bl_idname = 'charpose.anim'
    bl_label = 'Play'
    key: bpy.props.StringProperty()

    def execute(self, ctx):
        STATE['tour'] = []
        play_anim(self.key)
        return {'FINISHED'}


class CP_OT_focus(bpy.types.Operator):
    bl_idname = 'charpose.focus'
    bl_label = 'Focus'
    who: bpy.props.StringProperty()

    def execute(self, ctx):
        ctx.scene['cp_focus'] = self.who
        update_view()
        apply_frame(ctx.scene)
        return {'FINISHED'}


class CP_OT_cam(bpy.types.Operator):
    bl_idname = 'charpose.cam'
    bl_label = 'Camera'
    cam: bpy.props.StringProperty()

    def execute(self, ctx):
        ctx.scene['cp_cam'] = self.cam
        update_camera()
        return {'FINISHED'}


class CP_OT_speed(bpy.types.Operator):
    bl_idname = 'charpose.speed'
    bl_label = 'Speed'
    speed: bpy.props.FloatProperty()

    def execute(self, ctx):
        ctx.scene.render.fps = 30
        ctx.scene.render.fps_base = 1.0 / self.speed
        ctx.scene['cp_speed'] = self.speed
        return {'FINISHED'}


class CP_OT_playpause(bpy.types.Operator):
    bl_idname = 'charpose.playpause'
    bl_label = 'Play / pause'

    def execute(self, ctx):
        bpy.ops.screen.animation_play()
        return {'FINISHED'}


class CP_OT_tour(bpy.types.Operator):
    bl_idname = 'charpose.tour'
    bl_label = 'Play all'

    def execute(self, ctx):
        c = next(iter(STATE['chars'].values()))
        order = [k for _, k, _ in c['data']['order']]
        STATE['tour'], STATE['loops'] = order, 0
        play_anim(order[0])
        return {'FINISHED'}


class CP_PT_panel(bpy.types.Panel):
    bl_label = 'Character action demo'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = TAB

    def draw(self, ctx):
        L = self.layout
        sc = ctx.scene
        if not STATE['chars']:
            L.label(text='charpanel_build([...]) not run')
            return
        focus = sc.get('cp_focus', 'ALL')
        row = L.row(align=True)
        row.operator('charpose.focus', text='All', depress=(focus == 'ALL')).who = 'ALL'
        for nm, c in STATE['chars'].items():
            short = nm.split('_', 1)[-1]
            row.operator('charpose.focus', text=short, depress=(focus == nm)).who = nm
        cam = sc.get('cp_cam', 'FRONT')
        row = L.row(align=True)
        for k in CAMS:
            row.operator('charpose.cam', text=CAM_LABEL[k], depress=(cam == k)).cam = k
        row = L.row(align=True)
        spd = sc.get('cp_speed', 1.0)
        for s, t in ((1.0, '1x'), (0.5, '0.5x'), (0.25, '0.25x')):
            row.operator('charpose.speed', text=t, depress=(abs(spd - s) < 1e-6)).speed = s
        row = L.row(align=True)
        row.operator('charpose.playpause', text='Play / pause', icon='PLAY')
        row.operator('charpose.tour', text='Play all (x2 each)', icon='SEQUENCE')
        cur = STATE.get('anim')
        if cur:
            c0 = next(iter(STATE['chars'].values()))
            A = c0['data']['anims'].get(cur)
            if A:
                L.label(text='%s: %d frames, %.2f s' % (cur, A['frames'], A['frames'] / 30.0))
        L.separator()
        c0 = next(iter(STATE['chars'].values()))
        groups = {}
        for title, key, label in c0['data']['order']:
            groups.setdefault(title, []).append((key, label))
        for title, items in groups.items():
            box = L.box()
            box.label(text=title)
            col = box.column(align=True)
            for key, label in items:
                col.operator('charpose.anim', text=label, depress=(key == cur)).key = key


CLASSES = (CP_OT_anim, CP_OT_focus, CP_OT_cam, CP_OT_speed, CP_OT_playpause, CP_OT_tour, CP_PT_panel)


def register():
    for c in CLASSES:
        try:
            bpy.utils.unregister_class(getattr(bpy.types, c.__name__))
        except Exception:
            pass
        bpy.utils.register_class(c)
    _install_handler()


register()
