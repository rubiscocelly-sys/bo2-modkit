# Minimal DXT1 / DXT5 encoder + DDS writer with mip chains (Pillow cannot encode DXT).
# Extracted from make_goldB.py so texture variants can share one implementation.
import struct
from PIL import Image


def to565(c):
    r = (c[0] * 31 + 127) // 255
    g = (c[1] * 63 + 127) // 255
    b = (c[2] * 31 + 127) // 255
    return (r << 11) | (g << 5) | b


def from565(v):
    r = (v >> 11) & 31
    g = (v >> 5) & 63
    b = v & 31
    return ((r * 255 + 15) // 31, (g * 255 + 31) // 63, (b * 255 + 15) // 31)


def color_block(pix):
    lum = [0.299 * p[0] + 0.587 * p[1] + 0.114 * p[2] for p in pix]
    hi = max(range(16), key=lambda i: lum[i])
    lo = min(range(16), key=lambda i: lum[i])
    c0, c1 = to565(pix[hi]), to565(pix[lo])
    if c0 == c1:
        return struct.pack("<HHI", c0, c1, 0)
    if c0 < c1:
        c0, c1 = c1, c0
    p0, p1 = from565(c0), from565(c1)
    pal = [p0, p1,
           tuple((2 * p0[k] + p1[k]) // 3 for k in range(3)),
           tuple((p0[k] + 2 * p1[k]) // 3 for k in range(3))]
    bits = 0
    for i, p in enumerate(pix):
        best, bd = 0, 1 << 30
        for j, q in enumerate(pal):
            d = (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 + (p[2] - q[2]) ** 2
            if d < bd:
                bd, best = d, j
        bits |= best << (2 * i)
    return struct.pack("<HHI", c0, c1, bits)


def alpha_block(a16):
    a0, a1 = max(a16), min(a16)
    if a0 == a1:
        return struct.pack("<BB6s", a0, a1, b"\x00" * 6)
    pal = [a0, a1] + [((7 - i) * a0 + i * a1) // 7 for i in range(1, 7)]
    bits = 0
    for i, a in enumerate(a16):
        best, bd = 0, 1 << 30
        for j, q in enumerate(pal):
            d = abs(a - q)
            if d < bd:
                bd, best = d, j
        bits |= best << (3 * i)
    return struct.pack("<BB6s", a0, a1, bits.to_bytes(6, "little"))


def pad_block(im, x0, y0):
    w, h = im.size
    px = im.load()
    out = []
    for dy in range(4):
        for dx in range(4):
            out.append(px[min(x0 + dx, w - 1), min(y0 + dy, h - 1)])
    return out


def encode_dxt(im, dxt5):
    w, h = im.size
    out = bytearray()
    for by in range(0, h, 4):
        for bx in range(0, w, 4):
            block = pad_block(im, bx, by)
            if dxt5:
                out += alpha_block([p[3] for p in block])
            out += color_block([(p[0], p[1], p[2]) for p in block])
    return bytes(out)


def mip_levels(im, target_mips):
    lv, cur = [], im
    for _ in range(target_mips):
        lv.append(cur)
        if cur.size[0] == 1 and cur.size[1] == 1:
            break
        cur = cur.resize((max(1, cur.size[0] // 2), max(1, cur.size[1] // 2)), Image.LANCZOS)
    return lv


def write_dds(path, w, h, fourcc, levels):
    flags = 0x1 | 0x2 | 0x4 | 0x1000 | 0x20000 | (0x80000 if fourcc == "DXT5" else 0)
    hdr = bytearray(128)
    hdr[0:4] = b"DDS "
    struct.pack_into("<I", hdr, 4, 124)
    struct.pack_into("<I", hdr, 8, flags)
    struct.pack_into("<II", hdr, 12, h, w)
    struct.pack_into("<I", hdr, 20, sum(len(l[2]) for l in levels))
    struct.pack_into("<I", hdr, 24, 0)
    struct.pack_into("<I", hdr, 28, len(levels))
    struct.pack_into("<I", hdr, 76, 32)
    struct.pack_into("<I", hdr, 80, 0x4)
    struct.pack_into("<I", hdr, 84, 0)
    hdr[84:88] = fourcc.encode("ascii")
    struct.pack_into("<I", hdr, 88, 0)
    struct.pack_into("<I", hdr, 108, 0x1000)
    for off in (112, 116, 120):
        struct.pack_into("<I", hdr, off, 0)
    with open(path, "wb") as f:
        f.write(hdr)
        for lv in levels:
            f.write(lv[2])


def save_mipped(path, im, fourcc, mips):
    levels = [(lv.size[0], lv.size[1], encode_dxt(lv, fourcc == "DXT5")) for lv in mip_levels(im, mips)]
    write_dds(path, im.size[0], im.size[1], fourcc, levels)
    return len(levels)


# ---------------- BC5 (two-channel, for normal maps) ----------------
# A BC4 block has exactly the same layout as a DXT5 alpha block, so alpha_block() is reusable.
def encode_bc5(im):
    w, h = im.size
    px = im.load()
    out = bytearray()
    for by in range(0, h, 4):
        for bx in range(0, w, 4):
            rs, gs = [], []
            for dy in range(4):
                for dx in range(4):
                    p = px[min(bx + dx, w - 1), min(by + dy, h - 1)]
                    rs.append(p[0])
                    gs.append(p[1])
            out += alpha_block(rs)
            out += alpha_block(gs)
    return bytes(out)


def save_mipped_bc5(template_dds, path, im, mips):
    """Keep the template's DX10/BC5 header (dimensions/format) and rewrite every mip with BC5 blocks."""
    data = open(template_dds, "rb").read()
    hdr = data[:148]
    levels = [(lv.size[0], lv.size[1], encode_bc5(lv)) for lv in mip_levels(im, mips)]
    with open(path, "wb") as f:
        f.write(hdr)
        for lv in levels:
            f.write(lv[2])
    return len(levels)
