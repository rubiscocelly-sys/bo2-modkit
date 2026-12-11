"""Nearest-vertex correspondence between two PMX models (game extraction vs a hand-rigged PMX).
python -I nn_match.py <game.pmx> <ref.pmx> [game material indices]  -> distance stats (PMX units, x3.2 = inches at scale 3.2)"""
import sys, os, math, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import pmx
g, r = pmx.load(sys.argv[1]), pmx.load(sys.argv[2])
mats = [int(x) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 else range(len(g.materials))
def verts(m, ms):
    s = set()
    for mi in ms:
        a, b = m.materials[mi]['faces']
        for f in m.faces[a:b]: s.update(f)
    return s
cell = 0.2
grid = collections.defaultdict(list)
for i, p in enumerate(r.pos):
    grid[tuple(int(math.floor(c / cell)) for c in p)].append(i)
def nn(p):
    k = tuple(int(math.floor(c / cell)) for c in p)
    best = (9e9, -1)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                for i in grid.get((k[0]+dx, k[1]+dy, k[2]+dz), ()):
                    q = r.pos[i]; d = (p[0]-q[0])**2 + (p[1]-q[1])**2 + (p[2]-q[2])**2
                    if d < best[0]: best = (d, i)
    return math.sqrt(best[0]) if best[1] >= 0 else 9.9, best[1]
for mi in mats:
    vs = sorted(verts(g, [mi]))
    ds = sorted(nn(g.pos[v])[0] for v in vs)
    n = len(ds)
    if not n: continue
    f = lambda t: sum(1 for d in ds if d < t) / n
    print('%2d %-14s n=%5d  median %.4f  p90 %.4f  <0.001 %.0f%%  <0.01 %.0f%%  <0.05 %.0f%%' % (
        mi, g.materials[mi]['name'][:14], n, ds[n//2], ds[int(n*.9)], 100*f(0.001), 100*f(0.01), 100*f(0.05)))
