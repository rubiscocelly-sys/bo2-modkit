"""MW3 (IW5) -> BO2 (T6) first-person weapon port: shared library.

Facts this relies on (measured 2026-11-18, see README.txt):
- IW5 compiled xanim (v17) == T6 v19 body; patch the version and AnimForge's xanim.parse reads it.
- MW3 viewmodel_base_viewhands and BO2 viewhands have the same skeleton and the same rest
  offsets (tag_torso (-4.632, 0, -1.377) under tag_ads, shoulders (1.126, +-7.937, -1.81) ...).
- MW3 hip pose: tag_ads = (-1.11, 0, 0) (end of ads_down), tag_torso written by every hip anim
  as (-4.632, 0, -0.377) (sprint: -1.377). BO2 hip anims do not write tag_torso; BO2 ads_up/down
  write ONLY tag_torso (hip = rest (-4.632, 0, -1.377)).
- Gun-model bones (j_bolt, tag_clip, ...): anim translation is an offset from the rest position.

Coordinates: COD bone space, X forward / Y left / Z up, inches. Quaternions (x, y, z, w).
"""
import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)
import paths  # noqa: E402
sys.path.insert(0, os.path.join(TOOLS, 'AnimForge'))
import xanim  # noqa: E402
from qmath import T, qnorm  # noqa: E402

# viewhands bones that are rigid tags or camera helpers (kept in the rig, rarely animated)
# MW3 retail assets (moved 2026-11-18 from red32n_research\iw5_extract): <game>\素材\iw5
#   (= the old dump_common_mp contents; acr\ = the old per-gun ACR subset; sound\ = wavs, see INDEX.md there)
MW3_ROOT = paths.IW5

ROOT = 'tag_view'
GUN_ROOT = 'j_gun'


# --------------------------------------------------------------------------- xanim
def load_iw5_anim(path):
    d = bytearray(open(path, 'rb').read())
    ver = struct.unpack_from('<H', d, 0)[0]
    if ver not in (17, 19):
        raise ValueError('%s: xanim version %d' % (path, ver))
    struct.pack_into('<H', d, 0, 19)
    return xanim.parse(bytes(d))


# --------------------------------------------------------------------------- IW5 images
_IW5_FMT = {11: (b'DXT1', 8), 12: (b'DXT3', 16), 13: (b'DXT5', 16)}


