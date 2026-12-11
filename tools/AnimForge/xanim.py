"""Read / write T6 (BO2) compiled xanim files as dumped and loaded by OpenAssetTools v0.34.

File = xanim/<name> (no extension). Layout (all little endian):
  u16 version (19), u16 H (frames, N if looped else N+1), u16 boneCount, u8 flags, u8 assetType, u16 fps
  [delta part if flags & 2]
  flip bitmask, half bitmask (ceil(bones/8) bytes each), bone names (NUL terminated)
  per bone: quat track, trans track
  u8 noteCount, (name NUL, u16 frame) * noteCount
Quat: u16 C; 0 none, 1 constant (int16 x,y,z or 1 int16 for 2D), else frame indices (omitted when C >= L)
      + C keys. w (or the 2nd 2D component) is rebuilt >= 0 from unit length, scale 32767.
Trans: u16 C; 0 none, 1 constant float3, else indices, u8 small, float3 mins, float3 size,
       C keys of u8x3 (small) or u16x3; value = mins + key * size / (255 | 65535).

Decoded representation (XAnim):
  frames N (last frame index; an animation has N+1 frames), fps, looped, flags, asset_type
  bones: list of names; quats[name] = None | list of N+1 (x,y,z,w); trans[name] = None | list of N+1 (x,y,z)
  notes: list of (name, frame)
2D quats decode to (0, 0, s, c) (rotation about the local Z axis).
Only plain (non-delta) animations can be written.
"""
import math
import struct

Q = 32767.0
QQ = 0x3FFF0001  # 32767^2


class XAnim:
    def __init__(self):
        self.frames = 0
        self.fps = 30
        self.looped = False
        self.flags = 0
        self.asset_type = 1
        self.bones = []
        self.quats = {}
        self.trans = {}
        self.notes = []
        self.raw_tracks = {}   # name -> (quat_kind, trans_kind) as read, for inspection

    @property
    def length(self):
        return self.frames / float(self.fps) if self.fps else 0.0


class _R:
    def __init__(self, b):
        self.b, self.o = b, 0

    def u8(self):
        v = self.b[self.o]; self.o += 1; return v

    def u16(self):
        v, = struct.unpack_from('<H', self.b, self.o); self.o += 2; return v

    def i16s(self, n):
        v = struct.unpack_from('<%dh' % n, self.b, self.o); self.o += 2 * n; return v

    def f32s(self, n):
        v = struct.unpack_from('<%df' % n, self.b, self.o); self.o += 4 * n; return v

    def cstr(self):
        e = self.b.index(b'\0', self.o)
        s = self.b[self.o:e].decode('latin-1'); self.o = e + 1; return s


def _quat3(x, y, z):
    w2 = QQ - (x * x + y * y + z * z)
    w = math.floor(math.sqrt(w2) + 0.5) if w2 > 0 else 0
    return (x / Q, y / Q, z / Q, w / Q)


def _quat2(s):
    c2 = QQ - s * s
    c = math.floor(math.sqrt(c2) + 0.5) if c2 > 0 else 0
    return (0.0, 0.0, s / Q, c / Q)


def _nlerp(a, b, t):
    if sum(i * j for i, j in zip(a, b)) < 0:
        b = tuple(-v for v in b)
    v = [i + (j - i) * t for i, j in zip(a, b)]
    n = math.sqrt(sum(i * i for i in v)) or 1.0
    return tuple(i / n for i in v)


def _lerp(a, b, t):
    return tuple(i + (j - i) * t for i, j in zip(a, b))


def _expand(idx, keys, nframes, interp):
    """Keys at frame indices -> one value per frame (0..nframes-1)."""
    out = []
    k = 0
    for f in range(nframes):
        while k + 1 < len(idx) and idx[k + 1] <= f:
            k += 1
        if f <= idx[0]:
            out.append(keys[0])
        elif k + 1 >= len(idx):
            out.append(keys[-1])
        else:
            a, b = idx[k], idx[k + 1]
            out.append(interp(keys[k], keys[k + 1], (f - a) / float(b - a)))
    return out


def read(path):
    with open(path, 'rb') as f:
        return parse(f.read())


