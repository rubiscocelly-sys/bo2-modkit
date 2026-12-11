"""BaiShaZouMing_mp: a NEW assault rifle (not a replacement of the M27)
  model     = Snowbreak 'Baisha Zouming' (White Veil Sonata), red-dot variant of ../BaishaM27 (mp_bszm_m27_rds)
  animations= MWII M16 pack of ../AnimForge (work/packs/m16_hk416, 18 anims) + the rds ADS in / out;
              everything else (idle, crawl, dive, grip-free sets, optic ADS) stays the stock hk416 anims
  stats     = hk416_mp (M27) copied field for field; attachments = M27's minus the grenade launcher

python -I build.py [--install]          (install refuses while the game runs)
Output: build/zone_out/mp_BaiShaZouMing/mod.ff + mod.iwd
"""
import json, os, re, shutil, subprocess, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
GAME = os.path.dirname(TOOLS)
OAT = os.path.join(TOOLS, 'OpenAssetTools')
VAN = os.path.join(TOOLS, 'WeaponForge', 'vanilla')
PACK = os.path.join(TOOLS, 'AnimForge', 'work', 'packs', 'm16_hk416')
BSZM = os.path.join(TOOLS, 'BaishaM27')

NAME = 'BaiShaZouMing'
MOD = 'mp_' + NAME
WEAPON = NAME + '_mp'
KEY = '130'                                  # free statstable row (vanilla empty; MW3 ports use <=122, P90 = 12). 12 clashed with mw3 P90 (changed 2026-12-03)
DISPLAY = 'Sonata in Veil'
DESC = 'Sonata in Veil. M27 statistics, M16 handling animations, built-in red dot sight.'

# the BaishaM27 builder, red-dot variant (it reads --variant from argv at import)
sys.argv = [sys.argv[0], '--variant', 'rds'] + sys.argv[1:]
sys.path.insert(0, BSZM)
import build as BM  # noqa: E402
assert BM.VARIANT == 'rds'

VIEW, WORLD = 't6_wpn_ar_%s_view' % NAME, 't6_wpn_ar_%s_world' % NAME
MAGV, MAGW = 't6_attach_mag_%s_view' % NAME, 't6_attach_mag_%s_world' % NAME
FMV, FMW = 't6_attach_fastmag_%s_view' % NAME, 't6_attach_fastmag_%s_world' % NAME
EXV, EXW = 't6_attach_extmag_%s_view' % NAME, 't6_attach_extmag_%s_world' % NAME
ICON = 'menu_mp_weapons_' + NAME
sys.path.insert(0, HERE)
from make_dual import DUAL_REST, RELOADS as DUAL_RELOADS  # noqa: E402
DUAL_BONE = 'tag_clip_full'
ANIM = 'viewmodel_%s_' % NAME

# every value that names a hk416 asset -> ours (exact-value / list-item match only)
VALUE_MAP = {
    'hk416_mp': WEAPON, 'sf_hk416_mp': 'sf_' + WEAPON, 'dualoptic_hk416_mp': 'dualoptic_' + WEAPON,
    't6_wpn_ar_hk416_view': VIEW, 't6_wpn_ar_hk416_world': WORLD,
    't6_attach_mag_hk416_view': MAGV, 't6_attach_mag_hk416_world': MAGW,
    't6_attach_fastmag_hk416_view': FMV, 't6_attach_fastmag_hk416_world': FMW,
    'bszm_extmag_view': EXV, 'bszm_extmag_world': EXW,
    'menu_mp_weapons_hk416': ICON, 'WEAPON_HK416': 'WEAPON_' + NAME.upper(),
    'viewmodel_hk416_ads_up': ANIM + 'ads_up', 'viewmodel_hk416_ads_down': ANIM + 'ads_down',
}
# ammoName / clipName / parentWeaponName / camo stay hk416 (as every MW3 port, tested)
KEEP = {'ammoName', 'clipName', 'parentWeaponName', 'camo'}


def log(*a):
    print(*a, flush=True)


def rd(p):
    s = open(p, encoding='latin-1').read().split('\\')
    return s[0], list(zip(s[1::2], s[2::2]))


def wr(p, head, kv):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='latin-1', newline='').write(head + '\\' + '\\'.join('%s\\%s' % x for x in kv))


