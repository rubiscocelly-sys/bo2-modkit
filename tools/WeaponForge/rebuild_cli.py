"""Headless WeaponForge install (same sequence as the GUI's do_install): python rebuild_cli.py
Builds mp_weaponforge from profile.json and installs it (game must be closed)."""
import json, os, sys
os.chdir(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.getcwd())
import forge_core as core
paths = core.Paths()
vanilla = core.Vanilla()
prof = json.load(open("profile.json", encoding="utf-8"))
ff, summary = core.build(prof, vanilla, paths, print)
core.install(ff, paths, summary, print)
core.install_scripts(prof, paths, print)
print("DONE", summary)
