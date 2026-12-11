# MapPort Shipment v0.2 lighting: runs after build_shipment_scene.build(), before export_glb().
#   densify()      split long edges of the graphics meshes so vertex lighting has resolution
#   bake_light()   Cycles: sun + sky (no albedo) -> vertex colour RGB (alpha kept for decal blends)
#   make_sky()     render 6 cube faces of a clear-morning sky with clouds; unlit cube around the map
#   minimap(), loadscreen()   top-down compass image and a beauty shot for the load screen
# Look target (user, 2026-12-04): blue sky, white clouds, bright sun, 10 am, realistic, slightly cool.
# The LJW Linker writes no lightmap (lmapCoord = 0, secondary = $gray), so world lighting is the
# vertex colour (same as ShepFX's BO1 ports); the sun light only lights characters and models.
import bpy, bmesh, json, math, os, re
import numpy as np
from mathutils import Vector, Matrix

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) if "__file__" in dir() else (
    os.path.dirname(os.path.dirname(os.path.abspath(bpy.data.filepath))) if bpy.data.filepath else os.getcwd())
ART = os.path.join(W, "build", "art")          # PNG outputs (sky faces, minimap, loadscreen)
MAT_MAP = os.path.join(W, "build", "material_map.json")
MAP = "mp_shipment"
SRC_SCENE = "mw3_shipment_src"
G = 1 / 0.0254                                  # Blender metres (source scene) -> game inches

# sun: MW3 Shipment worldspawn sundirection "-43 51.5 0" = elevation 43, azimuth 51.5 (~10 am)
SUN_ELEV, SUN_AZ = 43.0, 51.5
SUN_COLOR = (1.0, 0.955, 0.90)                  # slightly warm direct light
SUN_GAME_INTENSITY = 1.0                        # glb light extras (BO2 range 0..32)

PLAY = 1150.0              # |x|,|y| below this = play area (inside the fence)
EDGE_IN, EDGE_OUT = 28.0, 288.0   # max edge length for vertex lighting, inside / outside
MAX_VERTS = 60000
NO_DENSIFY = re.compile(r"mtl_lightgrass|mtl_drygrass|mtl_tree_green_pine|foliage", re.I)
FOLIAGE_CARD = re.compile(r"mtl_lightgrass|mtl_drygrass|tree_green_pine_canopy|foliage", re.I)
GRASS_CARD = re.compile(r"mtl_lightgrass|mtl_drygrass|foliage", re.I)

# light -> vertex colour curve: lum_out = TOP * (lum / ref) ** GAMMA, chroma kept at SAT
TOP, GAMMA, SAT, FLOOR = 1.0, 0.40, 0.65, 0.34   # v0.4 unlit world: vertex colour = final light


def gfx_objects():
    sc = bpy.data.scenes[MAP]
    return [o for o in sc.collection.children["shp_gfx"].children["shp_gfx_geometry"].objects if o.type == "MESH"]


def _t6_to_gw():
    mm = json.load(open(MAT_MAP, encoding="utf-8"))
    out = {}
    for gw, e in mm.items():
        if e.get("class") != "skip" and e.get("t6"):
            out.setdefault(e["t6"], (gw, e["class"]))
    return out


# ---------------------------------------------------------------- densify
def _split_long(me, max_edge, in_play):
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.02)
    for _ in range(8):
        long_e = [e for e in bm.edges if e.calc_length() > max_edge(e)]
        if not long_e:
            break
        bmesh.ops.subdivide_edges(bm, edges=long_e, cuts=1, use_grid_fill=False)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    bm.to_mesh(me)
    bm.free()


