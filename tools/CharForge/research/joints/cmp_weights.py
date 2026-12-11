"""Compare skin weights of two glTFs of the same model (e.g. CharForge input vs OAT Unlinker dump of mod.ff).
Vertices matched by rounded position (+uv). Reports per-joint-name weight differences."""
import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pose
def load(p):
    m = pose.Posed(p)
    names = [m.nodes[j].get('name') for j in m.joints]
    out = {}
    for mat, P, UV, JJ, WW, idx in m.prims:
        for v, u, jj, ww in zip(P, UV, JJ, WW):
            w = {}
            for j, x in zip(jj, ww):
                if x > 0:
                    w[names[j]] = w.get(names[j], 0) + x
            out[(round(v[0], 2), round(v[1], 2), round(v[2], 2), round(u[0], 3), round(u[1], 3))] = w
    return out
a, b = load(sys.argv[1]), load(sys.argv[2])
common = set(a) & set(b)
print('verts a %d b %d matched %d' % (len(a), len(b), len(common)))
bad = collections.Counter(); hist = collections.Counter(); ex = []
for k in common:
    wa, wb = a[k], b[k]
    d = sum(abs(wa.get(n, 0) - wb.get(n, 0)) for n in set(wa) | set(wb))
    hist[min(10, int(d * 10))] += 1
    if d > 0.1:
        for n in set(wa) | set(wb):
            bad[(n, round(wa.get(n, 0) - wb.get(n, 0), 1))] += 0
        if len(ex) < 12:
            ex.append((k[:3], {n: round(x, 3) for n, x in wa.items()}, {n: round(x, 3) for n, x in wb.items()}))
print('L1 weight diff histogram (x0.1):', sorted(hist.items()))
for e in ex:
    print(e)
