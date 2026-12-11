# MapPort Shipment v0.7: out-of-bounds perimeter clip walls, pathnode dog tags,
# and BO2 scorestreak/killstreak entity graphs.
import math
import bpy
import bmesh
from mathutils import Vector

# Playable interior & outer wall faces verified from col_shp_me_cinderblock_wall2_0.001
YARD_X0, YARD_X1 = -760.0, 736.0
YARD_Y0, YARD_Y1 = -632.0, 768.0
OUTER_X0, OUTER_X1 = -768.0, 744.0
OUTER_Y0, OUTER_Y1 = -640.0, 776.0
CLIP_Z0, CLIP_Z1 = 180.0, 900.0
YARD_CENTER = (0.0, 68.0)


def clip_player_ai_mat():
    key = "col:clip_player_ai"
    m = bpy.data.materials.get(key)
    if m is None:
        m = bpy.data.materials.new(key)
        m.diffuse_color = (0.85, 0.2, 0.85, 0.35)
        m["name"] = "clip_player_ai"
        m["surfaceflags"] = "noimpact, nomarks, nodraw, nonsolid, nocastshadow"
        m["contentflags"] = "playerclip, monsterclip, detail"
    return m


def trigger_mat():
    key = "col:trigger"
    m = bpy.data.materials.get(key)
    if m is None:
        m = bpy.data.materials.new(key)
        m.diffuse_color = (1.0, 0.75, 0.1, 0.25)
        m["name"] = "trigger"
        m["surfaceflags"] = "nodraw, nocastshadow"
        m["contentflags"] = "solid, detail"
    return m


def _quad_with_normal(bm, p0, p1, p2, p3, target_normal):
    vs = [bm.verts.new(p) for p in (p0, p1, p2, p3)]
    f = bm.faces.new(vs)
    f.normal_update()
    if f.normal.dot(target_normal) < 0:
        f.normal_flip()


def add_perimeter_clip(c_world, obj_fn):
    """Add 4 pairs of standalone vertical playerclip+monsterclip quads around the fence.
    Each quad has its own 4 vertices (no shared creases) so split_terrain_sharp_edges()
    never splits them, and vehicleclip is omitted so Dragonfire can fly over the fence."""
    me = bpy.data.meshes.new("col_perimeter_playerclip")
    bm = bmesh.new()
    z0, z1 = CLIP_Z0, CLIP_Z1

    walls = [
        # West inward (+X) & outward (-X)
        ((YARD_X0, YARD_Y0, z0), (YARD_X0, YARD_Y1, z0), (YARD_X0, YARD_Y1, z1), (YARD_X0, YARD_Y0, z1), Vector((1, 0, 0))),
        ((OUTER_X0, OUTER_Y0, z0), (OUTER_X0, OUTER_Y1, z0), (OUTER_X0, OUTER_Y1, z1), (OUTER_X0, OUTER_Y0, z1), Vector((-1, 0, 0))),
        # East inward (-X) & outward (+X)
        ((YARD_X1, YARD_Y0, z0), (YARD_X1, YARD_Y1, z0), (YARD_X1, YARD_Y1, z1), (YARD_X1, YARD_Y0, z1), Vector((-1, 0, 0))),
        ((OUTER_X1, OUTER_Y0, z0), (OUTER_X1, OUTER_Y1, z0), (OUTER_X1, OUTER_Y1, z1), (OUTER_X1, OUTER_Y0, z1), Vector((1, 0, 0))),
        # South inward (+Y) & outward (-Y)
        ((YARD_X0, YARD_Y0, z0), (YARD_X1, YARD_Y0, z0), (YARD_X1, YARD_Y0, z1), (YARD_X0, YARD_Y0, z1), Vector((0, 1, 0))),
        ((OUTER_X0, OUTER_Y0, z0), (OUTER_X1, OUTER_Y0, z0), (OUTER_X1, OUTER_Y0, z1), (OUTER_X0, OUTER_Y0, z1), Vector((0, -1, 0))),
        # North inward (-Y) & outward (+Y)
        ((YARD_X0, YARD_Y1, z0), (YARD_X1, YARD_Y1, z0), (YARD_X1, YARD_Y1, z1), (YARD_X0, YARD_Y1, z1), Vector((0, -1, 0))),
        ((OUTER_X0, OUTER_Y1, z0), (OUTER_X1, OUTER_Y1, z0), (OUTER_X1, OUTER_Y1, z1), (OUTER_X0, OUTER_Y1, z1), Vector((0, 1, 0))),
    ]
    for p0, p1, p2, p3, nrm in walls:
        _quad_with_normal(bm, p0, p1, p2, p3, nrm)

    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.validate()
    me.materials.append(clip_player_ai_mat())
    o = obj_fn("col_perimeter_playerclip", me, c_world, {"model": "terrain"})
    o.display_type = "WIRE"
    return o


