"""Rank stock player anims by how far j_wristtwist turns away from its bind rotation (relative to j_elbow)."""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pose
import charforge as C
m = pose.Posed(sys.argv[1])
idx = {n.get('name'): i for i, n in enumerate(m.nodes)}
bind = {k: C.quat_mat(m.nodes[idx[k]].get('rotation', [0, 0, 0, 1])) for k in ('j_wristtwist_le', 'j_wristtwist_ri')}
res = []
for nm in sorted(os.listdir(pose.STOCK)):
    if not nm.startswith(tuple(os.environ.get('PFX','pb_,p_').split(','))):
        continue
    try:
        a = pose.load_anim(nm)
    except Exception:
        continue
    for k in bind:
        q = a.quats.get(k)
        if not q:
            continue
        best = (0, 0)
        for f, x in enumerate(q):
            R = C.mmul(C.transpose(bind[k]), C.quat_mat(x))
            ang = math.degrees(math.acos(max(-1, min(1, (R[0][0] + R[1][1] + R[2][2] - 1) / 2))))
            best = max(best, (ang, f))
        res.append((best[0], nm, k, best[1]))
res.sort(reverse=True)
for r in res[:25]:
    print('%6.1f %-40s %s f%d' % r)
print('anims with twist tracks:', len({r[1] for r in res}), 'mean max', sum(r[0] for r in res) / max(1, len(res)))
