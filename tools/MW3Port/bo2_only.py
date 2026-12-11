"""BO2-only first-person anims that MW3 has no source for (crawl x6 ...), transferred from a BO2 stock
gun's versions onto the MW3 gun's idle grip.

  python -I bo2_only.py --gun acr          -> work\\<gun>\\bo2_only.json (same action schema as scene.json)

Measured on hk416 (2026-11-18): during crawl_* both wrists stay on the gun (< 0.04 in in j_gun space),
so the transfer is:
  gun        G(f) = G_idle_mw3 * (G_idle_bo2^-1 * G_bo2(f))     (motion as a delta in the gun's own frame)
  wrists     rigid to the gun with the MW3 idle grip:  W(f) = G(f) * G_idle_mw3^-1 * W_idle_mw3
  shoulders  MW3 idle + the stock translation change; elbow from two-bone IK, pole = MW3 idle elbow
             + the stock elbow's world change; forearm twist: half of the new wrist twist to j_wristtwist
  fingers, sleeves: MW3 idle;  tag_camera / tag_gasmask: stock track (camera bob)
Everything is written MW3-native (tag_ads hip, tag_torso as in the MW3 idle), so pack_anims.py treats
these like any other hip anim.  pullout_quick / putaway_quick are the stock pullout / putaway with a
different notetrack, so they reuse the MW3 pullout / putaway frames.
"""
import argparse
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import paths  # noqa: E402
sys.path.insert(0, HERE)
import iw5port as P  # noqa: E402
import xanim  # noqa: E402
import bo2rig  # noqa: E402
from qmath import (T, qconj, qfrom_basis, qmul, qnorm, qpow, qrot, swing_twist,  # noqa: E402
                   vadd, vlen, vnorm, vscale, vsub, vdot, vcross)

STOCK = os.path.join(P.TOOLS, 'AnimForge', 'stock', 'xanim')

