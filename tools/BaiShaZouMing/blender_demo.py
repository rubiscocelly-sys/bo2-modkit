"""Blender demo of the BaiShaZouMing_mp first-person animations (data from demo_export.py).

In Blender:  exec(open(r'<BO2_TOOLS>\\BaiShaZouMing\\blender_demo.py').read()); bszm_build()
Builds collection BaiShaZouMing_Demo (armature + hands / gun / mag, first-person camera at tag_camera, side camera)
and the N-panel tab "BaiShaZouMing": one button per animation (plays it), speed, camera, second-mag highlight.
Scene units: the armature object is scaled 0.0254 (data in COD inches, X forward, Y left, Z up).
"""
import json, math, os, sys
import bpy
from mathutils import Matrix, Quaternion

try:
    _HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    _HERE = None
_TOOLS = os.path.dirname(_HERE) if _HERE else os.environ.get('BO2_TOOLS', '')
if _TOOLS and _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)
import paths
GAME = paths.GAME
BSZM_DIR = os.path.join(paths.TOOLS, 'BaiShaZouMing')
BSZM_SNOW = os.path.join(paths.MATERIAL, 'Snowbreak_WeaponSkins', 'Wp05a_Skin50006_白纱奏鸣', 'orig', 'Game', 'Content',
                         'Characters', 'Weapon', 'wp05a_skin06')
BSZM_COL = 'BaiShaZouMing_Demo'
BSZM_TEX = {'mc/mtl_bszm_body': 'wp05a_askin06_d.png', 'mc/mtl_bszm_mag': 'wp05a_magazineskin06_d.png'}
BSZM_RGB = {'mc/mtl_bszm_rds_base': (0.42, 0.29, 0.24), 'mc/mtl_bszm_rds_frame': (0.72, 0.17, 0.15),
            'mc/mtl_t6_attach_optic_reflex_lens': (0.25, 0.32, 0.35), 'mc/mtl_t6_attach_optic_reflex_reticle': (1.0, 0.1, 0.1),
            'mc/mtl_viewarm_usa_mp_seal6_longsleeve': (0.23, 0.24, 0.20), 'mc/mtl_viewarm_gen_datapad': (0.08, 0.08, 0.09),
            'mc/mtl_viewarm_watchglass': (0.1, 0.12, 0.14)}
HFOV = 2 * math.atan(math.tan(math.radians(32.5)) * 4 / 3)      # cg_fov 65 (4:3) at 16:9


