import os, sys
from PIL import Image, ImageDraw, ImageFont
sp, out = sys.argv[1], sys.argv[2]
C = [("1_litcrimson",  "1  亮绯红 Lit Crimson  (222,38,62)  镜面/反光最强", (222, 38, 62)),
     ("2_bakedred",    "2  烤红 Baked Red  (198,26,48)  中偏高亮度 ★推荐",   (198, 26, 48)),
     ("3_deepcrimson", "3  深绯红 Deep Crimson  (172,20,42)  缎面",        (172, 20, 42)),
     ("4_burntred",    "4  烧红 Burnt Red  (150,16,34)  偏暗/氧化感",      (150, 16, 34))]
W, H = 860, 484
f = ImageFont.truetype(os.path.join(os.environ.get("WINDIR", ""), "Fonts", "msyh.ttc"), 30)
fs = ImageFont.truetype(os.path.join(os.environ.get("WINDIR", ""), "Fonts", "msyh.ttc"), 22)
sheet = Image.new("RGB", (W * 2, H * 4 + 46), (18, 18, 20))
d = ImageDraw.Draw(sheet)
d.text((20, 8), "红白迷彩 · B 层烤红候选（A 层固定喷漆纯白）  M27 / EEVEE 预览", font=f, fill=(255, 255, 255))
for r, (k, label, rgb) in enumerate(C):
    y0 = 46 + r * H
    for c, v in enumerate(("34", "side")):
        im = Image.open(rf"{sp}\m27_{k}_{v}.png").convert("RGB").resize((W, H), Image.LANCZOS)
        sheet.paste(im, (c * W, y0))
    d.rectangle([16, y0 + 16, 76, y0 + 76], fill=rgb, outline=(255, 255, 255))
    d.text((88, y0 + 22), label, font=f, fill=(255, 255, 255))
    d.text((88, y0 + 60), "左：3/4 视角    右：正侧", font=fs, fill=(190, 190, 195))
sheet.save(out)
print(sheet.size)
