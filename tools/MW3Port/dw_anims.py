"""Pack MW3 akimbo (_akimbo_r / _akimbo_l) xanims into BO2 T6 v19 dual-wield xanims.

  python -I dw_anims.py --gun fmg9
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
from qmath import T  # noqa: E402

DROP_NOTES = {'viewmodel_small', 'viewmodel_medium', 'viewmodel_large', 'interruptible', 'reload_vm'}

SPECS = {
    'fmg9': dict(
        prefix='viewmodel_fmg_',
        out_prefix='viewmodel_fmg9mw3_dw_',
        r=dict(idle='idle_akimbo_r', fire='fire_akimbo_r', reload='reload_akimbo_r',
               reload_empty='reload_empty_akimbo_r', pullout='pullout_fast_akimbo_r',
               putaway='putaway_fast_akimbo_r', first_raise='pullout_akimbo_r',
               sprint_in='sprint_in_akimbo_r', sprint_loop='sprint_loop_akimbo_r',
               sprint_out='sprint_out_akimbo_r'),
        l=dict(idle='idle_akimbo_l', fire='fire_akimbo_l', reload='reload_akimbo_l',
               reload_empty='reload_empty_akimbo_l', pullout='pullout_fast_akimbo_l',
               putaway='putaway_fast_akimbo_l', first_raise='pullout_akimbo_l',
               sprint_in='sprint_in_akimbo_l', sprint_loop='sprint_loop_akimbo_l',
               sprint_out='sprint_out_akimbo_l'),
    ),
    'g18': dict(
        prefix='viewmodel_glock_',
        out_prefix='viewmodel_g18mw3_dw_',
        r=dict(idle='akimbo_idle_r', fire='akimbo_fire_r', reload='akimbo_reload_r',
               reload_empty='akimbo_reload_empty_r', pullout='akimbo_pullout_r',
               putaway='akimbo_putaway_r', first_raise='akimbo_pullout_r',
               sprint_in='akimbo_sprint_in_r', sprint_loop='akimbo_sprint_loop_r',
               sprint_out='akimbo_sprint_out_r'),
        l=dict(idle='akimbo_idle_l', fire='akimbo_fire_l', reload='akimbo_reload_l',
               reload_empty='akimbo_reload_empty_l', pullout='akimbo_pullout_l',
               putaway='akimbo_putaway_l', first_raise='akimbo_pullout_l',
               sprint_in='akimbo_sprint_in_l', sprint_loop='akimbo_sprint_loop_l',
               sprint_out='akimbo_sprint_out_l'),
    ),
    'mp9': dict(
        prefix='viewmodel_tmp_',
        out_prefix='viewmodel_mp9mw3_dw_',
        r=dict(idle='akimbo_r_idle', fire='akimbo_r_fire', reload='akimbo_r_reload',
               reload_empty='akimbo_r_reload_empty', pullout='akimbo_r_pullout',
               putaway='akimbo_r_putaway', first_raise='akimbo_r_pullout',
               sprint_in='akimbo_r_sprint_in', sprint_loop='akimbo_r_sprint_loop',
               sprint_out='akimbo_r_sprint_out'),
        l=dict(idle='akimbo_l_idle', fire='akimbo_l_fire', reload='akimbo_l_reload',
               reload_empty='akimbo_l_reload_empty', pullout='akimbo_l_pullout',
               putaway='akimbo_l_putaway', first_raise='akimbo_l_pullout',
               sprint_in='akimbo_l_sprint_in', sprint_loop='akimbo_l_sprint_loop',
               sprint_out='akimbo_l_sprint_out'),
    ),
    'skorpion': dict(
        prefix='viewmodel_skorpion_',
        out_prefix='viewmodel_skorpionmw3_dw_',
        r=dict(idle='akimbo_r_idle', fire='akimbo_r_fire', reload='akimbo_r_reload',
               reload_empty='akimbo_r_reload', pullout='akimbo_r_pullout',
               putaway='akimbo_r_putaway', first_raise='akimbo_r_pullout',
               sprint_in='akimbo_r_sprint_in', sprint_loop='akimbo_r_sprint_loop',
               sprint_out='akimbo_r_sprint_out'),
        l=dict(idle='akimbo_l_idle', fire='akimbo_l_fire', reload='akimbo_l_reload',
               reload_empty='akimbo_l_reload', pullout='akimbo_l_pullout',
               putaway='akimbo_l_putaway', first_raise='akimbo_l_pullout',
               sprint_in='akimbo_l_sprint_in', sprint_loop='akimbo_l_sprint_loop',
               sprint_out='akimbo_l_sprint_out'),
    ),
    '44magnum': dict(
        prefix='viewmodel_coltanaconda_',
        out_prefix='viewmodel_44magnummw3_dw_',
        r=dict(idle='idle_r', fire='fire_r', reload='reload_r',
               reload_empty='reload_r', pullout='pullout_r',
               putaway='putaway_r', first_raise='pullout_r',
               sprint_in='sprint_in_r', sprint_loop='sprint_loop_r',
               sprint_out='sprint_out_r'),
        l=dict(idle='idle_l', fire='fire_l', reload='reload_l',
               reload_empty='reload_l', pullout='pullout_l',
               putaway='putaway_l', first_raise='pullout_l',
               sprint_in='sprint_in_l', sprint_loop='sprint_loop_l',
               sprint_out='sprint_out_l'),
    ),
    'deserteagle': dict(
        prefix='viewmodel_desert_eagle_',
        out_prefix='viewmodel_deserteaglemw3_dw_',
        r=dict(idle='idle_r', fire='fire_r', reload='reload_r',
               reload_empty='reload_empty_r', pullout='pullout_r',
               putaway='putaway_r', first_raise='pullout_r',
               sprint_in='sprint_in_r', sprint_loop='sprint_loop_r',
               sprint_out='sprint_out_r'),
        l=dict(idle='idle_l', fire='fire_l', reload='reload_l',
               reload_empty='reload_empty_l', pullout='pullout_l',
               putaway='putaway_l', first_raise='pullout_l',
               sprint_in='sprint_in_l', sprint_loop='sprint_loop_l',
               sprint_out='sprint_out_l'),
    ),
    'fnfiveseven': dict(
        prefix='viewmodel_fnfiveseven_',
        out_prefix='viewmodel_fnfivesevenmw3_dw_',
        r=dict(idle='idle_r', fire='fire_r', reload='reload_r',
               reload_empty='reload_empty_r', pullout='pullout_r',
               putaway='putaway_r', first_raise='pullout_r',
               sprint_in='sprint_in_r', sprint_loop='sprint_loop_r',
               sprint_out='sprint_out_r'),
        l=dict(idle='idle_l', fire='fire_l', reload='reload_l',
               reload_empty='reload_empty_l', pullout='pullout_l',
               putaway='putaway_l', first_raise='pullout_l',
               sprint_in='sprint_in_l', sprint_loop='sprint_loop_l',
               sprint_out='sprint_out_l'),
    ),
    'mp412': dict(
        prefix='viewmodel_mp412_',
        out_prefix='viewmodel_mp412mw3_dw_',
        r=dict(idle='idle_r', fire='fire_r', reload='reload_r',
               reload_empty='reload_r', pullout='pullout_r',
               putaway='putaway_r', first_raise='pullout_r',
               sprint_in='sprint_in_r', sprint_loop='sprint_loop_r',
               sprint_out='sprint_out_r'),
        l=dict(idle='idle_l', fire='fire_l', reload='reload_l',
               reload_empty='reload_l', pullout='pullout_l',
               putaway='putaway_l', first_raise='pullout_l',
               sprint_in='sprint_in_l', sprint_loop='sprint_loop_l',
               sprint_out='sprint_out_l'),
    ),
    'p99': dict(
        prefix='viewmodel_p99_',
        out_prefix='viewmodel_p99mw3_dw_',
        r=dict(idle='idle_r', fire='fire_r', reload='reload_r',
               reload_empty='reload_empty_r', pullout='pullout_r',
               putaway='putaway_r', first_raise='pullout_r',
               sprint_in='sprint_in_r', sprint_loop='sprint_loop_r',
               sprint_out='sprint_out_r'),
        l=dict(idle='idle_l', fire='fire_l', reload='reload_l',
               reload_empty='reload_empty_l', pullout='pullout_l',
               putaway='putaway_l', first_raise='pullout_l',
               sprint_in='sprint_in_l', sprint_loop='sprint_loop_l',
               sprint_out='sprint_out_l'),
    ),
    'usp45': dict(
        prefix='viewmodel_akimbo_usp_',
        out_prefix='viewmodel_usp45mw3_dw_',
        r=dict(idle='idle_r', fire='fire_r', reload='reload_r',
               reload_empty='reload_empty_r', pullout='pullout_r',
               putaway='putaway_r', first_raise='pullout_r',
               sprint_in='sprint_in_r', sprint_loop='sprint_loop_r',
               sprint_out='sprint_out_r'),
        l=dict(idle='idle_l', fire='fire_l', reload='reload_l',
               reload_empty='reload_empty_l', pullout='pullout_l',
               putaway='putaway_l', first_raise='pullout_l',
               sprint_in='sprint_in_l', sprint_loop='sprint_loop_l',
               sprint_out='sprint_out_l'),
    ),
}


def tq(qp):
    return T(tuple(qp[0]), tuple(qp[1]))


def _is_right(b, gun_set):
    return b in ('tag_camera', 'tag_gasmask', 'tag_weapon', 'j_gun') or '_ri' in b or b in gun_set


def _is_left(b, gun_set):
    return b in ('tag_camera', 'tag_gasmask', 'tag_weapon', 'j_gun') or '_le' in b or b in gun_set


def _extract_tracks(mw_a, S, side):
    """Convert MW3 hip-pose akimbo anim into BO2 local tracks for 'r' or 'l'."""
    rest = {b: tq(S['rest'][b]) for b in S['order']}
    R = rest['tag_torso']
    ads_hip = T()
    children = {b for b, p in S['parent'].items() if p == 'tag_torso'}
    gun_set = set(S['gun_bones'])
    nfr = mw_a.frames + 1

    def get_t(b, f):
        qs = mw_a.quats.get(b)
        ts = mw_a.trans.get(b)
        q = qs[min(f, len(qs) - 1)] if qs else rest[b].q
        if ts:
            p = ts[min(f, len(ts) - 1)]
            if b in gun_set:
                rp = rest[b].p
                p = (rp[0] + p[0], rp[1] + p[1], rp[2] + p[2])
        else:
            p = rest[b].p
        return T(q, p)

    C = [R.inv() * ads_hip * get_t('tag_torso', f) for f in range(nfr)]
    quats, trans = {}, {}
    for b in S['order']:
        if b in ('tag_torso', 'tag_ads'):
            continue
        if side == 'r' and not _is_right(b, gun_set):
            continue
        if side == 'l' and not _is_left(b, gun_set):
            continue
        if b not in mw_a.quats and b not in mw_a.trans and b not in children:
            continue
        out_b = (b + '1') if (side == 'l' and (b in ('tag_weapon', 'j_gun') or b in gun_set)) else b
        qs_out, ts_out = [], []
        for f in range(nfr):
            lt = get_t(b, f)
            if b in children:
                lt = C[f] * lt
            if b in gun_set:
                rp = rest[b].p
                ts_out.append((lt.p[0] - rp[0], lt.p[1] - rp[1], lt.p[2] - rp[2]))
            else:
                ts_out.append(lt.p)
            qs_out.append(lt.q)
        quats[out_b] = qs_out
        if b in mw_a.trans or b in children:
            trans[out_b] = ts_out
    return mw_a.frames, mw_a.fps, mw_a.looped, quats, trans, mw_a.notes


def _map_notes(notes_in, note_map):
    out = []
    for name, frame in notes_in:
        if name in DROP_NOTES:
            continue
        mapped = note_map.get(name)
        if mapped is None:
            out.append((name, frame))
        else:
            for m in mapped:
                out.append((m, frame))
    return out


def _make_xanim(frames, fps, looped, quats, trans, notes):
    a = xanim.XAnim()
    a.fps, a.frames, a.looped, a.asset_type = fps, frames, looped, 1
    a.bones = list(quats.keys())
    a.quats = quats
    a.trans = trans
    a.notes = notes
    return a


def pack_gun(gun):
    sp = SPECS[gun]
    S = json.load(open(os.path.join(HERE, 'work', gun, 'scene.json'), encoding='utf-8'))
    xdir = os.path.join(P.MW3_ROOT, 'xanim')
    out_dir = os.path.join(HERE, 'work', gun, 'xanim_dw')
    os.makedirs(out_dir, exist_ok=True)
    note_map = SND.GUNS[gun]['notes']

    def load_mw(name):
        return P.load_iw5_anim(os.path.join(xdir, sp['prefix'] + name))

    written = []
    # 1. Right-only anims
    for k in ('idle', 'fire', 'reload', 'reload_empty'):
        mw_a = load_mw(sp['r'][k])
        fr, fps, lp, q, t, nts = _extract_tracks(mw_a, S, 'r')
        out_name = sp['out_prefix'] + 'right_' + k
        xanim.write(_make_xanim(fr, fps, lp, q, t, _map_notes(nts, note_map)), os.path.join(out_dir, out_name))
        written.append(out_name)

    # 2. Left-only anims
    for k in ('idle', 'fire', 'reload', 'reload_empty'):
        mw_a = load_mw(sp['l'][k])
        fr, fps, lp, q, t, nts = _extract_tracks(mw_a, S, 'l')
        out_name = sp['out_prefix'] + 'left_' + k
        xanim.write(_make_xanim(fr, fps, lp, q, t, _map_notes(nts, note_map)), os.path.join(out_dir, out_name))
        written.append(out_name)

    # 3. Both-hand shared anims
    for k in ('idle', 'pullout', 'putaway', 'first_raise', 'sprint_in', 'sprint_loop', 'sprint_out'):
        mw_r = load_mw(sp['r'][k])
        mw_l = load_mw(sp['l'][k])
        fr_r, fps_r, lp_r, qr, tr, nts_r = _extract_tracks(mw_r, S, 'r')
        fr_l, _, _, ql, tl, nts_l = _extract_tracks(mw_l, S, 'l')
        nfr_r = fr_r + 1
        nfr_l = fr_l + 1
        q = dict(qr)
        t = dict(tr)
        for b, qs in ql.items():
            if b in ('tag_camera', 'tag_gasmask'):
                continue
            q[b] = [qs[min(i, nfr_l - 1)] for i in range(nfr_r)]
        for b, ts in tl.items():
            if b in ('tag_camera', 'tag_gasmask'):
                continue
            t[b] = [ts[min(i, nfr_l - 1)] for i in range(nfr_r)]
        out_name = sp['out_prefix'] + ('idle_both' if k == 'idle' else k)
        xanim.write(_make_xanim(fr_r, fps_r, lp_r, q, t, _map_notes(nts_r, note_map)), os.path.join(out_dir, out_name))
        written.append(out_name)

    print(f'{gun}: packed {len(written)} dw xanims -> {out_dir}')
    return written


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--gun', required=True)
    args = ap.parse_args()
    pack_gun(args.gun)
