"""Stock first-person hands posed by stock hk416 anims, expressed in the gun's j_gun space (COD inches).

  python -I pose_hands.py <out dir>

Writes hands_<pose>.obj (+ mag transform / camera in poses.json) for the Blender fitting scene.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
AF = os.path.abspath(os.path.join(HERE, '..', '..', 'AnimForge'))
sys.path.insert(0, AF)
import animforge  # noqa: E402
import bo2rig  # noqa: E402
import vmpreview  # noqa: E402

POSES = [('idle', 'viewmodel_hk416_idle', 0), ('ads', 'viewmodel_hk416_ads_up', -1),
         ('reload_a', 'viewmodel_hk416_reload', 0.30), ('reload_b', 'viewmodel_hk416_reload', 0.55),
         ('reload_c', 'viewmodel_hk416_reload', 0.70), ('raise', 'viewmodel_hk416_first_raise', 0.5),
         ('raise_b', 'viewmodel_hk416_first_raise', 0.7), ('sprint', 'viewmodel_hk416_sprint_loop', 0.25),
         ('empty_a', 'viewmodel_hk416_reload_empty', 0.80), ('empty_b', 'viewmodel_hk416_reload_empty', 0.88)]


def mat(t):
    return vmpreview.m4(t)


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    rig = animforge.make_rig('hk416')
    hands = vmpreview.load_mesh(bo2rig.VIEWHANDS_GLTF, 'hands')
    info = {}
    for name, anim, fr in POSES:
        a = animforge.stock_anim(anim)
        f = a.frames if fr == -1 else (int(round(fr * a.frames)) if isinstance(fr, float) else fr)
        world = rig.pose(a, f)
        gi = world['j_gun'].inv()
        P = [gi.apply(p) for p in vmpreview.skin(hands, world)]
        with open(os.path.join(out, 'hands_%s.obj' % name), 'w') as fh:
            for p in P:
                fh.write('v %.5f %.5f %.5f\n' % p)
            for t in hands['tris']:
                fh.write('f %d %d %d\n' % (t[0] + 1, t[1] + 1, t[2] + 1))
        rel = {}
        for b in ('tag_clip', 'tag_camera', 'j_bolt', 'j_handle', 'tag_view', 'tag_torso', 'tag_weapon'):
            if b in world:
                rel[b] = mat(gi * world[b])
        info[name] = dict(anim=anim, frame=f, frames=a.frames, bones=rel)
        print(name, anim, f, '/', a.frames, 'tag_clip', [round(x, 2) for x in (gi * world['tag_clip']).p],
              'handle', [round(x, 2) for x in (gi * world['j_handle']).p])
    json.dump(info, open(os.path.join(out, 'poses.json'), 'w'), indent=1)


main()
