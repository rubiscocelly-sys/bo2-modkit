"""Killstreak icons from the Blender render (render_1024.png, transparent background).

python -I make_icons.py   -> ks_menu_minigun_256.png / ks_menu_minigun_menu.png / ks_menu_minigun_64.png
The gun is fitted (aspect kept, centred) into the content box of the stock icon of the same name
(measured on the stock images: alpha > 16), so the new icons sit where the old ones did.
"""
import os
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
# stock icon size and content box (left, top, right, bottom)
TARGETS = {'ks_menu_minigun_256': ((256, 256), (10, 52, 247, 204), False),
           'ks_menu_minigun_menu': ((256, 256), (27, 49, 230, 181), False),
           'ks_menu_minigun_64': ((64, 64), (10, 19, 56, 44), True)}   # the stock 64 is mirrored (muzzle left)

src = Image.open(os.path.join(HERE, 'render_1024.png')).convert('RGBA')
src = src.crop(src.getchannel('A').point(lambda v: 255 if v > 16 else 0).getbbox())
for name, (size, (l, t, r, b), mirror) in TARGETS.items():
    bw, bh = r - l, b - t
    f = min(bw / src.width, bh / src.height)
    im = src.resize((max(1, round(src.width * f)), max(1, round(src.height * f))), Image.LANCZOS)
    if mirror:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    out = Image.new('RGBA', size, (0, 0, 0, 0))
    out.paste(im, (l + (bw - im.width) // 2, t + (bh - im.height) // 2), im)
    out.save(os.path.join(HERE, name + '.png'))
    print(name, size, 'gun', im.size)

# dmachine_drop (64x128, the care-package marker when the crate holds a death machine): stock grey shield
# (black, alpha 128, x 11..53) + orange striped point (rows >= 77) kept, stock gun (box x 8..63, y 28..62)
# replaced. The shield is redrawn clean under the gun area.
STOCK_DROP = os.path.join(os.path.dirname(os.path.dirname(HERE)), '..', '素材', 'Gatling', 'dm_icon', 'png',
                          'dmachine_drop.png')
stock = Image.open(os.path.normpath(STOCK_DROP)).convert('RGBA')
drop = Image.new('RGBA', stock.size, (0, 0, 0, 0))
drop.paste(stock.crop((0, 77, 64, 128)), (0, 77))
drop.paste(Image.new('RGBA', (43, 33), (0, 0, 0, 128)), (11, 44))
l, t, r, b = 8, 28, 63, 62
f = min((r - l) / src.width, (b - t) / src.height)
g = src.resize((max(1, round(src.width * f)), max(1, round(src.height * f))), Image.LANCZOS)
drop.alpha_composite(g, (l + (r - l - g.width) // 2, t + (b - t - g.height) // 2))
drop.save(os.path.join(HERE, 'dmachine_drop.png'))
print('dmachine_drop', drop.size, 'gun', g.size)
