# Acceptance checker for MapPort research tasks. Written by Claude; workers must not edit.
# usage: python -I check.py <A|B|C|D>
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', '..')))
import paths
RES = os.path.normpath(os.path.join(HERE, '..', 'research'))
errs = []


def report(name, min_chars, headings):
    p = os.path.join(RES, name)
    if not os.path.isfile(p):
        errs.append('missing research/' + name)
        return ''
    t = open(p, encoding='utf-8').read()
    if len(t) < min_chars:
        errs.append('%s too short (%d < %d chars)' % (name, len(t), min_chars))
    for h in headings:
        if h not in t:
            errs.append('%s lacks heading/text: %r' % (name, h))
    return t


def jsonfile(name, keys):
    p = os.path.join(RES, name)
    if not os.path.isfile(p):
        errs.append('missing research/' + name)
        return None
    try:
        d = json.load(open(p, encoding='utf-8'))
    except Exception as e:
        errs.append('%s is not valid json: %s' % (name, e))
        return None
    for k in keys:
        if k not in d:
            errs.append('%s lacks key %r' % (name, k))
    return d


stage = sys.argv[1] if len(sys.argv) > 1 else ''
COMMON = ['## Sources', '## Unconfirmed']
if stage == 'A':
    report('A_t6_mp_map_anatomy.md', 6000,
           ['## Asset inventory', '## mapents', '## Scripts', '## Support assets', '## Nacht comparison'] + COMMON)
    d = jsonfile('A_t6_inventory.json', ['mp_nuketown_2020', 'zm_transit_nacht'])
    if d:
        for k in ('mp_nuketown_2020', 'zm_transit_nacht'):
            v = d.get(k)
            if not isinstance(v, dict) or not v.get('asset_counts'):
                errs.append('A_t6_inventory.json[%s] lacks asset_counts' % k)
elif stage == 'B':
    report('B_iw5_map_anatomy.md', 6000,
           ['## Asset inventory', '## Dump formats', '## Struct differences', '## Map candidates'] + COMMON)
    d = jsonfile('B_iw5_inventory.json', ['maps'])
    if d and (not isinstance(d.get('maps'), dict) or len(d['maps']) < 10):
        errs.append('B_iw5_inventory.json maps must cover >= 10 MW3 MP maps')
elif stage == 'C':
    report('C_toolchain_survey.md', 6000,
           ['## OAT BSP', '## Geometry export', '## Plutonium map loading', '## Bots and pathnodes',
            '## Precedents', '## Candidate pipelines'] + COMMON)
elif stage == 'E':
    report('E_bot_navigation.md', 6000,
           ['## Bot Warfare IW5', '## Waypoint format', '## T6 bot navigation', '## Conversion options',
            '## IW4 maps in IW5'] + COMMON)
    d = jsonfile('E_dome_waypoints.json', ['map', 'count', 'waypoints'])
    if d and (not isinstance(d.get('waypoints'), list) or len(d['waypoints']) != d.get('count') or d.get('count', 0) < 50):
        errs.append('E_dome_waypoints.json: waypoints list must match count (>= 50)')
elif stage == 'D':
    report('D_pipeline_proposal.md', 5000,
           ['## Recommended pipeline', '## Milestone 1', '## Risks', '## Tools to fetch'] + COMMON)
elif stage == 'F':
    report('F_plutonium_r5369_vs_r4047.md', 8000,
           ['## Files', '## Changelog', '## Binary diff', '## Mod and script loading', '## Map loading',
            '## PoolExpand compatibility', '## Migration'] + COMMON)
    d = jsonfile('F_plutonium_diff.json', ['r4047', 'r5369'])
    if d:
        for k in ('r4047', 'r5369'):
            v = d.get(k)
            if not isinstance(v, dict) or not isinstance(v.get('files'), dict) or not v['files']:
                errs.append('F_plutonium_diff.json[%s] lacks non-empty files dict' % k)
            else:
                for fn, info in v['files'].items():
                    if not isinstance(info, dict) or len(str(info.get('sha256', ''))) != 64:
                        errs.append('F_plutonium_diff.json[%s].files[%s] lacks sha256' % (k, fn))
                        break
