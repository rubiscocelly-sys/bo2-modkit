"""Bake the BaiShaZouMing_mp first-person animations for the Blender demo (blender_demo.py).

python -I demo_export.py        -> work/blender_demo.json

Meshes: BO2 viewhands, the built gun view model (incl. the second magazine on tag_clip_full), the magazine
(tag_clip). Armature: one parentless bone per skin joint, rest = bind pose (inverse bind matrix);
per frame pose basis = rest^-1 * pose, pose taken from bo2rig in tag_camera space (so the Blender camera is
fixed at the origin looking +X). Bones an animation has no track for take the stock idle pose (ADS anims only
carry tag_torso; in game the rest comes from the idle).
"""
import json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import paths  # noqa: E402
AF = os.path.join(os.path.dirname(HERE), 'AnimForge')
sys.path.insert(0, AF)
import animforge as A  # noqa: E402
import bo2rig  # noqa: E402
import vmpreview as V  # noqa: E402
import xanim  # noqa: E402

B = os.path.join(HERE, 'build', 'raw')
ME = os.path.join(B, 'model_export')
MAG_OFS = (3.389, 0.0, -0.383)
PRE = 'viewmodel_BaiShaZouMing_'
# (group, demo name, xanim)
ANIMS = [
    ('Idle / fire', 'idle', A.STOCK + '/xanim/viewmodel_hk416_idle'),
    ('Idle / fire', 'fire', PRE + 'fire'), ('Idle / fire', 'fire_last', PRE + 'fire_last'),
    ('Idle / fire', 'select_fire_in', PRE + 'select_fire_in'), ('Idle / fire', 'select_fire_out', PRE + 'select_fire_out'),
    ('Reload', 'reload (dual mag)', PRE + 'reload'), ('Reload', 'reload_empty', PRE + 'reload_empty'),
    ('Reload', 'reload_fast', PRE + 'reload_fast'), ('Reload', 'reload_empty_fast', PRE + 'reload_empty_fast'),
    ('Reload', 'reload (single mag, old)', PRE + 'reload_single'),
    ('Raise / drop', 'first_raise', PRE + 'first_raise'), ('Raise / drop', 'pullout', PRE + 'pullout'),
    ('Raise / drop', 'putaway', PRE + 'putaway'), ('Raise / drop', 'pullout_quick', PRE + 'pullout_quick'),
    ('Raise / drop', 'putaway_quick', PRE + 'putaway_quick'),
    ('ADS', 'ads_up', PRE + 'ads_up'), ('ADS', 'ads_fire', PRE + 'ads_fire'), ('ADS', 'ads_down', PRE + 'ads_down'),
    ('Sprint / crawl', 'sprint_in', PRE + 'sprint_in'), ('Sprint / crawl', 'sprint_loop', PRE + 'sprint_loop'),
    ('Sprint / crawl', 'sprint_out', PRE + 'sprint_out'),
    ('Sprint / crawl', 'crawl_forward', A.STOCK + '/xanim/viewmodel_hk416_crawl_forward'),
]

