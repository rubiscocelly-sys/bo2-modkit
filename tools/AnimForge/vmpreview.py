"""First-person preview of a BO2 viewmodel animation (stock meshes, PIL software render).

  python -I vmpreview.py out.png <xanim file> [<xanim file> ...] [--frames 0,8,16 | --step 6] [--side]

Each xanim is one row; columns are frames. Uses the stock viewhands / gun / magazine meshes, skinned
with bo2rig FK (vertex = sum w * J_world * inverseBind * v, COD space: X forward, Y left, Z up).
"""
import base64
import json
import math
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import animforge  # noqa: E402
import bo2rig  # noqa: E402
import xanim  # noqa: E402

COLORS = {'hands': (196, 160, 132), 'gun': (95, 98, 104), 'mag': (150, 120, 70)}


def _gltf(path):
    b = open(path, 'rb').read()
    if b[:4] == b'glTF':
        n, = struct.unpack_from('<I', b, 12)
        j = json.loads(b[20:20 + n])
        o = 20 + n
        bl, = struct.unpack_from('<I', b, o)
        bufs = [b[o + 8:o + 8 + bl]]
        return j, bufs
    j = json.loads(b)
    bufs = []
    for bf in j['buffers']:
        uri = bf['uri']
        if uri.startswith('data:'):
            bufs.append(base64.b64decode(uri.split(',', 1)[1]))
        else:
            bufs.append(open(os.path.join(os.path.dirname(path), uri), 'rb').read())
    return j, bufs


def _acc(j, bufs, idx):
    a = j['accessors'][idx]
    bv = j['bufferViews'][a['bufferView']]
    comp = {5120: 'b', 5121: 'B', 5122: 'h', 5123: 'H', 5125: 'I', 5126: 'f'}[a['componentType']]
    n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[a['type']]
    size = struct.calcsize('<' + comp)
    stride = bv.get('byteStride') or size * n
    off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    buf = bufs[bv['buffer']]
    out = []
    for i in range(a['count']):
        out.append(struct.unpack_from('<%d%s' % (n, comp), buf, off + i * stride))
    if a.get('normalized') and comp in 'BH':
        mx = 255.0 if comp == 'B' else 65535.0
        out = [tuple(v / mx for v in t) for t in out]
    return out


def load_mesh(path, kind, maxtri=None):
    j, bufs = _gltf(path)
    skin = j['skins'][0]
    names = [j['nodes'][k]['name'] for k in skin['joints']]
    ibm = _acc(j, bufs, skin['inverseBindMatrices'])
    ibm = [[[m[c * 4 + r] for c in range(4)] for r in range(4)] for m in ibm]
    tris = []
    verts = []
    for mesh in j['meshes']:
        for p in mesh['primitives']:
            A = p['attributes']
            pos = _acc(j, bufs, A['POSITION'])
            J = _acc(j, bufs, A['JOINTS_0'])
            W = _acc(j, bufs, A['WEIGHTS_0'])
            base = len(verts)
            for v, jj, ww in zip(pos, J, W):
                verts.append((v, [(names[a], x) for a, x in zip(jj, ww) if x > 0]))
            idx = [i[0] for i in _acc(j, bufs, p['indices'])]
            for k in range(0, len(idx), 3):
                tris.append((base + idx[k], base + idx[k + 1], base + idx[k + 2]))
    return dict(kind=kind, verts=verts, tris=tris, ibm=dict(zip(names, ibm)))


def m4(t):
    x, y, z, w = t.q
    R = ((1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)),
         (2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)),
         (2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)))
    return [[R[0][0], R[0][1], R[0][2], t.p[0]], [R[1][0], R[1][1], R[1][2], t.p[1]],
            [R[2][0], R[2][1], R[2][2], t.p[2]], [0, 0, 0, 1]]


