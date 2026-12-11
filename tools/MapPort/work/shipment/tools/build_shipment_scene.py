# MapPort milestone 2 (Shipment v0.1): turn the GrayWolf export of MW3 mp_shipment into
# map_gfx.glb / map_col.glb for the LJW-Dev OAT BSP 2.0 Linker.
# Units: 1 Blender unit = 1 game inch, Z up (GrayWolf glb is metres -> scale 1/0.0254).
# Run inside Blender:
#   exec(open(r"<this file>", encoding="utf-8").read()); build(); export_glb()
# Needs work/shipment/build/material_map.json (tools/build_textures.py).
import bpy, bmesh, json, math, os, re
from collections import defaultdict
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

MAP = "mp_shipment"
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) if "__file__" in dir() else (
    os.path.dirname(os.path.dirname(os.path.abspath(bpy.data.filepath))) if bpy.data.filepath else os.getcwd())
SRC_GLB = os.path.join(W, r"gw\mw3\maps\mp_shipment.glb")
SRC_ENTS = os.path.join(W, r"gw\mw3\maps\mp_shipment.map_ents")
MAT_MAP = os.path.join(W, r"build\material_map.json")
OUT_BSP = os.path.join(W, "geo")
BLEND = os.path.join(W, "geo", "mp_shipment.blend")
SRC_SCENE = "mw3_shipment_src"
TO_GAME = Matrix.Scale(1 / 0.0254, 4)
MAX_VERTS = 60000          # per glb node (Linker limit 65535)
TERRAIN_TRI_LIMIT = 65535

# static models that get no collision (foliage, far background, tiny clutter, overhead props)
NOCOL_MODEL = re.compile(r"foliage|grass|tree|treefacade|crane|water_tower|apartment|transmitting|"
                         r"lightfluo|cellphone|laptop|wire|rebar|trashbag|flag", re.I)
MIN_COL_SIZE = 12.0        # inches; smaller models get no collision
MIN_THICK = 4.0            # inches; flat models (container single faces) get this thickness
MANTLE_H = (16.0, 80.0)    # box heights that get a mantle_on helper
MANTLE_PAD = 2.0

# world-mesh materials kept out of terrain collision (besides decal classes)
NOCOL_WORLD = re.compile(r"^me_wire|sky|ocean|com_black", re.I)

SURF_OK = {"metal", "wood", "concrete", "brick", "asphalt", "dirt", "grass", "plastic", "glass", "cloth"}

MANTLE_MAT = {
    "on": ("mantle_on", "noimpact, nomarks, nodraw, nonsolid, nocastshadow, mantleon"),
    "over": ("mantle_over", "noimpact, nomarks, nodraw, nonsolid, nocastshadow, mantleover"),
}

# MW3 spawn class -> T6 spawn classes (sab has no T6 equivalent)
SPAWN_MAP = {
    "mp_dm_spawn": ["mp_dm_spawn", "mp_multi_team_spawn"],
    "mp_tdm_spawn": ["mp_tdm_spawn"],
    "mp_tdm_spawn_allies_start": ["mp_tdm_spawn_allies_start", "mp_tdm_spawn_team1_start",
                                  "mp_tdm_spawn_team3_start", "mp_tdm_spawn_team5_start"],
    "mp_tdm_spawn_axis_start": ["mp_tdm_spawn_axis_start", "mp_tdm_spawn_team2_start",
                                "mp_tdm_spawn_team4_start", "mp_tdm_spawn_team6_start"],
    "mp_dom_spawn": ["mp_dom_spawn"],
    "mp_dom_spawn_allies_start": ["mp_dom_spawn_allies_start"],
    "mp_dom_spawn_axis_start": ["mp_dom_spawn_axis_start"],
    "mp_ctf_spawn_allies": ["mp_ctf_spawn_allies", "mp_res_spawn_allies"],
    "mp_ctf_spawn_axis": ["mp_ctf_spawn_axis", "mp_res_spawn_axis"],
    "mp_ctf_spawn_allies_start": ["mp_ctf_spawn_allies_start", "mp_res_spawn_allies_start"],
    "mp_ctf_spawn_axis_start": ["mp_ctf_spawn_axis_start", "mp_res_spawn_axis_start"],
    "mp_sd_spawn_attacker": ["mp_sd_spawn_attacker", "mp_dem_spawn_attacker", "mp_dem_spawn_attacker_start",
                             "mp_dem_spawn_attackerOT_start"],
    "mp_sd_spawn_defender": ["mp_sd_spawn_defender", "mp_dem_spawn_defender", "mp_dem_spawn_defender_start",
                             "mp_dem_spawn_defenderOT_start"],
}

