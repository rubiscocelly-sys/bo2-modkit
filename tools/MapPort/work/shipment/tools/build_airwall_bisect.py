"""Build and install 4 air-wall bisection & binary-patch test mods (mp_shipment_t1..t4).

Variants (all share dist/mod.ff + dist/mod.iwd and keep 1,145 pathnodes):
  t1: full v0.5 geometry + diag GSC, patched: triEdgeIsWalkable=0xFF + signed brush plane dist
  t2: 0 brushes (terrain only) + diag GSC, unpatched
  t3: flat single-quad terrain (z=192) + all 1,532 brushes + diag GSC, unpatched
  t4: full v0.5 geometry + diag GSC, patched: triEdgeIsWalkable=0xFF ONLY (fabs untouched)

Usage:
  py -3.12 -I build_airwall_bisect.py
"""
import json
import os
import shutil
import struct
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.dirname(HERE)
MAPPORT = os.path.dirname(os.path.dirname(W))
MODTOOLS = os.path.dirname(MAPPORT)
sys.path.insert(0, MODTOOLS)
import paths
BO2 = paths.GAME
BSP = os.path.join(MAPPORT, "tools", "OAT_BSP_2.0")
OAT = paths.OAT_341
CHARFORGE = os.path.join(paths.TOOLS, "CharForge")
sys.path.insert(0, CHARFORGE)
import t6ff

MAP = "mp_shipment"
BISECT = os.path.join(W, "bisect")
LINK_RAW = os.path.join(W, "link", "zone_raw", MAP)
DIST = os.path.join(W, "dist")
PLUT_MODS = os.path.join(paths.R5369, "storage", "t6", "mods")

DIAG_GSC = """// MapPort: Shipment (MW3) ported to BO2 MP. Air-wall diagnostic build.

#include maps\\mp\\_utility;
#include common_scripts\\utility;

main()
{
\tmaps\\mp\\_load::main();

\tmaps\\mp\\_compass::setupminimap( "compass_map_mp_shipment" );
\tsetdvar( "compassmaxrange", "1800" );

\tvisionsetnaked( "mp_shipment", 0 );

\tlevel thread pos_hud();
}

// Print player origin and eye z every 0.5s; press Use (F) to mark into log and bold HUD.
pos_hud()
{
\tlevel endon( "game_ended" );
\tfor ( ;; )
\t{
\t\twait 0.5;
\t\tforeach ( p in level.players )
\t\t{
\t\t\tif ( !isdefined( p ) || isai( p ) || !isalive( p ) )
\t\t\t\tcontinue;
\t\t\to = p.origin;
\t\t\te = p geteye();
\t\t\tmsg = "POS " + int( o[0] ) + " " + int( o[1] ) + " " + int( o[2] ) + " ez=" + int( e[2] ) + " h=" + int( e[2] - o[2] );
\t\t\tp iprintln( msg );
\t\t\tif ( p usebuttonpressed() )
\t\t\t{
\t\t\t\tp iprintlnbold( "MARK " + msg );
\t\t\t\tlogprint( "SHPMARK " + int( o[0] ) + " " + int( o[1] ) + " " + int( o[2] ) + " " + int( e[2] ) + "\\n" );
\t\t\t}
\t\t}
\t}
}
"""


def run_cmd(cmd, cwd, log_path=None):
    print(">", " ".join(cmd))
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, errors="replace")
    if log_path:
        with open(log_path, "w", encoding="utf-8") as f:
            f.write(r.stdout + r.stderr)
    if r.returncode != 0:
        print("FAILED rc=", r.returncode)
        print((r.stdout + r.stderr)[-2000:])
    return r


