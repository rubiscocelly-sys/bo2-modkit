"""Snowbreak 'Baisha Zouming' (wp05a skin06, White Veil Sonata) as the look of the BO2 M27 (hk416_mp).

python -I build.py [--install]

Inputs
  work/geom_view.json / geom_world.json / geom_mag.json   from export_geom.py (Blender scene bszm_m27.blend)
      {material: [[v0, v1, v2], ...]}, v = [x y z nx ny nz u v bone], COD inches, uv = Blender uv (v up)
  stock/      OAT dumps of the stock M27 models / materials / colour atlas (common_mp.ff)
  素材/Snowbreak_WeaponSkins/Wp05a_Skin50006_.../orig   Snowbreak textures
  ../WeaponForge/vanilla/attachmentunique/au_hk416_*    stock attachment-unique files
Output: build/zone_out/mp_bszm_m27/mod.ff + mod.iwd

What the mod holds (the weapon assets hk416_mp / sf_ / gl_ / dualoptic_ stay untouched)
  xmodel   t6_wpn_ar_hk416_view / _world            replaced by name (stock skeletons, tag_flash at the new muzzle)
           t6_attach_mag_hk416_view / _world        replaced by name (Snowbreak magazine)
           t6_attach_fastmag_hk416_view / _world    stock geometry, recoloured materials
           bszm_extmag_view / _world                stock magazine geometry, recoloured (Extended Clip)
  attachmentunique
           au_hk416_grip, *+grip, grip+sf           no grip model, animations / IK of the no-grip set
           au_hk416_extclip                         shows bszm_extmag_*, hides the base magazine
           au_hk416_silencer                        moved to the longer barrel
"""
import base64, json, os, re, shutil, struct, subprocess, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import paths

GAME = paths.GAME
OAT = paths.OAT
sys.path.insert(0, os.path.join(paths.TOOLS, 'CharForge'))
import charforge as CF  # noqa: E402

VARIANT = 'rds' if '--variant' in sys.argv and sys.argv[sys.argv.index('--variant') + 1] == 'rds' else 'std'
# std = the Snowbreak scope as the default sight; rds = no Snowbreak scope, a recoloured stock reflex sight instead
MOD = {'std': 'mp_bszm_m27', 'rds': 'mp_bszm_m27_rds'}[VARIANT]
SNOW = os.path.join(GAME, '素材', 'Snowbreak_WeaponSkins', 'Wp05a_Skin50006_白纱奏鸣', 'orig', 'Game', 'Content',
                    'Characters', 'Weapon', 'wp05a_skin06')
STOCK = os.path.join(HERE, 'stock')
VAN_AU = os.path.join(paths.TOOLS, 'WeaponForge', 'vanilla', 'attachmentunique')
WORK = os.path.join(HERE, 'work')
BUILD = os.path.join(HERE, 'build', VARIANT)
ICON_DIR = os.path.join(HERE, 'icons')              # tools/make_icons.py
ICONS = ('menu_mp_weapons_hk416', 'DXT5'), ('menu_mp_weapons_hk416_big', 'DXT1')   # image = material name
# rds variant: stock reflex sight built into the gun on tag_sights (hidden when a real optic is attached)
RDS_OFS = (2.515, 0.0, 3.749)                       # au_hk416_reflex viewModelOffset
WORLD_OFS = (-9.81, 0.0, -3.0)                      # as export_geom.py
RDS_TINT = {'bszm_rds_base': (0.42, 0.29, 0.24), 'bszm_rds_frame': (0.72, 0.17, 0.15)}   # brown mount, red frame
RDS_SRC = {'bszm_rds_base': 'mtl_t6_attach_optic_reflex_camo1', 'bszm_rds_frame': 'mtl_t6_attach_optic_reflex'}
RDS_FRAME_Z = 0.75                                  # faces of the frame material below this (clamp lever) -> base

# new muzzle centre (COD inches): view = j_gun space, world = tag_weapon space (= view + WORLD_OFS of export_geom)
FLASH = {'view': (27.55, 0.0, 2.43), 'world': (17.74, 0.0, -0.57)}
STOCK_FLASH = {'view': 22.677, 'world': 11.016}
# recoloured stock magazines (sRGB): camo2 parts (magazine bodies) white, camo4 parts (floor plates / coupler) flute tan
TINT = {'bszm_fm_a': (0.90, 0.89, 0.87), 'bszm_fm_b': (0.74, 0.63, 0.44)}
TINT_SRC = {'bszm_fm_a': 'mtl_t6_wpn_ar_hk416_camo2', 'bszm_fm_b': 'mtl_t6_wpn_ar_hk416_camo4'}
STOCK_MATS = {'mc/mtl_t6_wpn_ar_hk416_camo2': 'mc/mtl_bszm_fm_a', 'mc/mtl_t6_wpn_ar_hk416_camo4': 'mc/mtl_bszm_fm_b'}
DOT_MAT = 'mc/mtl_t6_attach_tritium_red_glo'      # stock, stays a reference
MAG_VIEW_OFS = ('3.389', '-0.383')
MAG_WORLD_OFS = ('-6.446', '-3.474')


