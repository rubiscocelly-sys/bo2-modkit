"""Replace every WEAPONS-category calling card with a prepared 3:1 picture.

Reads the 117 `weapons` rows of mp/emblemsOrBackings.csv, takes the first 117 pictures from
the Card_Temp tree (sorted, so the mapping is reproducible), and for each one:

  * builds the 1920x480 card through cardpack.card_image_from() - a 3:1 picture lands on the
    right with the emblem-covered square filled, a 4:1 one is stretched, anything else covered
  * writes images/<imageName>.dds   (DXT1 + mip chain)
  * writes materials/<imageName>.json (card material template, "image" pointed at the name)
  * emits the zone lines

Then links the whole thing into work_weapons/zone_out/cardtest and installs it to mp_cardtest.

    python build_weapon_cards.py                 # build + install
    python build_weapon_cards.py --no-install
    python build_weapon_cards.py --limit 6       # only the first 6, to eyeball the result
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

CARD_TEMP = os.path.join(GAME, "素材", "Snowbreak_2D", "Card_Temp")
CSV = os.path.join(HERE, "work_weapons", "csv", "mp", "emblemsorbackings.csv")
TEMPLATE = os.path.join(paths.TOOLS, "WeaponForge", "cards", "_template", "emblem_bg_default.json")
WORK = os.path.join(HERE, "work_weapons")
IMG = os.path.join(WORK, "raw", "images")
MAT = os.path.join(WORK, "raw", "materials")
ZS = os.path.join(WORK, "zone_source")
MOD_DIR = os.path.join(GAME, "storage", "t6", "mods", "mp_cardtest")
ZONE = "cardtest"
SIZE = (1920, 480)


def dump_csv(paths):
    """Extract emblem table from patch_mp.ff once, cached under work_weapons/csv."""
    if os.path.isfile(CSV):
        return
    tmp = CSV + ".tmp"
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp, exist_ok=True)
    subprocess.run([os.path.join(charforge.OAT, "Unlinker.exe"), "--include-assets", "stringtable",
                    "-o", tmp, os.path.join(GAME, "zone", "all", "patch_mp.ff")],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    src = os.path.join(tmp, "mp", "emblemsorbackings.csv")
    if not os.path.isfile(src):
        raise SystemExit("cannot dump mp/emblemsorbackings.csv from patch_mp.ff")
    os.makedirs(os.path.dirname(CSV), exist_ok=True)
    shutil.copyfile(src, CSV)
    shutil.rmtree(tmp, ignore_errors=True)


def slot_names(extra_flags=0):
    """Calling-card image names to replace.

    First every `weapons` row (39 guns x attach / camo / complete in csv order), then the last
    `extra_flags` DLC flag cards. The flag cards are ordered by region then alphabetically in
    the csv, which is also the order the menu lists them, so the tail entries are the ones a
    player sees last.
    """
    rows = [l for l in open(CSV, encoding="latin-1").read().split("\n") if l.strip()]
    wpn, flags = [], []
    for l in rows:
        c = l.split(",")
        if len(c) <= 9:
            continue
        if c[9] == "weapons":
            wpn.append(c[3])
        elif c[9] == "dlc" and "flag" in c[3].lower():
            flags.append(c[3])
    out = list(wpn)
    if extra_flags:
        out += flags[-extra_flags:]
    return out


def card_pictures():
    out = []
    for d, _s, fs in os.walk(CARD_TEMP):
        for f in fs:
            if f.startswith("card_") and f.lower().endswith(".png"):
                out.append(os.path.join(d, f))
    return sorted(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--no-install", action="store_true")
    ap.add_argument("--sharpen", type=float, default=cp.DEFAULT_SHARPEN)
    ap.add_argument("--extra-flags", type=int, default=0,
                    help="also replace the last N DLC flag cards (they sit at the end of the "
                         "DLC list in the menu)")
    args = ap.parse_args()

    if not os.path.isdir(CARD_TEMP):
        raise SystemExit("Card_Temp missing: %s" % CARD_TEMP)
    dump_csv(None)

    names = slot_names(args.extra_flags)
    pics = card_pictures()
    print("weapons slots: %d | pictures available: %d" % (len(names), len(pics)))

    pairs = list(zip(names, pics))
    if args.limit:
        pairs = pairs[:args.limit]
    if len(pairs) < len(names):
        print("NOTE: only %d of %d slots will be replaced (not enough pictures)"
              % (len(pairs), len(names)))
    if len(pics) > len(names):
        print("NOTE: %d pictures unused (more pictures than slots)" % (len(pics) - len(names)))

    for d in (IMG, MAT, ZS):
        os.makedirs(d, exist_ok=True)
    for f in os.listdir(IMG):
        os.remove(os.path.join(IMG, f))
    for f in os.listdir(MAT):
        os.remove(os.path.join(MAT, f))

    with open(TEMPLATE, "r", encoding="utf-8-sig") as f:
        tpl = json.load(f)

    cfg = {"size": list(SIZE), "sharpen": args.sharpen}
    dds_files = []
    for i, (asset, pic) in enumerate(pairs, 1):
        img = cp.card_image_from(pic, cfg)
        if img.size != SIZE:
            img = img.resize(SIZE, Image.LANCZOS)
        p = os.path.join(IMG, asset + ".dds")
        with open(p, "wb") as f:
            f.write(charforge.dds_with_mips(img, "DXT1"))
        dds_files.append(p)
        mat = json.loads(json.dumps(tpl))
        mat["textures"][0]["image"] = asset
        mat["textures"][0]["samplerState"]["mipMap"] = "linear"
        with open(os.path.join(MAT, asset + ".json"), "w", encoding="utf-8") as f:
            json.dump(mat, f, indent=4)
        if i % 20 == 0 or i == len(pairs):
            print("  built %d/%d" % (i, len(pairs)))

    r = subprocess.run([os.path.join(charforge.OAT, "ImageConverter.exe"), "--t6"] + dds_files,
                       capture_output=True, text=True)
    missing = [p for p in dds_files if not os.path.isfile(p[:-4] + ".iwi")]
    if missing:
        raise SystemExit("ImageConverter failed for %d file(s)\n%s"
                         % (len(missing), (r.stdout + r.stderr)[-2000:]))
    for p in dds_files:
        os.remove(p)

    zone = os.path.join(ZS, ZONE + ".zone")
    with open(zone, "w") as f:
        f.write(">game,T6\n>name,mod\n>iwd,mod\n\n")
        for asset, _pic in pairs:
            f.write("image,%s\n" % asset)
        for asset, _pic in pairs:
            f.write("material,%s\n" % asset)

    r = subprocess.run([os.path.join(charforge.OAT, "Linker.exe"), "--base-folder", WORK,
                        "--load", os.path.join(GAME, "zone", "all", "patch_mp.ff"),
                        "--load", os.path.join(GAME, "zone", "all", "common_mp.ff"), ZONE],
                       capture_output=True, text=True, errors="replace")
    out = os.path.join(WORK, "zone_out", ZONE)
    ff = os.path.join(out, "mod.ff")
    iwd = os.path.join(out, "mod.iwd")
    if not os.path.isfile(ff):
        raise SystemExit("Linker failed:\n%s" % (r.stdout + r.stderr)[-3000:])

    print("\nmod.ff  : %d B" % os.path.getsize(ff))
    print("mod.iwd : %d B (%.1f MB)" % (os.path.getsize(iwd), os.path.getsize(iwd) / 1048576.0))

    if args.no_install:
        print("not installed (--no-install)")
        return
    os.makedirs(MOD_DIR, exist_ok=True)
    for name in ("mod.ff", "mod.iwd", "mod.json"):
        p = os.path.join(MOD_DIR, name)
        if os.path.isfile(p) and not os.path.isfile(p + ".bak17"):
            shutil.copyfile(p, p + ".bak17")
    shutil.copyfile(ff, os.path.join(MOD_DIR, "mod.ff"))
    shutil.copyfile(iwd, os.path.join(MOD_DIR, "mod.iwd"))
    with open(os.path.join(MOD_DIR, "mod.json"), "w", encoding="utf-8") as f:
        json.dump({"name": "mp_cardtest", "author": "CardTest",
                   "description": "weapons calling cards replaced: %d x %dx%d"
                                  % (len(pairs), SIZE[0], SIZE[1]),
                   "version": "1.0"}, f, ensure_ascii=False)
    print("installed: %s" % MOD_DIR)


if __name__ == "__main__":
    main()
