"""Scale the amplitude of the stock face anims (pf_*) per bone group (2026-12-03, cases\\face_research.md).

The stock pf_* are made for realistic male faces; on anime faces (face_rig) the mouth moves far too much.
Rotations are absolute local quats -> the motion is the delta from the stock bind rotation, scaled by slerp;
translations are offsets on the bind pose -> multiplied. The delta part of the xanim is kept (physbake.splice).

    python -I facetune.py [--mouth 0.25] [--jaw 0.35] [--lid 1.0] [--eye 1.0] [--brow 1.0] [--out DIR]
                          [--no-blink | --blink-open 14 --blink-close 21 --blink-angle 25 --blink-lower 0.3]
Defaults = user-approved mouth / jaw (2026-12-03) + anime blink remap (needs face_rig lid_depth pivots).
-> DIR (default research\\face\\tuned_pf\\) holds pf_casual_idle ... pf_death + tune.json
"""
import argparse, json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'AnimForge'))
import xanim  # noqa: E402
import physbake  # noqa: E402
from charforge import gltf_load, TPL_BODY  # noqa: E402

PF_DIR = os.path.join(HERE, 'research', 'face', 'stock_pf_xanim')
PF_NAMES = ('pf_casual_idle', 'pf_alert_idle', 'pf_firing', 'pf_melee', 'pf_pain', 'pf_death')
# bone prefix -> group (first match wins)
GROUPS = [('j_jaw', 'jaw'), ('j_tongue', 'jaw'), ('j_chin', 'jaw'),
          ('j_lip', 'mouth'), ('j_mouth', 'mouth'), ('j_levator', 'mouth'), ('j_cheek', 'mouth'),
          ('j_eye_lid', 'lid'), ('j_eyeball', 'eye'),
          ('j_brow', 'brow'), ('j_forehead', 'brow'), ('j_bridge', 'brow'), ('j_nose', 'mouth')]


def group_of(bone):
    for p, g in GROUPS:
        if bone.startswith(p):
            return g
    return None


def qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)


def qconj(q):
    return (-q[0], -q[1], -q[2], q[3])


def qpow(q, k):
    """q^k for a unit quat (scale the rotation angle by k, same axis)."""
    if q[3] < 0:
        q = tuple(-c for c in q)
    w = max(-1.0, min(1.0, q[3]))
    ang = math.acos(w)
    s = math.sin(ang)
    if s < 1e-9:
        return (0.0, 0.0, 0.0, 1.0)
    f = math.sin(ang * k) / s
    return (q[0] * f, q[1] * f, q[2] * f, math.cos(ang * k))


def bind_rotations():
    g, _ = gltf_load(TPL_BODY)
    rot = {n['name']: tuple(n.get('rotation', (0, 0, 0, 1))) for n in g['nodes']}
    common = rot['j_jaw']  # every stock face bone under head has this local rotation
    bind_rotations.pos = {n['name']: tuple(n.get('translation', (0, 0, 0))) for n in g['nodes']}  # head space
    return rot, common


def tune(a, scales, rot, common):
    changed = {}
    for b in a.bones:
        g = group_of(b)
        k = scales.get(g, 1.0) if g else 1.0
        if k == 1.0:
            continue
        q = a.quats.get(b)
        if q:
            qb = rot.get(b, common)
            a.quats[b] = [qmul(qb, qpow(qmul(qconj(qb), x), k)) for x in q]
        t = a.trans.get(b)
        if t:
            a.trans[b] = [tuple(c * k for c in v) for v in t]
        changed[b] = k
    return changed