PATH_STEP = 48.0
PATH_CLEAR = 15.0          # horizontal clearance around a node
PATH_MAX_STEP_Z = 18.0


# ---------------------------------------------------------------- helpers
def set_scene(sc):
    """switch the UI scene when there is a window (blender -b has none; use ctx() there)"""
    if bpy.context.window is not None:
        bpy.context.window.scene = sc


def ctx(sc):
    """context override for operators, works with and without a window"""
    return bpy.context.temp_override(scene=sc, view_layer=sc.view_layers[0])


def make_coll(name, parent):
    old = bpy.data.collections.get(name)
    if old is not None:
        for o in list(old.all_objects):
            bpy.data.objects.remove(o, do_unlink=True)
        for ch in list(old.children_recursive):
            bpy.data.collections.remove(ch)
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


def gfx_mat(t6):
    key = "gfx:" + t6
    m = bpy.data.materials.get(key)
    if m is None:
        m = bpy.data.materials.new(key)
        m["name"] = t6
    return m


def col_mat(t6, surface):
    key = "col:" + t6
    m = bpy.data.materials.get(key)
    if m is None:
        m = bpy.data.materials.new(key)
        m.diffuse_color = (0.9, 0.4, 0.1, 0.5)
        m["name"] = t6
        m["surfaceflags"] = surface if surface in SURF_OK else "concrete"
        m["contentflags"] = "solid"
    return m


def mantle_mat(kind):
    name, sflags = MANTLE_MAT[kind]
    m = bpy.data.materials.get("col:" + name)
    if m is None:
        m = bpy.data.materials.new("col:" + name)
        m.diffuse_color = (0.2, 0.9, 0.3, 0.3)
        m["name"] = name
        m["surfaceflags"] = sflags
        m["contentflags"] = "interactible, detail"
    return m


def src_scene():
    sc = bpy.data.scenes.get(SRC_SCENE)
    if sc is None or not any(o.name.startswith("world/") for o in sc.objects):
        sc = sc or bpy.data.scenes.new(SRC_SCENE)
        set_scene(sc)
        for o in list(sc.objects):
            bpy.data.objects.remove(o)
        bpy.ops.import_scene.gltf(filepath=SRC_GLB)
    sc.view_layers[0].update()
    return sc


def src_meshes(sc):
    """(kind, object) for every source mesh we use: world/* and smodel_* (ent_* = gametype props, skipped)"""
    out = []
    for o in sc.objects:
        if o.type != "MESH":
            continue
        if o.name.startswith("world/"):
            out.append(("world", o))
        elif o.name.startswith("smodel_"):
            out.append(("smodel", o))
    return out


def base_name(n):
    return n.split(".")[0]


class MeshAcc:
    """accumulates triangles (with uv and vertex colour) for one material, split into chunks <= MAX_VERTS"""
    def __init__(self):
        self.chunks = [[[], [], [], []]]     # verts, faces, uvs (per loop), cols (per loop)

    def add_poly(self, cos, uvs, cols):
        ch = self.chunks[-1]
        if len(ch[0]) + len(cos) > MAX_VERTS:
            ch = [[], [], [], []]
            self.chunks.append(ch)
        b = len(ch[0])
        ch[0].extend(cos)
        ch[1].append(list(range(b, b + len(cos))))
        ch[2].extend(uvs)
        ch[3].extend(cols)

    def meshes(self, name, with_color=True):
        res = []
        for i, (vs, fs, uvs, cols) in enumerate(self.chunks):
            if not fs:
                continue
            me = bpy.data.meshes.new("%s_%d" % (name, i))
            me.from_pydata(vs, [], fs)
            uvl = me.uv_layers.new(name="UVMap")
            for li, uv in enumerate(uvs):
                uvl.data[li].uv = uv
            if with_color:      # Linker accepts float COLOR_0 only (not ubyte)
                ca = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
                for li, c in enumerate(cols):
                    ca.data[li].color = c
            me.validate(clean_customdata=False)
            res.append(me)
        return res


