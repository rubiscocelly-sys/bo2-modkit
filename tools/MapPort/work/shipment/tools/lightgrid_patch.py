"""Rewrite the placeholder GfxWorld light grid in a linked mp_shipment.ff with a shadow-aware one.

py -3.12 -I lightgrid_patch.py <in.ff> <cells.bin> <out.ff>

Engine format (reverse engineered from t6mp.exe by 'hydrogen', 2026-12-05, see CHANGELOG):
  rowDataStart[x] (u16, unit = 4 bytes, 0xffff = empty row) -> rawRowData row
  row = colStart u16, colCount u16, zStart u16, zCount u16, firstEntry u32, then RLE records
        [colRunLen u8, zRunLen u8, zStartOffset u8 (u16 when zCount > 255)]
  entry index = firstEntry + colIdx * zRunLen + (z - zStart - zStartOffset)
  coeffCount == 0 -> colors[entry.colorsIndex] (56 x rgb bytes, linear = (v/255)^2 * 32); visibility = sun shadow 0..255
The stream has no alignment padding, so the four arrays are re-cut inside their original byte span (same total size):
no offsets after them move and the block sizes in the zone header stay valid.
"""
import json, os, struct, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..", "..", "..")))
import paths
T6FF = os.path.join(paths.TOOLS, "CharForge", "t6ff.py")
ZONE = "mp_shipment"
GX0, GY0, GZ0, NX, NY, NZ = 4064, 4064, 2048, 64, 64, 20
REFL_SH_K = float(os.environ.get("REFL_SH_K", "0.3"))
AMB_MIN = float(os.environ.get("LG_AMB_MIN", "0.08"))
AMB_MAX = float(os.environ.get("LG_AMB_MAX", "0.50"))
TINT = (0.90, 0.97, 1.08)
LEVELS = 64

N_RAW, N_ENT, N_COL = 1027, 84907, 3500


def locate(d):
    """find the placeholder light grid in a zone stream: header, then the four arrays (stream has no padding)"""
    sig = struct.pack("<I6HfII", 1, 3695, 3695, 1850, 4496, 4496, 2251, 0.0, 0, 1)
    h = d.find(sig)
    assert h >= 0 and d.find(sig, h + 1) < 0, "placeholder light grid header not found / not unique"
    col = d.find(b"-" * (168 * 4096))
    assert col > h
    ent = col - 240000
    raw = ent - 527
    rds = raw - 1604
    return h, rds, raw, ent, col


def fix_shadow_geom(d, H):
    """Linker leaves GfxWorld.shadowGeom[i].sortedSurfIndex all zero (surfaceCount = staticSurfaceCount): the sun shadow map
    then draws surface 0 over and over and the world casts no shadow. Fill the sun entry with the lit opaque surfaces
    (dpvs litSurfsBegin..litSurfsEnd; sky / emissive / transparent surfaces must NOT be listed). Array lengths unchanged."""
    n_surf = struct.unpack_from("<I", d, H + 0x144)[0]
    lit_b, lit_e = struct.unpack_from("<II", d, H + 0x148)
    sun_idx = struct.unpack_from("<I", d, H)[0]
    rec = struct.pack("<HHII", n_surf, 0, 0xFFFFFFFF, 0xFFFFFFFF)
    at = bytes(d).find(rec * 2)
    assert at >= 0 and bytes(d).find(rec * 2, at + 1) < 0, "shadowGeom structs not found / not unique"
    arr0 = at + 24
    arr1 = arr0 + n_surf * 2
    assert set(d[arr0:arr1 + n_surf * 2]) == {0}, "shadowGeom arrays are not all zero"
    ids = list(range(lit_b, lit_e)) + [lit_b] * (n_surf - (lit_e - lit_b))
    blob = struct.pack("<%dH" % n_surf, *ids)
    base = arr0 + sun_idx * n_surf * 2            # light index 1 = sun
    d[base:base + n_surf * 2] = blob
    return at, base, lit_b, lit_e, n_surf


