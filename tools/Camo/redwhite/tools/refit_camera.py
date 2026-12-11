# Refit the saved showcase camera to ALL guns (the last render pass left it framing Ballista only),
# then re-save the same .blend and render a proof frame. Run headless with file=redwhite_guns.blend.
import bpy, os, sys
from mathutils import Vector, Matrix

try:
    _HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    _HERE = None
if _HERE:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(_HERE))))
import paths
GAME = paths.GAME
CAMO = paths.CAMO

sc = bpy.context.scene
RES = (sc.render.resolution_x, sc.render.resolution_y)
cam = sc.camera
cd = cam.data
pts = []
dg = bpy.context.evaluated_depsgraph_get()
for o in sc.objects:
    if o.type != 'MESH' or o.name.startswith("RW_Floor"):
        continue
    oe = o.evaluated_get(dg)
    me = oe.to_mesh()
    mw = oe.matrix_world
    for i in range(0, len(me.vertices), 2):
        pts.append(mw @ me.vertices[i].co)
    oe.to_mesh_clear()
lo = Vector([min(p[i] for p in pts) for i in range(3)])
hi = Vector([max(p[i] for p in pts) for i in range(3)])
size = hi - lo
L = max(size)
ctr = (lo + hi) * 0.5
up = Vector((0, 0, 1))
long_axis = Vector((1, 0, 0))
side = Vector((0, -1, 0))
print("REBFIT bbox", tuple(round(v, 3) for v in lo), tuple(round(v, 3) for v in hi), "L", round(L, 3))


def fit(direction, margin=1.06, look=None):
    lk0 = look if look is not None else ctr
    d = direction.normalized(); Z = d
    Y = (up - Z * up.dot(Z)).normalized(); X = Y.cross(Z).normalized()
    th = 18.0 / cd.lens
    tv = th * RES[1] / RES[0]
    lk = lk0.copy(); dist = L * 2.0; k = 9.9
    for _ in range(60):
        C = lk + d * dist
        nx = []; ny = []
        for p in pts:
            V = p - C
            dep = -V.dot(Z)
            nx.append(V.dot(X) / (dep * th))
            ny.append(V.dot(Y) / (dep * tv))
        k = max(max(map(abs, nx)), max(map(abs, ny)))
        dist *= (k * margin) ** 0.85
        lk += X * ((min(nx) + max(nx)) / 2 * dist * th) + Y * ((min(ny) + max(ny)) / 2 * dist * tv)
    loc = lk + d * dist
    cam.matrix_world = Matrix(((X.x, Y.x, Z.x, loc.x), (X.y, Y.y, Z.y, loc.y),
                               (X.z, Y.z, Z.z, loc.z), (0, 0, 0, 1)))
    return k


print("fitted worst_ndc=%.3f" % fit(side * 1.0 + up * 0.42 + long_axis * 0.30))
bpy.context.view_layer.update()
sc.render.resolution_percentage = 55
sc.render.filepath = os.path.join(CAMO, "redwhite", "preview", "verify_from_blend.png")
bpy.ops.render.render(write_still=True)
sc.render.resolution_percentage = 100
bpy.ops.wm.save_mainfile()
print("saved", bpy.data.filepath, "objs", len(sc.objects))