def make_col_glb(src_glb, dst_glb, mode):
    b = open(src_glb, "rb").read()
    jl = struct.unpack_from("<I", b, 12)[0]
    g = json.loads(b[20:20 + jl])
    bin_off = 20 + jl
    bl = struct.unpack_from("<I", b, bin_off)[0]
    bin_data = bytearray(b[bin_off + 8:bin_off + 8 + bl])

    if mode == "base":
        shutil.copy2(src_glb, dst_glb)
        return
    elif mode == "no_brushes":
        brushes_nd = next((nd for nd in g["nodes"] if nd.get("name") == "shp_col_brushes"), None)
        assert brushes_nd is not None, "shp_col_brushes node not found"
        brushes_nd["children"] = []
        for nd in g["nodes"]:
            if nd.get("extras", {}).get("model") == "brush":
                nd.pop("mesh", None)
                nd.pop("extras", None)
    elif mode == "flat_terrain":
        world_nd = next((nd for nd in g["nodes"] if nd.get("name") == "shp_col_world"), None)
        assert world_nd is not None, "shp_col_world node not found"
        for nd in g["nodes"]:
            if nd.get("extras", {}).get("model") == "terrain":
                nd.pop("mesh", None)
                nd.pop("extras", None)
        mat_idx = next(
            (i for i, m in enumerate(g["materials"])
             if m.get("extras", {}).get("contentflags") == "solid"
             and not m.get("extras", {}).get("name", "").startswith("shp/col_")),
            None,
        )
        if mat_idx is None:
            mat_idx = next(
                (i for i, m in enumerate(g["materials"])
                 if m.get("extras", {}).get("contentflags") == "solid"),
                0,
            )

        def append_buf(raw_bytes, target):
            while len(bin_data) % 4:
                bin_data.append(0)
            off = len(bin_data)
            bin_data.extend(raw_bytes)
            g["bufferViews"].append({
                "buffer": 0, "byteOffset": off, "byteLength": len(raw_bytes), "target": target
            })
            return len(g["bufferViews"]) - 1

        # glTF Y-up coords corresponding to BO2 Z-up (x, y, 192) for x,y in [-2000, 2000]
        pos_bytes = struct.pack(
            "<12f",
            -2000.0, 192.0, -2000.0,
            -2000.0, 192.0,  2000.0,
             2000.0, 192.0,  2000.0,
             2000.0, 192.0, -2000.0,
        )
        nrm_bytes = struct.pack("<12f", *(0.0, 1.0, 0.0) * 4)
        uv_bytes = struct.pack("<8f", 0.0, 0.0, 0.0, 1.0, 1.0, 1.0, 1.0, 0.0)
        idx_bytes = struct.pack("<6H", 0, 1, 2, 0, 2, 3)

        bv_pos = append_buf(pos_bytes, 34962)
        bv_nrm = append_buf(nrm_bytes, 34962)
        bv_uv = append_buf(uv_bytes, 34962)
        bv_idx = append_buf(idx_bytes, 34963)

        acc_pos = len(g["accessors"])
        g["accessors"].append({
            "bufferView": bv_pos, "componentType": 5126, "count": 4, "type": "VEC3",
            "min": [-2000.0, 192.0, -2000.0], "max": [2000.0, 192.0, 2000.0],
        })
        acc_nrm = len(g["accessors"])
        g["accessors"].append({
            "bufferView": bv_nrm, "componentType": 5126, "count": 4, "type": "VEC3",
        })
        acc_uv = len(g["accessors"])
        g["accessors"].append({
            "bufferView": bv_uv, "componentType": 5126, "count": 4, "type": "VEC2",
        })
        acc_idx = len(g["accessors"])
        g["accessors"].append({
            "bufferView": bv_idx, "componentType": 5123, "count": 6, "type": "SCALAR",
        })

        mesh_idx = len(g["meshes"])
        g["meshes"].append({
            "name": "flat_floor",
            "primitives": [{
                "attributes": {"POSITION": acc_pos, "NORMAL": acc_nrm, "TEXCOORD_0": acc_uv},
                "indices": acc_idx,
                "material": mat_idx,
            }],
        })
        node_idx = len(g["nodes"])
        g["nodes"].append({
            "name": "flat_floor",
            "mesh": mesh_idx,
            "extras": {"model": "terrain"},
        })
        world_nd["children"] = [node_idx]
    else:
        raise ValueError(f"Unknown mode: {mode}")

    g["buffers"][0]["byteLength"] = len(bin_data)
    js = json.dumps(g, separators=(",", ":")).encode()
    while len(js) % 4:
        js += b" "
    while len(bin_data) % 4:
        bin_data.append(0)
    total = 12 + 8 + len(js) + 8 + len(bin_data)
    with open(dst_glb, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, total))
        f.write(struct.pack("<I4s", len(js), b"JSON") + js)
        f.write(struct.pack("<I4s", len(bin_data), b"BIN\0") + bin_data)


