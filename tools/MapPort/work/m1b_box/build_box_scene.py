# MapPort milestone 1b: build the mp_mapport_box scene in Blender and export
# map_gfx.glb / map_col.glb for the LJW-Dev OAT BSP 2.0 Linker.
# Units: 1 Blender unit = 1 game unit (inch). Z up in Blender (glTF exporter makes it Y up).
# Run inside Blender:  exec(open(r"<this file>").read())   then  export_glb()
import bpy, bmesh, math, os
from mathutils import Vector

MAP = "mp_mapport_box"
_HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in dir() else (
    os.path.dirname(os.path.abspath(bpy.data.filepath)) if bpy.data.filepath else os.getcwd())
OUT_BSP = os.path.join(_HERE, "zone_raw", MAP, "bsp")
BLEND = os.path.join(_HERE, MAP + ".blend")

# game materials borrowed from mp_studio.ff (checked with Unlinker --list)
MAT_FLOOR = "wpc/concrete_floor_garage01"
MAT_WALL = "wpc/concrete_cinder_block_wall_clean"
MAT_WOOD = "wpc/jun_art_wood_roughplank"
MAT_METAL = "wpc/metal_corrugated_clean_01"
SURF = {MAT_FLOOR: "concrete", MAT_WALL: "brick", MAT_WOOD: "wood", MAT_METAL: "metal"}
PREVIEW_COL = {MAT_FLOOR: (0.35, 0.35, 0.33, 1), MAT_WALL: (0.75, 0.73, 0.68, 1),
               MAT_WOOD: (0.55, 0.38, 0.2, 1), MAT_METAL: (0.45, 0.5, 0.55, 1)}

HALF = 512          # interior half size -> 1024 x 1024 room
WALL_T = 32
WALL_H = 256
FLOOR_T = 16

# cover pieces: (name, center xy, size xyz, material, mantle); bottom sits on z=0
# mantle: "on" = climb on top, "over" = vault over (thin walls), None = no mantle
COVER = [
    ("pillar_center", (0, 0), (128, 128, 256), MAT_WALL, None),
    ("lowwall_n", (0, 320), (192, 24, 48), MAT_WALL, "over"),
    ("lowwall_s", (0, -320), (192, 24, 48), MAT_WALL, "over"),
    ("crate_nw", (-288, 160), (64, 64, 48), MAT_WOOD, "on"),
    ("crate_se", (288, -160), (64, 64, 48), MAT_WOOD, "on"),
    ("crate_tall_sw", (-288, -160), (64, 64, 112), MAT_WOOD, None),
    ("crate_tall_ne", (288, 160), (64, 64, 112), MAT_WOOD, None),
    ("container_w", (-160, 0), (24, 192, 72), MAT_METAL, "over"),
    ("container_e", (160, 0), (24, 192, 72), MAT_METAL, "over"),
]
MANTLE_PAD = 2

# what the Linker expands the builtin "spawnpoint" values into (read from its mapents output)
SPAWN_CLASSES = {
    "attacker": ["mp_ctf_spawn_axis", "mp_ctf_spawn_axis_start", "mp_dem_spawn_attacker",
                 "mp_dem_spawn_attackerOT_start", "mp_dem_spawn_attacker_start", "mp_dom_spawn_axis_start",
                 "mp_res_spawn_axis", "mp_res_spawn_axis_start", "mp_sd_spawn_attacker",
                 "mp_tdm_spawn_axis_start", "mp_tdm_spawn_team4_start", "mp_tdm_spawn_team5_start",
                 "mp_tdm_spawn_team6_start"],
    "defender": ["mp_ctf_spawn_allies", "mp_ctf_spawn_allies_start", "mp_dem_spawn_defender",
                 "mp_dem_spawn_defenderOT_start", "mp_dem_spawn_defender_start", "mp_dom_spawn_allies_start",
                 "mp_res_spawn_allies", "mp_res_spawn_allies_start", "mp_sd_spawn_defender",
                 "mp_tdm_spawn_allies_start", "mp_tdm_spawn_team1_start", "mp_tdm_spawn_team2_start",
                 "mp_tdm_spawn_team3_start"],
    "all": ["mp_dm_spawn", "mp_dom_spawn", "mp_multi_team_spawn", "mp_tdm_spawn"],
}      # mantle brush = cover box grown by this much on every side

