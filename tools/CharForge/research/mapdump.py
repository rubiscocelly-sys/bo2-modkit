import sys, os, json, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import paths
sys.path.insert(0, os.path.join(paths.TOOLS, 'CharForge'))
import pmx, charforge as C
out = {}
for p in sys.argv[2:]:
    m = pmx.load(p)
    mp = C.map_bones_body(m)
    # weight per target bone (sum over vertices)
    w = collections.Counter()
    for vw in m.weights:
        for bi, bw in vw:
            w[mp[bi]] += bw
    out[p] = {'map': {m.bones[i]['name']: t for i, t in mp.items()}, 'w': {k: round(x, 1) for k, x in w.items()}}
json.dump(out, open(sys.argv[1], 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
for p, d in out.items():
    print(p.split('/')[-1], 'pelvis', d['w'].get('pelvis'), 'hip_le', d['w'].get('j_hip_le'), 'knee_le', d['w'].get('j_knee_le'), 'ankle_le', d['w'].get('j_ankle_le'))