def _yaw_deg(p0, p1):
    dx = p1[0] - p0[0]
    dy = p1[1] - p0[1]
    if dx * dx + dy * dy < 1e-6:
        return 0.0
    return math.degrees(math.atan2(dy, dx))


def _emit_chain(c_ks, obj_fn, classname, prefix, points, base_props=None, closed=False, tail_target=None):
    """Create a linked chain of entities along points [(loc, extra_props), ...]."""
    n = len(points)
    created = []
    for i, (loc, extra) in enumerate(points):
        nxt_idx = (i + 1) % n if closed else (i + 1 if i + 1 < n else None)
        rot_z = _yaw_deg(loc, points[nxt_idx][0]) if nxt_idx is not None else (
            _yaw_deg(points[i - 1][0], loc) if i > 0 else 0.0
        )
        tn = (extra or {}).get("targetname") or ("%s_%02d" % (prefix, i))
        props = {"classname": classname, "targetname": tn}
        if base_props:
            props.update(base_props)
        if extra:
            props.update(extra)
        if nxt_idx is not None and "target" not in props:
            nxt_tn = (points[nxt_idx][1] or {}).get("targetname") or ("%s_%02d" % (prefix, nxt_idx))
            props["target"] = nxt_tn
        elif nxt_idx is None and tail_target and "target" not in props:
            props["target"] = tail_target
        o = obj_fn("%s_%02d" % (prefix, i), None, c_ks, props, loc=loc, rot_z=rot_z)
        created.append(o)
    return created


