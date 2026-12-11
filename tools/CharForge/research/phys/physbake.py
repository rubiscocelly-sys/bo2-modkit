"""Offline secondary-motion bake for CharForge chain bones (j_sk_<chain>_<k>), 2026-11-08.

For every stock player anim: forward kinematics of the character's own skeleton (built lod0 glTF), a
Verlet chain hanging from the chain root (gravity, air drag from the movement speed guessed from the anim
name, bend stiffness, capsule collision against torso / thighs), looped anims warmed up and seam-fixed,
then the result as local rotations of the chain bones, appended to the anim's bone part (stock header and
delta bytes kept, see delta_tools). Engine facts this relies on (tested in game):
  - mod.ff xanims override the stock ones by name;
  - a bone is blended only between anims that HAVE a track for it: an anim without the track does not
    pull it back to the bind pose, the bone snaps when the last anim with the track fades out -> every
    full-body anim that can play must carry the chain tracks.

python -I physbake.py <package> <stock xanim dir> <out xanim dir> [--only regex] [--params json]
"""
import os, sys, re, json, math

HERE = os.path.dirname(os.path.abspath(__file__))
CF = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, CF)
sys.path.insert(0, HERE)
from charforge import (gltf_load, gltf_accessor, quat_mat, mmul, mvec, add, sub, mul, dot, cross, length,  # noqa
                       norm, transpose, rot_between, I3)
from delta_tools import split, splice  # noqa: E402

DEFAULTS = {
    'gravity': 386.0,      # in/s^2
    'air': 0.4,            # drag 1/s: lift angle ~ atan(air * speed / g) -> ~16 deg at sprint (+ bounce, lean)
    'damping': 0.005,      # velocity loss per substep
    'rel_damping': 0.05,   # loss of the velocity relative to the chain root per substep (anti-flailing)
    'bend': 0.0,           # pull toward the straight continuation of the previous segment (per iteration)
    'root': 0.0,           # pull of the first segment toward its bind direction in the chest frame
    'max_root': 60.0,      # deg, first segment vs its bind direction (chest frame)
    'max_bend': 25.0,      # deg, between consecutive segments
    'iterations': 4,
    'substeps': 4,
    'radius': 1.0,         # particle radius, in
    'warm_loops': 3,
    'warm_static': 2.0,    # s of the first frame held still before a non-looping anim
}

FRONT, LEFT, UP = (1.0, 0.0, 0.0), (0.0, 0.0, -1.0), (0.0, 1.0, 0.0)  # COD glTF space
SPEED = {'sprint': 285.0, 'run': 190.0, 'crouchrun': 110.0, 'walk': 80.0, 'crouchwalk': 60.0, 'crawl': 30.0}


# ------------------------------------------------------------------ math

def mat_quat(m):
    t = m[0][0] + m[1][1] + m[2][2]
    if t > 0:
        s = math.sqrt(t + 1.0) * 2
        q = ((m[2][1] - m[1][2]) / s, (m[0][2] - m[2][0]) / s, (m[1][0] - m[0][1]) / s, 0.25 * s)
    elif m[0][0] > m[1][1] and m[0][0] > m[2][2]:
        s = math.sqrt(1.0 + m[0][0] - m[1][1] - m[2][2]) * 2
        q = (0.25 * s, (m[0][1] + m[1][0]) / s, (m[0][2] + m[2][0]) / s, (m[2][1] - m[1][2]) / s)
    elif m[1][1] > m[2][2]:
        s = math.sqrt(1.0 + m[1][1] - m[0][0] - m[2][2]) * 2
        q = ((m[0][1] + m[1][0]) / s, 0.25 * s, (m[1][2] + m[2][1]) / s, (m[0][2] - m[2][0]) / s)
    else:
        s = math.sqrt(1.0 + m[2][2] - m[0][0] - m[1][1]) * 2
        q = ((m[0][2] + m[2][0]) / s, (m[1][2] + m[2][1]) / s, 0.25 * s, (m[1][0] - m[0][1]) / s)
    n = math.sqrt(sum(v * v for v in q))
    return tuple(v / n for v in q)


