# MapPort Shipment: assemble link\ (zone_raw + zone_source), run the BSP Linker,
# read the result back with Unlinker --list, and build the mod shell (mod.ff + mod.iwd).
# v0.2: sky cube images/materials, sun intensity fix, own map gsc, mod.ff with vision file,
# minimap (compass_map_mp_shipment) and loadscreen (loadscreen_mp_shipment) materials.
# usage: python -I link_map.py            (does not install anything)
import json, math, os, re, shutil, struct, subprocess, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.dirname(HERE)
MAPPORT = os.path.dirname(os.path.dirname(W))
MODTOOLS = os.path.dirname(MAPPORT)
sys.path.insert(0, MODTOOLS)
import paths
BO2 = paths.GAME
BSP = os.path.join(MAPPORT, "tools", "OAT_BSP_2.0")
OAT = paths.OAT_341
MAP = "mp_shipment"
VERSION = "0.8"
LINK = os.path.join(W, "link")
RAW = os.path.join(LINK, "zone_raw", MAP)
TEX = os.path.join(W, "build", "zone_raw", MAP)
GEO = os.path.join(W, "geo")
ART = os.path.join(W, "build", "art")              # run_v02.py renders (DDS)
SCRIPTS = os.path.join(MAPPORT, "work", "m1b_box", "zone_raw", "mp_mapport_box")
MYSCRIPTS = os.path.join(W, "scripts")             # mp_shipment.gsc, vision/mp_shipment.vision
OUT = os.environ.get("LINK_OUT") or os.path.join(W, "dist")
SUN_INTENSITY = 1.0                                # BO2 sun range 0..32 (v0.1 3415, v0.2 2: shadow sides too dark far away)
SKY_FACES = ["px", "nx", "py", "ny", "pz", "nz"]
# v0.4: the stock lit world techsets take ambient + far sun visibility from the lightmap, which the
# BSP Linker does not write (v0.3 in game: shadow sides and distant buildings pure black). Unlit
# techsets output colorMap x vertex colour x scaleRGB, so the baked vertex colour is the lighting.
UNLIT_WORLD = True
# v0.9 (2026-12-05): opaque world surfaces use mc_sw4_3d_phong_bakedlighting (vertex colour = ambient, sun term x sun
# shadow map) so dynamic entities cast shadows on them; alphatest / blend stay unlit. Needs common_mp.ff (already loaded).
SHADOW_RECV = os.environ.get("SHADOW_RECV", "0") == "1"
BAKED_INTENSITY = float(os.environ.get("BAKED_INTENSITY", "0.6"))
SHADOW_MODE = os.environ.get("SHADOW_MODE", "baked")   # baked = mc_sw4 bakedlighting, lit = original mc_lit_sm_r0c0, wpc = wpc_lit_sm_r0c0 (world lightmap techset)
NO_CAST_PREFIXES = tuple(x for x in os.environ.get("NO_CAST", "").split(",") if x)
# v0.9-shadow10: the Cycles-baked vertex colours of the container door plates carry the sun shadows of the rods / hinges.
# The plates are low-poly (about 120 vertices per door), so the baked shadow edges interpolate into wide diagonal streaks,
# which the lit techset (vertex colour squared) makes obvious. The engine now does the sun shadows itself: flatten the baked
# colour with a spatial median filter (radius FLATTEN_RADIUS units, same primitive): thin shadow stripes vanish, large-scale shading stays.
FLATTEN_RADIUS = float(os.environ.get("FLATTEN_RADIUS", "48"))
FLATTEN_COLOR_MATS = tuple("gfx:shp/" + x for x in os.environ.get(
    "FLATTEN_MATS", "me_cargocontainerblue_ext_door,me_cargocontainergreen_ext_door,me_cargocontainerwhite_ext_door,me_cargocontainer_exteriordoor").split(",") if x)
SHADOW_KEEP = set()          # glb material names that stay lit
UNLIT_TPL = {"r": "unlit.json", "t": "unlit_alphatest.json", "b": "unlit_blend.json"}
EXTRA_LOADS = ["mp_raid.ff", "common_mp.ff"]       # wpc_unlit_blend (mp_raid), mc_unlit_alphatest (common_mp)
ART_IMAGES = ["shp_sky_" + f for f in SKY_FACES] + ["compass_map_mp_shipment", "loadscreen_mp_shipment", "cubem1"]
# cubem1 = neutral sky / horizon / ground cube map (build\art\cubem1.dds, 16x16 RGBA8). The Linker writes the world reflection probe
# as ",$black" (a 2D 1x1 image bound to a TextureCube slot -> black metal on gold / diamond camos). lightgrid_patch.py renames that
# reference to ",cubem1" (same length) and the image asset lives in mod.ff (shell below) / the merged WeaponForge mod.ff.


def run(cmd, cwd, log):
    print(">", " ".join(cmd))
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, errors="replace")
    open(log, "w", encoding="utf-8").write(r.stdout + r.stderr)
    print("  rc", r.returncode, "log", log)
    return r