def parse(data):
    r = _R(data)
    a = XAnim()
    ver = r.u16()
    if ver != 19:
        raise ValueError('xanim version %d (expected 19)' % ver)
    H, nb = r.u16(), r.u16()
    a.flags, a.asset_type = r.u8(), r.u8()
    a.fps = r.u16()
    a.looped = bool(a.flags & 1)
    L = H + 1 if a.looped else H
    N = L - 1
    a.frames = N
    t6c = a.flags & 0x80
    if a.flags & 2 or (t6c and a.flags & 4):
        raise ValueError('delta xanims are not supported')
    if not t6c and a.flags & 8:
        r.f32s(1)
    nfr = N + 1

    def indices(C):
        if C >= L:
            return list(range(C))
        if N < 256:
            v = list(r.b[r.o:r.o + C]); r.o += C; return v
        v = list(struct.unpack_from('<%dH' % C, r.b, r.o)); r.o += 2 * C; return v

    nbytes = (nb + 7) // 8
    r.o += nbytes  # flip bits: only affect the sign of frame 0
    half = r.b[r.o:r.o + nbytes]; r.o += nbytes
    a.bones = [r.cstr() for _ in range(nb)]
    for i, name in enumerate(a.bones):
        is_half = bool(half[i >> 3] & (1 << (i & 7)))
        C = r.u16()
        if C == 0:
            a.quats[name] = None; qk = 'none'
        elif C == 1:
            q = _quat2(*r.i16s(1)) if is_half else _quat3(*r.i16s(3))
            a.quats[name] = [q] * nfr; qk = 'const2d' if is_half else 'const'
        else:
            idx = indices(C)
            keys = [(_quat2(*r.i16s(1)) if is_half else _quat3(*r.i16s(3))) for _ in range(C)]
            a.quats[name] = _expand(idx, keys, nfr, _nlerp); qk = 'anim2d' if is_half else 'anim'
        C = r.u16()
        if C == 0:
            a.trans[name] = None; tk = 'none'
        elif C == 1:
            a.trans[name] = [r.f32s(3)] * nfr; tk = 'const'
        else:
            idx = indices(C)
            small = r.u8()
            mins = r.f32s(3); size = r.f32s(3)
            scale = 1.0 / 255 if small else 1.0 / 65535
            if small:
                raw = [tuple(r.b[r.o + 3 * k:r.o + 3 * k + 3]) for k in range(C)]; r.o += 3 * C
            else:
                raw = [struct.unpack_from('<3H', r.b, r.o + 6 * k) for k in range(C)]; r.o += 6 * C
            keys = [tuple(mins[j] + v[j] * size[j] * scale for j in range(3)) for v in raw]
            a.trans[name] = _expand(idx, keys, nfr, _lerp); tk = 'anim'
        a.raw_tracks[name] = (qk, tk)
    K = r.u8()
    a.notes = [(r.cstr(), r.u16()) for _ in range(K)]
    if r.o != len(data):
        raise ValueError('trailing data: %d of %d bytes parsed' % (r.o, len(data)))
    return a


# ------------------------------------------------------------------ writing

def _qkey(q):
    x, y, z, w = q
    if w < 0:
        x, y, z = -x, -y, -z
    return tuple(max(-32767, min(32767, int(round(v * Q)))) for v in (x, y, z))


def qnorm4(q):
    n = math.sqrt(sum(v * v for v in q)) or 1.0
    return tuple(v / n for v in q)


def _close_q(a, b, tol):
    d = abs(sum(i * j for i, j in zip(a, b)))
    return d > 1.0 - tol


def _reduce(vals, interp, err):
    """Greedy keyframe reduction: keep a frame when interpolation from the last kept key
    would miss any skipped frame by more than err(a, b). Returns kept frame indices."""
    n = len(vals)
    if n <= 2:
        return list(range(n))
    keep = [0]
    start = 0
    f = 2
    while f < n:
        ok = True
        for m in range(start + 1, f):
            t = (m - start) / float(f - start)
            if err(interp(vals[start], vals[f], t), vals[m]):
                ok = False
                break
        if not ok:
            keep.append(f - 1)
            start = f - 1
        f += 1
    keep.append(n - 1)
    return keep


def write(anim, path, reduce_keys=True, qtol=2e-7, ttol=0.002):
    data = encode(anim, reduce_keys, qtol, ttol)
    with open(path, 'wb') as f:
        f.write(data)
    return data