def smoothstep(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def blink_remap(a, rot, common, open_deg, close_deg, angle_deg, lower_frac):
    """Anime blink (2026-12-03): the stock upper lids rest half-lowered (4-12 deg), hold one-sided squints
    (left 17 deg while right is 1-5) and blink on both sides at once (23-26 deg). Blink factor
    s = smoothstep((mean of both upper-lid angles - open) / (close - open)), the same for both eyes, so rests and
    squints become open eyes and only real blinks close them. Upper lid -> angle_deg * s about local +X (stock
    blink axis; the lid pivots sit behind the eye, CharForge face_rig lid_depth); lower lid rises
    lower_frac * angle_deg * s about -X. The stock lid motion is dropped."""
    tops = ['j_eye_lid_top_le', 'j_eye_lid_top_ri']
    if not all(a.quats.get(t) for t in tops):
        return

    def ang_of(b, x):
        d = qmul(qconj(rot.get(b, common)), x)
        return 2 * math.degrees(math.acos(min(1.0, abs(d[3]))))

    def about(axis, deg):
        h = math.radians(deg) / 2
        return (axis[0] * math.sin(h), axis[1] * math.sin(h), axis[2] * math.sin(h), math.cos(h))

    ql, qr = a.quats[tops[0]], a.quats[tops[1]]
    s = [smoothstep(((ang_of(tops[0], x) + ang_of(tops[1], y)) / 2 - open_deg) / (close_deg - open_deg))
         for x, y in zip(ql, qr)]
    for side in ('le', 'ri'):
        top, bot = 'j_eye_lid_top_' + side, 'j_eye_lid_bot_' + side
        qb = rot.get(top, common)
        a.quats[top] = [qmul(qb, about((1.0, 0.0, 0.0), angle_deg * f)) for f in s]
        if a.trans.get(top):
            a.trans[top] = [(0.0, 0.0, 0.0)] * len(s)
        if bot in a.bones:
            qbb = rot.get(bot, common)
            a.quats[bot] = [qmul(qbb, about((-1.0, 0.0, 0.0), angle_deg * lower_frac * f)) for f in s]
            if a.trans.get(bot):
                a.trans[bot] = [(0.0, 0.0, 0.0)] * len(s)


def death_face(a, rot, common, pos, ramp, lid_deg, lower_frac, jaw_deg, corner_k, brow_k):
    """Dazed death face (2026-12-03, user: half-closed eyes, mouth slightly open, 'just woke up', no blinking).
    `a` is the UNTUNED stock pf_death (non-looping, so the engine holds the last frame on the corpse).
    Target: upper lids lid_deg about +X (25 = closed with face_rig lid_depth), lower lids lower_frac of it about
    -X; jaw open jaw_deg about local +X with the lower lips carried round the jaw pivot (offset in head space,
    from the stock bone positions `pos`), mouth corners corner_k of that; brows brow_k of the stock last frame;
    every other face bone at bind (the stock death mouth reads as a smirk on anime faces).
    Frame 0 is the bind pose; smoothstep ease to the target over `ramp` frames, then hold (ramp 0: target from frame 0)."""
    def about(axis, deg):
        h = math.radians(deg) / 2
        return (axis[0] * math.sin(h), axis[1] * math.sin(h), axis[2] * math.sin(h), math.cos(h))

    def rotv(q, v):
        return qmul(qmul(q, (v[0], v[1], v[2], 0.0)), qconj(q))[:3]

    n = max(len(v) for v in list(a.quats.values()) + list(a.trans.values()) if v)
    # ramp 0: every frame is the target (corpses freeze the face anim when ragdoll starts, 0.2-1 s in, or at once
    # for deaths in the air, so an ease-in left early-ragdoll deaths with half-shut eyes; 2026-12-03)
    ease = [1.0] * n if ramp <= 0 else [smoothstep(i / float(ramp)) for i in range(n)]
    jq = about(rotv(rot.get('j_jaw', common), (1.0, 0.0, 0.0)), jaw_deg)  # jaw rotation in head space
    pj = pos['j_jaw']

    def carried(b, k):
        p = pos[b]
        d = rotv(jq, tuple(x - y for x, y in zip(p, pj)))
        return tuple(k * (x + y - z) for x, y, z in zip(d, pj, p))

    for b in a.bones:
        g = group_of(b)
        qb = rot.get(b, common)
        tq, tt = qb, (0.0, 0.0, 0.0)
        if b.startswith('j_eye_lid_'):
            ax, deg = ((1.0, 0.0, 0.0), lid_deg) if '_top_' in b else ((-1.0, 0.0, 0.0), lid_deg * lower_frac)
            tq = qmul(qb, about(ax, deg))
        elif b == 'j_jaw':
            tq = qmul(qb, about((1.0, 0.0, 0.0), jaw_deg))
        elif b in ('j_lip_bot_le', 'j_lip_bot_ri') and b in pos:
            tt = carried(b, 1.0)
        elif b in ('j_mouth_le', 'j_mouth_ri') and b in pos:
            tt = carried(b, corner_k)
        elif g == 'brow':
            q, t = a.quats.get(b), a.trans.get(b)
            if q:
                tq = qmul(qb, qpow(qmul(qconj(qb), q[-1]), brow_k))
            if t:
                tt = tuple(c * brow_k for c in t[-1])
        if a.quats.get(b):
            a.quats[b] = [qmul(qb, qpow(qmul(qconj(qb), tq), e)) for e in ease[:len(a.quats[b])]]
        if a.trans.get(b):
            a.trans[b] = [tuple(c * e for c in tt) for e in ease[:len(a.trans[b])]]


def face_bones():
    """Stock face rig bones = the bones the stock pf_death animates."""
    a, _ = physbake.split(open(os.path.join(PF_DIR, 'pf_death'), 'rb').read())
    return set(a.bones)


def strip_face(data, bones):
    """Body xanim bytes without its face-bone tracks (None when it has none). 2026-12-03 user test 5: 22 stock
    death anims (melee_back, headshot, shotgun, stand_death_legs, neckdeath_thrash, ...) carry near-neutral
    face tracks; the engine blends them with the face-tree pf_death, so the corpse eyes only half reach the
    death pose (back knife / back shot deaths). Stripped copies override the stock ones by name."""
    a, off = physbake.split(data)
    drop = [b for b in a.bones if b in bones]
    if not drop:
        return None
    ref = {b: (a.quats.get(b), a.trans.get(b)) for b in a.bones if b not in bones}
    for b in drop:
        a.bones.remove(b)
        a.quats.pop(b, None)
        a.trans.pop(b, None)
        a.raw_tracks.pop(b, None)
    out = physbake.splice(data, a, off)
    back, _ = physbake.split(out)
    if back.bones != a.bones or back.notes != a.notes or back.frames != a.frames:
        raise SystemExit('strip_face: read-back bones / notes / frames differ')
    err = 0.0
    for b, (q, t) in ref.items():
        for x, y in zip(q or [], back.quats.get(b) or []):
            err = max(err, 1 - abs(sum(i * j for i, j in zip(x, y))))
        for x, y in zip(t or [], back.trans.get(b) or []):
            err = max(err, max(abs(i - j) for i, j in zip(x, y)))
    if err > 0.01:
        raise SystemExit('strip_face: read-back differs by %.4f' % err)
    return out


def strip_deaths(out_dir, log=print):
    """Every stock pb_*death* anim with face tracks -> out_dir, face tracks removed."""
    src = physbake.ensure_stock(log)
    bones = face_bones()
    os.makedirs(out_dir, exist_ok=True)
    for f in os.listdir(out_dir):
        os.remove(os.path.join(out_dir, f))
    names = []
    for n in sorted(os.listdir(src)):
        if not (n.startswith('pb_') and 'death' in n):
            continue
        out = strip_face(open(os.path.join(src, n), 'rb').read(), bones)
        if out is not None:
            open(os.path.join(out_dir, n), 'wb').write(out)
            names.append(n)
    log('stripped face tracks from %d stock death anims -> %s' % (len(names), out_dir))
    return names


def main():
    ap = argparse.ArgumentParser()
    for g, d in (('mouth', 0.25), ('jaw', 0.35), ('lid', 1.0), ('eye', 1.0), ('brow', 1.0)):
        ap.add_argument('--' + g, type=float, default=d)
    ap.add_argument('--no-blink', action='store_true', help='keep the stock lid motion (only --lid scaling)')
    ap.add_argument('--blink-open', type=float, default=14.0, help='mean stock upper-lid angle still fully open (deg)')
    ap.add_argument('--blink-close', type=float, default=21.0, help='mean stock upper-lid angle fully closed (deg)')
    ap.add_argument('--blink-angle', type=float, default=25.0, help='output closed angle (deg)')
    ap.add_argument('--blink-lower', type=float, default=0.3, help='lower lid angle, fraction of blink-angle')
    ap.add_argument('--stock-death', action='store_true', help='pf_death = scaled stock instead of the dazed face')
    ap.add_argument('--death-lid', type=float, default=14.0, help='dazed death: upper lid angle (deg, 25 = closed)')
    ap.add_argument('--death-jaw', type=float, default=3.0, help='dazed death: jaw open (deg), lower lips follow')
    ap.add_argument('--death-corner', type=float, default=0.5, help='dazed death: mouth corners, fraction of jaw')
    ap.add_argument('--death-brow', type=float, default=0.3, help='dazed death: brows, fraction of stock last frame')
    ap.add_argument('--death-ramp', type=int, default=0, help='dazed death: frames to ease in (30 fps)')
    ap.add_argument('--src', default=PF_DIR)
    ap.add_argument('--out', default=os.path.join(HERE, 'research', 'face', 'tuned_pf'))
    ap.add_argument('--deaths-out', default=os.path.join(HERE, 'research', 'face', 'tuned_death'),
                    help='stock death anims without face tracks (see strip_face)')
    a = ap.parse_args()
    scales = {g: getattr(a, g) for g in ('mouth', 'jaw', 'lid', 'eye', 'brow')}
    rot, common = bind_rotations()
    pos = bind_rotations.pos
    os.makedirs(a.out, exist_ok=True)
    for n in PF_NAMES:
        orig = open(os.path.join(a.src, n), 'rb').read()
        anim, off = physbake.split(orig)
        if n == 'pf_death' and not a.stock_death:
            death_face(anim, rot, common, pos, a.death_ramp, a.death_lid, a.blink_lower, a.death_jaw,
                       a.death_corner, a.death_brow)
        else:
            tune(anim, scales, rot, common)
        if not a.no_blink and not (n == 'pf_death' and not a.stock_death):
            blink_remap(anim, rot, common, a.blink_open, a.blink_close, a.blink_angle, a.blink_lower)
        data = physbake.splice(orig, anim, off)
        open(os.path.join(a.out, n), 'wb').write(data)
        # self-check: read back, compare with the tuned tracks
        back, _ = physbake.split(data)
        err = 0.0
        for b in anim.bones:
            for x, y in zip(anim.quats.get(b) or [], back.quats.get(b) or []):
                err = max(err, 1 - abs(sum(i * j for i, j in zip(x, y))))
            for x, y in zip(anim.trans.get(b) or [], back.trans.get(b) or []):
                err = max(err, max(abs(i - j) for i, j in zip(x, y)))
        if err > 0.01:
            raise SystemExit('%s: read-back differs by %.4f' % (n, err))
        print('%-16s %3d frames %2d bones  read-back ok (max err %.5f)' % (n, anim.frames, len(anim.bones), err))
    json.dump({'scales': scales, 'blink': None if a.no_blink else {'open': a.blink_open, 'close': a.blink_close, 'angle': a.blink_angle, 'lower': a.blink_lower}, 'death': None if a.stock_death else {'lid': a.death_lid, 'jaw': a.death_jaw, 'corner': a.death_corner, 'brow': a.death_brow, 'ramp': a.death_ramp}, 'src': os.path.relpath(a.src, HERE)}, open(os.path.join(a.out, 'tune.json'), 'w'),
              indent=1)
    print('scales %s -> %s' % (scales, a.out))
    strip_deaths(a.deaths_out)


if __name__ == '__main__':
    main()
