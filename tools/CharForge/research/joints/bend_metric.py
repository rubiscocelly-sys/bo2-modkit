"""Rubber-hose metric: how far the middle of each limb segment drifts off its (posed) bone line, and how much
its cross-section shrinks, at one frame of a stock anim. Rigid segments = 0 drift, ratio 1.
python -I bend_metric.py <anim> <frame> <gltf> [...]"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pose
import charforge as C
SEGS = [('thigh', 'j_hip', 'j_knee'), ('shin', 'j_knee', 'j_ankle'), ('uparm', 'j_shoulder', 'j_elbow'),
        ('forearm', 'j_elbow', 'j_wrist')]
def seg_line(v, a, b):
    d = C.sub(b, a); L = C.length(d); u = C.mul(d, 1 / L)
    t = C.dot(C.sub(v, a), u)
    return t / L, C.length(C.sub(v, C.add(a, C.mul(u, t))))
anim = pose.load_anim(sys.argv[1]); fr = int(sys.argv[2])
print('%-26s' % 'model' + ''.join('%22s' % (s + '_' + sd) for s, _, _ in SEGS for sd in ('le', 'ri')))
for path in sys.argv[3:]:
    m = pose.Posed(path)
    W0, W1 = m.world(), m.world(anim, fr)
    S1 = m.skin_mats(W1)
    J0, J1 = m.joint_pos(W0), m.joint_pos(W1)
    names = [m.nodes[j].get('name') for j in m.joints]
    row = []
    for sname, A, B in SEGS:
        for sd in ('le', 'ri'):
            a, b = A + '_' + sd, B + '_' + sd
            if a == 'j_shoulder_ri': pass
            bins = {}
            for mat, P, UV, JJ, WW, idx in m.prims:
                for v, jj, ww in zip(P, JJ, WW):
                    t, r = seg_line(v, J0[a], J0[b])
                    if not 0.1 < t < 0.9 or r > 4.0:
                        continue
                    if not any(names[j].endswith('_' + sd) or names[j] == 'shoulder' for j, x in zip(jj, ww) if x > 0.5):
                        continue
                    x = y = z = 0.0
                    for j, w in zip(jj, ww):
                        if w > 0:
                            M = S1[j]
                            x += w * (M[0][0]*v[0] + M[0][1]*v[1] + M[0][2]*v[2] + M[0][3])
                            y += w * (M[1][0]*v[0] + M[1][1]*v[1] + M[1][2]*v[2] + M[1][3])
                            z += w * (M[2][0]*v[0] + M[2][1]*v[1] + M[2][2]*v[2] + M[2][3])
                    bins.setdefault(int(t * 10), []).append((v, (x, y, z)))
            worst = 0.0; shrink = 1.0
            for k, pts in bins.items():
                if len(pts) < 6:
                    continue
                c0 = tuple(sum(p[0][i] for p in pts) / len(pts) for i in range(3))
                c1 = tuple(sum(p[1][i] for p in pts) / len(pts) for i in range(3))
                d0 = seg_line(c0, J0[a], J0[b])[1]; d1 = seg_line(c1, J1[a], J1[b])[1]
                worst = max(worst, abs(d1 - d0))
                r0 = sum(C.length(C.sub(p[0], c0)) for p in pts) / len(pts)
                r1 = sum(C.length(C.sub(p[1], c1)) for p in pts) / len(pts)
                shrink = min(shrink, r1 / r0)
            row.append('%11.2fin %5.2f' % (worst, shrink))
    print('%-26s' % os.path.basename(path)[:26] + ''.join('%22s' % x for x in row))