# stock mantle clip materials (copied from the mp_studio clipmap dump)
MANTLE_MAT = {
    "on": ("mantle_on", "noimpact, nomarks, nodraw, nonsolid, nocastshadow, mantleon"),
    "over": ("mantle_over", "noimpact, nomarks, nodraw, nonsolid, nocastshadow, mantleover"),
}


def get_mantle_mat(kind):
    name, sflags = MANTLE_MAT[kind]
    m = bpy.data.materials.get("col:" + name)
    if m is None:
        m = bpy.data.materials.new("col:" + name)
        m.diffuse_color = (0.2, 0.9, 0.3, 0.3)
        m["name"] = name
        m["surfaceflags"] = sflags
        m["contentflags"] = "interactible, detail"
    return m


def get_mat(name, collision=False):
    key = ("col:" if collision else "gfx:") + name
    m = bpy.data.materials.get(key)
    if m is None:
        m = bpy.data.materials.new(key)
        m.use_nodes = True
        bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs[0].default_value = PREVIEW_COL[name]
        m.diffuse_color = PREVIEW_COL[name]
        m["name"] = name                      # game material name (BSP linker reads extras.name)
        if collision:
            m["surfaceflags"] = SURF[name]
            m["contentflags"] = "solid"
    return m


def box_mesh(name, center, size, mat):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((center[0] + v.co.x * size[0], center[1] + v.co.y * size[1], center[2] + v.co.z * size[2]))
    uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            c = l.vert.co
            if ax == 2:
                u, w = c.x, c.y
            elif ax == 0:
                u, w = c.y, c.z
            else:
                u, w = c.x, c.z
            l[uv].uv = (u / 128.0, w / 128.0)   # 1 texture tile per 128 units
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    return me