elif stage == 'G':
    report('G_weapon_limits_r5369.md', 7000,
           ['## Strings and xrefs', '## Weapon index limit', '## Clip and ammo tables', '## Asset pool sizes',
            '## Runtime measurement', '## Impact on our mods'] + COMMON)
    d = jsonfile('G_weapon_limits.json', ['weapon_index_limit', 'clip_table', 'ammo_table',
                                          'sharedammocap_table', 'weapon_asset_pool', 'runtime_commands'])
    if d:
        for k in ('weapon_index_limit', 'clip_table', 'ammo_table', 'sharedammocap_table', 'weapon_asset_pool'):
            v = d.get(k)
            if not isinstance(v, dict) or 'r5369' not in v or 'evidence' not in v or 'confidence' not in v:
                errs.append('G_weapon_limits.json[%s] needs r5369, evidence, confidence' % k)
        if not isinstance(d.get('runtime_commands'), list) or not d['runtime_commands']:
            errs.append('G_weapon_limits.json runtime_commands must be a non-empty list')
elif stage == 'S':
    # Shipment ZoneTool -> standard IW5 conversion. Runs the worker's converter fresh, then
    # requires OAT 0.34.1 to list the result fully and GrayWolf to export the map from it.
    import subprocess, tempfile, glob, shutil
    W = os.path.normpath(os.path.join(HERE, '..', 'work', 'shipment'))
    conv = os.path.join(W, 'tools', 'convert_zone.py')
    src = os.path.join(W, 'src', 'mp_shipment.zone')
    out = os.path.join(W, 'out', 'mp_shipment.ff')
    report('S_zonetool_iw5_format.md', 2500, ['## Header', '## Difference', '## Converter', '## Result'])
    if not os.path.isfile(conv):
        errs.append('missing work/shipment/tools/convert_zone.py')
    else:
        os.makedirs(os.path.dirname(out), exist_ok=True)
        if os.path.exists(out):
            os.remove(out)
        r = subprocess.run([sys.executable, '-I', conv, src, out], capture_output=True, text=True, timeout=900)
        if r.returncode != 0 or not os.path.isfile(out):
            errs.append('convert_zone.py failed rc=%d: %s' % (r.returncode, (r.stdout + r.stderr)[-800:]))
        else:
            r = subprocess.run([os.path.join(paths.OAT_341, 'Unlinker.exe'), '--no-color', '--list', out],
                               capture_output=True, text=True, timeout=900)
            txt = r.stdout + r.stderr
            kinds = {}
            for ln in txt.splitlines():
                k = ln.split(',')[0].strip()
                kinds[k] = kinds.get(k, 0) + 1
            if r.returncode != 0 or 'ERROR' in txt:
                errs.append('OAT Unlinker --list failed: ' + txt[-600:])
            for k in ('clipmap', 'gfxworld', 'mapents', 'comworld'):
                if kinds.get(k) != 1:
                    errs.append('OAT list: expected 1 %s, got %r' % (k, kinds.get(k)))
            for k, n in (('image', 500), ('material', 200), ('xmodel', 50)):
                if kinds.get(k, 0) < n:
                    errs.append('OAT list: only %d %s (expect >= %d)' % (kinds.get(k, 0), k, n))
            gw_out = tempfile.mkdtemp(prefix='gw_ship_chk_')
            try:
                subprocess.run([os.path.join(paths.GRAYWOLF, 'GrayWolf.exe'), 'disk-export', out,
                                '--game', 'mw3', '--install', os.path.normpath(paths.MW3_GAME),
                                '--out', gw_out, '--type', 'map'], capture_output=True, timeout=1800)
                files = [f for f in glob.glob(os.path.join(gw_out, '**', '*'), recursive=True) if os.path.isfile(f)]
                if not files:
                    errs.append('GrayWolf map export wrote no files (see GrayWolfLog.txt)')
                else:
                    print('GrayWolf wrote %d files' % len(files))
            finally:
                shutil.rmtree(gw_out, ignore_errors=True)