def glb_fix(src, dst):
    """Blender writes COLOR_0 as normalized ubyte; the BSP Linker only accepts float. Rewrite those
    accessors as float VEC4 data appended to the binary chunk. Also set the sun intensity."""
    import struct
    b = open(src, "rb").read()
    jl = struct.unpack_from("<I", b, 12)[0]
    g = json.loads(b[20:20 + jl])
    bin_off = 20 + jl
    bl = struct.unpack_from("<I", b, bin_off)[0]
    bin_data = bytearray(b[bin_off + 8:bin_off + 8 + bl])
    for lt in g.get("extensions", {}).get("KHR_lights_punctual", {}).get("lights", []):
        lt["intensity"] = SUN_INTENSITY
        lt["extras"] = {"intensity": "%g" % SUN_INTENSITY}
    if UNLIT_WORLD:
        for nd in g.get("nodes", []):
            ex = nd.get("extras", {})
            if ex.get("type", "").startswith("lit_"):
                keep = False
                if SHADOW_RECV and "mesh" in nd:
                    mats = {g["materials"][p["material"]]["name"] for p in g["meshes"][nd["mesh"]]["primitives"]}
                    keep = bool(mats) and mats <= SHADOW_KEEP
                if not keep:
                    ex["type"] = "emissive_" + ex["type"][4:]
    done = {}
    n = 0
    for m in g.get("meshes", []):
        for p in m["primitives"]:
            ai = p["attributes"].get("COLOR_0")
            if ai is None:
                continue
            if ai in done:
                p["attributes"]["COLOR_0"] = done[ai]
                continue
            acc = g["accessors"][ai]
            if acc["componentType"] == 5126:
                continue
            assert acc["componentType"] in (5121, 5123), acc
            ncomp = {"VEC3": 3, "VEC4": 4}[acc["type"]]
            bv = g["bufferViews"][acc["bufferView"]]
            csize = 1 if acc["componentType"] == 5121 else 2
            stride = bv.get("byteStride", csize * ncomp)
            base = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
            mx = 255.0 if csize == 1 else 65535.0
            fmt = "<%d%s" % (ncomp, "B" if csize == 1 else "H")
            out = bytearray()
            for i in range(acc["count"]):
                vals = struct.unpack_from(fmt, bin_data, base + i * stride)
                vals = [v / mx for v in vals] + ([1.0] if ncomp == 3 else [])
                out += struct.pack("<4f", *vals)
            while len(bin_data) % 4:
                bin_data.append(0)
            g["bufferViews"].append({"buffer": 0, "byteOffset": len(bin_data), "byteLength": len(out),
                                     "target": 34962})
            bin_data += out
            g["accessors"].append({"bufferView": len(g["bufferViews"]) - 1, "componentType": 5126,
                                   "count": acc["count"], "type": "VEC4"})
            done[ai] = len(g["accessors"]) - 1
            p["attributes"]["COLOR_0"] = done[ai]
            n += 1
    flat = 0
    if SHADOW_RECV and FLATTEN_COLOR_MATS:
        def read_acc(ai, ncomp_out=None):
            acc = g["accessors"][ai]
            bv = g["bufferViews"][acc["bufferView"]]
            ct = acc["componentType"]
            ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[acc["type"]]
            csize = {5121: 1, 5123: 2, 5125: 4, 5126: 4}[ct]
            fmt = {5121: "B", 5123: "H", 5125: "I", 5126: "f"}[ct]
            stride = bv.get("byteStride", csize * ncomp)
            base = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
            return [struct.unpack_from("<%d%s" % (ncomp, fmt), bin_data, base + i * stride) for i in range(acc["count"])]
        for m in g.get("meshes", []):
            for p in m["primitives"]:
                if g["materials"][p["material"]]["name"] not in FLATTEN_COLOR_MATS or "COLOR_0" not in p["attributes"]:
                    continue
                cols = read_acc(p["attributes"]["COLOR_0"])
                pos = read_acc(p["attributes"]["POSITION"])
                R = FLATTEN_RADIUS
                cell = {}
                for v, q in enumerate(pos):
                    cell.setdefault((int(q[0] // R), int(q[1] // R), int(q[2] // R)), []).append(v)
                newc = list(cols)
                for v, q in enumerate(pos):
                    cx, cy, cz = int(q[0] // R), int(q[1] // R), int(q[2] // R)
                    near = []
                    for dx in (-1, 0, 1):
                        for dy in (-1, 0, 1):
                            for dz in (-1, 0, 1):
                                for u in cell.get((cx + dx, cy + dy, cz + dz), ()):
                                    d2 = (pos[u][0] - q[0]) ** 2 + (pos[u][1] - q[1]) ** 2 + (pos[u][2] - q[2]) ** 2
                                    if d2 <= R * R:
                                        near.append(u)
                    med = []
                    for ch in range(3):
                        arr = sorted(cols[u][ch] for u in near)
                        med.append(arr[len(arr) // 2])
                    newc[v] = (med[0], med[1], med[2], cols[v][3])
                flat += 1
                out = b"".join(struct.pack("<4f", *c) for c in newc)
                while len(bin_data) % 4:
                    bin_data.append(0)
                g["bufferViews"].append({"buffer": 0, "byteOffset": len(bin_data), "byteLength": len(out), "target": 34962})
                bin_data += out
                g["accessors"].append({"bufferView": len(g["bufferViews"]) - 1, "componentType": 5126,
                                       "count": len(newc), "type": "VEC4"})
                p["attributes"]["COLOR_0"] = len(g["accessors"]) - 1
        print("  median-filtered baked colour (radius %g) on %d door primitives" % (FLATTEN_RADIUS, flat))
    g["buffers"][0]["byteLength"] = len(bin_data)
    js = json.dumps(g, separators=(",", ":")).encode()
    while len(js) % 4:
        js += b" "
    while len(bin_data) % 4:
        bin_data.append(0)
    total = 12 + 8 + len(js) + 8 + len(bin_data)
    with open(dst, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, total))
        f.write(struct.pack("<I4s", len(js), b"JSON") + js)
        f.write(struct.pack("<I4s", len(bin_data), b"BIN\0") + bin_data)
    print("  %s: %d COLOR_0 accessors -> float" % (os.path.basename(dst), n))


def split_terrain_sharp_edges(src, dst, dot_coplanar=0.999999, eps=0.1):
    """Split shared vertices at non-coplanar terrain creases so LJW Linker never merges
    triangles across sharp angles into phantom 4-vertex CollisionPartition convex hulls."""
    b = open(src, "rb").read()
    jl = struct.unpack_from("<I", b, 12)[0]
    g = json.loads(b[20:20 + jl])
    bin_off = 20 + jl
    bl = struct.unpack_from("<I", b, bin_off)[0]
    bin_data = bytearray(b[bin_off + 8:bin_off + 8 + bl])

    def read_acc(ai):
        a = g["accessors"][ai]
        bv = g["bufferViews"][a["bufferView"]]
        ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        c = {5126: "f", 5125: "I", 5123: "H"}[a["componentType"]]
        sz = 4 if c in ("f", "I") else 2
        stride = bv.get("byteStride", sz * ncomp)
        base = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        fmt = "<%d%s" % (ncomp, c)
        if ncomp == 1:
            return [struct.unpack_from(fmt, bin_data, base + i * stride)[0] for i in range(a["count"])]
        return [struct.unpack_from(fmt, bin_data, base + i * stride) for i in range(a["count"])]

    def append_buf(raw_bytes, target):
        while len(bin_data) % 4:
            bin_data.append(0)
        off = len(bin_data)
        bin_data.extend(raw_bytes)
        g["bufferViews"].append({
            "buffer": 0, "byteOffset": off, "byteLength": len(raw_bytes), "target": target
        })
        return len(g["bufferViews"]) - 1

    def vsub(a, b):
        return (a[0] - b[0], a[1] - b[1], a[2] - b[2])

    def vdot(a, b):
        return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]

    def vcross(a, b):
        return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])

    def vlen(a):
        return math.sqrt(vdot(a, a))

    prim_data = []
    pos_groups = {}
    for nd in g.get("nodes", []):
        if nd.get("extras", {}).get("model") != "terrain" or "mesh" not in nd:
            continue
        for prim in g["meshes"][nd["mesh"]]["primitives"]:
            pos = read_acc(prim["attributes"]["POSITION"])
            nrm = read_acc(prim["attributes"]["NORMAL"]) if "NORMAL" in prim["attributes"] else None
            uv = read_acc(prim["attributes"]["TEXCOORD_0"]) if "TEXCOORD_0" in prim["attributes"] else None
            idx_flat = read_acc(prim["indices"])
            tris = [(idx_flat[k], idx_flat[k + 1], idx_flat[k + 2]) for k in range(0, len(idx_flat), 3)]
            pdi = len(prim_data)
            tn = []
            new_pos = []
            for ti, (i0, i1, i2) in enumerate(tris):
                p0, p1, p2 = pos[i0], pos[i1], pos[i2]
                new_pos.append([p0, p1, p2])
                cr = vcross(vsub(p1, p0), vsub(p2, p0))
                L = vlen(cr)
                if L < 1e-9:
                    tn.append((0.0, 0.0, 1.0))
                    continue
                n_t = (cr[0] / L, cr[1] / L, cr[2] / L)
                tn.append(n_t)
                c_t = ((p0[0] + p1[0] + p2[0]) / 3.0, (p0[1] + p1[1] + p2[1]) / 3.0, (p0[2] + p1[2] + p2[2]) / 3.0)
                for ck, p in enumerate((p0, p1, p2)):
                    key = (round(p[0] * 100.0), round(p[1] * 100.0), round(p[2] * 100.0))
                    pos_groups.setdefault(key, []).append((pdi, ti, ck, n_t, c_t, p))
            prim_data.append([prim, pos, nrm, uv, tris, tn, new_pos])

    split_keys = 0
    for refs in pos_groups.values():
        if len(refs) < 2:
            continue
        clusters = []
        for ref in refs:
            n_t = ref[3]
            for cl in clusters:
                if vdot(n_t, cl[0]) >= dot_coplanar:
                    cl[1].append(ref)
                    break
            else:
                clusters.append([n_t, [ref]])
        if len(clusters) < 2:
            continue
        split_keys += 1
        for _, grp in clusters:
            m = float(len(grp))
            nx = sum(r[3][0] for r in grp) / m
            ny = sum(r[3][1] for r in grp) / m
            nz = sum(r[3][2] for r in grp) / m
            nl = math.sqrt(nx * nx + ny * ny + nz * nz)
            n_g = (nx / nl, ny / nl, nz / nl) if nl > 1e-9 else (0.0, 0.0, 1.0)
            dx = sum(r[4][0] - r[5][0] for r in grp) / m
            dy = sum(r[4][1] - r[5][1] for r in grp) / m
            dz = sum(r[4][2] - r[5][2] for r in grp) / m
            proj = dx * n_g[0] + dy * n_g[1] + dz * n_g[2]
            ox, oy, oz = dx - proj * n_g[0], dy - proj * n_g[1], dz - proj * n_g[2]
            ol = math.sqrt(ox * ox + oy * oy + oz * oz)
            if ol < 1e-9:
                ol_raw = math.sqrt(dx * dx + dy * dy + dz * dz)
                ox, oy, oz = (dx / ol_raw, dy / ol_raw, dz / ol_raw) if ol_raw > 1e-9 else (0.0, 0.0, 0.0)
            else:
                ox, oy, oz = ox / ol, oy / ol, oz / ol
            sx, sy, sz = eps * ox, eps * oy, eps * oz
            for pdi, ti, ck, _, _, p in grp:
                prim_data[pdi][6][ti][ck] = (p[0] + sx, p[1] + sy, p[2] + sz)

    for prim, pos, nrm, uv, tris, tn, new_pos in prim_data:
        vmap = {}
        out_p, out_n, out_u, out_i = bytearray(), bytearray(), bytearray(), bytearray()
        vcnt = 0
        for ti, (i0, i1, i2) in enumerate(tris):
            for ck, vi in enumerate((i0, i1, i2)):
                np_co = new_pos[ti][ck]
                uv_co = uv[vi] if uv is not None else (0.0, 0.0)
                n_co = nrm[vi] if nrm is not None else tn[ti]
                vkey = (
                    round(np_co[0] * 10000.0), round(np_co[1] * 10000.0), round(np_co[2] * 10000.0),
                    round(uv_co[0] * 10000.0), round(uv_co[1] * 10000.0),
                )
                nid = vmap.get(vkey)
                if nid is None:
                    nid = vcnt
                    vmap[vkey] = nid
                    out_p += struct.pack("<3f", *np_co)
                    out_n += struct.pack("<3f", *n_co)
                    out_u += struct.pack("<2f", *uv_co)
                    vcnt += 1
                out_i += struct.pack("<H", nid)
        assert vcnt <= 65535, f"Terrain primitive verts > 65535: {vcnt}"
        p_vals = [struct.unpack_from("<3f", out_p, k * 12) for k in range(vcnt)]
        pmin = [min(v[a] for v in p_vals) for a in range(3)] if p_vals else [0.0, 0.0, 0.0]
        pmax = [max(v[a] for v in p_vals) for a in range(3)] if p_vals else [0.0, 0.0, 0.0]

        bv_p = append_buf(out_p, 34962)
        bv_n = append_buf(out_n, 34962)
        bv_u = append_buf(out_u, 34962)
        bv_i = append_buf(out_i, 34963)
        acc_p = len(g["accessors"])
        g["accessors"].append({"bufferView": bv_p, "componentType": 5126, "count": vcnt, "type": "VEC3",
                               "min": pmin, "max": pmax})
        acc_n = len(g["accessors"])
        g["accessors"].append({"bufferView": bv_n, "componentType": 5126, "count": vcnt, "type": "VEC3"})
        acc_u = len(g["accessors"])
        g["accessors"].append({"bufferView": bv_u, "componentType": 5126, "count": vcnt, "type": "VEC2"})
        acc_i = len(g["accessors"])
        g["accessors"].append({"bufferView": bv_i, "componentType": 5123, "count": len(tris) * 3, "type": "SCALAR"})
        prim["attributes"] = {"POSITION": acc_p, "NORMAL": acc_n, "TEXCOORD_0": acc_u}
        prim["indices"] = acc_i

    g["buffers"][0]["byteLength"] = len(bin_data)
    js = json.dumps(g, separators=(",", ":")).encode()
    while len(js) % 4:
        js += b" "
    while len(bin_data) % 4:
        bin_data.append(0)
    total = 12 + 8 + len(js) + 8 + len(bin_data)
    with open(dst, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, total))
        f.write(struct.pack("<I4s", len(js), b"JSON") + js)
        f.write(struct.pack("<I4s", len(bin_data), b"BIN\0") + bin_data)
    print("  %s: sharp-edge split %d / %d terrain vertex positions" % (os.path.basename(dst), split_keys, len(pos_groups)))


def verify_clipmap(ff_path):
    """Offline check of compiled clipMap: ensure vertCount < 65535 and 0 phantom tetrahedra."""
    sys.path.insert(0, os.path.join(paths.TOOLS, "CharForge"))
    import t6ff
    raw, _ = t6ff.unpack(open(ff_path, "rb").read(), MAP)
    needle = b"maps/mp/mp_shipment.d3dbsp\x00"
    pos, cands = 0, []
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
                cands.append(s)
        pos = s + 1
    assert cands, "clipMap_t not found in compiled ff"
    s = cands[-1]
    num_mats, _, num_sides, _, num_lbn, _, _, _, bvert_cnt, _, nuinds, _, num_brushes = struct.unpack_from("<13I", raw, s - 316)
    num_nodes, _, num_leafs, _, vert_cnt, _, tri_cnt, _, _, part_cnt = struct.unpack_from("<10I", raw, s - 240)
    num_submodels = struct.unpack_from("<I", raw, s - 188)[0]
    p = raw.index(b"\x00", s) + 1
    mat_recs = [struct.unpack_from("<III", raw, p + i * 12) for i in range(num_mats)]
    p += num_mats * 12
    mat_names = []
    for _ in range(num_mats):
        e = raw.index(b"\x00", p)
        mat_names.append(raw[p:e].decode("latin-1", errors="replace"))
        p = e + 1
    p += num_sides * 12 + num_sides * 20
    lbns = [struct.unpack_from("<BBhIIII", raw, p + i * 20) for i in range(num_lbn)]
    p += num_lbn * 20
    for _, _, cnt, _, u0, _, _ in lbns:
        if cnt > 0 and u0 == 0xFFFFFFFF:
            p += cnt * 2
    p += bvert_cnt * 12
    uinds = struct.unpack_from("<%dH" % nuinds, raw, p)
    p += nuinds * 2 + num_brushes * 96
    nodes = [struct.unpack_from("<Ihh", raw, p + i * 8) for i in range(num_nodes)]
    p += num_nodes * 8 + sum(1 for ptr, _, _ in nodes if ptr == 0xFFFFFFFF) * 20 + num_leafs * 44
    verts = [struct.unpack_from("<3f", raw, p + i * 12) for i in range(vert_cnt)]
    p += vert_cnt * 12
    tris = [struct.unpack_from("<3H", raw, p + i * 6) for i in range(tri_cnt)]
    p += tri_cnt * 6 + ((tri_cnt * 3 + 31) // 32) * 4
    parts = [struct.unpack_from("<4I", raw, p + i * 16) for i in range(part_cnt)]

    def vsub(a, b):
        return (a[0] - b[0], a[1] - b[1], a[2] - b[2])

    def vcross(a, b):
        return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])

    def vdot(a, b):
        return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]

    max_vol, max_thick = 0.0, 0.0
    for tc, ft, nu, fi in parts:
        if nu == 4:
            p0, p1, p2, p3 = (verts[uinds[fi + k]] for k in range(4))
            vol = abs(vdot(vsub(p1, p0), vcross(vsub(p2, p0), vsub(p3, p0)))) / 6.0
            area = 0.0
            for ti in range(ft, ft + tc):
                a, b, c = (verts[k] for k in tris[ti])
                cr = vcross(vsub(b, a), vsub(c, a))
                area += 0.5 * math.sqrt(vdot(cr, cr))
            thick = 3.0 * vol / max(area, 1e-6)
            if vol > max_vol:
                max_vol = vol
            if thick > max_thick:
                max_thick = thick
    pn_cnt = raw.count(b'"node_pathnode"')
    print("  clipMap verify: brushes=%d verts=%d tris=%d parts=%d submodels=%d max_vol=%.2f max_thick=%.5f in, pathnodes=%d" % (
        num_brushes, vert_cnt, tri_cnt, part_cnt, num_submodels, max_vol, max_thick, pn_cnt))
    for i, nm_s in enumerate(mat_names):
        if "clip_player" in nm_s or nm_s == "trigger":
            print("    clip mat[%d] %s sf=0x%08X cf=0x%08X" % (i, nm_s, mat_recs[i][1], mat_recs[i][2]))
    assert vert_cnt < 65535, f"vertCount >= 65535: {vert_cnt}"
    assert max_thick <= 0.1, f"Phantom tetrahedron thickness > 0.1 in: {max_thick}"
    assert max_vol <= 300.0, f"Phantom tetrahedron vol > 300: {max_vol}"
    assert num_submodels == 2 + 3, f"Expected numSubModels == 5 (*0 world + heli_height_lock + 3 koth_zone_trigger), got {num_submodels}"

    mpos = raw.find(b'"classname" "worldspawn"')
    assert mpos != -1, "worldspawn not found in mapents"
    estart = raw.rfind(b"{", 0, mpos)
    eend = raw.find(b"\x00", mpos)
    ents_str = raw[estart:eend].decode("latin-1", errors="replace")
    ents = [dict(re.findall(r'"([^"]+)"\s+"([^"]*)"', blk)) for blk in re.findall(r"\{([^}]*)\}", ents_str)]
    by_tn = {}
    for e in ents:
        tn = e.get("targetname")
        if tn:
            by_tn.setdefault(tn, []).append(e)
    missing_targets = [(e.get("classname"), e.get("targetname"), e.get("target"))
                       for e in ents if e.get("target") and e.get("target") not in by_tn]
    assert not missing_targets, f"Unresolved targets: {missing_targets[:5]}"

    assert [e.get("classname") for e in by_tn.get("air_support_height", [])] == ["script_struct"], by_tn.get("air_support_height")
    assert [e.get("classname") for e in by_tn.get("qrdrone_height", [])] == ["script_struct"], by_tn.get("qrdrone_height")
    assert [e.get("classname") for e in by_tn.get("remote_mortar_height", [])] == ["script_struct"], by_tn.get("remote_mortar_height")
    hl = [e for e in ents if e.get("classname") == "heli_height_lock"]
    assert len(hl) == 1 and str(hl[0].get("model", "")).startswith("*") and hl[0].get("model") != "*0", f"Bad heli_height_lock: {hl}"
    assert len(by_tn.get("remoteMissileSpawn", [])) == 5
    assert len(by_tn.get("heli_start", [])) == 4
    assert any(e.get("script_noteworthy") == "primary" for e in by_tn["heli_start"])
    assert len(by_tn.get("heli_dest", [])) == 2
    assert len(by_tn.get("heli_loop_start", [])) == 1
    assert len(by_tn.get("heli_gunner_loop_start", [])) == 1
    assert len(by_tn.get("heli_attack_area", [])) == 4
    assert len(by_tn.get("heli_leave", [])) == 4
    assert len(by_tn.get("heli_crash_start", [])) == 1
    wh = by_tn.get("warthog_start", [])
    assert len(wh) == 1 and wh[0].get("classname") == "info_vehicle_node", wh
    dogs = by_tn.get("dog_spawner", [])
    assert len(dogs) == 1 and dogs[0].get("classname") == "actor_enemy_dog_mp", dogs
    assert len(by_tn.get("minimap_corner", [])) == 2
    dog_sp = sum(1 for e in ents if e.get("classname") == "node_pathnode" and e.get("script_noteworthy") == "spawn")
    dog_ex = sum(1 for e in ents if e.get("classname") == "node_pathnode" and e.get("script_noteworthy") == "exit")
    print("  mapents verify: %d ents, 0 broken targets, dog_nodes=(spawn=%d, exit=%d), heli_height_lock=%s" % (
        len(ents), dog_sp, dog_ex, hl[0]))


