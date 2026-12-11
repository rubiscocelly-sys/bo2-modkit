"""Build the Blender editing scene data for one MW3 gun: rig + meshes + every animation as MW3-native
local transforms (no retarget: MW3 and BO2 share the viewhands skeleton).

  python -I make_scene.py --gun acr [--out work\acr\scene.json]

Blender side: blender_build.py reads the json.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import iw5port as P  # noqa: E402
from qmath import T  # noqa: E402

sys.path.insert(0, os.path.join(P.TOOLS, 'AnimForge'))
import vmpreview  # noqa: E402

MW3 = P.MW3_ROOT
VIEWHANDS_MW3 = os.path.join(MW3, r'model_export\viewmodel_base_viewhands_lod0.xmodel_export')
VIEWHANDS_BO2 = os.path.join(P.TOOLS, r'CharForge\templates\c_usa_mp_seal6_longsleeve_viewhands_lod0.gltf')

GUNS = {
    'acr': dict(
        model=os.path.join(MW3, r'acr\model_export\viewmodel_remington_acr_iw5_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3, r'acr\xanim'),
        prefix='viewmodel_acr_',
        anims=['idle', 'fire', 'ads_fire', 'reload', 'reload_empty', 'pullout', 'putaway',
               'first_time_pullout', 'sprint_in', 'sprint_loop', 'sprint_out', 'ads_up', 'ads_down'],
    ),
    'mp7': dict(
        model=os.path.join(MW3, r'model_export\viewmodel_mp7_iw5_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3, 'xanim'),
        prefix='viewmodel_mp7_',
        # MW3 MP7 has no first_time_pullout and no plain ads_fire (adsFireAnim = fire)
        anims=['idle', 'fire', 'ads_fire', 'reload', 'reload_empty', 'pullout', 'putaway',
               'sprint_in', 'sprint_loop', 'sprint_out', 'ads_up', 'ads_down'],
        # MW3 adsFireAnim = fire (authored at the hip-pose values; tag_ads comes from the game state) ->
        # same data, handled as 'ads_pose' kind like the ACR's ads_fire (checked: ACR ads_fire == ACR fire
        # in tag_weapon / shoulder start values)
        alias={'ads_fire': 'fire'},
    ),
    # standalone M320 launcher (secondary slot). anim names are viewmodel_m320_* (no first_time_pullout,
    # no empty / quick variants in MW3)
    'm320': dict(
        model=os.path.join(MW3, r'model_export\viewmodel_m320_gl_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3, 'xanim'),
        prefix='viewmodel_m320_',
        anims=['idle', 'fire', 'ads_fire', 'reload', 'pullout', 'putaway',
               'sprint_in', 'sprint_loop', 'sprint_out', 'ads_up', 'ads_down'],
    ),
    # SMAW (2026-11-19): fire anim = ads_fire (hip pose values, same data used for both), putaway_fast = quick drop
    'smaw': dict(
        model=os.path.join(MW3, r'model_export/viewmodel_smaw_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3, 'xanim'),
        prefix='viewmodel_smaw_',
        anims=['idle', 'fire', 'ads_fire', 'reload', 'pullout', 'putaway', 'putaway_fast',
               'sprint_in', 'sprint_loop', 'sprint_out', 'ads_up', 'ads_down'],
        alias={'fire': 'ads_fire'},
    ),
    # RPG-7 (2026-11-19): fps 24; ADS is authored on tag_torso (no tag_ads track) -> ads_torso (see main());
    # idle_empty = rocket gone; no ads_fire in MW3 (adsFireAnim = fire)
    'rpg': dict(
        model=os.path.join(MW3, r'model_export/viewmodel_rpg7_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3, 'xanim'),
        prefix='viewmodel_rpg_',
        anims=['idle', 'idle_empty', 'fire', 'ads_fire', 'reload', 'pullout', 'putaway',
               'sprint_in', 'sprint_loop', 'sprint_out', 'ads_up', 'ads_down'],
        alias={'ads_fire': 'fire'},
        ads_torso=True,
    ),
}

import smg_guns  # noqa: E402
smg_guns.add('make_scene', GUNS)


DROP_ROOTS = ('tag_origin', 'tag_sync')


def tl(t):
    return [list(t.q), list(t.p)]


def build_rig(vh, gun):
    """-> order, parent{}, rest_local{}, gun_bones(set)"""
    order, parent, rest = [], {}, {}
    L = P.local_rest(vh['bones'])
    for b, _, _ in vh['bones']:
        if b in DROP_ROOTS:
            continue
        p, t = L[b]
        if p in DROP_ROOTS:
            p, t = None, T()
        order.append(b); parent[b] = p; rest[b] = t
    G = P.local_rest(gun['bones'])
    gb = set()
    for b, _, _ in gun['bones']:
        p, t = G[b]
        if p is None:
            p, t = 'tag_weapon', T()
        order.append(b); parent[b] = p; rest[b] = t
        if b != P.GUN_ROOT:
            gb.add(b)
    return order, parent, rest, gb


def fk(order, parent, local):
    w = {}
    for b in order:
        p = parent[b]
        w[b] = (w[p] * local[b]) if p else local[b]
    return w


def bake_xmodel(m, rest_w, name, color):
    """vertices into rig rest pose (handles bind != rig rest)"""
    bind = {b: t for b, _, t in m['bones']}
    verts, groups = [], {}
    for vi, (pos, inf) in enumerate(m['verts']):
        x = [0.0, 0.0, 0.0]
        for b, w in inf:
            v = rest_w[b].apply(bind[b].inv().apply(pos))
            for k in range(3):
                x[k] += w * v[k]
            groups.setdefault(b, []).append([vi, w])
        verts.append(x)
    # MW3/BO2 winding is the reverse of right-hand-outward -> flip for Blender
    tris = [[t[1][2], t[1][1], t[1][0]] for t in m['tris']]
    uvs = [[t[2][2], t[2][1], t[2][0]] for t in m['tris']]
    mats = [t[0] for t in m['tris']]
    return dict(name=name, color=color, verts=verts, tris=tris, uvs=uvs, tri_mat=mats,
                materials=m['materials'], groups=groups)


def bake_gltf(path, rest_w, name, color):
    m = vmpreview.load_mesh(path, name)
    verts, groups = [], {}
    for vi, (pos, inf) in enumerate(m['verts']):
        x = [0.0, 0.0, 0.0]
        tot = 0.0
        for b, w in inf:
            if b not in rest_w:
                continue
            M = vmpreview.mm(vmpreview.m4(rest_w[b]), m['ibm'][b])
            for k in range(3):
                x[k] += w * (M[k][0] * pos[0] + M[k][1] * pos[1] + M[k][2] * pos[2] + M[k][3])
            tot += w
            groups.setdefault(b, []).append([vi, w])
        verts.append([c / tot for c in x] if tot else list(pos))
    tris = [[t[0], t[1], t[2]] for t in m['tris']]
    return dict(name=name, color=color, verts=verts, tris=tris, uvs=None, tri_mat=None,
                materials=[name], groups=groups)


def anim_locals(a, idle, rest, gun_bones, order, nfr, ads_hip, ads_end, kind):
    """MW3-native local transforms per frame for every rig bone"""
    out = {}
    for b in order:
        if b == 'tag_ads':
            if kind == 'ads':
                src = a
            else:
                q, p = (ads_end if kind == 'ads_pose' else ads_hip)
                out[b] = [[list(q), list(p)]] * nfr
                continue
        else:
            src = a if (a.quats.get(b) or a.trans.get(b)) else idle
        qs = src.quats.get(b) if src else None
        ts = src.trans.get(b) if src else None
        r = rest[b]
        fr = []
        for f in range(nfr):
            q = qs[min(f, len(qs) - 1)] if qs else r.q
            if ts:
                t = ts[min(f, len(ts) - 1)]
                p = tuple(x + y for x, y in zip(r.p, t)) if b in gun_bones else t
            else:
                p = r.p
            fr.append([list(q), list(p)])
        out[b] = fr
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--gun', default='acr')
    ap.add_argument('--out')
    args = ap.parse_args()
    G = GUNS[args.gun]
    out = args.out or os.path.join(HERE, 'work', args.gun, 'scene.json')
    os.makedirs(os.path.dirname(out), exist_ok=True)

    vh = P.read_xmodel_export(VIEWHANDS_MW3)
    gun = P.read_xmodel_export(G['model'])
    order, parent, rest, gun_bones = build_rig(vh, gun)
    rest_w = fk(order, parent, rest)

    def _aname(n):
        v = G.get('alias', {}).get(n, n)
        return v if v.startswith('viewmodel_') else G['prefix'] + v

    anims = {n: P.load_iw5_anim(os.path.join(G['anim_dir'], _aname(n)))
             for n in G['anims']}
    idle = anims['idle']
    # fingertip bones (j_*_3) exist in the anims and the BO2 arms but not in the MW3 viewhands model:
    # add them (parent by suffix rule, rest = idle local)
    for b in idle.bones:
        if b in parent or not b.startswith('j_') or not b[-1].isdigit():
            continue
        par = b[:-1] + str(int(b[-1]) - 1)
        if par not in parent:
            continue
        q = idle.quats.get(b)
        t = idle.trans.get(b)
        order.append(b); parent[b] = par
        rest[b] = T(q[0] if q else (0, 0, 0, 1), t[0] if t else (0, 0, 0))
        print('added bone', b, '<-', par)
    rest_w = fk(order, parent, rest)
    up = anims['ads_up']; dn = anims['ads_down']
    # some guns (MP7) animate tag_ads translation only: no rotation track -> rest rotation
    rq = tuple(rest['tag_ads'].q) if 'tag_ads' in rest else (0.0, 0.0, 0.0, 1.0)

    def _tq(a, i):
        qs = a.quats.get('tag_ads')
        return (qs[i] if qs else rq, a.trans['tag_ads'][i])
    ads_torso = G.get('ads_torso')
    if ads_torso:
        # ADS authored on tag_torso (absolute, parent space of the hip pose).  BO2 hip = rest torso.  Keep the
        # MW3 end pose, blend from the BO2 rest along the MW3 curve (progress fraction), and express the result
        # as an equivalent tag_ads track: tag_ads(f) = tt(f) * R^-1 * X so that pack's
        # torso(f) = tag_ads(f) * X^-1 * R = tt(f) exactly (X = tag_ads rest = hip state).
        Rt = rest['tag_torso']
        Xq = rest['tag_ads'] if 'tag_ads' in rest else T()
        up_p = up.trans['tag_torso']
        dn_p = dn.trans['tag_torso']
        Epos = up_p[-1]

        # MW3 hip torso H = first ADS-up frame; BO2 hip torso is the rest R, so every hip anim's children carry
        # C = H - R (ads_hip below, folded in by pack_anims); the torso track is then MW3's own curve minus C.
        # (An earlier version blended from R to the MW3 end pose and dropped C: the RPG sat in the screen
        # centre at the hip instead of at the right, user 2026-11-19.)
        Hpos = up_p[0]
        Cvec = tuple(Hpos[k] - Rt.p[k] for k in range(3))
        assert max(abs(v) for v in Rt.q[:3]) < 1e-6, 'rest torso has rotation'
        # 2026-11-25: keep the MW3 torso ROTATION too.  RPG-7 hip torso is canted (pitch 11.1, yaw 5.0 deg) and the
        # ADS end has pitch -1.6; the 11-19 version used translation only (Rt.q) and lost both.
        # Full-transform form (A0 = tag_ads rest = identity):  X = H * R^-1 (hip tag_ads),
        # tt(f) = MW3(f) * H^-1 * R  -> scene tag_ads(f) = tt * R^-1 * X = MW3(f) * R^-1, world torso = MW3(f).
        # With no rotation this reduces exactly to the old p - C form.
        up_q = up.quats.get('tag_torso')
        dn_q = dn.quats.get('tag_torso')
        H = T(tuple(up_q[0]) if up_q else tuple(Rt.q), tuple(Hpos))
        keep_rot = G.get('ads_torso_rot', True)
        if not keep_rot:
            H = T(tuple(Rt.q), tuple(Hpos))

        def tt_track(name):
            pts = up_p if name == 'ads_up' else dn_p
            qs = (up_q if name == 'ads_up' else dn_q) if keep_rot else None
            out_ = []
            for i, pp in enumerate(pts):
                q = tuple(qs[min(i, len(qs) - 1)]) if qs else tuple(Rt.q)
                out_.append(T(q, tuple(pp)) * H.inv() * Rt)
            return out_

        def equiv(tt):
            return tt * Rt.inv() * Xq
        Xq = H * Rt.inv()
        ads_hip = (tuple(Xq.q), tuple(Xq.p))
        e = equiv(tt_track('ads_up')[-1])
        ads_end = (tuple(e.q), tuple(e.p))
        print('ads via tag_torso: end %s  hip %s  rest %s  C %s' % (tuple(round(v, 3) for v in Epos), tuple(round(v, 3) for v in Hpos), tuple(round(v, 3) for v in Rt.p), tuple(round(v, 3) for v in Cvec)))
    else:
        ads_hip = _tq(dn, -1)
        ads_end = _tq(up, -1)

    acts = {}
    for n, a in anims.items():
        kind = 'ads' if n in ('ads_up', 'ads_down', 'grip_ads_up', 'grip_ads_down') else (
            'ads_pose' if (n.startswith('ads_') or n.endswith('_ads_fire')) else 'hip')
        nfr = a.frames + 1
        base_idle = anims.get('grip_idle', idle) if n.startswith('grip_') else idle
        loc = anim_locals(a, None if kind == 'ads' else base_idle, rest, gun_bones, order, nfr,
                          ads_hip, ads_end, kind)
        if kind == 'ads' and ads_torso:
            loc['tag_ads'] = [tl(equiv(t)) for t in tt_track(n)]
        if kind == 'ads':
            # ads anims carry only tag_ads: give the rest of the rig the idle pose
            il = anim_locals(base_idle, base_idle, rest, gun_bones, order, nfr, ads_hip, ads_end, 'hip')
            for b in order:
                if b != 'tag_ads':
                    loc[b] = il[b]
        animated = sorted(set(b for b in a.bones if a.raw_tracks.get(b, ('none', 'none')) != ('none', 'none')))
        acts[n] = dict(fps=a.fps, frames=a.frames, looped=a.looped, notes=a.notes, kind=kind,
                       src_bones=animated, bones=loc)

    meshes = [
        bake_xmodel(gun, rest_w, 'gun_' + args.gun, (0.25, 0.25, 0.27)),
        bake_xmodel(vh, rest_w, 'arms_mw3', (0.55, 0.45, 0.35)),
        bake_gltf(VIEWHANDS_BO2, rest_w, 'arms_bo2', (0.75, 0.6, 0.48)),
    ]
    if G.get('scope_model'):
        sm = P.read_xmodel_export(G['scope_model'])
        meshes.append(bake_xmodel(sm, rest_w, 'scope_' + args.gun, (0.20, 0.20, 0.22)))
    scene = dict(gun=args.gun, order=order, parent=parent,
                 rest={b: tl(rest[b]) for b in order}, gun_bones=sorted(gun_bones),
                 ads_hip=[list(ads_hip[0]), list(ads_hip[1])], ads_end=[list(ads_end[0]), list(ads_end[1])],
                 meshes=meshes, actions=acts)
    json.dump(scene, open(out, 'w'), separators=(',', ':'))
    print('wrote %s  (%d bones, %d actions, %.1f MB)' % (out, len(order), len(acts), os.path.getsize(out) / 1e6))
    for n, a in acts.items():
        print('  %-20s %-8s frames=%3d looped=%s notes=%d' % (n, a['kind'], a['frames'], a['looped'], len(a['notes'])))


if __name__ == '__main__':
    main()