def link_variant(name, col_mode, diag_gsc_path):
    vdir = os.path.join(BISECT, name)
    shutil.rmtree(vdir, ignore_errors=True)
    raw_dir = os.path.join(vdir, "zone_raw", MAP)
    os.makedirs(os.path.join(raw_dir, "bsp"), exist_ok=True)
    os.makedirs(os.path.join(raw_dir, "maps", "mp"), exist_ok=True)
    os.makedirs(os.path.join(vdir, "zone_source"), exist_ok=True)

    for sub in ("materials", "images", "clientscripts"):
        shutil.copytree(os.path.join(LINK_RAW, sub), os.path.join(raw_dir, sub))
    shutil.copy2(os.path.join(LINK_RAW, "bsp", "map_gfx.glb"), os.path.join(raw_dir, "bsp", "map_gfx.glb"))
    make_col_glb(
        os.path.join(LINK_RAW, "bsp", "map_col.glb"),
        os.path.join(raw_dir, "bsp", "map_col.glb"),
        col_mode,
    )
    shutil.copy2(diag_gsc_path, os.path.join(raw_dir, "maps", "mp", MAP + ".gsc"))
    for suf in ("_amb", "_fx"):
        shutil.copy2(
            os.path.join(LINK_RAW, "maps", "mp", MAP + suf + ".gsc"),
            os.path.join(raw_dir, "maps", "mp", MAP + suf + ".gsc"),
        )
    with open(os.path.join(vdir, "zone_source", MAP + ".zone"), "w", newline="\n") as f:
        f.write(">game,t6\n>map,mp\n")

    loads = []
    for z in ("mp_studio.ff", "mp_raid.ff", "common_mp.ff"):
        loads += ["--load", os.path.join(BO2, "zone", "all", z)]
    r = run_cmd([os.path.join(BSP, "Linker.exe")] + loads + [MAP], vdir, os.path.join(vdir, "link.log"))
    assert r.returncode == 0, f"Linker failed for {name}"
    ff_path = os.path.join(vdir, "zone_out", MAP, MAP + ".ff")
    assert os.path.isfile(ff_path), f"Missing output ff: {ff_path}"
    return ff_path


def find_clipmap_offset(raw):
    needle = b"maps/mp/mp_shipment.d3dbsp\x00"
    pos = 0
    candidates = []
    while True:
        s = raw.find(needle, pos)
        if s == -1:
            break
        if s >= 320:
            pinfo_ptr = struct.unpack_from("<I", raw, s - 244)[0]
            num_nodes = struct.unpack_from("<I", raw, s - 240)[0]
            num_leafs = struct.unpack_from("<I", raw, s - 232)[0]
            num_mats = struct.unpack_from("<I", raw, s - 316)[0]
            if 0 < num_mats < 1000 and 0 < num_nodes < 10000 and 0 < num_leafs < 10000 and pinfo_ptr == 0xFFFFFFFF:
                candidates.append(s)
        pos = s + 1
    if not candidates:
        raise RuntimeError("clipMap_t d3dbsp string not found")
    return candidates[-1]


