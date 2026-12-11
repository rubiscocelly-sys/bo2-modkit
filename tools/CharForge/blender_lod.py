"""Run inside Blender (headless):
  blender -b --factory-startup --python blender_lod.py -- <in.gltf> <out_prefix> <ratio1,ratio2,...>
Writes <out_prefix>_<k>.glb for each ratio (k = 1, 2, ...): every mesh collapse-decimated to that ratio,
skin weights and UVs kept (Blender interpolates them), armature unchanged."""
import sys
import bpy

argv = sys.argv[sys.argv.index('--') + 1:]
src, prefix, ratios = argv[0], argv[1], [float(x) for x in argv[2].split(',')]
# optional 4th arg: JSON {material name without "mc/": [ratio lod1, lod2, ...]} (config "lod_keep")
import json
keep = json.loads(argv[3]) if len(argv) > 3 else {}


def mesh_ratio(o, k, ratio):
    for ms in o.data.materials:
        r = keep.get(ms.name.split('/')[-1]) if ms else None
        if r:
            return float(r[min(k, len(r)) - 1])
    return ratio

for k, ratio in enumerate(ratios, 1):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=src, merge_vertices=True)
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    before = sum(len(o.data.polygons) for o in meshes)
    for o in meshes:
        r = mesh_ratio(o, k, ratio)
        if r >= 0.999:
            for p in o.data.polygons:
                p.use_smooth = True
            continue
        bpy.ops.object.select_all(action='DESELECT')
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        m = o.modifiers.new('charforge_decimate', 'DECIMATE')
        m.decimate_type = 'COLLAPSE'
        m.ratio = r
        m.use_collapse_triangulate = True
        bpy.ops.object.modifier_move_to_index(modifier=m.name, index=0)
        bpy.ops.object.modifier_apply(modifier=m.name)
        for p in o.data.polygons:
            p.use_smooth = True
    after = sum(len(o.data.polygons) for o in meshes)
    out = '%s_%d.glb' % (prefix, k)
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_skins=True, export_animations=False,
                              export_morph=False, export_yup=True, export_apply=False, export_texcoords=True,
                              export_normals=True, export_tangents=False, export_materials='EXPORT')
    print('CHARFORGE_LOD %d ratio=%.3f tris %d -> %d : %s' % (k, ratio, before, after, out))
