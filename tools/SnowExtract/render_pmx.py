# Blender (background) batch renderer: textured front/back views of finished PMX models.
#   blender -b --factory-startup -P render_pmx.py -- <list.txt> [height]
# list.txt: one "<model.pmx>\t<out_prefix>" per line -> <out_prefix>_front.png, <out_prefix>_back.png
# (transparent background, orthographic, EEVEE, texture alpha kept). Existing outputs are skipped.
# Optional 3rd column: a CharForge config json -> its "exclude" materials are hidden and materials with
# "alpha": "unlit"/"unlit_opaque" render self-lit (emission x glow) with their "color" texture (fxbake output).
import bpy, sys, os, math
try:
    _HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    _HERE = None
if _HERE:
    sys.path.insert(0, os.path.dirname(_HERE))
import paths
GAME = paths.GAME
CF = os.path.join(paths.TOOLS, 'CharForge')
sys.path.insert(0, CF)
import pmx

a = sys.argv[sys.argv.index('--') + 1:]
jobs = [l.rstrip('\n').split('\t') for l in open(a[0], encoding='utf-8') if l.strip()]
H = int(a[1]) if len(a) > 1 else 1600


def setup_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    ids = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
    sc.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in ids else 'BLENDER_EEVEE'
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    sc.view_settings.view_transform = 'Standard'
    w = bpy.data.worlds.new('w'); w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.42, 0.42, 0.45, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = 1.0
    sc.world = w
    return sc


def build(path, cfg=None):
    import json
    m = pmx.load(path)
    base = os.path.dirname(os.path.abspath(path))
    notex = cfg == '@notex'     # hide every material without a usable colour texture (effect-only parts)
    cf = json.load(open(cfg, encoding='utf-8')) if cfg and not notex else {}
    excl = set(cf.get('exclude', []))
    if notex:
        for mi, mat in enumerate(m.materials):
            t = mat['tex']
            if not (0 <= t < len(m.textures) and os.path.isfile(os.path.join(base, m.textures[t].replace(chr(92), os.sep)))):
                excl.add(mi)
    unlit = {k: v for k, v in cf.get('materials', {}).items() if v.get('alpha') in ('unlit', 'unlit_opaque')}
    verts = [(p[0], p[2], p[1]) for p in m.pos]          # PMX (left-handed, +Y up, faces -Z) -> Blender
    me = bpy.data.meshes.new('m')
    me.from_pydata(verts, [], [tuple(f) for f in m.faces])
    uvl = me.uv_layers.new()
    loops_v = [0] * len(me.loops)
    me.loops.foreach_get('vertex_index', loops_v)
    uvs = []
    for vi in loops_v:
        u, v = m.uv[vi]
        uvs += (u, 1.0 - v)
    uvl.data.foreach_set('uv', uvs)
    imgs = {}
    for mi, mat in enumerate(m.materials):
        bm = bpy.data.materials.new('mat%d' % mi); bm.use_nodes = True
        nt = bm.node_tree; bsdf = nt.nodes['Principled BSDF']
        if mi in excl or mat['name'] in unlit:
            out = nt.nodes['Material Output']
            for n in list(nt.nodes):
                if n != out:
                    nt.nodes.remove(n)
            tr = nt.nodes.new('ShaderNodeBsdfTransparent')
            if mi in excl:
                nt.links.new(tr.outputs[0], out.inputs['Surface'])
            else:
                u = unlit[mat['name']]
                tn = nt.nodes.new('ShaderNodeTexImage')
                tn.image = bpy.data.images.load(os.path.join(base, u['color']))
                em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = u.get('glow', 1.0)
                nt.links.new(tn.outputs['Color'], em.inputs['Color'])
                mix = nt.nodes.new('ShaderNodeMixShader')
                if u['alpha'] == 'unlit':
                    nt.links.new(tn.outputs['Alpha'], mix.inputs[0])
                else:
                    mix.inputs[0].default_value = 1.0
                nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2])
                nt.links.new(mix.outputs[0], out.inputs['Surface'])
            bm.use_backface_culling = False
            if hasattr(bm, 'surface_render_method'):
                bm.surface_render_method = 'BLENDED'
            else:
                bm.blend_method = 'BLEND'
            me.materials.append(bm)
            continue
        bsdf.inputs['Roughness'].default_value = 0.85
        dr, dg, db, da = mat['diffuse']
        bsdf.inputs['Base Color'].default_value = (min(dr, 1), min(dg, 1), min(db, 1), 1)
        t = mat['tex']
        if 0 <= t < len(m.textures):
            p = os.path.join(base, m.textures[t].replace('\\', os.sep))
            if os.path.isfile(p):
                if p not in imgs:
                    imgs[p] = bpy.data.images.load(p)
                tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = imgs[p]
                nt.links.new(tn.outputs['Color'], bsdf.inputs['Base Color'])
                if da < 0.999:
                    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
                    mul.inputs[1].default_value = da
                    nt.links.new(tn.outputs['Alpha'], mul.inputs[0]); nt.links.new(mul.outputs[0], bsdf.inputs['Alpha'])
                else:
                    nt.links.new(tn.outputs['Alpha'], bsdf.inputs['Alpha'])
        elif da < 0.999:
            bsdf.inputs['Alpha'].default_value = da
        bm.use_backface_culling = False
        if hasattr(bm, 'surface_render_method'):
            bm.surface_render_method = 'BLENDED' if da < 0.999 else 'DITHERED'
        else:
            bm.blend_method = 'HASHED'
        me.materials.append(bm)
    mi_of_face = []
    for mi, mat in enumerate(m.materials):
        a0, b0 = mat['faces']
        mi_of_face += [mi] * (b0 - a0)
    me.polygons.foreach_set('material_index', mi_of_face[:len(me.polygons)])
    for p in me.polygons:
        p.use_smooth = True
    me.update()
    ob = bpy.data.objects.new('model', me)
    bpy.context.scene.collection.objects.link(ob)
    xs = [v[0] for v in verts]; ys = [v[1] for v in verts]; zs = [v[2] for v in verts]
    return (min(xs), max(xs)), (min(ys), max(ys)), (min(zs), max(zs))