OPT_DIR = os.path.join(paths.CAMO_GUN_MODELS, 'dump_xmodel', 'model_export')
AU = os.path.join(B, 'attachmentunique')
STX = A.STOCK + '/xanim/viewmodel_hk416_'
# optic: (label, au, [(action, xanim, ads-model swap: None / 'up' / 'down' / 'held')])
OPTICS = [
    ('reflex', 'Reflex', 'au_BaiShaZouMing_reflex', [('ADS up', STX + 'reflex_ads_up', None), ('ADS down', STX + 'reflex_ads_down', None)]),
    ('acog', 'ACOG', 'au_BaiShaZouMing_acog', [('ADS up', STX + 'acog_ads_up', None), ('ADS down', STX + 'acog_ads_down', None),
                                              ('ADS fire', STX + 'rangefinder_ads_fire', 'held')]),
    ('holo', 'EOTech (holo)', 'au_BaiShaZouMing_holo', [('ADS up', STX + 'eotech_ads_up', 'up'), ('ADS down', STX + 'eotech_ads_down', 'down'),
                                                       ('ADS fire', STX + 'rangefinder_ads_fire', 'held')]),
    ('rangefinder', 'Target Finder', 'au_BaiShaZouMing_rangefinder', [('ADS up', STX + 'rangefinder_ads_up', 'up'),
                                                                     ('ADS down', STX + 'rangefinder_ads_down', 'down'),
                                                                     ('ADS fire', STX + 'rangefinder_ads_fire', 'held')]),
    ('mms', 'MMS', 'au_BaiShaZouMing_mms', [('ADS up', STX + 'mms_ads_up', None), ('ADS down', STX + 'mms_ads_down', None),
                                           ('first raise', STX + 'mms_first_raise', None)]),
    ('dualoptic', 'Hybrid (dualoptic)', 'au_BaiShaZouMing_dualoptic', [
        ('top ADS up', STX + 'rmr_top_ads_up', None), ('top ADS down', STX + 'rmr_top_ads_down', None),
        ('switch to bottom', STX + 'rmr_alt_raise_up', None), ('bottom ADS up', STX + 'rmr_bottom_ads_up', None),
        ('bottom ADS down', STX + 'rmr_bottom_ads_down', None), ('switch to top', STX + 'rmr_alt_raise_down', None)]),
]
# ADS-end aim pose to hold for each optic (the reticle check): (optic, xanim)
AIMED = {'reflex': 'reflex_ads_up', 'acog': 'acog_ads_up', 'holo': 'eotech_ads_up', 'rangefinder': 'rangefinder_ads_up',
         'mms': 'mms_ads_up', 'dualoptic': 'rmr_top_ads_up', 'dualoptic_bottom': 'rmr_bottom_ads_up'}


def au_fields(n):
    s = open(os.path.join(AU, n), encoding='latin-1').read().split(chr(92))
    return dict(zip(s[1::2], s[2::2]))


def rigid_tris(model):
    """triangles of an OAT glb in COD model space: glTF (x, y, z) -> COD (x, -z, y)"""
    j, bufs = V._gltf(os.path.join(OPT_DIR, model + '_lod0.glb'))
    out = {}
    for mesh in j['meshes']:
        for p in mesh['primitives']:
            pos = V._acc(j, bufs, p['attributes']['POSITION'])
            idx = [i[0] for i in V._acc(j, bufs, p['indices'])]
            mn = j['materials'][p['material']]['name'].split('/')[-1]
            for k in range(0, len(idx), 3):
                out.setdefault(mn, []).append([(pos[i][0], -pos[i][2], pos[i][1]) for i in idx[k:k + 3]])
    return out


def optic_mesh(key, model, ofs, rest_gun):
    """rigid optic on j_gun at the attachment offset, as a skinned demo mesh (vertex = j_gun bind * local).
    Reticle / crosshair quads (textures in game) become one small dot at their centre."""
    tris = rigid_tris(model)
    verts, faces, fmat, mats, wts, uvs = [], [], [], [], [], []
    M = rest_gun

    def add(p, mat):
        q = [p[0] + ofs[0], p[1] + ofs[1], p[2] + ofs[2], 1.0]
        verts.append([round(sum(M[r][c] * q[c] for c in range(4)), 4) for r in range(3)])
        wts.append([('j_gun', 1.0)])
        uvs.append([0.0, 0.0])
    for mn, ts in tris.items():
        if 'reticle' in mn or 'crosshair' in mn:
            pts = [v for t in ts for v in t]
            c = [sum(v[i] for v in pts) / len(pts) for i in range(3)]
            r = 0.05
            mname = 'dot'
            if mname not in mats:
                mats.append(mname)
            base = len(verts)
            for dy, dz in ((0, r), (r, 0), (0, -r), (-r, 0)):
                add((c[0], c[1] + dy, c[2] + dz), mname)
            faces += [[base, base + 1, base + 2], [base, base + 2, base + 3]]
            fmat += [mats.index(mname)] * 2
            continue
        mname = 'optic:' + mn
        if mname not in mats:
            mats.append(mname)
        for t in ts:
            base = len(verts)
            for v in t:
                add(v, mname)
            faces.append([base, base + 1, base + 2])
            fmat.append(mats.index(mname))
    return dict(key=key, verts=verts, faces=faces, uvs=uvs, weights=wts, fmat=fmat, mats=mats)


