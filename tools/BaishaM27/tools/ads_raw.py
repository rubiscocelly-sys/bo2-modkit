import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
AF = os.path.abspath(os.path.join(HERE, '..', '..', 'AnimForge'))
sys.path.insert(0, AF)
import animforge  # noqa: E402

rig = animforge.make_rig('hk416')
for b in ('tag_view', 'tag_torso', 'tag_weapon', 'tag_camera', 'j_gun', 'tag_weapon_right'):
    if b in rig.rest:
        print('rest', b, 'parent', rig.parent[b], [round(x, 3) for x in rig.rest[b].p], [round(x, 4) for x in rig.rest[b].q])
for n in ('viewmodel_hk416_idle', 'viewmodel_hk416_ads_up', 'viewmodel_hk416_ads_down', 'viewmodel_hk416_reflex_ads_up',
          'viewmodel_hk416_rmr_top_ads_up', 'viewmodel_hk416_fire', 'viewmodel_hk416_ads_fire'):
    a = animforge.stock_anim(n)
    print(n, 'frames', a.frames, 'bones', len(set(a.quats) | set(a.trans)))
    for b in ('tag_torso', 'tag_weapon', 'tag_camera', 'tag_view', 'j_gun'):
        t = a.trans.get(b)
        q = a.quats.get(b)
        if t or q:
            print('   ', b, 'trans', [[round(x, 3) for x in t[i]] for i in (0, len(t) // 2, len(t) - 1)] if t else None,
                  'quat', [[round(x, 4) for x in q[i]] for i in (0, len(q) - 1)] if q else None)
w = rig.pose(animforge.stock_anim('viewmodel_hk416_idle'), 0)
for b in ('tag_view', 'tag_torso', 'tag_weapon', 'tag_camera', 'j_gun'):
    print('idle world', b, [round(x, 3) for x in w[b].p], [round(x, 4) for x in w[b].q])
