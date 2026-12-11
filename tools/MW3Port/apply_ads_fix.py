"""Bake an iron-sight alignment fix into work/<gun>/edited.json (ads_up / ads_down, tag_ads track).

Why (2026-11-28, user): MP7 / PP90M1 iron sights sat above the screen centre, Desert Eagle below it.
Method (measured in Blender, camera space, ADS end pose, see cases/ads_alignment.md):
  flat-top sight picture = front post tip AND rear sight top both on the centre line.
  With y = height above the view axis, d = distance in front of the eye:  y' = y + t + theta*d
  -> theta = -(yP - yR)/(dP - dR),  t = -(yR + theta*dR)     (rigid move about the eye: raise t, pitch up theta)
Applied as  tag_ads' = Adj_s * tag_ads  with Adj = T(0,0,t) * Ry(-theta) about the camera (origin, X forward, Z up)
and s = ADS progress (0 hip .. 1 full ADS, distance along the tag_ads path, same ramp as blender_ads_drop.py).
The values are relative to the edited.json state at the time of measuring (MP7 already contains its +0.14 drop).

    python -I apply_ads_fix.py --gun mp7            # backs up to edited.json.bak_1128, marks actions 'ads_fix'
    python -I apply_ads_fix.py --gun mp7 --restore
Then: pack_anims --gun <g>; verify_pack --gun <g>; build_mod --gun <g> --install.
(ads_fire needs nothing: BO2 keeps tag_torso from ads_up, ads_fire children are relative to it.)
"""
import argparse, json, math, os, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
# gun: (theta rad, t inches)
FIX = {
    'mp7': (-0.00107192, -0.12544217),
    'pp90m1': (-0.01626415, 0.16261056),
    'deserteagle': (0.01101314, -0.09220541),
}


def qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)


def rot_y(phi, p):
    c, s = math.cos(phi), math.sin(phi)
    x, y, z = p
    return (x * c + z * s, y, -x * s + z * c)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--gun', required=True)
    ap.add_argument('--restore', action='store_true')
    a = ap.parse_args()
    path = os.path.join(HERE, 'work', a.gun, 'edited.json')
    bak = path + '.bak_1128'
    if a.restore:
        shutil.copyfile(bak, path)
        print('restored', path)
        return
    theta, t = FIX[a.gun]
    d = json.load(open(path))
    acts = d['actions']
    if any('ads_fix' in acts[n] for n in ('ads_up', 'ads_down')):
        raise SystemExit('already applied (use --restore first)')
    if not os.path.isfile(bak):
        shutil.copyfile(path, bak)
    phi = -theta
    for nm in ('ads_up', 'ads_down'):
        tr = acts[nm]['bones']['tag_ads']
        ps = [x[1] for x in tr]
        start, end = (ps[0], ps[-1]) if nm == 'ads_up' else (ps[-1], ps[0])
        span = math.dist(start, end) or 1.0
        for i, (q, p) in enumerate(tr):
            s = min(1.0, math.dist(ps[i], start) / span)
            qa = (0.0, math.sin(phi * s / 2), 0.0, math.cos(phi * s / 2))
            p2 = rot_y(phi * s, p)
            tr[i] = [list(qmul(qa, q)), [p2[0], p2[1], p2[2] + t * s]]
        acts[nm]['ads_fix'] = [theta, t]
    json.dump(d, open(path, 'w'))
    print(a.gun, 'applied theta %.5f t %.4f' % (theta, t))


if __name__ == '__main__':
    main()
