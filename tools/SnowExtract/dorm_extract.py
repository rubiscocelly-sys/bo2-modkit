"""Extract every girl's default dorm outfit (BP_HouseNpcN -> girlNNN_01 body01 + shoe01, face girlNNN_01_face01)."""
import os, re, subprocess, sys, json, glob, shutil
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
ROOT = paths.TOOLS
SE = os.path.join(ROOT, 'SnowExtract'); CF = os.path.join(ROOT, 'CharForge')
DN = os.path.join(ROOT, r'_downloads\dotnet\dotnet.exe'); DLL = os.path.join(SE, r'bin\out\SnowExtract.dll')
PAKS = os.path.normpath(paths.SNOW_PAKS)
MODS = os.path.join(PAKS, 'mods')
KEY = open(os.path.join(SE, 'aes_key.txt')).read().strip()
OUT = os.path.join(CF, r'sources\dorm')
GIRLS = [('001', 'acacia', '安卡希雅'), ('002', 'lyfe', '里芙'), ('003', 'nita', '妮塔'), ('004', 'fritia', '芙提雅'),
         ('005', 'marian', '茉莉安'), ('006', 'haru', '鸣濑晴'), ('007', 'cherno', '琴诺'), ('008', 'fenny', '芬妮'),
         ('010', 'yao', '肴'), ('011', 'enya', '恩雅'), ('012', 'mauxir', '猫汐尔'), ('013', 'siris', '瑟瑞斯'),
         ('014', 'chenxing', '辰星'), ('015', 'katya', '凯茜娅'), ('016', 'yiqieer', '伊切尔'), ('017', 'tess', '苔丝'),
         ('018', 'weidiya', '薇蒂雅'), ('020', 'bubu', '卜卜'), ('021', 'nailide', '奈莉德'), ('022', 'keluoruina', '克罗瑞娜'),
         ('023', 'mia', '米娅'), ('024', 'longyan', '胧嫣')]
only = sys.argv[1:]

def se(*args):
    r = subprocess.run([DN, DLL, *args, '--aes', KEY], capture_output=True, text=True, encoding='utf-8', errors='replace')
    return r.stdout

sys.path.insert(0, CF)
import pmx as PMX

