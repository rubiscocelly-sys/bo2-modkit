"""Baked secondary motion for CharForge chain bones (config "chains", bones j_sk_<chain>_<k>).

T6 has no character physics. Instead every stock full-body player anim (pb_*, p_*, mp_mantle_*; 734 in
common_mp) gets tracks for the chain bones, computed offline: forward kinematics of the character's own
skeleton (built lod0 glTF) + a Verlet rope per chain (gravity, air drag from the movement speed guessed from
the anim name, damping relative to the chain root, bend limits, capsule collision with torso / thighs /
shins, front and back radii measured from the mesh). The baked xanims override the stock ones by name.

Engine facts (tested in game, 2026-11-08):
  - a mod.ff xanim overrides the stock one of the same name;
  - new bones in the character model are driven by tracks of that name;
  - a bone is blended only between anims that HAVE a track for it (no pull back to the bind pose): an anim
    without the track makes the bone snap -> every full-body anim gets the tracks. Torso-only pt_* anims
    are left alone (tested: firing / reloading over a baked body anim looked fine).

The stock xanims carry a delta part (flags 0x7) this tool does not decode: header + delta bytes are kept,
only the bone part is re-encoded (AnimForge xanim writer); OAT links the result under the stock name.
"""
import os, sys, re, json, math, shutil, struct, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'AnimForge'))
import xanim  # noqa: E402
from charforge import (gltf_load, gltf_accessor, quat_mat, mmul, mvec, add, sub, mul, dot, cross, length,  # noqa
                       norm, transpose, rot_between, I3, GAME, OAT, chain_bone_name)

STOCK_DIR = os.path.join(HERE, 'work', '_stock_xanim', 'player')
PREFIXES = ('pb_', 'p_', 'mp_mantle_')        # full-body / legs anims (playeranim.script "both" + "legs")

DEFAULTS = {
    'gravity': 386.0,      # in/s^2
    'air': 0.4,            # drag 1/s: lift ~ atan(air * speed / g) = 16 deg at sprint speed (+ bounce, lean)
    'damping': 0.005,      # velocity loss per substep
    'rel_damping': 0.05,   # loss of the velocity relative to the chain root per substep (anti-flailing)
    'bend': 0.0,           # pull toward the straight continuation of the previous segment (per iteration)
    'root': 0.0,           # pull of the first segment toward its bind direction (both > 0 tested worse:
                           # pushes the chain back into the bind pose and pumps energy into it)
    'max_root': 60.0,      # deg, first segment vs its bind direction in the parent frame
    'max_bend': 25.0,      # deg, between consecutive segments
    'iterations': 4,
    'substeps': 4,
    'radius': 1.0,         # particle radius, in
    'warm_loops': 3,
    'warm_static': 2.0,    # s of the first frame held still before a non-looping anim
    # spring mode (spring_hz > 0, for skirts / cloth that must keep its modelled shape): every point is
    # pulled toward its bind position carried by the parent bone (natural frequency spring_hz, damping
    # ratio spring_zeta); gravity only acts through the parent's rotation away from the bind pose
    # (lying prone lets the skirt fall); the swing limits are measured from the modelled directions.
    'spring_hz': 0.0,
    'spring_zeta': 0.5,
    'floor': 0.0,          # ground height (tag_origin y; feet stand on it, a crouching knee touches it)
    'floor_gap': 0.5,      # in: chain points stay this far above the ground (crouching skirts drape on it)
}
SIM_KEYS = set(DEFAULTS)

FRONT, LEFT, UP = (1.0, 0.0, 0.0), (0.0, 0.0, -1.0), (0.0, 1.0, 0.0)  # COD glTF space
SPEED = {'sprint': 285.0, 'run': 190.0, 'crouchrun': 110.0, 'walk': 80.0, 'crouchwalk': 60.0, 'crawl': 30.0}

COLLIDERS = [('j_spinelower', 'j_spine4', 'torso'), ('j_spine4', 'j_neck', 'chest'),
             ('j_hip_le', 'j_knee_le', 'thigh'), ('j_hip_ri', 'j_knee_ri', 'thigh'),
             ('j_knee_le', 'j_ankle_le', 'shin'), ('j_knee_ri', 'j_ankle_ri', 'shin')]
