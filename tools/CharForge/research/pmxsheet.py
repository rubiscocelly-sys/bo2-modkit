"""Material sheet rendered straight from the ORIGINAL PMX (MMD proportions, full-size textures, texture alpha
and material alpha blended): full front/back + one cell per material (that material alone over a grey
silhouette), labelled "#index name" plus "半透明" when the texture or the material is see-through.
python -I pmxsheet.py <model.pmx> <out.png> [title]
The PMX folder is untrusted data: this only reads it."""
import sys, os
CF = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, CF)
from PIL import Image, ImageDraw, ImageFont
import pmx

src, out = sys.argv[1], sys.argv[2]
title = sys.argv[3] if len(sys.argv) > 3 else os.path.basename(src)
m = pmx.load(src)
base = os.path.dirname(os.path.abspath(src))

texs = []
for rel in m.textures:
    try:
        texs.append(Image.open(os.path.join(base, rel.replace('\\', os.sep))).convert('RGBA'))
    except Exception:
        texs.append(None)

def see_through(mi):
    """fraction of texture pixels with alpha < 250 inside this material's UV area (sampled)."""
    mat = m.materials[mi]
    im = texs[mat['tex']] if 0 <= mat['tex'] < len(texs) else None
    a, b = mat['faces']
    if mat['diffuse'][3] < 0.99:
        return 1.0
    if im is None:
        return 0.0
    W, H = im.size
    n = t = 0
    for f in m.faces[a:b][::max(1, (b - a) // 4000)]:
        u = sum(m.uv[v][0] for v in f) / 3; w = sum(m.uv[v][1] for v in f) / 3
        px = im.getpixel((int((u % 1) * (W - 1)), int((w % 1) * (H - 1))))
        n += 1; t += px[3] < 250
    return t / max(n, 1)

def norm(v):
    l = (v[0] ** 2 + v[1] ** 2 + v[2] ** 2) ** 0.5 or 1.0
    return (v[0] / l, v[1] / l, v[2] / l)

# per-face data: material, centroid colour (RGBA incl. material alpha), shade
faces = []
for mi, mat in enumerate(m.materials):
    a, b = mat['faces']
    im = texs[mat['tex']] if 0 <= mat['tex'] < len(texs) else None
    dr, dg, db, da = mat['diffuse']
    for f in m.faces[a:b]:
        p = [m.pos[v] for v in f]
        if im is not None:
            W, H = im.size
            u = sum(m.uv[v][0] for v in f) / 3; w = sum(m.uv[v][1] for v in f) / 3
            c = im.getpixel((int((u % 1) * (W - 1)), int((w % 1) * (H - 1))))
            col = (c[0], c[1], c[2], int(c[3] * da))
        else:
            col = (int(255 * min(1, dr)), int(255 * min(1, dg)), int(255 * min(1, db)), int(255 * da))
        e1 = [p[1][k] - p[0][k] for k in range(3)]; e2 = [p[2][k] - p[0][k] for k in range(3)]
        n = norm((e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]))
        faces.append((mi, p, col, n))

# MMD: +Y up, model faces -Z, model's left = +X. front camera at -Z: screen x = X, depth = Z
VIEWS = {'front': lambda q: (q[0], q[1], q[2]), 'back': lambda q: (-q[0], q[1], -q[2])}
L = norm((0.4, 0.6, -0.7))
xs = [p[0] for p in m.pos]; ys = [p[1] for p in m.pos]
xmax = max(abs(min(xs)), abs(max(xs))); ymin, ymax = min(ys), max(ys)

def render(sel, view, H, ghost=False, clear=False):
    proj = VIEWS[view]
    sc = (H - 10) / (ymax - ymin)
    W = int(2 * xmax * sc) + 10
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0) if clear else (40, 40, 48, 255))
    d = ImageDraw.Draw(img, 'RGBA')
    items = []
    for mi, p, col, n in sel:
        q = [proj(v) for v in p]
        if ghost:
            c = (78, 78, 88, 255)
        else:
            s = 0.45 + 0.55 * abs(n[0] * L[0] + n[1] * L[1] + n[2] * L[2])
            c = (int(col[0] * s), int(col[1] * s), int(col[2] * s), col[3])
            if c[3] < 8:
                continue
        items.append((max(v[2] for v in q), [(W / 2 + v[0] * sc, H - 5 - (v[1] - ymin) * sc) for v in q], c))
    items.sort(key=lambda x: -x[0])  # far first
    for _, poly, c in items:
        d.polygon(poly, fill=c)
    return img

font = ImageFont.truetype(os.path.join(os.environ.get('WINDIR', ''), 'Fonts', 'msyh.ttc'), 22)
fbig = ImageFont.truetype(os.path.join(os.environ.get('WINDIR', ''), 'Fonts', 'msyhbd.ttc'), 30)
H0, H1 = 1000, 380
ov = [render(faces, v, H0).convert('RGB') for v in ('front', 'back')]
ghost = {v: render(faces, v, H1, ghost=True) for v in ('front', 'back')}
cells = []
for mi, mat in enumerate(m.materials):
    sel = [f for f in faces if f[0] == mi]
    if not sel:
        continue
    pair = []
    for v in ('front', 'back'):
        g = ghost[v].copy()
        x = render(sel, v, H1, clear=True)
        g.alpha_composite(x)
        pair.append(g.convert('RGB'))
    w = pair[0].size[0] + pair[1].size[0] + 6
    cell = Image.new('RGB', (w, H1 + 34), (28, 28, 34))
    cell.paste(pair[0], (0, 34)); cell.paste(pair[1], (pair[0].size[0] + 6, 34))
    st = see_through(mi)
    label = '#%d  %s%s' % (mi, mat['name'], '   半透明' if st > 0.2 else '')
    ImageDraw.Draw(cell).text((6, 2), label, font=font, fill=(120, 220, 255) if st > 0.2 else (255, 230, 120))
    cells.append(cell)
cols = 5
cw = max(c.size[0] for c in cells); ch = max(c.size[1] for c in cells)
rows = (len(cells) + cols - 1) // cols
ovw = ov[0].size[0] + ov[1].size[0] + 10
W = max(ovw, cols * (cw + 8))
sheet = Image.new('RGB', (W, 50 + H0 + 20 + rows * (ch + 8)), (28, 28, 34))
d = ImageDraw.Draw(sheet)
d.text((10, 6), '%s  原始 PMX（正面 / 背面，保留透明度）；下面每格 = 单个材质，灰色是身体其余部分；蓝字 = 半透明' % title,
       font=fbig, fill=(255, 255, 255))
x0 = (W - ovw) // 2
sheet.paste(ov[0], (x0, 50)); sheet.paste(ov[1], (x0 + ov[0].size[0] + 10, 50))
for k, c in enumerate(cells):
    sheet.paste(c, ((k % cols) * (cw + 8), 50 + H0 + 20 + (k // cols) * (ch + 8)))
sheet.save(out)
print('wrote', out, sheet.size, '%d materials' % len(cells))
