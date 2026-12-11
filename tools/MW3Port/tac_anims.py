"""Pack MW3 tactical-knife xanims into BO2 T6 v19 xanims (work\\<gun>\\xanim_tac\\).

  python -I tac_anims.py --gun 44magnum
  python -I tac_anims.py --all
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import iw5port as P  # noqa: E402
import xanim  # noqa: E402
import sounds as SND  # noqa: E402
from qmath import (T, qangle, qconj, qmul, qnorm, qpow, qslerp,  # noqa: E402
                   vadd, vlen, vlerp, vscale, vsub)

STOCK = os.path.join(P.TOOLS, 'AnimForge', 'stock', 'xanim')
BO2_REF = 'viewmodel_kard_tactical_idle'
DROP_NOTES = {'viewmodel_small', 'viewmodel_medium', 'viewmodel_large', 'interruptible', 'reload_vm'}

_STD = dict(
    idle='idle', fire='fire', ads_up='ads_up', ads_down='ads_down', ads_fire='ads_fire',
    melee='melee', pullout='pullout', putaway='putaway',
    reload='reload', reload_empty='reload_empty',
    sprint_in='sprint_in', sprint_loop='sprint_loop', sprint_out='sprint_out',
)

SPECS = {
    '44magnum': dict(
        prefix='viewmodel_coltanaconda_tac_',
        out_prefix='viewmodel_44magnummw3_tac_',
        extra_bones=['j_cylinder_rot', 'j_cylinder', 'j_cylinder_ammo', 'j_hammer', 'j_speed_loader'],
        anims=dict(_STD, reload_empty='reload'),
    ),
    'deserteagle': dict(
        prefix='viewmodel_desert_eagle_tac_',
        out_prefix='viewmodel_deserteaglemw3_tac_',
        extra_bones=['j_press_rear'],
        anims=dict(_STD, melee='melee_1'),
    ),
    'fnfiveseven': dict(
        prefix='viewmodel_fnfiveseven_tactical_',
        out_prefix='viewmodel_fnfivesevenmw3_tac_',
        extra_bones=['j_press_rear'],
        anims=dict(_STD),
    ),
    'mp412': dict(
        prefix='viewmodel_mp412_tac_',
        out_prefix='viewmodel_mp412mw3_tac_',
        extra_bones=['j_hammer', 'j_reload', 'j_cylinder_rot', 'j_cylinder',
                     'j_speed_loader', 'j_cylinder_ammo',
                     'j_ammo1', 'j_ammo2', 'j_ammo3', 'j_ammo4', 'j_ammo5', 'j_ammo6'],
        anims=dict(_STD, reload_empty='reload'),
    ),
    'p99': dict(
        prefix='viewmodel_p99_',
        out_prefix='viewmodel_p99mw3_tac_',
        extra_bones=['j_press_rear', 'j_saftey_clip', 'tag_clip2'],
        anims={k: v + '_tactical' for k, v in _STD.items()},
    ),
    'usp45': dict(
        prefix='viewmodel_uspmgs_',
        out_prefix='viewmodel_usp45mw3_tac_',
        extra_bones=['j_press_rear'],
        anims=dict(_STD),
    ),
}


def tq(qp):
    return T(tuple(qp[0]), tuple(qp[1]))


def _tpow(t, s):
    return T(qnorm(qslerp((0.0, 0.0, 0.0, 1.0), t.q, s)), tuple(v * s for v in t.p))


def _get_t(mw_a, mw_idle, b, f, rest_b, is_gun):
    src = mw_a if (mw_a.quats.get(b) or mw_a.trans.get(b)) else mw_idle
    qs = src.quats.get(b) if src else None
    ts = src.trans.get(b) if src else None
    q = qs[min(f, len(qs) - 1)] if qs else rest_b.q
    if ts:
        t = ts[min(f, len(ts) - 1)]
        p = (rest_b.p[0] + t[0], rest_b.p[1] + t[1], rest_b.p[2] + t[2]) if is_gun else t
    else:
        p = rest_b.p
    return T(qnorm(q), p)


def _map_notes(notes_in, note_map):
    out = []
    for name, frame in notes_in:
        if name in DROP_NOTES:
            continue
        mapped = note_map.get(name)
        if mapped is None:
            raise SystemExit('unmapped tac notetrack: %r' % (name,))
        for m in mapped:
            out.append((m, frame))
    return out


def _make_xanim(frames, fps, looped, bones, quats, trans, notes):
    a = xanim.XAnim()
    a.fps, a.frames, a.looped, a.asset_type = fps, frames, looped, 1
    a.bones = bones
    a.quats = quats
    a.trans = trans
    a.notes = notes
    return a


def _fk_pose(order, parent, rest, gun_set, fq, ft):
    """Evaluate BO2 runtime world transforms for a single frame dict (fq, ft)."""
    world = {}
    for b in order:
        p = parent[b]
        if b in ('tag_ads', 'tag_torso') or b not in fq:
            loc = rest[b]
        else:
            pos = vadd(rest[b].p, ft[b]) if b in gun_set else ft[b]
            loc = T(qnorm(fq[b]), pos)
        world[b] = world[p] * loc if p else loc
    return world


def _fix_melee_and_blend(order, parent, rest, gun_set, bones, quats, trans, idle_q, idle_t, nfr):
    """Repair MW3 tac_melee anomalies (mp412 knife warp, p99 frame-0 offset) and append
    a smoothstep + shortest-path SLERP return segment back to tac_idle[0].
    Locks tag_weapon to j_wrist_ri and tag_knife to j_wrist_le so neither prop detaches
    from the hands during the FK arc back to idle."""
    w_idle = _fk_pose(order, parent, rest, gun_set, idle_q, idle_t)
    rel_ri_idle = w_idle['j_wrist_ri'].inv() * w_idle['tag_weapon']
    rel_le_idle = w_idle['j_wrist_le'].inv() * w_idle['tag_knife']

    def _lock_knife(f):
        fq = {b: quats[b][f] for b in bones}
        ft = {b: trans[b][f] for b in bones}
        w_f = _fk_pose(order, parent, rest, gun_set, fq, ft)
        loc_tk = w_f['j_gun'].inv() * (w_f['j_wrist_le'] * rel_le_idle)
        quats['tag_knife'][f] = loc_tk.q
        trans['tag_knife'][f] = vsub(loc_tk.p, rest['tag_knife'].p) if 'tag_knife' in gun_set else loc_tk.p

    # 1. Fix mp412-style knife warp where tag_knife / tag_knife_attach fly ~195 in off-hand.
    for f in range(nfr):
        fq = {b: quats[b][f] for b in bones}
        ft = {b: trans[b][f] for b in bones}
        w_f = _fk_pose(order, parent, rest, gun_set, fq, ft)
        if vlen(vsub((w_f['j_wrist_le'].inv() * w_f['tag_knife']).p, rel_le_idle.p)) > 1.0:
            if 'tag_knife_attach' in quats:
                quats['tag_knife_attach'][f] = idle_q['tag_knife_attach']
                trans['tag_knife_attach'][f] = idle_t['tag_knife_attach']
            _lock_knife(f)

    # 2. 2-frame smooth ease-in if frame 0 diverges from tac_idle[0] (e.g. p99 2.33 in / 18 deg).
    if any(vlen(vsub(trans[b][0], idle_t[b])) > 0.1 or qangle(quats[b][0], idle_q[b]) > 2.0 for b in bones):
        for b in bones:
            dp = vsub(idle_t[b], trans[b][0])
            dq = qnorm(qmul(idle_q[b], qconj(qnorm(quats[b][0]))))
            quats[b][0] = idle_q[b]
            trans[b][0] = idle_t[b]
            if nfr > 1:
                quats[b][1] = qnorm(qmul(qpow(dq, 0.5), qnorm(quats[b][1])))
                trans[b][1] = vadd(trans[b][1], vscale(dp, 0.5))
        if nfr > 1:
            _lock_knife(1)

    # 3. Append smoothstep (3t^2 - 2t^3) + shortest-path SLERP return segment to tac_idle[0].
    end_q = {b: qnorm(quats[b][-1]) for b in bones}
    end_t = {b: trans[b][-1] for b in bones}
    w_end = _fk_pose(order, parent, rest, gun_set, end_q, end_t)
    rel_ri_end = w_end['j_wrist_ri'].inv() * w_end['tag_weapon']
    rel_le_end = w_end['j_wrist_le'].inv() * w_end['tag_knife']

    # Keep total length at 23 frames (~0.767s, matching BO2 kard 22f): 7 return frames for 16f swings, 8 for 15f (p99).
    n_ret = max(7, 23 - (nfr - 1))
    for k in range(1, n_ret + 1):
        t = k / float(n_ret)
        s = 3.0 * t * t - 2.0 * t * t * t
        fq, ft = {}, {}
        for b in bones:
            fq[b] = qnorm(qslerp(end_q[b], qnorm(idle_q[b]), s))
            ft[b] = vlerp(end_t[b], idle_t[b], s)
        # Recompute tag_weapon and tag_knife in world hand frames so neither detaches along the FK arc.
        w_k = _fk_pose(order, parent, rest, gun_set, fq, ft)
        rel_ri = T(qnorm(qslerp(rel_ri_end.q, rel_ri_idle.q, s)), vlerp(rel_ri_end.p, rel_ri_idle.p, s))
        w_tw = w_k['j_wrist_ri'] * rel_ri
        loc_tw = w_k['tag_torso'].inv() * w_tw
        fq['tag_weapon'] = loc_tw.q
        ft['tag_weapon'] = vsub(loc_tw.p, rest['tag_weapon'].p) if 'tag_weapon' in gun_set else loc_tw.p

        loc_jgun = T(fq['j_gun'], vadd(rest['j_gun'].p, ft['j_gun']) if 'j_gun' in gun_set else ft['j_gun']) if 'j_gun' in fq else rest['j_gun']
        w_jgun = w_tw * loc_jgun
        rel_le = T(qnorm(qslerp(rel_le_end.q, rel_le_idle.q, s)), vlerp(rel_le_end.p, rel_le_idle.p, s))
        loc_tk = w_jgun.inv() * (w_k['j_wrist_le'] * rel_le)
        fq['tag_knife'] = loc_tk.q
        ft['tag_knife'] = vsub(loc_tk.p, rest['tag_knife'].p) if 'tag_knife' in gun_set else loc_tk.p

        for b in bones:
            quats[b].append(fq[b])
            trans[b].append(ft[b])
    return (nfr - 1) + n_ret


def pack_gun(gun):
    sp = SPECS[gun]
    S = json.load(open(os.path.join(HERE, 'work', gun, 'scene.json'), encoding='utf-8'))
    A = json.load(open(os.path.join(HERE, 'work', gun, 'attach.json'), encoding='utf-8'))
    xdir = os.path.join(P.MW3_ROOT, 'xanim')
    out_dir = os.path.join(HERE, 'work', gun, 'xanim_tac')
    os.makedirs(out_dir, exist_ok=True)
    note_map = SND.GUNS[gun]['notes']

    rest = {b: tq(S['rest'][b]) for b in S['order']}
    R = rest['tag_torso']
    children = {b for b, p in S['parent'].items() if p == 'tag_torso'}
    gun_set = set(S['gun_bones'])
    s_set = set(S['order'])

    ref_bones = list(xanim.read(os.path.join(STOCK, BO2_REF)).bones)
    ref_bones += [b for b in sp['extra_bones'] if b not in ref_bones]

    def load_mw(logical_key):
        return P.load_iw5_anim(os.path.join(xdir, sp['prefix'] + sp['anims'][logical_key]))

    mw_idle = load_mw('idle')
    mw_dn = load_mw('ads_down')
    rq = tuple(rest['tag_ads'].q) if 'tag_ads' in rest else (0.0, 0.0, 0.0, 1.0)
    tac_ads_hip = T(qnorm((mw_dn.quats.get('tag_ads') or [rq])[-1]), mw_dn.trans['tag_ads'][-1])

    written = []

    def write_anim(short_name, anim_obj):
        out_name = sp['out_prefix'] + short_name
        p = os.path.join(out_dir, out_name)
        data = xanim.write(anim_obj, p, qtol=2e-8, ttol=0.001)
        chk = xanim.read(p)
        written.append((out_name, len(data), chk.fps, chk.frames, len(chk.bones), chk.looped, len(chk.notes)))
        return chk

    # 1. Iron-sight ADS animations (tag_torso only)
    inv_hip = tac_ads_hip.inv() * R
    iron_tracks = {}
    for k in ('ads_up', 'ads_down'):
        mw_a = load_mw(k)
        nfr = mw_a.frames + 1
        qs_a = mw_a.quats.get('tag_ads')
        ts_a = mw_a.trans['tag_ads']
        frames_t = [T(qnorm(qs_a[f] if qs_a else rq), ts_a[f]) * inv_hip for f in range(nfr)]
        iron_tracks[k] = (mw_a.fps, mw_a.frames, frames_t)
        a = _make_xanim(mw_a.frames, mw_a.fps, False, ['tag_torso'],
                        {'tag_torso': [t.q for t in frames_t]},
                        {'tag_torso': [t.p for t in frames_t]},
                        _map_notes(mw_a.notes, note_map))
        write_anim(k, a)

    # 2. Reflex ADS animations (morphed from tac_ads_up/down using stock viewmodel_kard_tactical_reflex_ads_*)
    st_idle = xanim.read(os.path.join(STOCK, 'viewmodel_kard_tactical_idle'))
    tw_st = T(qnorm((st_idle.quats.get('tag_weapon') or [(0.0, 0.0, 0.0, 1.0)])[0]), st_idle.trans['tag_weapon'][0])
    C0 = R.inv() * tac_ads_hip * _get_t(mw_idle, mw_idle, 'tag_torso', 0, R, False)
    tw_new = C0 * _get_t(mw_idle, mw_idle, 'tag_weapon', 0, rest['tag_weapon'], False)
    mt_reflex = A['mounts']['reflex']
    K = tw_st * T(p=tuple(mt_reflex['stock'])) * T(p=tuple(mt_reflex['new'])).inv() * tw_new.inv()

    for ud in ('ads_up', 'ads_down'):
        up = (ud == 'ads_up')
        sa = xanim.read(os.path.join(STOCK, 'viewmodel_kard_tactical_reflex_%s' % ud))
        qs_s = sa.quats.get('tag_torso') or [(0.0, 0.0, 0.0, 1.0)] * len(sa.trans['tag_torso'])
        tq_s = [T(qnorm(q), p) for q, p in zip(qs_s, sa.trans['tag_torso'])]
        E_stock = tq_s[-1] if up else tq_s[0]
        E_new = E_stock * K

        iron_fps, iron_frames, torso_iron = iron_tracks[ud]
        E_iron = torso_iron[-1] if up else torso_iron[0]
        hip_p = R.p
        span = vlen(vsub(E_iron.p, hip_p)) or 1.0
        D = E_iron.inv() * E_new
        morphed = []
        for t in torso_iron:
            s = min(1.0, vlen(vsub(t.p, hip_p)) / span)
            morphed.append(t * _tpow(D, s))
        a = _make_xanim(iron_frames, iron_fps, False, ['tag_torso'],
                        {'tag_torso': [t.q for t in morphed]},
                        {'tag_torso': [t.p for t in morphed]},
                        [])
        write_anim('reflex_' + ud, a)

    # 3. Hip / ADS-pose / melee / reload / sprint animations
    hip_keys = ('idle', 'fire', 'ads_fire', 'melee', 'pullout', 'putaway',
                'reload', 'reload_empty', 'sprint_in', 'sprint_loop', 'sprint_out')
    idle_q, idle_t = None, None
    for k in hip_keys:
        mw_a = load_mw(k)
        nfr = mw_a.frames + 1
        C = [R.inv() * tac_ads_hip * _get_t(mw_a, mw_idle, 'tag_torso', f, R, False) for f in range(nfr)]
        bones, quats, trans = [], {}, {}
        for b in ref_bones:
            if b in ('tag_torso', 'tag_ads') or b not in s_set:
                continue
            is_gun = b in gun_set
            rb = rest[b]
            fr = [_get_t(mw_a, mw_idle, b, f, rb, is_gun) for f in range(nfr)]
            if b in children:
                fr = [C[f] * fr[f] for f in range(nfr)]
            bones.append(b)
            quats[b] = [t.q for t in fr]
            if is_gun:
                rp = rb.p
                trans[b] = [(t.p[0] - rp[0], t.p[1] - rp[1], t.p[2] - rp[2]) for t in fr]
            else:
                trans[b] = [t.p for t in fr]
        if k == 'idle':
            idle_q = {b: quats[b][0] for b in bones}
            idle_t = {b: trans[b][0] for b in bones}
        frames_out = mw_a.frames
        if k == 'melee':
            frames_out = _fix_melee_and_blend(
                S['order'], S['parent'], rest, gun_set, bones, quats, trans, idle_q, idle_t, nfr)
        looped = mw_a.looped or (k in ('idle', 'sprint_loop'))
        a = _make_xanim(frames_out, mw_a.fps, looped, bones, quats, trans, _map_notes(mw_a.notes, note_map))
        write_anim(k, a)

    print(f'{gun}: packed {len(written)} tac xanims -> {out_dir}')
    for nm, nb, fps, fr, bcnt, lp, nc in written:
        print(f'  {nm:40s} {nb:6d} B  fps={fps:2d} fr={fr:3d} bones={bcnt:2d} loop={str(lp):5s} notes={nc}')
    return written


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--gun')
    ap.add_argument('--all', action='store_true')
    args = ap.parse_args()
    targets = list(SPECS.keys()) if args.all else [args.gun]
    if not targets or targets == [None]:
        raise SystemExit('specify --gun <name> or --all')
    for g in targets:
        pack_gun(g)
