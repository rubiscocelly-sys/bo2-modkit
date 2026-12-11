# -*- coding: utf-8 -*-
"""Stage + pack the one-click installer for mp_mw3_weapons_lite (for a clean 114gamd-style BO2 pack).

Output: _modtools/Release/MW3Lite_<date>/  (stage dirs + SFX exes)
Usage:  python -I -X utf8 make_mw3lite_installer.py
"""
import hashlib, os, shutil, subprocess, sys, datetime

_TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)
import paths

GAME = paths.GAME
CLEAN = paths.CLEAN_PACK  # untouched pack, source of the original files for uninstall
SEVENZ = paths.SEVENZ
DATE = datetime.date.today().strftime("%Y%m%d")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "MW3Lite_" + DATE)
MOD = r"storage\t6\mods\mp_mw3_weapons_lite"

MAIN_FILES = [
    MOD + r"\mod.ff", MOD + r"\mod.iwd", MOD + r"\mod.json",
    MOD + r"\mpl_merged.all.sabl", MOD + r"\sound\mpl_merged.all.sabl",
    r"bin4047\faultrep.dll", r"bin4047\poolexpand.ini",
    r"storage\t6\ui_mp\t6\menus\checkclasses.lua",
    r"storage\t6\ui_mp\t6\hud\class.lua",
    r"storage\t6\scripts\mp\give_weapon.gsc",
    r"storage\t6\scripts\mp\tvjavelin.gsc",  # 2026-11-29 TV-guided Javelin (acts only with the lite mod)
]
MAIN_ORIG = [r"storage\t6\ui_mp\t6\hud\class.lua"]  # files the pack overwrites -> keep originals
BOTS_FILES = [
    r"storage\t6\scripts\mp\bots.gsc", r"storage\t6\scripts\mp\bots_17.gsc",
    r"storage\t6\scripts\mp\bots_melee.gsc",
    r"storage\t6\ui_mp\t6\menus\privategamelobby_project.lua",
]
BOTS_ORIG = [r"storage\t6\scripts\mp\bots.gsc", r"storage\t6\ui_mp\t6\menus\privategamelobby_project.lua"]

HERE = os.path.dirname(os.path.abspath(__file__))


def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def write_bat(path, text):
    # cmd needs CRLF; UTF-8 without BOM + chcp 65001 inside the script
    with open(path, "w", encoding="utf-8", newline="\r\n") as f:
        f.write(text)


def stage(name, files, origs, backup_dir, extra):
    root = os.path.join(OUT, name)
    shutil.rmtree(root, ignore_errors=True)
    for rel in files:
        dst = os.path.join(root, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(os.path.join(GAME, rel), dst)
    for rel in origs:
        src = os.path.join(CLEAN, rel)
        dst = os.path.join(root, backup_dir, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
    for rel, text in extra.items():
        p = os.path.join(root, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        if rel.endswith(".bat"):
            write_bat(p, text)
        else:
            with open(p, "w", encoding="utf-8-sig", newline="\r\n") as f:
                f.write(text)
    # manifest with md5 (used by the check bat)
    with open(os.path.join(root, backup_dir, "manifest.md5"), "w", encoding="ascii", newline="\r\n") as f:
        for rel in files:
            f.write("%s *%s\n" % (md5(os.path.join(root, rel)), rel))
    return root


def sfx(root, exe_name):
    arc = os.path.join(OUT, exe_name[:-4] + ".7z")
    exe = os.path.join(OUT, exe_name)
    for p in (arc, exe):
        if os.path.exists(p):
            os.remove(p)
    subprocess.check_call([os.path.join(SEVENZ, "7z.exe"), "a", "-t7z", "-mx=7", "-md=256m", "-ms=on",
                           arc, ".\*"], cwd=root, stdout=subprocess.DEVNULL)
    with open(exe, "wb") as o:
        for part in (os.path.join(SEVENZ, "7z.sfx"), arc):
            with open(part, "rb") as i:
                shutil.copyfileobj(i, o)
    os.remove(arc)
    print("  %s  %.1f MB" % (exe, os.path.getsize(exe) / 1048576.0))


def main():
    os.makedirs(OUT, exist_ok=True)
    rd = open(os.path.join(HERE, "mw3lite_templates", "readme.txt"), encoding="utf-8").read()
    tpl = lambda n: open(os.path.join(HERE, "mw3lite_templates", n), encoding="utf-8").read()
    main_root = stage("main", MAIN_FILES, MAIN_ORIG, "_mw3lite_backup", {
        "MW3合集_使用说明.txt": rd,
        "MW3合集_检查安装.bat": tpl("check.bat"),
        "MW3合集_卸载.bat": tpl("uninstall.bat"),
        "MW3合集_武器编号.txt": open(os.path.join(paths.TOOLS, "give_weapon_list.md"), encoding="utf-8").read(),
    })
    bots_root = stage("bots", BOTS_FILES, BOTS_ORIG, "_bots17_backup", {
        "附加_17人机_卸载.bat": tpl("uninstall_bots.bat"),
    })
    print("Staged:", main_root, bots_root)
    sfx(main_root, "MW3武器合集_一键安装.exe")
    sfx(bots_root, "附加_17人机_一键安装.exe")


if __name__ == "__main__":
    main()