def to_unlit(path):
    """rewrite a lit world material as its unlit counterpart (colorMap, cull and surface bits kept)"""
    m = json.load(open(path))
    tech = m["techniqueSet"]
    if "_lit_" not in tech:
        return None
    kind = "b" if "_b0" in tech else "t" if "_t0" in tech else "r"
    u = json.load(open(os.path.join(W, "templates", UNLIT_TPL[kind])))
    cm = next(t for t in m["textures"] if t["semantic"] == "colorMap")
    tex = json.loads(json.dumps(next(t for t in u["textures"] if t["semantic"] == "colorMap")))
    tex["image"] = cm["image"]
    tex["samplerState"] = cm["samplerState"]
    u["textures"] = [tex]
    u["constants"] = [{"literal": [1.0, 0.0, 0.0, 1.0], "name": "scaleRGB"}]
    culls = [sb.get("cullFace") for sb in m["stateBits"] if sb.get("cullFace")]
    cull = max(set(culls), key=culls.count) if culls else "back"
    for sb in u["stateBits"]:
        sb["cullFace"] = cull
    for k in ("surfaceFlags", "surfaceTypeBits", "layeredSurfaceTypes"):
        u[k] = m[k]
    if kind == "b":
        u["sortKey"] = m["sortKey"]
    else:
        u["gameFlags"] = ["CASTS_SHADOW"]
    json.dump(u, open(path, "w"), indent=4)
    return kind