def fix_reflection_probe(d):
    """World reflection probe: Linker writes reflectionImage = ",$black" (a 1x1 2D image in a TextureCube slot -> the gold / diamond
    camo reflection term is 0 = black metal; hydrogen task 1206-reflprobe-black-gold). Rename the reference to ",cubem1" (same
    length) - cubem1 is a real cube map shipped in mod.ff - and give the probe a neutral reflection SH: the camo vertex shader
    scales the reflection by gridSH / max(reflectionSH, 0.1); SH0 = (1,1,1,0), SH1 = (0,0,0,K) makes reflectionSH = K * (1,1,1)."""
    K = REFL_SH_K
    raw = bytes(d)
    at = raw.find(b",$black\x00")
    assert at >= 0 and raw.find(b",$black\x00", at + 1) < 0, "reflection probe image name not found / not unique"
    probe = at + 0x5FF                      # GfxReflectionProbe[0] (76 bytes) sits 0x5ff after the name string in this layout
    assert set(raw[probe:probe + 60]) == {0}, "probe origin / SH not all zero"
    ptr = struct.unpack_from("<I", raw, probe + 0x3C)[0]
    assert ptr >> 28 == 0xA, hex(ptr)
    assert struct.unpack_from("<II", raw, probe + 0x40) == (0, 0)
    d[at:at + 8] = b",cubem1\x00"
    stock = os.path.join(os.path.dirname(os.path.abspath(__file__)), "refl_probe_stock.json")
    if os.path.isfile(stock) and os.environ.get("REFL_SRC", "stock") != "synthetic":
        sh = json.load(open(stock, encoding="utf-8"))["sh"]          # reflectionLightingSH of a stock outdoor probe
        assert len(sh) == 12
        # The camo shader scales the reflection by gridSH / max(reflectionSH, 0.1). Stock maps bake the probe SH and the light
        # grid on the same (HDR, ~3-5) scale; our light grid is ~0.1-0.5, so the stock SH makes the ratio ~0.06 (almost black
        # gold). refSH = scalar * SH0.xyz -> scale SH0.xyz only (REFL_SH_SCALE, default 0.2) to bring the ratio back near 1.
        scale = float(os.environ.get("REFL_SH_SCALE", "0.2"))
        sh[0:3] = [x * scale for x in sh[0:3]]
        struct.pack_into("<12f", d, probe + 0x0C, *sh)
    else:
        struct.pack_into("<12f", d, probe + 0x0C, 1.0, 1.0, 1.0, 0.0, 0.0, 0.0, 0.0, K, 0.0, 0.0, 0.0, 0.0)
    return at, probe


def locate_surfaces(d, H):
    """GfxSurface array (0x50 bytes each) = right after dpvs.sortedSurfIndex (identity permutation, smodelInsts count 0)."""
    n = struct.unpack_from("<I", d, H + 0x144)[0]
    ident = struct.pack("<%dH" % n, *range(n))
    at = bytes(d).find(ident)
    assert at >= 0 and bytes(d).find(ident, at + 1) < 0, "dpvs.sortedSurfIndex identity array not found / not unique"
    assert struct.unpack_from("<I", d, H + 0x140)[0] == 0, "static models present: surfaces array is not right after sortedSurfIndex"
    base = at + 2 * n
    for i in range(n):
        o = base + i * 0x50
        assert d[o + 0x36] == 1 and d[o + 0x37] == 0, ("unexpected GfxSurface layout", i)
    return base, n


def fix_surface_flags(d, H):
    """Engine (t6mp.exe 0x751d80): surfaceCastsSunShadow[i] = material.gameFlags & CASTS_SHADOW && GfxSurface.flags & 1.
    Linker writes flags = 0 for every surface, so nothing is ever put into the sun shadow map. Set bit 0 on the lit opaque
    surfaces only (sky / emissive / transparent stay out). 1 byte per surface, no size change."""
    base, n = locate_surfaces(d, H)
    lit_b, lit_e = struct.unpack_from("<II", d, H + 0x148)
    for i in range(lit_b, lit_e):
        d[base + i * 0x50 + 0x37] |= 0x01
    return base, lit_b, lit_e


def enc(lin):
    lin = max(0.0, min(1.0, lin))
    return int(round(255.0 * (lin / 32.0) ** 0.5))


