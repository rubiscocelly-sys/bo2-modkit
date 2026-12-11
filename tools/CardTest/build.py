"""mp_cardtest builder: calling card (Hexed = emblem_bg_default) + emblem icons.
python -I build.py   (run from anywhere; output in work/zone_out/cardtest)

Emblem icons have no material: the engine draws image em_<name> directly. Stock icons are
128x128 uncompressed RGBA, the shape mask in R=G=B, alpha always 0, tinted by the layer colour.
So a 3-colour picture becomes 3 masks (one layer each, same transform, own colour):
  em_square_full   (Square)       = whole silhouette  -> colour cream
  em_circle_full   (Full circle)  = orange areas
  em_heart_full    (Heart)        = black areas
  em_circle02_full (Circle 02)    = experiment: full-colour RGBA (does the shader use RGB/alpha?)
"""
import os, sys, json, struct, subprocess, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import paths
GAME = paths.GAME
sys.path.insert(0, os.path.join(paths.TOOLS, 'CharForge'))
import charforge
from PIL import Image

W = os.path.join(HERE, 'work')
IMG = os.path.join(W, 'raw', 'images')
MAT = os.path.join(W, 'raw', 'materials')
ZS = os.path.join(W, 'zone_source')
for d in (IMG, MAT, ZS):
    os.makedirs(d, exist_ok=True)
for f in os.listdir(IMG):
    os.remove(os.path.join(IMG, f))

# ---- calling card
card = Image.open(os.path.join(HERE, 'card_512.png')).convert('RGB')
open(os.path.join(IMG, 'emblem_bg_default.dds'), 'wb').write(charforge.dds_with_mips(card, 'DXT1'))
shutil.copyfile(os.path.join(HERE, 'emblem_bg_default.json'), os.path.join(MAT, 'emblem_bg_default.json'))

# ---- emblem
src = Image.open(os.path.join(HERE, 'emblem_source.webp')).convert('RGBA')
N = 128
px = list(src.get_flattened_data())
seeds = [(216, 104, 56), (248, 232, 200), (40, 24, 24)]  # orange, cream, black
def near(p):
    return min(range(3), key=lambda i: sum((p[k] - seeds[i][k]) ** 2 for k in range(3)))
acc = [[0, 0, 0, 0] for _ in seeds]
lab = []
for p in px:
    if p[3] >= 128:
        i = near(p); lab.append(i)
        a = acc[i]; a[0] += p[0]; a[1] += p[1]; a[2] += p[2]; a[3] += 1
    else:
        lab.append(-1)
pal = [tuple(round(a[k] / a[3]) for k in range(3)) for a in acc]
size = src.size
def mask(sel):
    m = Image.new('L', size)
    m.putdata([255 if sel(i, p) else 0 for i, p in zip(lab, px)])
    return m
alpha = src.getchannel('A')
masks = {
    'em_square_full': alpha,                                          # silhouette
    'em_circle_full': mask(lambda i, p: i == 0 and p[3] >= 128),       # orange
    'em_heart_full': mask(lambda i, p: i == 2 and p[3] >= 128),        # black
}
header = open(os.path.join(HERE, 'stock_icon_header.dds'), 'rb').read(128)
def write_icon(name, rgba_img):
    raw = rgba_img.tobytes()  # R,G,B,A bytes = stock masks 0xff/0xff00/0xff0000/0xff000000
    open(os.path.join(IMG, name + '.dds'), 'wb').write(header + raw)
for name, m in masks.items():
    s = m.resize((N, N), Image.LANCZOS)
    z = Image.new('L', (N, N), 0)
    write_icon(name, Image.merge('RGBA', (s, s, s, z)))
full = src.resize((N, N), Image.LANCZOS)
write_icon('em_circle02_full', full)

# preview of the 3-layer result, tinted like the game would (mask * colour, painted bottom->top)
prev = Image.new('RGBA', (N * 4, N * 4), (60, 60, 60, 255))
for name, col in (('em_square_full', pal[1]), ('em_circle_full', pal[0]), ('em_heart_full', pal[2])):
    m = masks[name].resize((N * 4, N * 4), Image.LANCZOS)
    prev.paste(Image.new('RGBA', prev.size, col + (255,)), (0, 0), m)
prev.save(os.path.join(HERE, 'emblem_preview.png'))
json.dump({'cream(Square)': pal[1], 'orange(Full circle)': pal[0], 'black(Heart)': pal[2]},
          open(os.path.join(HERE, 'emblem_colors.json'), 'w'), indent=1)
print('palette cream/orange/black:', pal[1], pal[0], pal[2])

dds = sorted(os.path.join(IMG, f) for f in os.listdir(IMG) if f.endswith('.dds'))
r = subprocess.run([os.path.join(charforge.OAT, 'ImageConverter.exe'), '--t6'] + dds, capture_output=True, text=True)
for q in dds:
    if not os.path.isfile(q[:-4] + '.iwi'):
        raise SystemExit('ImageConverter failed for %s\n%s' % (q, r.stdout + r.stderr))
    os.remove(q)
names = ['emblem_bg_default', 'em_square_full', 'em_circle_full', 'em_heart_full', 'em_circle02_full']
open(os.path.join(ZS, 'cardtest.zone'), 'w').write('\n'.join(
    ['>game,T6', '>name,mod', '>iwd,mod', ''] + ['image,%s' % n for n in names] + ['material,emblem_bg_default']) + '\n')
r = subprocess.run([os.path.join(charforge.OAT, 'Linker.exe'), '--base-folder', W,
                    '--load', os.path.join(GAME, 'zone', 'all', 'patch_mp.ff'),
                    '--load', os.path.join(GAME, 'zone', 'all', 'common_mp.ff'), 'cardtest'],
                   capture_output=True, text=True, errors='replace')
print('\n'.join(l for l in (r.stdout + r.stderr).splitlines() if not l.startswith(('Loaded ', 'Unloaded ')))[-600:])
