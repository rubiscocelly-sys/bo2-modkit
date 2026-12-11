"""Render quick previews of glTF xmodels (as dumped by OAT Unlinker) with PIL.

python preview.py out.png view model.gltf [model2.gltf ...] [--tex images_dir] [--bones] [--pose bone=deg_x,deg_y,deg_z ...]
  view: front | side | back | vh (first-person camera)
  --tex: CharForge work dir (uses raw/materials + preview_tex/*.png; else flat colors)
  --bones: colour by dominant bone instead of texture
  --pose: rotate a bone (local, degrees) to test the skinning
"""
import base64, json, math, os, struct, sys, colorsys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from charforge import gltf_load, gltf_accessor, quat_mat, mmul, mvec, add, sub, norm, cross, dot  # noqa


def mat4_from_trs(R, t):
    return [[R[0][0], R[0][1], R[0][2], t[0]], [R[1][0], R[1][1], R[1][2], t[1]],
            [R[2][0], R[2][1], R[2][2], t[2]], [0, 0, 0, 1]]


def m4mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def m4pt(m, p):
    return (m[0][0] * p[0] + m[0][1] * p[1] + m[0][2] * p[2] + m[0][3],
            m[1][0] * p[0] + m[1][1] * p[1] + m[1][2] * p[2] + m[1][3],
            m[2][0] * p[0] + m[2][1] * p[1] + m[2][2] * p[2] + m[2][3])


def euler(dx, dy, dz):
    def rx(a): c, s = math.cos(a), math.sin(a); return ((1, 0, 0), (0, c, -s), (0, s, c))
    def ry(a): c, s = math.cos(a), math.sin(a); return ((c, 0, s), (0, 1, 0), (-s, 0, c))
    def rz(a): c, s = math.cos(a), math.sin(a); return ((c, -s, 0), (s, c, 0), (0, 0, 1))
    return mmul(rz(math.radians(dz)), mmul(ry(math.radians(dy)), rx(math.radians(dx))))


def load_skinned(path, pose):
    g, bufs = gltf_load(path)
    nodes = g['nodes']
    parent = {c: i for i, n in enumerate(nodes) for c in n.get('children', [])}
    W = {}

    def world(i):
        if i in W:
            return W[i]
        n = nodes[i]
        R = quat_mat(n.get('rotation', [0, 0, 0, 1]))
        if n.get('name') in pose:
            R = mmul(R, pose[n['name']])
        m = mat4_from_trs(R, n.get('translation', [0, 0, 0]))
        if i in parent:
            m = m4mul(world(parent[i]), m)
        W[i] = m
        return m

    skin = g['skins'][0]
    ibm = gltf_accessor(g, bufs, skin['inverseBindMatrices'])
    jm = []
    for j, b in zip(skin['joints'], ibm):
        inv = [[b[c * 4 + r] for c in range(4)] for r in range(4)]  # column-major
        jm.append(m4mul(world(j), inv))
    names = [nodes[j]['name'] for j in skin['joints']]
    tris = []
    for mesh in g['meshes']:
        for p in mesh['primitives']:
            A = p['attributes']
            pos = gltf_accessor(g, bufs, A['POSITION'])
            uv = gltf_accessor(g, bufs, A['TEXCOORD_0']) if 'TEXCOORD_0' in A else [(0, 0)] * len(pos)
            J = gltf_accessor(g, bufs, A['JOINTS_0'])
            Wt = gltf_accessor(g, bufs, A['WEIGHTS_0'])
            idx = [i[0] for i in gltf_accessor(g, bufs, p['indices'])]
            mat = g['materials'][p['material']]['name'] if 'material' in p else '?'
            sp = []
            for v, j, w in zip(pos, J, Wt):
                q = (0.0, 0.0, 0.0)
                for a, x in zip(j, w):
                    if x > 0:
                        q = add(q, tuple(c * x for c in m4pt(jm[a], v)))
                sp.append(q)
            dom = [names[max(range(4), key=lambda k: w[k])] if True else 0 for j, w in zip(J, Wt)]
            dom = [names[j[max(range(4), key=lambda k: w[k])]] for j, w in zip(J, Wt)]
            for k in range(0, len(idx), 3):
                a, b, c = idx[k:k + 3]
                tris.append((sp[a], sp[b], sp[c], mat, ((uv[a][0] + uv[b][0] + uv[c][0]) / 3,
                                                        (uv[a][1] + uv[b][1] + uv[c][1]) / 3), dom[a]))
    joints = {names[k]: m4pt(world(j), (0, 0, 0)) for k, j in enumerate(skin['joints'])}
    LAST_WORLD.clear()
    LAST_WORLD.update({names[k]: world(j) for k, j in enumerate(skin['joints'])})
    return g, tris, joints


LAST_WORLD = {}


