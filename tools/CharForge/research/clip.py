"""Skirt-vs-body clearance before (MMD) and after (COD) conversion. python -I clip.py cfg.json"""
import sys, json, os, math, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import paths
sys.path.insert(0, os.path.join(paths.TOOLS, 'CharForge'))
import pmx, charforge as C
cfg = json.load(open(sys.argv[1], encoding='utf-8'))
pm = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), cfg['pmx']))
m = pmx.load(pm); sc = cfg['scale']
P = C.body_point_fn(m, sc)
sk = C.Skeleton(C.TPL_BODY)
sk_ = cfg['skeleton']
C.adjust_skeleton(sk, P, hip=sk_.get('hip', 0), neck=sk_.get('neck', 0), spine=sk_.get('spine', 0))
fr = C.build_frames(P, sk, False, cfg['torso_depth'], cfg['arm_thick'], sk_.get('shoulder', 0))
bm = C.map_bones_body(m, cfg.get('long_hair', 'chest'))
def conv(vi):
    acc = {}
    for b, x in m.weights[vi]:
        t = bm.get(b, 'pelvis'); acc[t] = acc.get(t, 0) + x
    it = sorted(acc.items(), key=lambda kv: -kv[1])[:4]; tot = sum(x for _, x in it)
    p0 = C.conv_point(m.pos[vi], sc); p = (0, 0, 0)
    for t, x in it:
        bone, _, place = t.partition('~')
        p = C.add(p, C.mul(fr[C.frame_for_target(place or bone)].point(p0), x / tot))
    return p0, p
body_m = [int(x) for x in sys.argv[2].split(',')]; cloth_m = [int(x) for x in sys.argv[3].split(',')]
def verts(ms):
    s = set()
    for mi in ms:
        a, b = m.materials[mi]['faces']
        for f in m.faces[a:b]: s.update(f)
    return sorted(s)
bv, cv = verts(body_m), verts(cloth_m)
B = {v: conv(v) for v in bv}; Cc = {v: conv(v) for v in cv}
# body normals in MMD (converted dir) for sign
import bisect
grid = collections.defaultdict(list)
for v, (p0, p) in B.items(): grid[tuple(int(c // 1.0) for c in p0)].append(v)
def near(p0):
    k = tuple(int(c // 1.0) for c in p0); best = None
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                for v in grid.get((k[0]+dx, k[1]+dy, k[2]+dz), ()):
                    d = C.length(C.sub(B[v][0], p0))
                    if best is None or d < best[0]: best = (d, v)
    return best
bad = collections.Counter(); ex = []
for v, (p0, p) in Cc.items():
    nb = near(p0)
    if not nb or nb[0] > 1.0: continue
    b = nb[1]; n = C.norm(C.conv_dir(m.nrm[b]))
    s0 = C.dot(C.sub(p0, B[b][0]), n)          # clearance in MMD (scaled)
    s1 = C.dot(C.sub(p, B[b][1]), n)           # after conversion (normal approx unchanged)
    if s0 > 0 and s1 < 0:
        side = ('front' if n[0] > 0.5 else 'back' if n[0] < -0.5 else ('left' if n[2] < 0 else 'right'))
        bad[side] += 1; ex.append((round(s0, 2), round(s1, 2), side, [round(c, 1) for c in p]))
print('cloth verts near body:', len(Cc), 'pierced:', sum(bad.values()), dict(bad))
for e in sorted(ex, key=lambda e: e[1])[:12]: print(' ', e)
