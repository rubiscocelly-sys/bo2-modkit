"""Push project global scripts / Lua to Plutonium r5369 raw\ (run after any build that regenerates charforge.gsc etc.).
usage: python r5369_sync.py [--dry]
Skips: bots*.gsc, ranked.gsc (r5369 has its own), *.bak*, mainmenu.lua (not used on r5369 raw), identical files, and files whose r5369 copy is newer.
Close nothing needed: scripts are read at map load."""
import os, sys, shutil, filecmp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths

DRY = '--dry' in sys.argv
SKIP_NAMES = {'ranked.gsc', 'mainmenu.lua'}

def skip(name):
    return name in SKIP_NAMES or name.startswith('bots') or '.bak' in name

def sync(src_root, dst_root):
    n = 0
    for d, _, files in os.walk(src_root):
        for f in files:
            if skip(f):
                continue
            s = os.path.join(d, f)
            t = os.path.join(dst_root, os.path.relpath(s, src_root))
            if os.path.isfile(t) and filecmp.cmp(s, t, shallow=False):
                continue
            if os.path.isfile(t) and os.path.getmtime(t) > os.path.getmtime(s):
                print('keep newer r5369 file: ' + os.path.relpath(s, src_root))   # e.g. official scoreboard.lua
                continue
            print(('would copy ' if DRY else 'copy ') + os.path.relpath(s, src_root))
            if not DRY:
                os.makedirs(os.path.dirname(t), exist_ok=True)
                shutil.copy2(s, t)
            n += 1
    return n

if not os.path.isdir(paths.R5369_RAW):
    sys.exit('r5369 raw not found: ' + paths.R5369_RAW)
n = sync(paths.SCRIPTS_MP, os.path.join(paths.R5369_RAW, 'scripts', 'mp'))
n += sync(os.path.join(paths.STORAGE, 'ui_mp'), os.path.join(paths.R5369_RAW, 'ui_mp'))
print('%d file(s) %s' % (n, 'to sync' if DRY else 'synced'))