def to_bakedlit(path):
    """lit opaque world material -> mc_sw4_3d_phong_bakedlighting (stock common_mp techset, template = stock material)"""
    m = json.load(open(path))
    if m["techniqueSet"].startswith("mc_lit_sm_r0c0") is False:
        return None
    u = json.load(open(os.path.join(W, "templates", "bakedlit.json")))
    cm = next(t for t in m["textures"] if t["semantic"] == "colorMap")
    for t in u["textures"]:
        if t["name"] == "colorMap":
            t["image"] = cm["image"]
            t["samplerState"] = cm["samplerState"]
        elif t["name"] == "SpecularAndGloss":
            t["image"] = "$black"
        # keep the stock flat normal map the template ships with (global_normal_flat_16x16): this shader decodes
        # normals differently from the mc_lit techsets, $identitynormalmap may decode as a tilted normal
    for c in u["constants"]:
        if c["name"] == "BakedLightingIntensity":
            c["literal"] = [BAKED_INTENSITY, 0.0, 0.0, 1.0]
        elif c["name"] in ("SpecularAmount", "ReflectionAmount", "Normal_Detail_Height"):
            c["literal"] = [0.0, 0.0, 0.0, 1.0]
        elif c["name"] == "Normal_Detail_Scale":
            c["literal"] = [1.0, 1.0, 0.0, 1.0]
    culls = [sb.get("cullFace") for sb in m["stateBits"] if sb.get("cullFace")]
    cull = max(set(culls), key=culls.count) if culls else "back"
    for sb in u["stateBits"]:
        if "cullFace" in sb:
            sb["cullFace"] = cull
    for k in ("surfaceFlags", "surfaceTypeBits", "layeredSurfaceTypes", "gameFlags", "contents"):
        u[k] = m[k]
    json.dump(u, open(path, "w"), indent=4)
    return "r"


