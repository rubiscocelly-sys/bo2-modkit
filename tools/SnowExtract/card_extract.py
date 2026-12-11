#!/usr/bin/env python3
"""Batch-extract the default combat body + face of Snowbreak character cards and convert them to PMX.

usage:
  python -I _modtools/SnowExtract/card_extract.py [MODEL ...] [--refresh-mods]

MODEL is an output key (girl003a_nita) or a game directory (girl003a).  No MODEL = every card.
Selecting a game directory runs every model that lives in it: girl008b selects the base girl008b_fenny
and girl008b_lv2_fenny; the lv2 of girl001b has its own directory name girl001b_lv2.
Only the paks are read, and only through se.py (the wrapper supplies the AES key; this script never
touches the key file or SnowExtract.dll directly).

Output: 素材/Snowbreak_cards/<game dir>_<english name>/ with the same layout as CharForge/sources/dorm:
  orig/           CUE4Parse export (glb + png + material json), uncensor files already overlaid
  orig_censored/  the game originals replaced by the uncensor mod; uncensor.txt lists them
  skel/           body mesh json + body skeleton json (socket_face01)
  pmx/            <key>.pmx, sheet.png (material sheet), convert_log.txt
Plus README.txt and summary.csv at 素材/Snowbreak_cards/.

The export / json / mod-list work is done once for the whole run (each se.py call mounts all 635 paks,
about a minute), then everything else is local Python.  Intermediate files are kept in
素材/Snowbreak_cards/_cache/ so that re-running with a subset only exports what is still missing.

A PMX whose 左腕 x is not > 0 is written but marked FAIL in the report (that means the glTF -> PMX
mirror was lost; CharForge would twist the shoulders and hips).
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

# The Windows console / pipe defaults to GBK, so any Chinese text or the U+FFFD that se.py can emit
# would make print() raise UnicodeEncodeError.  Force utf-8 and never let encoding kill the run.
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, 'reconfigure'):
        _stream.reconfigure(encoding='utf-8', errors='replace')

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths  # noqa: E402
ROOT = paths.GAME
SE = os.path.join(paths.TOOLS, 'SnowExtract')
CF = os.path.join(paths.TOOLS, 'CharForge')
OUT = os.path.join(paths.MATERIAL, 'Snowbreak_cards')
CACHE = os.path.join(OUT, '_cache')
COMMON_ORIG = os.path.join(CACHE, 'orig')
COMMON_SKEL = os.path.join(CACHE, 'skel')
MOD_OUT = os.path.join(CACHE, 'mod')
G = 'Game/Content/Characters/Girl/'
PY = sys.executable

sys.path.insert(0, CF)
import pmx as PMX

# number -> (english slug, chinese name); same table as dorm_extract.py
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

# default combat outfits: the base directory (no _NN suffix) of each card
BASE_DIRS = ('001 001a 001b 002 002a 002b 003 003a 004 004a 004b 004c '
             '005 005a 005b 005c 006 006a 006b 007 007a 008 008a 008b 008c '
             '010 010a 010b 011 011a 011b 012 012a 012b 013 013a 013b '
             '014 014a 014b 015 015a 015b 016 017 017a 018 018a 020 020a '
             '021 022 023 024').split()

HEAD = ['目录', '角色', '材质数', '骨骼数', '左腕x', '反和谐覆盖数', '脸来源', '问题']


# ------------------------------------------------------------------ model table
def build_models():
    models = []
    for d0 in BASE_DIRS:
        d = 'girl' + d0
        num = d[4:7]
        slug, zh = GIRLS[num]
        faces = ['%s/%s_face01_skm' % (d, d)]
        note = ''
        if d == 'girl018':
            # girl018's face01 is named _face01_skin (BP_Girl018_Head_Preview uses it); face02 is the
            # simplified combat head (1 RootBone), same pattern as girl018a
            faces = ['girl018/girl018_face01_skin', 'girl018a/girl018a_face01_skm']
            note = 'girl018 的 face01 名为 girl018_face01_skin（不是 _skm）'
        models.append({'key': '%s_%s' % (d, slug), 'dir': d, 'num': num, 'slug': slug, 'zh': zh,
                       'body': '%s/%s_body01_skm' % (d, d), 'faces': faces, 'face_note': note})
    lv2 = [
        ('girl001b_lv2', 'girl001b_lv2', 'girl001b_lv2_body01_skm',
         ['girl001b_lv2/girl001b_lv2_face01_skm', 'girl001b/girl001b_face01_skm',
          'girl001/girl001_face01_skm'],
         'lv2 用同目录 girl001b_lv2_face01（缺失时回退 girl001b / girl001）'),
        ('girl008b_lv2', 'girl008b', 'girl008b_LV2_body01_skm',
         ['girl008b/girl008b_face01_skm', 'girl008/girl008_face01_skm'],
         'lv2 身体 girl008b_LV2，脸用同目录 girl008b_face01（缺失时回退 girl008）'),
        ('girl022_lv2', 'girl022', 'girl022_lv2_body01_skm',
         ['girl022/girl022_face01_skm'],
         'lv2 身体 girl022_lv2，脸用同目录 girl022_face01'),
        ('girl023_lv2', 'girl023', 'girl023_LV2_body01_skm',
         ['girl023/girl023_face01_skm'],
         'lv2 身体 girl023_LV2，脸用同目录 girl023_face01'),
    ]
    for tag, d, body, faces, note in lv2:
        num = d[4:7]
        slug, zh = GIRLS[num]
        models.append({'key': '%s_%s' % (tag, slug), 'dir': d, 'num': num, 'slug': slug, 'zh': zh,
                       'body': '%s/%s' % (d, body), 'faces': faces, 'face_note': note})
    return models


# ------------------------------------------------------------------ paths / se.py
def asset_glb(asset, root=COMMON_ORIG):
    return os.path.join(root, *((G + asset + '.glb').split('/')))


def flat_json(full_asset, root=COMMON_SKEL):
    return os.path.join(root, full_asset.replace('/', '_') + '.json')


def body_mesh_json(asset):
    return flat_json(G + asset)


def run_se(args, label, warn_only=True):
    print('[se] %s ...' % label, flush=True)
    t = time.time()
    r = subprocess.run([PY, '-I', os.path.join(SE, 'se.py')] + args,
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    dt = time.time() - t
    tail = [ln for ln in (r.stdout or '').splitlines() if ln.strip()][-3:]
    print('[se] %s rc=%d %.0fs %s' % (label, r.returncode, dt, ' | '.join(tail)[:400]), flush=True)
    if r.returncode and not warn_only:
        print((r.stderr or '')[-2000:], flush=True)
    return r


def skeleton_of(body_json):
    try:
        data = json.load(open(body_json, encoding='utf-8'))
        objs = data if isinstance(data, list) else [data]
        for o in objs:
            if not isinstance(o, dict):
                continue
            s = (o.get('Properties') or {}).get('Skeleton')
            if isinstance(s, dict) and s.get('ObjectPath'):
                return re.sub(r'\.\d+$', '', s['ObjectPath'])
    except Exception:
        pass
    txt = open(body_json, encoding='utf-8', errors='replace').read()
    m = re.search(r'"ObjectPath":\s*"([^"]*_Skeleton)\.\d+"', txt)
    return m.group(1) if m else None


# ------------------------------------------------------------------ shared export
def collect_refs(o, acc):
    if isinstance(o, str):
        if o.startswith('Game/Content/') or o.startswith('Engine/Content/'):
            acc.add(o)
    elif isinstance(o, dict):
        for v in o.values():
            collect_refs(v, acc)
    elif isinstance(o, list):
        for v in o:
            collect_refs(v, acc)


def _add_json_refs(path, refs):
    try:
        with open(path, encoding='utf-8') as f:
            collect_refs(json.load(f), refs)
    except Exception:
        pass


def copy_refs(dst_root, extra_jsons=()):
    """Copy assets referenced by the mesh/material json (textures in other character folders,
    texture folders such as x_d/x_d1.png, parent materials) from the common export.

    extra_jsons are the body/face mesh jsons in COMMON_SKEL: their SkeletalMaterials list is the
    only place that knows about material instances stored in another character directory.  Newly
    copied material jsons are parsed too, so references are followed until nothing new appears."""
    refs = set()
    for p in extra_jsons:
        if p and os.path.isfile(p):
            _add_json_refs(p, refs)
    for dp, _, fs in os.walk(dst_root):
        for f in fs:
            if f.endswith('.json'):
                _add_json_refs(os.path.join(dp, f), refs)

    seen = set()
    while True:
        todo = sorted(r for r in refs if re.sub(r'\.\d+$', '', r) not in seen)
        if not todo:
            break
        for ref in todo:
            p = re.sub(r'\.\d+$', '', ref)
            if p in seen:
                continue
            seen.add(p)
            for suf in ('.png', '.json'):
                src = os.path.join(COMMON_ORIG, *((p + suf).split('/')))
                dst = os.path.join(dst_root, *((p + suf).split('/')))
                if os.path.isfile(src) and not os.path.exists(dst):
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    shutil.copy2(src, dst)
                    if suf == '.json':
                        # e.g. a material instance points at its parent material / textures
                        _add_json_refs(dst, refs)
            sd = os.path.join(COMMON_ORIG, *(p.split('/')))
            dd = os.path.join(dst_root, *(p.split('/')))
            if os.path.isdir(sd) and not os.path.isdir(dd):
                shutil.copytree(sd, dd, dirs_exist_ok=True)
                for dp, _, fs in os.walk(dd):
                    for f in fs:
                        if f.endswith('.json'):
                            _add_json_refs(os.path.join(dp, f), refs)


def parse_modlist(text):
    """`list` prints "path<TAB>Size<TAB>Vfs" (Program.cs), so the path must be split off FIRST."""
    mods = set()
    for line in (text or '').splitlines():
        p = line.split('\t')[0].strip()
        if p.endswith('.uasset'):
            p = p[:-len('.uasset')]
            if p.startswith('Game/'):
                mods.add(p)
    return mods


def load_modlist(refresh):
    path = os.path.join(CACHE, 'modlist.txt')
    if refresh or not os.path.isfile(path) or os.path.getsize(path) == 0:
        r = run_se(['--mods', 'list', '.'], 'list uncensor mod paks')
        mods = parse_modlist(r.stdout or '')
        if mods:
            os.makedirs(CACHE, exist_ok=True)
            open(path, 'w', encoding='utf-8').write(r.stdout)
        else:
            # do not cache an empty list: a failed list call must be retried next run
            print('warning: mod asset list empty (rc=%d); uncensor overlay skipped' % r.returncode,
                  flush=True)
            return set()
    mods = parse_modlist(open(path, encoding='utf-8', errors='replace').read())
    print('[mods] %d assets in Paks/mods' % len(mods), flush=True)
    return mods


def prepare(models, refresh_mods):
    for p in (COMMON_ORIG, COMMON_SKEL, MOD_OUT):
        os.makedirs(p, exist_ok=True)

    bodies = list(dict.fromkeys(m['body'] for m in models))
    faces = list(dict.fromkeys(fa for m in models for fa in m['faces']))
    assets = bodies + faces

    miss = [a for a in assets if not os.path.isfile(asset_glb(a))]
    if miss:
        rx = '(%s)\\.uasset$' % '|'.join(re.escape(G + a) for a in miss)
        run_se(['export', rx, COMMON_ORIG], 'export %d meshes' % len(miss))

    # Body + face mesh json: the mesh's SkeletalMaterials list is the only place that knows the
    # material slots (hair/eye/face material instances can live in another character directory).
    miss = [a for a in bodies if not os.path.isfile(flat_json(G + a))]
    miss += [a for a in faces if os.path.isfile(asset_glb(a)) and not os.path.isfile(flat_json(G + a))]
    if miss:
        miss = list(dict.fromkeys(miss))
        rx = '(%s)\\.uasset$' % '|'.join(re.escape(G + a) for a in miss)
        run_se(['json', rx, COMMON_SKEL], 'json %d body/face meshes' % len(miss))

    skels = set()
    for m in models:
        bj = body_mesh_json(m['body'])
        if os.path.isfile(bj):
            s = skeleton_of(bj)
            if s:
                skels.add(s)
    miss = [s for s in sorted(skels) if not os.path.isfile(flat_json(s))]
    if miss:
        rx = '(%s)\\.uasset$' % '|'.join(re.escape(s) for s in miss)
        run_se(['json', rx, COMMON_SKEL], 'json %d skeletons' % len(miss))

    modlist = load_modlist(refresh_mods)

    cands = []
    if modlist:
        for dp, _, fs in os.walk(COMMON_ORIG):
            for f in fs:
                if f.endswith(('.png', '.glb')):
                    rel = os.path.relpath(os.path.join(dp, f), COMMON_ORIG).replace(os.sep, '/')
                    if rel.rsplit('.', 1)[0] in modlist:
                        cands.append(rel)
    cands = list(dict.fromkeys(cands))
    need = [r for r in cands if not os.path.isfile(os.path.join(MOD_OUT, *r.split('/')))]
    for i in range(0, len(need), 250):
        chunk = need[i:i + 250]
        rx = '(%s)\\.uasset$' % '|'.join(re.escape(r.rsplit('.', 1)[0]) for r in chunk)
        run_se(['--mods', 'export', rx, MOD_OUT], 'mods export %d files' % len(chunk))
    print('[prep] %d models, %d meshes, %d uncensor candidates' % (len(models), len(assets), len(cands)),
          flush=True)
    return modlist


# ------------------------------------------------------------------ one model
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

    # body directory + every face candidate directory (girl018 uses another directory's face)
    subs = [m['body'].split('/')[0]] + [f.split('/')[0] for f in m['faces']]
    for sub in dict.fromkeys(subs):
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
    for fa in m['faces']:
        p = asset_glb(fa, orig)
        if os.path.isfile(p):
            face, face_used = p, fa
            break

    # the mesh jsons know the material slots; copy_refs then follows those material jsons
    extra_jsons = [body_mesh_json(m['body'])]
    if face_used:
        extra_jsons.append(flat_json(G + face_used))
    copy_refs(orig, extra_jsons)

    # uncensor overlay (the mod files were exported once for the whole run)
    replaced, missing_mod = [], []
    if modlist:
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
    open(os.path.join(d, 'uncensor.txt'), 'w', encoding='utf-8').write(
        ('replaced from Paks/mods (AntiAmend):\n' + '\n'.join(replaced) + '\n') if replaced
        else 'no uncensor files in Paks/mods\n')

    face_note = face_used or '未找到'
    if m['face_note']:
        face_note += '（%s）' % m['face_note']
    issues = []
    row = {'dir': key, 'char': '%s (%s)' % (m['zh'], m['slug']), 'mats': '', 'bones': '',
           'lwrist': '', 'unc': len(replaced), 'face': face_note, 'issues': ''}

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
    # same-character skeletons already exported in this run can serve as a socket_face01 fallback
    # (dorm_suits.py used the default dorm skeleton when girl001_02's own skeleton had no socket)
    for p in sorted(glob.glob(os.path.join(COMMON_SKEL, '*_Skeleton.json'))):
        bn = os.path.basename(p)
        if ('girl%s' % m['num']) in bn and bn != os.path.basename(skj):
            shutil.copy2(p, skel)

    # face matrix from socket_face01; try the body's own skeleton first, then the siblings copied above
    matrix = None
    skel_used = None
    skj_local = os.path.join(skel, os.path.basename(skj))
    tried = [skj_local] + [p for p in sorted(glob.glob(os.path.join(skel, '*_Skeleton.json')))
                           if p != skj_local]
    fs_log = []
    for sj in tried:
        r = subprocess.run([PY, '-I', os.path.join(SE, 'face_socket.py'), body, sj],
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
    cmd = [PY, '-I', os.path.join(SE, 'gltf2pmx.py'), '--out', pmx_path, '--texroot', orig,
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
    rs = subprocess.run([PY, '-I', os.path.join(CF, 'research', 'pmxsheet.py'), pmx_path, sheet,
                         '%s %s' % (m['slug'], key)],
                        capture_output=True, text=True, encoding='utf-8', errors='replace')
    if rs.returncode or not os.path.isfile(sheet):
        issues.append('sheet 生成失败')

    row['issues'] = '; '.join(issues)
    return row


def print_row(row):
    print('%-22s %-10s mats=%3s bones=%3s Lwrist=%8s uncensor=%2s face=%-38s %s' % (
        row['dir'], row['char'], row['mats'], row['bones'], row['lwrist'], row['unc'], row['face'],
        row['issues'] or 'OK'), flush=True)


# ------------------------------------------------------------------ reports
def load_previous_rows():
    """Keep rows from earlier batch runs (the README/CSV must cover every model, not just this batch)."""
    p = os.path.join(OUT, 'summary.csv')
    old = {}
    if not os.path.isfile(p):
        return old
    try:
        with open(p, encoding='utf-8-sig', newline='') as f:
            for d in csv.DictReader(f):
                old[d['目录']] = {'dir': d['目录'], 'char': d['角色'], 'mats': d['材质数'],
                                'bones': d['骨骼数'], 'lwrist': d['左腕x'],
                                'unc': d['反和谐覆盖数'], 'face': d['脸来源'], 'issues': d['问题']}
    except Exception as e:
        print('warning: could not read old summary.csv: %r' % e, flush=True)
    return old


def write_reports(new_rows):
    os.makedirs(OUT, exist_ok=True)
    merged = load_previous_rows()
    for r in new_rows:
        merged[r['dir']] = r
    order = [m['key'] for m in build_models()]
    rows = [merged[k] for k in order if k in merged]
    rows += [v for k, v in merged.items() if k not in order]
    n_pmx = sum(1 for r in rows if str(r['mats']) != '')
    n_sheet = 0
    for r in rows:
        if os.path.isfile(os.path.join(OUT, r['dir'], 'pmx', 'sheet.png')):
            n_sheet += 1
    fails = [r for r in rows if r['issues'].startswith('FAIL') or '; FAIL' in r['issues']]
    today = datetime.date.today().isoformat()

    def cell(s):
        return str(s).replace('|', '/').replace('\n', ' ')

    L = [
        'Snowbreak 角色卡默认战斗装 人物模型（PMX）',
        '提取日期: %s' % today,
        '',
        '来源: %s（只读，经 _modtools\\SnowExtract\\se.py）' % (os.path.normpath(paths.SNOW_PAKS) if paths.SNOW_PAKS else '<SNOW_PAKS>'),
        '      Characters/Girl/<目录>/<目录>_body01_skm（身体）+ <目录>_face01_skm（脸）；lv2 见下表。',
        '      脸不含在身体网格里，按身体骨架 socket_face01 算矩阵放置（_modtools\\SnowExtract\\face_socket.py）。',
        '用途: 仅限个人自用，不得二次配布、商用或外传。模型/贴图版权归游戏开发商所有。',
        '反和谐: Paks/mods/Patch_Xpand_AntiAmend_*.pak 中同路径的资源覆盖导出文件，',
        '        被覆盖的原版放在 orig_censored/，每个模型的 uncensor.txt 列出覆盖清单。',
        '左腕: PMX 的 左腕 x 必须 > 0（glTF 右手 -> PMX 左手要镜像一次）；不满足的行在问题列标 FAIL。',
        '角色卡中文名（a/b/c 皮肤名）: 未查（本次未导出 cardskin.txt，不编造）。',
        '',
        '布局（每个模型目录 <目录名>_<英文名>/）:',
        '  orig/           导出的 glb + png + 材质 json（反和谐文件已覆盖）',
        '  orig_censored/  被反和谐覆盖掉的原版文件',
        '  uncensor.txt    反和谐覆盖清单',
        '  skel/           身体网格 json + 骨架 json（含 socket_face01）',
        '  pmx/            <目录名>_<英文名>.pmx、sheet.png（材质对照图）、convert_log.txt（命令+日志）',
        '',
        '说明:',
        '- 脸来源列是实际使用的脸资源；girl018 的脸文件名是 girl018_face01_skin（预览蓝图 BP_Girl018_Head_Preview 引用；不是 _face01_skm）。',
        '- lv2 4 个: girl001b_lv2（脸同目录）、girl008b 的 girl008b_LV2（脸 girl008b_face01）、',
        '  girl022 的 girl022_lv2（脸 girl022_face01）、girl023 的 girl023_LV2（脸 girl023_face01）。',
        '- 未提取: *_h_body01（宿舍版）、girl020h_body01、任何 girlNNN*_NN 目录（皮肤/宿舍，已提取过）。',
        '- _cache/ 是导出中间文件（公共 orig/skel/mod），不是模型目录。',
        '',
        '模型表（%d 个模型；PMX %d；sheet %d；失败 %d）:' % (len(rows), n_pmx, n_sheet, len(fails)),
        ' | '.join(HEAD),
    ]
    for r in rows:
        L.append(' | '.join(cell(r[k]) for k in ('dir', 'char', 'mats', 'bones', 'lwrist', 'unc', 'face', 'issues')))
    if fails:
        L += ['', '失败/需检查:']
        for r in fails:
            L.append('- %s: %s' % (r['dir'], r['issues']))
    open(os.path.join(OUT, 'README.txt'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')

    with open(os.path.join(OUT, 'summary.csv'), 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(HEAD)
        for r in rows:
            w.writerow([r[k] for k in ('dir', 'char', 'mats', 'bones', 'lwrist', 'unc', 'face', 'issues')])

    print('[done] models=%d pmx=%d sheet=%d fail=%d -> %s' % (len(rows), n_pmx, n_sheet, len(fails), OUT),
          flush=True)


# ------------------------------------------------------------------ main
def main():
    args = sys.argv[1:]
    refresh = '--refresh-mods' in args
    only = [a for a in args if not a.startswith('--')]
    models = build_models()
    if only:
        sel = [m for m in models if m['key'] in only or m['dir'] in only]
        unknown = [a for a in only if not any(a == m['key'] or a == m['dir'] for m in sel)]
        if unknown:
            print('unknown model/dir: %s' % ', '.join(unknown))
            print('known keys: %s' % ', '.join(m['key'] for m in models))
            return 2
    else:
        sel = models
    if not sel:
        print('nothing selected')
        return 2
    os.makedirs(OUT, exist_ok=True)
    modlist = prepare(sel, refresh)
    rows = []
    for i, m in enumerate(sel, 1):
        print('[%d/%d] %s' % (i, len(sel), m['key']), flush=True)
        try:
            row = process_model(m, modlist)
        except Exception as e:
            row = {'dir': m['key'], 'char': '%s (%s)' % (m['zh'], m['slug']), 'mats': '', 'bones': '',
                   'lwrist': '', 'unc': 0, 'face': m['faces'][0],
                   'issues': 'FAIL 未捕获异常: %r' % e}
            print('FAIL', m['key'], repr(e), flush=True)
        print_row(row)
        rows.append(row)
    write_reports(rows)
    bad = [r for r in rows if r['issues'].startswith('FAIL') or '; FAIL' in r['issues']]
    return 1 if len(bad) == len(rows) else 0


if __name__ == '__main__':
    sys.exit(main())