def read_mesh(path, key, uv=True):
    j, bufs = V._gltf(path)
    skin = j['skins'][0]
    names = [j['nodes'][k]['name'] for k in skin['joints']]
    ibm = V._acc(j, bufs, skin['inverseBindMatrices'])
    ibm = {n: [[m[c * 4 + r] for c in range(4)] for r in range(4)] for n, m in zip(names, ibm)}
    verts, faces, uvs, wts, fmat, mats = [], [], [], [], [], []
    for mesh in j['meshes']:
        for p in mesh['primitives']:
            at = p['attributes']
            pos = V._acc(j, bufs, at['POSITION'])
            J, W = V._acc(j, bufs, at['JOINTS_0']), V._acc(j, bufs, at['WEIGHTS_0'])
            U = V._acc(j, bufs, at['TEXCOORD_0']) if uv and 'TEXCOORD_0' in at else [(0.0, 0.0)] * len(pos)
            mname = j['materials'][p['material']]['name'] if 'material' in p else 'skin'
            base = len(verts)
            mag2 = []
            for v, jj, ww, u in zip(pos, J, W, U):
                inf = [(names[a], round(x, 4)) for a, x in zip(jj, ww) if x > 0]
                verts.append([round(c, 4) for c in v])
                wts.append(inf)
                uvs.append([round(u[0], 5), round(1.0 - u[1], 5)])
                mag2.append(any(n == 'tag_clip_full' for n, _ in inf))
            idx = [i[0] for i in V._acc(j, bufs, p['indices'])]
            for k in range(0, len(idx), 3):
                f = [base + idx[k], base + idx[k + 1], base + idx[k + 2]]
                m = mname + '#mag2' if mag2[idx[k]] else mname
                if m not in mats:
                    mats.append(m)
                faces.append(f)
                fmat.append(mats.index(m))
    return dict(key=key, verts=verts, faces=faces, uvs=uvs, weights=wts, fmat=fmat, mats=mats), ibm


def m4(t):
    return V.m4(t)


def inv(m):
    R = [[m[j][i] for j in range(3)] for i in range(3)]
    t = [-sum(R[i][k] * m[k][3] for k in range(3)) for i in range(3)]
    return [R[0] + [t[0]], R[1] + [t[1]], R[2] + [t[2]], [0, 0, 0, 1]]


def inv_general(m):
    # 3x3 may carry a little scale: invert the linear part properly
    a = [r[:3] for r in m[:3]]
    det = (a[0][0] * (a[1][1] * a[2][2] - a[1][2] * a[2][1]) - a[0][1] * (a[1][0] * a[2][2] - a[1][2] * a[2][0])
           + a[0][2] * (a[1][0] * a[2][1] - a[1][1] * a[2][0]))
    c = [[(a[(j + 1) % 3][(i + 1) % 3] * a[(j + 2) % 3][(i + 2) % 3] - a[(j + 1) % 3][(i + 2) % 3] * a[(j + 2) % 3][(i + 1) % 3]) / det
          for j in range(3)] for i in range(3)]
    t = [-sum(c[i][k] * m[k][3] for k in range(3)) for i in range(3)]
    return [c[0] + [t[0]], c[1] + [t[1]], c[2] + [t[2]], [0, 0, 0, 1]]


