"""How stock anims drive j_elbow_bulge / j_knee_bulge: world rotation of the bulge relative to the upper
segment, as a fraction of the lower segment's rotation (0.5 = half-angle bone)."""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pose
import charforge as C
m = pose.Posed(C.TPL_BODY)
idx = {n.get('name'): i for i, n in enumerate(m.nodes)}
print('bulge parents:', {b: m.nodes[m.parent[idx[b]]]['name'] for b in ('j_elbow_bulge_le', 'j_knee_bulge_le')})
print('offsets:', {b: m.nodes[idx[b]].get('translation') for b in ('j_elbow_bulge_le', 'j_knee_bulge_le', 'j_elbow_le', 'j_knee_le')})
def ang(Ra, Rb):
    R = C.mmul(C.transpose(Ra), Rb)
    return math.degrees(math.acos(max(-1, min(1, (R[0][0] + R[1][1] + R[2][2] - 1) / 2))))
W0 = m.world()
for nm in sys.argv[1:]:
    a = pose.load_anim(nm)
    for up, lo, bu in (('j_shoulder_le', 'j_elbow_le', 'j_elbow_bulge_le'), ('j_hip_le', 'j_knee_le', 'j_knee_bulge_le')):
        rows = []
        for f in range(0, a.frames + 1, max(1, a.frames // 6)):
            W = m.world(a, f)
            Ru, Rl, Rb = (C.mmul(W[idx[x]][0], C.transpose(W0[idx[x]][0])) for x in (up, lo, bu))
            tl, tb = ang(Ru, Rl), ang(Ru, Rb)
            rows.append('%.0f/%.0f' % (tb, tl))
        print('%-28s %-16s bulge/lower deg: %s  track=%s' % (nm, bu, ' '.join(rows), a.quats.get(bu) is not None))