def _split_object(o, coll):
    """split a mesh object into pieces <= MAX_VERTS (corner-domain data => verts are per loop
    after glTF export; count loops to be safe) by recursive halving along the longest axis"""
    out = []
    todo = [o]
    while todo:
        ob = todo.pop()
        me = ob.data
        if len(me.loops) <= MAX_VERTS:
            out.append(ob)
            continue
        cs = np.array([p.center[:] for p in me.polygons])
        ax = int(np.argmax(cs.max(0) - cs.min(0)))
        med = float(np.median(cs[:, ax]))
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.faces.ensure_lookup_table()
        far = [f for f in bm.faces if f.calc_center_median()[ax] > med]
        nb = bm.copy()
        bmesh.ops.delete(bm, geom=far, context="FACES")
        bm.to_mesh(me)
        bm.free()
        nb.faces.ensure_lookup_table()
        near = [f for f in nb.faces if f.calc_center_median()[ax] <= med]
        bmesh.ops.delete(nb, geom=near, context="FACES")
        me2 = me.copy()
        nb.to_mesh(me2)
        nb.free()
        ob2 = ob.copy()
        ob2.data = me2
        ob2.name = ob.name + "_s"
        coll.objects.link(ob2)
        todo += [ob, ob2]
    return out


def densify():
    sc = bpy.data.scenes[MAP]
    coll = sc.collection.children["shp_gfx"].children["shp_gfx_geometry"]
    before = sum(len(o.data.loops) for o in gfx_objects())

    def max_edge(e):
        c = (e.verts[0].co + e.verts[1].co) / 2
        return EDGE_IN if abs(c.x) < PLAY and abs(c.y) < PLAY else EDGE_OUT
    for o in list(gfx_objects()):
        if NO_DENSIFY.search(o.name):
            continue
        _split_long(o.data, max_edge, None)
    for o in list(gfx_objects()):
        _split_object(o, coll)
    after = sum(len(o.data.loops) for o in gfx_objects())
    print("densify: loops %d -> %d, objects %d" % (before, after, len(gfx_objects())))


# ---------------------------------------------------------------- world / sun
def sun_dir():
    """unit vector towards the sun (game space, Z up)"""
    e, a = math.radians(SUN_ELEV), math.radians(SUN_AZ)
    return Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))


SKY = dict(sky_type="MULTIPLE_SCATTERING", altitude=50.0, air_density=1.0, aerosol_density=1.0,
           dust_density=1.0, ozone_density=1.0, sun_intensity=1.0)
SKY_SCALE = 0.125          # physical sky radiance -> display (= exposure -3 EV)
BAKE_SUN = 6.0             # bake sun W/m2 with the sky at SKY_SCALE: diffuse/direct ~ 0.3


