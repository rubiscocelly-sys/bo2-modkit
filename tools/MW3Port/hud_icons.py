"""Rebuild every ported gun's small BO2 icon from the gun's own MW3 HUD image (2026-11-20).

MW3 gives each weapon a grey, detailed HUD image: weapondef hudIcon / killIcon / ammoCounterIcon ->
material hud_icon_<gun> -> image hud_<gun>.iwi (128x64 DXT5).  The coloured weapon_<gun> image is only for
the loadout menu (the _big icon).  The BO2 small icon (menu_mp_weapons_<name>, used by pickup / kill feed /
ammo counter) is the HUD image 2x upscaled to 256x128 DXT5 (grey RGB + alpha kept; premultiplied LANCZOS).

  python -I hud_icons.py          rebuild all guns' small icons in work\<gun>\base (originals -> work\_icon_backup)
  python -I hud_icons.py --check  only report
"""
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import paths  # noqa: E402
GAME = paths.GAME
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(paths.TOOLS, 'CharForge'))
import iw5port as P  # noqa: E402
from PIL import Image  # noqa: E402

IMG = os.path.join(paths.IW5, 'images')
CONV = paths.IMGCONV
# tool key -> (MW3 hud image, small icon name in the BO2 mod)
GUNS = {
    'mp7': ('hud_mp7', 'menu_mp_weapons_mp7mw3'), 'mp5': ('hud_mp5', 'menu_mp_weapons_mp5mw3'),
    'ump45': ('hud_ump45', 'menu_mp_weapons_ump45mw3'), 'acr': ('hud_acr', 'menu_mp_weapons_acr'),
    'm4': ('hud_m4_short', 'menu_mp_weapons_m4mw3'), 'ak47': ('hud_ak47', 'menu_mp_weapons_ak47mw3'),
    'g36c': ('hud_g36', 'menu_mp_weapons_g36cmw3'), 'cm901': ('hud_cm901', 'menu_mp_weapons_cm901mw3'),
    'fad': ('hud_fad', 'menu_mp_weapons_fadmw3'), 'm16': ('hud_m16a4', 'menu_mp_weapons_m16mw3'),
    'm320': ('hud_m320', 'menu_mp_weapons_m320mw3'), 'smaw': ('hud_smaw', 'menu_mp_weapons_smawmw3'),
    'rpg': ('hud_rpg7', 'menu_mp_weapons_rpgmw3'),
}


def dxt_module():
    import dxt  # camo115\dxt.py (DXT1/DXT5 encoder with mips)
    return dxt


def make_small(hud):
    dds = os.path.join(os.environ.get('TEMP', '.'), hud + '.dds')
    P.iw5_iwi_to_dds(os.path.join(IMG, hud + '.iwi'), dds)
    im = Image.open(dds)
    im.load()
    im = im.copy().convert('RGBA')
    os.remove(dds)
    a = im.getchannel('A')
    rgb = Image.new('RGB', im.size, (0, 0, 0))
    rgb.paste(im.convert('RGB'), (0, 0), im)               # premultiply
    # fit into 256x128 keeping the aspect (launchers' HUD art is 4:1 -> 256x64 centred, the weapon files say 2:1)
    k = min(256.0 / im.size[0], 128.0 / im.size[1])
    sz = (max(1, int(round(im.size[0] * k))), max(1, int(round(im.size[1] * k))))
    r_rgb = rgb.resize(sz, Image.LANCZOS)
    r_a = a.resize(sz, Image.LANCZOS)
    out = Image.new('RGBA', (256, 128), (0, 0, 0, 0))
    tile = r_rgb.convert('RGBA')
    tile.putalpha(r_a)
    out.paste(tile, ((256 - sz[0]) // 2, (128 - sz[1]) // 2))
    return im, out


def encode(im, iwi_path):
    dxt = dxt_module()
    dds = iwi_path[:-4] + '.dds'
    dxt.save_mipped(dds, im, 'DXT5', 1)
    r = subprocess.run([CONV, '--t6', dds], capture_output=True, text=True, errors='replace')
    if r.returncode != 0 or not os.path.isfile(iwi_path):
        raise SystemExit('ImageConverter failed: %s\n%s' % (iwi_path, (r.stdout + r.stderr)[-1500:]))
    os.remove(dds)


def main():
    check = '--check' in sys.argv
    sys.path.insert(0, paths.CAMO_SHARED)
    sheet = []
    for g, (hud, small) in GUNS.items():
        targets = [p for p in (os.path.join(HERE, 'work', g, 'base', 'images', small + '.iwi'),
                               os.path.join(HERE, 'work', g, 'base', 'iwd', 'images', small + '.iwi'))
                   if os.path.isfile(p)]
        if not targets:
            print('%-6s no icon file found' % g)
            continue
        src, out = make_small(hud)
        sheet.append((g, out))
        print('%-6s %s %s -> %s' % (g, hud, src.size, ', '.join(os.path.relpath(t, HERE) for t in targets)))
        if check:
            continue
        bk = os.path.join(HERE, 'work', '_icon_backup', g)
        os.makedirs(bk, exist_ok=True)
        for t in targets:
            tag = 'iwd_' if os.sep + 'iwd' + os.sep in t else ''
            if not os.path.isfile(os.path.join(bk, tag + small + '.iwi')):
                shutil.copyfile(t, os.path.join(bk, tag + small + '.iwi'))
            encode(out, t)
    W = Image.new('RGBA', (256 * 5, 128 * ((len(sheet) + 4) // 5)), (70, 70, 70, 255))
    for i, (g, im) in enumerate(sheet):
        W.alpha_composite(im, (256 * (i % 5), 128 * (i // 5)))
    W.save(os.path.join(HERE, 'work', '_hud_icons_preview.png'))


if __name__ == '__main__':
    main()
