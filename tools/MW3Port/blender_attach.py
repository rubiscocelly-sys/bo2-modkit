"""Blender: add attachment preview meshes (rigid on j_gun of the MW3Port rig), hidden by default.

    ATTACH_JSON = r'...\\work\\acr\\attach_preview.json'
    exec(open(r'...\\blender_attach.py', encoding='utf-8').read())
Toggle visibility in the outliner (collection MW3Port_<gun>_attach).
"""
import json
import math

import bpy
from mathutils import Matrix, Quaternion, Vector


def run(path):
    D = json.load(open(path, encoding='utf-8'))
    rig = bpy.data.objects['MW3Rig_' + D['gun']]
    cname = 'MW3Port_%s_attach' % D['gun']
    coll = bpy.data.collections.get(cname)
    if coll is None:
        coll = bpy.data.collections.new(cname)
        rig.users_collection[0].children.link(coll)
    for o in list(coll.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    gun_rest = rig.data.bones['j_gun'].matrix_local
    for m in D['meshes']:
        M = gun_rest @ Matrix.Translation(Vector(m['offset']))
        if m.get('q'):
            x, y, z, w = m['q']
            M = M @ Quaternion((w, x, y, z)).to_matrix().to_4x4()
        if m.get('roll'):
            M = M @ Matrix.Rotation(math.radians(m['roll']), 4, 'X')
        verts = [M @ Vector(v) for v in m['verts']]
        me = bpy.data.meshes.new(m['name'])
        me.from_pydata([tuple(v) for v in verts], [], m['tris'])
        me.update()
        ob = bpy.data.objects.new(m['name'], me)
        coll.objects.link(ob)
        ob.color = (0.15, 0.15, 0.17, 1.0)
        vg = ob.vertex_groups.new(name='j_gun')
        vg.add(list(range(len(verts))), 1.0, 'REPLACE')
        ob.parent = rig
        mod = ob.modifiers.new('Armature', 'ARMATURE')
        mod.object = rig
        ob.hide_set(True)
    print('attach meshes:', [m['name'] for m in D['meshes']])


run(ATTACH_JSON)  # noqa: F821
