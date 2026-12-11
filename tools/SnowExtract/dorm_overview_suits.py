import glob, os, sys
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
os.chdir(os.path.join(paths.TOOLS, 'CharForge', 'sources', 'dorm'))
fs = sorted(glob.glob('*/suit*/pmx/sheet.png'), key=lambda f: (f.split(os.sep)[1], f))
cols = 12; tw, th = 260, 470
rows = (len(fs) + cols - 1) // cols
sheet = Image.new('RGB', (cols * tw, rows * th), (24, 24, 30)); d = ImageDraw.Draw(sheet)
font = ImageFont.truetype('msyh.ttc', 19)
for i, f in enumerate(fs):
    im = Image.open(f).convert('RGB'); W = im.size[0]
    c = im.crop((W // 2 - 620, 50, W // 2 - 5, 1060)); c.thumbnail((tw, th - 28))
    X, Y = (i % cols) * tw, (i // cols) * th
    p = f.split(os.sep)
    sheet.paste(c, (X + (tw - c.width) // 2, Y + 26)); d.text((X + 6, Y + 2), p[0] + ' ' + p[1], fill=(255, 220, 120), font=font)
sheet.save('overview_suits.png'); print(len(fs), sheet.size)
