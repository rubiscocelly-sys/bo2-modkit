"""Extract the extra dorm suits (BP_HouseNpcN_SuitNN) of every girl, with the installed uncensor mod overlaid.
python -I dorm_suits.py [NNN | NNN:SUIT ...]      (2026-11-08)

Suit51 = massage (girlNNN_01h_*), Suit60 = girlNNN_01a_*, Suit80 = beach game (<skin>_h_body01), Suit90/91 = arcade.
Face: 01h/01a suits use the default dorm face girlNNN_01_face01; skin suits use <skin dir>_face01.
Uncensor: every exported texture / mesh whose asset also exists in Paks/mods (Patch_Xpand_AntiAmend_*, unencrypted
UE4.26) is replaced by the mod version; the game original is kept in orig_censored/, list in uncensor.txt.
Output: CharForge/sources/dorm/NNN_<name>/suitNN/{orig,orig_censored,skel,pmx}.
"""
import os, re, subprocess, sys, json, glob, shutil
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
ROOT = paths.TOOLS
SE = os.path.join(ROOT, 'SnowExtract'); CF = os.path.join(ROOT, 'CharForge')
DN = os.path.join(ROOT, r'_downloads\dotnet\dotnet.exe'); DLL = os.path.join(SE, r'bin\out\SnowExtract.dll')
PAKS = os.path.normpath(paths.SNOW_PAKS); MODS = os.path.join(PAKS, 'mods')
KEY = open(os.path.join(SE, 'aes_key.txt')).read().strip()
OUT = os.path.join(CF, r'sources\dorm')
G = 'Game/Content/Characters/Girl/'
# (girl, suit, body asset dir/name, shoe or None)
SUITS = []
for n in ('001', '002', '008', '010', '015'):
    SUITS.append((n, 51, 'girl%s_01/girl%s_01h_body01_skm' % (n, n), 'girl%s_01/girl%s_01%s_shoe01_skm' % (n, n, '' if n == '001' else 'h')))
for n in ('001', '002', '003', '004', '005', '006', '007', '008', '010', '011', '012', '013', '014', '015', '016', '017', '018', '020'):
    SUITS.append((n, 60, 'girl%s_01a/girl%s_01a_body01_skm' % (n, n), 'girl%s_01a/girl%s_01a_shoe01_skm' % (n, n)))
for n, s, d in (('001', 80, 'girl001_02'), ('001', 90, 'girl001b_02'), ('001', 91, 'girl001b_02_lv2'), ('005', 90, 'girl005c_02'),
                ('008', 80, 'girl008c_02'), ('010', 90, 'girl010_04'), ('013', 80, 'girl013b_02'), ('013', 90, 'girl013b_03'),
                ('018', 80, 'girl018a_03'), ('021', 80, 'girl021_03'), ('023', 90, 'girl023_03')):
    SUITS.append((n, s, '%s/%s_h_body01_skm' % (d, d), None))
only = sys.argv[1:]

def run(args, mods=False):
    extra = ['--game', 'GAME_UE4_26', '--parse-game', 'GAME_Snowbreak'] if mods else ['--aes', KEY]
    return subprocess.run([DN, DLL, *args, *extra], capture_output=True, text=True, encoding='utf-8', errors='replace').stdout

modlist = set()
for line in run(['list', MODS, '.'], mods=True).splitlines():
    p = line.split('\t')[0]
    if p.endswith('.uasset'):
        modlist.add(p[:-len('.uasset')])

sys.path.insert(0, CF)
import pmx as PMX

