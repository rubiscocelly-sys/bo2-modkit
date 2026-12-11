import os, sys
from PIL import Image, ImageDraw, ImageFont
sp, out = sys.argv[1], sys.argv[2]
C = [("1_cobalt", "1  钴蓝 Cobalt  (30,80,190)  亮面", (30,80,190)),
     ("2_steel", "2  冷钢蓝 Steel  (48,92,160)  缎面", (48,92,160)),
     ("3_navy", "3  深海军蓝 Navy  (18,52,140)  半亮", (18,52,140)),
     ("4_gunblue", "4  烤蓝 Gun-blue  (26,48,96)  镜面", (26,48,96))]
W, H = 960, 540
f = ImageFont.truetype(os.path.join(os.environ.get("WINDIR", ""), "Fonts", "msyh.ttc"), 30)
sheet = Image.new("RGB", (W * 2, H * 4), (20, 20, 22))
d = ImageDraw.Draw(sheet)
for r, (k, label, rgb) in enumerate(C):
    for c, v in enumerate(("34", "side")):
        im = Image.open(rf"{sp}\cand\m27_{k}_{v}.png").convert("RGB").resize((W, H), Image.LANCZOS)
        sheet.paste(im, (c * W, r * H))
    d.rectangle([16, r * H + 16, 76, r * H + 76], fill=rgb, outline=(255, 255, 255))
    d.text((92, r * H + 24), label, font=f, fill=(255, 255, 255))
sheet.save(out)
print(sheet.size)