GROUPS = {'torso': {'pelvis', 'back_low', 'j_spinelower', 'back_mid', 'j_spineupper'},
          'chest': {'j_spine4', 'back_mid'},
          'thigh': {'j_hip_le', 'j_hip_ri', 'j_hiptwist_le', 'j_hiptwist_ri'},
          'shin': {'j_knee_le', 'j_knee_ri'}}
# back: 35th percentile of the verts behind the bone axis; front: 80th (chest / breasts); clothes and
# skirts inflate the numbers, so cap them
PCT = {'back': 35, 'front': 80}
CAP = {'torso': 7.0, 'chest': 8.0, 'thigh': 4.5, 'shin': 3.5}


# ------------------------------------------------------------------ delta xanims

def split(data):
    """-> (XAnim of the bone part, offset where the bone part starts)."""
    nb = struct.unpack_from('<H', data, 4)[0]
    nbytes = (nb + 7) // 8
    hdr = bytearray(data[:10])
    hdr[6] &= ~2 & 0xFF
    for m in re.finditer(rb'(?:tag_|j_|pelvis|back_|neck|head|shoulder|torso)[a-z0-9_]*\x00', data):
        o = m.start() - 2 * nbytes
        if o < 10:
            continue
        try:
            return xanim.parse(bytes(hdr) + data[o:]), o
        except Exception:
            continue
    raise ValueError('cannot split delta part')


def splice(orig, a, o):
    """Stock header (bone count updated) + stock delta bytes + re-encoded bone part of `a`."""
    body = xanim.encode(a)
    h = bytearray(orig[:10])
    struct.pack_into('<H', h, 4, len(a.bones))
    return bytes(h) + orig[10:o] + body[10:]


def ensure_stock(log=print):
    """Export the stock player xanims from common_mp once (work/_stock_xanim/player)."""
    if os.path.isdir(STOCK_DIR) and len(os.listdir(STOCK_DIR)) > 700:
        return STOCK_DIR
    tmp = os.path.join(HERE, 'work', '_stock_xanim', '_all')
    shutil.rmtree(tmp, ignore_errors=True)
    log('exporting stock player anims from common_mp (once)...')
    subprocess.run([os.path.join(OAT, 'Unlinker.exe'), '--include-assets', 'xanim', '-o', tmp,
                    os.path.join(GAME, 'zone', 'all', 'common_mp.ff')], capture_output=True)
    os.makedirs(STOCK_DIR, exist_ok=True)
    src = os.path.join(tmp, 'xanim')
    for f in os.listdir(src):
        if f.startswith(PREFIXES + ('pt_',)):
            shutil.move(os.path.join(src, f), os.path.join(STOCK_DIR, f))
    shutil.rmtree(tmp, ignore_errors=True)
    return STOCK_DIR


def anim_names():
    return sorted(n for n in os.listdir(ensure_stock()) if n.startswith(PREFIXES))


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

