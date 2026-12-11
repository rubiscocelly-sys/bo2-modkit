"""Lower-segment weight share vs signed distance s along the limb (s<0 above the joint), built glTFs.
python -I profile.py <joint: knee|elbow> <side> <gltf> ..."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pose
import charforge as C
kind, sd = sys.argv[1], sys.argv[2]
if kind == 'knee':
    A, B, Cc = 'j_hip_' + sd, 'j_knee_' + sd, 'j_ankle_' + sd
    LO = {'j_knee_' + sd, 'j_knee_bulge_' + sd, 'j_ankle_' + sd}
    UP = {'j_hip_' + sd, 'j_hiptwist_' + sd}
else:
    A, B, Cc = 'j_shoulder_' + sd, 'j_elbow_' + sd, 'j_wrist_' + sd
    LO = {'j_elbow_' + sd, 'j_wristtwist_' + sd, 'j_wrist_' + sd}
    UP = {'j_shoulder_' + sd, 'j_shouldertwist_' + sd, 'shoulder', 'j_elbow_bulge_' + sd}
bins = list(range(-8, 7))
print('%-22s' % 'model' + ''.join('%6d' % b for b in bins))
for p in sys.argv[3:]:
    m = pose.Posed(p)
    J = m.joint_pos(m.world())
    names = [m.nodes[j].get('name') for j in m.joints]
    a, b, c = J[A], J[B], J[Cc]
    n = C.norm(C.add(C.norm(C.sub(b, a)), C.norm(C.sub(c, b))))
    acc = {}
    for mat, P, UV, JJ, WW, idx in m.prims:
        for v, jj, ww in zip(P, JJ, WW):
            s = C.dot(C.sub(v, b), n)
            q = C.sub(v, C.add(b, C.mul(n, s)))
            if C.length(q) > 4.0:
                continue
            wu = sum(x for j, x in zip(jj, ww) if names[j] in UP)
            wl = sum(x for j, x in zip(jj, ww) if names[j] in LO)
            if wu + wl < 0.9:
                continue
            k = int(round(s))
            if k in bins:
                acc.setdefault(k, []).append(wl / (wu + wl))
    print('%-22s' % os.path.basename(p)[:22] + ''.join('%6.2f' % (sum(acc[k]) / len(acc[k])) if acc.get(k) else '     -' for k in bins))