def setup_world(sc, clouds=True, sun_disc=False, strength=1.0, **over):
    w = bpy.data.worlds.get("shp_sky") or bpy.data.worlds.new("shp_sky")
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky_defaults = dict(SKY)
    if clouds:
        sky_defaults.update(aerosol_density=0.35, dust_density=0.35, ground_rgb=(2.4, 2.7, 3.2))
    p = dict(sky_defaults, **over)
    for t in (p["sky_type"], "NISHITA", "MULTIPLE_SCATTERING", "SINGLE_SCATTERING"):
        try:
            sky.sky_type = t
            break
        except TypeError:
            continue
    sky.sun_disc = sun_disc
    sky.sun_elevation = math.radians(SUN_ELEV)
    sky.sun_rotation = math.radians(90.0 - SUN_AZ)      # Blender: 0 = +Y, clockwise
    for k in ("altitude", "air_density", "aerosol_density", "dust_density", "ozone_density", "sun_intensity"):
        if hasattr(sky, k):
            setattr(sky, k, p[k])
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    # below the horizon: mirror the direction up so the ground shows horizon haze, not black
    zabs = nt.nodes.new("ShaderNodeMath")
    zabs.operation = "ABSOLUTE"
    nt.links.new(sep.outputs["Z"], zabs.inputs[0])
    zmin = nt.nodes.new("ShaderNodeMath")
    zmin.operation = "MAXIMUM"
    zmin.inputs[1].default_value = 0.004
    nt.links.new(zabs.outputs[0], zmin.inputs[0])
    dirv = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(sep.outputs["X"], dirv.inputs["X"])
    nt.links.new(sep.outputs["Y"], dirv.inputs["Y"])
    nt.links.new(zmin.outputs[0], dirv.inputs["Z"])
    nt.links.new(dirv.outputs[0], sky.inputs[0])
    skys = nt.nodes.new("ShaderNodeMixRGB")          # physical sky -> display range
    skys.blend_type = "MULTIPLY"
    skys.inputs["Fac"].default_value = 1.0
    s = p.get("sky_scale", SKY_SCALE)
    skys.inputs[2].default_value = (s, s, s, 1)
    gnd = nt.nodes.new("ShaderNodeMapRange")          # 1 below the horizon, 0 above
    gnd.inputs["From Min"].default_value = -0.03
    gnd.inputs["From Max"].default_value = 0.0
    gnd.inputs["To Min"].default_value = 1.0
    gnd.inputs["To Max"].default_value = 0.0
    nt.links.new(sep.outputs["Z"], gnd.inputs["Value"])
    gmix = nt.nodes.new("ShaderNodeMixRGB")
    nt.links.new(gnd.outputs["Result"], gmix.inputs["Fac"])
    nt.links.new(sky.outputs["Color"], gmix.inputs[1])
    g = p.get("ground_rgb", (4.6, 5.0, 5.6))          # haze, in physical units (x SKY_SCALE later)
    gmix.inputs[2].default_value = (g[0], g[1], g[2], 1)
    nt.links.new(gmix.outputs[0], skys.inputs[1])
    sky_col_out = skys.outputs[0]
    if clouds:
        # Attenuate glaring white horizon haze while preserving upper blue sky
        hz_dim = nt.nodes.new("ShaderNodeMapRange")
        hz_dim.interpolation_type = "SMOOTHSTEP"
        hz_dim.inputs["From Min"].default_value = 0.0
        hz_dim.inputs["From Max"].default_value = 0.30
        hz_dim.inputs["To Min"].default_value = 0.56
        hz_dim.inputs["To Max"].default_value = 1.0
        nt.links.new(zabs.outputs[0], hz_dim.inputs["Value"])
        sky_att = nt.nodes.new("ShaderNodeMixRGB")
        sky_att.blend_type = "MULTIPLY"
        sky_att.inputs["Fac"].default_value = 1.0
        nt.links.new(skys.outputs[0], sky_att.inputs[1])
        nt.links.new(hz_dim.outputs["Result"], sky_att.inputs[2])
        sky_col_out = sky_att.outputs[0]
    if clouds:
        # 2D cloud layer: direction projected on a plane, fbm noise -> coverage, fades at the horizon
        zc = nt.nodes.new("ShaderNodeMath")
        zc.operation = "MAXIMUM"
        zc.inputs[1].default_value = 0.04
        nt.links.new(sep.outputs["Z"], zc.inputs[0])
        cxy = nt.nodes.new("ShaderNodeCombineXYZ")
        dx = nt.nodes.new("ShaderNodeMath")
        dx.operation = "DIVIDE"
        dy = nt.nodes.new("ShaderNodeMath")
        dy.operation = "DIVIDE"
        nt.links.new(sep.outputs["X"], dx.inputs[0])
        nt.links.new(zc.outputs[0], dx.inputs[1])
        nt.links.new(sep.outputs["Y"], dy.inputs[0])
        nt.links.new(zc.outputs[0], dy.inputs[1])
        nt.links.new(dx.outputs[0], cxy.inputs["X"])
        nt.links.new(dy.outputs[0], cxy.inputs["Y"])
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.noise_dimensions = "2D"
        noise.inputs["Scale"].default_value = p.get("cloud_scale", 1.6)
        noise.inputs["Detail"].default_value = 9.0
        noise.inputs["Roughness"].default_value = 0.58
        nt.links.new(cxy.outputs[0], noise.inputs["Vector"])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = p.get("cloud_lo", 0.52)
        ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
        ramp.color_ramp.elements[1].position = p.get("cloud_hi", 0.66)
        ramp.color_ramp.elements[1].color = (1, 1, 1, 1)
        nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
        # horizon fade: coverage * smoothstep(z, 0.02, 0.2)
        hz = nt.nodes.new("ShaderNodeMapRange")
        hz.interpolation_type = "SMOOTHSTEP"
        hz.inputs["From Min"].default_value = 0.02
        hz.inputs["From Max"].default_value = 0.2
        nt.links.new(sep.outputs["Z"], hz.inputs["Value"])
        cov = nt.nodes.new("ShaderNodeMath")
        cov.operation = "MULTIPLY"
        nt.links.new(ramp.outputs["Color"], cov.inputs[0])
        nt.links.new(hz.outputs["Result"], cov.inputs[1])
        # cloud shading: brighter towards the sun, darker bellies from the noise itself
        dot = nt.nodes.new("ShaderNodeVectorMath")
        dot.operation = "DOT_PRODUCT"
        dot.inputs[1].default_value = sun_dir()
        nt.links.new(tc.outputs["Generated"], dot.inputs[0])
        shade = nt.nodes.new("ShaderNodeMapRange")
        shade.inputs["From Min"].default_value = -1.0
        shade.inputs["From Max"].default_value = 1.0
        shade.inputs["To Min"].default_value = 0.62
        shade.inputs["To Max"].default_value = 1.05
        nt.links.new(dot.outputs["Value"], shade.inputs["Value"])
        belly = nt.nodes.new("ShaderNodeMapRange")
        belly.inputs["From Min"].default_value = p.get("cloud_lo", 0.52)
        belly.inputs["From Max"].default_value = 0.8
        belly.inputs["To Min"].default_value = 1.0
        belly.inputs["To Max"].default_value = 0.78
        nt.links.new(noise.outputs["Fac"], belly.inputs["Value"])
        sh2 = nt.nodes.new("ShaderNodeMath")
        sh2.operation = "MULTIPLY"
        nt.links.new(shade.outputs["Result"], sh2.inputs[0])
        nt.links.new(belly.outputs["Result"], sh2.inputs[1])
        ccol = nt.nodes.new("ShaderNodeMixRGB")
        ccol.blend_type = "MULTIPLY"
        ccol.inputs["Fac"].default_value = 1.0
        ccol.inputs[1].default_value = (0.93, 0.95, 1.0, 1)
        nt.links.new(sh2.outputs[0], ccol.inputs[2])
        mix = nt.nodes.new("ShaderNodeMixRGB")
        nt.links.new(cov.outputs[0], mix.inputs["Fac"])
        nt.links.new(sky_col_out, mix.inputs[1])
        nt.links.new(ccol.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], bg.inputs["Color"])
    else:
        nt.links.new(sky_col_out, bg.inputs["Color"])
    nt.links.new(bg.outputs[0], out.inputs["Surface"])
    sc.world = w
    return w


