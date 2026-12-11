"""Link a CharForge package + a folder of baked player xanims (physbake.py output) into one test mod.

python -I physmod.py <package> <mod name> <baked xanim dir>      (e.g. mychar_phys mp_phystest work/_phys_bake/mychar_phys)
"""
import os, sys, json, shutil, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
CF = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.dirname(CF))
import paths  # noqa: E402
sys.path.insert(0, CF)
import charpack  # noqa: E402

GAME = charpack.GAME


def main():
    pkg, mod, xdir = sys.argv[1:4]
    if charpack.game_running():
        raise SystemExit('game is running: close Plutonium first (replacing a loaded mod.ff crashes it)')
    m = charpack.load(pkg)
    anims = sorted(os.listdir(xdir))
    work = os.path.join(CF, 'work', '_phys_' + mod.lower())
    if os.path.isdir(work):
        shutil.rmtree(work)
    raw = os.path.join(work, 'raw')
    shutil.copytree(xdir, os.path.join(raw, 'xanim'))
    charpack.copy_raw([m], raw)
    zs = os.path.join(work, 'zone_source')
    os.makedirs(zs)
    # xanims first: hitbox.patch needs the character's xmodels consecutive at the end of the zone
    lines = ['>game,T6', '>name,mod', '>iwd,mod', ''] + ['xanim,%s' % n for n in anims] + charpack.zone_lines([m])
    open(os.path.join(zs, 'mod.zone'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    oat = paths.LINKER
    r = subprocess.run([oat, '--base-folder', work, '--load', os.path.join(GAME, 'zone', 'all', 'patch_mp.ff'),
                        '--load', os.path.join(GAME, 'zone', 'all', 'common_mp.ff'), 'mod'],
                       capture_output=True, text=True, errors='replace')
    print('\n'.join([l for l in (r.stdout + r.stderr).splitlines()
                     if not l.startswith(('Loaded ', 'Unloaded '))][-8:]))
    out = os.path.join(work, 'zone_out', 'mod')
    ff, iwd = os.path.join(out, 'mod.ff'), os.path.join(out, 'mod.iwd')
    if r.returncode != 0 or not (os.path.isfile(ff) and os.path.isfile(iwd)):
        raise SystemExit('Linker failed')
    charpack.post_link(ff, [m], log=print)
    dst = os.path.join(charpack.MODS, mod)
    os.makedirs(dst, exist_ok=True)
    shutil.copyfile(ff, os.path.join(dst, 'mod.ff'))
    shutil.copyfile(iwd, os.path.join(dst, 'mod.iwd'))
    json.dump({'name': mod, 'author': 'CharForge research', 'version': '0.3',
               'description': 'Physics test: %s + %d baked player anims' % (pkg, len(anims))},
              open(os.path.join(dst, 'mod.json'), 'w', encoding='utf-8'))
    charpack.register(mod, [m], log=print)
    print('installed %s: %d xanims, mod.ff %.1f MB' % (dst, len(anims), os.path.getsize(ff) / 1048576))


if __name__ == '__main__':
    main()