def log(*a):
    print(*a, flush=True)


# ---------------------------------------------------------------- images

def save(img_dir, asset, img, fmt):
    open(os.path.join(img_dir, asset + '.dds'), 'wb').write(CF.dds_with_mips(img, fmt))


def snow_images(img_dir):
    """colour / normal / spec+gloss per Snowbreak texture set. _r: R = roughness, G = metal (as QxsqDM)."""
    from PIL import Image
    out = {}
    for key, stem in (('body', 'wp05a_askin06'), ('mag', 'wp05a_magazineskin06'), ('scope', 'wp05a_scopeskin06')):
        d = Image.open(os.path.join(SNOW, stem + '_d.png')).convert('RGB')
        c_asset = '~-gbszm_%s_c' % key
        save(img_dir, c_asset, d, 'DXT1')
        n = Image.open(os.path.join(SNOW, stem + '_n.png')).convert('RGB')
        curl = CF.normal_curl(n)
        if curl < 0:
            r, g, b = n.split()
            n = Image.merge('RGB', (r, g.point(lambda v: 255 - v), b))
        log('normal %s curl %+.2f %s' % (stem, curl, 'flip green' if curl < 0 else ''))
        n_asset = 'bszm_%s_n' % key
        save(img_dir, n_asset, n, 'BC5')
        r = Image.open(os.path.join(SNOW, stem + '_r.png')).convert('RGBA')
        R, G = r.getchannel('R'), r.getchannel('G')
        lvl = G.point(lambda v: int(30 + v * 0.5))             # metal -> stronger specular
        gloss = R.point(lambda v: int(20 + (255 - v) * 0.75))  # smooth -> glossier
        s_asset = '~~-gbszm_%s_s' % key
        save(img_dir, s_asset, Image.merge('RGBA', (lvl, lvl, lvl, gloss)), 'DXT5')
        out[key] = {'colorMap': c_asset, 'normalMap': n_asset, 'specularMap': s_asset}
    save(img_dir, 'bszm_white_ao', Image.new('RGB', (16, 16), (255, 255, 255)), 'DXT1')
    return out


def tint_images(img_dir, atlas='~-gmtl_t6_wpn_ar_hk416_col', tint=None):
    """stock colour atlas recoloured: base(lin) * maprange(lum, .01-.10 -> .72-1.12); the atlases are nearly black"""
    from PIL import Image
    tint = tint or TINT
    src = Image.open(os.path.join(STOCK, 'images', atlas + '.dds')).convert('RGB')
    src = src.resize((512, 512), Image.LANCZOS)
    s2l = [((c / 255) / 12.92 if c / 255 <= 0.04045 else ((c / 255 + 0.055) / 1.055) ** 2.4) for c in range(256)]

    def l2s(x):
        x = max(0.0, min(1.0, x))
        return int(round(255 * (x * 12.92 if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055)))
    rgb = list(src.getdata())
    out = {}
    for name, srgb in tint.items():
        base = [s2l[int(round(c * 255))] for c in srgb]
        px = []
        for r, g, b in rgb:
            L = 0.2126 * s2l[r] + 0.7152 * s2l[g] + 0.0722 * s2l[b]
            f = 0.72 + (min(max(L, 0.01), 0.10) - 0.01) / 0.09 * 0.40
            px.append((l2s(base[0] * f), l2s(base[1] * f), l2s(base[2] * f)))
        im = Image.new('RGB', src.size)
        im.putdata(px)
        asset = '~-g%s_c' % name
        save(img_dir, asset, im, 'DXT1')
        out[name] = asset
    return out


def to_iwi(img_dir):
    dds = sorted(os.path.join(img_dir, f) for f in os.listdir(img_dir) if f.endswith('.dds'))
    r = subprocess.run([os.path.join(OAT, 'ImageConverter.exe'), '--t6'] + dds, capture_output=True, text=True,
                       errors='replace')
    for q in dds:
        if not os.path.isfile(q[:-4] + '.iwi'):
            raise SystemExit('ImageConverter failed for %s\n%s' % (q, r.stdout + r.stderr))
        os.remove(q)
    return sorted(f[:-4] for f in os.listdir(img_dir) if f.endswith('.iwi'))


