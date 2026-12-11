"""Blender side: dump every MW3Port action of the rig as local transforms per frame (MW3-native space).

    OUT_JSON = r'...\\work\\acr\\edited.json'
    exec(open(r'...\\blender_export.py', encoding='utf-8').read())

local = rest_local @ matrix_basis  (rest_local = bone's rest relative to its parent's rest).
Output schema = make_scene.py's actions (same keys), so pack_anims.py accepts either file.
"""
import json

import bpy


def _qp(m):
    l, r, _ = m.decompose()
    return [[r.x, r.y, r.z, r.w], [l.x, l.y, l.z]]


def export(out_path, only=None, gun=None):
    # several guns in one Blender session: pass GUN = 'mp7' to take that rig and its '<gun>_*' actions only
    rig = next(o for o in bpy.data.objects if o.name == ('MW3Rig_' + gun if gun else o.name) and o.name.startswith('MW3Rig_'))
    arm = rig.data
    rest_local = {}
    for b in arm.bones:
        rest_local[b.name] = (b.parent.matrix_local.inverted() @ b.matrix_local) if b.parent else b.matrix_local.copy()
    sc = bpy.context.scene
    keep = (rig.animation_data.action, rig.animation_data.action_slot, sc.frame_current, sc.frame_start, sc.frame_end)
    acts = {}
    for a in bpy.data.actions:
        name = a.get('mw3port_anim')
        if name is None or (only and name not in only) or (gun and not a.name.startswith(gun + '_')):
            continue
        rig.animation_data.action = a
        rig.animation_data.action_slot = a.slots[0]
        f0, f1 = int(a.frame_start), int(a.frame_end)
        bones = {b.name: [] for b in arm.bones}
        for f in range(f0, f1 + 1):
            sc.frame_set(f)
            for pb in rig.pose.bones:
                bones[pb.name].append(_qp(rest_local[pb.name] @ pb.matrix_basis))
        acts[name] = dict(fps=int(round(sc.render.fps / sc.render.fps_base)), frames=f1 - f0,
                          looped=bool(a.get('mw3port_looped')), kind=a.get('mw3port_kind'),
                          notes=json.loads(a.get('mw3port_notes', '[]')),
                          src_bones=json.loads(a.get('mw3port_src_bones', '[]')), bones=bones)
    rig.animation_data.action, rig.animation_data.action_slot = keep[0], keep[1]
    sc.frame_start, sc.frame_end = keep[3], keep[4]
    sc.frame_set(keep[2])
    json.dump(dict(gun=rig.name[len('MW3Rig_'):], actions=acts), open(out_path, 'w'), separators=(',', ':'))
    print('exported', len(acts), 'actions ->', out_path)


export(OUT_JSON, globals().get('ONLY'), globals().get('GUN'))  # noqa: F821
