"""Crease collapse at elbows/knees: vertices within 3 in of the joint, ratio posed/bind distance to the joint
centre (1 = rigid). p05 = the worst 5% (the inner fold), mean over all. python -I crease_metric.py <anim> <frame> <gltf>..."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pose
import charforge as C
anim = pose.load_anim(sys.argv[1]); fr = int(sys.argv[2])
JS = ['j_elbow_le', 'j_elbow_ri', 'j_knee_le', 'j_knee_ri']
print('%-22s' % 'model' + ''.join('%18s' % j for j in JS) + '   (bend %s)' % ' '.join(
    '%.0f' % pose.bend(pose.Posed(sys.argv[3]).joint_pos(pose.Posed(sys.argv[3]).world(anim, fr)), *pose.BENDS[j]) for j in JS))
for p in sys.argv[3:]:
    m = pose.Posed(p)
    J0, W1 = m.joint_pos(m.world()), m.world(anim, fr)
    J1, S = m.joint_pos(W1), m.skin_mats(W1)
    out = []
    for jn in JS:
        q0, q1 = J0[jn], J1[jn]
        r = []
        for mat, P, UV, JJ, WW, idx in m.prims:
            if 'hair' in mat:
                continue
            for v, jj, ww in zip(P, JJ, WW):
                d0 = C.length(C.sub(v, q0))
                if not 0.3 < d0 < 3.0:
                    continue
                x = [0.0, 0.0, 0.0]
                for j, w in zip(jj, ww):
                    if w > 0:
                        M = S[j]
                        for i in range(3):
                            x[i] += w * (M[i][0]*v[0] + M[i][1]*v[1] + M[i][2]*v[2] + M[i][3])
                r.append(C.length(C.sub(tuple(x), q1)) / d0)
        r.sort()
        out.append('%9.2f / %.2f' % (r[len(r) // 20], sum(r) / len(r)) if r else '-')
    print('%-22s' % os.path.basename(p)[:22] + ''.join('%18s' % x for x in out))