for nnn, slug, zh in GIRLS:
    if only and nnn not in only:
        continue
    d = os.path.join(OUT, '%s_%s' % (nnn, slug)); os.makedirs(d, exist_ok=True)
    orig, skel, pdir = (os.path.join(d, x) for x in ('orig', 'skel', 'pmx'))
    g = 'girl%s_01' % nnn
    rx = r'Characters/Girl/%s/%s_(body\d*|face01|shoe01)_skm\.uasset$' % (g, g)
    se('export', PAKS, rx, orig)
    se('json', PAKS, r'Characters/Girl/%s/%s_body\d*_skm\.uasset$' % (g, g), skel)
    # uncensor: the installed mod paks (Paks/mods/Patch_Xpand_AntiAmend_*, unencrypted, UE4.26) replace skin textures
    # (and girl004_01 body01 mesh). Overlay them onto orig/, keeping the censored files in orig_censored/.
    moddir = os.path.join(d, 'mod')
    subprocess.run([DN, DLL, 'export', MODS, r'Characters/Girl/%s/.*\.uasset$' % g, moddir, '--game', 'GAME_UE4_26',
                    '--parse-game', 'GAME_Snowbreak'], capture_output=True)
    replaced = []
    for dp, _, fs in os.walk(moddir):
        for f in fs:
            src = os.path.join(dp, f); rel = os.path.relpath(src, moddir); dst = os.path.join(orig, rel)
            if not os.path.exists(dst):
                print(nnn, 'mod file not used by the export:', rel); continue
            bak = os.path.join(d, 'orig_censored', rel); os.makedirs(os.path.dirname(bak), exist_ok=True)
            shutil.copyfile(dst, bak); shutil.copyfile(src, dst); replaced.append(rel.replace(os.sep, '/'))
    open(os.path.join(d, 'uncensor.txt'), 'w', encoding='utf-8').write(
        'replaced from Paks/mods (AntiAmend):\n' + '\n'.join(replaced) + '\n' if replaced else 'no uncensor files in Paks/mods\n')
    gd = os.path.join(orig, 'Game', 'Content', 'Characters', 'Girl', g)
    glbs = sorted(glob.glob(os.path.join(gd, '*.glb')))
    bodies = [p for p in glbs if re.search(r'_body\d*_skm\.glb$', p)]
    body = [p for p in bodies if re.search(r'_body(01)?_skm\.glb$', p)][0]
    variants = [p for p in bodies if p != body]   # body02 = separate variant mesh (006 mech arm, 018 bathtub), not used by BP_HouseNpcN
    extra = [p for p in glbs if p.endswith('_shoe01_skm.glb')]
    face = [p for p in glbs if p.endswith('_face01_skm.glb')][0]
    # skeleton of the body mesh
    bj = [p for p in glob.glob(os.path.join(skel, '*.json')) if os.path.basename(body)[:-4] + '.json' in p][0]
    sk = None
    for o in json.load(open(bj, encoding='utf-8')):
        s = (o.get('Properties') or {}).get('Skeleton') if isinstance(o, dict) else None
        if s: sk = s['ObjectPath']; break
    if sk is None:
        sk = json.dumps(json.load(open(bj, encoding='utf-8')))
        sk = re.search(r'"ObjectPath": "([^"]*_Skeleton)\.\d+"', sk).group(1)
    sk = re.sub(r'\.\d+$', '', sk)
    se('json', PAKS, re.escape(sk) + r'\.uasset$', skel)
    skj = [p for p in glob.glob(os.path.join(skel, '*Skeleton.json'))][0]
    r = subprocess.run([sys.executable, '-I', os.path.join(SE, 'face_socket.py'), body, skj], capture_output=True, text=True)
    m = re.search(r'MATRIX (\S+)', r.stdout)
    if not m:
        print(nnn, 'NO SOCKET', r.stdout[-300:], r.stderr[-300:]); continue
    for vi, vb in enumerate([body] + variants):
        out = os.path.join(pdir, '%s_dorm%s.pmx' % (slug, '' if vi == 0 else '_' + re.search(r'_(body\d+)_skm', vb).group(1)))
        body = vb
        cmd = [sys.executable, '-I', os.path.join(SE, 'gltf2pmx.py'), '--out', out, '--texroot', orig, '--mesh', body,
               '--mesh', face, '--matrix', m.group(1), '--parent', '頭', '--name', '%s 宿舍' % zh]
        for e in extra: cmd += ['--share', e]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
        open(os.path.join(pdir, 'convert_log%s.txt' % ('' if vi == 0 else '_v%d' % vi)), 'w', encoding='utf-8').write(' '.join(cmd) + '\n\n' + r.stdout + r.stderr)
        if r.returncode:
            print(nnn, 'CONVERT FAIL', r.stderr[-500:]); break
        P = PMX.load(out)
        bx = {b['name']: b for b in P.bones}
        lx = bx['左腕']['pos'][0] if '左腕' in bx else None
        subprocess.run([sys.executable, '-I', os.path.join(CF, 'research', 'pmxsheet.py'), out,
                        os.path.join(pdir, 'sheet%s.png' % ('' if vi == 0 else '_' + os.path.basename(out)[:-4].split('_')[-1])), '%s 宿舍 girl%s_01 %s' % (zh, nnn, os.path.basename(out))], capture_output=True)
        print('%s %-10s %s  skel=%s  verts=%d mats=%d bones=%d  左腕x=%.2f  extra=%s' % (
            nnn, slug, zh, os.path.basename(sk), len(P.pos) if hasattr(P, 'pos') else -1, len(P.materials), len(P.bones),
            lx if lx is not None else float('nan'), [os.path.basename(e) for e in extra]), flush=True)