def mat2quat(m):
    tr = m[0][0] + m[1][1] + m[2][2]
    if tr > 0:
        s = math.sqrt(tr + 1.0) * 2
        q = (0.25 * s, (m[2][1] - m[1][2]) / s, (m[0][2] - m[2][0]) / s, (m[1][0] - m[0][1]) / s)
    elif m[0][0] > m[1][1] and m[0][0] > m[2][2]:
        s = math.sqrt(1.0 + m[0][0] - m[1][1] - m[2][2]) * 2
        q = ((m[2][1] - m[1][2]) / s, 0.25 * s, (m[0][1] + m[1][0]) / s, (m[0][2] + m[2][0]) / s)
    elif m[1][1] > m[2][2]:
        s = math.sqrt(1.0 + m[1][1] - m[0][0] - m[2][2]) * 2
        q = ((m[0][2] - m[2][0]) / s, (m[0][1] + m[1][0]) / s, 0.25 * s, (m[1][2] + m[2][1]) / s)
    else:
        s = math.sqrt(1.0 + m[2][2] - m[0][0] - m[1][1]) * 2
        q = ((m[1][0] - m[0][1]) / s, (m[0][2] + m[2][0]) / s, (m[1][2] + m[2][1]) / s, 0.25 * s)
    n = math.sqrt(sum(x * x for x in q))
    return [round(x / n, 6) for x in q]   # w x y z


