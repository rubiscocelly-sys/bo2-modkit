"""Prepare a built CharForge character for the Blender action demo panel (charpanel.py).
python -I prep.py <name> [<name> ...]   -> work/<name>/panel.pkl (plain python data, no numpy needed)
Contents: bone rest TRS (glTF node space, inches), meshes (LOD0 body + attachments), skin weights, materials
(texture png + alpha mode) and a set of stock BO2 player animations (absolute quats + trans offsets)."""
import array, glob, json, os, pickle, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
CF = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(CF, 'research', 'joints'))
sys.path.insert(0, CF)
import pose  # noqa

GROUPS = [
    ('Stance', ['pb_stand_alert', 'pb_crouch_alert', 'pb_prone_hold', 'pb_stand_ads', 'pb_crouch_ads', 'pb_prone_aim',
                'pb_stand_alert_pistol', 'pb_stand_alert_rpg']),
    ('Run', ['pb_combatrun_forward_loop', 'pb_combatrun_back_loop', 'pb_combatrun_left_loop', 'pb_combatrun_right_loop',
             'pb_crouch_run_forward', 'pb_crouch_run_back', 'pb_crouch_run_left', 'pb_crouch_run_right']),
    ('Sprint', ['pb_sprint', 'pb_smg_sprint', 'pb_lmg_sprint', 'pb_sprint_pistol']),
    ('Crawl', ['pb_prone_crawl', 'pb_prone_crawl_back', 'pb_prone_crawl_left', 'pb_prone_crawl_right']),
    ('Transition', ['pb_rifle_stand2crouch', 'pb_rifle_crouch2stand', 'pb_crouch2prone', 'pb_prone2crouch',
                    'pb_prone2stand', 'pb_crouchturn_90left']),
    ('Jump / mantle', ['pb_runjump_takeoff', 'pb_runjump_land', 'mp_mantle_over_mid', 'mp_mantle_up_39']),
    ('Death', ['pb_death_flyback', 'pb_death_headshot_front', 'pb_death_run_forward_crumple', 'pb_death_shotgun_back',
               'pb_crouch_death_fetal', 'pb_prone_death_quickdeath']),
]
# upper-body overlay (pt_*) on a full-body base: (label, base, overlay)
OVERLAYS = [('Reload rifle (stand)', 'pb_stand_alert', 'pt_rifle_stand_reload_rearclip'),
            ('Reload rifle (crouch)', 'pb_crouch_alert', 'pt_rifle_crouch_reload_rearclip'),
            ('Reload LMG (stand)', 'pb_stand_alert', 'pt_lmg_stand_reload'),
            ('Reload shotgun (stand)', 'pb_stand_alert', 'pt_shot_stand_reload'),
            ('Raise SMG', 'pb_stand_alert', 'pt_smg_stand_firstraise'),
            ('Raise sniper', 'pb_stand_alert', 'pt_sniper_stand_firstraise'),
            ('Raise LMG', 'pb_stand_alert', 'pt_lmg_stand_firstraise')]
# stock face anims (pf_*, head tree) on a full-body base; only characters built with "face_rig" react
# (2026-12-03, cases\face_research.md). Files: research\face\stock_pf_xanim\.
PF_DIR = os.path.join(CF, 'research', 'face', 'stock_pf_xanim')
TUNED_DIR = os.path.join(CF, 'research', 'face', 'tuned_pf')   # facetune.py output
FACE_OVERLAYS = [('casual idle', 'pb_stand_alert', 'pf_casual_idle'), ('alert idle', 'pb_stand_alert', 'pf_alert_idle'),
                 ('firing', 'pb_stand_alert', 'pf_firing'), ('melee', 'pb_stand_alert', 'pf_melee'),
                 ('pain', 'pb_stand_alert', 'pf_pain'), ('death', 'pb_death_flyback', 'pf_death'),
                 ('death face on a standing body', 'pb_stand_alert', 'pf_death'),
                 ('no face anim: death (stock eye tracks)', 'pb_crouch_death_melee_front', None)]


def pack(a):
    return array.array('f', a).tobytes()


def anim_data(base, over=None):
    """-> {frames, fps, loop, bones:{name:(quat bytes|None, trans bytes|None)}} (frames x 4 xyzw / x 3)"""
    A = pose.load_anim(base)
    B = pose.load_anim(over) if over else None
    n = (B.frames if B else A.frames) + 1
    names = set(A.quats) | set(A.trans) | (set(B.quats) | set(B.trans) if B else set())

    def get(d, nm, f):
        tr = d.get(nm)
        return None if tr is None else tr[f % len(tr)]

    out = {}
    for nm in names:
        qs, ts = [], []
        for f in range(n):
            v = get(B.quats, nm, f) if B else None
            if v is None:
                v = get(A.quats, nm, f)
            w = get(B.trans, nm, f) if B else None
            if w is None:
                w = get(A.trans, nm, f)
            qs.append(v)
            ts.append(w)
        q = pack([c for v in qs for c in v]) if all(v is not None for v in qs) else None
        t = pack([c for v in ts for c in v]) if all(v is not None for v in ts) else None
        if q or t:
            out[nm] = (q, t)
    return {'frames': n, 'fps': (B or A).fps or 30, 'loop': bool((B or A).looped), 'bones': out}


