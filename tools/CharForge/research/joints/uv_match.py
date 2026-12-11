"""UV correspondence: for each vertex of a game material, nearest UV in each reference material.
python -I uv_match.py <game.pmx> <ref.pmx> <game mat>"""
import sys, os, math, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import pmx
g, r = pmx.load(sys.argv[1]), pmx.load(sys.argv[2]); gm = int(sys.argv[3])
def verts(m, mi):
    s = set(); a, b = m.materials[mi]['faces']
    for f in m.faces[a:b]: s.update(f)
    return sorted(s)
gv = verts(g, gm)
for rm in range(len(r.materials)):
    rv = verts(r, rm)
    if not rv: continue
    cell = 0.01; grid = collections.defaultdict(list)
    for i in rv:
        u = r.uv[i]; grid[(int(u[0] // cell), int(u[1] // cell))].append(i)
    hit = 0; posd = []
    for v in gv:
        u = g.uv[v]; k = (int(u[0] // cell), int(u[1] // cell)); best = (9, -1)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for i in grid.get((k[0] + dx, k[1] + dy), ()):
                    d = math.hypot(u[0] - r.uv[i][0], u[1] - r.uv[i][1])
                    if d < best[0]: best = (d, i)
        if best[0] < 0.002:
            hit += 1
            p, q = g.pos[v], r.pos[best[1]]; posd.append(math.dist(p, q))
    if hit > 0.05 * len(gv):
        posd.sort()
        print('ref mat %2d n=%5d: %4.0f%% of game verts have uv within 0.002; pos dist median %.3f p90 %.3f'
              % (rm, len(rv), 100 * hit / len(gv), posd[len(posd)//2], posd[int(len(posd)*.9)]))