for nnn, suit, body_a, shoe_a in SUITS:
    if only and nnn not in only and '%s:%d' % (nnn, suit) not in only:
        continue
    gd = glob.glob(os.path.join(OUT, nnn + '_*'))[0]; slug = os.path.basename(gd).split('_', 1)[1]
    d = os.path.join(gd, 'suit%d' % suit)
    orig, skel, pdir, cen = (os.path.join(d, x) for x in ('orig', 'skel', 'pmx', 'orig_censored'))
    bdir = body_a.split('/')[0]
    face_a = ('girl%s_01/girl%s_01_face01_skm' % (nnn, nnn)) if re.fullmatch(r'girl\d+_01a?', bdir) else '%s/%s_face01_skm' % (bdir, bdir)
    assets = [body_a, face_a] + ([shoe_a] if shoe_a else [])
    rx = '(%s)\\.uasset$' % '|'.join(re.escape(G + a) for a in assets)
    run(['export', PAKS, rx, orig])
    run(['json', PAKS, '%s\\.uasset$' % re.escape(G + body_a), skel])
    # uncensor overlay
    rels = []
    for dp, _, fs in os.walk(orig):
        for f in fs:
            if f.endswith(('.png', '.glb')):
                rel = os.path.relpath(os.path.join(dp, f), orig).replace(os.sep, '/')
                if rel.rsplit('.', 1)[0] in modlist:
                    rels.append(rel)
    replaced = []
    if rels:
        mdir = os.path.join(d, 'mod')
        run(['export', MODS, '(%s)\\.uasset$' % '|'.join(re.escape(r.rsplit('.', 1)[0]) for r in rels), mdir], mods=True)
        for rel in rels:
            src = os.path.join(mdir, rel)
            if not os.path.exists(src):
                print(nnn, suit, 'mod export missing', rel); continue
            bak = os.path.join(cen, rel)
            if not os.path.exists(bak):
                os.makedirs(os.path.dirname(bak), exist_ok=True); shutil.copyfile(os.path.join(orig, rel), bak)
            shutil.copyfile(src, os.path.join(orig, rel)); replaced.append(rel)
    open(os.path.join(d, 'uncensor.txt'), 'w', encoding='utf-8').write(
        ('replaced from Paks/mods (AntiAmend):\n' + '\n'.join(replaced) + '\n') if replaced else 'no uncensor files in Paks/mods\n')
    path = lambda a: os.path.join(orig, *(G + a + '.glb').split('/'))
    body, face = path(body_a), path(face_a)
    if not os.path.exists(body) or not os.path.exists(face):
        print(nnn, suit, 'MISSING', body if not os.path.exists(body) else face); continue
    # skeleton (socket_face01)
    bj = glob.glob(os.path.join(skel, '*%s.json' % os.path.basename(body_a)))[0]
    sk = re.search(r'"ObjectPath": "([^"]*_Skeleton)\.\d+"', open(bj, encoding='utf-8').read()).group(1)
    run(['json', PAKS, re.escape(sk) + r'\.uasset$', skel])
    skj = [p for p in glob.glob(os.path.join(skel, '*Skeleton.json'))][0]
    r = subprocess.run([sys.executable, '-I', os.path.join(SE, 'face_socket.py'), body, skj], capture_output=True, text=True)
    m = re.search(r'MATRIX (\S+)', r.stdout)
    if not m:
        # some skin skeletons (girl001_02) have no socket_face01: use the default dorm skeleton of the same girl
        # (Acacia: identical socket on 01 / 01a / 01h / 001b_02 skeletons)
        fb = glob.glob(os.path.join(gd, 'skel', '*Skeleton.json'))
        if fb:
            r = subprocess.run([sys.executable, '-I', os.path.join(SE, 'face_socket.py'), body, fb[0]], capture_output=True, text=True)
            m = re.search(r'MATRIX (\S+)', r.stdout)
            if m:
                print(nnn, suit, 'face socket from', os.path.basename(fb[0]))
    if not m:
        print(nnn, suit, 'NO SOCKET', r.stdout[-200:], r.stderr[-300:]); continue
    out = os.path.join(pdir, '%s_suit%d.pmx' % (slug, suit))
    cmd = [sys.executable, '-I', os.path.join(SE, 'gltf2pmx.py'), '--out', out, '--texroot', orig, '--mesh', body,
           '--mesh', face, '--matrix', m.group(1), '--parent', '頭', '--name', '%s suit%d' % (slug, suit)]
    if shoe_a and os.path.exists(path(shoe_a)):
        cmd += ['--share', path(shoe_a)]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    os.makedirs(pdir, exist_ok=True)
    open(os.path.join(pdir, 'convert_log.txt'), 'w', encoding='utf-8').write(' '.join(cmd) + '\n\n' + r.stdout + r.stderr)
    if r.returncode:
        print(nnn, suit, 'CONVERT FAIL', r.stderr[-400:]); continue
    P = PMX.load(out)
    lx = {b['name']: b for b in P.bones}.get('左腕', {'pos': [float('nan')]})['pos'][0]
    subprocess.run([sys.executable, '-I', os.path.join(CF, 'research', 'pmxsheet.py'), out, os.path.join(pdir, 'sheet.png'),
                    '%s suit%d %s' % (slug, suit, bdir)], capture_output=True)
    nodiff = r.stdout.count('diffuse=None')
    print('%s %-10s suit%-3d %-18s mats=%2d bones=%3d L-arm x=%.2f shoe=%s uncensor=%d nodiffuse=%d' % (
        nnn, slug, suit, bdir, len(P.materials), len(P.bones), lx, bool(shoe_a), len(replaced), nodiff), flush=True)