def setup_sun(sc, energy=4.0):
    lt = bpy.data.lights.get("shp_bake_sun") or bpy.data.lights.new("shp_bake_sun", "SUN")
    lt.energy = energy
    lt.color = SUN_COLOR
    lt.angle = math.radians(0.6)
    o = bpy.data.objects.get("shp_bake_sun") or bpy.data.objects.new("shp_bake_sun", lt)
    if o.name not in sc.collection.objects:
        sc.collection.objects.link(o)
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = sun_dir().to_track_quat("Z", "Y")
    return o


def set_engine(sc, eng):
    for name in ([eng] if eng != "EEVEE" else ["BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"]):
        try:
            sc.render.engine = name
            return
        except TypeError:
            continue


# ---------------------------------------------------------------- bake
def _bake_material(t6, gwinfo):
    m = bpy.data.materials.get("bake:" + t6) or bpy.data.materials.new("bake:" + t6)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.9
    nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
    img = None
    cls = "opaque"
    if gwinfo:
        gw, cls = gwinfo
        sm = bpy.data.materials.get(gw)
        if sm and sm.use_nodes:
            img = next((n.image for n in sm.node_tree.nodes if n.type == "TEX_IMAGE" and n.image), None)
    if img is not None:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        if cls == "alphatest":
            nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    else:
        bsdf.inputs["Base Color"].default_value = (0.4, 0.38, 0.35, 1)
    return m