# ---------------------------------------------------------------- materials

def icon_assets(img_dir, mat_dir):
    """UI icons: same-name image (single level, stock size / format) + the stock material json copied unchanged"""
    from PIL import Image
    os.makedirs(mat_dir, exist_ok=True)
    for name, fmt in ICONS:
        Image.open(os.path.join(ICON_DIR, name + '.png')).convert('RGBA').save(
            os.path.join(img_dir, name + '.dds'), 'DDS', pixel_format=fmt)
        if open(os.path.join(img_dir, name + '.dds'), 'rb').read()[84:88] != fmt.encode():
            raise SystemExit('icon %s not written as %s' % (name, fmt))
        shutil.copyfile(os.path.join(STOCK, 'icons', name + '.json'), os.path.join(mat_dir, name + '.json'))
    return [n for n, _ in ICONS]


def stock_tris(name, ofs, matfn, bone):
    """triangles of a bone-less stock model dump in the geom format of export_geom.py, moved by ofs (COD inches)"""
    g = json.load(open(os.path.join(STOCK, 'model_export', name + '_lod0.gltf'), encoding='utf-8'))
    bufs = [base64.b64decode(b['uri'].split(',', 1)[1]) for b in g['buffers']]

    def acc(i):
        a = g['accessors'][i]
        bv = g['bufferViews'][a['bufferView']]
        comp = {5121: 'B', 5123: 'H', 5125: 'I', 5126: 'f'}[a['componentType']]
        n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}[a['type']]
        size = struct.calcsize('<%d%s' % (n, comp))
        stride = bv.get('byteStride') or size
        off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
        return [struct.unpack_from('<%d%s' % (n, comp), bufs[bv['buffer']], off + k * stride) for k in range(a['count'])]
    out = {}
    for mesh in g['meshes']:
        for pr in mesh['primitives']:
            P, N, U = (acc(pr['attributes'][k]) for k in ('POSITION', 'NORMAL', 'TEXCOORD_0'))
            idx = [i[0] for i in acc(pr['indices'])]
            src = g['materials'][pr['material']]['name']
            for k in range(0, len(idx), 3):
                tri = idx[k:k + 3]
                # glTF (x, y, z) -> COD (x, -z, y); local z = glTF y
                mat = matfn(src, max(P[i][1] for i in tri))
                out.setdefault(mat, []).append([[round(P[i][0] + ofs[0], 5), round(-P[i][2] + ofs[1], 5),
                                                 round(P[i][1] + ofs[2], 5), N[i][0], -N[i][2], N[i][1],
                                                 U[i][0], 1.0 - U[i][1], bone] for i in tri])
    return out


def rds_mat(src, zmax):
    s = src.split('mtl_t6_attach_optic_reflex')[-1]
    if s in ('_reticle', '_lens'):
        return src                      # stock lens / reticle, stay references
    if s == '' and zmax >= RDS_FRAME_Z:
        return 'bszm_rds_frame'
    return 'bszm_rds_base'


def write_materials(mat_dir, snow, tints):
    os.makedirs(mat_dir, exist_ok=True)
    stock = json.load(open(os.path.join(STOCK, 'materials', 'mc', 'mtl_t6_wpn_ar_hk416.json'), encoding='utf-8'))
    names = {}
    for key, tex in snow.items():          # Snowbreak parts: stock weapon material, own maps, double-sided
        m = json.loads(json.dumps(stock))
        for sb in m['stateBits']:
            sb['cullFace'] = 'none'
        img = dict(tex, occlusionMap='bszm_white_ao')
        for t in m['textures']:
            if t['semantic'] in img:
                t['image'] = img[t['semantic']]
        names['bszm_' + key] = 'mc/mtl_bszm_' + key
        json.dump(m, open(os.path.join(mat_dir, 'mtl_bszm_%s.json' % key), 'w', encoding='utf-8'), indent=4)
    for name, asset in tints.items():      # stock magazines: stock material, recoloured colour map
        m = json.load(open(os.path.join(STOCK, 'materials', 'mc', TINT_SRC[name] + '.json'), encoding='utf-8'))
        for t in m['textures']:
            if t['semantic'] == 'colorMap':
                t['image'] = asset
        names[name] = 'mc/mtl_' + name
        json.dump(m, open(os.path.join(mat_dir, 'mtl_%s.json' % name), 'w', encoding='utf-8'), indent=4)
    names['dot'] = DOT_MAT
    return names


