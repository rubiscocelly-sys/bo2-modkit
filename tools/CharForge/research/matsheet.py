"""Material sheet for picking clothes to remove: full textured front/back + one cell per PMX material
(that material alone, textured, over a grey silhouette of the whole body), labelled "#index name".
python -I matsheet.py <character config.json> <out.png>
Needs a finished build (work/<name>/raw/model_export/*_lod0.gltf)."""
import sys, os, json, glob
CF = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, CF)
from PIL import Image, ImageDraw, ImageFont
import pmx, charforge as C
import preview as PV

cfg_path, out = sys.argv[1], sys.argv[2]
cfg = json.load(open(cfg_path, encoding='utf-8'))
name = cfg['name']
model = pmx.load(os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(cfg_path)), cfg['pmx'])))
asc = C.material_ascii_names(model)
asset2idx = {'mc/mtl_%s_%s' % (name, a): i for i, a in enumerate(asc)}
work = os.path.join(CF, 'work', name)
files = sorted(f for f in glob.glob(os.path.join(work, 'raw', 'model_export', 'c_%s_fb*_lod0.gltf' % name)))
tris = []
for f in files:
    g, t, _ = PV.load_skinned(f, {})
    tris += t

# texture lookup (same as preview.py)
cache = {}
def tex(mat, uv):
    if mat not in cache:
        cache[mat] = None
        mj = os.path.join(work, 'raw', 'materials', mat + '.json')
        if os.path.isfile(mj):
            for t in json.load(open(mj, encoding='utf-8'))['textures']:
                if t['semantic'] == 'colorMap':
                    p = os.path.join(work, 'preview_tex', t['image'] + '.png')
                    if os.path.isfile(p):
                        cache[mat] = Image.open(p).convert('RGB')
    im = cache[mat]
    if im is None:
        return (200, 190, 180)
    return im.getpixel((int((uv[0] % 1) * (im.size[0] - 1)), int((uv[1] % 1) * (im.size[1] - 1))))

VIEWS = {'front': lambda p: (-p[2], p[1], -p[0]), 'back': lambda p: (p[2], p[1], p[0])}
light = C.norm((0.6, 0.5, 0.8))
allp = [p for t in tris for p in t[:3]]
zmax = max(abs(p[2]) for p in allp)
ymin, ymax = min(p[1] for p in allp), max(p[1] for p in allp)

def render(sub, view, H, ghost=False, clear=False):
    proj = VIEWS[view]
    sc = (H - 10) / (ymax - ymin)
    W = int(2 * zmax * sc) + 10
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0) if clear else (40, 40, 48, 255))
    d = ImageDraw.Draw(img)
    to2 = lambda q: (W / 2 + q[0] * sc, H - 5 - (q[1] - ymin) * sc)
    items = []
    for a, b, c, mat, uv, _ in sub:
        pa, pb, pc = proj(a), proj(b), proj(c)
        if ghost:
            col = (78, 78, 88)
        else:
            n = C.norm(C.cross(C.sub(b, a), C.sub(c, a)))
            s = 0.35 + 0.65 * abs(C.dot(n, light))
            col = tuple(int(x * s) for x in tex(mat, uv))
        items.append((max(pa[2], pb[2], pc[2]), [to2(pa), to2(pb), to2(pc)], col))
    items.sort(key=lambda x: -x[0])
    for _, poly, col in items:
        d.polygon(poly, fill=col)
    return img

font = ImageFont.truetype(os.path.join(os.environ.get('WINDIR', ''), 'Fonts', 'msyh.ttc'), 22)
fbig = ImageFont.truetype(os.path.join(os.environ.get('WINDIR', ''), 'Fonts', 'msyhbd.ttc'), 30)
# overview
H0 = 900
ov = [render(tris, v, H0).convert('RGB') for v in ('front', 'back')]
# cells
by = {}
for t in tris:
    by.setdefault(asset2idx.get(t[3], -1), []).append(t)
H1 = 380
ghost = {v: render(tris, v, H1, ghost=True) for v in ('front', 'back')}
cells = []
for mi in sorted(k for k in by if k >= 0):
    pair = []
    for v in ('front', 'back'):
        g = ghost[v].copy()
        m = render(by[mi], v, H1, clear=True)
        g.paste(m, (0, 0), m)
        pair.append(g.convert('RGB'))
    w = pair[0].size[0] + pair[1].size[0] + 6
    cell = Image.new('RGB', (w, H1 + 34), (28, 28, 34))
    cell.paste(pair[0], (0, 34)); cell.paste(pair[1], (pair[0].size[0] + 6, 34))
    ImageDraw.Draw(cell).text((6, 2), '#%d  %s' % (mi, model.materials[mi]['name']), font=font, fill=(255, 230, 120))
    cells.append(cell)
cols = 5
cw = max(c.size[0] for c in cells); ch = max(c.size[1] for c in cells)
rows = (len(cells) + cols - 1) // cols
ovw = ov[0].size[0] + ov[1].size[0] + 10
W = max(ovw, cols * (cw + 8))
sheet = Image.new('RGB', (W, 50 + H0 + 20 + rows * (ch + 8)), (28, 28, 34))
d = ImageDraw.Draw(sheet)
d.text((10, 6), '%s  %s   (正面 / 背面；下面每格 = 单个材质，灰色是身体其余部分)' % (cfg.get('label', name), name),
       font=fbig, fill=(255, 255, 255))
x0 = (W - ovw) // 2
sheet.paste(ov[0], (x0, 50)); sheet.paste(ov[1], (x0 + ov[0].size[0] + 10, 50))
for k, c in enumerate(cells):
    sheet.paste(c, ((k % cols) * (cw + 8), 50 + H0 + 20 + (k // cols) * (ch + 8)))
sheet.save(out)
print('wrote', out, sheet.size, '%d materials' % len(cells))