def encode(anim, reduce_keys=True, qtol=2e-7, ttol=0.002):
    N = anim.frames
    nfr = N + 1
    L = N + 1
    looped = anim.looped
    H = N if looped else N + 1
    flags = 1 if looped else 0
    out = bytearray(struct.pack('<HHHBBH', 19, H, len(anim.bones), flags, anim.asset_type, int(round(anim.fps))))
    nb = len(anim.bones)
    nbytes = (nb + 7) // 8
    flip = bytearray(nbytes)
    half = bytearray(nbytes)
    body = bytearray()

    def put_indices(idx):
        if len(idx) >= L:
            return b''
        if N < 256:
            return bytes(idx)
        return struct.pack('<%dH' % len(idx), *idx)

    for i, name in enumerate(anim.bones):
        qs = anim.quats.get(name)
        if qs is None:
            half[i >> 3] |= 1 << (i & 7)   # OAT writer marks NO_QUAT bones as half
            body += struct.pack('<H', 0)
        else:
            assert len(qs) == nfr, (name, len(qs), nfr)
            if all(_close_q(qnorm4(qs[0]), qnorm4(q), 1e-8) for q in qs):
                body += struct.pack('<H', 1) + struct.pack('<3h', *_qkey(qs[0]))
            else:
                idx = _reduce(qs, _nlerp, lambda a, b: not _close_q(a, b, qtol)) if reduce_keys else list(range(nfr))
                if len(idx) == 1:
                    idx = [0, nfr - 1]
                body += struct.pack('<H', len(idx)) + put_indices(idx)
                for k in idx:
                    body += struct.pack('<3h', *_qkey(qs[k]))
        ts = anim.trans.get(name)
        if ts is None:
            body += struct.pack('<H', 0)
        else:
            assert len(ts) == nfr, (name, len(ts), nfr)
            if all(max(abs(a - b) for a, b in zip(ts[0], t)) < 1e-4 for t in ts):
                body += struct.pack('<H', 1) + struct.pack('<3f', *ts[0])
            else:
                idx = _reduce(ts, _lerp, lambda a, b: max(abs(i - j) for i, j in zip(a, b)) > ttol) \
                    if reduce_keys else list(range(nfr))
                if len(idx) == 1:
                    idx = [0, nfr - 1]
                keys = [ts[k] for k in idx]
                mins = [min(k[j] for k in keys) for j in range(3)]
                size = [max(k[j] for k in keys) - mins[j] for j in range(3)]
                small = max(size) / 255.0 <= ttol * 0.5
                top = 255 if small else 65535
                body += struct.pack('<H', len(idx)) + put_indices(idx)
                body += struct.pack('<B3f3f', 1 if small else 0, *(mins + size))
                for k in keys:
                    q = [int(round((k[j] - mins[j]) / size[j] * top)) if size[j] > 0 else 0 for j in range(3)]
                    body += struct.pack('<3B' if small else '<3H', *q)
    out += flip + half
    for name in anim.bones:
        out += name.encode('latin-1') + b'\0'
    out += body
    notes = [(n, f) for n, f in anim.notes if n != 'end']
    if len(notes) > 254:
        raise ValueError('too many notetracks')
    out += struct.pack('<B', len(notes))
    for n, f in notes:
        out += n.encode('latin-1') + b'\0' + struct.pack('<H', max(0, min(N, int(f))))
    return bytes(out)


def max_diff(a, b):
    """(max quat angle error in degrees, max translation error) between two decoded anims."""
    qe = te = 0.0
    for name in a.bones:
        qa, qb = a.quats.get(name), b.quats.get(name)
        if (qa is None) != (qb is None):
            return float('inf'), float('inf')
        if qa:
            for x, y in zip(qa, qb):
                nx = math.sqrt(sum(i * i for i in x)) or 1.0
                ny = math.sqrt(sum(i * i for i in y)) or 1.0
                d = min(1.0, abs(sum(i * j for i, j in zip(x, y))) / (nx * ny))
                qe = max(qe, math.degrees(2 * math.acos(d)))
        ta, tb = a.trans.get(name), b.trans.get(name)
        if (ta is None) != (tb is None):
            return float('inf'), float('inf')
        if ta:
            for x, y in zip(ta, tb):
                te = max(te, max(abs(i - j) for i, j in zip(x, y)))
    return qe, te