def _warthog_nodes():
    """Smooth 2-pass closed racetrack spline out to +-22,800 for ~11-12s between strafes."""
    pts = [
        # Start outside SW -> dive toward SW->NE strafe pass
        ((-23000.0, -11000.0, 10500.0), {"targetname": "warthog_start", "spawnflags": "1", "speed": "260", "lookahead": ".4"}),
        ((-17500.0, -8200.0, 8200.0),   {"targetname": "wh_loop_rejoin", "speed": "240", "lookahead": ".4"}),
        ((-11000.0, -5100.0, 5200.0),   {"speed": "240", "lookahead": ".4"}),
        ((-5600.0, -2650.0, 2650.0),    {"speed": "200", "lookahead": ".4", "script_noteworthy": "strafe_start",
                                         "script_parameters": "2500", "script_radius": "700"}),
        ((-2600.0, -1200.0, 1450.0),    {"speed": "200", "lookahead": ".4"}),
        ((800.0, 500.0, 960.0),         {"speed": "200", "lookahead": ".4", "script_noteworthy": "strafe_stop"}),
        ((7000.0, 3500.0, 3200.0),      {"speed": "240", "lookahead": ".4"}),
        ((13000.0, 6200.0, 5200.0),     {"speed": "240", "lookahead": ".4", "script_noteworthy": "strafe_leave"}),
        # East wide U-turn arc
        ((18500.0, 7200.0, 6800.0),     {"speed": "240", "lookahead": ".4"}),
        ((21800.0, 5400.0, 7600.0),     {"speed": "240", "lookahead": ".4"}),
        ((22500.0, 2200.0, 7800.0),     {"speed": "240", "lookahead": ".4"}),
        ((21200.0, -1000.0, 7600.0),    {"speed": "240", "lookahead": ".4"}),
        ((17500.0, -2400.0, 6800.0),    {"speed": "240", "lookahead": ".4"}),
        ((11500.0, -1400.0, 4900.0),    {"speed": "240", "lookahead": ".4"}),
        # Pass 2: E->W across yard center (0, 68)
        ((5800.0, -550.0, 2550.0),      {"speed": "200", "lookahead": ".4", "script_noteworthy": "strafe_start",
                                         "script_parameters": "2500", "script_radius": "700"}),
        ((2600.0, -150.0, 1400.0),      {"speed": "200", "lookahead": ".4"}),
        ((-900.0, 250.0, 960.0),        {"speed": "200", "lookahead": ".4", "script_noteworthy": "strafe_stop"}),
        ((-7200.0, 950.0, 3200.0),      {"speed": "240", "lookahead": ".4"}),
        ((-13500.0, 1600.0, 5200.0),    {"speed": "240", "lookahead": ".4", "script_noteworthy": "strafe_leave"}),
        # West wide U-turn arc looping back to wh_loop_rejoin
        ((-19000.0, 1400.0, 6800.0),    {"speed": "240", "lookahead": ".4"}),
        ((-22200.0, -800.0, 7600.0),    {"speed": "240", "lookahead": ".4"}),
        ((-22800.0, -3800.0, 7800.0),   {"speed": "240", "lookahead": ".4"}),
        ((-21400.0, -6800.0, 7600.0),   {"speed": "240", "lookahead": ".4"}),
    ]
    return pts