def gather(objs, mm, want, skip=None):
    """objs: list of (kind, obj). want(kind, gw_mat_name, entry) -> key or None.
    skip(kind, gw_mat_name, centroid) -> True drops the polygon. Returns {key: MeshAcc}"""
    accs = defaultdict(MeshAcc)
    for kind, o in objs:
        me = o.data
        M = TO_GAME @ o.matrix_world
        uvl = me.uv_layers.active.data if me.uv_layers.active else None
        cal = me.color_attributes.get("Color")
        cdom = cal.domain if cal else None
        mats = [base_name(m.name) if m else "" for m in me.materials]
        wv = [M @ v.co for v in me.vertices]
        flip = M.determinant() < 0
        for p in me.polygons:
            gwm = mats[p.material_index] if p.material_index < len(mats) else ""
            key = want(kind, gwm, mm.get(gwm))
            if key is None:
                continue
            idx = list(p.loop_indices)
            if flip:
                idx.reverse()
            cos = [wv[me.loops[li].vertex_index] for li in idx]
            if skip is not None and skip(kind, gwm, sum(cos, Vector()) / len(cos)):
                continue
            uvs = [tuple(uvl[li].uv) if uvl else (0.0, 0.0) for li in idx]
            if cal is None:
                cols = [(1, 1, 1, 1)] * len(idx)
            elif cdom == "CORNER":
                cols = [tuple(cal.data[li].color) for li in idx]
            else:
                cols = [tuple(cal.data[me.loops[li].vertex_index].color) for li in idx]
            accs[key].add_poly(cos, uvs, cols)
    return accs