def parse_pmx(pmx_path):
    """No convert_log.txt (hand-placed PMX, e.g. the community rebuilds): material -> diffuse texture straight
    from the PMX (texture path relative to the PMX folder), under CharForge's ASCII material names (m0, ...)."""
    import charforge, pmx
    model = pmx.load(pmx_path)
    mats = {}
    for mn, m in zip(charforge.material_ascii_names(model), model.materials):
        if m['tex'] is not None and 0 <= m['tex'] < len(model.textures):
            rel = model.textures[m['tex']].replace('\\', os.sep)
            mats[mn] = rel
            mats.setdefault(mn.lower(), rel)
    return mats


def parse_log(pmxdir, pmx_path=None):
    mats = {}
    p = os.path.join(pmxdir, 'convert_log.txt')
    if not os.path.isfile(p) and pmx_path:
        return parse_pmx(pmx_path)
    for ln in open(p, encoding='utf-8', errors='replace'):
        m = re.match(r'material\s+(\d+)\s+(\S+)\s.*diffuse=(\S+)', ln)
        if m:
            mats[m.group(2)] = m.group(3)
            mats.setdefault(m.group(2).lower(), m.group(3))
    return mats


def prep(name):
    cfg = json.load(open(os.path.join(CF, 'characters', name + '.json'), encoding='utf-8'))
    pmxdir = os.path.dirname(os.path.normpath(os.path.join(CF, 'characters', cfg['pmx'])))
    texmap = parse_log(pmxdir, os.path.normpath(os.path.join(CF, 'characters', cfg['pmx'])))
    exp = os.path.join(CF, 'work', name, 'raw', 'model_export')
    files = sorted(glob.glob(os.path.join(exp, 'c_%s_fb*_lod0.gltf' % name)))
    models = [pose.Posed(f) for f in files]
    body = models[0]
    bones = []
    for i, n in enumerate(body.nodes):
        bones.append({'name': n.get('name'), 'parent': body.parent.get(i, -1), 'q': n.get('rotation', [0, 0, 0, 1]),
                      't': n.get('translation', [0, 0, 0])})
    bn = {b['name'] for b in bones}
    meshes = []
    for m in models:
        jn = [m.nodes[j].get('name') for j in m.joints]
        missing = [j for j in jn if j not in bn]
        if missing:
            print('  warn: attachment joints not in body skeleton:', missing)
        for mat, P, UV, JJ, WW, idx in m.prims:
            short = re.sub(r'^mc/mtl_%s_' % re.escape(name), '', mat)
            mc = cfg.get('materials', {}).get(short, {})
            meshes.append({'mat': short, 'alpha': mc.get('alpha'), 'tex': texmap.get(short),
                           'pos': pack([c for v in P for c in v]), 'uv': pack([c for v in UV for c in v]),
                           'idx': array.array('I', idx).tobytes(),
                           'jn': jn, 'jj': array.array('H', [x for v in JJ for x in v]).tobytes(),
                           'ww': pack([x for v in WW for x in v])})
    anims, order = {}, []
    for title, lst in GROUPS:
        for a in lst:
            if os.path.isfile(os.path.join(pose.STOCK, a)):
                anims[a] = anim_data(a)
                order.append((title, a, a))
    for label, b, o in OVERLAYS:
        if os.path.isfile(os.path.join(pose.STOCK, o)) and os.path.isfile(os.path.join(pose.STOCK, b)):
            key = 'ov_' + o
            anims[key] = anim_data(b, o)
            order.append(('Weapon overlay', key, label))
    for title, pfdir, pre in (('Face (stock)', PF_DIR, 'face_'), ('Face (toned down)', TUNED_DIR, 'facet_')):
        for label, b, o in FACE_OVERLAYS:
            if not os.path.isfile(os.path.join(pose.STOCK, b)):
                continue
            if o is None:
                if pre != 'face_':
                    continue
                key = pre + b
                anims[key] = anim_data(b)
            elif os.path.isfile(os.path.join(pfdir, o)):
                key = pre + o
                if key in anims:  # same face anim on a second body (death face standing still)
                    key += '_' + b
                anims[key] = anim_data(b, os.path.join(pfdir, o))
            else:
                continue
            order.append((title, key, label))
    d = {'name': name, 'label': cfg.get('label', name), 'classes': cfg.get('classes'), 'bones': bones,
         'meshes': meshes, 'pmxdir': pmxdir, 'anims': anims, 'order': order}
    out = os.path.join(CF, 'work', name, 'panel.pkl')
    pickle.dump(d, open(out, 'wb'), protocol=4)
    print('%s: %d bones, %d meshes, %d anims -> %s (%.1f MB)' % (name, len(bones), len(meshes), len(anims), out,
                                                                os.path.getsize(out) / 1e6))


if __name__ == '__main__':
    for n in sys.argv[1:]:
        prep(n)