class Rig:
    """Skeleton of a built character (lod0 glTF) + one chain + body colliders."""

    def __init__(self, gltf_path, chain_bones, g=None, bufs=None):
        if g is None:
            g, bufs = gltf_load(gltf_path)
        self.nodes = g['nodes']
        self.parent = {c: i for i, n in enumerate(self.nodes) for c in n.get('children', [])}
        self.index = {n.get('name'): i for i, n in enumerate(self.nodes) if n.get('name')}
        missing = [b for b in chain_bones if b not in self.index]
        if missing:
            raise SystemExit('chain bones %s not in %s' % (missing, gltf_path))
        self.chain = list(chain_bones)
        self.chain_parent = self.nodes[self.parent[self.index[self.chain[0]]]]['name']
        segs = [tuple(self.nodes[self.index[b]]['translation']) for b in self.chain[1:]]
        if not segs:
            raise SystemExit('chain %s needs at least 2 bones' % self.chain[0])
        segs.append(segs[-1])  # tip: the last segment repeats the previous one
        self.segs = segs        # rest segment vectors in the chain-parent frame (chain rotations are identity)
        self.root_off = tuple(self.nodes[self.index[self.chain[0]]]['translation'])
        need = {self.chain_parent} | {b for c in COLLIDERS for b in c[:2]}
        keep = set()
        for nm in need:
            i = self.index[nm]
            while i is not None:
                keep.add(i)
                i = self.parent.get(i)
        self.order = sorted(keep, key=self._depth)
        W = self.fk()
        self.bind_PR = W[self.chain_parent][0]
        self._tip_from_mesh(g, bufs, W)
        # collider front axis in the frame of its first bone
        self.front_local = {a: mvec(transpose(W[a][0]), FRONT) for a, _, _ in COLLIDERS}
        self.radii = self._measure(g, bufs, W)

    def _depth(self, i):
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
            if anim is not None and anim.quats.get(nm) is not None:
                q = anim.quats[nm][f]
            if anim is not None and anim.trans.get(nm) is not None:
                t = add(t, anim.trans[nm][f])
            R = quat_mat(q)
            p = self.parent.get(i)
            if p in W:
                PR, Pt = W[p]
                R, t = mmul(PR, R), add(mvec(PR, t), Pt)
            W[i] = (R, t)
        return {self.nodes[i].get('name'): W[i] for i in self.order}

    def _tip_from_mesh(self, g, bufs, W):
        """Last segment = from the last chain bone to its farthest vertex along the chain direction
        (the mesh can run well past a guessed tip: a long skirt train did, and sank into the floor)."""
        joints = [g['nodes'][j]['name'] for j in g['skins'][0]['joints']]
        last = self.chain[-1]
        pts = self.rest_points(W)
        o, d = pts[-2], norm(sub(pts[-1], pts[-2]))
        far = 0.0
        for mesh in g['meshes']:
            for p in mesh['primitives']:
                A = p['attributes']
                for v, j, w in zip(gltf_accessor(g, bufs, A['POSITION']), gltf_accessor(g, bufs, A['JOINTS_0']),
                                   gltf_accessor(g, bufs, A['WEIGHTS_0'])):
                    if joints[j[max(range(4), key=lambda k: w[k])]] == last:
                        far = max(far, dot(sub(v, o), d))
        if far > 0.5:
            self.segs[-1] = mul(norm(self.segs[-1]), far)

    def _measure(self, g, bufs, W):
        joints = [g['nodes'][j]['name'] for j in g['skins'][0]['joints']]
        dists = {(k, side): [] for k in GROUPS for side in ('front', 'back')}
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
                        if b in GROUPS[kind] and (kind in ('torso', 'chest') or b[-3:] == a[-3:]):
                            c = seg_closest(v, W[a][1], W[bb][1])
                            side = 'front' if dot(sub(v, c), FRONT) > 0 else 'back'
                            dists[(kind, side)].append(length(sub(v, c)))
                            break
        radii = {}
        for (kind, side), ds in dists.items():
            ds.sort()
            radii[(kind, side)] = min(CAP[kind], ds[len(ds) * PCT[side] // 100] if ds else 3.0)
        # the chain's bind pose must be outside (it was modelled there)
        for x in self.rest_points(W)[1:]:
            for a, bb, kind in COLLIDERS:
                c = seg_closest(x, W[a][1], W[bb][1])
                side = 'front' if dot(sub(x, c), FRONT) > 0 else 'back'
                radii[(kind, side)] = min(radii[(kind, side)], length(sub(x, c)) - 0.3)
        return radii

    def rest_points(self, W):
        PR, Pt = W[self.chain_parent]
        x = [add(Pt, mvec(PR, self.root_off))]
        for s in self.segs:
            x.append(add(x[-1], mvec(PR, s)))
        return x


# ------------------------------------------------------------------ movement guessed from the anim name

def movement(name, nframes):
    """Per-frame body velocity (COD glTF space, in/s) and the profile used."""
    n = name.lower()
    d = FRONT
    if re.search(r'(back|_b_|_b$|_bk|run_b)', n):
        d = mul(FRONT, -1)
    elif re.search(r'(left|_l_|_l$)', n) and 'turn' not in n:
        d = LEFT
    elif re.search(r'(right|_r_|_r$)', n) and 'turn' not in n:
        d = mul(LEFT, -1)
    crouch = 'crouch' in n
    if 'gunner' in n or '_aim' in n:
        prof = ('const', 0.0)
    elif 'prone2sprint' in n:
        prof = ('ramp', 0.0, SPEED['sprint'])
    elif 'prone2crouchrun' in n:
        prof = ('ramp', 0.0, SPEED['crouchrun'])
    elif ('run2idle' in n or '_2_idle' in n or 'death_run' in n or 'crouchrun_death' in n
          or ('dive_prone' in n and 'land' not in n)):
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

def simulate(rig, anim, name, P, frames=None):
    """-> (FK per frame, particle positions per frame 0..N, movement profile)."""
    nf = anim.frames + 1
    fps = float(anim.fps or 30)
    if frames is None:
        frames = [rig.fk(anim, f) for f in range(nf)]
    vel, prof = movement(name, nf)
    sub_n = int(P['substeps'])
    dt = 1.0 / fps / sub_n
    g = mul(UP, -P['gravity'])
    lens = [length(s) for s in rig.segs]
    cp = rig.chain_parent
    pr = P['radius']

    def state_at(f, t):
        A, B = frames[f], frames[min(f + 1, nf - 1)]
        PR = mlerp(A[cp][0], B[cp][0], t)
        Pt = lerp(A[cp][1], B[cp][1], t)
        caps = []
        for a, b, k in COLLIDERS:
            fr = norm(lerp(mvec(A[a][0], rig.front_local[a]), mvec(B[a][0], rig.front_local[a]), t))
            caps.append((lerp(A[a][1], B[a][1], t), lerp(A[b][1], B[b][1], t), fr,
                         rig.radii[(k, 'front')] + pr, rig.radii[(k, 'back')] + pr))
        v = lerp(vel[f], vel[min(f + 1, nf - 1)], t)
        return PR, Pt, caps, v

    PR0, Pt0, _, _ = state_at(0, 0.0)
    x = [add(Pt0, mvec(PR0, rig.root_off))]
    for s in rig.segs:
        x.append(add(x[-1], mvec(PR0, s)))
    xp = list(x)
    last_root = [x[0]]
    spring = P['spring_hz'] > 0
    w0 = 2 * math.pi * P['spring_hz']
    g_bind = mvec(transpose(rig.bind_PR), g)     # gravity in the parent frame of the bind pose
    cum = [(0.0, 0.0, 0.0)]
    for s_ in rig.segs:
        cum.append(add(cum[-1], s_))
    last_tgt = [None]
    ground = P['floor'] + P['floor_gap']
    cos_root, cos_bend = math.cos(math.radians(P['max_root'])), math.cos(math.radians(P['max_bend']))

    def limit(d, ref, cos_lim):
        c = dot(d, ref)
        if c >= cos_lim:
            return d
        perp = sub(d, mul(ref, c))
        if length(perp) < 1e-9:
            perp = cross(ref, (0.0, 0.0, 1.0))
        perp = norm(perp)
        return add(mul(ref, cos_lim), mul(perp, math.sqrt(max(0.0, 1 - cos_lim * cos_lim))))

    def step(PR, Pt, caps, v):
        nonlocal x, xp
        root = add(Pt, mvec(PR, rig.root_off))
        vroot = mul(sub(root, last_root[0]), 1.0 / dt)
        last_root[0] = root
        new = [root]
        if spring:
            tgt = [add(root, mvec(PR, c_)) for c_ in cum]
            vt = [mul(sub(a_, b_), 1.0 / dt) for a_, b_ in zip(tgt, last_tgt[0] or tgt)]
            last_tgt[0] = tgt
            geff = sub(g, mvec(PR, g_bind))
        for i in range(1, len(x)):
            vp = mul(sub(x[i], xp[i]), 1.0 / dt)
            vp = sub(mul(vp, 1.0 - P['damping']), mul(sub(vp, vroot), P['rel_damping']))
            if spring:
                acc = add(add(mul(sub(tgt[i], x[i]), w0 * w0), mul(sub(vp, vt[i]), -2 * P['spring_zeta'] * w0)),
                          add(geff, mul(add(vp, v), -P['air'])))
            else:
                acc = add(g, mul(add(vp, v), -P['air']))  # drag against the air (the body moves at v)
            new.append(add(add(x[i], mul(vp, dt)), mul(acc, dt * dt)))
        xp, x = x, new
        for _ in range(int(P['iterations'])):
            x[0] = root
            for i in range(1, len(x)):
                if spring:
                    ref = norm(mvec(PR, rig.segs[i - 1]))   # deviation from the modelled direction
                else:
                    ref = norm(mvec(PR, rig.segs[0])) if i == 1 else norm(sub(x[i - 1], x[i - 2]))
                if P['root'] or P['bend']:
                    x[i] = lerp(x[i], add(x[i - 1], mul(ref, lens[i - 1])), P['root'] if i == 1 else P['bend'])
                for a, b, fr, rf, rb in caps:
                    c = seg_closest(x[i], a, b)
                    dv = sub(x[i], c)
                    d = length(dv)
                    r = rf if dot(dv, fr) > 0 else rb
                    if d < r:
                        x[i] = add(c, mul(dv, r / (d or 1e-6)))
                dv = limit(norm(sub(x[i], x[i - 1])), ref, cos_root if i == 1 else cos_bend)
                x[i] = add(x[i - 1], mul(dv, lens[i - 1]))
                if x[i][1] < ground:
                    # lay the segment on the ground, keeping its length (draping skirt when crouching)
                    L = lens[i - 1]
                    dy = max(-L, min(L, ground - x[i - 1][1]))
                    h = (dv[0], 0.0, dv[2])
                    hl = length(h)
                    h = mul(h, 1.0 / hl) if hl > 1e-6 else norm((ref[0], 0.0, ref[2]) if abs(ref[1]) < 0.999 else FRONT)
                    x[i] = add(x[i - 1], add(mul(h, math.sqrt(max(0.0, L * L - dy * dy))), (0.0, dy, 0.0)))

    def run_frames(record):
        out = []
        for f in range(nf - 1 if anim.looped else nf):
            for s in range(sub_n):
                step(*state_at(f, s / float(sub_n)))
            if record:
                out.append(list(x))
        return out

    st = state_at(0, 0.0)
    if anim.looped:
        for _ in range(int(0.5 * fps * sub_n)):
            step(*st)
        for _ in range(int(P['warm_loops'])):
            run_frames(False)
        rec = [list(x)] + run_frames(True)          # frames 0..N (N == 0 of the next loop)
    else:
        for _ in range(int(P['warm_static'] * fps * sub_n)):
            step(*st)
        rec = [list(x)] + run_frames(True)[:-1]     # frames 0..N
    return frames, rec, prof


def to_local(rig, frames, rec, looped):
    """Particle positions -> chain-local quats per frame; a looped anim gets its seam spread over the loop."""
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
        Wp = I3
        for k, b in enumerate(rig.chain):
            d = mvec(transpose(Wp), sub(rel[f][k + 1], rel[f][k]))
            Rl = rot_between(rig.segs[k], d)
            out[b].append(mat_quat(Rl))
            Wp = mmul(Wp, Rl)
    return out


def stats(rec):
    ang = [math.degrees(math.acos(max(-1.0, min(1.0, -norm(sub(r[-1], r[0]))[1])))) for r in rec]
    return min(ang), sum(ang) / len(ang), max(ang)


# ------------------------------------------------------------------ package bake

def chain_bones(c):
    return [chain_bone_name(c, k) for k in range(len(c['bones']))]


SUMMARY_ANIMS = ('pb_stand_alert', 'pb_sprint', 'pb_combatrun_forward_loop', 'pb_crouch_alert')
_RIGS = []


def _make_rigs(gltf_path, chains):
    g, bufs = gltf_load(gltf_path)
    return [(c, Rig(gltf_path, chain_bones(c), g, bufs), dict(DEFAULTS, **c.get('sim', {}))) for c in chains]


def _init_worker(gltf_path, chains):
    _RIGS[:] = _make_rigs(gltf_path, chains)


def _bake_one(job):
    """Worker: bake all chains into one anim, write it, return {chain: summary} for a few anims."""
    n, out_dir = job
    orig = open(os.path.join(STOCK_DIR, n), 'rb').read()
    a, o = split(orig)
    summary = {}
    for c, rig, P in _RIGS:
        frames, rec, prof = simulate(rig, a, n, P)
        tracks = to_local(rig, frames, rec, a.looped)
        for b in rig.chain:
            if b in a.bones:
                a.bones.remove(b)
            a.bones.append(b)
            a.quats[b] = tracks[b]
            a.trans[b] = None
        if n in SUMMARY_ANIMS:
            summary[c['name']] = '%s %.0f/%.0f/%.0f' % ((n,) + stats(rec))
    data = splice(orig, a, o)
    split(data)
    open(os.path.join(out_dir, n), 'wb').write(data)
    return n, summary


CACHE_DIR = os.path.join(HERE, 'work', '_phys_cache')


def _cache_key(gltf_path, chains, names):
    """SHA1 over everything the bake reads: the body glTF (buffers embedded), the chain config, the stock
    anims and the code (this file, charforge.py for the glTF/math helpers, AnimForge xanim.py)."""
    import hashlib
    h = hashlib.sha1()
    h.update(json.dumps(chains, sort_keys=True, ensure_ascii=True).encode('ascii'))
    for p in [gltf_path, os.path.abspath(__file__), os.path.join(HERE, 'charforge.py'), xanim.__file__]:
        h.update(b'\0' + open(p, 'rb').read())
    for n in names:
        h.update(b'\0' + n.encode('ascii') + b'\0' + open(os.path.join(STOCK_DIR, n), 'rb').read())
    return h.hexdigest()


def bake_package(gltf_path, chains, out_dir, log=print, only=None, workers=None, cache=True):
    """Bake every chain into every stock full-body anim -> out_dir/<anim> (stock + these chains' tracks),
    in parallel processes. Returns the anim names.
    cache: reuse work/_phys_cache/<package>/ when no input changed (package = out_dir's parent folder name;
    set CHARFORGE_NO_PHYS_CACHE=1 to always re-bake). Not used with `only`."""
    from concurrent.futures import ProcessPoolExecutor
    for c in chains:
        bad = set(c.get('sim', {})) - SIM_KEYS
        if bad:
            raise SystemExit('chain %s: unknown sim keys %s (valid: %s)' % (c['name'], sorted(bad), sorted(SIM_KEYS)))
    for c, rig, P in _make_rigs(gltf_path, chains):
        log('物理链 %s：%d 根骨骼挂在 %s 上，碰撞半径 %s' % (
            c['name'], len(rig.chain), rig.chain_parent,
            ', '.join('%s %.1f/%.1f' % (k, rig.radii[(k, 'front')], rig.radii[(k, 'back')]) for k in GROUPS)))
    names = [n for n in anim_names() if not only or re.search(only, n)]
    if os.path.isdir(out_dir):
        shutil.rmtree(out_dir)
    use_cache = cache and not only and os.environ.get('CHARFORGE_NO_PHYS_CACHE') != '1'
    if use_cache:
        cdir = os.path.join(CACHE_DIR, os.path.basename(os.path.dirname(os.path.abspath(out_dir))))
        ckey = os.path.join(cdir, 'key.json')
        key = _cache_key(gltf_path, chains, names)
        try:
            c = json.load(open(ckey, encoding='utf-8'))
        except (OSError, ValueError):
            c = {}
        if c.get('key') == key and c.get('names') == names and all(
                os.path.isfile(os.path.join(cdir, 'xanim', n)) for n in names):
            shutil.copytree(os.path.join(cdir, 'xanim'), out_dir)
            log('物理动画：模型、链配置和代码都没变，直接用缓存（%d 个动画，%s）' % (len(names), cdir))
            for line in c.get('summary', []):
                log(line)
            return names
    os.makedirs(out_dir)
    # longest anims first so the pool does not end on one big job
    jobs = sorted(names, key=lambda n: -os.path.getsize(os.path.join(STOCK_DIR, n)))
    workers = workers or max(1, (os.cpu_count() or 2) - 1)
    summary = {}
    done = 0
    with ProcessPoolExecutor(max_workers=workers, initializer=_init_worker,
                             initargs=(gltf_path, chains)) as ex:
        for n, s in ex.map(_bake_one, [(n, out_dir) for n in jobs], chunksize=4):
            for cn, line in s.items():
                summary.setdefault(cn, []).append(line)
            done += 1
            if done % 100 == 0:
                log('  已模拟 %d/%d 个动画（%d 个进程）' % (done, len(names), workers))
    out_lines = ['  %s 离竖直角度 最小/平均/最大：%s' % (cn, '；'.join(sorted(lines))) for cn, lines in summary.items()]
    for line in out_lines:
        log(line)
    if use_cache:
        # key.json is written last: an interrupted copy is never taken for a valid cache
        if os.path.isdir(cdir):
            shutil.rmtree(cdir)
        shutil.copytree(out_dir, os.path.join(cdir, 'xanim'))
        json.dump({'key': key, 'names': names, 'summary': out_lines}, open(ckey, 'w', encoding='utf-8'),
                  ensure_ascii=False)
    return names


MAX_ANIM_BONES = 160      # DObj part limit; anims with more bone tracks overflow (crash)
TESTED_ANIM_BONES = 141   # largest tested in game


def merge(manifests, dst_xanim, log=print):
    """Write the union of the packages' baked anims into dst_xanim: stock + every package's chain tracks.
    Returns the anim names (empty when no package has chains)."""
    phys = [m for m in manifests if m.get('phys')]
    if not phys:
        return []
    os.makedirs(dst_xanim, exist_ok=True)
    names = sorted({n for m in phys for n in m['phys']['xanims']})
    # every chain bone of every merged character becomes a track in EVERY player anim; the engine has no
    # check on the anim bone count and overflows past 160 (mp_SnowQipao: 111 stock + 57 chain = 168 crashed
    # the game when the characters spawned, 2026-11-11; 141 tested fine)
    ensure_stock(log)
    stock_max = max(len(split(open(os.path.join(STOCK_DIR, n), 'rb').read())[0].bones) for n in names)
    nchain = len({b for m in phys for b in m['phys']['bones']})
    if stock_max + nchain > MAX_ANIM_BONES:
        raise SystemExit('物理链骨骼合计 %d 根：动画最多 %d + %d = %d 根骨骼轨道，超过引擎上限 %d（会崩溃）。'
                         '减少链骨骼（隔一根取一根）或少合并几个人物。'
                         % (nchain, stock_max, nchain, stock_max + nchain, MAX_ANIM_BONES))
    if stock_max + nchain > TESTED_ANIM_BONES:
        log('注意：动画最多 %d 根骨骼轨道，超过实测过的 %d（上限 %d）' % (stock_max + nchain, TESTED_ANIM_BONES, MAX_ANIM_BONES))
    if len(phys) == 1:
        src = os.path.join(phys[0]['dir'], 'phys_xanim')
        for n in names:
            shutil.copyfile(os.path.join(src, n), os.path.join(dst_xanim, n))
        return names
    ensure_stock(log)
    for n in names:
        orig = open(os.path.join(STOCK_DIR, n), 'rb').read()
        a, o = split(orig)
        for m in phys:
            p = os.path.join(m['dir'], 'phys_xanim', n)
            if not os.path.isfile(p):
                continue
            b, _ = split(open(p, 'rb').read())
            for bone in m['phys']['bones']:
                if bone in a.bones:
                    a.bones.remove(bone)
                a.bones.append(bone)
                a.quats[bone] = b.quats[bone]
                a.trans[bone] = None
        open(os.path.join(dst_xanim, n), 'wb').write(splice(orig, a, o))
    log('合并物理动画：%d 个动画，%d 个人物的链' % (len(names), len(phys)))
    return names


if __name__ == '__main__':
    # python -I physbake.py <package> [regex]   re-bake a built package (work/<package>/phys_xanim)
    pkg = sys.argv[1]
    cfg = json.load(open(os.path.join(HERE, 'characters', pkg + '.json'), encoding='utf-8'))
    gl = os.path.join(HERE, 'work', pkg, 'raw', 'model_export', 'c_%s_fb_lod0.gltf' % pkg)
    bake_package(gl, cfg.get('chains', []), os.path.join(HERE, 'work', pkg, 'phys_xanim'),
                 only=sys.argv[2] if len(sys.argv) > 2 else None, cache=False)