def add_killstreak_entities(c_ks, obj_fn, box_from_corners_fn):
    counts = {}

    # A. Height script_structs (MUST be script_struct, never script_origin)
    for tn, loc in (
        ("air_support_height", (0.0, 68.0, 1250.0)),
        ("qrdrone_height", (0.0, 68.0, 780.0)),
        ("remote_mortar_height", (0.0, 68.0, 4500.0)),
    ):
        obj_fn("ks_" + tn, None, c_ks, {"classname": "script_struct", "targetname": tn}, loc=loc)
    counts["height_structs"] = 3

    # B. heli_height_lock brush entity (*1) as a high-altitude slab strictly ABOVE the player
    # (world Z in [880, 960], symmetric around (0,68,920) -> getheliheightlockheight() hovers high)
    hl_parent = obj_fn("heli_height_lock", None, c_ks,
                       {"classname": "heli_height_lock", "model": "*"},
                       loc=(0.0, 68.0, 920.0))
    hl_corners = [Vector((x, y, z))
                  for x in (-1600.0, 1600.0)
                  for y in (-1600.0, 1600.0)
                  for z in (-40.0, 40.0)]
    hl_mesh = box_from_corners_fn("heli_height_lock_brush", hl_corners, trigger_mat())
    hl_child = obj_fn("heli_height_lock_brush", hl_mesh, c_ks, {"model": "brush"}, loc=(0.0, 0.0, 0.0))
    hl_child.parent = hl_parent
    hl_child.display_type = "WIRE"
    counts["heli_height_lock"] = 1

    # C. Hellstorm / remoteMissileSpawn (5x high origins -> 5x yard targets)
    rms_pairs = [
        ((0.0, 68.0, 3800.0),    (0.0, 68.0, 200.0)),
        ((-120.0, 180.0, 3800.0), (-450.0, 450.0, 200.0)),
        ((120.0, 180.0, 3800.0),  (450.0, 450.0, 200.0)),
        ((-120.0, -60.0, 3800.0), (-450.0, -350.0, 200.0)),
        ((120.0, -60.0, 3800.0),  (450.0, -350.0, 200.0)),
    ]
    for i, (sp, tg) in enumerate(rms_pairs):
        tgt_tn = "rms_tgt_%d" % i
        yaw = _yaw_deg(sp, tg)
        obj_fn("remoteMissileSpawn_%d" % i, None, c_ks,
               {"classname": "script_origin", "targetname": "remoteMissileSpawn", "target": tgt_tn},
               loc=sp, rot_z=yaw)
        obj_fn(tgt_tn, None, c_ks,
               {"classname": "script_origin", "targetname": tgt_tn},
               loc=tg, rot_z=yaw)
    counts["remoteMissileSpawn"] = len(rms_pairs)

    # D. Helicopter / Stealth / VTOL / Escort / Care Package graphs
    # heli_dest pointers and their matching shared entry termination nodes
    obj_fn("heli_dest_primary", None, c_ks,
           {"classname": "script_origin", "targetname": "heli_dest", "target": "heli_entry_primary"},
           loc=(0.0, 480.0, 1340.0), rot_z=90.0)
    obj_fn("heli_entry_primary", None, c_ks,
           {"classname": "script_origin", "targetname": "heli_entry_primary",
            "script_airspeed": "50", "script_accel": "10"},
           loc=(0.0, 520.0, 1350.0), rot_z=90.0)

    obj_fn("heli_dest_std", None, c_ks,
           {"classname": "script_origin", "targetname": "heli_dest", "target": "heli_entry_std"},
           loc=(0.0, 780.0, 1090.0), rot_z=90.0)
    obj_fn("heli_entry_std", None, c_ks,
           {"classname": "script_origin", "targetname": "heli_entry_std",
            "script_airspeed": "50", "script_accel": "10"},
           loc=(0.0, 820.0, 1100.0), rot_z=90.0)

    start_paths = [
        ("heli_s0", "heli_entry_primary", [
            ((0.0, -8800.0, 1550.0), {"targetname": "heli_start", "script_noteworthy": "primary"}),
            ((0.0, -8750.0, 1550.0), {"script_airspeed": "55", "script_accel": "20"}),
            ((0.0, -4000.0, 1650.0), {"script_airspeed": "60", "script_accel": "20"}),
            ((150.0, -1200.0, 1400.0), {"script_airspeed": "55", "script_accel": "15"}),
        ]),
        ("heli_s1", "heli_entry_std", [
            ((-6800.0, -6800.0, 1100.0), {"targetname": "heli_start"}),
            ((-6750.0, -6750.0, 1100.0), {"script_airspeed": "65", "script_accel": "20"}),
            ((-3500.0, -3500.0, 1150.0), {"script_airspeed": "65", "script_accel": "20"}),
            ((-1100.0, -400.0, 1120.0),  {"script_airspeed": "55", "script_accel": "15"}),
        ]),
        ("heli_s2", "heli_entry_std", [
            ((-6800.0, 6800.0, 1100.0), {"targetname": "heli_start"}),
            ((-6750.0, 6750.0, 1100.0), {"script_airspeed": "65", "script_accel": "20"}),
            ((-3500.0, 3500.0, 1150.0), {"script_airspeed": "65", "script_accel": "20"}),
            ((-1100.0, 1200.0, 1120.0), {"script_airspeed": "55", "script_accel": "15"}),
        ]),
        ("heli_s3", "heli_entry_std", [
            ((6800.0, -6800.0, 1100.0), {"targetname": "heli_start"}),
            ((6750.0, -6750.0, 1100.0), {"script_airspeed": "65", "script_accel": "20"}),
            ((3500.0, -3500.0, 1150.0), {"script_airspeed": "65", "script_accel": "20"}),
            ((1100.0, -400.0, 1120.0),  {"script_airspeed": "55", "script_accel": "15"}),
        ]),
    ]
    for pref, tail_tgt, pts in start_paths:
        _emit_chain(c_ks, obj_fn, "script_origin", pref, pts, tail_target=tail_tgt)
    counts["heli_start"] = len(start_paths)

    # AI chopper loop
    obj_fn("heli_loop_start", None, c_ks,
           {"classname": "script_origin", "targetname": "heli_loop_start", "target": "heli_loop_00"},
           loc=(0.0, 1300.0, 1100.0), rot_z=-20.0)
    heli_loop_pts = [
        ((0.0, 1250.0, 1100.0),    {"targetname": "heli_loop_00", "script_airspeed": "30", "script_accel": "10"}),
        ((1150.0, 680.0, 960.0),   {"script_airspeed": "30", "script_accel": "10", "script_delay": "3"}),
        ((1100.0, -650.0, 1080.0), {"script_airspeed": "30", "script_accel": "10"}),
        ((0.0, -1100.0, 1020.0),   {"script_airspeed": "30", "script_accel": "10", "script_delay": "3"}),
        ((-1150.0, -550.0, 960.0), {"script_airspeed": "30", "script_accel": "10"}),
        ((-1100.0, 720.0, 1120.0), {"script_airspeed": "30", "script_accel": "10", "script_delay": "3"}),
    ]
    _emit_chain(c_ks, obj_fn, "script_origin", "heli_loop", heli_loop_pts, closed=True)
    counts["heli_loop"] = len(heli_loop_pts)

    # VTOL Warship loop + sector hover areas
    obj_fn("heli_gunner_loop_start", None, c_ks,
           {"classname": "script_origin", "targetname": "heli_gunner_loop_start", "target": "heli_gloop_00"},
           loc=(0.0, 1750.0, 1320.0), rot_z=-20.0)
    gunner_loop_pts = [
        ((0.0, 1700.0, 1320.0),     {"targetname": "heli_gloop_00", "script_airspeed": "30", "script_accel": "10"}),
        ((1650.0, 820.0, 1220.0),   {"script_airspeed": "30", "script_accel": "10"}),
        ((1550.0, -820.0, 1360.0),  {"script_airspeed": "30", "script_accel": "10"}),
        ((0.0, -1620.0, 1260.0),    {"script_airspeed": "30", "script_accel": "10"}),
        ((-1650.0, -780.0, 1220.0), {"script_airspeed": "30", "script_accel": "10"}),
        ((-1550.0, 880.0, 1360.0),  {"script_airspeed": "30", "script_accel": "10"}),
    ]
    _emit_chain(c_ks, obj_fn, "script_origin", "heli_gloop", gunner_loop_pts, closed=True)
    counts["heli_gunner_loop"] = len(gunner_loop_pts)

    attack_areas = [
        ((0.0, -420.0, 260.0), (0.0, -1650.0, 1380.0)),
        ((480.0, 68.0, 260.0), (1750.0, 68.0, 1380.0)),
        ((0.0, 560.0, 260.0),  (0.0, 1780.0, 1380.0)),
        ((-500.0, 68.0, 260.0), (-1750.0, 68.0, 1380.0)),
    ]
    for i, (area_loc, hover_loc) in enumerate(attack_areas):
        htn = "heli_hover_%d" % i
        obj_fn("heli_attack_area_%d" % i, None, c_ks,
               {"classname": "script_origin", "targetname": "heli_attack_area", "target": htn},
               loc=area_loc, rot_z=_yaw_deg(area_loc, hover_loc))
        obj_fn(htn, None, c_ks,
               {"classname": "script_origin", "targetname": htn},
               loc=hover_loc, rot_z=_yaw_deg(hover_loc, YARD_CENTER))
    counts["heli_attack_area"] = len(attack_areas)

    leave_pts = [
        (-8800.0, 8800.0, 1350.0),
        (-8800.0, -8800.0, 1350.0),
        (8800.0, -8800.0, 1350.0),
        (8800.0, 8800.0, 1350.0),
    ]
    for i, lp in enumerate(leave_pts):
        obj_fn("heli_leave_%d" % i, None, c_ks,
               {"classname": "script_origin", "targetname": "heli_leave"},
               loc=lp, rot_z=_yaw_deg(YARD_CENTER, lp))
    counts["heli_leave"] = len(leave_pts)

    obj_fn("heli_crash_start", None, c_ks,
           {"classname": "script_origin", "targetname": "heli_crash_start", "target": "heli_crash_00"},
           loc=(120.0, 80.0, 1000.0), rot_z=-35.0)
    crash_pts = [
        ((100.0, 100.0, 1000.0),   {"targetname": "heli_crash_00", "script_airspeed": "40", "script_accel": "20"}),
        ((1800.0, -1200.0, 750.0), {"script_airspeed": "50", "script_accel": "30"}),
        ((3800.0, -2600.0, 520.0), {"script_airspeed": "50", "script_accel": "30"}),
        ((5800.0, -4000.0, 350.0), {"script_airspeed": "50", "script_accel": "30"}),
    ]
    _emit_chain(c_ks, obj_fn, "script_origin", "heli_crash", crash_pts, closed=False)
    counts["heli_crash"] = len(crash_pts)

    # E. Warthog / Strafe Run (info_vehicle_node closed loop with entry warthog_start)
    wh_pts = _warthog_nodes()
    for i, (loc, extra) in enumerate(wh_pts):
        nxt_idx = 1 if i == len(wh_pts) - 1 else i + 1
        rot_z = _yaw_deg(loc, wh_pts[nxt_idx][0])
        tn = extra.get("targetname") or ("wh_%02d" % i)
        nxt_tn = wh_pts[nxt_idx][1].get("targetname") or ("wh_%02d" % nxt_idx)
        props = {"classname": "info_vehicle_node", "targetname": tn, "target": nxt_tn}
        props.update(extra)
        obj_fn("warthog_node_%02d" % i, None, c_ks, props, loc=loc, rot_z=rot_z)
    counts["warthog_nodes"] = len(wh_pts)

    # F. K9 Dog spawner
    obj_fn("dog_spawner", None, c_ks,
           {"classname": "actor_enemy_dog_mp", "targetname": "dog_spawner",
            "model": "tag_origin", "export": "2", "spawnflags": "1"},
           loc=(0.0, 68.0, 210.0), rot_z=0.0)
    counts["dog_spawner"] = 1
    return counts