def main():
    meshes, ibms = [], {}
    for path, key in ((bo2rig.VIEWHANDS_GLTF, 'hands'),
                      (os.path.join(ME, 't6_wpn_ar_BaiShaZouMing_view_lod0.gltf'), 'gun'),
                      (os.path.join(ME, 't6_attach_mag_BaiShaZouMing_view_lod0.gltf'), 'mag')):
        m, ibm = read_mesh(path, key, uv=key != 'hands')
        for n in ibm:
            if n in ibms and any(abs(ibms[n][r][c] - ibm[n][r][c]) > 1e-3 for r in range(4) for c in range(4)):
                raise SystemExit('joint %s bound differently in two meshes' % n)
            ibms[n] = ibm[n]
        meshes.append(m)
        print('%s: %d verts, %d faces, materials %s' % (key, len(m['verts']), len(m['faces']), m['mats']))
    rest = {n: inv_general(ib) for n, ib in ibms.items()}
    rig = A.make_rig('hk416')
    # the built gun has tag_clip_full: add it to the rig as a gun bone (offset track, parent j_gun)
    from qmath import T
    rig._add('tag_clip_full', 'j_gun', T(p=(MAG_OFS[0] - 24.3, 0.0, MAG_OFS[2])))
    rig.relative.add('tag_clip_full')
    miss = [n for n in ibms if n not in rig.rest]
    if miss:
        raise SystemExit('rig lacks %s' % miss)
    idle = xanim.read(A.STOCK + '/xanim/viewmodel_hk416_idle')
    rinv = {n: inv_general(rest[n]) for n in rest}

    def bake(a, frames_sel=None):
        have = {b for b in a.bones if a.trans.get(b) or a.quats.get(b)}
        over = {b: rig.local(idle, b, 0) for b in rig.order if b not in have and b != 'tag_clip'}
        frames = []
        for f in (frames_sel if frames_sel is not None else range(a.frames + 1)):
            w = rig.pose(a, f, over)
            ci = w['tag_camera'].inv()
            fr = {}
            for n in rest:
                P = m4(ci * w[n])
                Bm = [[sum(rinv[n][i][k] * P[k][j] for k in range(4)) for j in range(4)] for i in range(4)]
                fr[n] = [round(Bm[0][3], 4), round(Bm[1][3], 4), round(Bm[2][3], 4)] + mat2quat(Bm)
            frames.append(fr)
        return frames

    anims = []
    for group, name, src in ANIMS:
        p = src if os.path.isabs(src) or os.path.isfile(src) else os.path.join(B, 'xanim', src)
        a = xanim.read(p)
        frames = bake(a)
        anims.append(dict(group=group, name=name, xanim=os.path.basename(p), looped=bool(a.looped), frames=frames))
        print('anim %-28s %3d frames' % (name, len(frames)))

    # --- the built-in red dot (tag_sights) as its own object: hidden while an optic is on
    gun = meshes[1]
    sights = {i for i, w in enumerate(gun['weights']) if any(n == 'tag_sights' for n, _ in w)}
    keep = [k for k, f in enumerate(gun['faces']) if not all(v in sights for v in f)]
    sface = [k for k, f in enumerate(gun['faces']) if all(v in sights for v in f)]
    meshes.append(dict(gun, key='gun_sights', faces=[gun['faces'][k] for k in sface], fmat=[gun['fmat'][k] for k in sface]))
    gun['faces'], gun['fmat'] = [gun['faces'][k] for k in keep], [gun['fmat'][k] for k in keep]
    print('built-in sight split off: %d faces' % len(sface))

    # --- optics: view model (+ ADS model) on j_gun at the attachment offset, stock M27 ADS anims
    optics = []
    for key, label, au, acts in OPTICS:
        d = au_fields(au)
        ofs = tuple(float(d['viewModelOffset' + c] or 0) for c in 'XYZ')
        meshes.append(optic_mesh('optic_' + key, d['viewModel'], ofs, rest['j_gun']))
        if d.get('viewModelADS'):
            meshes.append(optic_mesh('opticads_' + key, d['viewModelADS'], ofs, rest['j_gun']))
        names = []
        for an, src, swap in acts:
            a = xanim.read(src)
            nm = '%s: %s' % (label, an)
            anims.append(dict(group='optic', optic=key, swap=swap, name=nm, xanim=os.path.basename(src),
                              looped=False, frames=bake(a)))
            names.append(nm)
        held = [(key, AIMED[key], 'aimed')] + ([('dualoptic', AIMED['dualoptic_bottom'], 'aimed (bottom)')]
                                               if key == 'dualoptic' else [])
        for ok, src, an in held:
            a = xanim.read(STX + src)
            nm = '%s: %s' % (label, an)
            anims.insert(len(anims) - len(acts), dict(group='optic', optic=key, swap='held', name=nm, xanim=src,
                                                      looped=False, frames=bake(a, [a.frames, a.frames])))
        nm = '%s: mount (idle)' % label
        anims.insert(len(anims) - len(acts) - len(held), dict(group='optic', optic=key, swap=None, name=nm,
                     xanim='viewmodel_hk416_idle', looped=False, frames=bake(idle, [0, 0])))
        optics.append(dict(key=key, label=label, offset=ofs, view=d['viewModel'], ads=d.get('viewModelADS') or ''))
        print('optic %-12s offset %s  view %s  ads %s' % (key, ofs, d['viewModel'], d.get('viewModelADS') or '-'))

    # --- rail close-up camera (idle pose, from the gun's left, square to the gun), COD inches in camera space
    w = rig.pose(idle, 0)
    G = m4(w['tag_camera'].inv() * w['j_gun'])
    def gp(p):
        return [sum(G[r][c] * q for c, q in enumerate(list(p) + [1.0])) for r in range(3)]
    rail_cam = dict(eye=gp((3.0, 13.0, 4.6)), target=gp((3.0, 0.0, 4.2)), up=[G[r][2] for r in range(3)])
    out = dict(meshes=meshes, rest=rest, anims=anims, fps=30, optics=optics, rail_cam=rail_cam)
    dst = os.path.join(HERE, 'work', 'blender_demo.json')
    json.dump(out, open(dst, 'w'), separators=(',', ':'))
    print('wrote', dst, os.path.getsize(dst))


if __name__ == '__main__':
    main()