def mm(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def skin(mesh, world):
    jm = {n: mm(m4(world[n]), ib) for n, ib in mesh['ibm'].items() if n in world}
    out = []
    for v, inf in mesh['verts']:
        x = y = z = 0.0
        for n, w in inf:
            M = jm.get(n)
            if M is None:
                continue
            x += w * (M[0][0] * v[0] + M[0][1] * v[1] + M[0][2] * v[2] + M[0][3])
            y += w * (M[1][0] * v[0] + M[1][1] * v[1] + M[1][2] * v[2] + M[1][3])
            z += w * (M[2][0] * v[0] + M[2][1] * v[1] + M[2][2] * v[2] + M[2][3])
        out.append((x, y, z))
    return out


def render(meshes, world, W=480, H=300, fov=65.0, side=False):
    from PIL import Image, ImageDraw
    img = Image.new('RGB', (W, H), (52, 58, 66))
    d = ImageDraw.Draw(img)
    cam = world.get('tag_camera')
    f = (W / 2) / math.tan(math.radians(fov / 2))
    light = (-0.5, 0.4, 0.75)
    ln = math.sqrt(sum(c * c for c in light))
    light = tuple(c / ln for c in light)
    items = []
    for mesh in meshes:
        P = skin(mesh, world)
        if cam is not None and not side:
            ci = cam.inv()
            P = [ci.apply(p) for p in P]
        col = COLORS[mesh['kind']]
        for a, b, c in mesh['tris']:
            pa, pb, pc = P[a], P[b], P[c]
            if side:   # orthographic, camera on the left (+Y) looking at -Y
                pr = [(W / 2 + (p[0] - 12) * 9, H / 2 - (p[2] + 2) * 9, p[1]) for p in (pa, pb, pc)]
                depth = -max(pa[1], pb[1], pc[1])
            else:
                if min(pa[0], pb[0], pc[0]) < 1.0:
                    continue
                pr = [(W / 2 - p[1] / p[0] * f, H / 2 - p[2] / p[0] * f, p[0]) for p in (pa, pb, pc)]
                depth = max(pa[0], pb[0], pc[0])
            u = tuple(pb[i] - pa[i] for i in range(3))
            v = tuple(pc[i] - pa[i] for i in range(3))
            n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
            nl = math.sqrt(sum(c * c for c in n)) or 1.0
            sh = 0.35 + 0.65 * abs(sum(n[i] * light[i] for i in range(3)) / nl)
            items.append((depth, [(x, y) for x, y, _ in pr], tuple(int(c * sh) for c in col)))
    items.sort(key=lambda t: -t[0])
    for _, poly, col in items:
        d.polygon(poly, fill=col)
    return img


def pack_preview(manifest, dst, cols=7, W=240, H=160):
    """contact sheet of every anim of a pack (dst/sheet.png) + a thumbnail (dst/preview.png) for WeaponForge."""
    from PIL import Image, ImageDraw
    gun = manifest['gun']
    rig = animforge.make_rig(gun)
    me = os.path.join(animforge.STOCK, 'model_export')
    g = animforge.GUNS[gun]
    meshes = [load_mesh(bo2rig.VIEWHANDS_GLTF, 'hands'), load_mesh(os.path.join(me, g['gun']), 'gun'),
              load_mesh(os.path.join(me, g['mag']), 'mag')]
    xs = manifest['xanims']
    sheet = Image.new('RGB', (W * cols + 150, H * len(xs)), (20, 20, 24))
    d = ImageDraw.Draw(sheet)
    thumb = None
    for r, x in enumerate(xs):
        a = xanim.read(os.path.join(dst, 'raw', 'xanim', x))
        d.text((4, r * H + 4), x.split('_%s_' % gun)[-1], fill=(255, 255, 255))
        d.text((4, r * H + 20), '%d frames' % (a.frames + 1), fill=(180, 180, 180))
        for c in range(cols):
            fr = int(round(c * a.frames / float(cols - 1)))
            im = render(meshes, rig.pose(a, fr), W, H, fov=80)
            ImageDraw.Draw(im).text((3, H - 13), str(fr), fill=(255, 255, 0))
            sheet.paste(im, (150 + c * W, r * H))
            if thumb is None and x.endswith('_reload') and c == 3:
                thumb = render(meshes, rig.pose(a, fr), 320, 240, fov=80)
    sheet.save(os.path.join(dst, 'sheet.png'))
    (thumb or sheet.crop((150, 0, 150 + W, H))).save(os.path.join(dst, 'preview.png'))


def main():
    from PIL import Image, ImageDraw
    args = sys.argv[1:]
    out = args[0]
    files = []
    frames = None
    step = 6
    side = False
    k = 1
    while k < len(args):
        if args[k] == '--frames':
            frames = [int(x) for x in args[k + 1].split(',')]; k += 2
        elif args[k] == '--step':
            step = int(args[k + 1]); k += 2
        elif args[k] == '--side':
            side = True; k += 1
        else:
            files.append(args[k]); k += 1
    rig = animforge.make_rig('hk416')
    me = os.path.join(animforge.STOCK, 'model_export')
    g = animforge.GUNS['hk416']
    meshes = [load_mesh(bo2rig.VIEWHANDS_GLTF, 'hands'), load_mesh(os.path.join(me, g['gun']), 'gun'),
              load_mesh(os.path.join(me, g['mag']), 'mag')]
    anims = [(os.path.basename(f), xanim.read(f)) for f in files]
    nmax = max(a.frames for _, a in anims) + 1
    cols = frames or list(range(0, nmax, step))
    W, H = (360, 240) if not side else (300, 240)
    sheet = Image.new('RGB', (W * len(cols), (H + 16) * len(anims)), (20, 20, 24))
    d = ImageDraw.Draw(sheet)
    for r, (name, a) in enumerate(anims):
        d.text((4, r * (H + 16) + 2), '%s (%d frames)' % (name, a.frames + 1), fill=(255, 255, 255))
        for c, fr in enumerate(cols):
            if fr > a.frames:
                continue
            world = rig.pose(a, fr)
            im = render(meshes, world, W, H, side=side)
            ImageDraw.Draw(im).text((4, H - 14), str(fr), fill=(255, 255, 0))
            sheet.paste(im, (c * W, r * (H + 16) + 16))
    sheet.save(out)
    print('wrote', out, sheet.size)


if __name__ == '__main__':
    main()
