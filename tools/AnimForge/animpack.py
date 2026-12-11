"""AnimForge animation packs, merged into mp_weaponforge by WeaponForge (like CharForge packages).

A pack is AnimForge/work/packs/<name>/ built by `animforge.py pack --spec packs/<name>.json`:
  anim.json   {"name", "label", "description", "gun", "xanims": [...],
               "weapons": {weapon: {field: value}}, "attachmentunique": {au: {field: value}},
               "report": [...], "built": "..."}
  raw/xanim/  the converted animations
  preview.png thumbnail, sheet.png all animations
The field edits point the weapon / attachment-combination anim fields at the new xanims and set the
reload times; WeaponForge applies them before its own stat edits (stat edits win on the same field).
Which packs are inside an installed mod is recorded in installed.json (mod -> [pack names]).
"""
import json
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
PACKS = os.path.join(HERE, 'work', 'packs')
REGISTRY = os.path.join(HERE, 'installed.json')


def load(name):
    m = json.load(open(os.path.join(PACKS, name, 'anim.json'), encoding='utf-8'))
    m['dir'] = os.path.join(PACKS, name)
    return m


def list_packages():
    out = []
    if os.path.isdir(PACKS):
        for n in sorted(os.listdir(PACKS)):
            if os.path.isfile(os.path.join(PACKS, n, 'anim.json')):
                out.append(load(n))
    return out


def check(manifests):
    """Two packs may not edit the same field of the same asset."""
    seen = {}
    for m in manifests:
        for kind in ('weapons', 'attachmentunique'):
            for asset, edits in m[kind].items():
                for f in edits:
                    k = (kind, asset, f)
                    if k in seen:
                        raise ValueError('%s %s.%s is changed by both %s and %s' % (kind, asset, f, seen[k], m['name']))
                    seen[k] = m['name']


def edits(manifests):
    """-> (weapon edits, attachmentunique edits) merged over all packs"""
    w, au = {}, {}
    for m in manifests:
        for k, e in m['weapons'].items():
            w.setdefault(k, {}).update(e)
        for k, e in m['attachmentunique'].items():
            au.setdefault(k, {}).update(e)
    return w, au


def zone_lines(manifests):
    return ['xanim,%s' % x for m in manifests for x in m['xanims']]


def asset_names(manifests):
    return {x for m in manifests for x in m['xanims']}


def copy_raw(manifests, dst_raw):
    for m in manifests:
        s = os.path.join(m['dir'], 'raw', 'xanim')
        if os.path.isdir(s):
            shutil.copytree(s, os.path.join(dst_raw, 'xanim'), dirs_exist_ok=True)


def preview_path(m):
    p = os.path.join(m['dir'], 'preview.png')
    return p if os.path.isfile(p) else None


def sheet_path(m):
    p = os.path.join(m['dir'], 'sheet.png')
    return p if os.path.isfile(p) else None


def read_registry():
    if os.path.isfile(REGISTRY):
        return json.load(open(REGISTRY, encoding='utf-8'))
    return {}


def register(mod_name, manifests, mods_dir):
    """Record which packs mod_name now contains (empty = none); drop mods whose mod.ff is gone."""
    reg = read_registry()
    if manifests:
        reg[mod_name] = [m['name'] for m in manifests]
    else:
        reg.pop(mod_name, None)
    for mod in list(reg):
        if not os.path.isfile(os.path.join(mods_dir, mod, 'mod.ff')):
            reg.pop(mod)
    json.dump(reg, open(REGISTRY, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    return reg