def bake_light(samples=96):
    sc = bpy.data.scenes[MAP]
    set_scene(sc)
    set_engine(sc, "CYCLES")
    sc.cycles.samples = samples
    sc.cycles.use_denoising = False
    try:
        sc.cycles.device = "GPU"
    except Exception:
        pass
    setup_world(sc, clouds=False, sun_disc=False, strength=1.0, ground_rgb=(1.4, 1.35, 1.25))
    sun = setup_sun(sc, energy=BAKE_SUN)
    # collision / entity collections out of the render
    for c in sc.collection.children["shp_col"].children_recursive:
        c.hide_render = True
    sc.collection.children["shp_col"].hide_render = True
    t2g = _t6_to_gw()
    objs = gfx_objects()
    saved = {}
    for o in objs:
        t6 = o.active_material["name"] if o.active_material else ""
        saved[o.name] = o.data.materials[0]
        o.data.materials[0] = _bake_material(t6, t2g.get(t6))
        decal = o.get("type") == "lit_transparent"
        no_shadow = decal or bool(GRASS_CARD.search(o.name))
        o.visible_shadow = not no_shadow
        o.visible_diffuse = not decal
        o.visible_glossy = not decal
        me = o.data
        if "Bake" not in me.color_attributes:
            me.color_attributes.new("Bake", "FLOAT_COLOR", "CORNER")
        me.color_attributes.active_color = me.color_attributes["Bake"]
    # bake per batch of objects (one big bake can run out of memory)
    vl = sc.view_layers[0]
    batch = []
    done = 0

    def run(batch):
        for o in vl.objects:
            o.select_set(False)
        for o in batch:
            o.select_set(True)
        vl.objects.active = batch[0]
        with ctx(sc), bpy.context.temp_override(active_object=batch[0], selected_objects=batch,
                                                 selected_editable_objects=batch):
                bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, target="VERTEX_COLORS",
                                    margin=0, use_clear=True)
    n = 0
    for o in objs:
        batch.append(o)
        n += len(o.data.loops)
        if n > 400000:
            run(batch)
            done += len(batch)
            print("baked", done, "/", len(objs), flush=True)
            batch, n = [], 0
    if batch:
        run(batch)
    for o in objs:
        o.data.materials[0] = saved[o.name]
        o.visible_shadow = o.visible_diffuse = o.visible_glossy = True
    print("bake done", len(objs))


def apply_light(ref=None):
    """Bake (linear irradiance) -> Color.rgb through the tone curve; Color.a untouched."""
    objs = gfx_objects()
    lums = []
    for o in objs:
        me = o.data
        if "Bake" not in me.color_attributes:
            continue
        b = np.empty(len(me.loops) * 4, np.float32)
        me.color_attributes["Bake"].data.foreach_get("color", b)
        b = b.reshape(-1, 4)
        # reference = brightest few percent (sunlit ground / walls facing the sun)
        if not FOLIAGE_CARD.search(o.name) and not NO_DENSIFY.search(o.name) and o.get("type") != "lit_transparent":
            lums.append(b[:, :3] @ np.array([0.2126, 0.7152, 0.0722]))
    allv = np.concatenate(lums) if lums else np.array([1.0])
    if ref is None:
        ref = float(np.percentile(allv, 90))
    for o in objs:
        me = o.data
        if "Bake" not in me.color_attributes:
            continue
        b = np.empty(len(me.loops) * 4, np.float32)
        me.color_attributes["Bake"].data.foreach_get("color", b)
        b = b.reshape(-1, 4)[:, :3].copy()
        # Smooth Bake irradiance across shared vertices whose face normals match (< ~45 deg)
        v_loops = {}
        loop_nrm = [None] * len(me.loops)
        for poly in me.polygons:
            pn = poly.normal
            for li in poly.loop_indices:
                loop_nrm[li] = pn
                v_loops.setdefault(me.loops[li].vertex_index, []).append(li)
        for lis in v_loops.values():
            if len(lis) < 2:
                continue
            clusters = []
            for li in lis:
                ni = loop_nrm[li]
                for rep, grp in clusters:
                    if ni.dot(rep) > 0.7:
                        grp.append(li)
                        break
                else:
                    clusters.append((ni, [li]))
            for _, grp in clusters:
                if len(grp) > 1:
                    b[grp] = b[grp].mean(axis=0)
        lum = b @ np.array([0.2126, 0.7152, 0.0722])
        safe_lum = np.maximum(lum, 1e-6)
        chroma = np.where(lum[:, None] > 1e-4, b / safe_lum[:, None], 1.0)
        chroma = 1.0 + (chroma - 1.0) * SAT
        floor = 0.42 if FOLIAGE_CARD.search(o.name) else FLOOR
        lo = np.maximum(floor, TOP * np.clip(lum / ref, 0, 1.2) ** GAMMA)
        rgb = np.clip(chroma * lo[:, None], 0, 1)
        c = np.empty(len(me.loops) * 4, np.float32)
        col = me.color_attributes["Color"]
        if col.domain != "CORNER":
            raise RuntimeError(o.name + ": Color not per corner")
        col.data.foreach_get("color", c)
        c = c.reshape(-1, 4)
        c[:, :3] = rgb
        col.data.foreach_set("color", c.ravel())
        me.color_attributes.active_color = col
    print("apply_light ref %.4f, out mean %.3f" % (ref, float(np.mean(allv))))
    return ref


