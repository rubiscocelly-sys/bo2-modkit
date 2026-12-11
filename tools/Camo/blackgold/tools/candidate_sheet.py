# Contact sheet: per candidate = flat texture swatch + 3/4 render + side render.
import os, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
C = [("1_marquina", "1  黑郁冰花 Nero Marquina：炭黑底 + 稀疏细长白脉、带分叉"),
     ("2_inkjade", "2  墨玉 Ink Jade：更深更冷的黑、仅几根发丝纹，镜面最强"),
     ("3_granite", "3  炭黑花岗岩 Granite：细晶粒 + 云母闪点，几乎无脉"),
     ("4_goldvein", "4  金丝黑玉 Portoro：黑底 + 金色石脉，少量白发丝纹")]
W, H, S = 960, 540, 540
f = ImageFont.truetype(os.path.join(os.environ.get("WINDIR", ""), "Fonts", "msyh.ttc"), 28)
sheet = Image.new("RGB", (S + W * 2, H * 4), (20, 20, 22))
d = ImageDraw.Draw(sheet)
for r, (k, label) in enumerate(C):
    t = Image.open(os.path.join(HERE, "cand_tex", k + "_col.png")).convert("RGB")
    sheet.paste(t.resize((S, S), Image.LANCZOS), (0, r * H))
    for c, v in enumerate(("34", "side")):
        im = Image.open(os.path.join(HERE, "cand", "split_a", "mp7_%s_%s.png" % (k, v))).convert("RGB")
        sheet.paste(im.resize((W, H), Image.LANCZOS), (S + c * W, r * H))
    d.rectangle([S + 8, r * H + 8, S + 8 + d.textlength(label, font=f) + 20, r * H + 54], fill=(0, 0, 0))
    d.text((S + 18, r * H + 12), label, font=f, fill=(255, 255, 255))
    d.line([(0, r * H), (S + 2 * W, r * H)], fill=(70, 70, 74), width=2)
out = os.path.join(HERE, "preview", "a_layer_candidates.png")
os.makedirs(os.path.dirname(out), exist_ok=True)
sheet.save(out); print(out, sheet.size)