def mapv(k, v):
    if k in KEEP or not v:
        return v
    if v.startswith('viewmodel_m16x_hk416_'):
        return ANIM + v[len('viewmodel_m16x_hk416_'):]
    if '\n' in v:
        items = [i for i in v.split('\n')]
        return '\n'.join(VALUE_MAP.get(i, i.replace('au_hk416_', 'au_%s_' % NAME)) for i in items)
    if v.startswith('au_hk416_'):
        return 'au_%s_' % NAME + v[len('au_hk416_'):]
    return VALUE_MAP.get(v, v)


def is_gl(au):
    return 'gl' in au[len('au_hk416_'):].split('+')


def main():
    install = '--install' in sys.argv
    build = os.path.join(HERE, 'build')
    if os.path.isdir(build):
        shutil.rmtree(build, ignore_errors=True)
    raw = os.path.join(build, 'raw')
    img_dir = os.path.join(raw, 'images')
    os.makedirs(img_dir)
    pack = json.load(open(os.path.join(PACK, 'anim.json'), encoding='utf-8'))

    # ---- images + materials (BaishaM27 rds pipeline; icons renamed to ours)
    snow = BM.snow_images(img_dir)
    tints = BM.tint_images(img_dir)
    rds_tints = BM.tint_images(img_dir, '~-gmtl_t6_attach_optic_reflex_col', BM.RDS_TINT)
    from PIL import Image
    mat_root = os.path.join(raw, 'materials')
    os.makedirs(mat_root)
    icon_mats = []
    for src, fmt in BM.ICONS:
        dst = src.replace('menu_mp_weapons_hk416', ICON)
        Image.open(os.path.join(BM.ICON_DIR, src + '.png')).convert('RGBA').save(
            os.path.join(img_dir, dst + '.dds'), 'DDS', pixel_format=fmt)
        if open(os.path.join(img_dir, dst + '.dds'), 'rb').read()[84:88] != fmt.encode():
            raise SystemExit('icon %s not written as %s' % (dst, fmt))
        m = json.load(open(os.path.join(BM.STOCK, 'icons', src + '.json'), encoding='utf-8'))
        for t in m['textures']:
            t['image'] = dst
        json.dump(m, open(os.path.join(mat_root, dst + '.json'), 'w', encoding='utf-8'), indent=4)
        icon_mats.append(dst)
    images = BM.to_iwi(img_dir)
    for n in [n for n in images if 'bszm_scope' in n]:
        os.remove(os.path.join(img_dir, n + '.iwi'))
        images.remove(n)
    md = os.path.join(mat_root, 'mc')
    matnames = BM.write_materials(md, snow, tints)
    BM.write_rds_materials(md, rds_tints, matnames)
    del matnames['bszm_scope']
    os.remove(os.path.join(md, 'mtl_bszm_scope.json'))
    stock_refs = {BM.DOT_MAT, 'mc/mtl_t6_attach_optic_reflex_reticle', 'mc/mtl_t6_attach_optic_reflex_lens'}

    # ---- models (geometry exactly as mp_bszm_m27_rds, new names)
    geom = {k: json.load(open(os.path.join(BM.WORK, 'geom_%s.json' % k), encoding='utf-8'))
            for k in ('view', 'world', 'mag')}
    for kind, model, ofs in (('view', 't6_attach_optic_reflex_view', BM.RDS_OFS),
                             ('world', 't6_attach_optic_reflex_world',
                              tuple(a + b for a, b in zip(BM.RDS_OFS, BM.WORLD_OFS)))):
        for k in ('bszm_scope', 'dot'):
            geom[kind].pop(k, None)
        for k, v in BM.stock_tris(model, ofs, BM.rds_mat, 'tag_sights').items():
            geom[kind].setdefault(k, []).extend(v)
    # dual magazine (stock SWAT-556): a second magazine mesh in the gun model on its own bone tag_clip_full,
    # rest DUAL_REST (behind the camera); the dual reloads (make_dual.py) bring it in as the new mag
    for tri in geom['mag']['bszm_mag']:
        geom['view'].setdefault('bszm_mag', []).append(
            [[round(v[0] + DUAL_REST[0], 5), round(v[1] + DUAL_REST[1], 5), round(v[2] + DUAL_REST[2], 5)] +
             list(v[3:8]) + [DUAL_BONE] for v in tri])
    pst = os.path.join(build, '_stock')
    for sub, fn in (('model_export', 't6_wpn_ar_hk416_view_lod0.gltf'), ('xmodel', 't6_wpn_ar_hk416_view.json')):
        os.makedirs(os.path.join(pst, sub), exist_ok=True)
        shutil.copyfile(os.path.join(BM.STOCK, sub, fn), os.path.join(pst, sub, fn))
    gp = os.path.join(pst, 'model_export', 't6_wpn_ar_hk416_view_lod0.gltf')
    g = json.load(open(gp, encoding='utf-8'))
    jg = [i for i, n in enumerate(g['nodes']) if n.get('name') == 'j_gun'][0]
    g['nodes'].append({'name': DUAL_BONE, 'translation': list(DUAL_REST), 'rotation': [0.0, 0.0, 0.0, 1.0]})
    g['nodes'][jg]['children'].append(len(g['nodes']) - 1)
    g['skins'][0]['joints'].append(len(g['nodes']) - 1)
    json.dump(g, open(gp, 'w', encoding='utf-8'))
    stock_dir, BM.STOCK = BM.STOCK, pst
    BM.build_gltf('t6_wpn_ar_hk416_view', VIEW, geom['view'], matnames, raw, BM.FLASH['view'])
    BM.write_xmodel('t6_wpn_ar_hk416_view', VIEW, raw, [(None, VIEW + '_lod0')])
    BM.STOCK = stock_dir
    BM.build_gltf('t6_wpn_ar_hk416_world', WORLD, geom['world'], matnames, raw, BM.FLASH['world'])
    BM.write_xmodel('t6_wpn_ar_hk416_world', WORLD, raw, [(2500.0, WORLD + '_lod0')])
    BM.build_gltf('t6_attach_mag_hk416_view', MAGV, geom['mag'], matnames, raw)
    BM.write_xmodel('t6_attach_mag_hk416_view', MAGV, raw, [(None, MAGV + '_lod0')])
    BM.build_gltf('t6_attach_mag_hk416_world', MAGW, geom['mag'], matnames, raw, skinned=False)
    BM.write_xmodel('t6_attach_mag_hk416_world', MAGW, raw, [(2000.0, MAGW + '_lod0')])
    models = [VIEW, WORLD, MAGV, MAGW]
    for stock_name, out_name in (('t6_attach_fastmag_hk416_view', FMV), ('t6_attach_fastmag_hk416_world', FMW),
                                 ('t6_attach_mag_hk416_view', EXV), ('t6_attach_mag_hk416_world', EXW)):
        BM.recolour_stock(stock_name, out_name, raw)
        models.append(out_name)

    # ---- xanims: M16 pack (18) + rds ADS in / out (2), renamed
    xd = os.path.join(raw, 'xanim')
    os.makedirs(xd)
    xanims = []
    dual_dir = os.path.join(HERE, 'work', 'xanim_dual')
    for n in pack['xanims']:
        short = n[len('viewmodel_m16x_hk416_'):]
        dst = ANIM + short
        src = os.path.join(dual_dir, dst) if short in DUAL_RELOADS else os.path.join(PACK, 'raw', 'xanim', n)
        if not os.path.isfile(src):
            raise SystemExit('missing %s: run make_dual.py first' % src)
        shutil.copyfile(src, os.path.join(xd, dst))
        xanims.append((src, dst))
    # Extended Mag shows a longer magazine on tag_clip: keep the single-mag tactical reload there
    src = os.path.join(PACK, 'raw', 'xanim', 'viewmodel_m16x_hk416_reload')
    shutil.copyfile(src, os.path.join(xd, ANIM + 'reload_single'))
    xanims.append((src, ANIM + 'reload_single'))
    for n in ('ads_up', 'ads_down'):
        src = os.path.join(BM.WORK, 'xanim_rds', 'viewmodel_hk416_' + n)
        shutil.copyfile(src, os.path.join(xd, ANIM + n))
        xanims.append((src, ANIM + n))

    # ---- weapons: hk416_mp / sf_ / dualoptic_ + the pack's anim / time fields, renamed
    wfields = {}
    for stock in ('hk416_mp', 'sf_hk416_mp', 'dualoptic_hk416_mp'):
        head, kv = rd(os.path.join(VAN, 'weapons', stock))
        over = pack['weapons'].get(stock, {})
        miss = [k for k in over if k not in dict(kv)]
        if miss:
            raise SystemExit('pack fields not in %s: %s' % (stock, miss))
        out = []
        for k, v in kv:
            v = over.get(k, v)
            if k == 'attachments':
                v = '\n'.join(a for a in v.split('\n') if a != 'gl')
            elif k == 'attachmentUniques':
                v = '\n'.join(a for a in v.split('\n') if not (a.startswith('au_hk416_') and is_gl(a)))
            out.append((k, mapv(k, v)))
        name = VALUE_MAP[stock]
        wr(os.path.join(raw, 'weapons', name), head, out)
        wfields[name] = dict(out)
        left = [(k, v) for k, v in out if 'hk416' in v and k not in KEEP and not v.startswith('viewmodel_hk416_')
                and not v.startswith('wpn_hk416') and not v.startswith('fly_hk416')]
        log('weapon %s: %d fields; still hk416: %s' % (name, len(out), left))

    # ---- accuracy graphs (Linker needs the files when the weapon is ours)
    for fld, sub in (('aiVsAiAccuracyGraph', 'aivsai'), ('aiVsPlayerAccuracyGraph', 'aivsplayer')):
        an = wfields[WEAPON].get(fld)
        if an:
            os.makedirs(os.path.join(raw, 'accuracy', sub), exist_ok=True)
            shutil.copyfile(os.path.join(TOOLS, 'dumps', 'common_mp', 'accuracy', sub, an),
                            os.path.join(raw, 'accuracy', sub, an))

    # ---- attachment uniques: every au_hk416_* but the grenade launcher ones
    # base = vanilla; BaishaM27 edits (grip -> no grip, extclip model, silencer forward); pack anim overrides; rename
    bm_raw = os.path.join(build, '_bm_au')
    bm_edit = BM.au_edits(bm_raw)
    aus = {}
    for f in sorted(os.listdir(os.path.join(VAN, 'attachmentunique'))):
        if not f.startswith('au_hk416_') or is_gl(f):
            continue
        src = os.path.join(bm_raw, 'attachmentunique', f) if f in bm_edit else os.path.join(VAN, 'attachmentunique', f)
        head, kv = rd(src)
        over = pack['attachmentunique'].get(f, {})
        if f in ('au_hk416_grip', 'au_hk416_acog+grip', 'au_hk416_dualclip+grip', 'au_hk416_holo+grip',
                 'au_hk416_rangefinder+grip', 'au_hk416_grip+sf'):
            # these became copies of the no-grip set: take that set's pack overrides
            base = {'au_hk416_grip': 'au_hk416_none', 'au_hk416_grip+sf': 'au_hk416_sf'}.get(
                f, f.replace('+grip', ''))
            over = pack['attachmentunique'].get(base, {})
        keys = dict(kv)
        miss = [k for k in over if k not in keys]
        if miss:
            raise SystemExit('pack au fields not in %s: %s' % (f, miss))
        out = [(k, mapv(k, over.get(k, v))) for k, v in kv]
        if f == 'au_hk416_extclip':
            ext = {'reloadAnim': ANIM + 'reload_single', 'hideTags': DUAL_BONE}
            out = [(k, ext.get(k, v)) for k, v in out]
        name = 'au_%s_' % NAME + f[len('au_hk416_'):]
        wr(os.path.join(raw, 'attachmentunique', name), head, out)
        aus[name] = dict(out)
    shutil.rmtree(bm_raw)
    left = sorted({v for d in aus.values() for v in d.values() if 'hk416' in v and 'viewmodel_hk416_' not in v
                   and not v.startswith(('wpn_hk416', 'fly_hk416'))})
    log('%d attachment uniques; other hk416 values left: %s' % (len(aus), left))
    want = set(wfields[WEAPON]['attachmentUniques'].split('\n')) - {''}
    if want != set(aus):
        raise SystemExit('attachmentUniques %s vs files %s' % (sorted(want ^ set(aus)), ''))

    # ---- statstable (vanilla + our row) + localize
    rows = open(os.path.join(VAN, 'mp', 'statstable.csv'), encoding='latin-1', newline='').read().split('\n')
    hk = [r for r in rows if r.split(',')[0] == '31'][0].split(',')
    atts = ' '.join(a for a in hk[8].split() if a != 'gl')
    for i, r in enumerate(rows):
        c = r.split(',')
        if c[0] == KEY:
            if any(c[1:]):
                raise SystemExit('statstable row %s is not empty: %s' % (KEY, r))
            new = list(hk)
            new[0], new[3], new[4], new[6], new[7], new[8] = KEY, 'WEAPON_' + NAME.upper(), NAME, ICON, \
                'WEAPON_%s_DESC' % NAME.upper(), atts
            new[9], new[10], new[11] = '11', '3', ''   # unlock rank / sort / default-class attachments as the MW3 ports
            rows[i] = ','.join(new)
            log('statstable row:', rows[i])
            break
    else:
        raise SystemExit('statstable row %s missing' % KEY)
    os.makedirs(os.path.join(raw, 'mp'))
    open(os.path.join(raw, 'mp', 'statstable.csv'), 'w', encoding='latin-1', newline='').write('\n'.join(rows))
    ld = os.path.join(raw, 'english', 'localizedstrings')
    os.makedirs(ld)
    open(os.path.join(ld, 'mod.str'), 'w', encoding='latin-1', newline='\n').write(
        'VERSION             "1"\nCONFIG              "C:/projects/cod/t6/bin/StringEd.cfg"\nFILENOTES           ""\n\n'  # BO2 .str header # path-ok
        'REFERENCE           WEAPON_%s_DESC\nLANG_ENGLISH        "%s"\n\n'
        'REFERENCE           WEAPON_%s\nLANG_ENGLISH        "%s"\n\nENDMARKER\n'
        % (NAME.upper(), DESC, NAME.upper(), DISPLAY))

    # ---- zone + link (thin: anything not ours becomes a reference)
    own_mats = sorted(set(v for v in matnames.values() if v not in stock_refs)) + icon_mats
    weapons = sorted(wfields)
    lines = ['image,%s' % n for n in images] + ['material,%s' % n for n in own_mats] + \
            ['xmodel,%s' % n for n in models] + ['xanim,%s' % n for _, n in xanims] + \
            ['attachmentunique,%s' % n for n in sorted(aus)] + ['weapon,%s' % n for n in weapons] + \
            ['stringtable,mp/statstable.csv', 'localize,mod']
    ours = set(images) | set(own_mats) | set(models) | {n for _, n in xanims} | set(aus) | set(weapons) | \
        {'mp/statstable.csv'}
    refs = []
    for _ in range(8):
        ff, out = link(build, refs + lines)
        r = subprocess.run([os.path.join(OAT, 'Unlinker.exe'), '--list', ff], capture_output=True, text=True,
                           errors='replace')
        listed = [x.strip() for x in r.stdout.splitlines() if re.match(r'^[a-z_0-9]+, ', x.strip())]
        packed = [tuple(x.split(', ', 1)) for x in listed if not x.split(', ', 1)[1].startswith(',')]
        foreign = ['%s,,%s' % (t, n) for t, n in packed if n not in ours and t != 'localize']
        if not foreign:
            break
        log('stock assets -> references:', ', '.join(foreign))
        refs += foreign
    else:
        raise SystemExit('stock assets still packed')
    iwd = os.path.join(build, 'zone_out', MOD, 'mod.iwd')
    names = {os.path.splitext(os.path.basename(n))[0].lower() for n in zipfile.ZipFile(iwd).namelist()}
    miss = [n for t, n in packed if t == 'image' and n.lower() not in names]
    if miss:
        raise SystemExit('images without pixels in mod.iwd: %s' % miss)
    log('mod.ff %d B, mod.iwd %d B, own %d, references %d' % (os.path.getsize(ff), os.path.getsize(iwd),
                                                             len(packed), len(listed) - len(packed)))
    bad = sorted(set(ours) - {n for _, n in packed})
    if bad:
        raise SystemExit('own assets missing from mod.ff: %s' % bad)

    # ---- read back
    rb = os.path.join(build, 'readback')
    subprocess.run([os.path.join(OAT, 'Unlinker.exe'), '--include-assets',
                    'weapon,attachmentunique,xmodel,xanim', '--model-format', 'GLB', '-o', rb, ff],
                   capture_output=True, text=True, errors='replace')
    nbad = 0
    for n, want in list(wfields.items()):
        got = dict(rd(os.path.join(rb, 'weapons', n))[1])
        d = [k for k in want if str(got.get(k)) != want[k] and not _num_eq(got.get(k), want[k])]
        log('readback weapon %-28s %d fields, mismatched %s' % (n, len(got), d[:8]))
        nbad += len(d)
    for n, want in aus.items():
        got = dict(rd(os.path.join(rb, 'attachmentunique', n))[1])
        d = [k for k in want if str(got.get(k)) != want[k] and not _num_eq(got.get(k), want[k])]
        if d:
            log('readback %s mismatched %s' % (n, [(k, want[k], got.get(k)) for k in d[:5]]))
            nbad += len(d)
    for n in models:
        p = os.path.join(rb, 'model_export', n + '_lod0.glb')
        g = BM.glb_json(p) if os.path.isfile(p) else None
        if not g:
            log('readback model %s MISSING' % n)
            nbad += 1
            continue
        nv = sum(g['accessors'][pr['attributes']['POSITION']]['count'] for m in g['meshes'] for pr in m['primitives'])
        fl = [[round(c, 3) for c in x.get('translation', [])] for x in g['nodes'] if x.get('name') == 'tag_flash']
        log('readback model %-36s %6d verts, tag_flash %s, materials %s' % (n, nv, fl, [m.get('name') for m in g['materials']]))
    sys.path.insert(0, os.path.join(TOOLS, 'AnimForge'))
    import xanim as XA
    for src, n in xanims:
        a, b = XA.read(src), XA.read(os.path.join(rb, 'xanim', n))
        d = max((abs(p[k] - q[k]) for bone in a.trans if a.trans[bone]
                 for p, q in zip(a.trans[bone], b.trans.get(bone) or []) for k in range(3)), default=0)
        miss = [bn for bn in a.trans if a.trans[bn] and not b.trans.get(bn)]
        d = d if not miss else 99
        ok = b.frames == a.frames and d < 0.01
        nbad += not ok
        log('readback xanim %-40s frames %d, max trans diff %.4f %s' % (n, b.frames, d, '' if ok else 'BAD'))
    if nbad:
        raise SystemExit('readback check failed (%d)' % nbad)
    log('readback OK')

    if install:
        sys.path.insert(0, os.path.join(TOOLS, 'CharForge'))
        import charpack
        if charpack.game_running():
            raise SystemExit('game is running: close Plutonium first')
        dst = os.path.join(GAME, 'storage', 't6', 'mods', MOD)
        os.makedirs(dst, exist_ok=True)
        shutil.copyfile(ff, os.path.join(dst, 'mod.ff'))
        shutil.copyfile(iwd, os.path.join(dst, 'mod.iwd'))
        json.dump({'name': MOD, 'author': 'BaiShaZouMing', 'version': '1.0',
                   'description': 'New AR BaiShaZouMing_mp: Snowbreak White Veil Sonata model (red dot), MWII M16 '
                                  'animations, M27 stats (personal use only)'},
                  open(os.path.join(dst, 'mod.json'), 'w', encoding='utf-8'))
        log('installed ->', dst)


