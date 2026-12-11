"""Minimal PMX 2.0/2.1 reader (pure Python). Reads what CharForge needs:
vertices (pos, normal, uv, bone weights), faces, textures, materials, bones."""
import struct


class PmxModel:
    pass


class _R:
    def __init__(self, data):
        self.b = data
        self.p = 0

    def u(self, fmt):
        v = struct.unpack_from(fmt, self.b, self.p)
        self.p += struct.calcsize(fmt)
        return v

    def i32(self):
        return self.u('<i')[0]

    def f(self, n):
        return self.u('<%df' % n)

    def u8(self):
        return self.u('<B')[0]

    def idx(self, size, unsigned=False):
        if size == 1:
            return self.u('<B' if unsigned else '<b')[0]
        if size == 2:
            return self.u('<H' if unsigned else '<h')[0]
        return self.u('<i')[0]


def load(path):
    r = _R(open(path, 'rb').read())
    if r.b[:4] != b'PMX ':
        raise ValueError('not a PMX file')
    r.p = 4
    m = PmxModel()
    m.version = r.f(1)[0]
    n = r.u8()
    g = r.u('<%dB' % n)
    enc, add_uv, vi, ti, mi, bi, mo, rb = g[:8]

    def txt():
        ln = r.i32()
        s = r.b[r.p:r.p + ln]
        r.p += ln
        return s.decode('utf-16-le' if enc == 0 else 'utf-8', 'replace')

    m.name, m.name_en, m.comment, m.comment_en = txt(), txt(), txt(), txt()

    nv = r.i32()
    pos, nrm, uv, wts = [], [], [], []
    for _ in range(nv):
        pos.append(r.f(3))
        nrm.append(r.f(3))
        uv.append(r.f(2))
        r.p += 16 * add_uv
        t = r.u8()
        if t == 0:
            w = [(r.idx(bi), 1.0)]
        elif t == 1 or t == 3:  # BDEF2 / SDEF (SDEF treated as BDEF2)
            b0 = r.idx(bi); b1 = r.idx(bi); w0 = r.f(1)[0]
            w = [(b0, w0), (b1, 1.0 - w0)]
            if t == 3:
                r.f(9)
        elif t == 2 or t == 4:
            bs = [r.idx(bi) for _ in range(4)]
            ws = r.f(4)
            w = list(zip(bs, ws))
        else:
            raise ValueError('unknown weight type %d' % t)
        r.f(1)  # edge scale
        wts.append([(b, x) for b, x in w if b >= 0 and x > 0])
    m.pos, m.nrm, m.uv, m.weights = pos, nrm, uv, wts

    ni = r.i32()
    fmt = {1: 'B', 2: 'H', 4: 'i'}[vi]
    idx = struct.unpack_from('<%d%s' % (ni, fmt), r.b, r.p)
    r.p += ni * vi
    m.faces = [idx[k:k + 3] for k in range(0, ni, 3)]

    nt = r.i32()
    m.textures = [txt() for _ in range(nt)]

    nm = r.i32()
    m.materials = []
    start = 0
    for _ in range(nm):
        mat = {'name': txt(), 'name_en': txt()}
        mat['diffuse'] = r.f(4)
        r.f(3); r.f(1); r.f(3)
        mat['flags'] = r.u8()
        r.f(4); r.f(1)
        mat['tex'] = r.idx(ti)
        r.idx(ti)
        r.u8()
        shared = r.u8()
        if shared:
            r.u8()
        else:
            r.idx(ti)
        txt()
        cnt = r.i32() // 3
        mat['faces'] = (start, start + cnt)
        start += cnt
        m.materials.append(mat)

    nb = r.i32()
    m.bones = []
    for _ in range(nb):
        b = {'name': txt(), 'name_en': txt(), 'pos': r.f(3), 'parent': r.idx(bi)}
        r.i32()
        fl = r.u('<H')[0]
        if fl & 1:
            r.idx(bi)
        else:
            r.f(3)
        if fl & 0x300:
            r.idx(bi); r.f(1)
        if fl & 0x400:
            r.f(3)
        if fl & 0x800:
            r.f(3); r.f(3)
        if fl & 0x2000:
            r.i32()
        if fl & 0x20:
            r.idx(bi); r.i32(); r.f(1)
            for _ in range(r.i32()):
                r.idx(bi)
                if r.u8():
                    r.f(3); r.f(3)
        m.bones.append(b)
    m.bone_index = {}
    for k, b in enumerate(m.bones):
        m.bone_index.setdefault(b['name'], k)
    return m
