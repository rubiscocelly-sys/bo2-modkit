"""Decode lg/mp_shipment.ff with an independent re-implementation of the engine lookup (t6mp.exe 0x75b4b0) and
compare with the baked cells. py -3.12 -I lightgrid_verify.py <patched.ff> <orig.ff> <cells.bin>"""
import os, struct, subprocess, sys, tempfile, random

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..", "..", "..")))
import paths
T6FF = os.path.join(paths.TOOLS, "CharForge", "t6ff.py")
GX0, GY0, GZ0, NX, NY, NZ = 4064, 4064, 2048, 64, 64, 20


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


def unpack(ff):
    t = os.path.join(tempfile.mkdtemp(), "z.bin")
    subprocess.run([sys.executable, "-I", T6FF, "unpack", ff, "mp_shipment", t], check=True, capture_output=True)
    return open(t, "rb").read()


def main(new_ff, old_ff, cells):
    d = unpack(new_ff)
    o = unpack(old_ff)
    H = locate(o)[0]
    assert len(d) == len(o), (len(d), len(o))
    sun, mn0, mn1, mn2, mx0, mx1, mx2 = struct.unpack_from("<I6H", d, H)
    rax, cax = struct.unpack_from("<II", d, H + 20)
    raw_sz, ent_n, col_n = struct.unpack_from("<I", d, H + 32)[0], struct.unpack_from("<I", d, H + 40)[0], struct.unpack_from("<I", d, H + 48)[0]
    print("hdr", sun, (mn0, mn1, mn2), (mx0, mx1, mx2), "axes", rax, cax, "raw", raw_sz, "entries", ent_n, "colors", col_n)
    RDS = locate(o)[1]
    nrow = mx0 - mn0 + 1
    rds = struct.unpack_from("<%dH" % nrow, d, RDS)
    RAW = RDS + nrow * 2
    ENT = RAW + raw_sz
    COL = ENT + ent_n * 4
    assert COL + col_n * 168 == locate(o)[4] + 4096 * 168
    # everything outside [RDS, end) and the 3 header counts must be byte-identical to the original
    end = COL + col_n * 168
    n_surf = struct.unpack_from("<I", o, H + 0x144)[0]
    lit_b, lit_e = struct.unpack_from("<II", o, H + 0x148)
    sg_at = o.find(struct.pack("<HHII", n_surf, 0, 0xFFFFFFFF, 0xFFFFFFFF) * 2)
    sg0, sg1 = sg_at + 24, sg_at + 24 + 4 * n_surf
    ident = struct.pack("<%dH" % n_surf, *range(n_surf))
    sf0 = o.find(ident) + 2 * n_surf
    flag_pos = {sf0 + i * 0x50 + 0x37 for i in range(n_surf)}
    nm_at = o.find(b",$black\x00")
    flag_pos |= set(range(nm_at, nm_at + 8)) | set(range(nm_at + 0x5FF + 0x0C, nm_at + 0x5FF + 0x3C))
    assert d[nm_at:nm_at + 8] == b",cubem1\x00", "probe name not patched"
    sh = struct.unpack_from("<12f", d, nm_at + 0x5FF + 0x0C)
    print("reflection probe name ok; SH =", [round(x, 3) for x in sh])
    diff = [i for i in range(len(d)) if d[i] != o[i] and not (RDS <= i < end) and not (H + 32 <= i < H + 52) and not (sg0 <= i < sg1) and i not in flag_pos]
    fl = [d[sf0 + i * 0x50 + 0x37] for i in range(n_surf)]
    print("GfxSurface.flags: lit range all 1: %s, rest all 0: %s" % (all(f == 1 for f in fl[lit_b:lit_e]), all(f == 0 for f in fl[:lit_b] + fl[lit_e:])))
    sun_arr = struct.unpack_from("<%dH" % n_surf, d, sg0 + 2 * n_surf)
    print("shadowGeom sun array: first %d = %s.. last lit %d, tail pad %s; static-light array still zero: %s" % (
        lit_e - lit_b, sun_arr[:4], sun_arr[lit_e - lit_b - 1], set(sun_arr[lit_e - lit_b:]), set(d[sg0:sg0 + 2 * n_surf]) == {0}))
    print("bytes changed outside the light grid arrays / counts:", len(diff))
    cl = open(cells, "rb").read()

    def lookup(gx, gy, gz):
        ri = gx - mn0
        if not 0 <= ri < nrow:
            return None
        s = rds[ri]
        if s == 0xFFFF:
            return None
        row = RAW + s * 4
        cs, cc, zs, zc, fe = struct.unpack_from("<4HI", d, row)
        ci = gy - cs
        zi = gz - zs
        if not (0 <= ci < cc and 0 <= zi < zc):
            return None
        p = row + 12
        base = fe
        while True:
            crl, zrl = d[p], d[p + 1]
            if zrl == 0:
                p += 2
                if ci < crl:
                    return None
                ci -= crl
                continue
            zso = d[p + 2] if zc <= 255 else struct.unpack_from("<H", d, p + 2)[0]
            p += 3 if zc <= 255 else 4
            if ci >= crl:
                base += crl * zrl
                ci -= crl
                continue
            lz = zi - zso
            if not 0 <= lz < zrl:
                return None
            e = ENT + 4 * (base + ci * zrl + lz)
            return struct.unpack_from("<HBB", d, e)
    random.seed(1)
    bad = 0
    for _ in range(4000):
        i, j, k = random.randrange(NX), random.randrange(NY), random.randrange(NZ)
        r = lookup(GX0 + i, GY0 + j, GZ0 + k)
        n = (i * NY + j) * NZ + k
        exp_sun = cl[3 * n]
        if r is None or r[2] != exp_sun or r[1] != 1:
            bad += 1
    print("mismatches vs cells.bin:", bad, "of 4000")
    outs = [lookup(GX0 - 1, GY0, GZ0), lookup(GX0 + NX, GY0, GZ0), lookup(GX0, GY0 + NY, GZ0), lookup(GX0, GY0, GZ0 + NZ)]
    print("outside lattice (expect None):", outs)
    n_dark = sum(1 for n in range(NX * NY * NZ) if cl[3 * n] < 64)
    print("dark-sun lattice points:", n_dark, "of", NX * NY * NZ)
    # colour table sample
    for lvl in (0, 31, 63):
        c = struct.unpack_from("3B", d, COL + (2 + lvl) * 168)
        print("colors[%d] rgb bytes %s linear %s" % (2 + lvl, c, tuple(round((v / 255.0) ** 2 * 32, 3) for v in c)))


if __name__ == "__main__":
    main(*sys.argv[1:4])