def make_coll(name, parent):
    old = bpy.data.collections.get(name)
    if old is not None:     # rebuild: drop the previous collection and its objects so names stay exact
        for o in list(old.all_objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(old)
    c = bpy.data.collections.new(name)
    parent.children.link(c)
    return c


def obj(name, data, coll, props=None, loc=(0, 0, 0), rot_z=0.0):
    o = bpy.data.objects.new(name, data)
    o.location = loc
    o.rotation_euler = (0, 0, math.radians(rot_z))
    for k, v in (props or {}).items():
        o[k] = v
    coll.objects.link(o)
    if data is None:
        o.empty_display_type = "ARROWS" if "spawn" in str((props or {}).get("classname", "")) else "PLAIN_AXES"
        o.empty_display_size = 16
    return o


def shell_boxes():
    """floor + 4 walls: (name, center xyz, size xyz, mat)"""
    o = HALF + WALL_T
    out = [("floor", (0, 0, -FLOOR_T / 2), (2 * o, 2 * o, FLOOR_T), MAT_FLOOR)]
    zc = WALL_H / 2
    out += [
        ("wall_n", (0, HALF + WALL_T / 2, zc), (2 * o, WALL_T, WALL_H), MAT_WALL),
        ("wall_s", (0, -HALF - WALL_T / 2, zc), (2 * o, WALL_T, WALL_H), MAT_WALL),
        ("wall_e", (HALF + WALL_T / 2, 0, zc), (WALL_T, 2 * HALF, WALL_H), MAT_WALL),
        ("wall_w", (-HALF - WALL_T / 2, 0, zc), (WALL_T, 2 * HALF, WALL_H), MAT_WALL),
    ]
    for n, xy, s, m, _ in COVER:
        out.append((n, (xy[0], xy[1], s[2] / 2), s, m))
    return out


def inside_cover(x, y, margin):
    for _, (cx, cy), s, _, _ in COVER:
        if abs(x - cx) < s[0] / 2 + margin and abs(y - cy) < s[1] / 2 + margin:
            return True
    return False


def build():
    sc = bpy.data.scenes.get(MAP) or bpy.data.scenes.new(MAP)
    bpy.context.window.scene = sc
    for c in list(sc.collection.children):
        sc.collection.children.unlink(c)
    root = sc.collection
    gfx = make_coll("gfx", root)
    col = make_coll("col", root)
    g_geo = make_coll("gfx_geometry", gfx)
    g_light = make_coll("gfx_lights", gfx)
    c_world = make_coll("col_world", col)
    c_ents = make_coll("col_entities", col)
    c_spawn = make_coll("col_spawns", col)
    c_path = make_coll("col_pathnodes", col)

    # graphics: every box is a lit_opaque surface
    # collision: floor + walls as terrain (triangles), cover as brush (one node each)
    for n, c, s, m in shell_boxes():
        obj("gfx_" + n, box_mesh("gfx_" + n, c, s, get_mat(m)), g_geo, {"type": "lit_opaque"})
        is_shell = n == "floor" or n.startswith("wall_")
        obj("col_" + n, box_mesh("col_" + n, c, s, get_mat(m, True)), c_world,
            {"model": "terrain" if is_shell else "brush"})

    # mantle helper brushes: nodraw / nonsolid / interactible, one node each
    for n, (cx, cy), sz, _, kind in COVER:
        if not kind:
            continue
        p = MANTLE_PAD
        bs = (sz[0] + 2 * p, sz[1] + 2 * p, sz[2] + p)
        o = obj("mantle_" + n, box_mesh("mantle_" + n, (cx, cy, bs[2] / 2), bs, get_mantle_mat(kind)),
                c_world, {"model": "brush"})
        o.display_type = "WIRE"

    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy = 5.0      # exports as ~3415 lux like mp_test
    so = obj("Sun", sun, g_light, {"sunlight": True}, loc=(0, 0, 600))
    so.rotation_euler = (math.radians(40), math.radians(15), math.radians(35))

    obj("worldspawn", None, c_ents, {"classname": "worldspawn", "skyboxmodel": "skybox_mp_studio", "gravity": "800"}, loc=(0, 0, -64))
    obj("intermission", None, c_ents, {"classname": "mp_global_intermission"}, loc=(-440, -440, 200), rot_z=45)
    obj("player_start", None, c_ents, {"classname": "info_player_start"}, loc=(0, -448, 1), rot_z=90)

    # spawns: attackers west facing +x, defenders east facing -x, "all" (FFA) spread around.
    # The builtin "spawnpoint" key makes the Linker write angles "270 0 0" (looking straight up)
    # for every spawn, so we write the expanded spawn classes ourselves (classname entities keep yaw).
    def spawn(tag, kind, x, y, yaw):
        for cls in SPAWN_CLASSES[kind]:
            obj("spawn_%s_%s" % (tag, cls), None, c_spawn, {"classname": cls}, loc=(x, y, 1), rot_z=yaw)
    for i, y in enumerate((-384, -192, 0, 192, 384)):
        spawn("att%d" % i, "attacker", -448, y, 0)
        spawn("def%d" % i, "defender", 448, y, 180)
    ffa = [(-400, 440), (0, 440), (400, 440), (-400, -440), (0, -440), (400, -440),
           (-160, 240), (160, -240), (-400, 0), (400, 0), (288, 320), (-288, -320)]
    for i, (x, y) in enumerate(ffa):
        assert not inside_cover(x, y, 24), (x, y)
        yaw = math.degrees(math.atan2(-y, -x))
        spawn("all%d" % i, "all", x, y, yaw)

    # pathnode grid, 96 units apart, skip points within 24 units of cover
    n = 0
    step = 96
    vals = [-432 + step * i for i in range(10)]
    for x in vals:
        for y in vals:
            if inside_cover(x, y, 24):
                continue
            obj("pathnode_%03d" % n, None, c_path, {"classname": "node_pathnode"}, loc=(x, y, 16))
            n += 1
    print("pathnodes", n)
    col.hide_viewport = False
    return sc


def export_glb():
    import os
    os.makedirs(OUT_BSP, exist_ok=True)
    sc = bpy.data.scenes[MAP]
    bpy.context.window.scene = sc
    vl = bpy.context.view_layer
    common = dict(export_format="GLB", export_extras=True, export_lights=True,
                  export_hierarchy_full_collections=True, export_yup=True,
                  use_active_scene=True, use_active_collection=True,
                  use_active_collection_with_nested=True, export_apply=True)
    for cname, fn in (("gfx", "map_gfx.glb"), ("col", "map_col.glb")):
        vl.active_layer_collection = vl.layer_collection.children[cname]
        bpy.ops.export_scene.gltf(filepath=os.path.join(OUT_BSP, fn), **common)
        print("exported", fn)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND, copy=True)
    print("saved copy", BLEND)