def write_rds_materials(mat_dir, tints, names):
    for name, asset in tints.items():
        m = json.load(open(os.path.join(STOCK, 'materials', 'mc', RDS_SRC[name] + '.json'), encoding='utf-8'))
        for t in m['textures']:
            if t['semantic'] == 'colorMap':
                t['image'] = asset
        names[name] = 'mc/mtl_' + name
        json.dump(m, open(os.path.join(mat_dir, 'mtl_%s.json' % name), 'w', encoding='utf-8'), indent=4)
    for s in ('_reticle', '_lens'):
        names['mc/mtl_t6_attach_optic_reflex' + s] = 'mc/mtl_t6_attach_optic_reflex' + s


# ---------------------------------------------------------------- glTF

def mat4(t, q):
    x, y, z, w = q
    return [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), t[0]],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), t[1]],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y), t[2]], [0, 0, 0, 1]]


def mm(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def inv_rigid(m):
    R = [[m[j][i] for j in range(3)] for i in range(3)]
    t = [-sum(R[i][k] * m[k][3] for k in range(3)) for i in range(3)]
    return [R[0] + [t[0]], R[1] + [t[1]], R[2] + [t[2]], [0, 0, 0, 1]]


def build_gltf(stock_name, out_name, geom, matnames, raw, flash=None, skinned=True):
    """new geometry on the skeleton of a stock model dump (skinned) or as a bone-less rigid model"""
    st = json.load(open(os.path.join(STOCK, 'model_export', stock_name + '_lod0.gltf'), encoding='utf-8'))
    nodes = st['nodes']
    blob = bytearray()
    views, accs, meshes, mats = [], [], [], []

    def add(data, target=None):
        while len(blob) % 4:
            blob.append(0)
        v = {'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(data)}
        blob.extend(data)
        if target:
            v['target'] = target
        views.append(v)
        return len(views) - 1

    def acc(view, ctype, count, typ, **kw):
        a = {'bufferView': view, 'componentType': ctype, 'count': count, 'type': typ}
        a.update(kw)
        accs.append(a)
        return len(accs) - 1
    bone_ix, ibm_acc, joints = {}, None, []
    if skinned:
        skin = st['skins'][0]
        joints = skin['joints']
        if flash:
            fi = [i for i, n in enumerate(nodes) if n.get('name') == 'tag_flash'][0]
            nodes[fi]['translation'] = list(flash)
        parent = {c: i for i, n in enumerate(nodes) for c in n.get('children', [])}
        W = {}

        def world(i):
            if i not in W:
                n = nodes[i]
                L = mat4(n.get('translation', [0, 0, 0]), n.get('rotation', [0, 0, 0, 1]))
                W[i] = mm(world(parent[i]), L) if i in parent else L
            return W[i]
        ibm = [inv_rigid(world(j)) for j in joints]
        bone_ix = {nodes[j]['name']: k for k, j in enumerate(joints)}
        ibm_acc = acc(add(b''.join(struct.pack('<16f', *[m[r][c] for c in range(4) for r in range(4)]) for m in ibm)),
                      5126, len(ibm), 'MAT4')
    total_v = 0
    for mi, (mname, tris) in enumerate(sorted(geom.items())):
        mats.append({'name': matnames[mname]})
        index, verts, idx = {}, [], []
        for tri in tris:
            for v in tri:
                key = tuple(v)
                if key not in index:
                    index[key] = len(verts)
                    verts.append(key)
                idx.append(index[key])
        total_v += len(verts)
        # COD (x fwd, y left, z up) -> glTF (x, z, -y); uv v flipped
        P = [(v[0], v[2], -v[1]) for v in verts]
        N = [(v[3], v[5], -v[4]) for v in verts]
        at = {'POSITION': acc(add(b''.join(struct.pack('<3f', *p) for p in P), 34962), 5126, len(P), 'VEC3',
                              min=[min(p[k] for p in P) for k in range(3)], max=[max(p[k] for p in P) for k in range(3)]),
              'NORMAL': acc(add(b''.join(struct.pack('<3f', *n) for n in N), 34962), 5126, len(N), 'VEC3'),
              'TEXCOORD_0': acc(add(b''.join(struct.pack('<2f', v[6], 1.0 - v[7]) for v in verts), 34962), 5126,
                                len(verts), 'VEC2')}
        if skinned:
            at['JOINTS_0'] = acc(add(b''.join(struct.pack('<4B', bone_ix[v[8]], 0, 0, 0) for v in verts), 34962),
                                 5121, len(verts), 'VEC4')
            at['WEIGHTS_0'] = acc(add(b''.join(struct.pack('<4f', 1, 0, 0, 0) for v in verts), 34962), 5126,
                                  len(verts), 'VEC4')
        ix = acc(add(struct.pack('<%dI' % len(idx), *idx), 34963), 5125, len(idx), 'SCALAR')
        meshes.append({'name': 'surf%d' % mi, 'primitives': [{'attributes': at, 'indices': ix, 'material': mi}]})
    out_nodes = []
    if skinned:
        skel = [i for i, n in enumerate(nodes) if n.get('name', '').endswith('_skel')][0]
        keep = [i for i in range(len(nodes)) if 'mesh' not in nodes[i] and i != skel]
        remap = {old: new for new, old in enumerate(keep)}
        for i in keep:
            n = dict(nodes[i])
            if 'children' in n:
                n['children'] = [remap[c] for c in n['children']]
            out_nodes.append(n)
    mesh_nodes = []
    for k in range(len(meshes)):
        n = {'name': 'surf%d' % k, 'mesh': k}
        if skinned:
            n['skin'] = 0
        out_nodes.append(n)
        mesh_nodes.append(len(out_nodes) - 1)
    out_nodes.append({'name': out_name + '_lod0_skel', 'children': mesh_nodes + ([remap[joints[0]]] if skinned else [])})
    g = {'asset': st.get('asset', {'version': '2.0'}), 'scene': 0, 'scenes': [{'nodes': [len(out_nodes) - 1]}],
         'nodes': out_nodes, 'meshes': meshes, 'materials': mats, 'accessors': accs, 'bufferViews': views,
         'buffers': [{'byteLength': len(blob),
                      'uri': 'data:application/octet-stream;base64,' + base64.b64encode(bytes(blob)).decode()}]}
    if skinned:
        g['skins'] = [{'joints': [remap[j] for j in joints], 'inverseBindMatrices': ibm_acc}]
    p = os.path.join(raw, 'model_export', out_name + '_lod0.gltf')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(g, open(p, 'w', encoding='utf-8'))
    log('%s: %d materials, %d verts, %d tris' % (out_name, len(meshes), total_v, sum(len(t) for t in geom.values())))


def write_xmodel(stock_name, out_name, raw, lods):
    """lods: [(distance or None = stock distance of that index, file stem)]"""
    x = json.load(open(os.path.join(STOCK, 'xmodel', stock_name + '.json'), encoding='utf-8'))
    sl = x['lods']
    x['lods'] = [{'distance': sl[min(i, len(sl) - 1)]['distance'] if d is None else d,
                  'file': 'model_export/%s.gltf' % stem} for i, (d, stem) in enumerate(lods)]
    os.makedirs(os.path.join(raw, 'xmodel'), exist_ok=True)
    json.dump(x, open(os.path.join(raw, 'xmodel', out_name + '.json'), 'w', encoding='utf-8'), indent=4)


def recolour_stock(stock_name, out_name, raw):
    """stock model, every LOD, with the hk416 camo materials swapped for the recoloured ones"""
    x = json.load(open(os.path.join(STOCK, 'xmodel', stock_name + '.json'), encoding='utf-8'))
    lods = []
    for i in range(len(x['lods'])):
        g = json.load(open(os.path.join(STOCK, 'model_export', '%s_lod%d.gltf' % (stock_name, i)), encoding='utf-8'))
        for m in g['materials']:
            m['name'] = STOCK_MATS.get(m['name'], m['name'])
        for n in g['nodes']:
            if n.get('name', '').endswith('_skel'):
                n['name'] = '%s_lod%d_skel' % (out_name, i)
        stem = '%s_lod%d' % (out_name, i)
        json.dump(g, open(os.path.join(raw, 'model_export', stem + '.gltf'), 'w', encoding='utf-8'))
        lods.append((None, stem))
    write_xmodel(stock_name, out_name, raw, lods)


# ---------------------------------------------------------------- attachment uniques

def au_load(name):
    s = open(os.path.join(VAN_AU, name), encoding='latin-1').read().split('\\')
    return s[0], list(zip(s[1::2], s[2::2]))


def au_save(raw, name, head, kv):
    d = os.path.join(raw, 'attachmentunique')
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, name), 'w', encoding='latin-1', newline='').write(
        head + '\\' + '\\'.join('%s\\%s' % p for p in kv))


