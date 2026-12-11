"""Splice test: keep a delta xanim's header+delta bytes, re-encode the bone part (optionally add a test bone)."""
import sys, os, re, struct, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
import paths
sys.path.insert(0, os.path.join(paths.TOOLS, 'AnimForge'))
import xanim

def split(data):
    nb = struct.unpack_from('<H', data, 4)[0]
    nbytes = (nb + 7) // 8
    hdr = bytearray(data[:10]); hdr[6] &= ~2 & 0xFF
    for m in re.finditer(rb'(?:tag_|j_|pelvis|back_|neck|head|shoulder|torso)[a-z0-9_]*\x00', data):
        o = m.start() - 2 * nbytes
        if o < 10:
            continue
        try:
            a = xanim.parse(bytes(hdr) + data[o:])
            return a, o
        except Exception:
            continue
    raise ValueError('no split')

def splice(orig, a, o):
    body = xanim.encode(a)
    h = bytearray(orig[:10])
    struct.pack_into('<H', h, 4, len(a.bones))
    return bytes(h) + orig[10:o] + body[10:]

def maxdiff(a, b):
    m = 0.0
    for n in a.bones:
        qa, qb = a.quats.get(n), b.quats.get(n)
        if qa:
            for x, y in zip(qa, qb):
                d = abs(sum(i * j for i, j in zip(x, y)))
                m = max(m, 1 - d)
        ta, tb = a.trans.get(n), b.trans.get(n)
        if ta:
            for x, y in zip(ta, tb):
                m = max(m, max(abs(i - j) for i, j in zip(x, y)))
    return m

src, dst, addbone = sys.argv[1], sys.argv[2], len(sys.argv) > 3
orig = open(src, 'rb').read()
a, o = split(orig)
print('delta bytes', o - 10, 'bones', len(a.bones), 'frames', a.frames)
if addbone:
    n = a.frames + 1
    a.bones.append('j_sk_test')
    qs = []
    for f in range(n):
        ang = math.radians(40) * math.sin(2 * math.pi * f / a.frames)
        qs.append((math.sin(ang / 2), 0.0, 0.0, math.cos(ang / 2)))
    a.quats['j_sk_test'] = qs
    a.trans['j_sk_test'] = None
out = splice(orig, a, o)
open(dst, 'wb').write(out)
b, o2 = split(out)
assert o2 == o and out[:10][6] == orig[6]
print('reparse ok, bones', len(b.bones), 'max diff', maxdiff(a, b), 'size', len(orig), '->', len(out))
