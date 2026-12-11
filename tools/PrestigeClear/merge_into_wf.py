import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "WeaponForge"))
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "WeaponForge"))
import forge_core as core
prof = core.load_profile()
if "mp_prestigeclear" not in prof["merge_mods"]:
    prof["merge_mods"].append("mp_prestigeclear")
core.save_profile(prof)
v = core.Vanilla(); paths = core.Paths()
ff, summary = core.build(prof, v, paths, print)
core.install(ff, paths, summary, print)
core.install_scripts(prof, paths, print)
print("DONE", summary)
