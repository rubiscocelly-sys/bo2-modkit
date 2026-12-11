# MapPort Shipment v0.10: gametype objective entities (Domination flags, Hardpoint zones).
# Coordinates come from the user's layout (2026-12-05): the yard has a 2x2 "tian" grid of container blocks with a
# crossroad in the middle (world ~ (-6, 63)); two one-way-open containers on each side (x ~ -657 and x ~ 631).
# Domination: flag A next to the green car, flag B at the crossroad, flag C on the diagonal opposite of A.
# Hardpoint (KOTH): crossroad + the four side containers.
import bpy
from mathutils import Vector

CENTER = (0.0, 62.0)
DOM_FLAGS = [          # label, (x, y), descriptor link
    ("_a", (467.0, -404.0), "flag1"),
    ("_b", CENTER, "flag2"),
    ("_c", (-467.0, 528.0), "flag3"),
]
DOM_LINKS = {"flag1": "flag2", "flag2": "flag1 flag3", "flag3": "flag2"}
KOTH_ZONES = [         # script_index, centre (x, y), box (dx, dy, dz) trigger size
    (1, CENTER, (220.0, 220.0, 120.0)),
    # one-way-open containers (colbrush_me_cargocontainersingleface_green_*): 98 wide, ~255 long, floor z ~196, 100 high.
    # User (2026-12-05): only 2 of the 4 are really open: the pair at x -708/-608 (closed end y=209, open towards -y)
    # keeps the inner one (x -608), the pair at x 576/680 (closed end y=-33, open towards +y) keeps the outer one (x 680);
    # the other two are fully enclosed -> no zone.
    (2, (-608.0, 82.0), (84.0, 230.0, 96.0)),
    (3, (680.0, 95.0), (84.0, 230.0, 96.0)),
]


def _trigger_mat():
    import killstreak_ents
    return killstreak_ents.trigger_mat()


def add_gametype_entities(c_ents, obj_fn, box_from_corners_fn, ground_z):
    stats = {}
    for i, (label, (x, y), link) in enumerate(DOM_FLAGS):
        obj_fn("dom_flag_%s" % label[1:], None, c_ents,
               {"classname": "trigger_radius", "radius": "160", "height": "128", "targetname": "flag_primary",
                "script_gameobjectname": "dom onslaught", "model": "mp_flag_neutral",
                "script_index": str(i + 1), "script_label": label},
               loc=(x, y, ground_z))
        props = {"classname": "script_origin", "targetname": "flag_descriptor", "script_linkname": link,
                 "script_linkto": DOM_LINKS[link]}
        obj_fn("dom_desc_%s" % label[1:], None, c_ents, props, loc=(x, y, ground_z + 94.0))
    stats["dom_flags"] = len(DOM_FLAGS)

    mat = _trigger_mat()
    for idx, (x, y), (dx, dy, dz) in KOTH_ZONES:
        parent = obj_fn("koth_trigger_%d" % idx, None, c_ents,
                        {"classname": "trigger_multiple", "targetname": "koth_zone_trigger",
                         "script_gameobjectname": "koth", "model": "*"},
                        loc=(x, y, ground_z - 8.0))
        corners = [Vector((sx * dx / 2.0, sy * dy / 2.0, sz)) for sx in (-1, 1) for sy in (-1, 1) for sz in (0.0, dz)]
        mesh = box_from_corners_fn("koth_trigger_brush_%d" % idx, corners, mat)
        child = obj_fn("koth_trigger_brush_%d" % idx, mesh, c_ents, {"model": "brush"}, loc=(0.0, 0.0, 0.0))
        child.parent = parent
        child.display_type = "WIRE"
        obj_fn("koth_center_%d" % idx, None, c_ents,
               {"classname": "script_origin", "targetname": "koth_zone_center", "script_gameobjectname": "koth",
                "script_index": str(idx)},
               loc=(x, y, ground_z + 24.0))
    stats["koth_zones"] = len(KOTH_ZONES)
    return stats
