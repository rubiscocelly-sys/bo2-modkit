# Offline check of the LJW BSP Linker brush bug: side.dist = fabs(n.p) (sign of the plane offset lost).
# For each brush in map_col.glb build the hull planes, mirror the ones with negative offset, and
# find per 48-grid column the lowest z above the yard ground (z 200) that lies inside the broken
# brush volume WITHOUT the AABB clip.  usage: py -3.11 -I fabs_sim.py [prefix]
import json, struct, sys
import numpy as np
b = open(r"geo/map_col.glb", "rb").read()
jl = struct.unpack_from("<I", b, 12)[0]
g = json.loads(b[20:20 + jl]); bo = 20 + jl + 8
def acc(i):
    a = g["accessors"][i]; bv = g["bufferViews"][a["bufferView"]]
    n = {"VEC3": 3, "SCALAR": 1}[a["type"]]
    dt = {5126: np.float32, 5125: np.uint32, 5123: np.uint16}[a["componentType"]]
    off = bo + bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    r = np.frombuffer(b, dt, a["count"] * n, off)
    return r.reshape(-1, n) if n > 1 else r
pref = tuple(sys.argv[1].split(",")) if len(sys.argv) > 1 else ("mantle",)
brushes = []
for nd in g["nodes"]:
    nm = nd.get("name", "")
    if "mesh" not in nd or not nm.startswith(pref):
        continue
    for p in g["meshes"][nd["mesh"]]["primitives"]:
        P = acc(p["attributes"]["POSITION"]).astype(float)
        G = np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1)
        I = acc(p["indices"]).reshape(-1, 3)
        c = G.mean(0); planes = []
        for t in G[I]:
            n = np.cross(t[1] - t[0], t[2] - t[0]); L = np.linalg.norm(n)
            if L < 1e-6: continue
            n /= L
            if n @ (t[0] - c) < 0: n = -n
            d = n @ t[0]
            if not any(np.allclose(n, q[0], atol=1e-4) and abs(d - q[1]) < 1e-2 for q in planes):
                planes.append((n, d))
        brushes.append((nm, planes, G.min(0), G.max(0)))
print(len(brushes), "brushes", pref)
xs = np.arange(-1416, 1369, 48); ys = np.arange(-1344, 1441, 48)
ceil = np.full((len(ys), len(xs)), np.inf); who = {}
for nm, planes, mn, mx in brushes:
    for iy, y in enumerate(ys):
        for ix, x in enumerate(xs):
            lo, hi = -1e9, 1e9; ok = True
            for n, d in planes:
                dd = abs(d)       # the bug
                a = n[0] * x + n[1] * y
                if abs(n[2]) < 1e-6:
                    if a > dd + 1e-3: ok = False; break
                elif n[2] > 0: hi = min(hi, (dd - a) / n[2])
                else: lo = max(lo, (dd - a) / n[2])
            if ok and hi > lo and hi > 200 and lo < 300:
                z = max(lo, 200)
                if z < ceil[iy, ix]:
                    ceil[iy, ix] = z; who[(iy, ix)] = nm
# print a coarse map: north up, '.' clear, digit = (z-190)//10 of the phantom region bottom
for iy in range(len(ys) - 1, -1, -2):
    print("".join("." if not np.isfinite(ceil[iy, ix]) else ("#" if ceil[iy, ix] <= 200 else str(min(9, int((ceil[iy, ix] - 190) // 10)))) for ix in range(0, len(xs), 1)))
from collections import Counter
print(Counter(who.values()).most_common(8))