GUNS = {
    'acr': dict(
        stock_gun='hk416',
        stock_model=os.path.join(paths.MW3_REF, 'acr_model_swap', 'ref_gltf', 'model_export', 't6_wpn_ar_hk416_view_lod0.gltf'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        reuse={'pullout_quick': 'pullout', 'putaway_quick': 'putaway'},
    ),
    # MP7: BO2 stock mp7 (66 xanims + glb copied into AnimForge\stock from mp_port stock, 2026-11-18).
    # Measured: both wrists rigid to j_gun in all crawl anims (<0.04 in) except crawl_left, where the right
    # wrist slides up to 2.0 in on the gun in frames 9-15 (a grip shift) -> hand_delta keeps that motion.
    'mp7': dict(
        stock_gun='mp7',
        stock_model=os.path.join(P.TOOLS, 'AnimForge', 'stock', 'model_export', 't6_wpn_smg_mp7_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        hand_delta=['crawl_left'],
        reuse={'pullout_quick': 'pullout', 'first_time_pullout': 'pullout'},      # stock mp7 quickDropAnim = putaway (no putaway_quick)
    ),
    # M320 launcher: BO2 stock usrpg (RPG) as the crawl donor (AnimForge\stock, exported 2026-11-19)
    'm320': dict(
        stock_gun='usrpg',
        stock_model=os.path.join(P.TOOLS, 'AnimForge', 'stock', 'model_export', 't6_wpn_launch_usrpg_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        limit_reach=['crawl_left', 'crawl_right'],
        reuse={},
    ),
    # SMAW / RPG-7 launchers (2026-11-19): crawl donors = BO2 stock smaw / usrpg (same limit_reach as M320)
    'smaw': dict(
        stock_gun='smaw',
        stock_model=os.path.join(P.TOOLS, 'AnimForge', 'stock', 'model_export', 't6_wpn_launch_smaw_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        limit_reach=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        reuse={},
    ),
    'rpg': dict(
        stock_gun='usrpg',
        stock_model=os.path.join(P.TOOLS, 'AnimForge', 'stock', 'model_export', 't6_wpn_launch_usrpg_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        limit_reach=['crawl_left', 'crawl_right'],
        reuse={},
    ),
}

import smg_guns  # noqa: E402
smg_guns.add('bo2_only', GUNS)


STOCK_CAMERA = ('tag_camera', 'tag_gasmask')


def tq(qp):
    return T(tuple(qp[0]), tuple(qp[1]))


def tl(t):
    return [list(t.q), list(t.p)]


def fk(order, parent, local):
    w = {}
    for b in order:
        p = parent[b]
        w[b] = (w[p] * local[b]) if p else local[b]
    return w


def ik2(S, W, L1, L2, pole):
    """elbow position for shoulder S, wrist target W (may be clamped), bone lengths, pole point"""
    d_vec = vsub(W, S)
    d = vlen(d_vec)
    reach = max(0.0, d - (L1 + L2 - 1e-4))
    d = min(d, L1 + L2 - 1e-4)
    d = max(d, abs(L1 - L2) + 1e-4)
    u = vnorm(d_vec)
    a = (L1 * L1 - L2 * L2 + d * d) / (2 * d)
    h = math.sqrt(max(0.0, L1 * L1 - a * a))
    pv = vsub(pole, S)
    pv = vsub(pv, vscale(u, vdot(pv, u)))
    v = vnorm(pv)
    return vadd(S, vadd(vscale(u, a), vscale(v, h))), reach


def scale_delta(D, k):
    """D = T(q, p) delta scaled by k: slerp from identity + lerp translation"""
    return T(qnorm(qpow(D.q, k)), vscale(D.p, k))


def transfer(name, stock_anim, stock_idle, rig, S, idle_loc, hand_delta=False, limit_reach=False):
    order, parent = S['order'], S['parent']
    nfr = stock_anim.frames + 1
    wi_mw = fk(order, parent, idle_loc)
    wi_bo = rig.pose(stock_idle, 0)
    rest = {b: tq(S['rest'][b]) for b in order}
    out = {b: [] for b in order}
    max_reach = 0.0
    ks = [1.0] * nfr
    if limit_reach:
        ks = reach_scales(stock_anim, stock_idle, rig, S, idle_loc, wi_mw, wi_bo, nfr)
    for f in range(nfr):
        wb = rig.pose(stock_anim, f)
        loc = dict(idle_loc)
        # stock camera bob
        for b in STOCK_CAMERA:
            if b in wb and parent.get(b) in wb:
                loc[b] = rig.local(stock_anim, b, f)
        # gun: delta in its own frame
        Dg = wi_bo['j_gun'].inv() * wb['j_gun']
        if limit_reach and ks[f] < 1.0:
            Dg = scale_delta(Dg, ks[f])
        G = wi_mw['j_gun'] * Dg
        # tag_weapon local so that j_gun lands on G (j_gun local is rest = identity under tag_weapon)
        w_torso = fk(order, parent, loc)['tag_torso']
        loc['tag_weapon'] = w_torso.inv() * G * idle_loc['j_gun'].inv()
        for s in ('le', 'ri'):
            sh, el, wr = 'j_shoulder_' + s, 'j_elbow_' + s, 'j_wrist_' + s
            # shoulder: idle + stock translation change (torso space)
            d_sh = vsub(rig.local(stock_anim, sh, f).p, rig.local(stock_idle, sh, 0).p)
            sh_loc = T(idle_loc[sh].q, vadd(idle_loc[sh].p, d_sh))
            Wt = G * (wi_mw['j_gun'].inv() * wi_mw[wr])            # wrist target (rigid grip)
            if hand_delta:
                # the stock wrist's own motion relative to the gun (e.g. thumb on the fire selector)
                Wt = Wt * ((wi_bo['j_gun'].inv() * wi_bo[wr]).inv() * (wb['j_gun'].inv() * wb[wr]))
            pole = vadd(wi_mw[el].p, vsub(wb[el].p, wi_bo[el].p))
            max_reach = max(max_reach, solve_arm(loc, s, w_torso, sh_loc, Wt, pole, idle_loc, wi_mw))
        if hand_delta:
            for b in FINGERS:
                if b in loc and b in rig.rest:
                    d = rig.local(stock_idle, b, 0).inv() * rig.local(stock_anim, b, f)
                    loc[b] = T(qnorm(qmul(idle_loc[b].q, d.q)), idle_loc[b].p)
        for b in order:
            out[b].append(tl(loc[b]))
    return out, max_reach


def reach_scales(stock_anim, stock_idle, rig, S, idle_loc, wi_mw, wi_bo, nfr):
    """per frame: largest k in [0,1] so that scaling the gun delta by k keeps both rigid-grip wrists in reach,
    then smoothed (min over +-2 frames, then moving average) so the gun path stays continuous"""
    order, parent = S['order'], S['parent']
    ks = []
    for f in range(nfr):
        wb = rig.pose(stock_anim, f)
        Dg0 = wi_bo['j_gun'].inv() * wb['j_gun']
        loc = dict(idle_loc)
        for b in STOCK_CAMERA:
            if b in wb and parent.get(b) in wb:
                loc[b] = rig.local(stock_anim, b, f)
        w_torso = fk(order, parent, loc)['tag_torso']
        sh_locs = {}
        for s_ in ('le', 'ri'):
            sh = 'j_shoulder_' + s_
            d_sh = vsub(rig.local(stock_anim, sh, f).p, rig.local(stock_idle, sh, 0).p)
            sh_locs[s_] = T(idle_loc[sh].q, vadd(idle_loc[sh].p, d_sh))

        def reach_at(k):
            G = wi_mw['j_gun'] * scale_delta(Dg0, k)
            r = 0.0
            for s_ in ('le', 'ri'):
                el, wr = 'j_elbow_' + s_, 'j_wrist_' + s_
                Sw = w_torso * sh_locs[s_]
                Wt = G * (wi_mw['j_gun'].inv() * wi_mw[wr])
                L1, L2 = vlen(idle_loc[el].p), vlen(idle_loc[wr].p)
                r = max(r, vlen(vsub(Wt.p, Sw.p)) - (L1 + L2 - 1e-4))
            return r
        if reach_at(1.0) <= 0:
            ks.append(1.0)
            continue
        lo, hi = 0.0, 1.0
        for _ in range(24):
            mid = (lo + hi) / 2
            if reach_at(mid) <= 0:
                lo = mid
            else:
                hi = mid
        ks.append(lo)
    mn = [min(ks[max(0, i - 2):i + 3]) for i in range(nfr)]
    return [min(1.0, sum(mn[max(0, i - 1):i + 2]) / len(mn[max(0, i - 1):i + 2])) for i in range(nfr)]


FINGERS = ['j_%s_%s_%d' % (f, s, k) for f in ('index', 'mid', 'ring', 'pinky', 'thumb') for s in ('le', 'ri')
           for k in range(4)] + ['j_%s_%s' % (f, s) for f in ('ringpalm', 'pinkypalm', 'webbing') for s in ('le', 'ri')]


def solve_arm(loc, s, w_torso, sh_loc, Wt, pole, idle_loc, wi_mw):
    """two-bone arm onto wrist target Wt (world); writes shoulder / elbow / wrist / wristtwist locals.
    Shoulder translation = sh_loc.p; rotations from the MW3 idle arm frame. Returns over-reach (in)."""
    sh, el, wr, tw = 'j_shoulder_' + s, 'j_elbow_' + s, 'j_wrist_' + s, 'j_wristtwist_' + s
    Sw = w_torso * sh_loc
    L1 = vlen(idle_loc[el].p)
    L2 = vlen(idle_loc[wr].p)
    E, reach = ik2(Sw.p, Wt.p, L1, L2, pole)
    S0, E0, W0 = wi_mw[sh].p, wi_mw[el].p, wi_mw[wr].p
    Rs = qmul(qfrom_basis(vsub(E, Sw.p), vsub(Wt.p, E)), qconj(qfrom_basis(vsub(E0, S0), vsub(W0, E0))))
    Sq = qnorm(qmul(Rs, wi_mw[sh].q))
    Re = qmul(qfrom_basis(vsub(Wt.p, E), vsub(E, Sw.p)), qconj(qfrom_basis(vsub(W0, E0), vsub(E0, S0))))
    Eq = qnorm(qmul(Re, wi_mw[el].q))
    Sw = T(Sq, Sw.p)
    shl = w_torso.inv() * Sw
    loc[sh] = T(shl.q, sh_loc.p)
    el_loc = Sw.inv() * T(Eq, E)
    loc[el] = T(el_loc.q, idle_loc[el].p)           # keep bone length exactly
    Ew = Sw * loc[el]
    wr_loc = Ew.inv() * Wt
    loc[wr] = T(wr_loc.q, idle_loc[wr].p)
    # forearm twist: half of the wrist's twist about the forearm axis vs idle
    axis = vnorm(idle_loc[wr].p)
    change = qnorm(qmul(wr_loc.q, qconj(idle_loc[wr].q)))   # in the elbow's frame
    _, twist = swing_twist(change, axis)
    loc[tw] = T(qnorm(qmul(qpow(twist, 0.5), idle_loc[tw].q)), idle_loc[tw].p)
    return reach


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--gun', default='acr')
    args = ap.parse_args()
    cfg = GUNS[args.gun]
    work = os.path.join(HERE, 'work', args.gun)
    S = json.load(open(os.path.join(work, 'scene.json')))
    idle = S['actions']['idle']
    idle_loc = {b: tq(idle['bones'][b][0]) for b in S['order']}
    rig = bo2rig.Rig(cfg['stock_model'])
    sg = cfg['stock_gun']
    stock_idle = xanim.read(os.path.join(STOCK, 'viewmodel_%s_idle' % sg))
    acts = {}
    for n in cfg['transfer']:
        a = xanim.read(os.path.join(STOCK, 'viewmodel_%s_%s' % (sg, n)))
        bones, reach = transfer(n, a, stock_idle, rig, S, idle_loc, hand_delta=n in cfg.get('hand_delta', ()),
                                limit_reach=n in cfg.get('limit_reach', ()))
        acts[n] = dict(fps=a.fps, frames=a.frames, looped=a.looped, kind='hip', notes=list(a.notes),
                       src_bones=['(from %s %s)' % (sg, n)], bones=bones)
        print('%-14s frames=%3d looped=%-5s notes=%s  arm over-reach max %.3f in'
              % (n, a.frames, a.looped, a.notes, reach))
    if cfg.get('grip_transfer'):
        grip_idle = S['actions']['grip_idle']
        grip_idle_loc = {b: tq(grip_idle['bones'][b][0]) for b in S['order']}
        ghd = cfg.get('grip_hand_delta', cfg.get('hand_delta', ()))
        glr = cfg.get('grip_limit_reach', cfg.get('limit_reach', ()))
        for n in cfg['grip_transfer']:
            a = xanim.read(os.path.join(STOCK, 'viewmodel_%s_%s' % (sg, n)))
            bones, reach = transfer(n, a, stock_idle, rig, S, grip_idle_loc, hand_delta=n in ghd,
                                    limit_reach=n in glr)
            gn = 'grip_' + n
            acts[gn] = dict(fps=a.fps, frames=a.frames, looped=a.looped, kind='hip', notes=list(a.notes),
                            src_bones=['(from %s %s onto grip_idle)' % (sg, n)], bones=bones)
            print('%-18s frames=%3d looped=%-5s notes=%s  arm over-reach max %.3f in'
                  % (gn, a.frames, a.looped, a.notes, reach))
    for n, src in cfg.get('reuse', {}).items():
        sa = S['actions'][src]
        p = os.path.join(STOCK, 'viewmodel_%s_%s' % (sg, n))
        st = xanim.read(p) if (n.endswith('_quick') and os.path.isfile(p)) else None
        acts[n] = dict(sa, notes=list(st.notes) if st else list(sa['notes']), src_bones=['(copy of %s)' % src])
        print('%-18s = MW3 %s frames, stock notes %s (speed: quickRaiseTime / quickDropTime)'
              % (n, src, st.notes if st else '(MW3 notes)'))
    json.dump(dict(gun=args.gun, actions=acts), open(os.path.join(work, 'bo2_only.json'), 'w'),
              separators=(',', ':'))
    print('wrote', os.path.join(work, 'bo2_only.json'))


if __name__ == '__main__':
    main()
