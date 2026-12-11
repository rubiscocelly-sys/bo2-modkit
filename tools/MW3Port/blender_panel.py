"""N-panel tab "MW3Port" (v2, 2026-11-19): animation demo panel, reusable for every MW3 weapon port.

What it does
  * lists the guns in the scene (one MW3Rig_<gun> each); the selected gun's objects are shown, the others hidden
  * lists the selected gun's animations in groups (base / sprint / crawl / optics / select-fire / grip / other);
    click one -> action, frame range, camera, attachment visibility are set and playback starts (looping)
  * cameras (buttons): First person (the real game view, cg_fov 65 vertical 51.1 deg, follows tag_camera),
    Side (orthographic, fixed in world), Top, 3/4 rear.  The 3D view is switched to camera view automatically.
  * playback speed 1x / 0.5x / 0.25x, pause/play, "play all" tour (every animation once, in order)
  * attachment preview objects att_* (blender_attach.py) are shown automatically for optic actions
    (reflex / eotech(holo) / rangefinder / mms); everything else shows no optic. "All attachments" toggle.
  * MW3 reference arms (green) and BO2 arms on/off, a one-line info text (frames, seconds).

Load:  exec(open(r'<MW3Port>\\blender_panel.py', encoding='utf-8').read())   (blender_build.py also does it)
It is registered as a text block with use_module so it comes back when the .blend is reopened.
"""
import math

import bpy
from mathutils import Matrix, Vector

