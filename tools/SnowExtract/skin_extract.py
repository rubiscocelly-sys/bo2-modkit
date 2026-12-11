#!/usr/bin/env python3
"""Extract every Snowbreak character SKIN (outfit) body+face and convert it to PMX.

    python -I -B skin_extract.py                # scan + fetch + build everything still missing
    python -I -B skin_extract.py --scan         # (re)build the model/name tables only
    python -I -B skin_extract.py --fetch        # export the paks into _cache (resumable)
    python -I -B skin_extract.py --build [KEY ...] [--force]
    python -I -B skin_extract.py --check        # acceptance numbers

Only the game paks are read, and only through _modtools\\SnowExtract\\se.py (the wrapper supplies
the AES key; this script never touches the key or SnowExtract.dll directly).

Scope: every girlNNN[a-z]?_MM directory (optionally _lv2) that has <dir>_body01_skm (uncensored
name, no _a).  Dorm/default dirs (girlNNN_01*) are skipped, as are the base card dirs already
converted by card_extract.py.  Skin lv2 meshes are included both as separate *_lv2 directories and
as embedded <dir>_LV2_body01_skm variants.

Output layout per model (same as 素材\\Snowbreak_cards):
  <dir>_<english>/orig/            exported glb/png/material json (uncensor already overlaid)
  <dir>_<english>/orig_censored/   originals replaced by the uncensor mod
  <dir>_<english>/skel/            body mesh json + skeleton json
  <dir>_<english>/pmx/             <key>.pmx, sheet.png, convert_log.txt
plus names.csv, summary.csv, README.txt.

names.csv maps every card id / skin id to a model directory using the tables in _tables:
  Settings/language/card.txt          girlDDD, girlDDD_title, girlDDD_suits (card names)
  Settings/language/cardskin.txt      skinDDDLL (skin names; LL = 01 default, 02.. suit slot)
  Settings/item/templates/card_skin.txt   Detail/Particular/Level (card + skin ordering)
The directory convention is girl<2-digit character><card letter>_<2-digit suit slot>; the suit
slot equals the cardskin LL for every card, so the mapping is computed, not guessed.  Skin ids
without a model directory and model directories whose numeric slot has no cardskin entry are
written as 未对应 instead of inventing a name.
"""
import csv
import datetime
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import time

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, 'reconfigure'):
        _stream.reconfigure(encoding='utf-8', errors='replace')

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths

ROOT = paths.GAME
SE = os.path.join(paths.TOOLS, 'SnowExtract')
CF = os.path.join(paths.TOOLS, 'CharForge')
OUT = os.path.join(paths.MATERIAL, 'Snowbreak_skins')
CACHE = os.path.join(OUT, '_cache')
TABLES = os.path.join(OUT, '_tables')
COMMON_ORIG = os.path.join(CACHE, 'orig')
COMMON_SKEL = os.path.join(CACHE, 'skel')
MOD_OUT = os.path.join(CACHE, 'mod')
MOD_JSON = os.path.join(CACHE, 'mod_json')
ASSET_LIST = os.path.join(CACHE, 'asset_list.txt')
PREVIEW_DIR = os.path.join(CACHE, 'headpreview')
G = 'Game/Content/Characters/Girl/'
PY = sys.executable
ASSET_SET = set()
MOD_FILES = []

sys.path.insert(0, CF)
import pmx as PMX

GIRLS = {
    '001': ('acacia', '安卡希雅'), '002': ('lyfe', '里芙'), '003': ('nita', '妮塔'),
    '004': ('fritia', '芙提雅'), '005': ('marian', '茉莉安'), '006': ('haru', '鸣濑晴'),
    '007': ('cherno', '琴诺'), '008': ('fenny', '芬妮'), '010': ('yao', '肴'),
    '011': ('enya', '恩雅'), '012': ('mauxir', '猫汐尔'), '013': ('siris', '瑟瑞斯'),
    '014': ('chenxing', '辰星'), '015': ('katya', '凯茜娅'), '016': ('yiqieer', '伊切尔'),
    '017': ('tess', '苔丝'), '018': ('weidiya', '薇蒂雅'), '020': ('bubu', '卜卜'),
    '021': ('nailide', '奈莉德'), '022': ('keluoruina', '克罗瑞娜'), '023': ('mia', '米娅'),
    '024': ('longyan', '胧嫣'),
}

# The 58 default combat outfits from the previous round (54 cards + 4 lv2 bodies).
BASE_DIRS = ('001 001a 001b 002 002a 002b 003 003a 004 004a 004b 004c '
             '005 005a 005b 005c 006 006a 006b 007 007a 008 008a 008b 008c '
             '010 010a 010b 011 011a 011b 012 012a 012b 013 013a 013b '
             '014 014a 014b 015 015a 015b 016 017 017a 018 018a 020 020a '
             '021 022 023 024').split()
DEFAULT_LV2 = [
    ('girl001b_lv2', 'girl001b', 'girl001b_lv2_body01_skm'),
    ('girl008b_lv2', 'girl008b', 'girl008b_LV2_body01_skm'),
    ('girl022_lv2', 'girl022', 'girl022_lv2_body01_skm'),
    ('girl023_lv2', 'girl023', 'girl023_LV2_body01_skm'),
]

HEAD = ['目录', '角色', '皮肤名', '材质数', '骨骼数', '左腕x', '反和谐覆盖数', '脸来源', '问题']


# ------------------------------------------------------------------ small utilities
def tool(path):
    return os.path.join(SE, path)