elif stage == 'T':
    # Shipment textures + T6 materials. Reruns build_textures.py, then validates its outputs.
    import subprocess
    W = os.path.normpath(os.path.join(HERE, '..', 'work', 'shipment'))
    tool = os.path.join(W, 'tools', 'build_textures.py')
    RAW = os.path.join(W, 'build', 'zone_raw', 'mp_shipment')
    if not os.path.isfile(tool):
        errs.append('missing work/shipment/tools/build_textures.py')
    else:
        r = subprocess.run([sys.executable, '-I', tool], capture_output=True, text=True, timeout=3600)
        if r.returncode != 0:
            errs.append('build_textures.py rc=%d: %s' % (r.returncode, (r.stdout + r.stderr)[-800:]))
        mm_p = os.path.join(W, 'build', 'material_map.json')
        if not os.path.isfile(mm_p):
            errs.append('missing build/material_map.json')
        else:
            mm = json.load(open(mm_p, encoding='utf-8'))
            src = json.load(open(os.path.join(W, 'gw', 'mw3', 'maps', 'mp_shipment.materials.json'), encoding='utf-8'))
            src_names = set(m['name'] for m in src['materials'])
            if set(mm) != src_names:
                errs.append('material_map keys != GrayWolf material names (missing %d, extra %d)'
                            % (len(src_names - set(mm)), len(set(mm) - src_names)))
            allowed_ts = {}
            for t in ('opaque', 'alphatest', 'decal_blend', 'decal_multiply', 'decal_add'):
                allowed_ts[t] = json.load(open(os.path.join(W, 'templates', t + '.json')))['techniqueSet']
            kept = 0
            for gw_name, e in mm.items():
                if not isinstance(e, dict) or 'class' not in e or 'glb_type' not in e:
                    errs.append('material_map[%s] needs class, glb_type' % gw_name); continue
                if e['class'] == 'skip':
                    if not e.get('reason'):
                        errs.append('material_map[%s] skip needs reason' % gw_name)
                    continue
                kept += 1
                if e['class'] not in allowed_ts:
                    errs.append('material_map[%s] bad class %r' % (gw_name, e['class'])); continue
                if e['glb_type'] not in ('lit_opaque', 'lit_transparent', 'emissive_opaque', 'emissive_transparent'):
                    errs.append('material_map[%s] bad glb_type %r' % (gw_name, e['glb_type']))
                t6 = e.get('t6', '')
                if not t6.startswith('shp/'):
                    errs.append('material_map[%s] t6 name must start with shp/' % gw_name); continue
                mp = os.path.join(RAW, 'materials', *t6.split('/')) + '.json'
                if not os.path.isfile(mp):
                    errs.append('missing material json ' + t6); continue
                d = json.load(open(mp, encoding='utf-8'))
                if d.get('techniqueSet') != allowed_ts[e['class']]:
                    errs.append('%s techniqueSet %r != template %r' % (t6, d.get('techniqueSet'), allowed_ts[e['class']]))
                if not any(t.get('name') == 'colorMap' for t in d.get('textures', [])):
                    errs.append(t6 + ' has no colorMap')
                for t in d.get('textures', []):
                    img = t.get('image', '')
                    if img.startswith('$'):
                        continue
                    if not img.startswith('shp_'):
                        errs.append('%s image %r must start with shp_' % (t6, img)); continue
                    ip = os.path.join(RAW, 'images', img + '.iwi')
                    if not os.path.isfile(ip):
                        errs.append('%s image file missing: images/%s.iwi' % (t6, img)); continue
                    h = open(ip, 'rb').read(4)
                    if h[:3] != b'IWi' or h[3] != 27:
                        errs.append('images/%s.iwi is not a T6 iwi (header %r)' % (img, h))
            if kept < 170:
                errs.append('only %d materials kept (expect >= 170)' % kept)
            print('materials kept', kept, 'of', len(mm))
else:
    errs.append('unknown stage %r' % stage)

if errs:
    print('FAIL')
    for e in errs:
        print(' -', e)
    sys.exit(1)
print('PASS stage', stage)
