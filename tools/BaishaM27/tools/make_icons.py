"""M27 UI icons from the user's picture (icons/source.png, RGBA, muzzle to the right).

  python -I make_icons.py

Writes icons/menu_mp_weapons_hk416.png (256x128, alpha; create-a-class list, HUD, kill feed) and
icons/menu_mp_weapons_hk416_big.png (512x256 on black; create-a-class preview). Like every stock weapon icon the gun
is mirrored to point left (the kill feed flips it back: flipKillIcon=1), framed like the stock M27 icons.
"""
import os
from PIL import Image, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
ICONS = os.path.join(HERE, '..', 'icons')


def fit(src, size, box_w, cy):
    """premultiplied resize of the cropped picture to box_w wide, centred at (size[0] / 2, cy)"""
    a = src.getchannel('A')
    im = src.crop(a.getbbox())
    w = box_w
    h = round(im.size[1] * w / im.size[0])
    pm = Image.composite(im, Image.new('RGBA', im.size, (0, 0, 0, 0)), im.getchannel('A'))
    r, g, b, al = pm.split()
    mul = lambda c: Image.composite(c, Image.new('L', c.size, 0), al)  # noqa: E731
    pm = Image.merge('RGBA', (mul(r), mul(g), mul(b), al)).resize((w, h), Image.LANCZOS)
    r, g, b, al = pm.split()
    # un-premultiply
    px = []
    for R, G, B, A in zip(r.getdata(), g.getdata(), b.getdata(), al.getdata()):
        if A:
            px.append((min(255, R * 255 // A), min(255, G * 255 // A), min(255, B * 255 // A), A))
        else:
            px.append((0, 0, 0, 0))
    out = Image.new('RGBA', (w, h))
    out.putdata(px)
    canvas = Image.new('RGBA', size, (0, 0, 0, 0))
    canvas.paste(out, ((size[0] - w) // 2, int(round(cy - h / 2))))
    return canvas


def main():
    src = ImageOps.mirror(Image.open(os.path.join(ICONS, 'source.png')).convert('RGBA'))
    small = fit(src, (256, 128), 250, 66)
    small.save(os.path.join(ICONS, 'menu_mp_weapons_hk416.png'))
    big = fit(src, (512, 256), 500, 128)
    bg = Image.new('RGBA', (512, 256), (0, 0, 0, 255))
    bg.alpha_composite(big)
    bg.convert('RGB').save(os.path.join(ICONS, 'menu_mp_weapons_hk416_big.png'))
    print('small bbox', small.getchannel('A').getbbox(), 'big', bg.size)


main()
