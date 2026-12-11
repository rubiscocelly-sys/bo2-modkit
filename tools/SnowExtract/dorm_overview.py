from PIL import Image, ImageDraw, ImageFont
import glob, os
fs = sorted(glob.glob('*/pmx/sheet.png'))
cols = 11; tw, th = 300, 520
sheet = Image.new('RGB', (cols * tw, 2 * th), (24, 24, 30)); d = ImageDraw.Draw(sheet)
font = ImageFont.truetype('msyh.ttc', 22)
for i, f in enumerate(fs):
    im = Image.open(f).convert('RGB'); W = im.size[0]
    c = im.crop((W // 2 - 620, 50, W // 2 - 5, 1060)); c.thumbnail((tw, th - 30))
    X, Y = (i % cols) * tw, (i // cols) * th
    sheet.paste(c, (X + (tw - c.width) // 2, Y + 28)); d.text((X + 8, Y + 2), os.path.normpath(f).split(os.sep)[0], fill=(255, 220, 120), font=font)
sheet.save('overview.png')
