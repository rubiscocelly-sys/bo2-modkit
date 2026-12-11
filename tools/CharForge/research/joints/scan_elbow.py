import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pose
import charforge as C
m = pose.Posed(C.TPL_BODY)
res = []
for nm in sorted(os.listdir(pose.STOCK)):
    if not nm.startswith(sys.argv[1]):
        continue
    try:
        a = pose.load_anim(nm)
    except Exception:
        continue
    if a.quats.get('j_elbow_le') is None:
        continue
    f = a.frames // 2
    J = m.joint_pos(m.world(a, f))
    res.append((pose.bend(J, *pose.BENDS['j_elbow_le']), pose.bend(J, *pose.BENDS['j_elbow_ri']), nm, f))
res.sort(key=lambda r: -max(r[0], r[1]))
for r in res[:15]:
    print('%5.0f %5.0f %s f%d' % r)
for r in res:
    if 'smg' in r[2] or 'mp7' in r[2]:
        print('SMG', '%5.0f %5.0f %s f%d' % r)