def main():
    if SHADOW_RECV:
        for f in os.listdir(os.path.join(TEX, "materials", "shp")):
            mm = json.load(open(os.path.join(TEX, "materials", "shp", f)))
            if mm["techniqueSet"].startswith("mc_lit_sm_r0c0") or (
                    SHADOW_MODE == "wpc" and mm["techniqueSet"].startswith("wpc_lit_sm_b0c0")):
                SHADOW_KEEP.add("gfx:shp/" + os.path.splitext(f)[0])
        print("  shadow receivers (bakedlit):", len(SHADOW_KEEP))
    shutil.rmtree(LINK, ignore_errors=True)
    os.makedirs(os.path.join(RAW, "bsp"))
    for f in ("map_gfx.glb", "map_col.glb"):
        dst_glb = os.path.join(RAW, "bsp", f)
        glb_fix(os.path.join(GEO, f), dst_glb)
        if f == "map_col.glb":
            split_terrain_sharp_edges(dst_glb, dst_glb)
    for sub in ("materials", "images"):
        shutil.copytree(os.path.join(TEX, sub), os.path.join(RAW, sub))

    if UNLIT_WORLD:
        cnt = {}
        for f in os.listdir(os.path.join(RAW, "materials", "shp")):
            pth = os.path.join(RAW, "materials", "shp", f)
            if SHADOW_RECV and SHADOW_MODE == "lit" and json.load(open(pth))["techniqueSet"].startswith("mc_lit_sm_r0c0"):
                k = "r"          # keep the stock lit material (light grid now carries ambient + sun visibility)
            elif SHADOW_RECV and SHADOW_MODE == "wpc" and json.load(open(pth))["techniqueSet"].startswith("wpc_lit_sm_b0c0"):
                k = "b"          # ground / decal blend layers stay lit (they were painting an unlit layer over the shadows)
            elif SHADOW_RECV and SHADOW_MODE == "wpc" and json.load(open(pth))["techniqueSet"].startswith("mc_lit_sm_r0c0"):
                # world lightmap techset (what mp_studio world materials use): ambient + far sun vis from the lightmap
                # (Linker writes ",$gray"), sun shadow map for the rest. Same 2 textures / 36 stateBitsEntry as the mc one.
                m = json.load(open(pth))
                m["techniqueSet"] = "wpc_lit_sm_r0c0_73z9fq5w"
                if "2" not in m["gameFlags"]:
                    m["gameFlags"] = ["2"] + m["gameFlags"]
                json.dump(m, open(pth, "w"), indent=4)
                k = "r"
            else:
                k = (to_bakedlit(pth) if SHADOW_RECV else None) or to_unlit(pth)
            cnt[k] = cnt.get(k, 0) + 1
        print("  unlit world materials:", cnt)
        if SHADOW_RECV:
            # thin container hardware (hinges / locking bars) stands off the doors and throws streaky shadows on them
            for f in os.listdir(os.path.join(RAW, "materials", "shp")):
                if f.startswith(NO_CAST_PREFIXES):
                    pth = os.path.join(RAW, "materials", "shp", f)
                    m = json.load(open(pth))
                    if "CASTS_SHADOW" in m.get("gameFlags", []):
                        m["gameFlags"] = [x for x in m["gameFlags"] if x != "CASTS_SHADOW"]
                        json.dump(m, open(pth, "w"), indent=4)
                        print("  no sun shadow:", f)

    # rendered images (run_v02.py): DDS -> T6 iwi
    art = os.path.join(LINK, "art")
    os.makedirs(art)
    art_iwi = {}
    for nm in ART_IMAGES:
        shutil.copy2(os.path.join(ART, nm + ".dds"), os.path.join(art, nm + ".dds"))
        run([os.path.join(OAT, "ImageConverter.exe"), "--t6", os.path.join(art, nm + ".dds")], LINK,
            os.path.join(art, nm + ".log"))
        iwi = os.path.join(art, nm + ".iwi")
        if not os.path.isfile(iwi):
            print("IMAGE CONVERT FAILED", nm)
            return 1
        art_iwi[nm] = iwi

    # sky cube: unlit materials (template: mp_studio wpc/stu_light_celing, scaleRGB 1, no shadow)
    tmpl = json.load(open(os.path.join(W, "templates", "unlit.json")))
    for f in SKY_FACES:
        shutil.copy2(art_iwi["shp_sky_" + f], os.path.join(RAW, "images"))
        m = json.loads(json.dumps(tmpl))
        m["textures"][0]["image"] = "shp_sky_" + f
        json.dump(m, open(os.path.join(RAW, "materials", "shp", "sky_%s.json" % f), "w"), indent=4)

    # map scripts: own mp_shipment.gsc if present, else the stock-template stubs from milestone 1b
    for d, ext in (("maps/mp", ".gsc"), ("clientscripts/mp", ".csc")):
        os.makedirs(os.path.join(RAW, d), exist_ok=True)
        for suf in ("", "_amb", "_fx"):
            mine = os.path.join(MYSCRIPTS, d, MAP + suf + ext)
            shutil.copy2(mine if os.path.isfile(mine) else os.path.join(SCRIPTS, d, "mp_mapport_box" + suf + ext),
                         os.path.join(RAW, d, MAP + suf + ext))
    os.makedirs(os.path.join(LINK, "zone_source"))
    open(os.path.join(LINK, "zone_source", MAP + ".zone"), "w", newline="\n").write(
        ">game,t6\n>map,mp\n"
        "script,aitype/enemy_dog_mp.gsc\n"
        "script,aitype/clientscripts/enemy_dog_mp.csc\n"
        "script,character/character_mp_german_shepherd.gsc\n"
        "script,character/clientscripts/character_mp_german_shepherd.csc\n"
        "xmodel,german_shepherd\n"
    )

    loads = []
    for z in ["mp_studio.ff"] + (EXTRA_LOADS if UNLIT_WORLD else []):
        loads += ["--load", os.path.join(BO2, "zone", "all", z)]
    r = run([os.path.join(BSP, "Linker.exe")] + loads + [MAP],
            LINK, os.path.join(LINK, "link.log"))
    ff = os.path.join(LINK, "zone_out", MAP, MAP + ".ff")
    if r.returncode != 0 or not os.path.isfile(ff):
        print("LINK FAILED")
        print((r.stdout + r.stderr)[-3000:])
        return 1
    r = run([os.path.join(OAT, "Unlinker.exe"), "--no-color", "--list", ff], LINK, os.path.join(LINK, "unlinker_list.txt"))
    kinds = {}
    for ln in r.stdout.splitlines():
        k = ln.split(",")[0].strip()
        kinds[k] = kinds.get(k, 0) + 1
    print("  readback:", {k: v for k, v in kinds.items() if "," not in k and len(k) < 20})
    verify_clipmap(ff)

    # mod shell: mod.ff (info rawfile, vision, compass + loadscreen materials) + mod.iwd (all images)
    shell = os.path.join(LINK, "modshell")
    for d in ("zone_source", "raw/mapport", "raw/vision", "raw/materials", "raw/images"):
        os.makedirs(os.path.join(shell, d))
    open(os.path.join(shell, "raw", "mapport", "shipment_info.txt"), "w").write("MapPort mp_shipment v%s\n" % VERSION)
    shutil.copy2(os.path.join(MYSCRIPTS, "vision", MAP + ".vision"), os.path.join(shell, "raw", "vision"))
    for nm, tpl in (("compass_map_mp_shipment", "compass.json"), ("loadscreen_mp_shipment", "loadscreen.json")):
        m = json.load(open(os.path.join(W, "templates", tpl)))
        m["textures"][0]["image"] = nm
        json.dump(m, open(os.path.join(shell, "raw", "materials", nm + ".json"), "w"), indent=4)
        shutil.copy2(art_iwi[nm], os.path.join(shell, "raw", "images"))
    shutil.copy2(art_iwi["cubem1"], os.path.join(shell, "raw", "images"))
    open(os.path.join(shell, "zone_source", "mod.zone"), "w", newline="\n").write(
        ">game,T6\n>name,mod\n\nrawfile,mapport/shipment_info.txt\nrawfile,vision/%s.vision\n"
        "material,compass_map_mp_shipment\nmaterial,loadscreen_mp_shipment\nimage,cubem1\n" % MAP)
    r = run([os.path.join(OAT, "Linker.exe"), "-b", ".",
             "--load", os.path.join(BO2, "zone", "all", "patch_mp.ff"),
             "--load", os.path.join(BO2, "zone", "all", "common_mp.ff"), "mod"],
            shell, os.path.join(LINK, "modshell.log"))
    mod_ff = os.path.join(shell, "zone_out", "mod", "mod.ff")
    if not os.path.isfile(mod_ff):
        print("MOD SHELL FAILED")
        print((r.stdout + r.stderr)[-3000:])
        return 1
    r = run([os.path.join(OAT, "Unlinker.exe"), "--no-color", "--list", mod_ff], LINK,
            os.path.join(LINK, "modshell_list.txt"))
    print("  mod.ff:", [ln.strip() for ln in r.stdout.splitlines() if "," in ln and "shipment" in ln])
    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(OUT)
    shutil.copy2(ff, os.path.join(OUT, MAP + ".ff"))
    shutil.copy2(mod_ff, os.path.join(OUT, "mod.ff"))
    with zipfile.ZipFile(os.path.join(OUT, "mod.iwd"), "w", zipfile.ZIP_STORED) as z:
        imgs = sorted(f for f in os.listdir(os.path.join(TEX, "images")) if f.endswith(".iwi"))
        for f in imgs:
            z.write(os.path.join(TEX, "images", f), "images/" + f)
        for nm, p in sorted(art_iwi.items()):
            z.write(p, "images/" + nm + ".iwi")
    open(os.path.join(OUT, "mod.json"), "w", newline="\n").write(
        '{\n  "name": "mp_shipment",\n  "author": "MapPort",\n  "version": "%s",\n'
        '  "description": "MapPort: Shipment (MW3 usermap) ported to BO2 MP"\n}\n' % VERSION)
    for f in sorted(os.listdir(OUT)):
        print("  dist", f, os.path.getsize(os.path.join(OUT, f)))
    print("images in mod.iwd:", len(imgs) + len(art_iwi))
    return 0


if __name__ == "__main__":
    sys.exit(main())