def render(job):
    path, prefix = job[0], job[1]
    if all(os.path.isfile(prefix + '_%s.png' % v) for v in ('front', 'back')):
        return
    sc = setup_scene()
    (x0, x1), (y0, y1), (z0, z1) = build(path, job[2] if len(job) > 2 and job[2] else None)
    hz = z1 - z0; wx = 2 * max(abs(x0), abs(x1))
    sc.render.resolution_y = H
    sc.render.resolution_x = max(64, int(H * (wx * 1.04) / (hz * 1.04)) // 2 * 2)
    cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = max(hz, wx) * 1.04
    cam.sensor_fit = 'VERTICAL' if hz >= wx else 'HORIZONTAL'
    co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
    sun = bpy.data.lights.new('s', 'SUN'); sun.energy = 2.8
    so = bpy.data.objects.new('s', sun); sc.collection.objects.link(so)
    cz = (z0 + z1) / 2; r = 10 * hz
    for name, ang in (('front', 0), ('back', 180)):
        ax = math.radians(ang)
        co.location = (r * math.sin(ax), -r * math.cos(ax), cz)
        co.rotation_euler = (math.radians(90), 0, ax)
        so.rotation_euler = (math.radians(55), 0, ax + math.radians(-30))
        sc.render.filepath = prefix + '_%s.png' % name
        bpy.ops.render.render(write_still=True)
    print('RENDERED', prefix, flush=True)


for j in jobs:
    try:
        render(j)
    except Exception as e:
        print('FAILED', j[0], repr(e), flush=True)
