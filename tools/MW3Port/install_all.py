"""Rebuild + install every MW3 single-gun mod, then rebuild the mp_mw3_rifles collection.
Close the game (including the Plutonium process) first: build_mod refuses to install while it runs.
  python -I install_all.py"""
import os
import subprocess
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
GUNS = ('mp7', 'mp5', 'ump45', 'acr', 'm4', 'ak47', 'g36c', 'cm901', 'fad', 'm16', 'scar', 'type95', 'mk14', 'm320', 'smaw', 'rpg')
for g in GUNS:
    r = subprocess.run([sys.executable, '-I', os.path.join(HERE, 'build_mod.py'), '--gun', g, '--install'],
                       capture_output=True, text=True, errors='replace')
    print('%-6s %s' % (g, 'ok' if r.returncode == 0 else 'FAILED (game running?)\n' + (r.stdout + r.stderr)[-400:]))
    if r.returncode:
        sys.exit(1)
r = subprocess.run([sys.executable, '-I', '-X', 'utf8', os.path.join(HERE, '..', 'WeaponForge', 'collection.py'),
                    'build', 'mp_mw3_rifles', '--install'], capture_output=True, text=True, errors='replace')
print('collection', 'ok' if r.returncode == 0 else 'FAILED\n' + (r.stdout + r.stderr)[-400:])
