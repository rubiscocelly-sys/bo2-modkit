"""gun / old BO2 can / new MW3 can geometry (j_gun space, COD inches) -> sil_preview.json"""
import json, os, struct, sys
MP = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(MP))
import paths
sys.path.insert(0, MP); os.chdir(MP)
import iw5port as P
import attach_anims as AA
import build_mod as BM
import attachments as AT
from attachments import rd
from qmath import T

GLB = os.path.join(paths.CAMO_GUN_MODELS, 'dump_xmodel', 'model_export')
V = os.path.join(P.TOOLS, 'WeaponForge', 'vanilla', 'attachmentunique')
GUNS = sys.argv[1].split(',')


def glb_mesh(name):
    b = open(os.path.join(GLB, name + '_lod0.glb'), 'rb').read()
    n = struct.unpack('<I', b[12:16])[0]
    j = json.loads(b[20:20 + n])
    bin_ = b[20 + n + 8:]
    verts, tris = [], []
    for me in j['meshes']:
        for pr in me['primitives']:
            a = j['accessors'][pr['attributes']['POSITION']]
            bv = j['bufferViews'][a['bufferView']]
            off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
            st = bv.get('byteStride', 12)
            base = len(verts)
            for i in range(a['count']):
                x, y, z = struct.unpack_from('<3f', bin_, off + i * st)
                verts.append((x, -z, y))          # glTF (x, z, -y) -> COD
            ia = j['accessors'][pr['indices']]
            ib = j['bufferViews'][ia['bufferView']]
            fmt = {5123: 'H', 5125: 'I'}[ia['componentType']]
            sz = struct.calcsize(fmt)
            o2 = ib.get('byteOffset', 0) + ia.get('byteOffset', 0)
            idx = struct.unpack_from('<%d%s' % (ia['count'], fmt), bin_, o2)
            tris += [tuple(base + v for v in idx[i:i + 3]) for i in range(0, len(idx), 3)]
    return verts, tris


def xm_mesh(path, xf=None, skip_bones=()):
    m = P.read_xmodel_export(path)
    keep = [i for i, (p, inf) in enumerate(m['verts']) if inf[0][0] not in skip_bones]
    remap = {o: n for n, o in enumerate(keep)}
    verts = [m['verts'][i][0] for i in keep]
    if xf:
        verts = [xf.apply(v) for v in verts]
    tris = [tuple(remap[v] for v in vv) for _, vv, _, _ in m['tris'] if all(v in remap for v in vv)]
    return verts, tris


out = {}
for g in GUNS:
    cfg = AA.GUNS[g]; bcfg = BM.GUNS[g]
    m = P.read_xmodel_export(bcfg['model'])
    w = {b: t for b, _, t in m['bones']}
    gi = w['j_gun'].inv()
    gun = xm_mesh(bcfg['model'], gi)
    d = dict(rd(os.path.join(V, 'au_%s_silencer' % cfg['stock_gun'])))
    o = AA.mounts(cfg)['silencer']['new']
    ov, ot = glb_mesh(d['viewModel'])
    old = ([tuple(a + b for a, b in zip(v, o)) for v in ov], ot)
    k = AT.MW3_SIL_KIND[g]
    sx = (gi * w['tag_silencer']) if 'tag_silencer' in w else T(p=(gi * w['tag_flash']).p)
    new = xm_mesh(os.path.join(P.MW3_ROOT, 'model_export', 'viewmodel_silencer_%s_lod0.xmodel_export' % k), sx)
    hide = [t for t in AT.MW3_SIL_TIP_TAGS if t in w]
    gun_new = xm_mesh(bcfg['model'], gi, skip_bones=hide)
    out[g] = dict(gun=gun, gun_new=gun_new, old=old, new=new, kind=k, old_model=d['viewModel'],
                  ts=list((gi * w['tag_silencer']).p) if 'tag_silencer' in w else None,
                  tf=list((gi * w['tag_flash']).p), hide=hide)
    print(g, len(gun[0]), len(old[0]), len(new[0]), hide)
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sil_preview.json'), 'w'))