def obb_corners(o):
    """8 world (game) corners of the object's local bbox, thin axes grown to MIN_THICK"""
    M = TO_GAME @ o.matrix_world
    bb = [Vector(c) for c in o.bound_box]
    lo = Vector((min(c[i] for c in bb) for i in range(3)))
    hi = Vector((max(c[i] for c in bb) for i in range(3)))
    sc = M.to_scale()
    for i in range(3):
        need = MIN_THICK / max(abs(sc[i]), 1e-9)
        if hi[i] - lo[i] < need:
            mid = (hi[i] + lo[i]) / 2
            lo[i], hi[i] = mid - need / 2, mid + need / 2
    return [M @ Vector((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]


def box_from_corners(name, cs, mat, grow=0.0):
    if grow:
        c = sum(cs, Vector()) / 8
        cs = [p + (p - c).normalized() * grow * math.sqrt(3) for p in cs]
    me = bpy.data.meshes.new(name)
    # corner order: index = xi*4 + yi*2 + zi
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me.from_pydata(cs, [], faces)
    me.validate()
    # make normals point outward
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    return me


# ---------------------------------------------------------------- rotated brushes
# LJW BSP Linker 2.0 writes every hull face of a brush as a side with dist = fabs(n.p): faces whose
# plane offset is negative are mirrored through the origin. Traces still clip to the brush AABB, so a
# rotated box collides like its whole AABB (v0.3: invisible wall at the tilted red container), and
# point-contents tests see huge phantom volumes. Axis-aligned boxes are exact; rotated ones are
# rasterised into axis-aligned strips.
STAIR_STEP = 12.0
STAIR_MIN_EXCESS = 600.0       # AABB area - footprint area (sq units) below which one box is fine


def _hull2d(pts):
    pts = sorted(set((round(p[0], 3), round(p[1], 3)) for p in pts))
    if len(pts) < 3:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def _poly_area(h):
    return abs(sum(h[i][0] * h[i - 1][1] - h[i - 1][0] * h[i][1] for i in range(len(h)))) / 2


def _x_range_in_band(h, y0, y1):
    xs = [p[0] for p in h if y0 <= p[1] <= y1]
    for i in range(len(h)):
        a, b = h[i - 1], h[i]
        for yy in (y0, y1):
            if (a[1] - yy) * (b[1] - yy) < 0:
                t = (yy - a[1]) / (b[1] - a[1])
                xs.append(a[0] + t * (b[0] - a[0]))
    return (min(xs), max(xs)) if xs else None


def emit_brush(name, cs, mat, coll):
    """one brush if (nearly) axis-aligned, else axis-aligned strips; returns the piece count"""
    h = _hull2d([(c.x, c.y) for c in cs])
    xs = [c.x for c in cs]
    ys = [c.y for c in cs]
    zs = [c.z for c in cs]
    excess = (max(xs) - min(xs)) * (max(ys) - min(ys)) - (_poly_area(h) if len(h) >= 3 else 0)
    if excess < STAIR_MIN_EXCESS:
        obj(name, box_from_corners(name, cs, mat), coll, {"model": "brush"})
        return 1
    z0, z1 = min(zs), max(zs)
    # slice along the longer AABB axis (tighter for long thin walls at a small angle)
    sw = (max(xs) - min(xs)) > (max(ys) - min(ys))
    hh = [(p[1], p[0]) for p in h] if sw else h
    a_lo, a_hi = (min(xs), max(xs)) if sw else (min(ys), max(ys))
    n = 0
    y = a_lo
    while y < a_hi - 0.5:
        y1 = min(y + STAIR_STEP, a_hi)
        r = _x_range_in_band(hh, y, y1)
        if r and r[1] - r[0] > 0.5:
            if sw:
                pc = [Vector((xx, yy, zz)) for xx in (y, y1) for yy in r for zz in (z0, z1)]
            else:
                pc = [Vector((xx, yy, zz)) for xx in r for yy in (y, y1) for zz in (z0, z1)]
            pn = "%s_s%02d" % (name, n)
            obj(pn, box_from_corners(pn, pc, mat), coll, {"model": "brush"})
            n += 1
        y = y1
    return n


# ---------------------------------------------------------------- walk-in containers
# v0.1 test: all walk-in containers were blocked at the door although the terrain triangles leave
# the door open (Linker collision artifact, cause unknown). v0.2: inside each walk-in container
# footprint the container triangles get no terrain collision; 5 slab brushes replace them.
CONT_RE = re.compile(r"me_cargocontainer|decal_cargocontainer", re.I)
CONT_PAD = 8.0             # footprint margin (inches); neighbours start ~17 outside the shell


def _quads(o):
    """pair the triangles of a mesh into quads (lists of 4 game-space points)"""
    mw = TO_GAME @ o.matrix_world
    me = o.data
    tris = [[mw @ me.vertices[i].co for i in p.vertices] for p in me.polygons]
    used, out = set(), []
    for i, a in enumerate(tris):
        if i in used:
            continue
        for j in range(i + 1, len(tris)):
            if j in used:
                continue
            b = tris[j]
            if sum(1 for p in a for q in b if (p - q).length < 0.5) >= 2:
                out.append(a + [q for q in b if all((q - p).length >= 0.5 for p in a)])
                used |= {i, j}
                break
    return out


def find_containers(sc):
    """walk-in containers from the interior-wall quads: pairs of parallel walls 94 apart"""
    walls = _quads(sc.objects["world/me_cargocontainer_interiorwall"])
    dm = TO_GAME @ sc.objects["world/me_cargocontainer_interiordoor"].matrix_world
    dme = sc.objects["world/me_cargocontainer_interiordoor"].data
    door_pts = [dm @ v.co for v in dme.vertices]
    cont_vs = []
    for o in sc.objects:
        if o.type == "MESH" and o.name.startswith("world/") and CONT_RE.search(o.name):
            M = TO_GAME @ o.matrix_world
            cont_vs.append((o.name, [M @ v.co for v in o.data.vertices]))
    out, used = [], set()
    for i, a in enumerate(walls):
        ca = sum(a, Vector()) / 4
        for j, b in enumerate(walls):
            if j <= i or i in used or j in used:
                continue
            cb = sum(b, Vector()) / 4
            if not 60 < (ca - cb).length < 130:
                continue
            used |= {i, j}
            c = (ca + cb) / 2
            nvec = cb - ca
            nvec.z = 0
            hw = nvec.length / 2
            nvec.normalize()
            hs = sorted(a, key=lambda p: p.z)[:2]
            u = hs[1] - hs[0]
            u.z = 0
            hl = u.length / 2
            u.normalize()
            z0 = min(p.z for p in a)
            z1 = max(p.z for p in a)
            c.z = 0

            def loc(p):
                d = p - c
                return d.dot(u), d.dot(nvec), p.z
            # closed end = side of the interior door (None if open at both ends, e.g. angled red tunnels)
            du = [loc(p)[0] for p in door_pts if abs(loc(p)[0]) < hl + 20 and abs(loc(p)[1]) < hw + 20]
            closed = (1.0 if sum(du) > 0 else -1.0) if du else None
            # shell measured in MW3 Shipment: walls 1 inch thick (47 -> 48), roof 292 -> 298, floor
            # 201 on ground ~192. Slabs are 3 thick; walls just outside the interior faces.
            zbot = min(p.z for nm, vs in cont_vs for p in vs
                       if abs(loc(p)[0]) < hl and abs(loc(p)[1]) < hw) if cont_vs else z0 - 9
            out.append(dict(c=c, u=u, n=nvec, hl=hl, hw=hw, z0=z0, z1=z1, closed=closed,
                            ow=hw + 3, ol=hl + 4, ztop=z1 + 6, zbot=min(zbot, z0 - 4)))
    return out


def in_container(p, conts, pad=CONT_PAD):
    for k in conts:
        d = p - k["c"]
        if (abs(d.dot(k["u"])) < k["ol"] + pad and abs(d.dot(k["n"])) < k["ow"] + pad
                and k["zbot"] - 4 < p.z < k["ztop"] + pad):
            return True
    return False


def container_brushes(k):
    """5 slabs in the container frame: two side walls, floor, roof, closed end"""
    c, u, n = k["c"], k["u"], k["n"]
    hl, hw, ow, ol = k["hl"], k["hw"], k["ow"], k["ol"]
    z0, z1, zt, zb = k["z0"], k["z1"], k["ztop"], k["zbot"]
    t = max(ow - hw, 3.0)
    slabs = {
        "wall_a": ((-ol, ol), (hw, hw + t), (zb, zt)),
        "wall_b": ((-ol, ol), (-hw - t, -hw), (zb, zt)),
        "floor": ((-ol, ol), (-hw - t, hw + t), (zb - 4, z0)),
        "roof": ((-ol, ol), (-hw - t, hw + t), (z1, zt)),
    }
    e = k["closed"]
    if e is not None:
        slabs["end"] = ((min(e * hl, e * ol), max(e * hl, e * ol)) if ol - hl > 2 else
                        (min(e * hl, e * (hl + 4)), max(e * hl, e * (hl + 4))), (-hw - t, hw + t), (zb, zt))
    res = {}
    for nm, (ur, nr, zr) in slabs.items():
        res[nm] = [c + u * a + n * b + Vector((0, 0, zz)) for a in ur for b in nr for zz in zr]
    return res


def parse_ents(path):
    ents = []
    for blk in re.findall(r"\{(.*?)\}", open(path, encoding="latin-1").read(), re.S):
        ents.append(dict(re.findall(r'"([^"]*)"\s+"([^"]*)"', blk)))
    return ents


def vec3(s):
    return Vector(tuple(float(x) for x in s.split()))


# ---------------------------------------------------------------- build
def build(do_gfx=True):
    mm = json.load(open(MAT_MAP, encoding="utf-8"))
    src = src_scene()
    objs = src_meshes(src)

    sc = bpy.data.scenes.get(MAP) or bpy.data.scenes.new(MAP)
    set_scene(sc)
    root = sc.collection
    if do_gfx:
        for c in list(sc.collection.children):
            sc.collection.children.unlink(c)
        gfx = make_coll("shp_gfx", root)
        g_geo = make_coll("shp_gfx_geometry", gfx)
        g_light = make_coll("shp_gfx_lights", gfx)
    col = make_coll("shp_col", root)
    c_world = make_coll("shp_col_world", col)
    c_brush = make_coll("shp_col_brushes", col)
    c_ents = make_coll("shp_col_entities", col)
    c_spawn = make_coll("shp_col_spawns", col)
    c_path = make_coll("shp_col_pathnodes", col)
    c_ks = make_coll("shp_col_killstreaks", col)
    stats = {}

    # ---- graphics: everything except skipped materials, grouped by T6 material
    if do_gfx:
        def want_gfx(kind, gwm, e):
            if not e or e["class"] == "skip":
                return None
            return (e["t6"], e["glb_type"])
        accs = gather(objs, mm, want_gfx)
        n = 0
        for (t6, gt), acc in sorted(accs.items()):
            for me in acc.meshes("gfx_" + t6.replace("/", "_")):
                me.materials.append(gfx_mat(t6))
                obj(me.name, me, g_geo, {"type": gt})
                n += 1
        stats["gfx_nodes"] = n

    # ---- collision terrain: world meshes with opaque / alphatest materials
    def want_terrain(kind, gwm, e):
        if kind != "world" or not e or e["class"] not in ("opaque", "alphatest"):
            return None
        if NOCOL_WORLD.search(gwm):
            return None
        return (e["t6"], e.get("surface", "concrete"))
    conts = find_containers(src)
    stats["walkin_containers"] = len(conts)

    def skip_terrain(kind, gwm, cen):
        return bool(CONT_RE.search(gwm)) and in_container(cen, conts)
    taccs = gather(objs, mm, want_terrain, skip_terrain)
    tris = 0
    for (t6, surf), acc in sorted(taccs.items()):
        for me in acc.meshes("col_" + t6.replace("/", "_"), with_color=False):
            tris += sum(len(p.vertices) - 2 for p in me.polygons)
            me.materials.append(col_mat(t6, surf))
            obj(me.name, me, c_world, {"model": "terrain"})
    stats["terrain_tris"] = tris
    assert tris <= TERRAIN_TRI_LIMIT, tris

    # ---- collision brushes: one OBB per static model; mantle helper for low boxes
    nb = nm = nstair = 0
    for kind, o in objs:
        if kind != "smodel":
            continue
        model = base_name(o.data.name)
        if NOCOL_MODEL.search(model):
            continue
        cs = obb_corners(o)
        if "vehicle_80s_hatch1_yeldest" in model:
            cs = [Vector((c.x, c.y, min(c.z, 252.0))) for c in cs]
        elif "vehicle_80s_sedan1_greendest" in model:
            cs = [Vector((c.x, c.y, min(c.z, 248.0))) for c in cs]
        ext = [max(c[i] for c in cs) - min(c[i] for c in cs) for i in range(3)]
        if max(ext) < MIN_COL_SIZE:
            continue
        mats = [base_name(m.name) for m in o.data.materials if m]
        e = mm.get(mats[0]) if mats else None
        surf = e.get("surface", "concrete") if e else "concrete"
        bm_name = "colbrush_%s_%04d" % (model, nb)
        nstair += emit_brush(bm_name, cs, col_mat("shp/col_" + surf, surf), c_brush)
        nb += 1
        if MANTLE_H[0] <= ext[2] <= MANTLE_H[1] and min(ext[0], ext[1]) >= 24:
            # v0.4: mantle helpers as terrain (no brush planes -> no fabs(dist) phantom volume)
            mn = "mantle_%s_%04d" % (model, nm)
            mo = obj(mn, box_from_corners(mn, cs, mantle_mat("on"), grow=MANTLE_PAD), c_world, {"model": "terrain"})
            mo.display_type = "WIRE"
            nm += 1
    stats["brushes"] = nb
    stats["mantles"] = nm
    ncb = 0
    for ci, k in enumerate(conts):
        for part, cs in container_brushes(k).items():
            bn = "contbrush_%02d_%s" % (ci, part)
            nstair += emit_brush(bn, cs, col_mat("shp/col_metal", "metal"), c_brush)
            ncb += 1
    stats["container_brushes"] = ncb
    stats["staircase_pieces"] = nstair
    import sys
    tools_dir = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.path.join(W, "tools")
    if tools_dir not in sys.path:
        sys.path.insert(0, tools_dir)
    import killstreak_ents
    killstreak_ents.add_perimeter_clip(c_world, obj)

    stats["terrain_tris_total"] = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in c_world.objects)
    assert stats["terrain_tris_total"] <= TERRAIN_TRI_LIMIT, stats["terrain_tris_total"]

    # ---- entities
    ents = parse_ents(SRC_ENTS)
    ws = next(e for e in ents if e.get("classname") == "worldspawn")
    obj("worldspawn", None, c_ents, {"classname": "worldspawn", "skyboxmodel": "skybox_mp_studio", "gravity": "800"},
        loc=(0, 0, 0))
    inter = next(e for e in ents if e.get("classname") == "mp_global_intermission")
    a = vec3(inter.get("angles", "0 0 0"))
    obj("intermission", None, c_ents, {"classname": "mp_global_intermission"}, loc=vec3(inter["origin"]), rot_z=a.y)
    # minimap_corner pair (preserved across shp_col rebuilds)
    obj("minimap_corner_0", None, c_ents, {"classname": "script_origin", "targetname": "minimap_corner"},
        loc=(-1432.0, -1355.0, 194.0))
    obj("minimap_corner_1", None, c_ents, {"classname": "script_origin", "targetname": "minimap_corner"},
        loc=(1376.0, 1453.0, 194.0))

    # sun: sundirection = angles (pitch, yaw) of the direction towards the sun
    if do_gfx:
        sd = vec3(ws.get("sundirection", "-45 45 0"))
        pitch, yaw = math.radians(sd.x), math.radians(sd.y)
        to_sun = Vector((math.cos(pitch) * math.cos(yaw), math.cos(pitch) * math.sin(yaw), -math.sin(pitch)))
        sun = bpy.data.lights.new("Sun", "SUN")
        sun.energy = 5.0
        so = obj("Sun", sun, g_light, {"sunlight": True}, loc=(0, 0, 1200))
        so.rotation_mode = "QUATERNION"
        so.rotation_quaternion = (to_sun).to_track_quat("Z", "Y")      # light shines along -Z

    # collision BVH (solid only) for ground snapping and path clearance
    cv, cf = [], []
    for o in [o for o in list(c_world.objects) + list(c_brush.objects) if not o.name.startswith("mantle_")]:
        b = len(cv)
        cv += [o.matrix_world @ v.co for v in o.data.vertices]
        cf += [[b + i for i in p.vertices] for p in o.data.polygons]
    bvh = BVHTree.FromPolygons(cv, cf)

    def ground(p, up=40.0, down=400.0):
        h = bvh.ray_cast(Vector((p.x, p.y, p.z + up)), Vector((0, 0, -1)), down)
        return h

    spawn_pts = []
    ns = 0
    for e in ents:
        cls = e.get("classname", "")
        if cls == "info_player_start":
            obj("player_start", None, c_ents, {"classname": "info_player_start"}, loc=vec3(e["origin"]),
                rot_z=vec3(e.get("angles", "0 0 0")).y)
        if cls not in SPAWN_MAP:
            continue
        p = vec3(e["origin"])
        h = ground(p)
        if h[0] is not None:
            p = h[0] + Vector((0, 0, 1))
        yaw = vec3(e.get("angles", "0 0 0")).y
        spawn_pts.append(p)
        for t6 in SPAWN_MAP[cls]:
            obj("spawn_%03d_%s" % (ns, t6), None, c_spawn, {"classname": t6}, loc=p, rot_z=yaw)
        ns += 1
    stats["spawn_points"] = ns
    if not any(e.get("classname") == "info_player_start" for e in ents):
        obj("player_start", None, c_ents, {"classname": "info_player_start"}, loc=spawn_pts[0])

    # ---- pathnodes: grid on the ground, clearance-checked, flood-filled from the spawns
    xs = [p.x for p in spawn_pts]
    ys = [p.y for p in spawn_pts]
    gz = sorted(p.z for p in spawn_pts)[len(spawn_pts) // 2]
    x0, x1 = min(xs) - 400, max(xs) + 400
    y0, y1 = min(ys) - 400, max(ys) + 400
    cells = {}
    dirs = [Vector((math.cos(a), math.sin(a), 0)) for a in [i * math.pi / 4 for i in range(8)]]
    i = 0
    x = x0
    while x <= x1:
        j = 0
        y = y0
        while y <= y1:
            h = bvh.ray_cast(Vector((x, y, gz + 60)), Vector((0, 0, -1)), 200)
            if h[0] is not None and h[1].z > 0.7:
                q = h[0]
                ok = True
                for dz in (12.0, 36.0, 60.0):
                    o = q + Vector((0, 0, dz))
                    if bvh.ray_cast(o, Vector((0, 0, 1)), 1.0)[0] is not None:
                        ok = False
                        break
                    for d in dirs:
                        if bvh.ray_cast(o, d, PATH_CLEAR)[0] is not None:
                            ok = False
                            break
                    if not ok:
                        break
                if ok:
                    cells[(i, j)] = q
            j += 1
            y += PATH_STEP
        i += 1
        x += PATH_STEP

    def linked(a, b):
        pa, pb = cells[a], cells[b]
        if abs(pa.z - pb.z) > PATH_MAX_STEP_Z:
            return False
        for dz in (16.0, 40.0):
            o = pa + Vector((0, 0, dz))
            d = (pb + Vector((0, 0, dz))) - o
            if bvh.ray_cast(o, d.normalized(), d.length)[0] is not None:
                return False
        return True

    # flood fill from the cells nearest to each spawn
    seeds = set()
    for p in spawn_pts:
        best = min(cells, key=lambda k: (cells[k] - p).length, default=None)
        if best is not None and (cells[best] - p).length < PATH_STEP * 1.5:
            seeds.add(best)
    seen = set(seeds)
    stack = list(seeds)
    while stack:
        k = stack.pop()
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nk = (k[0] + di, k[1] + dj)
            if nk in cells and nk not in seen and linked(k, nk):
                seen.add(nk)
                stack.append(nk)
    for n, k in enumerate(sorted(seen)):
        obj("pathnode_%04d" % n, None, c_path, {"classname": "node_pathnode"}, loc=cells[k] + Vector((0, 0, 16)))
    dog_sp, dog_ex = killstreak_ents.tag_dog_pathnodes(c_path)
    ks_stats = killstreak_ents.add_killstreak_entities(c_ks, obj, box_from_corners)
    import gametype_ents
    stats["gametype"] = gametype_ents.add_gametype_entities(c_ents, obj, box_from_corners, gz)
    stats["pathnodes"] = len(seen)
    stats["path_candidates"] = len(cells)
    stats["ground_z"] = round(gz, 1)
    stats["dog_nodes"] = (dog_sp, dog_ex)
    stats["killstreaks"] = ks_stats
    print("shipment build", stats)
    return stats


def export_col_glb(save_blend=None):
    """Export only shp_col -> geo/map_col.glb without touching geo/map_gfx.glb."""
    os.makedirs(OUT_BSP, exist_ok=True)
    sc = bpy.data.scenes[MAP]
    set_scene(sc)
    vl = sc.view_layers[0]
    common = dict(export_format="GLB", export_extras=True, export_lights=True,
                  export_hierarchy_full_collections=True, export_yup=True,
                  use_active_scene=True, use_active_collection=True,
                  use_active_collection_with_nested=True, export_apply=True,
                  export_image_format="NONE",
                  export_vertex_color="NAME", export_vertex_color_name="Color",
                  export_all_vertex_colors=False)
    vl.active_layer_collection = vl.layer_collection.children["shp_col"]
    with ctx(sc):
        bpy.ops.export_scene.gltf(filepath=os.path.join(OUT_BSP, "map_col.glb"), **common)
    print("exported map_col.glb")
    if save_blend:
        with ctx(sc):
            bpy.ops.wm.save_as_mainfile(filepath=save_blend, copy=True)
        print("saved copy", save_blend)


def export_glb():
    os.makedirs(OUT_BSP, exist_ok=True)
    sc = bpy.data.scenes[MAP]
    set_scene(sc)
    vl = sc.view_layers[0]
    common = dict(export_format="GLB", export_extras=True, export_lights=True,
                  export_hierarchy_full_collections=True, export_yup=True,
                  use_active_scene=True, use_active_collection=True,
                  use_active_collection_with_nested=True, export_apply=True,
                  export_image_format="NONE",
                  # v0.5: the default ('MATERIAL') only writes colours a material uses -> v0.2-v0.4
                  # shipped COLOR_0 = 1.0 everywhere (the bake never reached the game)
                  export_vertex_color="NAME", export_vertex_color_name="Color",
                  export_all_vertex_colors=False)
    for cname, fn in (("shp_gfx", "map_gfx.glb"), ("shp_col", "map_col.glb")):
        vl.active_layer_collection = vl.layer_collection.children[cname]
        with ctx(sc):
            bpy.ops.export_scene.gltf(filepath=os.path.join(OUT_BSP, fn), **common)
        print("exported", fn)
    with ctx(sc):
        bpy.ops.wm.save_as_mainfile(filepath=BLEND, copy=True)
    print("saved copy", BLEND)