def main(inff, cells, outff):
    tmp = tempfile.mkdtemp()
    binf = os.path.join(tmp, "zone.bin")
    subprocess.run([sys.executable, "-I", T6FF, "unpack", inff, ZONE, binf], check=True, capture_output=True)
    d = bytearray(open(binf, "rb").read())
    H, RDS, RAW, ENT, COL = locate(bytes(d))
    END = COL + 4096 * 168

    # ---- sanity: this is the placeholder grid we analysed
    sun, mn0, mn1, mn2, mx0, mx1, mx2 = struct.unpack_from("<I6H", d, H)
    off, rax, cax = struct.unpack_from("<fII", d, H + 16)
    assert (sun, rax, cax) == (1, 0, 1), (sun, rax, cax)
    (p0, raw_sz, p1, ent_n, p2, col_n, p3, coef_n) = struct.unpack_from("<8I", d, H + 28)
    assert (raw_sz, ent_n, col_n, coef_n) == (527, 60000, 4096, 0), (raw_sz, ent_n, col_n, coef_n)
    nrow = mx0 - mn0 + 1
    assert nrow == 802 and RDS + nrow * 2 + raw_sz == ENT and RAW == RDS + 1604 and RAW + 527 == ENT
    assert ENT + 240000 == COL
    assert set(d[RDS:RDS + 1604]) == {0}
    assert all(d[ENT + 4 * i:ENT + 4 * i + 4] == b"\x00\x00\x01\x00" for i in (0, 1, 30000, 59999))
    assert set(d[COL:COL + 168 * 4096]) == {0x2D}
    assert 1604 + N_RAW + 4 * N_ENT + 168 * N_COL == END - RDS, (1604 + N_RAW + 4 * N_ENT + 168 * N_COL, END - RDS)

    cl = open(cells, "rb").read()
    assert len(cl) == NX * NY * NZ * 3

    # ---- rowDataStart + rawRowData
    rds = bytearray(b"\xff\xff" * nrow)
    raw = bytearray()
    for i in range(NX):
        gx = GX0 + i
        struct.pack_into("<H", rds, (gx - mn0) * 2, len(raw) // 4)
        raw += struct.pack("<4HI", GY0, NY, GZ0, NZ, i * NY * NZ)
        raw += bytes((NY, NZ, 0, 0))                    # one RLE record + 1 pad byte (rows are 4-byte aligned)
    assert len(raw) == NX * 16
    raw += b"\x00" * (N_RAW - len(raw))

    # ---- entries + colors
    ents = bytearray()
    for n in range(NX * NY * NZ):
        sv, kv, _ = cl[3 * n], cl[3 * n + 1], cl[3 * n + 2]
        lvl = int(round((LEVELS - 1) * kv / 255.0))
        ents += struct.pack("<HBB", 2 + lvl, 1, sv)
    ents += struct.pack("<HBB", 0, 1, 255) * (N_ENT - NX * NY * NZ)
    assert len(ents) == 4 * N_ENT

    def color_rec(level):
        s = level / (LEVELS - 1)
        amb = AMB_MIN + (AMB_MAX - AMB_MIN) * s
        rgb = bytes(enc(amb * t) for t in TINT)
        return rgb * 56
    cols = bytearray(color_rec(LEVELS - 1) * 2)           # fallback entries 0,1 = open sky
    for lvl in range(LEVELS):
        cols += color_rec(lvl)
    cols += color_rec(LEVELS - 1) * (N_COL - 2 - LEVELS)
    assert len(cols) == 168 * N_COL

    new = bytes(rds) + bytes(raw) + bytes(ents) + bytes(cols)
    assert len(new) == END - RDS
    d[RDS:END] = new
    struct.pack_into("<I", d, H + 32, N_RAW)
    struct.pack_into("<I", d, H + 40, N_ENT)
    struct.pack_into("<I", d, H + 48, N_COL)
    assert len(d) == os.path.getsize(binf)

    sg = fix_shadow_geom(d, H)
    print("shadowGeom: structs at 0x%x, sun array at 0x%x filled with surfaces %d..%d (of %d)" % sg)
    sf = fix_surface_flags(d, H)
    print("GfxSurface[0] at 0x%x: flags bit0 set on surfaces %d..%d (lit opaque)" % sf)
    rp = fix_reflection_probe(d)
    print("reflection probe: name at 0x%x -> ,cubem1; probe SH at 0x%x" % (rp[0], rp[1] + 0x0C))
    open(binf, "wb").write(d)
    subprocess.run([sys.executable, "-I", T6FF, "pack", binf, ZONE, outff], check=True, capture_output=True)
    print("wrote", outff, os.path.getsize(outff), "bytes; amb %.2f..%.2f" % (AMB_MIN, AMB_MAX))


if __name__ == "__main__":
    main(*sys.argv[1:4])