def drop_bake_attrs():
    for o in gfx_objects():
        a = o.data.color_attributes.get("Bake")
        if a is not None:
            o.data.color_attributes.remove(a)


# ---------------------------------------------------------------- sky cube
FACES = ["px", "nx", "py", "ny", "pz", "nz"]
AXES = {   # (center, u = image right, v = image down), game space Z up (as ShepFX build_sky.py)
    "px": ((1, 0, 0), (0, 1, 0), (0, 0, -1)),
    "nx": ((-1, 0, 0), (0, -1, 0), (0, 0, -1)),
    "py": ((0, 1, 0), (-1, 0, 0), (0, 0, -1)),
    "ny": ((0, -1, 0), (1, 0, 0), (0, 0, -1)),
    "pz": ((0, 0, 1), (0, 1, 0), (1, 0, 0)),
    "nz": ((0, 0, -1), (0, 1, 0), (-1, 0, 0)),
}


def render_sky(size=1024, samples=64):
    """render 6 faces of the world only (clouds + sun disc) -> build/art/sky_<face>.png"""
    os.makedirs(ART, exist_ok=True)
    sc = bpy.data.scenes.get("shp_skyrender") or bpy.data.scenes.new("shp_skyrender")
    for o in list(sc.collection.objects):
        sc.collection.objects.unlink(o)
    set_engine(sc, "CYCLES")
    sc.cycles.samples = samples
    sc.render.resolution_x = sc.render.resolution_y = size
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = 0.0
    setup_world(sc, clouds=True, sun_disc=True, strength=1.0)
    cam_d = bpy.data.cameras.get("shp_skycam") or bpy.data.cameras.new("shp_skycam")
    cam_d.angle = math.radians(90.0)
    cam_d.sensor_fit = "HORIZONTAL"
    cam = bpy.data.objects.get("shp_skycam") or bpy.data.objects.new("shp_skycam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.location = (0, 0, 0)
    for f in FACES:
        c, u, v = (Vector(a) for a in AXES[f])
        R = Matrix((u, -v, -c)).transposed()          # columns: right, up, back
        cam.matrix_world = R.to_4x4()
        sc.render.filepath = os.path.join(ART, "sky_%s.png" % f)
        set_scene(sc)
        bpy.ops.render.render(write_still=True, scene=sc.name)
        print("sky face", f, flush=True)
    set_scene(bpy.data.scenes[MAP])


def sky_cube(radius):
    """6 unlit quads (shp/sky_<face>) around the map, in shp_gfx_geometry as emissive_opaque"""
    sc = bpy.data.scenes[MAP]
    coll = sc.collection.children["shp_gfx"].children["shp_gfx_geometry"]
    for f in FACES:
        c, u, v = (Vector(a) for a in AXES[f])
        corners, uvs = [], []
        for tu, tv in ((0, 0), (1, 0), (1, 1), (0, 1)):
            corners.append((c + (2 * tu - 1) * u + (2 * tv - 1) * v) * radius + Vector((0, 0, 200)))
            uvs.append((tu, 1.0 - tv))            # Blender v up; glTF export flips back
        name = "gfx_shp_sky_" + f
        old = bpy.data.objects.get(name)
        if old:
            bpy.data.objects.remove(old)
        me = bpy.data.meshes.new(name)
        me.from_pydata(corners, [], [(0, 1, 2, 3)])
        # face the inside: normal should point to -c
        me.polygons[0].flip() if me.polygons[0].normal.dot(c) > 0 else None
        uvl = me.uv_layers.new(name="UVMap")
        for li, lp in enumerate(me.loops):
            uvl.data[li].uv = uvs[lp.vertex_index]
        ca = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
        for d in ca.data:
            d.color = (1, 1, 1, 1)
        me.update()
        key = "gfx:shp/sky_" + f
        m = bpy.data.materials.get(key) or bpy.data.materials.new(key)
        m["name"] = "shp/sky_" + f
        me.materials.append(m)
        o = bpy.data.objects.new(name, me)
        o["type"] = "emissive_opaque"
        coll.objects.link(o)
    print("sky cube radius", radius)


# ---------------------------------------------------------------- minimap / loadscreen (source scene)
def _src_render_setup(sc, eng="EEVEE"):
    set_engine(sc, eng)
    sc.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in
                                                          sc.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    setup_world(sc, clouds=True, sun_disc=True, strength=1.0)
    lt = bpy.data.lights.get("shp_src_sun") or bpy.data.lights.new("shp_src_sun", "SUN")
    lt.energy = 4.0
    lt.color = SUN_COLOR
    lt.angle = math.radians(0.6)
    o = bpy.data.objects.get("shp_src_sun") or bpy.data.objects.new("shp_src_sun", lt)
    if o.name not in sc.collection.objects:
        sc.collection.objects.link(o)
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = sun_dir().to_track_quat("Z", "Y")
    # GrayWolf materials ignore texture alpha: connect it for cut-out / decal classes
    mm = json.load(open(MAT_MAP, encoding="utf-8"))
    cut = {gw for gw, e in mm.items() if e.get("class") not in ("opaque", "skip")}
    for m in bpy.data.materials:
        if m.name.split(".")[0] in cut and m.use_nodes:
            tex = next((n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"), None)
            bs = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if tex and bs and not bs.inputs["Alpha"].is_linked:
                m.node_tree.links.new(tex.outputs["Alpha"], bs.inputs["Alpha"])
                try:
                    m.surface_render_method = "DITHERED"
                except Exception:
                    pass
    # hide GrayWolf's own sun + gametype entity models
    for ob in sc.objects:
        if ob.type == "LIGHT" and ob is not o:
            ob.hide_render = True
        if ob.name.startswith("ent_"):
            ob.hide_render = True


def minimap(corners, size=1024):
    """top-down ortho render of the source scene between the two corners (game units)"""
    sc = bpy.data.scenes[SRC_SCENE]
    _src_render_setup(sc)
    (x0, y0), (x1, y1) = corners
    cam_d = bpy.data.cameras.get("shp_mapcam") or bpy.data.cameras.new("shp_mapcam")
    cam_d.type = "ORTHO"
    cam_d.ortho_scale = max(x1 - x0, y1 - y0) / G
    cam_d.clip_end = 2000
    cam = bpy.data.objects.get("shp_mapcam") or bpy.data.objects.new("shp_mapcam", cam_d)
    if cam.name not in sc.collection.objects:
        sc.collection.objects.link(cam)
    cam.location = ((x0 + x1) / 2 / G, (y0 + y1) / 2 / G, 1500 / G)
    cam.rotation_euler = (0, 0, 0)                  # looks down -Z, image up = +Y (north)
    sc.camera = cam
    sc.render.resolution_x = sc.render.resolution_y = size
    sc.render.film_transparent = False
    sc.render.filepath = os.path.join(ART, "minimap_raw.png")
    set_scene(sc)
    bpy.ops.render.render(write_still=True, scene=sc.name)
    set_scene(bpy.data.scenes[MAP])


def loadscreen(eye, target, w=1920, h=1080, lens=24):
    sc = bpy.data.scenes[SRC_SCENE]
    _src_render_setup(sc)
    cam_d = bpy.data.cameras.get("shp_loadcam") or bpy.data.cameras.new("shp_loadcam")
    cam_d.type = "PERSP"
    cam_d.lens = lens
    cam_d.clip_end = 3000
    cam = bpy.data.objects.get("shp_loadcam") or bpy.data.objects.new("shp_loadcam", cam_d)
    if cam.name not in sc.collection.objects:
        sc.collection.objects.link(cam)
    e = Vector(eye) / G
    t = Vector(target) / G
    cam.location = e
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = (e - t).to_track_quat("Z", "Y")
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.filepath = os.path.join(ART, "loadscreen_raw.png")
    set_scene(sc)
    bpy.ops.render.render(write_still=True, scene=sc.name)
    set_scene(bpy.data.scenes[MAP])


# ---------------------------------------------------------------- game-look preview
def preview_baked(eye, target, w=1280, h=720, lens=24, name="preview_baked.png"):
    """EEVEE render of the built map: emission = albedo x vertex colour (what the BO2 world
    shader does with no lightmap), sky world with clouds behind. Blender-only preview."""
    sc = bpy.data.scenes[MAP]
    set_engine(sc, "EEVEE")
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    setup_world(sc, clouds=True, sun_disc=True)
    t2g = _t6_to_gw()
    saved = {}
    for o in gfx_objects():
        m0 = o.data.materials[0]
        t6 = m0["name"] if m0 else ""
        saved[o.name] = m0
        key = "prev:" + t6
        m = bpy.data.materials.get(key)
        if m is None:
            m = bpy.data.materials.new(key)
            m.use_nodes = True
            nt = m.node_tree
            nt.nodes.clear()
            out = nt.nodes.new("ShaderNodeOutputMaterial")
            em = nt.nodes.new("ShaderNodeEmission")
            attr = nt.nodes.new("ShaderNodeAttribute")
            attr.attribute_name = "Color"
            mul = nt.nodes.new("ShaderNodeMixRGB")
            mul.blend_type = "MULTIPLY"
            mul.inputs["Fac"].default_value = 1.0
            info = t2g.get(t6)
            img = None
            if info:
                sm = bpy.data.materials.get(info[0])
                if sm and sm.use_nodes:
                    img = next((n.image for n in sm.node_tree.nodes if n.type == "TEX_IMAGE" and n.image), None)
            if t6.startswith("shp/sky_"):
                img = bpy.data.images.load(os.path.join(ART, "sky_%s.png" % t6.split("_")[-1]), check_existing=True)
            if img is not None:
                tex = nt.nodes.new("ShaderNodeTexImage")
                tex.image = img
                nt.links.new(tex.outputs["Color"], mul.inputs[1])
                alpha = tex.outputs["Alpha"]
            else:
                mul.inputs[1].default_value = (0.5, 0.5, 0.5, 1)
                alpha = None
            nt.links.new(attr.outputs["Color"], mul.inputs[2])
            nt.links.new(mul.outputs[0], em.inputs["Color"])
            if alpha is not None and info and info[1] != "opaque":
                tr = nt.nodes.new("ShaderNodeBsdfTransparent")
                mx = nt.nodes.new("ShaderNodeMixShader")
                fac = alpha
                if info[1].startswith("decal"):
                    va = nt.nodes.new("ShaderNodeMath")
                    va.operation = "MULTIPLY"
                    nt.links.new(alpha, va.inputs[0])
                    nt.links.new(attr.outputs["Alpha"], va.inputs[1])
                    fac = va.outputs[0]
                nt.links.new(fac, mx.inputs[0])
                nt.links.new(tr.outputs[0], mx.inputs[1])
                nt.links.new(em.outputs[0], mx.inputs[2])
                nt.links.new(mx.outputs[0], out.inputs["Surface"])
                try:
                    m.surface_render_method = "DITHERED"
                except Exception:
                    pass
            else:
                nt.links.new(em.outputs[0], out.inputs["Surface"])
        o.data.materials[0] = m
    for c in sc.collection.children["shp_col"].children_recursive:
        c.hide_render = True
    sc.collection.children["shp_col"].hide_render = True
    cam_d = bpy.data.cameras.get("shp_prevcam") or bpy.data.cameras.new("shp_prevcam")
    cam_d.lens = lens
    cam_d.clip_start = 4
    cam_d.clip_end = 40000
    cam = bpy.data.objects.get("shp_prevcam") or bpy.data.objects.new("shp_prevcam", cam_d)
    if cam.name not in sc.collection.objects:
        sc.collection.objects.link(cam)
    e, t = Vector(eye), Vector(target)
    cam.location = e
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = (e - t).to_track_quat("Z", "Y")
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = 100
    sc.render.filepath = os.path.join(ART, name)
    bpy.ops.render.render(write_still=True, scene=sc.name)
    for o in gfx_objects():
        if o.name in saved:
            o.data.materials[0] = saved[o.name]
    sc.collection.objects.unlink(cam)
