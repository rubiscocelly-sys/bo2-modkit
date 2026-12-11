"""Per-gun silencer audit: MW3 tag_silencer/tag_flash vs current BO2 silencer placement."""
import json, os, struct, sys
MP = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(MP))
import paths
sys.path.insert(0, MP)
os.chdir(MP)
import iw5port as P
import attach_anims as AA
import build_mod as BM
from attachments import rd

GLB = os.path.join(paths.CAMO_GUN_MODELS, 'dump_xmodel', 'model_export')
V = os.path.join(P.TOOLS, 'WeaponForge', 'vanilla', 'attachmentunique')
W5 = os.path.join(paths.HELPER_DIR, 'red32n_research', 'iw5_work', '_t', 'multi', 'weapons')
MW3NAME = {'pm9': 'm9'}


def glb_box(name):
    p = os.path.join(GLB, name + '_lod0.glb')
    if not os.path.isfile(p):
        return None
    b = open(p, 'rb').read()
    n = struct.unpack('<I', b[12:16])[0]
    j = json.loads(b[20:20 + n])
    mn = [1e9] * 3; mx = [-1e9] * 3
    for me in j['meshes']:
        for pr in me['primitives']:
            a = j['accessors'][pr['attributes']['POSITION']]
            mn = [min(x, y) for x, y in zip(mn, a['min'])]
            mx = [max(x, y) for x, y in zip(mx, a['max'])]
    return mn, mx


def mw3_sil(g):
    f = os.path.join(W5, 'iw5_%s_mp' % MW3NAME.get(g, g))
    if not os.path.isfile(f):
        return None
    s = open(f, encoding='latin-1').read().split('\\')
    for a in ('silencer03', 'silencer02', 'silencer'):
        if a in s:
            return a
    return None


rows = []
for g in sorted(AA.GUNS):
    cfg = AA.GUNS[g]
    bcfg = BM.GUNS.get(g, {})
    sg = cfg['stock_gun']
    au = os.path.join(V, 'au_%s_silencer' % sg)
    if not os.path.isfile(au):
        rows.append(dict(gun=g, stock=sg, note='stock has no silencer au'))
        continue
    d = dict(rd(au))
    m = P.read_xmodel_export(bcfg.get('model') or cfg.get('model'))
    w = {b: t for b, _, t in m['bones']}
    gw = w['j_gun']
    rel = lambda b: tuple(round(v, 3) for v in (gw.inv() * w[b]).p) if b in w else None
    ts, tf = rel('tag_silencer'), rel('tag_flash')
    mt = AA.mounts(cfg).get('silencer')
    vtag = d.get('viewModelTag', '')
    box = glb_box(d['viewModel'])
    cur_rear = None
    if mt and box:
        o = mt['new']
        if vtag and vtag in w:
            base = (gw.inv() * w[vtag])
            o = base.apply(o)
        cur_rear = (round(o[0] + box[0][0], 2), round(o[2], 2))
        cur_front = round(o[0] + box[1][0], 2)
    # front sight candidates
    fs = [b for b in w if any(k in b for k in ('front', 'sight_on', 'tag_sights', 'post'))]
    wm = (bcfg.get('world_models') or [None])[0]
    wbones = {b for b, _, _ in P.read_xmodel_export(wm)['bones']} if wm and os.path.isfile(wm) else set()
    rows.append(dict(gun=g, stock=sg, mw3_sil=mw3_sil(g), tag_silencer=ts, tag_flash=tf,
                     cfg_mw3_flash=cfg.get('mw3_flash'), cfg_stock_flash=cfg.get('stock_flash'),
                     bo2_model=d['viewModel'], bo2_tag=vtag, bo2_tag_in_mw3=(vtag in w) if vtag else None,
                     bo2_hide=d.get('hideTags', '').replace('\n', ' '),
                     cur_new=[round(v, 3) for v in mt['new']] if mt else None,
                     cur_rear_xz=cur_rear, cur_front_x=cur_front if cur_rear else None,
                     bo2_len=round(box[1][0] - box[0][0], 2) if box else None,
                     world_has_tag_silencer='tag_silencer' in wbones, fs_bones=fs))
json.dump(rows, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sil_audit.json'), 'w'), indent=1)
for r in rows:
    if 'note' in r:
        print(r['gun'], r['note']); continue
    dx = dz = None
    if r['cur_rear_xz'] and r['tag_silencer']:
        dx = round(r['cur_rear_xz'][0] - r['tag_silencer'][0], 2)
        dz = round(r['cur_rear_xz'][1] - r['tag_silencer'][2], 2)
    print('%-12s %-8s %-10s ts=%s tf=%s rear=%s dx=%s dz=%s %s tag=%s(%s) hide=[%s] wTS=%s' % (
        r['gun'], r['stock'], r['mw3_sil'], r['tag_silencer'], r['tag_flash'], r['cur_rear_xz'], dx, dz,
        r['bo2_model'].replace('t6_attach_', ''), r['bo2_tag'], r['bo2_tag_in_mw3'], r['bo2_hide'],
        r['world_has_tag_silencer']))
