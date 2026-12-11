"""ADS in / out anims for the Snowbreak scope used as the default sight.

  python -I make_ads.py <out dir> [--check]

Stock viewmodel_hk416_ads_up ends on the iron-sight line: camera at (-5.0, 0, 5.22) in j_gun space, looking 0.0116 rad
down. The scope's own axis is level at z = SIGHT_Z, so the anims are re-targeted: same timing (the stock curve is
kept, the difference to the new end pose is blended in with the stock anim's own progress), new end pose = level,
camera on the scope axis, same eye distance. The four stock names are replaced by name (irons / irons + launcher).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
AF = os.path.abspath(os.path.join(HERE, '..', '..', 'AnimForge'))
sys.path.insert(0, AF)
import animforge  # noqa: E402
import xanim  # noqa: E402

SIGHT_Z = 5.25          # scope axis height in j_gun space (inches)
EYE_X = -5.0            # camera x in j_gun space at full ADS (as stock)
NAMES = {'viewmodel_hk416_ads_up': 1, 'viewmodel_hk416_ads_down': 0,
         'viewmodel_hk416_gl_ads_up': 1, 'viewmodel_hk416_gl_ads_down': 0}   # value = index of the ADS end (1 = last)


def tag_weapon_idle():
    a = animforge.stock_anim('viewmodel_hk416_idle')
    return a.trans['tag_weapon'][0]


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    tw = tag_weapon_idle()
    # gun origin relative to the camera at full ADS: (-EYE_X, 0, -SIGHT_Z); tag_torso = that - tag_weapon local
    target = (-EYE_X - tw[0], 0.0 - tw[1], -SIGHT_Z - tw[2])
    for name, ads_last in NAMES.items():
        a = animforge.stock_anim(name)
        T = a.trans['tag_torso']
        Q = a.quats['tag_torso']
        n = len(T)
        ads = T[-1] if ads_last else T[0]
        hip = T[0] if ads_last else T[-1]
        span = sum((ads[k] - hip[k]) ** 2 for k in range(3))
        newT, newQ = [], []
        for i in range(n):
            # progress of the stock anim towards its ADS pose (projection on hip -> ads)
            s = sum((T[i][k] - hip[k]) * (ads[k] - hip[k]) for k in range(3)) / span
            s = max(0.0, min(1.0, s))
            newT.append(tuple(T[i][k] + s * (target[k] - ads[k]) for k in range(3)))
            q = Q[min(i, len(Q) - 1)]
            q = (q[0] * (1 - s), q[1] * (1 - s), q[2] * (1 - s), q[3])
            newQ.append(xanim.qnorm4(q))
        a.trans['tag_torso'] = newT
        a.quats['tag_torso'] = newQ
        p = os.path.join(out, name)
        xanim.write(a, p)
        b = xanim.read(p)
        e = b.trans['tag_torso'][-1 if ads_last else 0]
        qe = b.quats['tag_torso'][-1 if ads_last else 0]
        h = b.trans['tag_torso'][0 if ads_last else -1]
        cam = (-(e[0] + tw[0]), -(e[1] + tw[1]), -(e[2] + tw[2]))
        print('%-30s frames %d  ADS end torso %s quat %s -> camera in gun space %s | hip end %s (stock %s) | stock ADS %s' % (
            name, b.frames, [round(x, 3) for x in e], [round(x, 4) for x in qe], [round(x, 3) for x in cam],
            [round(x, 3) for x in h], [round(x, 3) for x in hip], [round(x, 3) for x in ads]))


main()