def _srgb_lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _material(name):
    mname = 'BSZM_' + name.replace('mc/', '').replace('#', '_')
    m = bpy.data.materials.get(mname) or bpy.data.materials.new(mname)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bs = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(bs.outputs[0], out.inputs[0])
    base = name.split('#')[0]
    color_out = None
    if base == 'dot' or base.startswith('optic:'):
        low = base.lower()
        c = (0.14, 0.14, 0.15)
        if 'scope_inside' in low:
            c = (0.02, 0.02, 0.02)
        elif 'display' in low:
            c = (0.05, 0.25, 0.12)
        elif 'camo' in low:
            c = (0.22, 0.22, 0.21)
        BSZM_RGB[base] = (1.0, 0.1, 0.1) if base == 'dot' else c
    if base in BSZM_TEX and os.path.isfile(os.path.join(BSZM_SNOW, BSZM_TEX[base])):
        tx = nt.nodes.new('ShaderNodeTexImage')
        tx.image = bpy.data.images.load(os.path.join(BSZM_SNOW, BSZM_TEX[base]), check_existing=True)
        color_out = tx.outputs['Color']
    else:
        rgb = nt.nodes.new('ShaderNodeRGB')
        c = BSZM_RGB.get(base, (0.6, 0.6, 0.6))
        rgb.outputs[0].default_value = tuple(_srgb_lin(x) for x in c) + (1.0,)
        color_out = rgb.outputs[0]
    if name.endswith('#mag2'):
        # second magazine: optional orange tint (panel toggle drives the Mix factor)
        mix = nt.nodes.new('ShaderNodeMix')
        mix.data_type = 'RGBA'
        mix.name = 'BSZM_MAG2_MIX'
        mix.inputs['Factor'].default_value = 0.0
        mix.inputs['B'].default_value = (1.0, 0.35, 0.02, 1.0)
        nt.links.new(color_out, mix.inputs['A'])
        color_out = mix.outputs['Result']
    nt.links.new(color_out, bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = 0.45
    if 'reticle' in base or base == 'dot':
        bs.inputs['Emission Strength'].default_value = 8.0
        for k in ('Emission Color', 'Emission'):
            if k in bs.inputs:
                bs.inputs[k].default_value = (1.0, 0.05, 0.05, 1.0)
    if 'lens' in base:
        bs.inputs['Alpha'].default_value = 0.15
        try:
            m.surface_render_method = 'BLENDED'
        except Exception:
            pass
    return m


def bszm_build(json_path=None):
    data = json.load(open(json_path or os.path.join(BSZM_DIR, 'work', 'blender_demo.json')))
    sc = bpy.context.scene
    old = bpy.data.collections.get(BSZM_COL)
    if old:
        for o in list(old.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(old)
    for a in [a for a in bpy.data.actions if a.name.startswith('BSZM_')]:
        bpy.data.actions.remove(a)
    col = bpy.data.collections.new(BSZM_COL)
    sc.collection.children.link(col)
    # armature: parentless bones, rest = bind pose
    arm_d = bpy.data.armatures.new('BSZM_Rig')
    arm = bpy.data.objects.new('BSZM_Rig', arm_d)
    col.objects.link(arm)
    arm.scale = (0.0254,) * 3
    arm.show_in_front = False
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode='EDIT')
    for n, M in data['rest'].items():
        eb = arm_d.edit_bones.new(n)
        eb.length = 0.4
        m = Matrix(M)
        loc, rot, _ = m.decompose()
        eb.matrix = Matrix.Translation(loc) @ rot.to_matrix().to_4x4()
    bpy.ops.object.mode_set(mode='OBJECT')
    arm_d.display_type = 'STICK'
    arm.hide_set(True)
    # meshes
    for md in data['meshes']:
        me = bpy.data.meshes.new('BSZM_' + md['key'])
        me.from_pydata(md['verts'], [], md['faces'])
        uvl = me.uv_layers.new(name='UVMap')
        for poly in me.polygons:
            for li, vi in zip(poly.loop_indices, poly.vertices):
                uvl.data[li].uv = md['uvs'][vi]
        for mn in md['mats']:
            me.materials.append(_material(mn))
        me.polygons.foreach_set('material_index', md['fmat'])
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
        me.update()
        ob = bpy.data.objects.new('BSZM_' + md['key'], me)
        col.objects.link(ob)
        ob.parent = arm
        groups = {}
        for vi, inf in enumerate(md['weights']):
            for n, w in inf:
                g = groups.get(n) or ob.vertex_groups.new(name=n)
                groups[n] = g
                g.add([vi], w, 'REPLACE')
        mod = ob.modifiers.new('Armature', 'ARMATURE')
        mod.object = arm
    # actions
    for a in data['anims']:
        act = bpy.data.actions.new('BSZM_' + a['name'])
        act.use_fake_user = True
        act['bszm_group'] = a['group']
        act['bszm_xanim'] = a['xanim']
        act['bszm_frames'] = len(a['frames'])
        act['bszm_optic'] = a.get('optic', '')
        act['bszm_swap'] = a.get('swap') or ''
        fcs = {}
        bones = a['frames'][0].keys()
        n = len(a['frames'])
        arm.animation_data_create()
        slot = act.slots.new('OBJECT', 'BSZM_Rig')
        arm.animation_data.action = act
        arm.animation_data.action_slot = slot
        from bpy_extras.anim_utils import action_ensure_channelbag_for_slot
        cb = action_ensure_channelbag_for_slot(act, slot)
        for b in bones:
            dp = 'pose.bones["%s"]' % b
            for i in range(3):
                fcs[(b, 'l', i)] = cb.fcurves.new(dp + '.location', index=i)
            for i in range(4):
                fcs[(b, 'q', i)] = cb.fcurves.new(dp + '.rotation_quaternion', index=i)
        for b in bones:
            vals = [fr[b] for fr in a['frames']]
            for i in range(3):
                fc = fcs[(b, 'l', i)]
                fc.keyframe_points.add(n)
                fc.keyframe_points.foreach_set('co', [x for f, v in enumerate(vals) for x in (f + 1, v[i])])
                fc.keyframe_points.foreach_set('interpolation', [0] * n)    # CONSTANT: exact baked frames
            for i in range(4):
                fc = fcs[(b, 'q', i)]
                fc.keyframe_points.add(n)
                fc.keyframe_points.foreach_set('co', [x for f, v in enumerate(vals) for x in (f + 1, v[3 + i])])
                fc.keyframe_points.foreach_set('interpolation', [0] * n)
            for i in list(range(3)):
                fcs[(b, 'l', i)].update()
            for i in range(4):
                fcs[(b, 'q', i)].update()
    for pb in arm.pose.bones:
        pb.rotation_mode = 'QUATERNION'
    # cameras: first person (tag_camera = origin, looking +X) and a side view
    cam_d = bpy.data.cameras.new('BSZM_FP')
    cam_d.sensor_fit = 'HORIZONTAL'
    cam_d.angle = HFOV
    cam_d.clip_start = 0.01
    cam = bpy.data.objects.new('BSZM_Cam_FirstPerson', cam_d)
    col.objects.link(cam)
    cam.rotation_euler = (math.radians(90), 0, math.radians(-90))
    cam_d.show_composition_center = True
    cam_d.show_composition_thirds = False
    rc = data.get('rail_cam')
    if rc:
        from mathutils import Vector
        rd = bpy.data.cameras.new('BSZM_Rail')
        rd.lens = 50
        rd.clip_start = 0.01
        ro = bpy.data.objects.new('BSZM_Cam_Rail', rd)
        col.objects.link(ro)
        eye, tgt, up = (Vector(v) for v in (rc['eye'], rc['target'], rc['up']))
        ro.location = eye * 0.0254
        fwd = (tgt - eye).normalized()
        x = fwd.cross(up).normalized()
        y = x.cross(fwd)
        ro.matrix_world = Matrix(((x[0], y[0], -fwd[0], eye[0] * 0.0254), (x[1], y[1], -fwd[1], eye[1] * 0.0254),
                                  (x[2], y[2], -fwd[2], eye[2] * 0.0254), (0, 0, 0, 1)))
    side_d = bpy.data.cameras.new('BSZM_Side')
    side_d.lens = 50
    side = bpy.data.objects.new('BSZM_Cam_Side', side_d)
    col.objects.link(side)
    side.location = (0.35, 1.3, -0.12)
    side.rotation_euler = (math.radians(90), 0, math.radians(180))
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = 1600, 900
    sc.render.fps = data.get('fps', 30)
    sc.render.fps_base = 1.0
    if not any(o.type == 'LIGHT' for o in col.objects):
        for nm, rot, e in (('BSZM_Key', (math.radians(50), 0, math.radians(30)), 3.0),
                           ('BSZM_Fill', (math.radians(70), 0, math.radians(200)), 1.2)):
            ld = bpy.data.lights.new(nm, 'SUN')
            ld.energy = e
            lo = bpy.data.objects.new(nm, ld)
            lo.rotation_euler = rot
            col.objects.link(lo)
    bszm_register()
    bszm_play('idle', play=False)
    return arm


def _arm():
    return bpy.data.objects.get('BSZM_Rig')


def bszm_play(name, play=True):
    arm, act = _arm(), bpy.data.actions.get('BSZM_' + name)
    if not arm or not act:
        return
    sc = bpy.context.scene
    arm.animation_data.action = act
    arm.animation_data.action_slot = act.slots[0]
    sc.frame_start, sc.frame_end = 1, int(act['bszm_frames'])
    sc.frame_set(1)
    sc['bszm_current'] = name
    _optic_vis(sc)
    scr = bpy.context.screen
    if play and scr and not scr.is_animation_playing:
        bpy.ops.screen.animation_play()


def _optic_vis(sc):
    """built-in red dot unless an optic animation plays; Holo / Target Finder swap to their ADS model
    halfway through ADS up / down (approximation of the engine switch) and while aimed"""
    arm = _arm()
    act = arm.animation_data.action if arm and arm.animation_data else None
    optic = act.get('bszm_optic', '') if act else ''
    swap = act.get('bszm_swap', '') if act else ''
    n = int(act['bszm_frames']) if act else 1
    f = sc.frame_current
    ads = swap == 'held' or (swap == 'up' and f > n / 2) or (swap == 'down' and f <= n / 2)
    for o in bpy.data.objects:
        if not o.name.startswith('BSZM_optic'):
            continue
        k = o.name.split('_', 2)[2]
        has_ads = bpy.data.objects.get('BSZM_opticads_' + k) is not None
        if o.name.startswith('BSZM_opticads_'):
            show = k == optic and ads
        else:
            show = k == optic and not (ads and has_ads)
        o.hide_viewport = not show
        o.hide_render = not show
    gs = bpy.data.objects.get('BSZM_gun_sights')
    if gs:
        gs.hide_viewport = gs.hide_render = bool(optic)


def bszm_frame_handler(sc, *args):
    try:
        _optic_vis(sc)
    except Exception:
        pass


def _view_camera(cam_name):
    sc = bpy.context.scene
    sc.camera = bpy.data.objects.get(cam_name)
    for area in bpy.context.screen.areas if bpy.context.screen else []:
        if area.type == 'VIEW_3D':
            for sp in area.spaces:
                if sp.type == 'VIEW_3D':
                    sp.region_3d.view_perspective = 'CAMERA'
                    sp.shading.type = 'MATERIAL'


class BSZM_OT_play(bpy.types.Operator):
    bl_idname = 'bszm.play'
    bl_label = 'Play'
    anim: bpy.props.StringProperty()

    def execute(self, context):
        scr = context.screen
        if scr and scr.is_animation_playing:
            bpy.ops.screen.animation_cancel(restore_frame=False)
        bszm_play(self.anim)
        return {'FINISHED'}


class BSZM_OT_speed(bpy.types.Operator):
    bl_idname = 'bszm.speed'
    bl_label = 'Speed'
    factor: bpy.props.FloatProperty(default=1.0)

    def execute(self, context):
        context.scene.render.fps_base = 1.0 / self.factor
        return {'FINISHED'}


class BSZM_OT_cam(bpy.types.Operator):
    bl_idname = 'bszm.cam'
    bl_label = 'Camera'
    cam: bpy.props.StringProperty()

    def execute(self, context):
        _view_camera(self.cam)
        return {'FINISHED'}


class BSZM_OT_mag2(bpy.types.Operator):
    bl_idname = 'bszm.mag2'
    bl_label = 'Highlight second magazine'

    def execute(self, context):
        m = bpy.data.materials.get('BSZM_mtl_bszm_mag_mag2')
        if m:
            n = m.node_tree.nodes.get('BSZM_MAG2_MIX')
            n.inputs['Factor'].default_value = 0.0 if n.inputs['Factor'].default_value > 0.5 else 0.85
        return {'FINISHED'}


class BSZM_PT_panel(bpy.types.Panel):
    bl_label = 'BaiShaZouMing_mp'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'BaiShaZouMing'

    def draw(self, context):
        lay = self.layout
        sc = context.scene
        lay.label(text='Now: %s  (%d frames)' % (sc.get('bszm_current', '-'), sc.frame_end))
        r = lay.row(align=True)
        r.operator('bszm.cam', text='First person').cam = 'BSZM_Cam_FirstPerson'
        r.operator('bszm.cam', text='Side').cam = 'BSZM_Cam_Side'
        r.operator('bszm.cam', text='Rail close-up').cam = 'BSZM_Cam_Rail'
        r = lay.row(align=True)
        for f, t in ((1.0, '1x'), (0.5, '0.5x'), (0.25, '0.25x')):
            r.operator('bszm.speed', text=t).factor = f
        lay.operator('bszm.mag2', text='Highlight 2nd magazine (on/off)')
        groups = {}
        for a in bpy.data.actions:
            if a.name.startswith('BSZM_') and 'bszm_group' in a:
                groups.setdefault(a['bszm_group'], []).append(a)
        order = ['Idle / fire', 'Reload', 'Raise / drop', 'ADS', 'Sprint / crawl']
        for g in order:
            box = lay.box()
            box.label(text=g)
            col = box.column(align=True)
            for a in sorted(groups.get(g, []), key=lambda x: list(bpy.data.actions).index(x)):
                col.operator('bszm.play', text=a.name[5:]).anim = a.name[5:]
        acts = list(bpy.data.actions)
        optics = {}
        for a in sorted(groups.get('optic', []), key=lambda x: acts.index(x)):
            optics.setdefault(a.name[5:].split(': ')[0], []).append(a)
        lay.label(text='Optics (mount = idle pose; aimed = ADS end, dot = reticle centre)')
        for label, al in optics.items():
            box = lay.box()
            box.label(text=label)
            col = box.column(align=True)
            for a in al:
                col.operator('bszm.play', text=a.name[5:].split(': ', 1)[1]).anim = a.name[5:]


_BSZM_CLASSES = (BSZM_OT_play, BSZM_OT_speed, BSZM_OT_cam, BSZM_OT_mag2, BSZM_PT_panel)


def bszm_register():
    hs = bpy.app.handlers.frame_change_post
    for h in [h for h in hs if getattr(h, '__name__', '') == 'bszm_frame_handler']:
        hs.remove(h)
    hs.append(bszm_frame_handler)
    for c in _BSZM_CLASSES:
        try:
            bpy.utils.unregister_class(getattr(bpy.types, c.__name__))
        except Exception:
            pass
        bpy.utils.register_class(c)
