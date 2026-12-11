import os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
src, dst = sys.argv[1], sys.argv[2]
im = Image.open(src).convert("RGBA")
W, H = im.size
_font_path = os.environ.get("BO2_FONT") or os.path.join(os.environ.get("WINDIR", ""), "Fonts", "ariblk.ttf")
font = ImageFont.truetype(_font_path, int(H * 0.085)) if os.path.isfile(_font_path) else ImageFont.load_default()
text = "Emqttt"
x, y = int(W * 0.035), int(H * 0.96)
lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
d = ImageDraw.Draw(lay)
bb = d.textbbox((x, y), text, font=font, anchor="ls")
# glow
g = Image.new("RGBA", im.size, (0, 0, 0, 0))
ImageDraw.Draw(g).text((x, y), text, font=font, anchor="ls", fill=(255, 40, 160, 255), stroke_width=10, stroke_fill=(255, 40, 160, 255))
g = g.filter(ImageFilter.GaussianBlur(14))
im = Image.alpha_composite(im, g)
# gradient fill mask
mask = Image.new("L", im.size, 0)
ImageDraw.Draw(mask).text((x, y), text, font=font, anchor="ls", fill=255)
grad = Image.new("RGBA", im.size)
gp = grad.load()
top, bot = bb[1], bb[3]
for yy in range(max(top, 0), min(bot + 1, H)):
    t = (yy - top) / max(1, bot - top)
    c = (255, int(240 - 150 * t), int(40 + 20 * t), 255)   # yellow -> orange
    for xx in range(max(bb[0], 0), min(bb[2] + 1, W)):
        gp[xx, yy] = c
outline = Image.new("RGBA", im.size, (0, 0, 0, 0))
ImageDraw.Draw(outline).text((x, y), text, font=font, anchor="ls", fill=(20, 0, 30, 255), stroke_width=6, stroke_fill=(20, 0, 30, 255))
im = Image.alpha_composite(im, outline)
fill = Image.new("RGBA", im.size, (0, 0, 0, 0)); fill.paste(grad, mask=mask)
im = Image.alpha_composite(im, fill)
im.convert("RGB").save(dst)
print(dst, bb)
