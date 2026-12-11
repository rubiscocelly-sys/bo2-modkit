"""AnimForge - port IW9 (MWII) viewmodel animations onto a BO2 weapon (first target: hk416_mp).

  python -I animforge.py pack --spec packs\m16_hk416.json        whole pack -> work\packs\<name>\ (WeaponForge merges it)
  python -I animforge.py convert --mw <dump.json> --idle "#39" --action "#8" --out <xanim file> --name <xanim name>
      [--template viewmodel_hk416_reload]                          one anim, for experiments
  python -I animforge.py testmod --spec test_reload.json [--install]   stand-alone test mod mp_m16anim
  python -I animforge.py selftest                                  xanim codec on the stock refs + pack readback

The MW dump comes from blender_dump.py (run in Blender on the MW rig .blend).
Stock BO2 references live in stock\\ (xanim\\, model_export\\ dumped with OAT Unlinker from common_mp.ff).
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import bo2rig  # noqa: E402
import retarget  # noqa: E402
import xanim  # noqa: E402
from qmath import T, vsub  # noqa: E402

STOCK = os.path.join(HERE, 'stock')

GUNS = {
    'hk416': dict(gun='t6_wpn_ar_hk416_view_lod0.glb', mag='t6_attach_mag_hk416_view_lod0.glb',
                  mag_offset=(3.389, 0.0, -0.383), idle='viewmodel_hk416_idle'),
    # Type 25 (bullpup): no j_bolt / j_handle; bolt + charging handle are one bone j_reload (stock fire /
    # empty reload / first raise slide it back 3.27 in, translation only)
    # Points measured on the stock meshes (gun space, inches): charging-handle knob centre on top of the
    # receiver under the carry handle; magazine centre (tag_clip-local; the Type 25 mag is 8.5 in long and
    # leans 18 deg forward). Travel of j_reload = 3.27 in (stock fire).
    'type95': dict(gun='t6_wpn_ar_type95_view_lod0.glb', mag='t6_attach_mag_type95_view_lod0.glb',
                   mag_offset=(-8.38, 0.0, -0.678), idle='viewmodel_type95_ar_idle',
                   retarget=dict(dst_bolt=None, dst_handle='j_reload', dst_handle_pt=(0.25, 0.0, 2.84),
                                 dst_mag_center=(0.755, 0.0, -3.662), handle_max=3.27,
                                 dst_mag_axis=((-0.57, 0.0, 0.39), (2.08, 0.0, -7.71)),
                                 dst_mag_base=((2.47, 0.0, -7.45), (0.540, 0.0, -0.841)),
                                 dst_mag_profile=[[-0.25, -0.905, 1.274], [0.408, -1.856, 1.356], [1.067, -1.904, 1.439], [1.725, -1.835, 1.514], [2.384, -1.765, 1.512], [3.042, -1.799, 1.483], [3.701, -1.86, 1.454], [4.359, -1.968, 1.425], [5.018, -2.07, 1.339], [5.676, -2.301, 1.235], [6.335, -2.544, 1.122], [6.993, -2.788, 0.966], [7.651, -2.825, 0.717], [8.31, -1.359, 0.468]])),
}
# Type 25 with the M320 grenade launcher (au_type95_gl, rifle mode): same gun / mag, the stock GL idle is the
# reference (left hand on the launcher grip: 2.4 in forward, 2.6 in lower than the plain idle). attach = extra
# rigid view models for previews: (glb, viewModelOffset from j_gun).
GUNS['type95_gl'] = dict(GUNS['type95'], idle='viewmodel_type95_ar_gl_idle',
                         attach=[('t6_attach_gl_m320_view_lod0.glb', (5.068, 0.0, -0.93))])


def make_rig(gun):
    g = GUNS[gun]
    me = os.path.join(STOCK, 'model_export')
    return bo2rig.Rig(os.path.join(me, g['gun']), os.path.join(me, g['mag']), g['mag_offset'])


def stock_anim(name):
    return xanim.read(os.path.join(STOCK, 'xanim', name))


def build_retargeter(gun, mw_frames_idle, template, source=None):
    """source: the pack spec's "source" dict (source-rig bone names / points, see retarget.DEFAULT_CFG);
    merged over GUNS[gun]['retarget'] (BO2 side)."""
    rig = make_rig(gun)
    idle = stock_anim(GUNS[gun]['idle'])
    cfg = dict(GUNS[gun].get('retarget') or {})
    cfg.update(source or {})
    shift = cfg.pop('gun_shift', None)
    if shift is None:
        # pivot shift MW gun -> BO2 gun = magwell offset
        m = retarget.Retargeter._mw_torso(mw_frames_idle)
        mag_m = (m['j_gun'].inv() * m['j_mag1']).p
        shift = vsub(rig.mag_base.p, mag_m)
    return retarget.Retargeter(rig, idle, mw_frames_idle, tuple(shift), template, cfg=cfg)


def cmd_convert(a):
    mw, _ = retarget.load_mw(a.mw, [a.idle, a.action])
    tmpl = stock_anim(a.template)
    rt = build_retargeter(a.gun, mw[a.idle][0], tmpl)
    out = rt.run(mw[a.action], name=a.name)
    ev = retarget.events(rt, out)
    notes = [('sndnt#fly_reload_cloth_sm', 1)]
    if 'mag_out' in ev:
        notes += [('sndnt#fly_%s_mag_out' % a.gun, ev['mag_out']), ('rmbnt#reload_large', ev['mag_out'])]
    if 'mag_in' in ev:
        notes += [('sndnt#fly_%s_mag_in' % a.gun, ev['mag_in']), ('rmbnt#reload_large', ev['mag_in'])]
    if 'bolt_back' in ev:
        notes += [('sndnt#fly_%s_bolt_back' % a.gun, ev['bolt_back']), ('rmbnt#reload_small', ev['bolt_back'])]
    if 'bolt_release' in ev:
        notes += [('sndnt#fly_%s_bolt_release' % a.gun, ev['bolt_release']), ('rmbnt#reload_medium', ev['bolt_release'])]
    out.notes = sorted(notes, key=lambda x: x[1])
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    xanim.write(out, a.out)
    back = xanim.read(a.out)
    qe, te = xanim.max_diff(out, back)
    info = dict(rt.report, events=ev, length=out.frames / 30.0, encode_err_deg=round(qe, 3),
                encode_err_in=round(te, 4), bytes=os.path.getsize(a.out))
    print(json.dumps(info, ensure_ascii=True))
    return info


TEST_MOD = 'mp_m16anim'
BUILD_TEST = os.path.join(HERE, 'build_test')


def _forge():
    wf = os.path.join(os.path.dirname(HERE), 'WeaponForge')
    if wf not in sys.path:
        sys.path.insert(0, wf)
    import forge_core
    return forge_core


def link_zone(fc, paths, build_dir, zone_lines, log=print):
    """OAT Linker with patch_mp + common_mp loaded; unknown assets become references (as WeaponForge)."""
    import re
    src = os.path.join(build_dir, 'zone_source')
    os.makedirs(src, exist_ok=True)
    refs = []
    if os.path.isfile(fc.REF_CACHE):
        with open(fc.REF_CACHE, 'r', encoding='ascii') as f:
            refs = [l.strip() for l in f if l.strip() and l.strip() not in zone_lines]
    miss_re = re.compile(r'Missing asset "([^"]+)" of type "([^"]+)"')
    for attempt in range(1, 121):
        with open(os.path.join(src, 'mod.zone'), 'w', encoding='ascii') as f:
            f.write('\n'.join(dict.fromkeys(zone_lines + refs)) + '\n')
        code, out = fc.run([paths.linker, '-b', build_dir, '--load', paths.patch_mp, '--load', paths.common_mp, 'mod'])
        missing = []
        for m in miss_re.finditer(out):
            line = '%s,,%s' % (m.group(2), m.group(1))
            if line not in refs and line not in missing:
                missing.append(line)
        if 'Created zone' in out and code == 0:
            log('linked (attempt %d, %d references)' % (attempt, len(refs)))
            return os.path.join(build_dir, 'zone_out', 'mod', 'mod.ff')
        if not missing:
            raise RuntimeError('Linker failed:\n' + '\n'.join(l for l in out.splitlines() if 'ERROR' in l or 'rror' in l)[-3000:])
        refs.extend(missing)
    raise RuntimeError('too many linker retries')


def cmd_testmod(a):
    """standalone test mod: hk416_mp with the converted reload anims"""
    import shutil
    fc = _forge()
    paths = fc.Paths()
    spec = json.load(open(a.spec))
    shutil.rmtree(BUILD_TEST, ignore_errors=True)
    raw = os.path.join(BUILD_TEST, 'raw')
    zone = ['// generated by AnimForge (test)', '>game,T6', '']
    for sub in os.listdir(fc.VANILLA_DIR):
        s = os.path.join(fc.VANILLA_DIR, sub)
        if os.path.isdir(s) and sub not in ('weapons', 'attachment', 'attachmentunique', 'zone_source'):
            shutil.copytree(s, os.path.join(raw, sub))
    os.makedirs(os.path.join(raw, 'xanim'), exist_ok=True)
    for x in spec['xanims']:
        shutil.copyfile(os.path.join(HERE, spec.get('xanim_dir', 'work/xanim'), x), os.path.join(raw, 'xanim', x))
        zone.append('xanim,' + x)
    for weapon, edits in spec['weapons'].items():
        wf = fc.AssetFile.load(os.path.join(fc.VANILLA_DIR, 'weapons', weapon))
        for k, v in edits.items():
            if not wf.has(k):
                raise KeyError('%s has no field %s' % (weapon, k))
            wf.set(k, str(v))
        wf.save(os.path.join(raw, 'weapons', weapon))
        zone.append('weapon,' + weapon)
    ff = link_zone(fc, paths, BUILD_TEST, zone)
    # read back: assets present, xanims byte-identical
    rb = os.path.join(BUILD_TEST, 'readback')
    code, out = fc.run([paths.unlinker, '--include-assets', 'xanim,weapon', '-o', rb, ff])
    for x in spec['xanims']:
        # OAT re-sorts bones by track type, so compare decoded values by bone name
        mine, back = xanim.read(os.path.join(raw, 'xanim', x)), xanim.read(os.path.join(rb, 'xanim', x))
        qe, te = xanim.max_diff(mine, back)
        ok = (qe < 0.05 and te < 1e-4 and mine.notes == back.notes and mine.frames == back.frames
              and sorted(mine.bones) == sorted(back.bones))
        print('readback xanim %-40s %s (%.4f deg, %.6f in)' % (x, 'same' if ok else 'DIFFERENT', qe, te))
        if not ok:
            raise RuntimeError('xanim readback differs: ' + x)
    for weapon, edits in spec['weapons'].items():
        wf = fc.AssetFile.load(os.path.join(rb, 'weapons', weapon))
        for k, v in edits.items():
            print('readback %s %s = %s' % (weapon, k, wf.get(k)))
    print('mod.ff', os.path.getsize(ff), 'bytes')
    if a.install:
        mod_dir = os.path.join(paths.game, 'storage', 't6', 'mods', TEST_MOD)
        os.makedirs(mod_dir, exist_ok=True)
        shutil.copyfile(ff, os.path.join(mod_dir, 'mod.ff'))
        with open(os.path.join(mod_dir, 'mod.json'), 'w', encoding='utf-8') as f:
            json.dump({'name': TEST_MOD, 'author': 'AnimForge', 'description': 'test: MWII M16 reload on hk416_mp',
                       'version': '0.1'}, f)
        print('installed to', mod_dir)


PACKS = os.path.join(HERE, 'work', 'packs')


def make_notes(kind, rt, out, tmpl, gun):
    """notetracks for a converted anim. reload: from detected magazine / bolt events;
    raise: charging-handle events + the stock rumbles rescaled; scale: stock notes rescaled; none."""
    ev = retarget.events(rt, out)
    notes = []
    if kind == 'reload':
        notes.append(('sndnt#fly_reload_cloth_sm', 1))
        if 'mag_out' in ev:
            notes += [('sndnt#fly_%s_mag_out' % gun, ev['mag_out']), ('rmbnt#reload_large', ev['mag_out'])]
        if 'mag_in' in ev:
            notes += [('sndnt#fly_%s_mag_in' % gun, ev['mag_in']), ('rmbnt#reload_large', ev['mag_in'])]
    if kind in ('reload', 'raise'):
        for k, snd, rmb in (('bolt_back', 'bolt_back', 'reload_small'), ('handle_back', 'bolt_back', 'reload_small'),
                            ('bolt_release', 'bolt_release', 'reload_medium'),
                            ('handle_release', 'bolt_release', 'reload_medium')):
            if k in ev and not any(n == 'sndnt#fly_%s_%s' % (gun, snd) and abs(f - ev[k]) < 3 for n, f in notes):
                notes += [('sndnt#fly_%s_%s' % (gun, snd), ev[k]), ('rmbnt#' + rmb, ev[k])]
    if kind in ('scale', 'raise'):
        k = out.frames / float(max(1, tmpl.frames))
        for n, f in tmpl.notes:
            if kind == 'raise' and n.startswith('sndnt#'):
                continue  # handle sounds come from the events above
            notes.append((n, min(out.frames, int(round(f * k)))))
    return sorted(notes, key=lambda x: x[1]), ev


def cmd_pack(a):
    """convert every anim of a pack spec and write work/packs/<name>/ (anim.json + raw/xanim + preview)."""
    import shutil
    import time
    spec = json.load(open(a.spec, encoding='utf-8'))
    name = spec['name']
    gun = spec['gun']
    prefix = spec['prefix']
    dst = os.path.join(PACKS, name)
    shutil.rmtree(dst, ignore_errors=True)
    xdir = os.path.join(dst, 'raw', 'xanim')
    os.makedirs(xdir)
    actions = [spec['mw_idle']] + [x['action'] for x in spec['anims']]
    mw, _ = retarget.load_mw(os.path.join(HERE, spec['mw_dump']), list(dict.fromkeys(actions)))
    idle = mw[spec['mw_idle']][0]
    made = {}
    report = []
    for x in spec['anims']:
        tname = x.get('template') or (x['replaces'][0] if x['replaces'] else list(x['fields'].values())[0])
        tmpl = stock_anim(tname)
        rt = build_retargeter(x.get('gun', gun), idle, tmpl, spec.get('source'))
        if 'end_blend' in x:
            rt.opts['end_blend'] = x['end_blend']
        rt.opts.update(x.get('opts') or {})
        frames = mw[x['action']]
        n = len(frames)
        if x.get('src_fps', 30) != 30:
            n = int(round((n - 1) * 30.0 / x['src_fps'])) + 1
        if x.get('frames'):
            n = x['frames']
        frames = retarget.resample(frames, n)
        out = rt.run(frames, name=prefix + x['name'], looped=bool(x.get('looped')),
                     blend_start=x.get('blend_start', True), blend_end=x.get('blend_end', True))
        out.notes, ev = make_notes(x.get('notes', 'none'), rt, out, tmpl, gun)
        path = os.path.join(xdir, prefix + x['name'])
        xanim.write(out, path)
        back = xanim.read(path)
        qe, te = xanim.max_diff(out, back)
        made[x['name']] = dict(xanim=prefix + x['name'], frames=out.frames, events=ev)
        r = dict(anim=x['name'], frames=out.frames + 1, seconds=round(out.frames / 30.0, 2), events=ev,
                 reach=rt.report.get('reach_overshoot'), shoulder=rt.report.get('shoulder_reach', 0),
                 mags=rt.report.get('mag_switch'), enc=(round(qe, 3), round(te, 4)), notes=len(out.notes))
        report.append(r)
        print(json.dumps(r, ensure_ascii=True))
    # field edits on every weapon / attachment combination of this gun
    fc = _forge()
    names = {}
    field_rules = {}
    for x in spec['anims']:
        for s in x['replaces']:
            names[s] = prefix + x['name']
        for f, v in (x.get('fields') or {}).items():
            field_rules[(f, v)] = prefix + x['name']
    times = {}
    for key, t in spec.get('reload_times', {}).items():
        if key in made:
            m = made[key]
            for f in t['time']:
                times[f] = '%.3f' % ((m['frames'] - 1) / 30.0)
            if 'mag_in' in m['events']:
                for f in t['add']:
                    times[f] = '%.3f' % (m['events']['mag_in'] / 30.0)
    for x in spec['anims']:
        for f, v in (x.get('times') or {}).items():
            if v == 'length':
                times[f] = '%.3f' % (made[x['name']]['frames'] / 30.0)
    edits = {'weapons': {}, 'attachmentunique': {}}
    for kind in ('weapons', 'attachmentunique'):
        d = os.path.join(fc.VANILLA_DIR, kind)
        for fn in sorted(os.listdir(d)):
            if spec['weapons_match'] not in fn:
                continue
            af = fc.AssetFile.load(os.path.join(d, fn))
            e = {}
            for k in af.keys:
                v = af.get(k)
                if (k, v) in field_rules:
                    e[k] = field_rules[(k, v)]
                elif v in names:
                    e[k] = names[v]
            if e and kind == 'weapons' and 'reloadAnim' in e:
                for f, v in times.items():
                    if af.has(f):
                        e[f] = v
            if e:
                edits[kind][fn] = e
    for kind, assets in (spec.get('extra_edits') or {}).items():
        for asset, e in assets.items():
            edits[kind].setdefault(asset, {}).update(e)
    manifest = dict(name=name, label=spec['label'], description=spec['description'], gun=gun,
                    xanims=[m['xanim'] for m in made.values()], weapons=edits['weapons'],
                    attachmentunique=edits['attachmentunique'], report=report,
                    built=time.strftime('%Y-%m-%d %H:%M'))
    rigs = {prefix + x['name']: x['gun'] for x in spec['anims'] if x.get('gun', gun) != gun}
    if rigs:   # anims retargeted onto another rig variant (e.g. type95_gl); previews use it
        manifest['guns'] = rigs
    json.dump(manifest, open(os.path.join(dst, 'anim.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for kind in ('weapons', 'attachmentunique'):
        for w, e in edits[kind].items():
            print('%s %s: %s' % (kind, w, ', '.join('%s=%s' % kv for kv in sorted(e.items()))))
    if not a.no_preview:
        import vmpreview
        vmpreview.pack_preview(manifest, dst)
    print('pack written to', dst)


def cmd_standalone(a):
    """one pack as its own mod (mods/<mod>/mod.ff + mod.json): the pack's xanims + its weapon /
    attachmentunique field edits on the stock assets. WeaponForge can still merge the same pack into
    mp_weaponforge (only one mod loads at a time)."""
    import shutil
    import animpack
    fc = _forge()
    paths = fc.Paths()
    man = animpack.load(a.pack)
    van = fc.Vanilla()
    bdir = os.path.join(HERE, 'build_standalone', a.mod)
    shutil.rmtree(bdir, ignore_errors=True)
    raw = os.path.join(bdir, 'raw')
    zone = ['// generated by AnimForge (stand-alone pack %s)' % a.pack, '>game,T6', '']
    for sub in os.listdir(fc.VANILLA_DIR):   # sub-assets the weapons read (accuracy graphs etc.)
        s = os.path.join(fc.VANILLA_DIR, sub)
        if os.path.isdir(s) and sub not in ('weapons', 'attachment', 'attachmentunique', 'zone_source'):
            shutil.copytree(s, os.path.join(raw, sub))
    animpack.copy_raw([man], raw)
    zone.extend(animpack.zone_lines([man]))
    for kind, table, sub in (('weapon', van.weapons, 'weapons'), ('attachmentunique', van.attachments_unique,
                                                                   'attachmentunique')):
        for name, e in sorted(man['weapons' if kind == 'weapon' else 'attachmentunique'].items()):
            af = fc.AssetFile(table[name].dump())
            for k, v in e.items():
                if not af.has(k):
                    raise KeyError('%s has no field %s' % (name, k))
                af.set(k, str(v))
            af.save(os.path.join(raw, sub, name))
            zone.append('%s,%s' % (kind, name))
    ff = link_zone(fc, paths, bdir, zone)
    # read back: xanims (decoded values by bone name) and every edited field
    rb = os.path.join(bdir, 'readback')
    fc.run([paths.unlinker, '--include-assets', 'xanim,weapon,attachmentunique', '-o', rb, ff])
    bad = 0
    for x in man['xanims']:
        mine = xanim.read(os.path.join(man['dir'], 'raw', 'xanim', x))
        p = os.path.join(rb, 'xanim', x)
        if not os.path.isfile(p):
            print('MISSING', x); bad += 1; continue
        back = xanim.read(p)
        qe, te = xanim.max_diff(mine, back)
        if not (qe < 0.05 and te < 1e-4 and mine.notes == back.notes and mine.frames == back.frames):
            print('DIFFERENT', x, qe, te); bad += 1
    for kind, sub in (('weapons', 'weapons'), ('attachmentunique', 'attachmentunique')):
        for name, e in man[kind].items():
            af = fc.AssetFile.load(os.path.join(rb, sub, name))
            for k, v in e.items():
                g = af.get(k)
                try:
                    same = abs(float(g) - float(v)) < 1e-6
                except (TypeError, ValueError):
                    same = g == v
                if not same:
                    print('FIELD', name, k, v, g); bad += 1
    print('readback: %d xanims, %d weapons, %d attachment combos, %d problems' % (
        len(man['xanims']), len(man['weapons']), len(man['attachmentunique']), bad))
    if bad:
        raise RuntimeError('readback failed')
    print('mod.ff', os.path.getsize(ff), 'bytes')
    if a.install:
        mods = os.path.join(paths.game, 'storage', 't6', 'mods')
        mod_dir = os.path.join(mods, a.mod)
        os.makedirs(mod_dir, exist_ok=True)
        shutil.copyfile(ff, os.path.join(mod_dir, 'mod.ff'))
        with open(os.path.join(mod_dir, 'mod.json'), 'w', encoding='utf-8') as f:
            json.dump({'name': a.mod, 'author': 'AnimForge', 'description': man['description'],
                       'version': '1.0'}, f, ensure_ascii=False)
        animpack.register(a.mod, [man], mods)
        print('installed to', mod_dir)


def cmd_selftest(a):
    """re-encode every stock reference xanim (values must survive), decode every pack xanim"""
    import glob
    worst = (0.0, 0.0)
    files = glob.glob(os.path.join(STOCK, 'xanim', '*'))
    for p in files:
        x = xanim.read(p)
        q, t = xanim.max_diff(x, xanim.parse(xanim.encode(x)))
        worst = (max(worst[0], q), max(worst[1], t))
    print('stock xanims re-encoded: %d, worst %.3f deg / %.4f in' % (len(files), worst[0], worst[1]))
    ok = worst[0] < 1.0 and worst[1] < 0.005
    import animpack
    for m in animpack.list_packages():
        for x in m['xanims']:
            xanim.read(os.path.join(m['dir'], 'raw', 'xanim', x))
        print('pack %s: %d xanims decode, %d weapons, %d attachment combos' % (
            m['name'], len(m['xanims']), len(m['weapons']), len(m['attachmentunique'])))
    print('SELFTEST', 'OK' if ok else 'FAILED')
    if not ok:
        sys.exit(1)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('selftest')
    p = sub.add_parser('pack')
    p.add_argument('--spec', required=True)
    p.add_argument('--no-preview', action='store_true')
    st = sub.add_parser('standalone')
    st.add_argument('--pack', required=True)
    st.add_argument('--mod', required=True)
    st.add_argument('--install', action='store_true')
    t = sub.add_parser('testmod')
    t.add_argument('--spec', required=True)
    t.add_argument('--install', action='store_true')
    c = sub.add_parser('convert')
    c.add_argument('--mw', required=True)
    c.add_argument('--idle', required=True)
    c.add_argument('--action', required=True)
    c.add_argument('--out', required=True)
    c.add_argument('--name', required=True)
    c.add_argument('--gun', default='hk416')
    c.add_argument('--template', default='viewmodel_hk416_reload')
    a = ap.parse_args()
    if a.cmd == 'convert':
        cmd_convert(a)
    elif a.cmd == 'selftest':
        cmd_selftest(a)
    elif a.cmd == 'pack':
        cmd_pack(a)
    elif a.cmd == 'standalone':
        cmd_standalone(a)
    elif a.cmd == 'testmod':
        cmd_testmod(a)


if __name__ == '__main__':
    main()
