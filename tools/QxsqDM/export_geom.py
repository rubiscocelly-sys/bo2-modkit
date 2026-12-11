"""Run INSIDE Blender (Text editor / MCP) on the 千雪诉情 scene: writes work/geom_view.json + work/geom_world.json
for build.py. Same code as the session of 2026-11-14 that built mp_qxsq_dm.

Scene objects it reads (snow frame = Blender metres, gun along +X, axis y -0.55 z -0.0245):
  wp09a_askin01_skm (body; Bone02-weighted verts = spinning barrels -> j_barrel; material index 1 = muzzle section)
  wp09a_magazineskin01_sm, wp09a_gripskin01_sm (rear hook already flipped up)
  dm_side_handle (copy of the stock view handle, weights j_handle1/j_handle2, custom prop bo2_to_snow_offset)
  dm_hinge_mount (1P hinge mount box + pin), dm3p_mount mesh (3P strut, weapon-space inches)
  t6_wpn_minigun_view_lod0_skel (stock view model import: its matrix_world = j_gun frame, 0.0254 scale)
The 3P side handle is cut from the stock world model glTF (imported temporarily, then removed).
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
OUT = os.path.join(paths.TOOLS, 'QxsqDM', 'work')
WORLD_GLTF = os.path.join(paths.MATERIAL, 'Gatling', 'bo2', 'minigun', 'model_export', 't6_wpn_minigun_world_lod0.gltf')
S = 0.0254
# a flat spot of the stock minigun atlas (UV centre of the side handle's largest blue face); the 1P mount used the
# exact value, the 3P strut the rounded one (kept so the output matches the installed build byte for byte)
MOUNT_UV_VIEW = (0.488932, 0.670654)
MOUNT_UV = (0.4889, 0.6707)


def tris(obj_or_mesh, M, matfn, bonefn, uvfix=None, mesh=None):
    me = (mesh or obj_or_mesh.data).copy()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
    me.update()
    cn = [tuple(c.vector) for c in me.corner_normals]
    uvl = me.uv_layers[0].data if len(me.uv_layers) else None
    R = M.to_3x3().normalized()
    gname = {g.index: g.name for g in obj_or_mesh.vertex_groups} if hasattr(obj_or_mesh, 'vertex_groups') else {}
    prims = {}
    for p in me.polygons:
        tri = []
        for li in p.loop_indices:
            v = me.vertices[me.loops[li].vertex_index]
            pos = M @ v.co; n = (R @ Vector(cn[li])).normalized()
            uv = tuple(uvl[li].uv) if uvl else (0.0, 0.0)
            if uvfix:
                uv = uvfix(uv)
            tri.append([round(pos.x, 5), round(pos.y, 5), round(pos.z, 5), round(n.x, 5), round(n.y, 5),
                        round(n.z, 5), round(uv[0], 6), round(uv[1], 6), bonefn(v, gname)])
        prims.setdefault(matfn(p), []).append(tri)
    bpy.data.meshes.remove(me)
    return prims


def merge(dst, src):
    for k, v in src.items():
        dst.setdefault(k, []).extend(v)


def main():
    os.makedirs(OUT, exist_ok=True)
    skelWi = bpy.data.objects['t6_wpn_minigun_view_lod0_skel'].matrix_world.inverted()
    h = bpy.data.objects['dm_side_handle']
    U = Matrix.Translation(-Vector(h['bo2_to_snow_offset']))
    VIEW = skelWi @ U
    WORLD = Matrix.Translation((34.40, -0.008, -6.92)) @ Matrix.Scale(1 / S, 4) @ Matrix.Translation(
        -Vector((0.605, -0.55, -0.0245)))
    body = bpy.data.objects['wp09a_askin01_skm']
    gb = body.vertex_groups['Bone02'].index
    flat = lambda uv: (MOUNT_UV_VIEW[0] + (uv[0] - 0.5) * 0.004, MOUNT_UV_VIEW[1] + (uv[1] - 0.5) * 0.004)
    hw = lambda p: 'qxsq_hblue' if p.material_index == 1 else 'qxsq_hwhite'

    def body_bone(root):
        return lambda v, g: 'j_barrel' if any(e.group == gb and e.weight > 0.5 for e in v.groups) else root

    def dom(v, g):
        if not v.groups:
            return 'j_gun'
        n = g[max(v.groups, key=lambda e: e.weight).group]
        return n if n in ('j_handle1', 'j_handle2') else 'j_gun'
    body_mat = lambda p: 'qxsq_body_glass' if p.material_index == 1 else 'qxsq_body'
    view, world = {}, {}
    merge(view, tris(body, VIEW @ body.matrix_world, body_mat, body_bone('j_gun')))
    merge(world, tris(body, WORLD @ body.matrix_world, body_mat, body_bone('tag_weapon')))
    for n, mat in (('wp09a_magazineskin01_sm', 'qxsq_mag'), ('wp09a_gripskin01_sm', 'qxsq_grip')):
        o = bpy.data.objects[n]
        merge(view, tris(o, VIEW @ o.matrix_world, lambda p, m=mat: m, lambda v, g: 'j_gun'))
        merge(world, tris(o, WORLD @ o.matrix_world, lambda p, m=mat: m, lambda v, g: 'tag_weapon'))
    merge(view, tris(h, VIEW @ h.matrix_world, hw, dom))
    mo = bpy.data.objects['dm_hinge_mount']
    merge(view, tris(mo, VIEW @ mo.matrix_world, hw, lambda v, g: 'j_gun', flat))
    # 3P handle: stock world model faces left of the gun (y > 5 in), minus a housing plate
    before = set(bpy.data.objects.keys())
    bpy.ops.import_scene.gltf(filepath=WORLD_GLTF)
    new = [bpy.data.objects[n] for n in set(bpy.data.objects.keys()) - before]
    src = [o for o in new if o.type == 'MESH' and any(m.name.startswith('mc/mtl_t6_wpn_minigun') and
                                                     'ammo' not in m.name for m in o.data.materials)][0]
    me = src.data.copy(); me.transform(src.matrix_world)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not all(v.co.y > 5.0 for v in f.verts)
                               or all(v.co.y < 6.4 and v.co.z < -9.4 for v in f.verts)], context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(me); bm.free()
    merge(world, tris(src, Matrix(), lambda p: 'qxsq_hwhite' if p.center.y > 7.5 else 'qxsq_hblue',
                      lambda v, g: 'tag_weapon', mesh=me))
    bpy.data.meshes.remove(me)
    for o in new:
        bpy.data.objects.remove(o, do_unlink=True)
    sm = bpy.data.meshes['dm3p_mount']
    merge(world, tris(sm, Matrix(), lambda p: 'qxsq_hblue', lambda v, g: 'tag_weapon',
                      lambda uv: MOUNT_UV, mesh=sm))
    json.dump(view, open(os.path.join(OUT, 'geom_view.json'), 'w'))
    json.dump(world, open(os.path.join(OUT, 'geom_world.json'), 'w'))
    print({k: len(v) for k, v in view.items()}, {k: len(v) for k, v in world.items()})


main()
