"""mp_cardtest calling-card resolution test (independent of mp_weaponforge).

Rebuilds only the calling card (Hexed = emblem_bg_default) at any 4:1 size, so the big
build (WeaponForge) is never touched. Source picture, size, valign and mip filtering are
all command line options.

    python -I cardtest_res.py                        # 1920x480 from the Snowbreak CG, mip on
    python -I cardtest_res.py --size 1024x256
    python -I cardtest_res.py --mip disabled
    python -I cardtest_res.py --src X.png --valign 0.2 --no-install

Output: work_res/zone_out/cardtest/{mod.ff,mod.iwd}
Install: copies them into storage/t6/mods/mp_cardtest (backup on first run).

Why the size is a free parameter (measured):
  * every stock emblem_bg_* image in code_post_gfx_mp.ff is 256x64
  * we already shipped 512x128 and it renders fine, so the engine stretches onto a 4:1
    quad instead of sampling a fixed size
  * the iwi width/height are uint16 -> no format-level ceiling
  * enabled mip filtering matters when the picture is drawn much smaller than the texture
"""
import argparse
import json
import os
import shutil
import struct
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import paths
GAME = paths.GAME
sys.path.insert(0, os.path.join(paths.TOOLS, "CharForge"))
sys.path.insert(0, os.path.join(paths.TOOLS, "WeaponForge"))
import charforge
import cardpack as cp
from PIL import Image

WORK = os.path.join(HERE, "work_res")
IMG = os.path.join(WORK, "raw", "images")
MAT = os.path.join(WORK, "raw", "materials")
ZS = os.path.join(WORK, "zone_source")
MOD_DIR = os.path.join(GAME, "storage", "t6", "mods", "mp_cardtest")
ZONE_NAME = "cardtest"
ASSET = "emblem_bg_default"

DEFAULT_SRC = os.path.join(GAME, "素材", "Snowbreak_2D", "girl018", "12_抽卡CG",
                           "pic_gachacg_girl018a_a.png")


