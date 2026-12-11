"""Run INSIDE Blender (MCP / text editor) on the fitting scene (bszm_m27.blend): writes work/geom_*.json for build.py.

Scene (collection WORK, Blender units = COD inches in the stock view model's j_gun space: X forward, Y left, Z up):
  BODY         Snowbreak wp05a_askin06 (scale 1, offset (-6.707, 0, 1.154) = bore on the stock bore, magazine socket
               on the stock magazine offset). Point attribute 'comp' = connected part id; parts 22/59/148 = the
               built-in angled foregrip (stretched / widened / flattened under the stock left hand, 'orig' = the
               untouched coordinates), part 57 = charging handle (-> j_handle).
  SCOPE        wp05a_scopeskin06 lowered 0.11 in onto the stock iron-sight line, both lens discs removed (view).
  SCOPE_WORLD  the same with lenses (world model).
  DOT          aiming dot inside the tube (view only, stock tritium material).
  MAG          wp05a_magazineskin06 at the stock magazine offset.
Vertex = [x y z nx ny nz u v bone]; uv = Blender uv (v up).
"""
import bpy, bmesh, json, os, sys
from mathutils import Matrix, Vector

try:
    _HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    _HERE = None
_TOOLS = os.path.dirname(_HERE) if _HERE else os.environ.get('BO2_TOOLS', '')
if _TOOLS and _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)
import paths
GAME = paths.GAME
OUT = os.path.join(paths.TOOLS, 'BaishaM27', 'work')
MAG_OFS = Vector((3.389, 0.0, -0.383))       # hk416_mp attachViewModelOffset7
WORLD_OFS = Vector((-9.81, 0.0, -3.0))       # j_gun space -> tag_weapon space of the world model
HANDLE_PART = 57


def tris(obj, M, mat, bonefn):
    me = obj.data.copy()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
    me.update()
    cn = [tuple(c.vector) for c in me.corner_normals]
    uvl = me.uv_layers[0].data if len(me.uv_layers) else None
    R = M.to_3x3()
    out = []
    for p in me.polygons:
        tri = []
        for li in p.loop_indices:
            v = me.vertices[me.loops[li].vertex_index]
            pos = M @ v.co
            n = (R @ Vector(cn[li])).normalized()
            uv = tuple(uvl[li].uv) if uvl else (0.5, 0.5)
            tri.append([round(pos.x, 5), round(pos.y, 5), round(pos.z, 5), round(n.x, 5), round(n.y, 5),
                        round(n.z, 5), round(uv[0], 6), round(uv[1], 6), bonefn(v)])
        out.append(tri)
    bpy.data.meshes.remove(me)
    return {mat: out}


def merge(dst, src):
    for k, v in src.items():
        dst.setdefault(k, []).extend(v)


def main():
    os.makedirs(OUT, exist_ok=True)
    O = bpy.data.objects
    body = O['BODY']
    comp = [0] * len(body.data.vertices)
    body.data.attributes['comp'].data.foreach_get('value', comp)
    I = Matrix()
    Wm = Matrix.Translation(WORLD_OFS)
    Mm = Matrix.Translation(-MAG_OFS)
    view, world, mag = {}, {}, {}
    merge(view, tris(body, I, 'bszm_body', lambda v: 'j_handle' if comp[v.index] == HANDLE_PART else 'j_gun'))
    merge(view, tris(O['SCOPE'], I, 'bszm_scope', lambda v: 'tag_sights'))
    merge(view, tris(O['DOT'], I, 'dot', lambda v: 'tag_sights'))
    merge(world, tris(body, Wm, 'bszm_body', lambda v: 'tag_weapon'))
    merge(world, tris(O['SCOPE_WORLD'], Wm, 'bszm_scope', lambda v: 'tag_sights'))
    merge(mag, tris(O['MAG'], Mm, 'bszm_mag', lambda v: 'tag_clip'))
    for name, g in (('view', view), ('world', world), ('mag', mag)):
        json.dump(g, open(os.path.join(OUT, 'geom_%s.json' % name), 'w'))
        print(name, {k: len(v) for k, v in g.items()})


main()