def link(build, zone_lines):
    zs = os.path.join(build, 'zone_source')
    os.makedirs(zs, exist_ok=True)
    refs = []
    for _ in range(60):
        open(os.path.join(zs, MOD + '.zone'), 'w', encoding='utf-8').write('\n'.join(
            ['>game,T6', '>name,mod', '>iwd,mod', ''] + refs + zone_lines) + '\n')
        r = subprocess.run([os.path.join(OAT, 'Linker.exe'), '--base-folder', build,
                            '--load', os.path.join(GAME, 'zone', 'all', 'patch_mp.ff'),
                            '--load', os.path.join(GAME, 'zone', 'all', 'common_mp.ff'), MOD],
                           capture_output=True, text=True, errors='replace')
        out = r.stdout + r.stderr
        ff = os.path.join(build, 'zone_out', MOD, 'mod.ff')
        if r.returncode == 0 and os.path.isfile(ff):
            return ff, out
        new = []
        for m in re.finditer(r'Missing asset "([^"]+)" of type "([^"]+)"', out):
            l = '%s,,%s' % (m.group(2), m.group(1))
            if l not in refs and l not in new:
                new.append(l)
        if not new:
            raise SystemExit('Linker failed:\n' + '\n'.join(l for l in out.splitlines()
                                                             if not l.startswith(('Loaded ', 'Unloaded ')))[-4000:])
        refs += new
        log('references +%d' % len(new))
    raise SystemExit('too many linker retries')


def _num_eq(a, b):
    try:
        return abs(float(a) - float(b)) < 1e-3
    except (TypeError, ValueError):
        return False


if __name__ == '__main__':
    main()
