"""Run inside Blender (headless): render glTF models front-on, orthographic, same scale for every model.
  blender -b --factory-startup --python blender_render.py -- <jobs.json>
jobs.json: {"width": 500, "height": 940, "ortho": 84.0, "z_center": 37.0, "engine": "WORKBENCH",
            "jobs": [["model.gltf", "out.png"], ...]}
Output PNGs have a transparent background (composite them yourself)."""
import json, math, os, sys
import bpy

cfg = json.load(open(sys.argv[sys.argv.index('--') + 1], encoding='utf-8'))


def setup_scene():
    sc = bpy.context.scene
    r = sc.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = cfg['width'], cfg['height'], 100
    r.film_transparent = True
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGBA'
    if cfg.get('engine', 'WORKBENCH') == 'WORKBENCH':
        r.engine = 'BLENDER_WORKBENCH'
        sh = sc.display.shading
        sh.light = 'STUDIO'
        sh.color_type = 'TEXTURE'
        sh.show_cavity = True
        sh.cavity_type = 'WORLD'
        sh.show_specular_highlight = True
        sc.display.render_aa = '16'
    else:
        r.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in bpy.types.RenderSettings.bl_rna.properties[
            'engine'].enum_items.keys() else 'BLENDER_EEVEE'
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.exposure = cfg.get('exposure', 0.0)
    cam = bpy.data.cameras.new('cam')
    cam.type = 'ORTHO'
    cam.ortho_scale = cfg['ortho']
    obj = bpy.data.objects.new('cam', cam)
    sc.collection.objects.link(obj)
    # glTF +X (model front) stays +X in Blender, glTF +Y (up) becomes Blender +Z
    obj.location = (200.0, 0.0, cfg['z_center'])
    obj.rotation_euler = (math.radians(90), 0.0, math.radians(90))
    sc.camera = obj


INDEX = {}
for d in cfg.get('image_dirs', []):
    for root, _, files in os.walk(d):
        for f in files:
            INDEX.setdefault(f.lower(), os.path.join(root, f))


def fix_missing_images():
    """Textures that live in other zones (e.g. common_mp arm/skin masks) would render magenta:
    look them up by file name in image_dirs, else give them a neutral flat colour."""
    for img in bpy.data.images:
        path = bpy.path.abspath(img.filepath) if img.filepath else ''
        if not path or os.path.isfile(path):
            continue
        hit = INDEX.get(os.path.basename(path).lower())
        if hit:
            img.filepath = hit
            img.reload()
            continue
        name = os.path.basename(path).lower()
        skin = any(k in name for k in ('arm', 'skin', 'head', 'hand', 'face'))
        img.source = 'GENERATED'
        img.generated_width = img.generated_height = 4
        img.generated_color = (0.62, 0.47, 0.38, 1.0) if skin else (0.35, 0.35, 0.35, 1.0)


for src, out in cfg['jobs']:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    setup_scene()
    bpy.ops.import_scene.gltf(filepath=src)
    fix_missing_images()
    for o in bpy.context.scene.objects:
        if o.type == 'MESH':
            for p in o.data.polygons:
                p.use_smooth = True
    bpy.context.scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print('CHARFORGE_RENDER', out, os.path.isfile(out))