def main():
    from PIL import Image, ImageDraw
    args = sys.argv[1:]
    out, view = args[0], args[1]
    files, tex_dir, bones, pose, boxes_file = [], None, False, {}, None
    k = 2
    while k < len(args):
        if args[k] == '--tex':
            tex_dir = args[k + 1]; k += 2
        elif args[k] == '--boxes':
            boxes_file = args[k + 1]; k += 2
        elif args[k] == '--bones':
            bones = True; k += 1
        elif args[k] == '--pose':
            k += 1
            while k < len(args) and '=' in args[k]:
                n, v = args[k].split('=')
                pose[n] = euler(*[float(x) for x in v.split(',')]); k += 1
        else:
            files.append(args[k]); k += 1
    texcache = {}

    def tex_color(g, mat, uv):
        if tex_dir is None:
            return None
        if mat not in texcache:
            texcache[mat] = None
            mj = os.path.join(tex_dir, 'raw', 'materials', mat + '.json')
            if os.path.isfile(mj):
                m = json.load(open(mj, encoding='utf-8'))
                for t in m['textures']:
                    if t['semantic'] == 'colorMap':
                        for ext in ('.png', '.dds'):
                            p = os.path.join(tex_dir, 'preview_tex', t['image'] + ext)
                            if os.path.isfile(p):
                                try:
                                    texcache[mat] = Image.open(p).convert('RGB')
                                except Exception:
                                    pass
        im = texcache[mat]
        if im is None:
            return None
        x = int((uv[0] % 1.0) * (im.size[0] - 1)); y = int((uv[1] % 1.0) * (im.size[1] - 1))
        return im.getpixel((x, y))

    # camera: project to (u, v, depth). glTF space: +X front, +Y up, -Z = model left
    # (u right, v up, distance from camera)
    if view == 'front':
        proj = lambda p: (-p[2], p[1], -p[0])
    elif view == 'back':
        proj = lambda p: (p[2], p[1], p[0])
    elif view == 'side':
        proj = lambda p: (-p[0], p[1], p[2])  # camera on the model's left side
    else:  # vh: camera at origin looking +X
        proj = lambda p: (p[2] / max(p[0], 1.0) * 30, p[1] / max(p[0], 1.0) * 30, p[0])
    light = norm((0.6, 0.5, 0.8)) if view != 'side' else norm((0.3, 0.5, -0.8))
    panels = []
    joint_world = []
    for f in files:  # 'a.gltf+b.gltf' = several models in one panel (body + attachments)
        tris, joints = [], {}
        jw = {}
        for part in f.split('+'):
            g, t, j = load_skinned(part, pose)
            tris += t
            joints.update(j)
            jw.update(LAST_WORLD)
        joint_world.append(jw)
        panels.append((os.path.basename(f.split('+')[0]), g, tris, joints))
    allp = [proj(v) for _, _, tris, _ in panels for t in tris for v in t[:3]]
    umin = min(p[0] for p in allp); umax = max(p[0] for p in allp)
    vmin = min(p[1] for p in allp); vmax = max(p[1] for p in allp)
    H = 900
    sc = (H - 40) / (vmax - vmin)
    PW = int((umax - umin) * sc) + 40
    img = Image.new('RGB', (PW * len(panels), H), (40, 40, 48))
    d = ImageDraw.Draw(img)
    for pi, (name, g, tris, joints) in enumerate(panels):
        ox = pi * PW + 20 - umin * sc
        to2 = lambda p: (ox + p[0] * sc, H - 20 - (p[1] - vmin) * sc)
        items = []
        for a, b, c, mat, uv, dom in tris:
            pa, pb, pc = proj(a), proj(b), proj(c)
            n = norm(cross(sub(b, a), sub(c, a)))
            shade = 0.35 + 0.65 * abs(dot(n, light))
            if bones:
                h = (hash(dom) % 360) / 360.0
                col = tuple(int(255 * x) for x in colorsys.hsv_to_rgb(h, 0.6, 0.95))
            else:
                col = tex_color(g, mat, uv) or (200, 190, 180)
            col = tuple(int(x * shade) for x in col)
            items.append((max(pa[2], pb[2], pc[2]), [to2(pa), to2(pb), to2(pc)], col))
        items.sort(key=lambda x: -x[0])
        for _, poly, col in items:
            d.polygon(poly, fill=col)
        if boxes_file:
            # hitboxes: {bone: [min, max]} in bone space, drawn with the bind/posed joint matrices
            bx = json.load(open(boxes_file))
            for bn, (mn, mx) in bx.items():
                if bn not in panels[pi][3]:
                    continue
                M = joint_world[pi][bn]
                cs = [(x, y, z) for x in (mn[0], mx[0]) for y in (mn[1], mx[1]) for z in (mn[2], mx[2])]
                pts = [to2(proj(m4pt(M, c))) for c in cs]
                for a_, b_ in ((0, 1), (2, 3), (4, 5), (6, 7), (0, 2), (1, 3), (4, 6), (5, 7), (0, 4), (1, 5), (2, 6), (3, 7)):
                    d.line([pts[a_], pts[b_]], fill=(255, 220, 0) if 'head' not in bn and 'helmet' not in bn else (255, 40, 40), width=2)
        d.text((pi * PW + 8, 6), name, fill=(255, 255, 255))
    img.save(out)
    print('wrote', out, img.size)


if __name__ == '__main__':
    main()
