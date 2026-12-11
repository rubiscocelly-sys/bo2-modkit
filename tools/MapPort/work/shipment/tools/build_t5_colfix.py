"""Build, verify, and install mp_shipment_t5 fixing all 3 proven collision bugs:
  1. Overhead air wall (and 644 phantom CollisionPartition tetrahedra):
     Split vertices at sharp creases (dot(n1, n2) < 0.9995) by eps=0.1" along each
     coplanar group's inward tangent so LJW OAT BSP 2.0 never pairs non-coplanar
     triangles into a 4-vertex convex hull.
  2. Red tunnel containers (contbrush_01 & contbrush_06) blocked on one end:
     Remove the 17 erroneous contbrush_01_end* (9) and contbrush_06_end* (8) brushes.
  3. SW yellow car & SE green car hard/impossible to mantle:
     Clamp car brush/mantle heights (yellow<=252, green<=248) and add a mantle_on
     terrain box over the SW yellow car.

Usage:
  py -3.11 -I build_t5_colfix.py
"""
import json
import os
import shutil
import struct
import subprocess
import sys
import numpy as np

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
MOD_NAME = "mp_shipment_t5"
BISECT = os.path.join(W, "bisect")
T5_DIR = os.path.join(BISECT, "t5_colfix")
LINK_RAW = os.path.join(W, "link", "zone_raw", MAP)
DIST = os.path.join(W, "dist")
PLUT_MODS = os.path.join(paths.R5369, "storage", "t6", "mods")

DOT_COPLANAR = 0.999999
SPLIT_EPS = 0.1