def tag_dog_pathnodes(c_path, n_spawn=8, n_exit=8):
    """Tag outer-edge pathnodes inside the yard as dog 'spawn' and 'exit' points."""
    pns = [o for o in c_path.objects if o.get("classname") == "node_pathnode"]
    if len(pns) < n_spawn + n_exit:
        return (0, 0)
    # 4 corner-quadrant edge targets inside the fence
    anchors = [
        Vector((YARD_X0 + 48, YARD_Y0 + 48, 210.0)),
        Vector((YARD_X1 - 48, YARD_Y0 + 48, 210.0)),
        Vector((YARD_X1 - 48, YARD_Y1 - 48, 210.0)),
        Vector((YARD_X0 + 48, YARD_Y1 - 48, 210.0)),
        Vector((0.0, YARD_Y0 + 48, 210.0)),
        Vector((0.0, YARD_Y1 - 48, 210.0)),
        Vector((YARD_X0 + 48, 68.0, 210.0)),
        Vector((YARD_X1 - 48, 68.0, 210.0)),
    ]
    used = set()
    sp_cnt = ex_cnt = 0
    for a in anchors[:n_spawn]:
        best = min((o for o in pns if o.name not in used),
                   key=lambda o: (o.location - a).length, default=None)
        if best is not None:
            best["script_noteworthy"] = "spawn"
            used.add(best.name)
            sp_cnt += 1
    for a in anchors[:n_exit]:
        best = min((o for o in pns if o.name not in used),
                   key=lambda o: (o.location - a).length, default=None)
        if best is not None:
            best["script_noteworthy"] = "exit"
            used.add(best.name)
            ex_cnt += 1
    return (sp_cnt, ex_cnt)
