"""Blender (headless): render posed OBJs from pose.py as clay, full body + joint close-ups.
blender -b --factory-startup --python render_joints.py -- <out_dir> <a.obj> [<b.obj> ...]
Writes <out_dir>/<objname>__<view>.png. Views: body_front, body_side, elbow_le/ri, knee_le/ri
(close-ups look along the bend-plane normal, i.e. at the joint from the side it folds)."""
import bpy, bmesh, json, math, os, sys
from mathutils import Vector
from mathutils.geometry import intersect_point_line


def seg_dist(p, a, b):
    q, t = intersect_point_line(p, a, b)
    t = max(0.0, min(1.0, t))
    return (p - (a + (b - a) * t)).length


def limb_copy(sc, meshes, a, b, c, R, name):
    out = []
    for o in meshes:
        me = o.data.copy()
        bm = bmesh.new()
        bm.from_mesh(me)
        far = [v for v in bm.verts if min(seg_dist(v.co, a, b), seg_dist(v.co, b, c)) > R]
        bmesh.ops.delete(bm, geom=far, context='VERTS')
        if not bm.verts:
            bm.free()
            continue
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new(name + o.name, me)
        sc.collection.objects.link(ob)
        ob.hide_render = True
        out.append(ob)
    return out

argv = sys.argv[sys.argv.index('--') + 1:]
out_dir, objs = argv[0], argv[1:]
os.makedirs(out_dir, exist_ok=True)
RES = int(os.environ.get('JR_RES', '700'))


def B(p):  # glTF (Y up) -> Blender (Z up), same as the OBJ importer with forward -Z / up Y
    return Vector((p[0], -p[2], p[1]))


def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light = 'STUDIO'
    sh.color_type = 'SINGLE'
    sh.single_color = (0.75, 0.72, 0.68)
    sh.show_cavity = True
    sh.cavity_type = 'BOTH'
    sh.show_shadows = False
    sh.show_backface_culling = False
    sc.render.resolution_x = sc.render.resolution_y = RES
    sc.render.film_transparent = False
    sc.world = bpy.data.worlds.new('w')
    sc.world.color = (0.12, 0.12, 0.14)
    sc.display_settings.display_device = 'sRGB'
    return sc


def cam(sc, target, direction, ortho, up=Vector((0, 0, 1))):
    c = bpy.data.objects.get('cam')
    if c is None:
        c = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
        sc.collection.objects.link(c)
        sc.camera = c
    c.data.type = 'ORTHO'
    c.data.ortho_scale = ortho
    c.data.clip_start, c.data.clip_end = 0.1, 500
    d = direction.normalized()
    c.location = target + d * 120
    if abs(d.dot(up)) > 0.95:
        up = Vector((1, 0, 0))
    c.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    # roll so that 'up' is up
    q = (-d).to_track_quat('-Z', 'Y')
    c.rotation_euler = q.to_euler()
    yaxis = q @ Vector((0, 1, 0))
    want = (up - d * up.dot(d)).normalized()
    ang = math.atan2(yaxis.cross(want).dot(-d), yaxis.dot(want))
    c.rotation_euler = (q @ __import__('mathutils').Quaternion((0, 0, 1), -ang)).to_euler()


for path in objs:
    sc = setup()
    bpy.ops.wm.obj_import(filepath=path, forward_axis='NEGATIVE_Z', up_axis='Y')
    meshes = [o for o in sc.objects if o.type == 'MESH']
    for o in meshes:
        for p in o.data.polygons:
            p.use_smooth = True
        o.data.transform(o.matrix_world)
        o.matrix_world.identity()
    info = json.load(open(path[:-4] + '.json'))
    J = {k: B(v) for k, v in info['joints'].items()}
    base = os.path.splitext(os.path.basename(path))[0]
    views = []
    mid = (J['j_head'] + (J['j_ankle_le'] + J['j_ankle_ri']) / 2) / 2 if 'j_head' in J else J['pelvis']
    views.append(('body_front', mid, Vector((1, 0, 0)), 80, None, None))
    views.append(('body_side', mid, Vector((0, -1, 0)), 80, None, None))
    for jn, (a, b, c) in (('elbow_le', ('j_shoulder_le', 'j_elbow_le', 'j_wrist_le')),
                          ('elbow_ri', ('j_shoulder_ri', 'j_elbow_ri', 'j_wrist_ri')),
                          ('knee_le', ('j_hip_le', 'j_knee_le', 'j_ankle_le')),
                          ('knee_ri', ('j_hip_ri', 'j_knee_ri', 'j_ankle_ri'))):
        if not all(x in J for x in (a, b, c)):
            continue
        n = (J[b] - J[a]).cross(J[c] - J[b])
        if n.length < 1e-3:
            n = Vector((0, -1, 0)) if 'le' in jn else Vector((0, 1, 0))
        n.normalize()
        # look from the outer side of the body
        side = Vector((0, -1, 0)) if jn.endswith('le') else Vector((0, 1, 0))
        if n.dot(side) < 0:
            n = -n
        up = (J[a] - J[b]).normalized()
        R = 3.2 if 'elbow' in jn else 4.5
        L = limb_copy(sc, meshes, J[a] + (J[b] - J[a]) * 0.35, J[b], J[b] + (J[c] - J[b]) * 0.65, R, jn)
        o_s = 14 if 'elbow' in jn else 20
        views.append((jn, J[b], n, o_s, up, L))
        # second view: inside the bend plane, looking at the fold (bisector) -> shows flattening
        bis = ((J[a] - J[b]).normalized() + (J[c] - J[b]).normalized())
        if bis.length < 1e-3:
            bis = n.cross(up)
        views.append((jn + '_fold', J[b], -bis.normalized(), o_s, n, L))
    for name, tgt, d, ortho, up, L in views:
        for o in meshes:
            o.hide_render = L is not None
        for o in sc.objects:
            if o.type == 'MESH' and o not in meshes:
                o.hide_render = not (L and o in L)
        cam(sc, tgt, d, ortho, up or Vector((0, 0, 1)))
        sc.render.filepath = os.path.join(out_dir, '%s__%s.png' % (base, name))
        bpy.ops.render.render(write_still=True)
    print('RENDERED', base)