def parse_size(text):
    w, h = text.lower().split("x")
    w, h = int(w), int(h)
    if w % 4 or h % 4:
        raise SystemExit("size must be multiples of 4 (DXT1), got %dx%d" % (w, h))
    if abs(w / float(h) - 4.0) > 0.02:
        raise SystemExit("size must be 4:1 (the card quad is 4:1), got %dx%d" % (w, h))
    return w, h


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=DEFAULT_SRC)
    ap.add_argument("--from", dest="from_path", default="",
                    help="use an already composed picture (e.g. from Card_Temp) as-is; never crops")
    ap.add_argument("--size", default="1920x480")
    ap.add_argument("--valign", type=float, default=0.12)
    ap.add_argument("--mip", default="linear", choices=["linear", "nearest", "disabled"])
    ap.add_argument("--sharpen", type=float, default=cp.DEFAULT_SHARPEN,
                    help="unsharp amount 0..2 (default %.2f); compensates the downscale + DXT1 softening"
                         % cp.DEFAULT_SHARPEN)
    ap.add_argument("--sharpen-radius", type=float, default=1.0)
    ap.add_argument("--emblem-safe", action="store_true",
                    help="compose for the right (W-H)xH strip only; the left HxH square is hidden "
                         "behind the emblem in game")
    ap.add_argument("--no-install", action="store_true")
    args = ap.parse_args()

    if not os.path.isfile(args.src) and not args.from_path:
        raise SystemExit("source picture missing: %s" % args.src)
    size = parse_size(args.size)

    for d in (IMG, MAT, ZS):
        os.makedirs(d, exist_ok=True)
    for f in os.listdir(IMG):
        os.remove(os.path.join(IMG, f))

    cfg = {"size": list(size), "valign": args.valign,
           "sharpen": args.sharpen, "sharpen_radius": args.sharpen_radius,
           "emblem_safe": args.emblem_safe}
    if args.from_path:
        if not os.path.isfile(args.from_path):
            raise SystemExit("composed picture missing: %s" % args.from_path)
        img = cp.card_image_from(args.from_path, cfg)
        print("source   : composed  %s" % os.path.basename(args.from_path))
    else:
        img = cp.card_image(cfg, src_path=args.src)
        print("source   : cropped   %s" % os.path.basename(args.src))
    print("compose  : %s%s" % ("emblem_safe" if args.emblem_safe else "full",
                               "" if not args.from_path else " (ratio auto)"))
    dds = os.path.join(IMG, ASSET + ".dds")
    with open(dds, "wb") as f:
        f.write(charforge.dds_with_mips(img, "DXT1"))

    with open(os.path.join(HERE, ASSET + ".json"), "r", encoding="utf-8-sig") as f:
        mat = json.load(f)
    mat["textures"][0]["image"] = ASSET
    mat["textures"][0]["samplerState"]["mipMap"] = args.mip
    with open(os.path.join(MAT, ASSET + ".json"), "w", encoding="utf-8") as f:
        json.dump(mat, f, indent=4)

    r = subprocess.run([os.path.join(charforge.OAT, "ImageConverter.exe"), "--t6", dds],
                       capture_output=True, text=True)
    iwi = dds[:-4] + ".iwi"
    if not os.path.isfile(iwi):
        raise SystemExit("ImageConverter failed:\n%s%s" % (r.stdout, r.stderr))
    os.remove(dds)

    with open(iwi, "rb") as f:
        head = f.read(16)
    iw, ih = struct.unpack("<HH", head[6:10])
    blob = os.path.getsize(iwi)

    zone = os.path.join(ZS, ZONE_NAME + ".zone")
    with open(zone, "w") as f:
        f.write(">game,T6\n>name,mod\n>iwd,mod\n\nimage,%s\nmaterial,%s\n" % (ASSET, ASSET))

    r = subprocess.run([os.path.join(charforge.OAT, "Linker.exe"), "--base-folder", WORK,
                        "--load", os.path.join(GAME, "zone", "all", "patch_mp.ff"),
                        "--load", os.path.join(GAME, "zone", "all", "common_mp.ff"), ZONE_NAME],
                       capture_output=True, text=True, errors="replace")
    out = os.path.join(WORK, "zone_out", ZONE_NAME)
    ff = os.path.join(out, "mod.ff")
    iwd_out = os.path.join(out, "mod.iwd")
    if not os.path.isfile(ff):
        raise SystemExit("Linker failed:\n%s" % (r.stdout + r.stderr)[-2000:])

    print("iwi      : %dx%d  %d B  mip-ratio %.2fx" % (iw, ih, blob, blob / (iw * ih / 2.0)))
    print("material : mipMap=%s  sharpen=%.2f" % (args.mip, args.sharpen))
    print("mod.ff   : %d B" % os.path.getsize(ff))
    print("mod.iwd  : %d B" % (os.path.getsize(iwd_out) if os.path.isfile(iwd_out) else 0))

    if args.no_install:
        print("not installed (--no-install)")
        return
    os.makedirs(MOD_DIR, exist_ok=True)
    for name in ("mod.ff", "mod.iwd", "mod.json"):
        p = os.path.join(MOD_DIR, name)
        if os.path.isfile(p) and not os.path.isfile(p + ".bak17"):
            shutil.copyfile(p, p + ".bak17")
    shutil.copyfile(ff, os.path.join(MOD_DIR, "mod.ff"))
    if os.path.isfile(iwd_out):
        shutil.copyfile(iwd_out, os.path.join(MOD_DIR, "mod.iwd"))
    with open(os.path.join(MOD_DIR, "mod.json"), "w", encoding="utf-8") as f:
        json.dump({"name": "mp_cardtest", "author": "CardTest",
                   "description": "calling card %dx%d %s mip=%s sharpen=%.2f" % (
                       size[0], size[1],
                       "composed" if args.from_path else ("emblem_safe" if args.emblem_safe else "full"),
                       args.mip, args.sharpen),
                   "version": "1.0"}, f, ensure_ascii=False)
    print("installed: %s" % MOD_DIR)


if __name__ == "__main__":
    main()