TAB = 'MW3Port'
FP_ANGLE = 0.8919                      # vertical FOV = cg_fov 65 at 4:3
R_CAM = Matrix(((0, 0, -1, 0), (-1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # bone axes -> camera axes (as blender_build)
CAMS = ('FP', 'SIDE', 'TOP', 'REAR')
CAM_LABEL = {'FP': 'First person', 'SIDE': 'Side', 'TOP': 'Top', 'REAR': '3/4 rear'}
OPTIC_KEYS = {'reflex': 'reflex', 'eotech': 'holo', 'holo': 'holo', 'rangefinder': 'rangefinder', 'mms': 'mms',
              'acog': 'acog', 'ir': 'ir', 'vzoom': 'vzoom', 'rmr': 'dualoptic', 'dualoptic': 'dualoptic'}

GROUPS = (
    ('Base', ('idle', 'fire', 'ads_fire', 'reload', 'reload_empty', 'first_time_pullout', 'pullout',
              'pullout_quick', 'putaway', 'putaway_quick', 'ads_up', 'ads_down')),
    ('Sprint', ('sprint_',)),
    ('Crawl', ('crawl_', 'dtp_')),
    ('Optics ADS', ('reflex_', 'eotech_', 'holo_', 'rangefinder_', 'mms_', 'acog_', 'ir_', 'vzoom_', 'dualoptic', 'rmr_')),
    ('Select fire', ('select_fire',)),
    ('Grip', ('grip_',)),
)


# ----------------------------------------------------------------------------- helpers
def rigs():
    return sorted((o for o in bpy.data.objects if o.name.startswith('MW3Rig_') and o.type == 'ARMATURE'),
                  key=lambda o: o.name)


def gun_of(rig):
    return rig.name[len('MW3Rig_'):]


def cur_rig():
    sc = bpy.context.scene
    name = sc.get('mw3port_gun')
    r = bpy.data.objects.get('MW3Rig_' + name) if name else None
    if r is None:
        rs = rigs()
        r = rs[0] if rs else None
        if r is not None:
            sc['mw3port_gun'] = gun_of(r)
    return r


def gun_actions(rig):
    pre = gun_of(rig) + '_'
    out = []
    for a in bpy.data.actions:
        if a.get('mw3port_anim') is None and not a.name.startswith(pre):
            continue
        if not a.name.startswith(pre):
            continue
        out.append(a)
    return out


def short(a, rig):
    return a.name[len(gun_of(rig)) + 1:]


def group_of(nm):
    for title, keys in GROUPS:
        for k in keys:
            if (k.endswith('_') or k in ('dualoptic', 'select_fire')) and nm.startswith(k):
                return title
            if nm == k:
                return title
    return 'Other'


def children(rig):
    return [o for o in bpy.data.objects if o.parent == rig]


def optic_of(nm):
    for k, v in OPTIC_KEYS.items():
        if nm.startswith(k + '_') or nm.startswith(k):
            return v
    return None


# ----------------------------------------------------------------------------- cameras
def _cam(rig, kind):
    name = 'MW3Demo_%s_%s' % (kind, gun_of(rig))
    c = bpy.data.objects.get(name)
    if c is None:
        cd = bpy.data.cameras.new(name)
        c = bpy.data.objects.new(name, cd)
        coll = rig.users_collection[0] if rig.users_collection else bpy.context.scene.collection
        coll.objects.link(c)
    cd = c.data
    cd.clip_start, cd.clip_end = 0.5, 2000
    if kind == 'FP':
        cd.type = 'PERSP'
        cd.sensor_fit = 'VERTICAL'
        cd.angle = FP_ANGLE
    elif kind in ('SIDE', 'TOP'):
        cd.type = 'ORTHO'
        cd.ortho_scale = 42
        cd.sensor_fit = 'AUTO'
    else:
        cd.type = 'PERSP'
        cd.lens = 40
        cd.sensor_fit = 'AUTO'
    return c


def _gun_center(rig):
    b = rig.data.bones.get('j_gun')
    p = (rig.matrix_world @ b.matrix_local).translation if b else Vector((0, 0, 0))
    return p + Vector((3, 0, 0))


def update_camera(rig=None):
    """place the demo cameras for the current frame (FP follows tag_camera; others are fixed in world)"""
    rig = rig or cur_rig()
    if rig is None:
        return
    kind = bpy.context.scene.get('mw3port_cam', 'FP')
    c = _cam(rig, kind)
    if kind == 'FP':
        pb = rig.pose.bones.get('tag_camera')
        if pb is not None:
            c.matrix_world = rig.matrix_world @ pb.matrix @ R_CAM
    else:
        ctr = _gun_center(rig)
        if kind == 'SIDE':
            c.location = ctr + Vector((0, -60, 1))
            c.rotation_euler = (math.radians(90), 0, 0)
        elif kind == 'TOP':
            c.location = ctr + Vector((0, 0, 60))
            c.rotation_euler = (0, 0, 0)          # looks down, image right = +X (gun forward), up = +Y (left)
        else:
            pos = ctr + Vector((-34, -30, 20))
            c.location = pos
            d = ctr - pos
            c.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = c


def show_camera_view():
    for win in bpy.context.window_manager.windows:
        for a in win.screen.areas:
            if a.type == 'VIEW_3D':
                r3 = a.spaces[0].region_3d
                if r3 is not None:
                    r3.view_perspective = 'CAMERA'
                a.spaces[0].shading.color_type = 'OBJECT'


def on_frame(scene, depsgraph=None):
    try:
        if scene.get('mw3port_cam', 'FP') == 'FP':
            update_camera()
        _tour_tick(scene)
    except Exception:
        pass


def _install_handler():
    hs = bpy.app.handlers.frame_change_post
    for h in list(hs):
        if getattr(h, '__name__', '') == 'on_frame' and getattr(h, '__module__', '').startswith('mw3port'):
            hs.remove(h)
    on_frame.__module__ = 'mw3port_panel'
    hs.append(on_frame)


# ----------------------------------------------------------------------------- actions / visibility
IRON_GROUPS = ('tag_sight_on', 'tag_sights')


def _ironsight_mask(gun_obj, hide):
    """Hide the iron sight / carry handle geometry (vertex group on tag_sight_on) with a Mask modifier."""
    vg = next((v.name for v in gun_obj.vertex_groups if v.name in IRON_GROUPS), None)
    if vg is None:
        return
    m = gun_obj.modifiers.get('MW3_hide_ironsight')
    if m is None:
        m = gun_obj.modifiers.new('MW3_hide_ironsight', 'MASK')
        m.mode = 'VERTEX_GROUP'
        m.vertex_group = vg
        m.invert_vertex_group = True            # keep everything that is NOT in the sight group
        try:
            gun_obj.modifiers.move(len(gun_obj.modifiers) - 1, 0)
        except Exception:
            pass
    m.show_viewport = bool(hide)
    m.show_render = bool(hide)


def apply_visibility(rig, nm=None):
    sc = bpy.context.scene
    show_all_att = bool(sc.get('mw3port_all_att', False))
    bo2_arms = bool(sc.get('mw3port_bo2_arms', True))
    mw3_arms = bool(sc.get('mw3port_mw3_arms', False))
    want = optic_of(nm) if nm else None
    want_grip = bool(nm and nm.startswith('grip_'))
    iron_mode = sc.get('mw3port_iron', 'auto')          # auto: hidden while an optic action plays
    hide_iron = (iron_mode == 'hide') or (iron_mode == 'auto' and want is not None)
    for r in rigs():
        mine = (r == rig)
        r.hide_set(not mine)
        for o in children(r):
            if o.name.startswith('arms_'):
                vis = mine and (mw3_arms if o.name.startswith('arms_mw3') else bo2_arms)
            elif o.name.startswith('att_'):
                base = o.name.split('.')[0][4:]
                vis = mine and (show_all_att or base == want or (want_grip and base == 'grip'))
            elif o.name.startswith('scope_'):
                vis = mine and not hide_iron
            else:
                vis = mine
                if mine and o.name.startswith('gun_'):
                    _ironsight_mask(o, hide_iron)
            o.hide_viewport = False                   # scripts may have left these on; the eye icon is what we drive
            o.hide_set(not vis)
            o.hide_render = not vis


def play_action(name, play=True):
    rig = cur_rig()
    a = bpy.data.actions.get(name)
    if not (rig and a):
        return
    if rig.animation_data is None:
        rig.animation_data_create()
    rig.animation_data.action = a
    try:
        rig.animation_data.action_slot = a.slots[0]
    except Exception:
        pass
    sc = bpy.context.scene
    sc['mw3port_cur'] = a.name
    sc.frame_start, sc.frame_end = int(a.frame_start), int(a.frame_end)
    sc.frame_set(sc.frame_start)
    apply_visibility(rig, short(a, rig))
    update_camera(rig)
    show_camera_view()
    if play and not bpy.context.screen.is_animation_playing:
        bpy.ops.screen.animation_play()
    elif not play and bpy.context.screen.is_animation_playing:
        bpy.ops.screen.animation_cancel(restore_frame=False)


# ----------------------------------------------------------------------------- tour (play all)
def _tour_tick(scene):
    t = scene.get('mw3port_tour')
    if not t or scene.frame_current < scene.frame_end:
        return
    t = list(t)
    cur = scene.get('mw3port_cur')
    if cur in t:
        i = t.index(cur)
        scene['mw3port_tour_loops'] = scene.get('mw3port_tour_loops', 0) + 1
        if scene['mw3port_tour_loops'] >= 2:           # each animation plays twice
            scene['mw3port_tour_loops'] = 0
            if i + 1 < len(t):
                bpy.app.timers.register(lambda n=t[i + 1]: (play_action(n), None)[1], first_interval=0.05)
            else:
                scene['mw3port_tour'] = []


class MW3PORT_OT_use(bpy.types.Operator):
    bl_idname = 'mw3port.use_action'
    bl_label = 'Play animation'
    action: bpy.props.StringProperty()

    def execute(self, ctx):
        ctx.scene['mw3port_tour'] = []
        play_action(self.action)
        return {'FINISHED'}


class MW3PORT_OT_gun(bpy.types.Operator):
    bl_idname = 'mw3port.select_gun'
    bl_label = 'Select gun'
    gun: bpy.props.StringProperty()

    def execute(self, ctx):
        ctx.scene['mw3port_gun'] = self.gun
        rig = cur_rig()
        acts = sorted(gun_actions(rig), key=lambda a: a.name)
        first = next((a for a in acts if short(a, rig) == 'idle'), acts[0] if acts else None)
        if first:
            play_action(first.name, play=False)
        return {'FINISHED'}


class MW3PORT_OT_cam(bpy.types.Operator):
    bl_idname = 'mw3port.set_camera'
    bl_label = 'Camera'
    cam: bpy.props.StringProperty()

    def execute(self, ctx):
        ctx.scene['mw3port_cam'] = self.cam
        rig = cur_rig()
        if rig:
            update_camera(rig)
            show_camera_view()
        return {'FINISHED'}


class MW3PORT_OT_speed(bpy.types.Operator):
    bl_idname = 'mw3port.set_speed'
    bl_label = 'Speed'
    speed: bpy.props.FloatProperty()

    def execute(self, ctx):
        ctx.scene.render.fps = 30
        ctx.scene.render.fps_base = 1.0 / self.speed
        ctx.scene['mw3port_speed'] = self.speed
        return {'FINISHED'}


class MW3PORT_OT_playpause(bpy.types.Operator):
    bl_idname = 'mw3port.playpause'
    bl_label = 'Play / pause'

    def execute(self, ctx):
        bpy.ops.screen.animation_play()
        return {'FINISHED'}


class MW3PORT_OT_tour(bpy.types.Operator):
    bl_idname = 'mw3port.tour'
    bl_label = 'Play all'

    def execute(self, ctx):
        rig = cur_rig()
        acts = [a for a in gun_actions(rig)]
        order = []
        for title, _ in GROUPS + (('Other', ()),):
            order += sorted((a.name for a in acts if group_of(short(a, rig)) == title))
        ctx.scene['mw3port_tour'] = order
        ctx.scene['mw3port_tour_loops'] = 0
        if order:
            play_action(order[0])
        return {'FINISHED'}


class MW3PORT_OT_toggle(bpy.types.Operator):
    bl_idname = 'mw3port.toggle'
    bl_label = 'Toggle'
    what: bpy.props.StringProperty()

    def execute(self, ctx):
        rig = cur_rig()
        if self.what == 'all_att':
            ctx.scene['mw3port_all_att'] = not ctx.scene.get('mw3port_all_att', False)
            apply_visibility(rig, short(bpy.data.actions[ctx.scene['mw3port_cur']], rig)
                             if ctx.scene.get('mw3port_cur') in bpy.data.actions else None)
        elif self.what == 'iron':
            order = ('auto', 'show', 'hide')
            cur = ctx.scene.get('mw3port_iron', 'auto')
            ctx.scene['mw3port_iron'] = order[(order.index(cur) + 1) % 3]
            _refresh(ctx, rig)
        else:
            prop = {'mw3_arms': ('mw3port_mw3_arms', False), 'bo2_arms': ('mw3port_bo2_arms', True)}[self.what]
            ctx.scene[prop[0]] = not ctx.scene.get(prop[0], prop[1])
            _refresh(ctx, rig)
        return {'FINISHED'}


def _refresh(ctx, rig):
    cur = ctx.scene.get('mw3port_cur')
    apply_visibility(rig, short(bpy.data.actions[cur], rig) if cur in bpy.data.actions else None)


class MW3PORT_PT_panel(bpy.types.Panel):
    bl_label = 'MW3 Port demo'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = TAB

    def draw(self, ctx):
        L = self.layout
        sc = ctx.scene
        rig = cur_rig()
        if rig is None:
            L.label(text='No MW3Rig_* in the scene')
            return
        rs = rigs()
        if len(rs) > 1:
            row = L.row(align=True)
            for r in rs:
                op = row.operator('mw3port.select_gun', text=gun_of(r), depress=(r == rig))
                op.gun = gun_of(r)
        else:
            L.label(text='Gun: ' + gun_of(rig))
        # camera / speed / transport
        row = L.row(align=True)
        cam = sc.get('mw3port_cam', 'FP')
        for k in CAMS:
            op = row.operator('mw3port.set_camera', text=CAM_LABEL[k], depress=(cam == k))
            op.cam = k
        row = L.row(align=True)
        spd = sc.get('mw3port_speed', 1.0)
        for s, t in ((1.0, '1x'), (0.5, '0.5x'), (0.25, '0.25x')):
            op = row.operator('mw3port.set_speed', text=t, depress=(abs(spd - s) < 1e-6))
            op.speed = s
        row = L.row(align=True)
        row.operator('mw3port.playpause', text='Play / pause', icon='PLAY')
        row.operator('mw3port.tour', text='Play all (x2 each)', icon='SEQUENCE')
        cur = sc.get('mw3port_cur', '')
        a = bpy.data.actions.get(cur)
        if a:
            n = int(a.frame_end - a.frame_start) + 1
            L.label(text='%s: %d frames, %.2f s @30fps' % (short(a, rig), n, n / 30.0))
        L.separator()
        # animation list, grouped
        acts = sorted(gun_actions(rig), key=lambda a: a.name)
        groups = {}
        for a in acts:
            groups.setdefault(group_of(short(a, rig)), []).append(a)
        for title in [g[0] for g in GROUPS] + ['Other']:
            if title not in groups:
                continue
            box = L.box()
            box.label(text=title)
            col = box.column(align=True)
            for a in groups[title]:
                op = col.operator('mw3port.use_action', text=short(a, rig), depress=(a.name == cur))
                op.action = a.name
        L.separator()
        row = L.row(align=True)
        row.operator('mw3port.toggle', text='MW3 arms (green)', depress=bool(sc.get('mw3port_mw3_arms', False))).what = 'mw3_arms'
        row.operator('mw3port.toggle', text='BO2 arms', depress=bool(sc.get('mw3port_bo2_arms', True))).what = 'bo2_arms'
        L.operator('mw3port.toggle', text='Iron sight: %s (click to cycle auto/show/hide)' % sc.get('mw3port_iron', 'auto')).what = 'iron'
        L.operator('mw3port.toggle', text='All attachments on/off').what = 'all_att'


CLASSES = (MW3PORT_OT_use, MW3PORT_OT_gun, MW3PORT_OT_cam, MW3PORT_OT_speed, MW3PORT_OT_playpause,
           MW3PORT_OT_tour, MW3PORT_OT_toggle, MW3PORT_PT_panel)
OLD = ('MW3PORT_OT_ghost',)


def register():
    for n in OLD:
        try:
            bpy.utils.unregister_class(getattr(bpy.types, n))
        except Exception:
            pass
    for c in CLASSES:
        try:
            bpy.utils.unregister_class(getattr(bpy.types, c.__name__))
        except Exception:
            pass
        bpy.utils.register_class(c)
    _install_handler()


register()
