"""Bake sun visibility + sky visibility on the light-grid lattice of mp_shipment (run inside Blender).

blender --background --python lightgrid_bake.py -- <map_col.glb> <out.bin>

Lattice = 64 x 64 x 20 points: gx,gy in [4064, 4128), gz in [2048, 2068); world = g*32-131072 (xy), g*64-131072 (z).
Output (uint8 triples, order gx, gy, gz): sunvis, skyvis, inside(0/1).  Inside points are filled from air neighbours.
"""
import sys, math
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

args = sys.argv[sys.argv.index("--") + 1:]
GLB, OUT = args[0], args[1]
GX0, GY0, GZ0, NX, NY, NZ = 4064, 4064, 2048, 64, 64, 20
SUN_ELEV, SUN_AZ = 43.0, 51.5

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)

verts, polys = [], []
used = 0
for ob in bpy.context.scene.objects:
    if ob.type != "MESH":
        continue
    n = ob.name
    if n.startswith("mantle_") or "perimeter" in n or "playerclip" in n:
        continue
    if not (n.startswith("col_") or n.startswith("colbrush_")):
        continue
    me = ob.data
    mw = ob.matrix_world
    base = len(verts)
    verts.extend([tuple(mw @ v.co) for v in me.vertices])
    for p in me.polygons:
        idx = list(p.vertices)
        for k in range(1, len(idx) - 1):
            polys.append((base + idx[0], base + idx[k], base + idx[k + 1]))
    used += 1
xs = [v[0] for v in verts]; ys = [v[1] for v in verts]; zs = [v[2] for v in verts]
print("objects used", used, "verts", len(verts), "tris", len(polys))
print("bbox x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f" % (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)))
bvh = BVHTree.FromPolygons(verts, polys, epsilon=0.0)

e, a = math.radians(SUN_ELEV), math.radians(SUN_AZ)
to_sun = Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))
t1 = to_sun.cross(Vector((0, 0, 1))).normalized()
t2 = to_sun.cross(t1).normalized()
sun_dirs = [to_sun]
for k in range(4):
    ang = k * math.pi / 2 + math.pi / 4
    sun_dirs.append((to_sun + 0.045 * (math.cos(ang) * t1 + math.sin(ang) * t2)).normalized())

sky_dirs = []
N_SKY = 16
for i in range(N_SKY):
    u = (i + 0.5) / N_SKY
    r = math.sqrt(u)                       # cosine weighted
    th = i * 2.399963229728653
    sky_dirs.append(Vector((r * math.cos(th), r * math.sin(th), math.sqrt(max(0.0, 1 - u)))))
axes = [Vector(v) for v in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]

total = NX * NY * NZ
sun = [255] * total
sky = [255] * total
ins = [0] * total


def idx(i, j, k):
    return (i * NY + j) * NZ + k


for i in range(NX):
    for j in range(NY):
        for k in range(NZ):
            p = Vector(((GX0 + i) * 32 - 131072.0, (GY0 + j) * 32 - 131072.0, (GZ0 + k) * 64 - 131072.0))
            back = 0
            up_back = False
            for ax in axes:
                h = bvh.ray_cast(p, ax, 4000.0)
                if h[0] is not None and h[1].dot(ax) > 0:
                    back += 1
                    if ax.z == 1:
                        up_back = True
            n = idx(i, j, k)
            if back >= 4 or up_back:      # inside a brush, or below terrain (up ray hits a back face)
                ins[n] = 1
                continue
            lit = 0
            for d in sun_dirs:
                if bvh.ray_cast(p + d * 0.5, d, 6000.0)[0] is None:
                    lit += 1
            sun[n] = int(round(255.0 * lit / len(sun_dirs)))
            w = 0.0; s = 0.0
            for d in sky_dirs:
                wt = d.z
                w += wt
                if bvh.ray_cast(p + d * 0.5, d, 700.0)[0] is None:
                    s += wt
            sky[n] = int(round(255.0 * s / w))
    print("row", i, "of", NX, flush=True)

# fill inside points from air neighbours
for it in range(6):
    changed = 0
    ns, nk = sun[:], sky[:]
    for i in range(NX):
        for j in range(NY):
            for k in range(NZ):
                n = idx(i, j, k)
                if ins[n] != 1:
                    continue
                acc = []
                for di, dj, dk in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
                    a2, b2, c2 = i + di, j + dj, k + dk
                    if 0 <= a2 < NX and 0 <= b2 < NY and 0 <= c2 < NZ and ins[idx(a2, b2, c2)] == 0:
                        acc.append(idx(a2, b2, c2))
                if acc:
                    ns[n] = sum(sun[q] for q in acc) // len(acc)
                    nk[n] = sum(sky[q] for q in acc) // len(acc)
                    ins[n] = 2
                    changed += 1
    sun, sky = ns, nk
    ins = [0 if v == 2 else v for v in ins] if False else ins
    # mark newly filled as air for the next pass
    ins = [0 if v == 2 else v for v in ins]
    if not changed:
        break

n_in = sum(1 for v in ins if v == 1)
print("unfilled inside points:", n_in)
with open(OUT, "wb") as f:
    for n in range(total):
        f.write(bytes((sun[n], sky[n], ins[n] & 1)))
import collections
print("sun hist", sorted(collections.Counter(v // 32 for v in sun).items()))
print("sky hist", sorted(collections.Counter(v // 32 for v in sky).items()))
