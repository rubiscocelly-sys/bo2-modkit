"""Prestige Master icon -> fully transparent (mod = mp_prestigeclear).

Replaces the rank icon of prestige 11 (Prestige Master), used on the profile page and on the
calling card popup:
  rank_prestige_11_128 (128x128 DXT5, material rank_prestige11_128)
  rank_prestige_11     (32x32 DXT3 + mips, material rank_prestige11)
Both materials are alpha-blended (srcalpha/invsrcalpha), so all-zero DXT blocks = alpha 0.
Same-name image + material in mod.ff / mod.iwd override the stock ones (code_post_gfx_mp.ff).

    python -I build.py [--no-install]
Needs the stock dumps in work\dump (made by build.py itself with Unlinker on first run).
"""
import json, os, shutil, struct, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import paths
GAME = paths.GAME
OAT = paths.OAT
WORK = os.path.join(HERE, "work")
DUMP = os.path.join(WORK, "dump")
IMG = os.path.join(WORK, "build", "raw", "images")
MAT = os.path.join(WORK, "build", "raw", "materials")
ZS = os.path.join(WORK, "build", "zone_source")
MOD_DIR = os.path.join(GAME, "storage", "t6", "mods", "mp_prestigeclear")
PAIRS = [("rank_prestige_11_128", "rank_prestige11_128"), ("rank_prestige_11", "rank_prestige11")]


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    return r.stdout + r.stderr


def main():
    install = "--no-install" not in sys.argv
    if not os.path.isfile(os.path.join(DUMP, "code_post_gfx_mp", "images", PAIRS[0][0] + ".dds")):
        os.makedirs(DUMP, exist_ok=True)
        run([os.path.join(OAT, "Unlinker.exe"), "--image-format", "DDS", "--include-assets", "image,material",
             "-o", os.path.join(DUMP, "?zone?"), os.path.join(GAME, "zone", "all", "code_post_gfx_mp.ff")])
    for d in (IMG, MAT, ZS):
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d)
    src = os.path.join(DUMP, "code_post_gfx_mp")
    for img, mat in PAIRS:
        d = open(os.path.join(src, "images", img + ".dds"), "rb").read()
        clear = d[:128] + bytes(len(d) - 128)          # keep header (format, size, mips), zero all blocks
        dds = os.path.join(IMG, img + ".dds")
        open(dds, "wb").write(clear)
        out = run([os.path.join(OAT, "ImageConverter.exe"), "--t6", dds])
        if not os.path.isfile(dds[:-4] + ".iwi"):
            sys.exit("ImageConverter failed:\n" + out)
        os.remove(dds)
        shutil.copyfile(os.path.join(src, "materials", mat + ".json"), os.path.join(MAT, mat + ".json"))
    with open(os.path.join(ZS, "prestigeclear.zone"), "w") as f:
        f.write(">game,T6\n>name,mod\n>iwd,mod\n\n")
        for img, mat in PAIRS:
            f.write("image,%s\nmaterial,%s\n" % (img, mat))
    out = run([os.path.join(OAT, "Linker.exe"), "--base-folder", os.path.join(WORK, "build"),
               "--load", os.path.join(GAME, "zone", "all", "patch_mp.ff"),
               "--load", os.path.join(GAME, "zone", "all", "common_mp.ff"), "prestigeclear"])
    zo = os.path.join(WORK, "build", "zone_out", "prestigeclear")
    if not os.path.isfile(os.path.join(zo, "mod.ff")):
        sys.exit("Linker failed:\n" + out[-2500:])
    print(out[-600:])
    for n in ("mod.ff", "mod.iwd"):
        print(n, os.path.getsize(os.path.join(zo, n)) if os.path.isfile(os.path.join(zo, n)) else "MISSING")
    if not install:
        return
    os.makedirs(MOD_DIR, exist_ok=True)
    for n in ("mod.ff", "mod.iwd"):
        shutil.copyfile(os.path.join(zo, n), os.path.join(MOD_DIR, n))
    json.dump({"name": "mp_prestigeclear", "author": "PrestigeClear", "version": "1.0",
               "description": "Prestige Master rank icon fully transparent"},
              open(os.path.join(MOD_DIR, "mod.json"), "w"), ensure_ascii=False)
    print("installed", MOD_DIR)


if __name__ == "__main__":
    main()
