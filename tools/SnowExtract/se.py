"""Wrapper for SnowExtract.dll that supplies the AES key itself (the key is never printed).

python -I se.py list|export|json|raw <regex> [outDir]          base game paks (encrypted, key added here)
python -I se.py --mods list|export|json|raw <regex> [outDir]   Paks/mods (uncensor paks, unencrypted, UE4.26)

The paks directory comes from paths.SNOW_PAKS (BO2_SNOW_PAKS / config.local.json); do not pass it.
Any extra args are passed through. Exit code = SnowExtract's exit code.
"""
import os, subprocess, sys
SE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(SE)
sys.path.insert(0, ROOT)
import paths
DN = paths.require(paths.DOTNET, '.NET runtime (dotnet.exe, BO2_DOTNET)')
DLL = os.path.join(SE, 'bin', 'out', 'SnowExtract.dll')
PAKS = os.path.normpath(paths.SNOW_PAKS)

a = sys.argv[1:]
mods = bool(a) and a[0] == '--mods'
if mods:
    a = a[1:]
if len(a) < 2 or a[0] not in ('list', 'export', 'json', 'raw'):
    print(__doc__); sys.exit(2)
if '--aes' in a:
    print('do not pass --aes; the wrapper adds it'); sys.exit(2)
args = [DN, DLL, a[0], PAKS + (r'\mods' if mods else '')] + a[1:]
if mods:
    args += ['--game', 'GAME_UE4_26', '--parse-game', 'GAME_Snowbreak']
else:
    with open(os.path.join(SE, 'aes_key.txt')) as f:
        args += ['--aes', f.read().strip()]
r = subprocess.run(args, capture_output=True, text=True, encoding='utf-8', errors='replace')
sys.stdout.write(r.stdout)
sys.stderr.write(r.stderr)
sys.exit(r.returncode)