def iw5_iwi_to_dds(src, dst):
    """MW3 .iwi (v8: 32-byte header, mips smallest first) -> .dds (mips largest first), pixels untouched.
    Checked 2026-11-18: the Redacted BO2 ACR images are exactly the MW3 pixels (normal map not swizzled)."""
    b = open(src, 'rb').read()
    if b[:3] != b'IWi' or b[3] != 8:
        raise ValueError('%s: not an IW5 iwi' % src)
    fmt = b[8]
    w, h = struct.unpack_from('<2H', b, 10)
    four, bs = _IW5_FMT[fmt]
    sizes, ww, hh = [], w, h
    while True:
        sizes.append(max(1, (ww + 3) // 4) * max(1, (hh + 3) // 4) * bs)
        if ww == 1 and hh == 1:
            break
        ww, hh = max(1, ww // 2), max(1, hh // 2)
    data = b[32:]
    if len(data) == sizes[0]:
        sizes = sizes[:1]
    elif len(data) != sum(sizes):
        raise ValueError('%s: %d bytes of pixels, mip chain needs %d' % (src, len(data), sum(sizes)))
    chunks, o = [], 0
    for s in reversed(sizes):          # file order: smallest first
        chunks.append(data[o:o + s])
        o += s
    hdr = bytearray(128)
    struct.pack_into('<4sIIIIIII', hdr, 0, b'DDS ', 124, 0x1007 | (0x20000 if len(sizes) > 1 else 0),
                     h, w, sizes[0], 0, len(sizes))
    struct.pack_into('<II4s', hdr, 76, 32, 4, four)
    struct.pack_into('<I', hdr, 108, 0x1000 | (0x400008 if len(sizes) > 1 else 0))
    open(dst, 'wb').write(bytes(hdr) + b''.join(reversed(chunks)))
    return four.decode(), (w, h), len(sizes)


# --------------------------------------------------------------------------- xmodel_export
def _m3_to_q(X, Y, Z):
    """rotation matrix with columns = local X, Y, Z axes (world) -> quaternion"""
    m00, m10, m20 = X
    m01, m11, m21 = Y
    m02, m12, m22 = Z
    tr = m00 + m11 + m22
    if tr > 0:
        s = (tr + 1.0) ** 0.5 * 2
        q = ((m21 - m12) / s, (m02 - m20) / s, (m10 - m01) / s, 0.25 * s)
    elif m00 > m11 and m00 > m22:
        s = (1.0 + m00 - m11 - m22) ** 0.5 * 2
        q = (0.25 * s, (m01 + m10) / s, (m02 + m20) / s, (m21 - m12) / s)
    elif m11 > m22:
        s = (1.0 + m11 - m00 - m22) ** 0.5 * 2
        q = ((m01 + m10) / s, 0.25 * s, (m12 + m21) / s, (m02 - m20) / s)
    else:
        s = (1.0 + m22 - m00 - m11) ** 0.5 * 2
        q = ((m02 + m20) / s, (m12 + m21) / s, 0.25 * s, (m10 - m01) / s)
    return qnorm(q)


def _vec(s):
    return tuple(float(v) for v in s.replace(',', ' ').split())


def read_xmodel_export(path):
    """-> dict(bones=[(name, parent_name|None, T world)], verts=[(pos, [(bone, w)])],
               tris=[(mat, (v0,v1,v2), (uv0,uv1,uv2))], materials=[name])
    World transforms are the bind pose as stored in the file."""
    lines = open(path, encoding='latin-1').read().splitlines()
    i = 0
    bones, parents, world = [], {}, {}
    verts, tris, mats = [], [], []
    n = len(lines)
    while i < n:
        ln = lines[i].strip()
        m = re.match(r'BONE (\d+) (-?\d+) "([^"]+)"', ln)
        if m:
            bones.append(m.group(3))
            parents[m.group(3)] = int(m.group(2))
            i += 1
            continue
        m = re.match(r'BONE (\d+)$', ln)
        if m and i + 5 < n and lines[i + 1].startswith('OFFSET'):
            k = int(m.group(1))
            off = _vec(lines[i + 1][6:])
            X = _vec(lines[i + 3][1:])
            Y = _vec(lines[i + 4][1:])
            Z = _vec(lines[i + 5][1:])
            world[bones[k]] = T(_m3_to_q(X, Y, Z), off)
            i += 6
            continue
        m = re.match(r'VERT (\d+)$', ln)
        if m and i + 2 < n and lines[i + 1].startswith('OFFSET'):
            pos = _vec(lines[i + 1][6:])
            nb = int(lines[i + 2].split()[1])
            inf = []
            for k in range(nb):
                p = lines[i + 3 + k].split()
                inf.append((bones[int(p[1])], float(p[2])))
            verts.append((pos, inf))
            i += 3 + nb
            continue
        if ln.startswith('TRI '):
            p = ln.split()
            mat = int(p[2])
            vv, uu, nn = [], [], []
            j = i + 1
            for _ in range(3):
                vv.append(int(lines[j].split()[1]))
                nn.append(_vec(lines[j + 1][6:]))
                uv = lines[j + 3].split()
                uu.append((float(uv[2]), float(uv[3])))
                j += 4
            tris.append((mat, tuple(vv), tuple(uu), tuple(nn)))
            i = j
            continue
        m = re.match(r'MATERIAL (\d+) "([^"]+)"', ln)
        if m:
            mats.append(m.group(2))
        i += 1
    out = []
    for b in bones:
        pi = parents[b]
        out.append((b, bones[pi] if pi >= 0 else None, world[b]))
    return dict(bones=out, verts=verts, tris=tris, materials=mats)


def local_rest(bones):
    """[(name, parent, T world)] -> {name: (parent, T local)}"""
    w = {b: t for b, _, t in bones}
    out = {}
    for b, p, t in bones:
        out[b] = (p, (w[p].inv() * t) if p else t)
    return out
