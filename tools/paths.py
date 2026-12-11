"""Single source of truth for project paths (stdlib only).

Use from a tool one level below this folder:
    import os, sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    import paths

Resolution order for every configurable location:
    1. environment variable (name shown next to each entry, e.g. BO2_GAME)
    2. config.local.json next to this file (keys = the same names without the BO2_ prefix, lower-case;
       e.g. {"game": "<BO2_GAME>", "blender": "<PATH_TO_BLENDER>"}) - never committed
    3. built-in default

TOOLS is always this file's folder. GAME (the Black Ops 2 install) defaults to the parent folder when that
folder looks like a BO2 install (has zone/all) - i.e. the tools live inside the game folder as `_modtools`.
In a standalone checkout set BO2_GAME / "game". Run `python paths.py` to see what resolved and what is missing.
"""
import json
import os
import shutil

TOOLS = os.path.dirname(os.path.abspath(__file__))


def _load_local():
    p = os.path.join(TOOLS, 'config.local.json')
    if os.path.isfile(p):
        try:
            with open(p, encoding='utf-8') as fh:
                return {str(k).lower(): v for k, v in json.load(fh).items()}
        except (OSError, ValueError) as e:
            print('[paths] cannot read %s: %s' % (p, e))
    return {}


_LOCAL = _load_local()


def _cfg(name, default=''):
    """name = env var name (BO2_*). Returns env > config.local.json > default."""
    v = os.environ.get(name, '').strip()
    if v:
        return v
    v = _LOCAL.get(name[4:].lower() if name.startswith('BO2_') else name.lower())
    if v:
        return os.path.expandvars(str(v))
    return default


def _which(*names):
    for n in names:
        w = shutil.which(n)
        if w:
            return w
    return ''


def _default_game():
    parent = os.path.dirname(TOOLS)
    return parent if os.path.isdir(os.path.join(parent, 'zone', 'all')) else ''


# --- the game install ---------------------------------------------------------------------------------------
GAME = _cfg('BO2_GAME', _default_game())                     # BO2 root (has zone/, storage/, games/)
ZONE_ALL = os.path.join(GAME, 'zone', 'all')
STORAGE = os.path.join(GAME, 'storage', 't6')
MODS = os.path.join(STORAGE, 'mods')
SCRIPTS_MP = os.path.join(STORAGE, 'scripts', 'mp')
UI_MP = os.path.join(STORAGE, 'ui_mp')

# Plutonium r5369 (official client, LAN mode). Its storage/t6/mods may be a junction to MODS.
# Global scripts / Lua are edited in SCRIPTS_MP / UI_MP and pushed to R5369_RAW by r5369_sync.py.
R5369 = _cfg('BO2_R5369', os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Plutonium'))
R5369_RAW = os.path.join(R5369, 'storage', 't6', 'raw')
R5369_PLAYERS_MODS = os.path.join(R5369, 'storage', 't6', 'players', 'mods')
R5369_LOG = os.path.join(R5369, 'storage', 't6', 'main', 'console_mp.log')

# --- third-party tools (not shipped with the repo; see THIRD_PARTY.md) ----------------------------------------
OAT = _cfg('BO2_OAT', os.path.join(TOOLS, 'OpenAssetTools'))                  # general OAT (camo, CharForge)
OAT_341 = _cfg('BO2_OAT_341', os.path.join(TOOLS, 'OpenAssetTools_0.34.1'))   # weapons need 0.34.1+
LINKER = os.path.join(OAT, 'Linker.exe')
UNLINKER = os.path.join(OAT, 'Unlinker.exe')
IMGCONV = os.path.join(OAT, 'ImageConverter.exe')
GSC_TOOL = _cfg('BO2_GSC_TOOL', os.path.join(TOOLS, 'gsc-tool', 'gsc-tool.exe'))
GRAYWOLF = _cfg('BO2_GRAYWOLF', os.path.join(TOOLS, 'GrayWolf-0.13.0'))
BLENDER = _cfg('BO2_BLENDER', _which('blender', 'blender.exe'))
SEVENZ = _cfg('BO2_SEVENZ', os.path.join(os.environ.get('ProgramFiles', ''), '7-Zip'))
KUNA = _cfg('BO2_KUNA', _which('kuna', 'kuna.exe'))
_DOTNET_LOCAL = os.path.join(TOOLS, '_downloads', 'dotnet', 'dotnet.exe')
DOTNET = _cfg('BO2_DOTNET', _DOTNET_LOCAL if os.path.isfile(_DOTNET_LOCAL) else _which('dotnet', 'dotnet.exe'))  # SnowExtract (.NET 10)

# --- inside the tools folder ---------------------------------------------------------------------------------
CAMO = os.path.join(TOOLS, 'Camo')
CAMO_SHARED = os.path.join(CAMO, 'shared')                   # dxt.py + stock camo assets + mp tables + gun_models
CAMO_GUN_MODELS = os.path.join(CAMO_SHARED, 'gun_models')
CAMO_STOCK = os.path.join(CAMO_SHARED, 'stock')
CAMO_TABLES = os.path.join(CAMO_SHARED, 'tables', 'mp')
MW3_REF = os.path.join(TOOLS, 'MW3Port', 'ref')              # stock refs dumped from YOUR game install

# --- source material you extract yourself (never shipped) ----------------------------------------------------
MATERIAL = _cfg('BO2_MATERIAL', os.path.join(GAME, '素材') if GAME else '')   # extracted source material
IW5 = _cfg('BO2_IW5', os.path.join(MATERIAL, 'iw5') if MATERIAL else '')     # MW3 retail dump
MW3_GAME = _cfg('BO2_MW3_GAME')                              # Modern Warfare 3 install (MW3Port sounds/data)
SNOW_PAKS = _cfg('BO2_SNOW_PAKS')                            # Snowbreak Content/Paks (SnowExtract)
HELPER_DIR = _cfg('BO2_HELPER_DIR')                          # optional scratch workspace used by a few research scripts
CLEAN_PACK = _cfg('BO2_CLEAN_PACK')                          # untouched clean BO2 pack (Release installers)
REA_PROJ = _cfg('BO2_REA_PROJ')                              # IDA/REA disassembly project folder (research scripts)


def require(path, what):
    """Return path if it exists, else raise a readable error telling the user which setting to fix."""
    if path and os.path.exists(path):
        return path
    raise FileNotFoundError('%s not found (%r). Set it via environment variable or _modtools/config.local.json; '
                            'run `python paths.py` to check.' % (what, path))


_REPORT = ('GAME', 'TOOLS', 'ZONE_ALL', 'MODS', 'SCRIPTS_MP', 'UI_MP', 'R5369', 'R5369_RAW', 'OAT', 'OAT_341',
           'GSC_TOOL', 'GRAYWOLF', 'BLENDER', 'SEVENZ', 'KUNA', 'CAMO_SHARED', 'MW3_REF', 'MATERIAL', 'IW5',
           'MW3_GAME', 'SNOW_PAKS', 'DOTNET', 'HELPER_DIR', 'CLEAN_PACK', 'REA_PROJ')

if __name__ == '__main__':
    print('config.local.json: %s' % ('loaded' if _LOCAL else 'not found (optional)'))
    for k in _REPORT:
        p = globals()[k]
        print('%-12s %-8s %s' % (k, 'ok' if p and os.path.exists(p) else ('unset' if not p else 'MISSING'), p))
