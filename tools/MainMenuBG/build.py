"""Replace the BO2 MP main menu background (image + material menu_mp_soldiers) -> mod mp_mainmenubg.

Stock: zone\\all\\ui_mp.ff (+ patch_ui_mp.ff), image menu_mp_soldiers 1024x1024 DXT1, 1 mip, material
menu_mp_soldiers (trivial technique, srcalpha blend, clamp, no mips). storage\\t6\\ui_mp\\t6\\mainmenu.lua line 39-44
draws it at (-640..640, -360..360) = 1280x720 virtual units, so a SQUARE texture is stretched to 16:9:
the 16:9 artwork must be squashed horizontally into the square texture (this script does that).
Same-name image + material in mod.ff / mod.iwd override the stock ones (route A in RESEARCH.md).
Side effect: crcareer.lua (Combat Record, no screenshot yet) shows the same material at alpha 0.6.

    python -I build.py <art.png> [--size 2048] [--format rgba|dxt1] [--valign 0.5] [--install]

<art.png>   any size; center-cropped to 16:9 (crop position --valign 0=top .. 1=bottom), then resized to
            size x size (non-uniform). Default rgba = uncompressed 8-bit RGBA like lui_bkg (no DXT banding,
            2048 -> 16 MB); dxt1 = stock format (2048 -> 2 MB, slow pure-python encoder).
--install   copy mod.ff / mod.iwd / mod.json to storage\\t6\\mods\\mp_mainmenubg. GAME MUST BE CLOSED
            (replacing a loaded mod's mod.ff crashes on reload). Old files are moved to
            _archive\\<date>_old_mod_builds\\mp_mainmenubg first. Player data in the folder is never touched.
Outputs: work\\build\\zone_out\\mainmenubg\\mod.ff, mod.iwd ; work\\preview_16x9.png (what the screen shows).
Final use: merge into mp_weaponforge (only one mod loads at a time) -> merge_into_wf.py.
"""
import datetime, json, os, shutil, struct, subprocess, sys
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import paths

GAME = paths.GAME
OAT = paths.OAT
WORK = os.environ.get("MAINMENUBG_WORK") or os.path.join(HERE, "work")
BUILD = os.path.join(WORK, "build")
IMG = os.path.join(BUILD, "raw", "images")
MAT = os.path.join(BUILD, "raw", "materials")
ZS = os.path.join(BUILD, "zone_source")
ORIG_MAT = os.path.join(HERE, "orig", "materials", "menu_mp_soldiers.json")
NAME = "menu_mp_soldiers"
MOD = "mp_mainmenubg"
MOD_DIR = os.path.join(GAME, "storage", "t6", "mods", MOD)
sys.path.insert(0, paths.CAMO_SHARED)


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    return r.stdout + r.stderr


def arg(name, default):
    a = sys.argv
    return a[a.index(name) + 1] if name in a else default


def crop_16x9(im, valign):
    w, h = im.size
    if w * 9 > h * 16:                      # too wide -> crop sides (centered)
        nw = h * 16 // 9
        x = (w - nw) // 2
        return im.crop((x, 0, x + nw, h))
    nh = w * 9 // 16                        # too tall -> crop top/bottom at valign
    y = int((h - nh) * valign)
    return im.crop((0, y, w, y + nh))


def write_rgba_dds(path, im):
    w, h = im.size
    hdr = bytearray(128)
    hdr[0:4] = b"DDS "
    struct.pack_into("<7I", hdr, 4, 124, 0x100F, h, w, w * 4, 1, 1)     # same flags as stock lui_bkg
    struct.pack_into("<8I", hdr, 76, 32, 0x41, 0, 32, 0xFF, 0xFF00, 0xFF0000, 0xFF000000)
    struct.pack_into("<I", hdr, 108, 0x1000)
    with open(path, "wb") as f:
        f.write(hdr)
        f.write(im.tobytes())               # R,G,B,A byte order matches the masks above


def main():
    if len(sys.argv) < 2 or sys.argv[1].startswith("--"):
        sys.exit(__doc__)
    src = sys.argv[1]
    size = int(arg("--size", "2048"))
    fmt = arg("--format", "rgba")
    valign = float(arg("--valign", "0.5"))
    if size & (size - 1):
        sys.exit("--size must be a power of two")
    art = crop_16x9(Image.open(src).convert("RGB"), valign)
    os.makedirs(WORK, exist_ok=True)
    art.resize((1920, 1080), Image.LANCZOS).save(os.path.join(WORK, "preview_16x9.png"))
    tex = art.resize((size, size), Image.LANCZOS).convert("RGBA")      # opaque: alpha 255 everywhere

    for d in (IMG, MAT, ZS):
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d)
    dds = os.path.join(IMG, NAME + ".dds")
    if fmt == "rgba":
        write_rgba_dds(dds, tex)
    elif fmt == "dxt1":
        import dxt
        dxt.save_mipped(dds, tex, "DXT1", 1)
    else:
        sys.exit("--format rgba|dxt1")
    out = run([os.path.join(OAT, "ImageConverter.exe"), "--t6", dds])
    if not os.path.isfile(dds[:-4] + ".iwi"):
        sys.exit("ImageConverter failed:\n" + out)
    os.remove(dds)
    shutil.copyfile(ORIG_MAT, os.path.join(MAT, NAME + ".json"))
    with open(os.path.join(ZS, "mainmenubg.zone"), "w") as f:
        f.write(">game,T6\n>name,mod\n>iwd,mod\n\nimage,%s\nmaterial,%s\n" % (NAME, NAME))
    out = run([os.path.join(OAT, "Linker.exe"), "--base-folder", BUILD,
               "--load", os.path.join(GAME, "zone", "all", "patch_mp.ff"),
               "--load", os.path.join(GAME, "zone", "all", "common_mp.ff"), "mainmenubg"])
    zo = os.path.join(BUILD, "zone_out", "mainmenubg")
    if not os.path.isfile(os.path.join(zo, "mod.ff")):
        sys.exit("Linker failed:\n" + out[-2500:])
    for n in ("mod.ff", "mod.iwd"):
        p = os.path.join(zo, n)
        print(n, os.path.getsize(p) if os.path.isfile(p) else "MISSING")
    lst = run([os.path.join(OAT, "Unlinker.exe"), "--list", os.path.join(zo, "mod.ff")])
    print("readback:", " | ".join(l.strip() for l in lst.splitlines() if NAME in l))
    if "--install" not in sys.argv:
        print("built (not installed):", zo)
        return
    os.makedirs(MOD_DIR, exist_ok=True)
    arch = os.path.join(GAME, "_archive", datetime.date.today().isoformat() + "_old_mod_builds", MOD)
    for n in ("mod.ff", "mod.iwd", "mod.json"):
        p = os.path.join(MOD_DIR, n)
        if os.path.isfile(p):
            os.makedirs(arch, exist_ok=True)
            shutil.move(p, os.path.join(arch, n))
    for n in ("mod.ff", "mod.iwd"):
        shutil.copyfile(os.path.join(zo, n), os.path.join(MOD_DIR, n))
    json.dump({"name": MOD, "author": "MainMenuBG", "version": "1.0",
               "description": "Custom MP main menu background (menu_mp_soldiers)"},
              open(os.path.join(MOD_DIR, "mod.json"), "w"), ensure_ascii=False)
    print("installed", MOD_DIR)


if __name__ == "__main__":
    main()