def au_edits(raw):
    done = {}

    def put(name, head, kv, changed):
        au_save(raw, name, head, kv)
        done[name] = changed

    def set_fields(kv, fields):
        keys = [k for k, _ in kv]
        miss = [k for k in fields if k not in keys]
        if miss:
            raise SystemExit('unknown attachmentunique fields %s' % miss)
        return [(k, fields.get(k, v)) for k, v in kv]
    # grip: nothing shown, the animations / IK of the same set without the grip
    for name, base in (('au_hk416_grip', 'au_hk416_none'), ('au_hk416_acog+grip', 'au_hk416_acog'),
                       ('au_hk416_dualclip+grip', 'au_hk416_dualclip'), ('au_hk416_holo+grip', 'au_hk416_holo'),
                       ('au_hk416_rangefinder+grip', 'au_hk416_rangefinder'), ('au_hk416_grip+sf', 'au_hk416_sf')):
        head, old = au_load(name)
        _, new = au_load(base)
        od = dict(old)
        new = set_fields(new, {'attachmentType': od['attachmentType']})
        put(name, head, new, sorted(k for k, v in new if od.get(k) != v))
    # extended clip: the stock magazine model (recoloured) instead of the Snowbreak one
    head, kv = au_load('au_hk416_extclip')
    f = {'viewModel': 'bszm_extmag_view', 'worldModel': 'bszm_extmag_world', 'viewModelOffsetX': MAG_VIEW_OFS[0],
         'viewModelOffsetZ': MAG_VIEW_OFS[1], 'worldModelOffsetX': MAG_WORLD_OFS[0], 'worldModelOffsetZ': MAG_WORLD_OFS[1],
         'disableBaseWeaponClip': '1'}
    put('au_hk416_extclip', head, set_fields(kv, f), sorted(f))
    # silencer: keep its place relative to the muzzle
    head, kv = au_load('au_hk416_silencer')
    d = dict(kv)
    f = {'viewModelOffsetX': '%g' % round(float(d['viewModelOffsetX']) + FLASH['view'][0] - STOCK_FLASH['view'], 3),
         'worldModelOffsetX': '%g' % round(float(d['worldModelOffsetX']) + FLASH['world'][0] - STOCK_FLASH['world'], 3),
         'worldModelOffsetZ': '%g' % round(float(d['worldModelOffsetZ']) + FLASH['world'][2] + 0.445, 3)}
    put('au_hk416_silencer', head, set_fields(kv, f), sorted(f))
    return done