def inspect_and_patch_clipmap(ff_bytes, patch_walkable=False, patch_fabs=False, verify_roundtrip=False):
    raw, nchunks = t6ff.unpack(ff_bytes, MAP)
    if verify_roundtrip:
        repacked = t6ff.pack(raw, MAP)
        assert repacked == ff_bytes, "t6ff.pack did not reproduce Linker ff byte-for-byte!"

    buf = bytearray(raw)
    s = find_clipmap_offset(buf)

    num_mats = struct.unpack_from("<I", buf, s - 316)[0]
    num_sides = struct.unpack_from("<I", buf, s - 308)[0]
    num_lbn = struct.unpack_from("<I", buf, s - 300)[0]
    bvert_cnt = struct.unpack_from("<I", buf, s - 284)[0]
    nuinds = struct.unpack_from("<I", buf, s - 276)[0]
    num_brushes = struct.unpack_from("<I", buf, s - 268)[0]
    num_nodes = struct.unpack_from("<I", buf, s - 240)[0]
    num_leafs = struct.unpack_from("<I", buf, s - 232)[0]
    vert_cnt = struct.unpack_from("<I", buf, s - 224)[0]
    tri_cnt = struct.unpack_from("<I", buf, s - 216)[0]

    p = buf.index(b"\x00", s) + 1
    p += num_mats * 12
    for _ in range(num_mats):
        p = buf.index(b"\x00", p) + 1

    sides_off = p
    p += num_sides * 12
    planes_off = p
    p += num_sides * 20

    lbns = [struct.unpack_from("<BBhIIII", buf, p + i * 20) for i in range(num_lbn)]
    p += num_lbn * 20
    for _, _, cnt, _, u0, _, _ in lbns:
        if cnt > 0 and u0 == 0xFFFFFFFF:
            p += cnt * 2

    bverts_off = p
    p += bvert_cnt * 12
    p += nuinds * 2
    brushes_off = p
    p += num_brushes * 96

    nodes = [struct.unpack_from("<Ihh", buf, p + i * 8) for i in range(num_nodes)]
    p += num_nodes * 8
    n_inline_node_planes = sum(1 for ptr, _, _ in nodes if ptr == 0xFFFFFFFF)
    p += n_inline_node_planes * 20
    p += num_leafs * 44
    p += vert_cnt * 12
    p += tri_cnt * 6

    walk_off = p
    walk_len = ((tri_cnt * 3 + 31) // 32) * 4
    walk_slice = buf[walk_off:walk_off + walk_len]

    # Analyze brush planes vs brush vertices
    sc = 0
    vc = 0
    neg_flipped = 0
    mismatch = 0
    bverts = [struct.unpack_from("<fff", buf, bverts_off + i * 12) for i in range(bvert_cnt)]
    for bi in range(num_brushes):
        ns = struct.unpack_from("<I", buf, brushes_off + bi * 96 + 28)[0]
        nv = struct.unpack_from("<I", buf, brushes_off + bi * 96 + 84)[0]
        vs = bverts[vc:vc + nv]
        for si in range(ns):
            pl_off = planes_off + (sc + si) * 20
            nx, ny, nz, d_stored = struct.unpack_from("<ffff", buf, pl_off)
            d_true = max(nx * vx + ny * vy + nz * vz for vx, vy, vz in vs)
            if abs(d_true - d_stored) < 0.05:
                pass
            elif abs(abs(d_true) - d_stored) < 0.05:
                if d_true < -0.05:
                    neg_flipped += 1
            else:
                mismatch += 1
            if patch_fabs:
                struct.pack_into("<f", buf, pl_off + 12, d_true)
        sc += ns
        vc += nv
    assert sc == num_sides, (sc, num_sides)
    assert vc == bvert_cnt, (vc, bvert_cnt)
    assert mismatch == 0, f"Brush plane mismatch: {mismatch}"

    if patch_walkable:
        assert all(b == 1 for b in walk_slice), "Expected all triEdgeIsWalkable bytes to be 0x01"
        buf[walk_off:walk_off + walk_len] = b"\xff" * walk_len

    stats = {
        "numBrushes": num_brushes,
        "numSides": num_sides,
        "triCount": tri_cnt,
        "walkLen": walk_len,
        "walkBytesUnique": sorted(set(buf[walk_off:walk_off + walk_len])),
        "negFlippedPlanes": neg_flipped,
    }
    if patch_walkable or patch_fabs:
        out_ff = t6ff.pack(bytes(buf), MAP)
        return out_ff, stats
    return ff_bytes, stats


def verify_and_install(mod_name, ff_bytes, desc, expected_checks):
    mod_dir = os.path.join(PLUT_MODS, mod_name)
    assert not os.path.exists(mod_dir), f"Refusing to overwrite existing mod folder: {mod_dir}"

    stage_dir = os.path.join(BISECT, mod_name)
    os.makedirs(stage_dir, exist_ok=True)
    tmp_ff = os.path.join(stage_dir, MAP + ".ff")
    with open(tmp_ff, "wb") as f:
        f.write(ff_bytes)

    r = run_cmd([os.path.join(OAT, "Unlinker.exe"), "--no-color", "--list", tmp_ff],
                BISECT, os.path.join(BISECT, f"{mod_name}_unlinker.log"))
    assert r.returncode == 0, f"Unlinker failed for {mod_name}"
    assert "clipmap, maps/mp/mp_shipment.d3dbsp" in r.stdout
    assert "gfxworld, maps/mp/mp_shipment.d3dbsp" in r.stdout

    _, stats = inspect_and_patch_clipmap(ff_bytes, patch_walkable=False, patch_fabs=False)
    for k, v in expected_checks.items():
        assert stats[k] == v, f"{mod_name}: expected {k}={v}, got {stats[k]}"

    os.makedirs(mod_dir)
    shutil.copy2(tmp_ff, os.path.join(mod_dir, MAP + ".ff"))
    shutil.copy2(os.path.join(DIST, "mod.ff"), os.path.join(mod_dir, "mod.ff"))
    shutil.copy2(os.path.join(DIST, "mod.iwd"), os.path.join(mod_dir, "mod.iwd"))
    with open(os.path.join(mod_dir, "mod.json"), "w", newline="\n", encoding="utf-8") as f:
        json.dump({
            "name": mod_name,
            "author": "MapPort",
            "version": "0.5-bisect",
            "description": desc,
        }, f, indent=2)
        f.write("\n")
    print(f"INSTALLED {mod_name}: stats={stats}")


def main():
    assert os.path.isdir(LINK_RAW), f"Missing {LINK_RAW}"
    for m in ("mp_shipment_t1", "mp_shipment_t2", "mp_shipment_t3", "mp_shipment_t4"):
        assert not os.path.exists(os.path.join(PLUT_MODS, m)), f"Already exists: {m}"

    os.makedirs(BISECT, exist_ok=True)
    diag_gsc = os.path.join(BISECT, "mp_shipment_diag.gsc")
    with open(diag_gsc, "w", encoding="ascii", newline="\n") as f:
        f.write(DIAG_GSC)

    r = run_cmd([sys.executable, os.path.join(MODTOOLS, "gsc_check.py"), diag_gsc], BISECT)
    assert r.returncode == 0, "gsc_check.py failed!"

    base_ff_path = link_variant("base", "base", diag_gsc)
    base_ff = open(base_ff_path, "rb").read()
    # Verify round-trip once on the newly linked base ff
    t1_ff, _ = inspect_and_patch_clipmap(base_ff, patch_walkable=True, patch_fabs=True, verify_roundtrip=True)
    t4_ff, _ = inspect_and_patch_clipmap(base_ff, patch_walkable=True, patch_fabs=False)

    t2_ff_path = link_variant("t2_no_brushes", "no_brushes", diag_gsc)
    t2_ff = open(t2_ff_path, "rb").read()

    t3_ff_path = link_variant("t3_flat_terrain", "flat_terrain", diag_gsc)
    t3_ff = open(t3_ff_path, "rb").read()

    verify_and_install(
        "mp_shipment_t1", t1_ff,
        "Shipment bisect t1: walkable=0xFF + signed brush planes + pos HUD",
        {"numBrushes": 1532, "triCount": 42768, "walkBytesUnique": [255], "negFlippedPlanes": 0},
    )
    verify_and_install(
        "mp_shipment_t4", t4_ff,
        "Shipment bisect t4: walkable=0xFF ONLY + pos HUD",
        {"numBrushes": 1532, "triCount": 42768, "walkBytesUnique": [255], "negFlippedPlanes": 4827},
    )
    verify_and_install(
        "mp_shipment_t2", t2_ff,
        "Shipment bisect t2: 0 brushes (terrain only) + pos HUD",
        {"numBrushes": 0, "triCount": 42768, "walkBytesUnique": [1], "negFlippedPlanes": 0},
    )
    verify_and_install(
        "mp_shipment_t3", t3_ff,
        "Shipment bisect t3: flat floor terrain (2 tris) + all brushes + pos HUD",
        {"numBrushes": 1532, "triCount": 2, "walkBytesUnique": [1], "negFlippedPlanes": 4827},
    )
    print("ALL 4 BISECTION MODS BUILT, VERIFIED, AND INSTALLED.")


if __name__ == "__main__":
    main()
