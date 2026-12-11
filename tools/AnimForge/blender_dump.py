"""Run inside Blender (headless):
  blender -b <rig.blend> --python blender_dump.py -- <out.json> <rig object> <action> [<action> ...]
Dumps, for the rig, the rest pose and every frame of each action: armature-space bone transforms
(position, quaternion xyzw) - i.e. full forward kinematics done by Blender.
Use "?" as the only action to list the actions and rigs instead."""
import json
import sys

import bpy

argv = sys.argv[sys.argv.index('--') + 1:]
out, rig_name, actions = argv[0], argv[1], argv[2:]

if actions == ['?']:
    res = {'rigs': [o.name for o in bpy.data.objects if o.type == 'ARMATURE'],
           'actions': [(a.name, list(a.frame_range)) for a in bpy.data.actions]}
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=True, indent=1)
    sys.exit(0)

rig = bpy.data.objects[rig_name]
scene = bpy.context.scene


def dec(m):
    loc, rot, scl = m.decompose()
    return [list(loc), [rot.x, rot.y, rot.z, rot.w], list(scl)]


res = {'rig': rig_name, 'fps': scene.render.fps / scene.render.fps_base,
       'object_matrix': [list(r) for r in rig.matrix_world],
       'parents': {b.name: (b.parent.name if b.parent else None) for b in rig.data.bones},
       'rest': {b.name: dec(b.matrix_local) for b in rig.data.bones},
       'anims': {}}
ad = rig.animation_data or rig.animation_data_create()
all_actions = list(bpy.data.actions)
for an in actions:
    # "#12" = action by index (names may be non-ASCII); the result is keyed by the given string
    act = all_actions[int(an[1:])] if an.startswith('#') else bpy.data.actions[an]
    ad.action = act
    try:
        if getattr(act, 'slots', None) and len(act.slots):
            ad.action_slot = act.slots[0]
    except Exception:
        pass
    f0, f1 = int(round(act.frame_range[0])), int(round(act.frame_range[1]))
    frames = []
    for fr in range(f0, f1 + 1):
        scene.frame_set(fr)
        bpy.context.view_layer.update()
        frames.append({pb.name: dec(pb.matrix)[:2] for pb in rig.pose.bones})
    res['anims'][an] = {'range': [f0, f1], 'frames': frames}
with open(out, 'w', encoding='utf-8') as f:
    json.dump(res, f, ensure_ascii=True)
print('dumped', len(res['anims']), 'actions to', out)