# ---------------------------------------------------------------- link

def link(raw_root, zone_lines):
    zs = os.path.join(raw_root, 'zone_source')
    os.makedirs(zs, exist_ok=True)
    refs = []
    for attempt in range(60):
        open(os.path.join(zs, MOD + '.zone'), 'w', encoding='utf-8').write('\n'.join(
            ['>game,T6', '>name,mod', '>iwd,mod', ''] + refs + zone_lines) + '\n')
        r = subprocess.run([os.path.join(OAT, 'Linker.exe'), '--base-folder', raw_root,
                            '--load', os.path.join(GAME, 'zone', 'all', 'patch_mp.ff'),
                            '--load', os.path.join(GAME, 'zone', 'all', 'common_mp.ff'), MOD],
                           capture_output=True, text=True, errors='replace')
        out = r.stdout + r.stderr
        ff = os.path.join(raw_root, 'zone_out', MOD, 'mod.ff')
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
        log('references +%d: %s' % (len(new), ', '.join(new)))
    raise SystemExit('too many linker retries')


def glb_json(p):
    b = open(p, 'rb').read()
    return json.loads(b[20:20 + struct.unpack_from('<I', b, 12)[0]])


def main():
    install = '--install' in sys.argv
    if os.path.isdir(BUILD):
        shutil.rmtree(BUILD)
    raw = os.path.join(BUILD, 'raw')
    img_dir = os.path.join(raw, 'images')
    os.makedirs(img_dir)
    snow = snow_images(img_dir)
    tints = tint_images(img_dir)
    rds_tints = tint_images(img_dir, '~-gmtl_t6_attach_optic_reflex_col', RDS_TINT) if VARIANT == 'rds' else {}
    icon_mats = icon_assets(img_dir, os.path.join(raw, 'materials'))
    images = to_iwi(img_dir)
    if VARIANT == 'rds':                # the Snowbreak scope is not in this variant
        for n in [n for n in images if 'bszm_scope' in n]:
            os.remove(os.path.join(img_dir, n + '.iwi'))
            images.remove(n)
    matnames = write_materials(os.path.join(raw, 'materials', 'mc'), snow, tints)
    geom = {k: json.load(open(os.path.join(WORK, 'geom_%s.json' % k), encoding='utf-8')) for k in ('view', 'world', 'mag')}
    stock_refs = {DOT_MAT}
    if VARIANT == 'rds':
        write_rds_materials(os.path.join(raw, 'materials', 'mc'), rds_tints, matnames)
        stock_refs |= {'mc/mtl_t6_attach_optic_reflex_reticle', 'mc/mtl_t6_attach_optic_reflex_lens'}
        for kind, model, ofs in (('view', 't6_attach_optic_reflex_view', RDS_OFS),
                                 ('world', 't6_attach_optic_reflex_world', tuple(a + b for a, b in zip(RDS_OFS, WORLD_OFS)))):
            for k in ('bszm_scope', 'dot'):
                geom[kind].pop(k, None)
            for k, v in stock_tris(model, ofs, rds_mat, 'tag_sights').items():
                geom[kind].setdefault(k, []).extend(v)
        del matnames['bszm_scope']
    models = []
    build_gltf('t6_wpn_ar_hk416_view', 't6_wpn_ar_hk416_view', geom['view'], matnames, raw, FLASH['view'])
    write_xmodel('t6_wpn_ar_hk416_view', 't6_wpn_ar_hk416_view', raw, [(None, 't6_wpn_ar_hk416_view_lod0')])
    build_gltf('t6_wpn_ar_hk416_world', 't6_wpn_ar_hk416_world', geom['world'], matnames, raw, FLASH['world'])
    write_xmodel('t6_wpn_ar_hk416_world', 't6_wpn_ar_hk416_world', raw, [(2500.0, 't6_wpn_ar_hk416_world_lod0')])
    build_gltf('t6_attach_mag_hk416_view', 't6_attach_mag_hk416_view', geom['mag'], matnames, raw)
    write_xmodel('t6_attach_mag_hk416_view', 't6_attach_mag_hk416_view', raw, [(None, 't6_attach_mag_hk416_view_lod0')])
    build_gltf('t6_attach_mag_hk416_world', 't6_attach_mag_hk416_world', geom['mag'], matnames, raw, skinned=False)
    write_xmodel('t6_attach_mag_hk416_world', 't6_attach_mag_hk416_world', raw, [(2000.0, 't6_attach_mag_hk416_world_lod0')])
    models += ['t6_wpn_ar_hk416_view', 't6_wpn_ar_hk416_world', 't6_attach_mag_hk416_view', 't6_attach_mag_hk416_world']
    for stock_name, out_name in (('t6_attach_fastmag_hk416_view', 't6_attach_fastmag_hk416_view'),
                                 ('t6_attach_fastmag_hk416_world', 't6_attach_fastmag_hk416_world'),
                                 ('t6_attach_mag_hk416_view', 'bszm_extmag_view'),
                                 ('t6_attach_mag_hk416_world', 'bszm_extmag_world')):
        recolour_stock(stock_name, out_name, raw)
        models.append(out_name)
    aus = au_edits(raw)
    for n, ch in aus.items():
        log('attachmentunique %s: %d fields changed (%s)' % (n, len(ch), ', '.join(ch[:8]) + (' ...' if len(ch) > 8 else '')))
    # ADS in / out re-targeted onto the scope axis (tools/make_ads.py), replaced by name
    xa_src = os.path.join(WORK, 'xanim' if VARIANT == 'std' else 'xanim_rds')
    xanims = sorted(os.listdir(xa_src))
    os.makedirs(os.path.join(raw, 'xanim'))
    for n in xanims:
        shutil.copyfile(os.path.join(xa_src, n), os.path.join(raw, 'xanim', n))
    own_mats = sorted(set(v for v in matnames.values() if v not in stock_refs)) + icon_mats
    lines = ['image,%s' % n for n in images]
    lines += ['material,%s' % n for n in own_mats]
    lines += ['xmodel,%s' % n for n in models]
    lines += ['attachmentunique,%s' % n for n in aus]
    lines += ['xanim,%s' % n for n in xanims]
    # everything that is not ours must stay a reference (OAT-built images carry no pixels: packing a stock image
    # would blank it for every weapon; a packed stock xmodel / material would shadow the original)
    ours = {('image', n) for n in images} | {('material', n) for n in own_mats} | {('xmodel', n) for n in models} | \
           {('attachmentunique', n) for n in aus} | {('xanim', n) for n in xanims}
    refs = []
    for _ in range(6):
        ff, out = link(BUILD, refs + lines)
        r = subprocess.run([os.path.join(OAT, 'Unlinker.exe'), '--list', ff], capture_output=True, text=True,
                           errors='replace')
        listed = [l.strip() for l in r.stdout.splitlines() if re.match(r'^[a-z_0-9]+, ', l.strip())]
        packed = [(l.split(', ', 1)[0], l.split(', ', 1)[1]) for l in listed if not l.split(', ', 1)[1].startswith(',')]
        foreign = ['%s,,%s' % (t, n) for t, n in packed if (t, n) not in ours]
        if not foreign:
            break
        log('stock assets -> references:', ', '.join(foreign))
        refs += foreign
    else:
        raise SystemExit('stock assets still packed')
    iwd = os.path.join(BUILD, 'zone_out', MOD, 'mod.iwd')
    log('mod.ff %d bytes, mod.iwd %d bytes' % (os.path.getsize(ff), os.path.getsize(iwd) if os.path.isfile(iwd) else -1))
    log('packed: ' + ', '.join('%s %s' % p for p in packed))
    names = {os.path.splitext(os.path.basename(n))[0] for n in zipfile.ZipFile(iwd).namelist()}
    miss = [n for t, n in packed if t == 'image' and n not in names]
    if miss:
        raise SystemExit('images without pixels in mod.iwd: %s' % miss)
    # read back
    rb = os.path.join(BUILD, 'readback')
    subprocess.run([os.path.join(OAT, 'Unlinker.exe'), '--include-assets', 'xmodel,attachmentunique,xanim', '--model-format',
                    'GLB', '-o', rb, ff], capture_output=True, text=True, errors='replace')
    for n in models:
        p = os.path.join(rb, 'model_export', n + '_lod0.glb')
        if not os.path.isfile(p):
            raise SystemExit('readback: %s missing' % n)
        g = glb_json(p)
        nv = sum(g['accessors'][pr['attributes']['POSITION']]['count'] for m in g['meshes'] for pr in m['primitives'])
        fl = [[round(c, 3) for c in x.get('translation', [])] for x in g['nodes'] if x.get('name') == 'tag_flash']
        xj = json.load(open(os.path.join(rb, 'xmodel', n + '.json'), encoding='utf-8'))
        log('readback %-32s %6d verts, lods %d, root %s, tag_flash %s, joints %s, materials %s' % (
            n, nv, len(xj['lods']), xj.get('rootBoneName'), fl,
            [g['nodes'][j]['name'] for s in g.get('skins', []) for j in s['joints']],
            [m.get('name') for m in g['materials']]))
    for n, ch in aus.items():
        s = open(os.path.join(rb, 'attachmentunique', n), encoding='latin-1').read().split('\\')
        got = dict(zip(s[1::2], s[2::2]))
        s = open(os.path.join(raw, 'attachmentunique', n), encoding='latin-1').read().split('\\')
        want = dict(zip(s[1::2], s[2::2]))
        bad = [k for k in want if got.get(k) != want[k] and not _same_num(got.get(k), want[k])]
        log('readback %-28s %s' % (n, 'OK' if not bad else 'DIFF %s' % [(k, want[k], got.get(k)) for k in bad[:6]]))
        if bad:
            raise SystemExit('attachmentunique readback mismatch')
    sys.path.insert(0, os.path.join(paths.TOOLS, 'AnimForge'))
    import xanim as XA
    for n in xanims:
        a, b = XA.read(os.path.join(xa_src, n)), XA.read(os.path.join(rb, 'xanim', n))
        d = max(abs(p[k] - q[k]) for p, q in zip(a.trans['tag_torso'], b.trans['tag_torso']) for k in range(3))
        log('readback %-28s frames %d, tag_torso max diff %.4f, ADS end %s' % (
            n, b.frames, d, [round(x, 3) for x in b.trans['tag_torso'][-1 if n.endswith('_up') else 0]]))
        if b.frames != a.frames or d > 0.01:
            raise SystemExit('xanim readback mismatch')
    if install:
        import charpack
        if charpack.game_running():
            raise SystemExit('game is running: close Plutonium first')
        dst = os.path.join(GAME, 'storage', 't6', 'mods', MOD)
        os.makedirs(dst, exist_ok=True)
        shutil.copyfile(ff, os.path.join(dst, 'mod.ff'))
        shutil.copyfile(iwd, os.path.join(dst, 'mod.iwd'))
        json.dump({'name': MOD, 'author': 'BaishaM27', 'version': '1.0',
                   'description': 'M27 skin: Snowbreak wp05a skin06 White Veil Sonata%s (personal use only)'
                   % (' + recoloured reflex sight' if VARIANT == 'rds' else '')},
                  open(os.path.join(dst, 'mod.json'), 'w', encoding='utf-8'), ensure_ascii=False)
        log('installed ->', dst)


def _same_num(a, b):
    try:
        return abs(float(a) - float(b)) < 1e-3
    except (TypeError, ValueError):
        return False


if __name__ == '__main__':
    main()
