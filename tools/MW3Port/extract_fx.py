# -*- coding: utf-8 -*-
"""Extract MW3 (IW5) FxEffectDef assets and analyse what a ported weapon needs.

Why this exists
---------------
OAT v0.34 (the linker/unlinker this project uses) can *load* IW5 zones but cannot dump
FxEffectDef: docs/SupportedAssetTypes.md marks IW5 "FxEffectDef: dumping no, loading no".
`Unlinker.exe --include-assets fx` therefore writes only zone_source/common_mp.zone and
zero fx files (checked 2026-11-18, 0 warnings 0 errors). GrayWolf v0.13+ reads IW5
fastfiles offline (no game running) and exports every fx as JSON:

    GrayWolf.exe disk-export <common_mp.ff> --game mw3 --install <MW3 dir> \
                 --out <tmp> --type fx

Measured: 498 fx, 19.4 MB, 0 failures, 1.4 s. This script wraps that command, moves the
result to 素材\\iw5\\fx and can print the dependency graph of one weapon's fx.

What can actually go into a BO2 mod
-----------------------------------
T6 fx cannot be built by OAT either (same table: T6 FxEffectDef dumping/loading both no),
so the workflow never creates a new T6 fx asset. It reuses BO2's stock fx and only
overrides assets that already exist in BO2 under the *same name*:

  * xmodel fx_rifle_shell / fx_rifle_shell_blur  (BO2 references both by name)
  * material mc/mtl_fx_shell                     (BO2 references it by name)

MW3 muzzle-flash materials (gfx_muzflash_m16, gfx_smk_white_atlas, ...) have no BO2
same-name counterpart; overriding BO2's gfx_fxt_* smoke/glow materials globally would
change every explosion and smoke effect, so the port keeps the BO2 stock flash. If exact
MW3 flash visuals are required, a T6 fx compiler / official BO2 mod tools are needed;
OAT and GrayWolf cannot do it.

Usage
-----
    python -I extract_fx.py --check              # is the 498-file set present?
    python -I extract_fx.py --export             # (re)run GrayWolf
    python -I extract_fx.py --gun acr            # fx dependency report for work/acr
    python -I extract_fx.py --fx muzzleflashes/mp16_flash_view
    python -I extract_fx.py --audit              # every fx dependency vs the asset library
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)
import paths  # noqa: E402
GAME = paths.GAME
MW3_ROOT = paths.IW5
FX_ROOT = os.path.join(MW3_ROOT, 'fx')
META = os.path.join(MW3_ROOT, '_meta')
WORK = os.path.join(HERE, 'work')
EXPECTED = 498

DEFAULT_ZONE = os.path.normpath(os.path.join(paths.MW3_GAME, 'zone', 'chinese', 'common_mp.ff'))
DEFAULT_INSTALL = os.path.dirname(os.path.dirname(os.path.dirname(DEFAULT_ZONE)))
GRAYWOLF_CANDIDATES = (
    os.environ.get('GRAYWOLF_EXE', ''),
    os.path.join(paths.GRAYWOLF, 'GrayWolf.exe'),
    os.path.join(paths.HELPER_DIR, 'tools', 'GrayWolf-0.13.0', 'GrayWolf.exe'),
)

# fx JSON fields that name another asset
REF_KEYS = ('effect', 'fxOnImpact', 'fxOnDeath', 'fxEmitted')


def find_graywolf(explicit=None):
    for p in (explicit, *GRAYWOLF_CANDIDATES):
        if p and os.path.isfile(p):
            return p
    raise SystemExit('找不到 GrayWolf.exe：用 --graywolf 指定，或设 GRAYWOLF_EXE，'
                     '或放到 _modtools\\GrayWolf-0.13.0\\GrayWolf.exe')


def count_fx(root=FX_ROOT):
    if not os.path.isdir(root):
        return 0
    return sum(1 for d, _, fs in os.walk(root) for f in fs if f.endswith('.json'))


def export(graywolf, zone, install, root=FX_ROOT, log=print):
    """Run GrayWolf into a temp dir, then replace 素材\\iw5\\fx atomically."""
    os.makedirs(META, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix='wf_iw5_fx_')
    log_path = os.path.join(META, 'fx_export.log')
    cmd = [graywolf, 'disk-export', zone, '--game', 'mw3', '--install', install,
           '--out', tmp, '--type', 'fx']
    t0 = time.time()
    with open(log_path, 'w', encoding='utf-8') as f:
        f.write(' '.join(cmd) + '\n')
        f.flush()
        p = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, timeout=1800,
                           cwd=os.path.dirname(graywolf),
                           env=dict(os.environ, GRAYWOLF_NO_UPDATE='1'))
    dt = time.time() - t0
    src = os.path.join(tmp, 'mw3', 'fx')
    n = count_fx(src)
    if p.returncode != 0 or n < EXPECTED:
        tail = open(log_path, encoding='utf-8', errors='replace').read()[-2000:]
        shutil.rmtree(tmp, ignore_errors=True)
        raise SystemExit('GrayWolf 导出失败：exit %s，%d 个 fx（预期 %d）\n%s'
                         % (p.returncode, n, EXPECTED, tail))
    old = root + '.old'
    shutil.rmtree(old, ignore_errors=True)
    if os.path.isdir(root):
        os.rename(root, old)
    os.makedirs(os.path.dirname(root), exist_ok=True)
    shutil.move(src, root)
    shutil.rmtree(tmp, ignore_errors=True)
    shutil.rmtree(old, ignore_errors=True)
    size = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(root) for f in fs)
    with open(log_path, 'a', encoding='utf-8') as f:
        f.write('result: %d fx, %.1f MB, %.1fs\n' % (n, size / 1048576.0, dt))
    log('导出完成：%d 个 fx，%.1f MB，%.1fs -> %s' % (n, size / 1048576.0, dt, root))
    return n


# ---------------------------------------------------------------- weapon / fx parsing

def read_weapon(path):
    """WEAPONFILE\\key\\value... (IW5) -> dict, order preserving."""
    text = open(path, encoding='latin-1').read()
    parts = text.split('\\')
    if not parts or parts[0] != 'WEAPONFILE':
        raise SystemExit('%s 不是 WEAPONFILE' % path)
    out = {}
    for i in range(1, len(parts) - 1, 2):
        k, v = parts[i], parts[i + 1]
        if k and k not in out:
            out[k] = v
    return out


def fx_fields(fields):
    """The fx-name fields of a weapon definition (flash / shell eject / projectile)."""
    out = {}
    for k, v in fields.items():
        if not v or '/' not in v:
            continue
        if k.endswith('Effect') or k.endswith('EffectPlayer'):
            out[k] = v
    return out


def fx_json(name):
    p = os.path.join(FX_ROOT, name.replace('/', os.sep) + '.json')
    if not os.path.isfile(p):
        return None
    return json.load(open(p, encoding='utf-8'))


def _walk(o, deps):
    if isinstance(o, dict):
        for k, v in o.items():
            if isinstance(v, str) and v:
                lk = k.lower()
                if lk in ('material', 'model', 'sound', 'soundname'):
                    deps.setdefault(lk if lk != 'soundname' else 'sound', set()).add(v)
                elif k in REF_KEYS:
                    deps.setdefault('effect', set()).add(v)
            _walk(v, deps)
    elif isinstance(o, list):
        for v in o:
            _walk(v, deps)


def expand(names):
    """Follow child effects and collect every material / model / sound they draw."""
    deps = {'effect': set(names), 'material': set(), 'model': set(), 'sound': set()}
    seen, queue = set(), list(names)
    missing = []
    while queue:
        name = queue.pop(0)
        if not name or name in seen:
            continue
        seen.add(name)
        j = fx_json(name)
        if j is None:
            missing.append(name)
            continue
        d = {}
        _walk(j, d)
        for key in ('material', 'model', 'sound'):
            deps[key] |= d.get(key, set())
        for child in d.get('effect', set()):
            if child and child not in seen:
                deps['effect'].add(child)
                queue.append(child)
    # a model's own material lives in the xmodel_export, not in the fx JSON
    for model in list(deps['model']):
        deps['material'] |= model_materials(model)
    return deps, sorted(seen), missing


def model_materials(name):
    """Material names inside an MW3 xmodel_export (MATERIAL n "name" ...)."""
    p = os.path.join(MW3_ROOT, 'model_export', name + '_lod0.xmodel_export')
    if not os.path.isfile(p):
        return set()
    out = set()
    for line in open(p, encoding='latin-1', errors='replace'):
        if line.startswith('MATERIAL '):
            m = re.match(r'MATERIAL \d+ "([^"]+)"', line)
            if m:
                out.add(m.group(1))
    return out


# ---------------------------------------------------------------- BO2 same-name check

def bo2_names():
    """(refs, own) type/name pairs in BO2 common_mp.zone.

    refs = "type,,name": the stock asset lives elsewhere, a same-name mod asset overrides
           it only where the game resolves that name (safe to replace).
    own  = "type,name": common_mp itself defines it; a mod override changes every user of
           that asset (for example fx_pistol_shell is shared by all pistols).
    """
    z = os.path.join(TOOLS, 'WeaponForge', 'vanilla', 'zone_source', 'common_mp.zone')
    refs, own = set(), set()
    if not os.path.isfile(z):
        return refs, own

    def kind(t):
        return 'model' if t == 'xmodel' else t  # the fx report uses the generic "model"

    for line in open(z, encoding='utf-8', errors='replace'):
        line = line.strip()
        if not line or line.startswith('//'):
            continue
        parts = line.split(',')
        if len(parts) >= 3:
            typ, name = kind(parts[0]), parts[-1].strip()
            if typ and name:
                (refs if not parts[1].strip() else own).add((typ, name))
        elif len(parts) == 2:
            own.add((kind(parts[0]), parts[1].strip()))
    return refs, own


def locate(root, typ, name):
    """Asset path in the MW3 library (materials may live under materials/mc/)."""
    sub = {'material': 'materials', 'model': 'xmodel', 'sound': 'sound'}.get(typ)
    if not sub:
        return None
    for cand in (os.path.join(root, sub, name + '.json'),
                 os.path.join(root, sub, name.replace('/', os.sep) + '.json')):
        if os.path.isfile(cand):
            return cand
    return None


# ---------------------------------------------------------------- commands

def cmd_check():
    n = count_fx()
    print('%s: %d 个 fx JSON（预期 %d）%s' % (FX_ROOT, n, EXPECTED, '' if n >= EXPECTED else '  ← 缺少'))
    return 0 if n >= EXPECTED else 1


def cmd_audit():
    names = []
    for d, _, fs in os.walk(FX_ROOT):
        for f in fs:
            if f.endswith('.json'):
                names.append(os.path.relpath(os.path.join(d, f), FX_ROOT)[:-5].replace(os.sep, '/'))
    names.sort()
    deps, seen, missing = expand(names)
    print('fx 资产：%d 个，展开后 %d 个；缺失 JSON %d 个' % (len(names), len(seen), len(missing)))
    if missing:
        print('  缺失：', ', '.join(missing[:10]))
    refs, _ = bo2_names()
    for typ in ('material', 'model', 'sound'):
        absent = sorted(n for n in deps[typ] if not locate(MW3_ROOT, typ, n))
        extra = ''
        if absent and typ == 'sound':
            extra = '（fx 里的 sound 是别名，不是 wav 文件名，不参与资产检查）'
        elif absent:
            bo2 = [n for n in absent if (typ, n) in refs]
            if bo2:
                extra = '（其中 BO2 有同名引用，可在游戏里解析：%s）' % ', '.join(bo2[:8])
        print('  %-8s %4d 个依赖，素材库缺 %d 个%s%s' % (
            typ, len(deps[typ]), len(absent),
            ('：' + ', '.join(absent[:8])) if absent else '', extra))
    return 0


def cmd_fx(name):
    deps, seen, missing = expand([name])
    print('fx %s：展开 %d 个 effect' % (name, len(seen)))
    for typ in ('effect', 'material', 'model', 'sound'):
        if deps[typ]:
            print('  %-8s %s' % (typ, ', '.join(sorted(deps[typ]))))
    if missing:
        print('  缺失 JSON：', ', '.join(missing))
    return 0


def gun_config(gun):
    """The build_mod.GUNS entry for a gun (weapon names, no side effects at import)."""
    try:
        if HERE not in sys.path:
            sys.path.insert(0, HERE)
        import build_mod
        return build_mod.GUNS.get(gun) or {}
    except Exception:
        return {}


def cmd_gun(gun, mw3_weapon=None, bo2_weapon=None):
    cfg = gun_config(gun)
    mw3_weapon = mw3_weapon or cfg.get('mw3_weapon') or ('iw5_%s_mp' % gun)
    wf = os.path.join(MW3_ROOT, 'weapons', mw3_weapon)
    if not os.path.isfile(wf):
        raise SystemExit('找不到 MW3 武器定义：' + wf)
    fields = read_weapon(wf)
    fx = fx_fields(fields)

    bo2 = {}
    if bo2_weapon:
        if os.path.isfile(bo2_weapon):
            bo2 = fx_fields(read_weapon(bo2_weapon))
    else:
        name = cfg.get('weapon') or ('%s_mp' % gun)
        guess = os.path.join(WORK, gun, 'base', 'weapons', name)
        if os.path.isfile(guess):
            bo2 = fx_fields(read_weapon(guess))

    deps, seen, missing = expand(fx.values())
    refs, shared = bo2_names()
    same = {'material': [], 'model': []}
    shared_hits = {'material': [], 'model': []}
    for typ in ('material', 'model'):
        for n in sorted(deps[typ]):
            if (typ, n) in refs:
                same[typ].append(n)
            elif (typ, n) in shared:
                shared_hits[typ].append(n)
    report = {
        'gun': gun, 'mw3_weapon': mw3_weapon,
        'mw3_fx': fx, 'bo2_fx': bo2,
        'fields': {k: {'mw3': v, 'bo2': bo2.get(k)} for k, v in fx.items()},
        'effects': seen, 'missing_effects': missing,
        'materials': sorted(deps['material']), 'models': sorted(deps['model']),
        'sounds': sorted(deps['sound']),
        'portable_same_name': same,
        'shared_same_name': shared_hits,
        'not_portable': sorted(set(deps['material']) - set(same['material'])),
        'assets_present': {typ: {n: bool(locate(MW3_ROOT, typ, n)) for n in deps[typ]}
                           for typ in ('material', 'model')},
    }
    outdir = os.path.join(WORK, gun)
    os.makedirs(outdir, exist_ok=True)
    out = os.path.join(outdir, 'fx.json')
    json.dump(report, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('MW3 武器 %s：%d 个 fx 字段，展开 %d 个 effect' % (mw3_weapon, len(fx), len(seen)))
    for k, v in fx.items():
        print('  %-24s %s' % (k, v))
        if bo2.get(k):
            print('  %-24s -> BO2 %s' % ('', bo2[k]))
    print('  材质 %d、模型 %d、音效 %d' % (len(deps['material']), len(deps['model']), len(deps['sound'])))
    if same['material'] or same['model']:
        print('  可同名覆盖（BO2 引用）：材质 %s；模型 %s' % (
            ', '.join(same['material']) or '无', ', '.join(same['model']) or '无'))
    if shared_hits['material'] or shared_hits['model']:
        print('  BO2 自有、覆盖会全局影响（默认不覆盖）：材质 %s；模型 %s' % (
            ', '.join(shared_hits['material']) or '无', ', '.join(shared_hits['model']) or '无'))
    if report['not_portable']:
        print('  BO2 无同名、不能直接覆盖的材质：%s' % ', '.join(report['not_portable']))
    print('  报告 -> %s' % out)
    return 0


def main():
    ap = argparse.ArgumentParser(description='MW3 (IW5) fx extraction / dependency report')
    ap.add_argument('--graywolf', help='GrayWolf.exe')
    ap.add_argument('--zone', default=DEFAULT_ZONE, help='MW3 common_mp.ff')
    ap.add_argument('--install', default=DEFAULT_INSTALL, help='MW3 install root')
    ap.add_argument('--export', action='store_true', help='force re-export with GrayWolf')
    ap.add_argument('--check', action='store_true', help='only verify the fx folder')
    ap.add_argument('--audit', action='store_true', help='check every fx dependency')
    ap.add_argument('--fx', help='print one fx dependency graph')
    ap.add_argument('--gun', help='weapon folder under work/ (acr, mp7, ...)')
    ap.add_argument('--mw3-weapon', help='MW3 weapon file name (default iw5_<gun>_mp)')
    ap.add_argument('--bo2-weapon', help='BO2 weapon file for the field mapping')
    args = ap.parse_args()

    if args.check:
        return cmd_check()
    if args.export:
        return export(find_graywolf(args.graywolf), args.zone, args.install)
    if args.audit:
        return cmd_audit()
    if args.fx:
        return cmd_fx(args.fx)
    if args.gun:
        return cmd_gun(args.gun, args.mw3_weapon, args.bo2_weapon)
    if count_fx() < EXPECTED:
        print('fx 目录还没有完整导出，正在运行 GrayWolf…')
        export(find_graywolf(args.graywolf), args.zone, args.install)
    return cmd_check()


if __name__ == '__main__':
    sys.exit(main())