def lerp(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def mlerp(A, B, t):
    """Blend two rotation matrices (small steps between frames) and re-orthonormalize."""
    M = [[A[i][j] + (B[i][j] - A[i][j]) * t for j in range(3)] for i in range(3)]
    x = norm((M[0][0], M[1][0], M[2][0]))
    y = (M[0][1], M[1][1], M[2][1])
    z = norm(cross(x, y))
    y = cross(z, x)
    return ((x[0], y[0], z[0]), (x[1], y[1], z[1]), (x[2], y[2], z[2]))


def seg_closest(p, a, b):
    ab = sub(b, a)
    t = dot(sub(p, a), ab) / (dot(ab, ab) or 1e-9)
    return add(a, mul(ab, max(0.0, min(1.0, t))))


# ------------------------------------------------------------------ rig

COLLIDERS = [('j_spinelower', 'j_spine4', 'torso'), ('j_spine4', 'j_neck', 'chest'),
             ('j_hip_le', 'j_knee_le', 'thigh'), ('j_hip_ri', 'j_knee_ri', 'thigh'),
             ('j_knee_le', 'j_ankle_le', 'shin'), ('j_knee_ri', 'j_ankle_ri', 'shin')]


class Rig:
    def __init__(self, gltf_path, chain):
        g, bufs = gltf_load(gltf_path)
        self.nodes = g['nodes']
        self.parent = {c: i for i, n in enumerate(self.nodes) for c in n.get('children', [])}
        self.index = {n.get('name'): i for i, n in enumerate(self.nodes) if n.get('name')}
        self.chain = ['j_sk_%s_%d' % (chain, k + 1) for k in range(64) if 'j_sk_%s_%d' % (chain, k + 1) in self.index]
        if not self.chain:
            raise SystemExit('no chain bones j_sk_%s_* in %s' % (chain, gltf_path))
        self.chain_parent = self.nodes[self.parent[self.index[self.chain[0]]]]['name']
        segs = [tuple(self.nodes[self.index[b]]['translation']) for b in self.chain[1:]]
        segs.append(segs[-1])  # tip: last segment repeats the previous one
        self.segs = segs        # rest segment vectors, chain-parent frame (all chain rotations identity)
        self.root_off = tuple(self.nodes[self.index[self.chain[0]]]['translation'])
        need = {self.chain_parent} | {b for c in COLLIDERS for b in c[:2]}
        keep = set()
        for nm in need:
            i = self.index[nm]
            while i is not None:
                keep.add(i)
                i = self.parent.get(i)
        self.order = sorted(keep, key=self.depth)
        self.radii = self.measure_radii(g, bufs)

    def depth(self, i):
        d = 0
        while i in self.parent:
            i = self.parent[i]
            d += 1
        return d

    def fk(self, anim=None, f=0):
        W = {}
        for i in self.order:
            n = self.nodes[i]
            nm = n.get('name')
            q = n.get('rotation', [0, 0, 0, 1])
            t = tuple(n.get('translation', [0, 0, 0]))
            if anim is not None and nm in anim.quats and anim.quats[nm] is not None:
                q = anim.quats[nm][f]
            if anim is not None and nm in anim.trans and anim.trans[nm] is not None:
                t = add(t, anim.trans[nm][f])
            R = quat_mat(q)
            p = self.parent.get(i)
            if p in W:
                PR, Pt = W[p]
                R, t = mmul(PR, R), add(mvec(PR, t), Pt)
            W[i] = (R, t)
        return {self.nodes[i].get('name'): W[i] for i in self.order}

    def measure_radii(self, g, bufs):
        """Capsule radii from the mesh (median distance of the non-hair verts skinned mostly to the
        capsule's bones), capped so the chain's bind pose is not inside a capsule."""
        joints = [g['nodes'][j]['name'] for j in g['skins'][0]['joints']]
        W = self.fk()
        groups = {'torso': {'pelvis', 'back_low', 'j_spinelower', 'back_mid', 'j_spineupper'},
                  'chest': {'j_spine4', 'back_mid'}, 'thigh': {'j_hip_le', 'j_hip_ri', 'j_hiptwist_le', 'j_hiptwist_ri'},
                  'shin': {'j_knee_le', 'j_knee_ri'}}
        dists = {k: [] for k in groups}
        for mesh in g['meshes']:
            for p in mesh['primitives']:
                if 'hair' in g['materials'][p['material']]['name'].lower():
                    continue
                A = p['attributes']
                P = gltf_accessor(g, bufs, A['POSITION'])
                J = gltf_accessor(g, bufs, A['JOINTS_0'])
                Wt = gltf_accessor(g, bufs, A['WEIGHTS_0'])
                for v, j, w in zip(P, J, Wt):
                    b = joints[j[max(range(4), key=lambda k: w[k])]]
                    for a, bb, kind in COLLIDERS:
                        if b in groups[kind]:
                            c = seg_closest(v, W[a][1], W[bb][1])
                            dists[kind].append(length(sub(v, c)))
                            break
        radii = {}
        cap = {'torso': 7.0, 'chest': 7.0, 'thigh': 4.5, 'shin': 3.5}  # clothes / skirts inflate the median
        for kind, ds in dists.items():
            ds.sort()
            radii[kind] = min(cap[kind], ds[len(ds) * 35 // 100] if ds else 3.0)
        # cap: the chain at rest must be outside (it was modelled there)
        pts = self.rest_points(W)
        for a, bb, kind in COLLIDERS:
            for x in pts[1:]:
                d = length(sub(x, seg_closest(x, W[a][1], W[bb][1])))
                radii[kind] = min(radii[kind], d - 0.3)
        return radii

    def rest_points(self, W):
        PR, Pt = W[self.chain_parent]
        x = [add(Pt, mvec(PR, self.root_off))]
        for s in self.segs:
            x.append(add(x[-1], mvec(PR, s)))
        return x


# ------------------------------------------------------------------ movement guessed from the anim name

def movement(name, nframes):
    """Per-frame body velocity (COD glTF space, in/s)."""
    n = name.lower()
    d = FRONT
    if re.search(r'(back|_b_|_b$|_bk|run_b)', n):
        d = mul(FRONT, -1)
    elif re.search(r'(left|_l_|_l$)', n) and 'turn' not in n:
        d = LEFT
    elif re.search(r'(right|_r_|_r$)', n) and 'turn' not in n:
        d = mul(LEFT, -1)
    crouch = 'crouch' in n
    if 'prone2sprint' in n:
        prof = ('ramp', 0.0, SPEED['sprint'])
    elif 'prone2crouchrun' in n:
        prof = ('ramp', 0.0, SPEED['crouchrun'])
    elif 'run2idle' in n or '_2_idle' in n or 'death_run' in n or 'crouchrun_death' in n or 'dive_prone' in n \
            and 'land' not in n:
        prof = ('ramp', SPEED['crouchrun'] if crouch else SPEED['run'], 0.0)
    elif 'turn' in n or 'death' in n or 'idle' in n or 'alert' in n or 'ads' in n:
        prof = ('const', 0.0)
    elif 'sprint' in n:
        prof = ('const', SPEED['sprint'])
    elif 'crawl' in n or ('prone' in n and re.search(r'(forward|back|left|right)', n)):
        prof = ('const', SPEED['crawl'])
    elif 'run' in n:
        prof = ('const', SPEED['crouchrun'] if crouch else SPEED['run'])
    elif 'walk' in n:
        prof = ('const', SPEED['crouchwalk'] if crouch else SPEED['walk'])
    else:
        prof = ('const', 0.0)
    out = []
    for f in range(nframes):
        t = f / max(1, nframes - 1)
        s = prof[1] if prof[0] == 'const' else prof[1] + (prof[2] - prof[1]) * t
        out.append(mul(d, s))
    return out, prof


# ------------------------------------------------------------------ simulation

def simulate(rig, anim, name, P):
    nf = anim.frames + 1
    fps = float(anim.fps or 30)
    frames = [rig.fk(anim, f) for f in range(nf)]
    vel, prof = movement(name, nf)
    sub_n = P['substeps']
    dt = 1.0 / fps / sub_n
    g = mul(UP, -P['gravity'])
    lens = [length(s) for s in rig.segs]

    def state_at(f, t):
        A, B = frames[f], frames[min(f + 1, nf - 1)]
        PR = mlerp(A[rig.chain_parent][0], B[rig.chain_parent][0], t)
        Pt = lerp(A[rig.chain_parent][1], B[rig.chain_parent][1], t)
        caps = [(lerp(A[a][1], B[a][1], t), lerp(A[b][1], B[b][1], t), rig.radii[k] + P['radius'])
                for a, b, k in COLLIDERS]
        v = lerp(vel[f], vel[min(f + 1, nf - 1)], t)
        return PR, Pt, caps, v

    PR0, Pt0, _, _ = state_at(0, 0.0)
    x = [add(Pt0, mvec(PR0, rig.root_off))]
    for s in rig.segs:
        x.append(add(x[-1], mvec(PR0, s)))
    xp = list(x)
    last_root = [x[0]]
    cos_root, cos_bend = math.cos(math.radians(P['max_root'])), math.cos(math.radians(P['max_bend']))

    def limit(d, ref, cos_lim):
        """Rotate unit direction d toward unit ref until the angle is at most acos(cos_lim)."""
        c = dot(d, ref)
        if c >= cos_lim:
            return d
        perp = sub(d, mul(ref, c))
        if length(perp) < 1e-9:
            perp = cross(ref, (0.0, 0.0, 1.0))
        perp = norm(perp)
        s = math.sqrt(max(0.0, 1 - cos_lim * cos_lim))
        return add(mul(ref, cos_lim), mul(perp, s))

    def step(PR, Pt, caps, v):
        nonlocal x, xp
        root = add(Pt, mvec(PR, rig.root_off))
        vroot = mul(sub(root, last_root[0]), 1.0 / dt)
        last_root[0] = root
        new = [root]
        for i in range(1, len(x)):
            vp = mul(sub(x[i], xp[i]), 1.0 / dt)
            # damping of the motion relative to the chest (stops flailing) + a little absolute damping
            vp = sub(mul(vp, 1.0 - P['damping']), mul(sub(vp, vroot), P['rel_damping']))
            acc = add(g, mul(add(vp, v), -P['air']))  # drag against the air (body moves at v)
            new.append(add(add(x[i], mul(vp, dt)), mul(acc, dt * dt)))
        xp, x = x, new
        for _ in range(P['iterations']):
            x[0] = root
            for i in range(1, len(x)):
                ref = norm(mvec(PR, rig.segs[0])) if i == 1 else norm(sub(x[i - 1], x[i - 2]))
                tgt = add(x[i - 1], mul(ref, lens[i - 1]))
                x[i] = lerp(x[i], tgt, P['root'] if i == 1 else P['bend'])
                for a, b, r in caps:
                    c = seg_closest(x[i], a, b)
                    dv = sub(x[i], c)
                    d = length(dv)
                    if d < r:
                        x[i] = add(c, mul(dv, r / (d or 1e-6)))
                dv = limit(norm(sub(x[i], x[i - 1])), ref, cos_root if i == 1 else cos_bend)
                x[i] = add(x[i - 1], mul(dv, lens[i - 1]))

    def run_frames(record):
        out = []
        for f in range(nf - 1 if anim.looped else nf):
            for s in range(sub_n):
                step(*state_at(f, s / float(sub_n)))
            if record:
                out.append(list(x))
        return out

    # run_frames records the states at times 1..; prepend the state at time 0 -> rec[f] = state at frame f
    if anim.looped:
        st = state_at(0, 0.0)
        for _ in range(int(0.5 * fps * sub_n)):
            step(*st)
        for _ in range(P['warm_loops']):
            run_frames(False)
        rec = [list(x)] + run_frames(True)          # frames 0..N (N == 0 of the next loop)
    else:
        st = state_at(0, 0.0)
        for _ in range(int(P['warm_static'] * fps * sub_n)):
            step(*st)
        rec = [list(x)] + run_frames(True)[:-1]     # frames 0..N
    return frames, rec, prof


def to_local(rig, frames, rec, looped):
    """Particle positions -> chain-local quats per frame; looped anims get the seam spread over the loop."""
    nf = len(frames)
    rel = []
    for f in range(nf):
        PR, Pt = frames[f][rig.chain_parent]
        RT = transpose(PR)
        rel.append([mvec(RT, sub(p, rec[f][0])) for p in rec[f]])
    if looped:
        err = [sub(a, b) for a, b in zip(rel[0], rel[-1])]
        for f in range(nf):
            t = f / float(nf - 1)
            rel[f] = [add(p, mul(e, t)) for p, e in zip(rel[f], err)]
    out = {b: [] for b in rig.chain}
    for f in range(nf):
        Wp = I3  # in chain-parent frame
        for k, b in enumerate(rig.chain):
            d = mvec(transpose(Wp), sub(rel[f][k + 1], rel[f][k]))
            Rl = rot_between(rig.segs[k], d)
            out[b].append(mat_quat(Rl))
            Wp = mmul(Wp, Rl)
    return out


def bake_file(rig, src, dst, P):
    orig = open(src, 'rb').read()
    a, o = split(orig)
    frames, rec, prof = simulate(rig, a, os.path.basename(src), P)
    ang = [math.degrees(math.acos(max(-1.0, min(1.0, dot(norm(sub(r[-1], r[0])), (0.0, -1.0, 0.0)))))) for r in rec]
    back = [norm(sub(r[-1], r[0]))[0] for r in rec]
    prof = prof + ('angle from vertical min/mean/max %.0f/%.0f/%.0f, backward %.2f' % (
        min(ang), sum(ang) / len(ang), max(ang), -sum(back) / len(back)),)
    tracks = to_local(rig, frames, rec, a.looped)
    for b in rig.chain:
        if b in a.bones:
            a.bones.remove(b)
        a.bones.append(b)
        a.quats[b] = tracks[b]
        a.trans[b] = None
    data = splice(orig, a, o)
    split(data)
    open(dst, 'wb').write(data)
    return prof, tracks


def main():
    args = sys.argv[1:]
    only = None
    P = dict(DEFAULTS)
    if '--only' in args:
        i = args.index('--only'); only = re.compile(args[i + 1]); del args[i:i + 2]
    if '--params' in args:
        i = args.index('--params'); P.update(json.loads(args[i + 1])); del args[i:i + 2]
    pkg, src_dir, out_dir = args
    cfg = json.load(open(os.path.join(CF, 'characters', pkg + '.json'), encoding='utf-8'))
    gl = os.path.join(CF, 'work', pkg, 'raw', 'model_export', 'c_%s_fb_lod0.gltf' % pkg)
    os.makedirs(out_dir, exist_ok=True)
    names = sorted(n for n in os.listdir(src_dir) if not n.startswith('pt_') and (not only or only.search(n)))
    for ci, c in enumerate(cfg.get('chains', [])):
        cp = dict(P, **c.get('sim', {}))
        rig = Rig(gl, c['name'])
        print('chain %s: %d bones under %s, collider radii %s' % (
            c['name'], len(rig.chain), rig.chain_parent, {k: round(v, 2) for k, v in rig.radii.items()}))
        for k, n in enumerate(names):
            src = os.path.join(src_dir if ci == 0 else out_dir, n)
            prof, _ = bake_file(rig, src, os.path.join(out_dir, n), cp)
            if k % 50 == 0 or only:
                print('  %4d/%d %-40s %s' % (k + 1, len(names), n, prof))
    print('baked %d anims -> %s' % (len(names), out_dir))


if __name__ == '__main__':
    main()