T5_GSC = """// MapPort: Shipment (MW3) ported to BO2 MP. t5 collision-fix test build.

#include maps\\mp\\_utility;
#include common_scripts\\utility;

main()
{
\tmaps\\mp\\_load::main();

\tmaps\\mp\\_compass::setupminimap( "compass_map_mp_shipment" );
\tsetdvar( "compassmaxrange", "1800" );

\tvisionsetnaked( "mp_shipment", 0 );

\tlevel thread pos_on_use();
}

// Press Use (F) to print and log current origin and eye z.
pos_on_use()
{
\tlevel endon( "game_ended" );
\tfor ( ;; )
\t{
\t\twait 0.15;
\t\tforeach ( p in level.players )
\t\t{
\t\t\tif ( !isdefined( p ) || isai( p ) || !isalive( p ) )
\t\t\t\tcontinue;
\t\t\tif ( p usebuttonpressed() )
\t\t\t{
\t\t\t\to = p.origin;
\t\t\t\te = p geteye();
\t\t\t\tmsg = "POS " + int( o[0] ) + " " + int( o[1] ) + " " + int( o[2] ) + " ez=" + int( e[2] ) + " h=" + int( e[2] - o[2] );
\t\t\t\tp iprintln( msg );
\t\t\t\tlogprint( "SHPMARK " + int( o[0] ) + " " + int( o[1] ) + " " + int( o[2] ) + " " + int( e[2] ) + "\\n" );
\t\t\t\twait 0.35;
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


def build_col_glb(src_glb, dst_glb):
    b = open(src_glb, "rb").read()
    jl = struct.unpack_from("<I", b, 12)[0]
    g = json.loads(b[20:20 + jl])
    bin_off = 20 + jl
    bl = struct.unpack_from("<I", b, bin_off)[0]
    bin_data = bytearray(b[bin_off + 8:bin_off + 8 + bl])

    def read_acc(ai):
        a = g["accessors"][ai]
        bv = g["bufferViews"][a["bufferView"]]
        ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        dt = {5126: np.float32, 5125: np.uint32, 5123: np.uint16}[a["componentType"]]
        off = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        arr = np.frombuffer(bin_data, dt, a["count"] * ncomp, off)
        return arr.reshape(-1, ncomp).copy() if ncomp > 1 else arr.copy()

    def append_buf(raw_bytes, target):
        while len(bin_data) % 4:
            bin_data.append(0)
        off = len(bin_data)
        bin_data.extend(raw_bytes)
        g["bufferViews"].append({
            "buffer": 0, "byteOffset": off, "byteLength": len(raw_bytes), "target": target
        })
        return len(g["bufferViews"]) - 1

    # 1. Remove contbrush_01_end* and contbrush_06_end*
    brushes_nd = next(nd for nd in g["nodes"] if nd.get("name") == "shp_col_brushes")
    drop_idx = set()
    for ni, nd in enumerate(g["nodes"]):
        nm = nd.get("name", "")
        if nm.startswith("contbrush_01_end") or nm.startswith("contbrush_06_end"):
            drop_idx.add(ni)
            nd.pop("mesh", None)
            nd.pop("extras", None)
    assert len(drop_idx) == 17, f"Expected 17 red tunnel end brushes, got {len(drop_idx)}"
    brushes_nd["children"] = [ci for ci in brushes_nd.get("children", []) if ci not in drop_idx]
    print(f"Removed {len(drop_idx)} red tunnel end-wall brushes; remaining brush children: {len(brushes_nd['children'])}")

    # 2. Clamp car brush / mantle heights (glTF Y = game Z)
    def clamp_node_y(nd, y_max):
        for prim in g["meshes"][nd["mesh"]]["primitives"]:
            ai = prim["attributes"]["POSITION"]
            pos = read_acc(ai)
            if float(pos[:, 1].max()) > y_max:
                pos[:, 1] = np.minimum(pos[:, 1], y_max)
                bv = append_buf(pos.astype(np.float32).tobytes(), 34962)
                new_ai = len(g["accessors"])
                g["accessors"].append({
                    "bufferView": bv, "componentType": 5126, "count": len(pos), "type": "VEC3",
                    "min": pos.min(0).astype(float).tolist(),
                    "max": pos.max(0).astype(float).tolist(),
                })
                prim["attributes"]["POSITION"] = new_ai

    yel_cnt = grn_cnt = 0
    for nd in g["nodes"]:
        if "mesh" not in nd:
            continue
        nm = nd.get("name", "")
        if nm.startswith("colbrush_vehicle_80s_hatch1_yeldest_0186"):
            clamp_node_y(nd, 252.0)
            yel_cnt += 1
        elif nm.startswith("colbrush_vehicle_80s_sedan1_greendest_0083") or nm == "mantle_vehicle_80s_sedan1_greendest_0039":
            clamp_node_y(nd, 248.0)
            grn_cnt += 1
    assert yel_cnt > 0 and grn_cnt > 0, (yel_cnt, grn_cnt)
    print(f"Clamped car heights: yellow nodes={yel_cnt} (<=252), green nodes={grn_cnt} (<=248)")

    # 3. Add mantle_on terrain box for SW yellow car:
    # game x=[-652, -470], y=[-384, -226], z=[189, 254] => glTF x=[-652,-470], y=[189,254], z=[226,384]
    mantle_mat_idx = next(
        i for i, m in enumerate(g["materials"])
        if m.get("extras", {}).get("name") == "mantle_on"
    )
    world_nd = next(nd for nd in g["nodes"] if nd.get("name") == "shp_col_world")

    x0, x1 = -652.0, -470.0
    y0, y1 = 189.0, 254.0
    z0, z1 = 226.0, 384.0
    quads = [
        ((-1, 0, 0), [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)]),
        (( 1, 0, 0), [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)]),
        ((0, -1, 0), [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)]),
        ((0,  1, 0), [(x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0)]),
        ((0, 0, -1), [(x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0)]),
        ((0, 0,  1), [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]),
    ]
    m_pos, m_nrm, m_uv, m_idx = [], [], [], []
    for nrm, vs in quads:
        base = len(m_pos)
        m_pos.extend(vs)
        m_nrm.extend([nrm] * 4)
        m_uv.extend([(0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0)])
        m_idx.extend([base, base + 1, base + 2, base, base + 2, base + 3])
    m_pos = np.array(m_pos, np.float32)
    m_nrm = np.array(m_nrm, np.float32)
    m_uv = np.array(m_uv, np.float32)
    m_idx = np.array(m_idx, np.uint16)

    bv_mp = append_buf(m_pos.tobytes(), 34962)
    bv_mn = append_buf(m_nrm.tobytes(), 34962)
    bv_mu = append_buf(m_uv.tobytes(), 34962)
    bv_mi = append_buf(m_idx.tobytes(), 34963)

    acc_mp = len(g["accessors"])
    g["accessors"].append({
        "bufferView": bv_mp, "componentType": 5126, "count": len(m_pos), "type": "VEC3",
        "min": m_pos.min(0).astype(float).tolist(), "max": m_pos.max(0).astype(float).tolist(),
    })
    acc_mn = len(g["accessors"])
    g["accessors"].append({"bufferView": bv_mn, "componentType": 5126, "count": len(m_nrm), "type": "VEC3"})
    acc_mu = len(g["accessors"])
    g["accessors"].append({"bufferView": bv_mu, "componentType": 5126, "count": len(m_uv), "type": "VEC2"})
    acc_mi = len(g["accessors"])
    g["accessors"].append({"bufferView": bv_mi, "componentType": 5123, "count": len(m_idx), "type": "SCALAR"})

    m_mesh = len(g["meshes"])
    g["meshes"].append({
        "name": "mantle_vehicle_80s_hatch1_yeldest_0186",
        "primitives": [{
            "attributes": {"POSITION": acc_mp, "NORMAL": acc_mn, "TEXCOORD_0": acc_mu},
            "indices": acc_mi,
            "material": mantle_mat_idx,
        }],
    })
    m_node = len(g["nodes"])
    g["nodes"].append({
        "name": "mantle_vehicle_80s_hatch1_yeldest_0186",
        "mesh": m_mesh,
        "extras": {"model": "terrain"},
    })
    world_nd.setdefault("children", []).append(m_node)
    print("Added yellow-car mantle_on terrain node")

    # 4. Coplanar-normal sharp-edge splitter across ALL terrain primitives
    # Collect all terrain primitives and group triangle corners by quantized position
    prim_data = []  # list of (prim_dict, pos, nrm, uv, tri_idx, tri_normals, tri_centroids, new_pos_per_corner)
    pos_groups = {}  # key -> list of (pdi, tri_i, corner_k, n_t, c_t, orig_p)

    for ni, nd in enumerate(g["nodes"]):
        if nd.get("extras", {}).get("model") != "terrain" or "mesh" not in nd:
            continue
        for prim in g["meshes"][nd["mesh"]]["primitives"]:
            pos = read_acc(prim["attributes"]["POSITION"]).astype(np.float64)
            nrm = read_acc(prim["attributes"]["NORMAL"]).astype(np.float64) if "NORMAL" in prim["attributes"] else None
            uv = read_acc(prim["attributes"]["TEXCOORD_0"]).astype(np.float64) if "TEXCOORD_0" in prim["attributes"] else None
            idx = read_acc(prim["indices"]).reshape(-1, 3)

            V = pos[idx]  # (T, 3, 3)
            tn = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0])
            tl = np.linalg.norm(tn, axis=1, keepdims=True)
            tn = np.divide(tn, np.maximum(tl, 1e-12))
            tc = V.mean(axis=1)

            pdi = len(prim_data)
            new_pos = V.copy()
            prim_data.append([prim, pos, nrm, uv, idx, tn, tc, new_pos])

            for ti in range(len(idx)):
                if tl[ti, 0] < 1e-9:
                    continue
                n_t = tn[ti]
                c_t = tc[ti]
                for ck in range(3):
                    p = V[ti, ck]
                    key = (int(round(p[0] * 100.0)), int(round(p[1] * 100.0)), int(round(p[2] * 100.0)))
                    pos_groups.setdefault(key, []).append((pdi, ti, ck, n_t, c_t, p))

    split_keys = 0
    for key, refs in pos_groups.items():
        if len(refs) < 2:
            continue
        clusters = []  # each: [rep_normal, list_of_refs]
        for ref in refs:
            n_t = ref[3]
            placed = False
            for cl in clusters:
                if float(np.dot(n_t, cl[0])) >= DOT_COPLANAR:
                    cl[1].append(ref)
                    placed = True
                    break
            if not placed:
                clusters.append([n_t, [ref]])
        if len(clusters) < 2:
            continue
        split_keys += 1
        for _, grp in clusters:
            n_g = np.mean([r[3] for r in grp], axis=0)
            nl = float(np.linalg.norm(n_g))
            if nl > 1e-9:
                n_g /= nl
            d_raw = np.mean([r[4] - r[5] for r in grp], axis=0)
            d = d_raw - float(np.dot(d_raw, n_g)) * n_g
            dl = float(np.linalg.norm(d))
            if dl < 1e-9:
                dl_raw = float(np.linalg.norm(d_raw))
                d = d_raw / dl_raw if dl_raw > 1e-9 else np.zeros(3)
            else:
                d /= dl
            offset = SPLIT_EPS * d
            for pdi, ti, ck, _, _, orig_p in grp:
                prim_data[pdi][7][ti, ck] = orig_p + offset

    print(f"Sharp-edge splitter: {split_keys} / {len(pos_groups)} terrain vertex positions split")

    # Rebuild each terrain primitive with clean deduplicated (new_pos, uv) vertices
    for prim, pos, nrm, uv, idx, tn, tc, new_pos in prim_data:
        vmap = {}
        out_p, out_n, out_u, out_i = [], [], [], []
        for ti in range(len(idx)):
            for ck in range(3):
                vi = int(idx[ti, ck])
                np_co = new_pos[ti, ck]
                uv_co = tuple(uv[vi].tolist()) if uv is not None else (0.0, 0.0)
                n_co = tuple(nrm[vi].tolist()) if nrm is not None else tuple(tn[ti].tolist())
                vkey = (
                    int(round(np_co[0] * 10000.0)),
                    int(round(np_co[1] * 10000.0)),
                    int(round(np_co[2] * 10000.0)),
                    int(round(uv_co[0] * 10000.0)),
                    int(round(uv_co[1] * 10000.0)),
                )
                nid = vmap.get(vkey)
                if nid is None:
                    nid = len(out_p)
                    vmap[vkey] = nid
                    out_p.append(np_co)
                    out_n.append(n_co)
                    out_u.append(uv_co)
                out_i.append(nid)
        assert len(out_p) <= 65535, f"Primitive vertex count > 65535: {len(out_p)}"
        p_arr = np.array(out_p, np.float32)
        n_arr = np.array(out_n, np.float32)
        u_arr = np.array(out_u, np.float32)
        i_arr = np.array(out_i, np.uint16)

        bv_p = append_buf(p_arr.tobytes(), 34962)
        bv_n = append_buf(n_arr.tobytes(), 34962)
        bv_u = append_buf(u_arr.tobytes(), 34962)
        bv_i = append_buf(i_arr.tobytes(), 34963)

        acc_p = len(g["accessors"])
        g["accessors"].append({
            "bufferView": bv_p, "componentType": 5126, "count": len(p_arr), "type": "VEC3",
            "min": p_arr.min(0).astype(float).tolist(), "max": p_arr.max(0).astype(float).tolist(),
        })
        acc_n = len(g["accessors"])
        g["accessors"].append({"bufferView": bv_n, "componentType": 5126, "count": len(n_arr), "type": "VEC3"})
        acc_u = len(g["accessors"])
        g["accessors"].append({"bufferView": bv_u, "componentType": 5126, "count": len(u_arr), "type": "VEC2"})
        acc_i = len(g["accessors"])
        g["accessors"].append({"bufferView": bv_i, "componentType": 5123, "count": len(i_arr), "type": "SCALAR"})

        prim["attributes"] = {"POSITION": acc_p, "NORMAL": acc_n, "TEXCOORD_0": acc_u}
        prim["indices"] = acc_i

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
    assert candidates, "clipMap_t not found"
    return candidates[-1]


def verify_clipmap(ff_bytes):
    raw, _ = t6ff.unpack(ff_bytes, MAP)
    s = find_clipmap_offset(raw)
    num_mats = struct.unpack_from("<I", raw, s - 316)[0]
    num_sides = struct.unpack_from("<I", raw, s - 308)[0]
    num_lbn = struct.unpack_from("<I", raw, s - 300)[0]
    bvert_cnt = struct.unpack_from("<I", raw, s - 284)[0]
    nuinds = struct.unpack_from("<I", raw, s - 276)[0]
    num_brushes = struct.unpack_from("<I", raw, s - 268)[0]
    num_nodes = struct.unpack_from("<I", raw, s - 240)[0]
    num_leafs = struct.unpack_from("<I", raw, s - 232)[0]
    vert_cnt = struct.unpack_from("<I", raw, s - 224)[0]
    tri_cnt = struct.unpack_from("<I", raw, s - 216)[0]
    part_cnt = struct.unpack_from("<I", raw, s - 204)[0]

    p = raw.index(b"\x00", s) + 1
    p += num_mats * 12
    for _ in range(num_mats):
        p = raw.index(b"\x00", p) + 1
    p += num_sides * 12 + num_sides * 20
    lbns = [struct.unpack_from("<BBhIIII", raw, p + i * 20) for i in range(num_lbn)]
    p += num_lbn * 20
    for _, _, cnt, _, u0, _, _ in lbns:
        if cnt > 0 and u0 == 0xFFFFFFFF:
            p += cnt * 2
    p += bvert_cnt * 12
    uinds = np.frombuffer(raw, np.uint16, nuinds, p)
    p += nuinds * 2 + num_brushes * 96
    nodes = [struct.unpack_from("<Ihh", raw, p + i * 8) for i in range(num_nodes)]
    p += num_nodes * 8
    p += sum(1 for ptr, _, _ in nodes if ptr == 0xFFFFFFFF) * 20
    p += num_leafs * 44
    verts = np.frombuffer(raw, np.float32, vert_cnt * 3, p).reshape(-1, 3)
    p += vert_cnt * 12
    tris = np.frombuffer(raw, np.uint16, tri_cnt * 3, p).reshape(-1, 3)
    p += tri_cnt * 6
    p += ((tri_cnt * 3 + 31) // 32) * 4
    parts = np.frombuffer(raw, np.uint32, part_cnt * 4, p).reshape(-1, 4)

    vols = []
    for pi in range(len(parts)):
        tc, ft, nu, fi = parts[pi]
        if nu == 4:
            pts = verts[uinds[fi:fi + 4]]
            vol = abs(float(np.dot(pts[1] - pts[0], np.cross(pts[2] - pts[0], pts[3] - pts[0])))) / 6.0
            area = 0.0
            for ti in range(ft, ft + tc):
                tv = verts[tris[ti]]
                area += 0.5 * float(np.linalg.norm(np.cross(tv[1] - tv[0], tv[2] - tv[0])))
            thick = 3.0 * vol / max(area, 1e-6)
            vols.append((vol, thick, int(pi)))
    gt100 = [v for v in vols if v[0] > 100.0]
    gt1 = [v for v in vols if v[0] > 1.0]
    max_vol = max((v[0] for v in vols), default=0.0)
    max_thick = max((v[1] for v in vols), default=0.0)
    print(
        f"clipMap verify: numBrushes={num_brushes}, vertCount={vert_cnt}, triCount={tri_cnt}, "
        f"partitions={part_cnt}, 4vert_parts={len(vols)}, vol>100={len(gt100)}, vol>1={len(gt1)}, "
        f"max_vol={max_vol:.4f}, max_thick={max_thick:.5f} in"
    )
    if gt100:
        for vol, thick, pi in sorted(gt100, reverse=True)[:10]:
            print(f"  part[{pi}] vol={vol:.2f} thick={thick:.5f} in")
    assert num_brushes == 1515, f"Expected 1515 brushes, got {num_brushes}"
    assert vert_cnt < 65535, f"vertCount >= 65535: {vert_cnt}"
    assert max_thick <= 0.1, f"Phantom tetrahedron thickness > 0.1 in: {max_thick}"
    assert max_vol <= 300.0, f"Phantom tetrahedron vol > 300: {max_vol}"


def main():
    mod_dir = os.path.join(PLUT_MODS, MOD_NAME)
    assert not os.path.exists(mod_dir), f"Refusing to overwrite existing mod folder: {mod_dir}"

    shutil.rmtree(T5_DIR, ignore_errors=True)
    raw_dir = os.path.join(T5_DIR, "zone_raw", MAP)
    os.makedirs(os.path.join(raw_dir, "bsp"), exist_ok=True)
    os.makedirs(os.path.join(raw_dir, "maps", "mp"), exist_ok=True)
    os.makedirs(os.path.join(T5_DIR, "zone_source"), exist_ok=True)

    gsc_path = os.path.join(T5_DIR, "mp_shipment_t5.gsc")
    with open(gsc_path, "w", encoding="ascii", newline="\n") as f:
        f.write(T5_GSC)
    r = run_cmd([sys.executable, os.path.join(MODTOOLS, "gsc_check.py"), gsc_path], T5_DIR)
    assert r.returncode == 0, "gsc_check.py failed"

    for sub in ("materials", "images", "clientscripts"):
        shutil.copytree(os.path.join(LINK_RAW, sub), os.path.join(raw_dir, sub))
    shutil.copy2(os.path.join(LINK_RAW, "bsp", "map_gfx.glb"), os.path.join(raw_dir, "bsp", "map_gfx.glb"))
    build_col_glb(
        os.path.join(LINK_RAW, "bsp", "map_col.glb"),
        os.path.join(raw_dir, "bsp", "map_col.glb"),
    )
    shutil.copy2(gsc_path, os.path.join(raw_dir, "maps", "mp", MAP + ".gsc"))
    for suf in ("_amb", "_fx"):
        shutil.copy2(
            os.path.join(LINK_RAW, "maps", "mp", MAP + suf + ".gsc"),
            os.path.join(raw_dir, "maps", "mp", MAP + suf + ".gsc"),
        )
    with open(os.path.join(T5_DIR, "zone_source", MAP + ".zone"), "w", newline="\n") as f:
        f.write(">game,t6\n>map,mp\n")

    loads = []
    for z in ("mp_studio.ff", "mp_raid.ff", "common_mp.ff"):
        loads += ["--load", os.path.join(BO2, "zone", "all", z)]
    r = run_cmd([os.path.join(BSP, "Linker.exe")] + loads + [MAP], T5_DIR, os.path.join(T5_DIR, "link.log"))
    assert r.returncode == 0, "Linker failed for t5"

    ff_path = os.path.join(T5_DIR, "zone_out", MAP, MAP + ".ff")
    assert os.path.isfile(ff_path)
    r = run_cmd([os.path.join(OAT, "Unlinker.exe"), "--no-color", "--list", ff_path],
                T5_DIR, os.path.join(T5_DIR, "unlinker.log"))
    assert r.returncode == 0, "Unlinker failed for t5"
    assert "clipmap, maps/mp/mp_shipment.d3dbsp" in r.stdout
    assert "gfxworld, maps/mp/mp_shipment.d3dbsp" in r.stdout

    verify_clipmap(open(ff_path, "rb").read())

    os.makedirs(mod_dir)
    shutil.copy2(ff_path, os.path.join(mod_dir, MAP + ".ff"))
    shutil.copy2(os.path.join(DIST, "mod.ff"), os.path.join(mod_dir, "mod.ff"))
    shutil.copy2(os.path.join(DIST, "mod.iwd"), os.path.join(mod_dir, "mod.iwd"))
    with open(os.path.join(mod_dir, "mod.json"), "w", newline="\n", encoding="utf-8") as f:
        json.dump({
            "name": MOD_NAME,
            "author": "MapPort",
            "version": "0.5-t5",
            "description": "Shipment t5: sharp-edge split (0 phantom tets), open red tunnels, car mantle",
        }, f, indent=2)
        f.write("\n")
    print(f"INSTALLED {MOD_NAME} -> {mod_dir}")


if __name__ == "__main__":
    main()