def run_se(args, label, warn_only=True):
    print('[se] %s ...' % label, flush=True)
    t = time.time()
    r = subprocess.run([PY, '-I', '-B', tool('se.py')] + args,
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    dt = time.time() - t
    tail = [ln for ln in (r.stdout or '').splitlines() if ln.strip()][-2:]
    print('[se] %s rc=%d %.0fs %s' % (label, r.returncode, dt, ' | '.join(tail)[:300]), flush=True)
    if r.returncode and not warn_only:
        print((r.stderr or '')[-1500:], flush=True)
    return r


def chunked(seq, n):
    seq = list(seq)
    for i in range(0, len(seq), n):
        yield seq[i:i + n]


def asset_glb(asset, root=COMMON_ORIG):
    return os.path.join(root, *((G + asset + '.glb').split('/')))


def flat_json(full_asset, root=COMMON_SKEL):
    return os.path.join(root, full_asset.replace('/', '_') + '.json')


def body_mesh_json(asset):
    return flat_json(G + asset)


def has_asset(asset, root=COMMON_ORIG):
    base = os.path.join(root, *(asset.split('/')))
    return bool(glob.glob(base + '.*')) or os.path.isdir(base)


def norm_ref(s):
    s = s.replace('\\', '/').lstrip('/')
    if s.startswith('Game/') and not s.startswith('Game/Content/'):
        s = 'Game/Content/' + s[len('Game/'):]
    return s.rsplit('.', 1)[0]


def collect_refs(o, acc):
    if isinstance(o, str):
        s = o.replace('\\', '/').lstrip('/')
        if s.startswith('Game/') or s.startswith('Engine/Content/'):
            acc.add(norm_ref(s))
    elif isinstance(o, dict):
        for v in o.values():
            collect_refs(v, acc)
    elif isinstance(o, list):
        for v in o:
            collect_refs(v, acc)


def refs_from_json(path):
    refs = set()
    try:
        with open(path, encoding='utf-8') as f:
            collect_refs(json.load(f), refs)
    except Exception:
        pass
    return refs


def is_aux(asset):
    b = os.path.basename(asset).lower()
    return any(x in b for x in ('_skeleton', '_physicsasset', '_physics', '_anim',
                                '_lodsettings', '_blendspace', '_sequenc'))


def skeleton_of(body_json):
    try:
        data = json.load(open(body_json, encoding='utf-8'))
        objs = data if isinstance(data, list) else [data]
        for o in objs:
            if not isinstance(o, dict):
                continue
            s = (o.get('Properties') or {}).get('Skeleton')
            if isinstance(s, dict) and s.get('ObjectPath'):
                return norm_ref(s['ObjectPath'])
    except Exception:
        pass
    txt = open(body_json, encoding='utf-8', errors='replace').read()
    m = re.search(r'"ObjectPath":\s*"([^"]*_Skeleton)\.\d+"', txt)
    return norm_ref(m.group(1)) if m else None


# ------------------------------------------------------------------ tables
def table_path(name):
    return os.path.join(TABLES, name)


def load_kv(name):
    """name -> (value, line number).  The tables are UTF-8 TSV with a `Key` header."""
    path = table_path(name)
    rows = {}
    if not os.path.isfile(path):
        return rows
    with open(path, encoding='utf-8-sig', errors='replace') as f:
        for ln, line in enumerate(f, 1):
            p = line.rstrip('\r\n').split('\t')
            if len(p) < 2 or p[0] in ('Key', '') or p[0].startswith('xxx_'):
                continue
            rows[p[0]] = (p[1], ln)
    return rows


def ensure_tables():
    os.makedirs(TABLES, exist_ok=True)
    need = ['Game_Content_Settings_language_cardskin.txt',
            'Game_Content_Settings_language_card.txt',
            'Game_Content_Settings_item_templates_card_skin.txt']
    if all(os.path.isfile(table_path(n)) for n in need):
        return
    rx = (r'^Game/Content/Settings/(language|all_language/ui)/(cardskin|card)\.txt$'
          r'|^Game/Content/Settings/item/templates/card_skin\.txt$'
          r'|^Game/Content/Settings/activity/gacha_try/try_girl\.txt$')
    run_se(['raw', rx, TABLES], 'raw name tables')


# ------------------------------------------------------------------ asset list / model scan
def load_asset_list(refresh=False):
    os.makedirs(CACHE, exist_ok=True)
    if refresh or not os.path.isfile(ASSET_LIST) or os.path.getsize(ASSET_LIST) == 0:
        print('[list] se.py list "." (mounts 635 paks, ~1 min) ...', flush=True)
        r = subprocess.run([PY, '-I', '-B', tool('se.py'), 'list', '.'],
                           capture_output=True, text=True, encoding='utf-8', errors='replace')
        if not r.stdout:
            raise SystemExit('se.py list failed: %s' % (r.stderr or '')[-2000:])
        with open(ASSET_LIST, 'w', encoding='utf-8', newline='\n') as f:
            f.write(r.stdout)
        print('[list] %d lines' % len(r.stdout.splitlines()), flush=True)
    dirs = {}
    with open(ASSET_LIST, encoding='utf-8', errors='replace') as f:
        for line in f:
            path = line.split('\t', 1)[0].strip()
            m = re.match(r'Game/Content/Characters/Girl/([^/]+)/([^/]+)\.uasset$', path, re.I)
            if m:
                dirs.setdefault(m.group(1), set()).add(m.group(2))
    return dirs


def load_asset_set():
    s = set()
    if os.path.isfile(ASSET_LIST):
        with open(ASSET_LIST, encoding='utf-8', errors='replace') as f:
            for line in f:
                p = line.split('\t', 1)[0].strip()
                if p.endswith('.uasset'):
                    s.add(p[:-len('.uasset')])
    return s


def card_id(num, idx):
    return '%02d%d' % (int(num), idx)


def suffix_of_index(idx):
    return '' if idx == 1 else chr(ord('a') + idx - 2)


def index_of_suffix(letter):
    return 1 if not letter else ord(letter.lower()) - ord('a') + 2


def ensure_previews(refresh=False):
    """Export the Head_Preview blueprints (one se.py call) and keep them in _cache/headpreview."""
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    n = len(glob.glob(os.path.join(PREVIEW_DIR, '*.json')))
    if not refresh and n >= 100:
        return
    rx = r'^Game/Content/Blueprints/Character/Hero/.*/Head/BP_.*_Head_Preview\.uasset$'
    run_se(['json', rx, PREVIEW_DIR], 'json Head_Preview blueprints')


def load_previews():
    """bp dir (lowercase) -> {'dir', 'face' (Game/Content/...), 'kind': face01/face02/body/none}."""
    bp = {}
    for p in glob.glob(os.path.join(PREVIEW_DIR, '*.json')):
        try:
            txt = open(p, encoding='utf-8', errors='replace').read()
        except Exception:
            continue
        m = re.search(r'Game/Content/Blueprints/Character/Hero/([^/]+)/Head/BP_.*?_Head_Preview', txt)
        if not m:
            continue
        bd = m.group(1)
        cands = re.findall(r'"SkeletalMesh"\s*:\s*\{.*?"ObjectPath"\s*:\s*"([^"]+)"', txt, re.S)
        faces = []
        for x in cands:
            x = norm_ref(x)
            if x.startswith(G):
                x = x[len(G):]
            if x and x not in faces:
                faces.append(x)
        f01 = [x for x in faces if re.search(r'_face01_(?:skm|skin)$', x, re.I)]
        f02 = [x for x in faces if re.search(r'_face02_(?:skm|skin)$', x, re.I)]
        body = [x for x in faces if '_body' in os.path.basename(x).lower()]
        if f01:
            bp[bd.lower()] = {'dir': bd, 'face': f01[0], 'kind': 'face01'}
        elif f02:
            bp[bd.lower()] = {'dir': bd, 'face': f02[0], 'kind': 'face02'}
        elif body:
            bp[bd.lower()] = {'dir': bd, 'face': body[0], 'kind': 'body'}
        else:
            bp[bd.lower()] = {'dir': bd, 'face': '', 'kind': 'none'}
    return bp


def preview_for(bp, model_dir):
    cands = [model_dir]
    low = model_dir.lower()
    if low.endswith('_lv2'):
        cands.append(model_dir[:-5])
    for c in cands:
        hit = bp.get(c.lower())
        if hit:
            return hit
    return None


def face_origin(face, model_dir):
    if not face:
        return '无'
    return '同目录' if face.split('/')[0].lower() == model_dir.lower() else '借脸'


def apply_face_preview(bp, model_dir, face):
    """Return (chosen face, origin, result, blueprint face, blueprint dir)."""
    hit = preview_for(bp, model_dir)
    if not hit:
        return face, face_origin(face, model_dir), '无蓝图', '', ''
    if hit['kind'] == 'face01':
        same = bool(face) and face.lower() == hit['face'].lower()
        return hit['face'], '预览蓝图', ('一致' if same else '已改'), hit['face'], hit['dir']
    if hit['kind'] == 'face02':
        return face, face_origin(face, model_dir), 'face02', hit['face'], hit['dir']
    if hit['kind'] == 'body':
        return face, face_origin(face, model_dir), '非脸', hit['face'], hit['dir']
    return face, face_origin(face, model_dir), '无蓝图', '', hit['dir']


def scan_models(refresh_list=False):
    ensure_tables()
    dirs = load_asset_list(refresh_list)
    cardskin = load_kv('Game_Content_Settings_language_cardskin.txt')
    card = load_kv('Game_Content_Settings_language_card.txt')

    # face assets per character directory (girl018 uses _face01_skin, not _face01_skm)
    face_assets = {}
    for d in dirs:
        for suf in ('_face01_skm', '_face01_skin'):
            own = d + suf
            if any(f.lower() == own.lower() for f in dirs[d]):
                face_assets[d] = d + '/' + own
                break
    bp = load_previews()

    def faces_for(d, num):
        m = re.match(r'girl\d{3}([a-z]?)', d)
        letter = m.group(1) if m else ''
        pref = [d, 'girl' + num + letter, 'girl' + num]
        pref += ['girl' + num + ch for ch in 'abcdef']
        same = [x for x in face_assets if x.startswith('girl' + num) and re.fullmatch(r'girl\d{3}[a-z]?_\d{2}(_lv2)?', x)]
        same.sort(key=lambda x: (0 if not re.match(r'girl\d{3}_01', x) else 1, x))
        pref += same
        pref += [x for x in face_assets if x.startswith('girl' + num)]
        out = []
        for cd in pref:
            fa = face_assets.get(cd)
            if fa and fa not in out:
                out.append(fa)
        return out

    models = []
    # --- skin directories
    for d in sorted(dirs):
        m = re.fullmatch(r'girl(\d{3})([a-z]?)_(\d{2})(_lv2)?', d, re.I)
        if not m:
            continue
        num, letter, lev, is_lv2 = m.group(1), m.group(2), int(m.group(3)), bool(m.group(4))
        if lev <= 1:
            continue                      # dorm/default girlNNN_01*
        body_name = d + '_body01_skm'
        if not any(f.lower() == body_name.lower() for f in dirs[d]):
            continue
        idx = index_of_suffix(letter)
        cid = card_id(num, idx)
        sid = 'skin%s%02d' % (cid, lev)
        name, src = '', ''
        if sid in cardskin:
            name = cardskin[sid][0]
            src = 'Settings/language/cardskin.txt L%d %s' % (cardskin[sid][1], sid)
        else:
            src = 'Settings/language/cardskin.txt 无 %s（模型目录存在，名称未对应）' % sid
        slug, zh = GIRLS.get(num, ('girl' + num, card.get('girl' + cid, ('', 0))[0]))
        faces = faces_for(d, num)
        face = faces[0] if faces else None
        face_before = face
        face, face_org, face_result, face_bp, face_bp_dir = apply_face_preview(bp, d, face)
        entry = {'kind': 'skin', 'dir': d, 'num': num, 'idx': idx, 'level': lev, 'cid': cid,
                 'sid': sid, 'slug': slug, 'zh': zh, 'name': name, 'name_src': src,
                 'body': d + '/' + body_name, 'faces': faces, 'face': face,
                 'face_before': face_before, 'face_origin': face_org, 'face_result': face_result,
                 'face_bp': face_bp, 'face_bp_dir': face_bp_dir,
                 'is_lv2': is_lv2, 'key': '%s_%s' % (d, slug)}
        if is_lv2:
            entry['type'] = 'lv2'
        else:
            entry['type'] = '皮肤'
        models.append(entry)
        # embedded lv2 mesh in the same directory: girl008b_03_LV2_body01_skm
        lv2_name = d + '_LV2_body01_skm'
        real = next((f for f in dirs[d] if f.lower() == lv2_name.lower()), None)
        if real:
            kd = d + '_LV2'
            face2 = face
            face2, org2, res2, bpf2, bpd2 = apply_face_preview(bp, kd, face2)
            models.append({'kind': 'skin', 'dir': kd, 'num': num, 'idx': idx, 'level': lev,
                           'cid': cid, 'sid': sid, 'slug': slug, 'zh': zh, 'name': name,
                           'name_src': src, 'body': d + '/' + real, 'faces': faces, 'face': face2,
                           'face_before': face_before, 'face_origin': org2, 'face_result': res2,
                           'face_bp': bpf2, 'face_bp_dir': bpd2,
                           'is_lv2': True, 'type': 'lv2', 'key': '%s_%s' % (kd, slug)})

    # --- 58 default card outfits (names only; already extracted in 素材\\Snowbreak_cards)
    defaults = []
    for d0 in BASE_DIRS:
        d = 'girl' + d0
        num = d[4:7]
        idx = index_of_suffix(d0[3:])
        cid = card_id(num, idx)
        title, tln = card.get('girl%s_title' % cid, ('', 0))
        suits, sln = card.get('girl%s_suits' % cid, ('', 0))
        if not title or title.startswith('['):
            title, tln, which = (suits or GIRLS.get(num, ('', d))[1]), sln, 'suits'
        else:
            which = 'title'
        slug, zh = GIRLS.get(num, ('girl' + num, title))
        defaults.append({'kind': 'default', 'dir': d, 'num': num, 'idx': idx, 'level': 1,
                         'cid': cid, 'sid': 'skin%s01' % cid, 'slug': slug, 'zh': zh,
                         'name': title, 'type': '默认战斗装', 'key': '%s_%s' % (d, slug),
                         'name_src': 'Settings/language/card.txt L%d girl%s_%s' % (tln, cid, which)})
    for tag, base, body in DEFAULT_LV2:
        num = base[4:7]
        idx = index_of_suffix(base[7:])
        cid = card_id(num, idx)
        title, tln = card.get('girl%s_title' % cid, ('', 0))
        suits, sln = card.get('girl%s_suits' % cid, ('', 0))
        if not title or title.startswith('['):
            title, tln, which = (suits or GIRLS.get(num, ('', tag))[1]), sln, 'suits'
        else:
            which = 'title'
        slug, zh = GIRLS.get(num, ('girl' + num, title))
        defaults.append({'kind': 'default', 'dir': tag, 'num': num, 'idx': idx, 'level': 1,
                         'cid': cid, 'sid': 'skin%s01' % cid, 'slug': slug, 'zh': zh,
                         'name': title, 'type': 'lv2', 'key': '%s_%s' % (tag, slug),
                         'name_src': 'Settings/language/card.txt L%d girl%s_%s' % (tln, cid, which)})

    # --- cardskin entries with no model directory (documented as 未对应)
    have = {(m['num'], m['idx'], m['level']) for m in models if m['kind'] == 'skin'}
    unmatched = []
    for sid, (name, ln) in sorted(cardskin.items()):
        m = re.fullmatch(r'skin(\d{2})(\d)(\d{2})', sid)
        if not m:
            continue
        num, idx, lev = '%03d' % int(m.group(1)), int(m.group(2)), int(m.group(3))
        if lev < 2:
            continue
        if (num, idx, lev) in have:
            continue
        d = 'girl%03d%s_%02d' % (int(num), suffix_of_index(idx), lev)
        unmatched.append({'model_dir': '未对应', 'num': num, 'idx': idx, 'level': lev,
                          'sid': sid, 'name': name, 'type': '皮肤', 'slug': GIRLS.get(num, ('', ''))[0],
                          'zh': GIRLS.get(num, ('', ''))[1],
                          'name_src': 'Settings/language/cardskin.txt L%d %s（算出的目录 %s 无 body01）'
                                      % (ln, sid, d)})
    prev = previous_faces()
    for m in models:
        pf = prev.get(m['key']) or prev.get(m['dir'])
        if pf:
            m['face_before'] = pf
            if m.get('face_result') == '一致' and (m.get('face') or '').lower() != pf.lower():
                m['face_result'] = '已改'
    return defaults + models, unmatched


# ------------------------------------------------------------------ names.csv
def write_names(all_models, unmatched):
    rows = []
    for m in all_models:
        rows.append([m['dir'], m['type'], m['zh'], m['slug'],
                     m['name'] or '未对应', m['sid'] if m['kind'] == 'skin' else 'girl' + m['cid'],
                     m['name_src']])
    for u in unmatched:
        rows.append([u['model_dir'], u['type'], u['zh'], u['slug'], u['name'], u['sid'], u['name_src']])
    path = os.path.join(OUT, 'names.csv')
    with open(path, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['模型目录', '类型', '角色中文名', '角色英文名', '卡名或皮肤名', '皮肤id/卡id', '名称来源'])
        w.writerows(rows)
    n_bad = sum(1 for r in rows if r[4] == '未对应')
    print('[names] %d rows (%d 未对应) -> %s' % (len(rows), n_bad, path), flush=True)


# ------------------------------------------------------------------ pak export
def export_assets(assets, outdir, mode='export', mods=False, label=None, per=None):
    assets = [a for a in dict.fromkeys(assets) if a]
    if not assets:
        return
    per = per or (80 if mode == 'export' else 180)
    nchunk = (len(assets) + per - 1) // per
    for i, ch in enumerate(chunked(assets, per), 1):
        rx = '(%s)\\.uasset$' % '|'.join(re.escape(a) for a in ch)
        args = (['--mods'] if mods else []) + [mode, rx, outdir]
        run_se(args, '%s %d/%d (%d files)' % (label or mode, i, nchunk, len(ch)))


def parse_modlist(text):
    mods = set()
    for line in (text or '').splitlines():
        p = line.split('\t')[0].strip()
        if p.endswith('.uasset'):
            p = p[:-len('.uasset')]
            if p.startswith('Game/'):
                mods.add(p)
    return mods


def load_modlist(refresh=False):
    path = os.path.join(CACHE, 'modlist.txt')
    if refresh or not os.path.isfile(path) or os.path.getsize(path) == 0:
        r = run_se(['--mods', 'list', '.'], 'list uncensor mod paks')
        mods = parse_modlist(r.stdout or '')
        if mods:
            open(path, 'w', encoding='utf-8').write(r.stdout or '')
        else:
            print('warning: mod asset list empty; uncensor overlay skipped', flush=True)
            return set()
    mods = parse_modlist(open(path, encoding='utf-8', errors='replace').read())
    print('[mods] %d assets in Paks/mods' % len(mods), flush=True)
    return mods


def wanted_ref(r):
    return (r in ASSET_SET and not is_aux(r)
            and (r.startswith('Game/Content/Characters/') or r.startswith('Game/Content/Materials/')
                 or r.startswith('Engine/')))


def all_cached_refs():
    refs = set()
    for dp, _, fs in os.walk(COMMON_ORIG):
        for f in fs:
            if f.endswith('.json'):
                refs |= refs_from_json(os.path.join(dp, f))
    return refs


def prepare(models, refresh_mods=False):
    global ASSET_SET, MOD_FILES
    for p in (COMMON_ORIG, COMMON_SKEL, MOD_OUT, MOD_JSON):
        os.makedirs(p, exist_ok=True)
    ASSET_SET = load_asset_set()
    bodies = list(dict.fromkeys(m['body'] for m in models))
    faces = list(dict.fromkeys(m['face'] for m in models if m.get('face')))
    wanted = list(dict.fromkeys(bodies + faces))

    miss = [a for a in wanted if not os.path.isfile(asset_glb(a))]
    export_assets(miss, COMMON_ORIG, 'export', label='export meshes')

    miss = [a for a in wanted if os.path.isfile(asset_glb(a)) and not os.path.isfile(body_mesh_json(a))]
    export_assets(miss, COMMON_SKEL, 'json', label='json meshes')

    # material/texture dependencies.  Material json files point at textures, so repeat until
    # nothing new appears (usually 2 rounds: materials, then textures).
    for rnd in range(4):
        refs = all_cached_refs()
        refs = {r for r in refs if not is_aux(r)}
        miss = [r for r in refs if wanted_ref(r) and not has_asset(r)]
        if not miss:
            break
        export_assets(miss, COMMON_ORIG, 'export', label='export refs r%d' % (rnd + 1), per=150)

    skels = set()
    for a in bodies:
        bj = body_mesh_json(a)
        if os.path.isfile(bj):
            s = skeleton_of(bj)
            if s:
                skels.add(s)
    miss = [s for s in sorted(skels) if not os.path.isfile(flat_json(s))]
    export_assets(miss, COMMON_SKEL, 'json', label='json skeletons')

    modlist = load_modlist(refresh_mods)
    if modlist:
        cands = []
        for dp, _, fs in os.walk(COMMON_ORIG):
            for f in fs:
                if f.endswith(('.png', '.glb')):
                    rel = os.path.relpath(os.path.join(dp, f), COMMON_ORIG).replace(os.sep, '/')
                    if rel.rsplit('.', 1)[0] in modlist:
                        cands.append(rel.rsplit('.', 1)[0])
        need = [r for r in dict.fromkeys(cands) if not has_asset(r, MOD_OUT)]
        export_assets(need, MOD_OUT, 'export', mods=True, label='mods export')

        # A mod can replace a whole mesh with one that references uncensored materials; its
        # material list only exists in the mod version of the mesh json.
        mod_meshes = [a for a in wanted if (G + a) in modlist]
        if mod_meshes:
            export_assets(mod_meshes, MOD_JSON, 'json', mods=True, label='mods json meshes')
            refs = set()
            for a in mod_meshes:
                p = flat_json(G + a, MOD_JSON)
                if os.path.isfile(p):
                    refs |= refs_from_json(p)
            refs = {r for r in refs if not is_aux(r)}
            base = [r for r in refs if wanted_ref(r) and not has_asset(r)]
            export_assets(base, COMMON_ORIG, 'export', label='mod mesh refs')
            modneed = [r for r in refs if r in modlist and not has_asset(r, MOD_OUT)]
            export_assets(modneed, MOD_OUT, 'export', mods=True, label='mod mesh refs (mods)')
            # textures of the newly exported uncensored materials
            for rnd in range(2):
                refs = {r for r in all_cached_refs() if not is_aux(r)}
                miss = [r for r in refs if wanted_ref(r) and not has_asset(r)]
                if not miss:
                    break
                export_assets(miss, COMMON_ORIG, 'export', label='mod refs r%d' % (rnd + 1), per=150)

    MOD_FILES = []
    for dp, _, fs in os.walk(MOD_OUT):
        for f in fs:
            if f.endswith(('.png', '.glb')):
                MOD_FILES.append(os.path.relpath(os.path.join(dp, f), MOD_OUT).replace(os.sep, '/'))
    print('[prep] %d models, %d meshes, skeleton json %d, mods %d'
          % (len(models), len(wanted), len(skels), len(modlist)), flush=True)
    return modlist


# ------------------------------------------------------------------ one model
def copy_refs(dst_root, extra_jsons=()):
    refs = set()
    for p in extra_jsons:
        if p and os.path.isfile(p):
            refs |= refs_from_json(p)
    for dp, _, fs in os.walk(dst_root):
        for f in fs:
            if f.endswith('.json'):
                refs |= refs_from_json(os.path.join(dp, f))
    seen = set()
    while True:
        todo = sorted(r for r in refs if r not in seen)
        if not todo:
            break
        for ref in todo:
            if ref in seen:
                continue
            seen.add(ref)
            for suf in ('.png', '.json'):
                src = os.path.join(COMMON_ORIG, *((ref + suf).split('/')))
                dst = os.path.join(dst_root, *((ref + suf).split('/')))
                if os.path.isfile(src) and not os.path.exists(dst):
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    shutil.copy2(src, dst)
                    if suf == '.json':
                        refs |= refs_from_json(dst)
            sd = os.path.join(COMMON_ORIG, *(ref.split('/')))
            dd = os.path.join(dst_root, *(ref.split('/')))
            if os.path.isdir(sd) and not os.path.isdir(dd):
                shutil.copytree(sd, dd, dirs_exist_ok=True)
                for dp, _, fs in os.walk(dd):
                    for f in fs:
                        if f.endswith('.json'):
                            refs |= refs_from_json(os.path.join(dp, f))


def overlay_mods(orig, cens, modlist, entry_dirs):
    replaced, missing_mod = [], []
    if not modlist:
        return replaced, missing_mod
    for dp, _, fs in os.walk(orig):
        for f in fs:
            if not f.endswith(('.png', '.glb')):
                continue
            dst = os.path.join(dp, f)
            rel = os.path.relpath(dst, orig).replace(os.sep, '/')
            if rel.rsplit('.', 1)[0] not in modlist:
                continue
            src = os.path.join(MOD_OUT, *rel.split('/'))
            if os.path.isfile(src):
                bak = os.path.join(cens, *rel.split('/'))
                os.makedirs(os.path.dirname(bak), exist_ok=True)
                shutil.copy2(dst, bak)
                shutil.copy2(src, dst)
                replaced.append(rel)
            else:
                missing_mod.append(rel)
    # extra files that only the mod ships (new textures next to a replaced mesh)
    for rel in MOD_FILES:
        if not any(rel.startswith(pref + '/') for pref in entry_dirs):
            continue
        dst = os.path.join(orig, *rel.split('/'))
        if not os.path.exists(dst):
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(os.path.join(MOD_OUT, *rel.split('/')), dst)
    return replaced, missing_mod


def face_label(m, face=None):
    f = face or m.get('face') or '未找到'
    s = '%s: %s' % (m.get('face_origin') or '同目录', f)
    res = m.get('face_result')
    if res == 'face02':
        s += '（预览蓝图是 %s，face02 未用）' % (m.get('face_bp') or '')
    elif res == '非脸':
        s += '（预览蓝图引用 %s，非脸未用）' % (m.get('face_bp') or '')
    elif res == '无蓝图':
        s += '（无预览蓝图）'
    return s


def issue_face_note(m):
    notes = []
    if m.get('face_origin') == '借脸' and m.get('face'):
        notes.append('借脸:%s' % m['face'].split('/')[0])
    if m.get('face_result') == 'face02':
        notes.append('预览蓝图face02未用')
    elif m.get('face_result') == '非脸':
        notes.append('预览蓝图非脸未用')
    return notes


def write_face_audit(models):
    path = os.path.join(OUT, 'face_audit.csv')
    with open(path, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['模型目录', '输出目录', '改前脸', '预览蓝图目录', '预览蓝图里的脸', '结果', '现用脸', '来源'])
        for m in models:
            w.writerow([m['dir'], m['key'], m.get('face_before') or '', m.get('face_bp_dir') or '',
                        m.get('face_bp') or '', m.get('face_result') or '',
                        m.get('face') or '', m.get('face_origin') or ''])
    print('[faces] %d rows -> %s' % (len(models), path), flush=True)


def previous_faces():
    """Actual face path written by the previous summary.csv (for the audit's 改前脸)."""
    p = os.path.join(OUT, 'summary.csv')
    out = {}
    if not os.path.isfile(p):
        return out
    try:
        with open(p, encoding='utf-8-sig', newline='') as f:
            for r in csv.DictReader(f):
                m = re.search(r'(girl[0-9a-z_]+/girl[0-9a-z_]+_face01_(?:skm|skin))',
                              r.get('脸来源', ''), re.I)
                if m:
                    out[r['目录']] = m.group(1)
    except Exception:
        pass
    return out


def process_model(m, modlist):
    key = m['key']
    d = os.path.join(OUT, key)
    orig = os.path.join(d, 'orig')
    cens = os.path.join(d, 'orig_censored')
    skel = os.path.join(d, 'skel')
    pdir = os.path.join(d, 'pmx')
    if os.path.isdir(d):
        shutil.rmtree(d)
    for p in (orig, cens, skel, pdir):
        os.makedirs(p, exist_ok=True)

    subs = [m['body'].split('/')[0]]
    if m.get('face'):
        subs.append(m['face'].split('/')[0])
    subs = list(dict.fromkeys(subs))
    for sub in subs:
        rel = G + sub
        src = os.path.join(COMMON_ORIG, *rel.split('/'))
        if os.path.isdir(src):
            shutil.copytree(src, os.path.join(orig, *rel.split('/')), dirs_exist_ok=True)
    for rel in ('Game/Content/Materials', 'Game/Content/Characters/Common', 'Engine/Content'):
        src = os.path.join(COMMON_ORIG, *rel.split('/'))
        if os.path.isdir(src):
            shutil.copytree(src, os.path.join(orig, *rel.split('/')), dirs_exist_ok=True)

    body = asset_glb(m['body'], orig)
    face = None
    face_used = None
    for fa in ([m['face']] if m.get('face') else []):
        p = asset_glb(fa, orig)
        if os.path.isfile(p):
            face, face_used = p, fa
            break

    extra_jsons = [body_mesh_json(m['body'])]
    if face_used:
        extra_jsons.append(flat_json(G + face_used))
    copy_refs(orig, extra_jsons)
    replaced, missing_mod = overlay_mods(orig, cens, modlist, subs)

    open(os.path.join(d, 'uncensor.txt'), 'w', encoding='utf-8').write(
        ('replaced from Paks/mods (AntiAmend):\n' + '\n'.join(replaced) + '\n') if replaced
        else 'no uncensor files in Paks/mods\n')

    face_note = face_label(m, face_used) if face_used else '未找到（同角色也没有 face01）'
    issues = issue_face_note(m)
    row = {'dir': key, 'char': '%s (%s)' % (m['zh'], m['slug']), 'name': m['name'] or '未对应',
           'mats': '', 'bones': '', 'lwrist': '', 'unc': len(replaced), 'face': face_note, 'issues': ''}

    if not os.path.isfile(body) or not face:
        issues.append('FAIL 缺少网格 (body=%s face=%s)' % (os.path.isfile(body), bool(face)))
        open(os.path.join(pdir, 'convert_log.txt'), 'w', encoding='utf-8').write(
            'not converted: body=%s face=%s\n' % (body, face))
        row['issues'] = '; '.join(issues)
        return row

    bj = body_mesh_json(m['body'])
    sk = skeleton_of(bj) if os.path.isfile(bj) else None
    skj = flat_json(sk) if sk else None
    if not sk or not os.path.isfile(skj):
        issues.append('FAIL 缺少骨架 json (%s)' % (sk or 'no Skeleton ref'))
        open(os.path.join(pdir, 'convert_log.txt'), 'w', encoding='utf-8').write(
            'not converted: skeleton json missing (%s)\n' % (sk or '?'))
        row['issues'] = '; '.join(issues)
        return row
    shutil.copy2(bj, skel)
    shutil.copy2(skj, skel)
    for p in sorted(glob.glob(os.path.join(COMMON_SKEL, '*_Skeleton.json'))):
        bn = os.path.basename(p)
        if ('girl%s' % m['num']) in bn and bn != os.path.basename(skj):
            shutil.copy2(p, skel)

    matrix = None
    skel_used = None
    skj_local = os.path.join(skel, os.path.basename(skj))
    tried = [skj_local] + [p for p in sorted(glob.glob(os.path.join(skel, '*_Skeleton.json')))
                           if p != skj_local]
    fs_log = []
    for sj in tried:
        r = subprocess.run([PY, '-I', '-B', tool('face_socket.py'), body, sj],
                           capture_output=True, text=True, encoding='utf-8', errors='replace')
        fs_log.append('## %s\n%s%s' % (os.path.basename(sj), r.stdout or '', r.stderr or ''))
        mm = re.search(r'MATRIX (\S+)', r.stdout or '')
        if mm:
            matrix = mm.group(1)
            skel_used = os.path.basename(sj)
            break
    if not matrix:
        issues.append('FAIL 无 socket_face01')
        open(os.path.join(pdir, 'convert_log.txt'), 'w', encoding='utf-8').write(
            'not converted: no socket_face01\n\n' + '\n'.join(fs_log))
        row['issues'] = '; '.join(issues)
        return row

    pmx_path = os.path.join(pdir, '%s.pmx' % key)
    cmd = [PY, '-I', '-B', tool('gltf2pmx.py'), '--out', pmx_path, '--texroot', orig,
           '--mesh', body, '--mesh', face, '--matrix', matrix, '--parent', '頭',
           '--name', '%s %s' % (m['zh'], key)]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    open(os.path.join(pdir, 'convert_log.txt'), 'w', encoding='utf-8').write(
        ' '.join(cmd) + '\n\n## face_socket\n' + '\n'.join(fs_log) + '\n\n## gltf2pmx\n' +
        (r.stdout or '') + (r.stderr or ''))
    if r.returncode or not os.path.isfile(pmx_path):
        issues.append('FAIL gltf2pmx rc=%d %s' % (r.returncode, (r.stderr or '')[-160:].replace('\n', ' ')))
        row['issues'] = '; '.join(issues)
        return row

    P = PMX.load(pmx_path)
    row['mats'] = len(P.materials)
    row['bones'] = len(P.bones)
    lx = None
    for b in P.bones:
        if b['name'] == '左腕':
            lx = b['pos'][0]
            break
    if lx is None:
        issues.append('FAIL 没有左腕骨骼')
    else:
        row['lwrist'] = '%.3f' % lx
        if lx <= 0:
            issues.append('FAIL 左腕x<=0（镜像错误）')

    nodiff = re.findall(r'^\s*material\s+\d+\s+(.+?)\s+verts\s+\d+\s+tris\s+\d+\s+diffuse=None\b',
                        r.stdout or '', re.MULTILINE)
    nodiff = list(dict.fromkeys(nodiff))
    if nodiff:
        issues.append('无贴图材质%d(%s)' % (len(nodiff), ','.join(nodiff)))
    if missing_mod:
        issues.append('mod文件未导出%d' % len(missing_mod))

    sheet = os.path.join(pdir, 'sheet.png')
    rs = subprocess.run([PY, '-I', '-B', os.path.join(CF, 'research', 'pmxsheet.py'), pmx_path, sheet,
                         '%s %s' % (m['slug'], key)],
                        capture_output=True, text=True, encoding='utf-8', errors='replace')
    if rs.returncode or not os.path.isfile(sheet):
        issues.append('sheet 生成失败')

    row['issues'] = '; '.join(issues)
    return row


def print_row(row):
    print('%-26s %-10s %-18s mats=%3s bones=%3s Lwrist=%8s unc=%2s face=%-30s %s' % (
        row['dir'], row['char'], row['name'], row['mats'], row['bones'], row['lwrist'], row['unc'],
        row['face'], row['issues'] or 'OK'), flush=True)


# ------------------------------------------------------------------ reports
def load_previous_rows():
    p = os.path.join(OUT, 'summary.csv')
    old = {}
    if not os.path.isfile(p):
        return old
    try:
        with open(p, encoding='utf-8-sig', newline='') as f:
            for d in csv.DictReader(f):
                old[d['目录']] = {'dir': d['目录'], 'char': d['角色'], 'name': d.get('皮肤名', ''),
                                'mats': d['材质数'], 'bones': d['骨骼数'], 'lwrist': d['左腕x'],
                                'unc': d['反和谐覆盖数'], 'face': d['脸来源'], 'issues': d['问题']}
    except Exception as e:
        print('warning: could not read old summary.csv: %r' % e, flush=True)
    return old


def write_reports(new_rows, models):
    os.makedirs(OUT, exist_ok=True)
    merged = load_previous_rows()
    for r in new_rows:
        merged[r['dir']] = r
    order = [m['key'] for m in models if m['kind'] == 'skin']
    rows = [merged[k] for k in order if k in merged]
    rows += [v for k, v in merged.items() if k not in order]
    by_key = {m['key']: m for m in models}
    for r in rows:
        m = by_key.get(r['dir'])
        if not m:
            continue
        r['face'] = face_label(m)
        notes = [p for p in (r['issues'] or '').split('; ')
                 if p and not p.startswith(('借脸:', '预览蓝图face02未用', '预览蓝图非脸未用'))]
        notes = issue_face_note(m) + notes
        r['issues'] = '; '.join(notes)
    n_pmx = sum(1 for r in rows if str(r['mats']) != '')
    n_sheet = sum(1 for r in rows if os.path.isfile(os.path.join(OUT, r['dir'], 'pmx', 'sheet.png')))
    fails = [r for r in rows if r['issues'].startswith('FAIL') or '; FAIL' in r['issues']]
    n_same = sum(1 for m in models if m.get('face_result') == '一致')
    n_changed = sum(1 for m in models if m.get('face_result') == '已改')
    n_nobp = sum(1 for m in models if m.get('face_result') == '无蓝图')
    n_nobp_ref = sum(1 for m in models if m.get('face_result') == '无蓝图' and m.get('face_bp_dir'))
    n_face02 = sum(1 for m in models if m.get('face_result') == 'face02')
    n_nonface = sum(1 for m in models if m.get('face_result') == '非脸')
    list_changed = [m['dir'] for m in models if m.get('face_result') == '已改']
    list_face02 = [m['dir'] for m in models if m.get('face_result') == 'face02']
    list_nonface = [m['dir'] for m in models if m.get('face_result') == '非脸']
    list_nobp = [m['dir'] for m in models if m.get('face_result') == '无蓝图']
    today = datetime.date.today().isoformat()

    def cell(s):
        return str(s).replace('|', '/').replace('\n', ' ')

    L = [
        'Snowbreak 角色皮肤（时装）人物模型（PMX）',
        '提取日期: %s' % today,
        '',
        '来源: %s（只读，经 _modtools\\SnowExtract\\se.py）' % (os.path.normpath(paths.SNOW_PAKS) if paths.SNOW_PAKS else '<SNOW_PAKS>'),
        '      Characters/Girl/<目录>/<目录>_body01_skm（身体）+ <目录>_face01_skm / _face01_skin（脸）；',
        '      皮肤 lv2：<目录>_lv2 独立目录，或 <目录>_LV2_body01_skm 内嵌网格。',
        '      脸不含在身体网格里，按身体骨架 socket_face01 算矩阵放置（_modtools\\SnowExtract\\face_socket.py）。',
        '用途: 仅限个人自用，不得二次配布、商用或外传。模型/贴图版权归游戏开发商所有。',
        '反和谐: Paks/mods/Patch_Xpand_AntiAmend_*.pak 中同路径的资源覆盖导出文件，',
        '        被覆盖的原版放在 orig_censored/，每个模型的 uncensor.txt 列出覆盖清单。',
        '左腕: PMX 的 左腕 x 必须 > 0（glTF 右手 -> PMX 左手要镜像一次）；不满足的行在问题列标 FAIL。',
        '',
        '名称来源: Settings/language/cardskin.txt（skinDDDLL → 皮肤名）、',
        '          Settings/language/card.txt（girlDDD_title / _suits → 角色卡名）、',
        '          Settings/item/templates/card_skin.txt（Detail/Particular/Level → 卡号+皮肤序号）。',
        '          目录 <角色2位><卡序号字母>_<皮肤序号> 与 cardskin 的 LL 一一对应；算不出来的写未对应。',
        '          皮肤名/卡名与模型目录的完整对照见 names.csv。',
        '',
        '布局（每个模型目录 <目录名>_<英文名>/）:',
        '  orig/           导出的 glb + png + 材质 json（反和谐文件已覆盖）',
        '  orig_censored/  被反和谐覆盖掉的原版文件',
        '  uncensor.txt    反和谐覆盖清单',
        '  skel/           身体网格 json + 骨架 json（含 socket_face01）',
        '  pmx/            <目录名>_<英文名>.pmx、sheet.png（材质对照图）、convert_log.txt（命令+日志）',
        '',
        '说明:',
        '- 范围: 所有 girlNNN[a-z]?_MM 皮肤目录（含 _lv2），排除 girlNNN_01*（宿舍默认装）、',
        '  *_h_*（宿舍版）和上一轮已提取的基础角色卡目录。内嵌 lv2 的目录名加 _LV2。',
        '- 角色卡默认战斗装（58 个）已在 素材\\Snowbreak_cards，本目录不再重复提取，只在 names.csv 里列名。',
        '- 没有自己 face01 的皮肤借同角色的脸，脸来源列写了实际目录。',
        '- cardskin 里有 4 个皮肤 id 算出的目录没有 body01，另有 4 个皮肤目录的序号在 cardskin 里没有条目，',
        '  按“不猜不编”都写在 names.csv 的未对应行/名称里。',
        '- 这 8 个未对应也查了预览蓝图/DataAsset: girl007a_05 有 Head_Preview 但只给脸、没有 skin id；',
        '  girl004_06 / girl008_05 / girl017_04 没有 Head_Preview 或角色 BP；Main_* DataAsset 只有',
        '  View_Character_Name，没有皮肤 id。没有硬证据，保持未对应。',
        '- 注: 任务里举的 girl008a_04=绽于恋时 与配置表冲突: cardskin skin08204=甜蜜统治，',
        '  skin08302=绽于恋时，而后者的互动场景 120802 在 support_manifestation.txt 里用的模型是 girl008b_02。',
        '  本表按 cardskin + card_skin + manifestation 的对应关系写，girl008a_04 记作甜蜜统治。',
        '- _cache/ 是导出中间文件（公共 orig/skel/mod），不是模型目录。',
        '',
        '脸核对（Blueprints/Character/Hero/<目录>/Head/BP_<目录>_Head_Preview 的 SkeletalMesh）:',
        '- 一致 %d；已改 %d；无蓝图 %d（其中 BP 无脸引用 %d）；face02 %d；非脸 %d。明细见 face_audit.csv。'
        % (n_same, n_changed, n_nobp, n_nobp_ref, n_face02, n_nonface),
        '- 已改: %s' % (', '.join(list_changed) or '无'),
        '- face02（未采用，保留现用脸）: %s' % (', '.join(list_face02) or '无'),
        '- 非脸（蓝图 Head 组件引用 body01 等，未采用）: %s' % (', '.join(list_nonface) or '无'),
        '- 无预览蓝图/无脸引用（保持现状）: %s' % (', '.join(list_nobp) or '无'),
        '',
        '模型表（%d 个皮肤模型；PMX %d；sheet %d；失败 %d）:' % (len(rows), n_pmx, n_sheet, len(fails)),
        ' | '.join(HEAD),
    ]
    for r in rows:
        L.append(' | '.join(cell(r[k]) for k in ('dir', 'char', 'name', 'mats', 'bones', 'lwrist',
                                                 'unc', 'face', 'issues')))
    if fails:
        L += ['', '失败/需检查:']
        for r in fails:
            L.append('- %s: %s' % (r['dir'], r['issues']))
    open(os.path.join(OUT, 'README.txt'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')

    with open(os.path.join(OUT, 'summary.csv'), 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(HEAD)
        for r in rows:
            w.writerow([r[k] for k in ('dir', 'char', 'name', 'mats', 'bones', 'lwrist', 'unc',
                                        'face', 'issues')])
    print('[done] models=%d pmx=%d sheet=%d fail=%d -> %s'
          % (len(rows), n_pmx, n_sheet, len(fails), OUT), flush=True)


# ------------------------------------------------------------------ check
def do_check():
    all_models, unmatched = scan_models()
    skin = [m for m in all_models if m['kind'] == 'skin']
    unique_dirs = {m['dir'].replace('_LV2', '') for m in skin}
    pmx_n = sheet_n = 0
    for m in skin:
        if os.path.isfile(os.path.join(OUT, m['key'], 'pmx', m['key'] + '.pmx')):
            pmx_n += 1
        if os.path.isfile(os.path.join(OUT, m['key'], 'pmx', 'sheet.png')):
            sheet_n += 1
    fails = 0
    p = os.path.join(OUT, 'summary.csv')
    if os.path.isfile(p):
        with open(p, encoding='utf-8-sig', newline='') as f:
            for d in csv.DictReader(f):
                if d.get('问题', '').startswith('FAIL') or '; FAIL' in d.get('问题', ''):
                    fails += 1
    names_path = os.path.join(OUT, 'names.csv')
    n_names = n_bad = n_bad_rows = 0
    if os.path.isfile(names_path):
        with open(names_path, encoding='utf-8-sig', newline='') as f:
            for d in csv.DictReader(f):
                n_names += 1
                if d['卡名或皮肤名'] == '未对应':
                    n_bad += 1
                if d['卡名或皮肤名'] == '未对应' or d['模型目录'] == '未对应':
                    n_bad_rows += 1
    print('皮肤目录总数: %d（模型条目 %d，其中 lv2 %d）'
          % (len(unique_dirs), len(skin), sum(1 for m in skin if m['is_lv2'])))
    print('PMX 数: %d' % pmx_n)
    print('sheet 数: %d' % sheet_n)
    print('FAIL 数: %d' % fails)
    print('未对应名称数: %d' % n_bad)
    print('未对应行数（模型目录或名称）: %d' % n_bad_rows)
    print('names.csv 行数: %d（不含表头 %d）' % (n_names + 1, n_names))
    print('模型表: %s' % os.path.join(OUT, 'summary.csv'))


# ------------------------------------------------------------------ main
def main():
    args = sys.argv[1:]
    only = [a for a in args if not a.startswith('--')]
    refresh_list = '--refresh-list' in args
    refresh_mods = '--refresh-mods' in args
    refresh_preview = '--preview' in args
    force = '--force' in args
    os.makedirs(OUT, exist_ok=True)

    if '--check' in args:
        do_check()
        return 0

    ensure_previews(refresh_preview)
    all_models, unmatched = scan_models(refresh_list)
    skin = [m for m in all_models if m['kind'] == 'skin']
    defaults = [m for m in all_models if m['kind'] == 'default']
    with open(os.path.join(CACHE, 'models.json'), 'w', encoding='utf-8') as f:
        json.dump({'defaults': defaults, 'skins': skin, 'unmatched': unmatched}, f,
                  ensure_ascii=False, indent=1)
    write_names(all_models, unmatched)
    write_face_audit(skin)
    print('[scan] defaults=%d skins=%d (lv2=%d) unmatched_ids=%d'
          % (len(defaults), len(skin), sum(1 for m in skin if m['is_lv2']), len(unmatched)), flush=True)

    if '--scan' in args or '--preview' in args:
        return 0

    if only:
        sel = [m for m in skin if m['key'] in only or m['dir'] in only]
        unknown = [a for a in only if not any(a == m['key'] or a == m['dir'] for m in sel)]
        if unknown:
            print('unknown skin key/dir: %s' % ', '.join(unknown))
            return 2
    else:
        sel = skin

    if '--build' not in args or '--fetch' in args:
        prepare(sel, refresh_mods)
        if '--fetch' in args and '--build' not in args:
            return 0

    old = load_previous_rows()
    modlist = load_modlist()
    todo = []
    for m in sel:
        pmx_path = os.path.join(OUT, m['key'], 'pmx', m['key'] + '.pmx')
        if os.path.isfile(pmx_path) and not force and m['key'] in old:
            continue
        todo.append(m)
    print('[build] %d selected, %d to build, %d already done' % (len(sel), len(todo), len(sel) - len(todo)),
          flush=True)
    rows = []
    for i, m in enumerate(todo, 1):
        print('[%d/%d] %s (%s)' % (i, len(todo), m['key'], m['name'] or '未对应'), flush=True)
        try:
            row = process_model(m, modlist)
        except Exception as e:
            row = {'dir': m['key'], 'char': '%s (%s)' % (m['zh'], m['slug']),
                   'name': m['name'] or '未对应', 'mats': '', 'bones': '', 'lwrist': '', 'unc': 0,
                   'face': m['faces'][0] if m['faces'] else '未找到',
                   'issues': 'FAIL 未捕获异常: %r' % e}
            print('FAIL', m['key'], repr(e), flush=True)
        print_row(row)
        rows.append(row)
    write_reports(rows, skin)
    bad = [r for r in rows if r['issues'].startswith('FAIL') or '; FAIL' in r['issues']]
    return 1 if rows and len(bad) == len(rows) else 0


if __name__ == '__main__':
    sys.exit(main())

