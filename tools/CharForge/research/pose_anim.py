"""Pose glTF bodies with a stock T6 xanim frame: rotation = anim quat (absolute local), translation =
XModel base + anim translation (offset). Writes posed copies next to the inputs (suffix _<tag>).

python -I pose_anim.py <xanim file> <frame> <tag> a.gltf [b.gltf ...]
"""
import sys, os, json, re, struct
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import paths
sys.path.insert(0, os.path.join(paths.TOOLS, 'AnimForge'))
import xanim


def parse_any(data):
    if not (data[6] & 2):
        return xanim.parse(data)
    nb = struct.unpack_from('<H', data, 4)[0]
    nbytes = (nb + 7) // 8
    hdr = bytearray(data[:10]); hdr[6] &= ~2 & 0xFF
    for m in re.finditer(rb'(?:tag_|j_|pelvis|back_|neck|head|shoulder|torso)[a-z0-9_]*\x00', data):
        o = m.start() - 2 * nbytes
        if o < 10:
            continue
        try:
            return xanim.parse(bytes(hdr) + data[o:])
        except Exception:
            continue
    raise ValueError('cannot split delta part')


def main():
    path, frame, tag = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    a = parse_any(open(path, 'rb').read())
    frame = min(frame, a.frames)
    for f in sys.argv[4:]:
        g = json.load(open(f))
        for n in g['nodes']:
            b = n.get('name')
            if b in (None, 'tag_origin') or b not in a.bones:
                continue
            q = a.quats.get(b)
            t = a.trans.get(b)
            if q:
                n['rotation'] = list(q[frame])
            if t:
                base = n.get('translation', [0, 0, 0])
                n['translation'] = [x + y for x, y in zip(base, t[frame])]
        out = f[:-5] + '_' + tag + '.gltf'
        json.dump(g, open(out, 'w'))
    print('frames', a.frames, 'used', frame)


if __name__ == '__main__':
    main()
