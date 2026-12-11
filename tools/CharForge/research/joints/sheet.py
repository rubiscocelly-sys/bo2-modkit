"""Compose render_joints.py output into one comparison sheet (rows = models, cols = views).
python -I sheet.py <render_dir> <out.png> <title> <base1>[=label] <base2>[=label] ..."""
import os, sys
from PIL import Image, ImageDraw, ImageFont
d, out, title = sys.argv[1:4]
rows = [a.split('=', 1) if '=' in a else (a, a) for a in sys.argv[4:]]
VIEWS = os.environ.get('JR_VIEWS', 'body_side,elbow_le,elbow_le_fold,elbow_ri,elbow_ri_fold,knee_le,knee_le_fold,knee_ri,knee_ri_fold').split(',')
cell = None
for b, _ in rows:
    for v in VIEWS:
        p = os.path.join(d, '%s__%s.png' % (b, v))
        if os.path.isfile(p):
            cell = Image.open(p).size
            break
    if cell:
        break
W, H = cell
try:
    font = ImageFont.truetype('msyh.ttc', 26)
except OSError:
    font = ImageFont.load_default()
lab = 300
img = Image.new('RGB', (lab + W * len(VIEWS), 50 + 40 + H * len(rows)), (24, 24, 28))
dr = ImageDraw.Draw(img)
dr.text((10, 10), title, fill=(255, 255, 255), font=font)
for k, v in enumerate(VIEWS):
    dr.text((lab + k * W + 10, 55), v, fill=(200, 200, 200), font=font)
for r, (b, label) in enumerate(rows):
    y = 90 + r * H
    dr.text((10, y + H // 2 - 30), label, fill=(255, 255, 255), font=font)
    for k, v in enumerate(VIEWS):
        p = os.path.join(d, '%s__%s.png' % (b, v))
        if os.path.isfile(p):
            img.paste(Image.open(p).convert('RGB'), (lab + k * W, y))
img.save(out)
print('sheet', out, img.size)
