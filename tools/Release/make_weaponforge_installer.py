# -*- coding: utf-8 -*-
"""Stage + pack the one-click installer for the CURRENT mp_weaponforge (incl. 17 bots, TV javelin, all global scripts).

Output: _modtools/Release/WeaponForge_<date>/  (stage dir + single SFX exe)
Usage:  python -I -X utf8 make_weaponforge_installer.py
Player data (mpStats / mpClassSets / games_mp.log) is NEVER packed.
"""
import hashlib, os, shutil, subprocess, sys, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
_TOOLS = os.path.dirname(HERE)
if _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)
import paths

GAME = paths.GAME
CLEAN = paths.CLEAN_PACK
SEVENZ = paths.SEVENZ
DATE = datetime.date.today().strftime("%Y%m%d")
OUT = os.path.join(HERE, "WeaponForge_" + DATE)
MOD = r"storage\t6\mods\mp_weaponforge"
SC = r"storage\t6\scripts\mp"
UI = r"storage\t6\ui_mp\t6"

FILES = [
    MOD + r"\mod.ff", MOD + r"\mod.iwd", MOD + r"\mod.json",
    MOD + r"\mpl_merged.all.sabl", MOD + r"\sound\mpl_merged.all.sabl",
    r"bin4047\faultrep.dll", r"bin4047\poolexpand.ini",
    UI + r"\menus\checkclasses.lua", UI + r"\hud\class.lua",
    UI + r"\menus\privategamelobby_project.lua",           # 17-bot lobby menu
    SC + r"\charforge.gsc", SC + r"\weaponforge_sprint.gsc", SC + r"\scav_tweak.gsc",
    SC + r"\weaponforge_dwvariant.gsc", SC + r"\give_weapon.gsc",
    SC + r"\tvjavelin.gsc",                                # TV-guided javelin
    SC + r"\charface.gsc",                                 # character facial animations (server side)
    SC + r"\bots.gsc", SC + r"\bots_17.gsc", SC + r"\bots_melee.gsc",  # 17 bots
]
# stock files this pack overwrites -> originals saved for uninstall
ORIG = [UI + r"\hud\class.lua", UI + r"\menus\privategamelobby_project.lua", SC + r"\bots.gsc"]
BK = "_weaponforge_backup"


def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    root = os.path.join(OUT, "main")
    shutil.rmtree(root, ignore_errors=True)
    for rel in FILES:
        dst = os.path.join(root, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(os.path.join(GAME, rel), dst)
    for rel in ORIG:
        dst = os.path.join(root, BK, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(os.path.join(CLEAN, rel), dst)
    tpl = lambda n: open(os.path.join(HERE, "wf_templates", n), encoding="utf-8").read()
    extra = {
        "WeaponForge_使用说明.txt": tpl("readme.txt"),
        "WeaponForge_检查安装.bat": tpl("check.bat"),
        "WeaponForge_卸载.bat": tpl("uninstall.bat"),
        "WeaponForge_武器编号.txt": open(os.path.join(paths.TOOLS, "give_weapon_list.md"), encoding="utf-8").read(),
    }
    for rel, text in extra.items():
        with open(os.path.join(root, rel), "w", encoding="utf-8" if rel.endswith(".bat") else "utf-8-sig",
                  newline="\r\n") as f:
            f.write(text)
    with open(os.path.join(root, BK, "manifest.md5"), "w", encoding="ascii", newline="\r\n") as f:
        for rel in FILES:
            f.write("%s *%s\n" % (md5(os.path.join(root, rel)), rel))
    arc = os.path.join(OUT, "WeaponForge.7z")
    exe = os.path.join(OUT, "WeaponForge_一键安装.exe")
    for p in (arc, exe):
        if os.path.exists(p):
            os.remove(p)
    subprocess.check_call([os.path.join(SEVENZ, "7z.exe"), "a", "-t7z", "-mx=5", "-md=64m", "-ms=on", "-mmt=on",
                           arc, ".\\*"], cwd=root, stdout=subprocess.DEVNULL)
    with open(exe, "wb") as o:
        for part in (os.path.join(SEVENZ, "7z.sfx"), arc):
            with open(part, "rb") as i:
                shutil.copyfileobj(i, o)
    os.remove(arc)
    print("OK %s  %.1f MB" % (exe, os.path.getsize(exe) / 1048576.0))


if __name__ == "__main__":
    main()
