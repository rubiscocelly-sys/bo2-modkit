"""Check the packed BO2 xanims against MW3: FK both sides, compare every bone's world transform.

  python -I verify_pack.py --gun acr [--ref work\\acr\\scene.json actions | --ref-edited]

BO2 side: BO2 rule (hip: tag_torso = rest, tag_ads = rest; ADS: tag_torso from ads_up last frame),
gun-model bones translate as offset from rest. MW3 side: the json actions (MW3-native locals) with
tag_ads at the hip / ADS pose. Pass = max position error < 0.1 in and rotation < 0.6 deg (int16 quats: ~0.6 deg near w=0, e.g. shoulders).
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import iw5port as P  # noqa: E402,F401
import xanim  # noqa: E402
from qmath import T, qangle, qnorm, vlen, vsub  # noqa: E402
import pack_anims  # noqa: E402


def tq(qp):
    return T(tuple(qp[0]), tuple(qp[1]))


def fk(order, parent, local):
    w = {}
    for b in order:
        p = parent[b]
        w[b] = (w[p] * local[b]) if p else local[b]
    return w


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--gun', default='acr')
    ap.add_argument('--src')
    args = ap.parse_args()
    cfg = pack_anims.GUNS[args.gun]
    work = os.path.join(HERE, 'work', args.gun)
    S = json.load(open(os.path.join(work, 'scene.json')))
    acts = json.load(open(args.src or os.path.join(work, 'edited.json')))['actions']
    order, parent = S['order'], S['parent']
    rest = {b: tq(S['rest'][b]) for b in order}
    gun = set(S['gun_bones'])
    xd = os.path.join(work, 'xanim')
    up = xanim.read(os.path.join(xd, cfg['out_prefix'] + 'ads_up'))
    ads_torso = T(qnorm(up.quats['tag_torso'][-1]), up.trans['tag_torso'][-1])
    # deliberate sight-picture raise (blender_ads_drop.py in the edited ads_up, or cfg ads_drop at pack time):
    # the ads_pose anims are checked against the scene's original ADS end, so take it out of the torso here
    fix = acts['ads_up'].get('ads_fix')       # apply_ads_fix.py: rigid move about the eye (pitch theta, raise t)
    if fix:
        import math
        th_, t_ = fix
        c_, s_ = math.cos(th_), math.sin(th_)  # inverse of Adj = T(0,0,t) Ry(-theta): undo raise, then Ry(+theta)
        x_, y_, z_ = ads_torso.p
        z_ -= t_
        p2 = (x_ * c_ + z_ * s_, y_, -x_ * s_ + z_ * c_)
        h_ = th_ / 2
        # Ry(phi) quaternion (0, sin, 0, cos); inverse of Ry(-theta) is Ry(+theta)
        qa = (0.0, math.sin(h_), 0.0, math.cos(h_))
        qq = ads_torso.q
        qn = (qa[3] * qq[0] + qa[0] * qq[3] + qa[1] * qq[2] - qa[2] * qq[1],
              qa[3] * qq[1] - qa[0] * qq[2] + qa[1] * qq[3] + qa[2] * qq[0],
              qa[3] * qq[2] + qa[0] * qq[1] - qa[1] * qq[0] + qa[2] * qq[3],
              qa[3] * qq[3] - qa[0] * qq[0] - qa[1] * qq[1] - qa[2] * qq[2])
        ads_torso = T(qn, p2)
        # the state before the fix may already hold a hand-baked z raise (MP7 +0.14): measured from the backup
        drop = 0.0
        bk = (args.src or os.path.join(work, 'edited.json')) + '.bak_1128'
        if os.path.isfile(bk):
            b_ = json.load(open(bk))['actions']['ads_up']['bones']['tag_ads'][-1][1][2]
            drop = cfg.get('ads_drop', 0.0) + (b_ - S['ads_end'][1][2])
    else:
        drop = cfg.get('ads_drop', 0.0) + (acts['ads_up']['bones']['tag_ads'][-1][1][2] - S['ads_end'][1][2])
    if abs(drop) > 1e-6:
        p_ = ads_torso.p
        ads_torso = T(ads_torso.q, (p_[0], p_[1], p_[2] - drop))
    worst_all = 0.0
    ok = True
    for name, A in acts.items():
        if A['kind'] == 'ads':
            continue
        x = xanim.read(os.path.join(xd, cfg['out_prefix'] + name))
        nfr = A['frames'] + 1
        perr = rerr = 0.0
        wb = ''
        for f in range(nfr):
            mw_loc = {b: tq(A['bones'][b][f]) for b in order}
            mw = fk(order, parent, mw_loc)
            bl = {}
            for b in order:
                q = x.quats.get(b); t = x.trans.get(b)
                r = rest[b]
                qq = qnorm(q[min(f, len(q) - 1)]) if q else r.q   # stored quats are not unit length
                if t:
                    tt = t[min(f, len(t) - 1)]
                    pp = tuple(u + v for u, v in zip(r.p, tt)) if b in gun else tt
                else:
                    pp = r.p
                bl[b] = T(qq, pp)
            bl['tag_ads'] = rest['tag_ads']
            bl['tag_torso'] = ads_torso if A['kind'] == 'ads_pose' else rest['tag_torso']
            bo = fk(order, parent, bl)
            for b in x.bones:
                if b.startswith('tag_camera') or b == 'tag_gasmask':
                    continue  # camera chain is not under tag_torso: compared separately below
                e = vlen(vsub(bo[b].p, mw[b].p))
                if e > perr:
                    perr, wb = e, '%s@%d' % (b, f)
                rerr = max(rerr, qangle(bo[b].q, mw[b].q))
            ce = vlen(vsub(bo['tag_camera'].p, mw['tag_camera'].p))
            perr = max(perr, ce)
        good = perr < 0.1 and rerr < 0.6   # int16 quats lose ~0.6 deg near w=0 (shoulders), see skill
        ok &= good
        worst_all = max(worst_all, perr)
        print('%-20s %-8s frames=%3d  max pos err %.5f in (%s)  max rot err %.4f deg  %s'
              % (name, A['kind'], A['frames'], perr, wb, rerr, 'OK' if good else 'FAIL'))
    # ADS endpoint: BO2 torso at ads_up end vs MW3 tag_ads(end) * torso_mw
    idle = acts['idle']
    mw_t = tq(acts['ads_up']['bones']['tag_ads'][-1]) * tq(idle['bones']['tag_torso'][0])
    ads_world = ads_torso * (T(p=(0, 0, 0)))
    print('ADS: MW3 torso world %s  BO2 torso %s (BO2 children carry the +hip shift)'
          % ([round(v, 3) for v in mw_t.p], [round(v, 3) for v in ads_world.p]))
    print('ALL OK' if ok else 'SOME FAILED')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
