"""Snowbreak 'Qianxue Suqing' (wp09a skin01) gatling as a skin for the BO2 death machine (minigun_mp).

python -I build.py [--install]

Inputs (made in Blender, see CLAUDE.md "千雪诉情 -> 死亡机器皮肤"):
  work/geom_view.json, work/geom_world.json  {material: [[v0, v1, v2], ...]}, v = [x y z nx ny nz u v bone]
    positions in COD inches: view = j_gun space of t6_wpn_minigun_view, world = tag_weapon space of
    t6_wpn_minigun_world; uv = Blender uv (v up).
Output: build/zone_out/mp_qxsq_dm/mod.ff + mod.iwd. The two stock xmodels are replaced by name (same skeleton as
stock, tag_flash moved to the new muzzle centre), so the weapon assets stay untouched.
"""
import base64, json, math, os, shutil, struct, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import paths

GAME = paths.GAME
OAT = paths.OAT
sys.path.insert(0, os.path.join(paths.TOOLS, 'CharForge'))
import charforge as CF  # noqa: E402

MOD = 'mp_qxsq_dm'
MG = os.path.join(GAME, '素材', 'Gatling', 'bo2', 'minigun')
SNOW = os.path.join(GAME, '素材', 'Gatling', 'snow', 'orig', 'Game', 'Content', 'Characters', 'Weapon', 'wp09a_skin01')
BO2_COL = os.path.join(MG, 'images', '~-gmtl_t6_wpn_minigun_col.dds')
WORK = os.path.join(HERE, 'work')
BUILD = os.path.join(HERE, 'build')
# new muzzle centre (COD inches): view = j_gun space, world = tag_weapon space
FLASH = {'view': (26.22, 0.0, 2.83), 'world': (34.40, -0.008, -6.92)}
MODELS = {'view': ('t6_wpn_minigun_view', 'j_gun'), 'world': ('t6_wpn_minigun_world', 'tag_weapon')}
# handle colours (sRGB) = medians of the Snowbreak texture's white / blue (as the Blender preview)
HANDLE = {'qxsq_hwhite': (0.808, 0.831, 0.871), 'qxsq_hblue': (0.212, 0.404, 0.698)}


def log(*a):
    print(*a, flush=True)


# ---------------------------------------------------------------- images

def snow_images(img_dir):
    """colour / normal / spec+gloss per Snowbreak texture set. _r: R = roughness, G = metal (UE MaterialMap)."""
    from PIL import Image
    out = {}
    for key, stem, alpha in (('body', 'wp09a_askin01', False),
                             ('mag','wp09a_magazineskin01', False), ('grip', 'wp09a_gripskin01', False)):
        d = Image.open(os.path.join(SNOW, stem + '_d.png')).convert('RGBA')
        c_asset = '~-gqxsq_%s_c' % key
        save(img_dir, c_asset, d if alpha else d.convert('RGB'), 'DXT5' if alpha else 'DXT1')
        n_asset = 'qxsq_%s_n' % stem.split('_')[1]
        if not os.path.isfile(os.path.join(img_dir, n_asset + '.dds')):
            n = Image.open(os.path.join(SNOW, stem + '_n.png')).convert('RGB')
            curl = CF.normal_curl(n)
            if curl < 0:
                r, g, b = n.split()
                n = Image.merge('RGB', (r, g.point(lambda v: 255 - v), b))
            log('normal %s curl %+.2f %s' % (stem, curl, 'flip green' if curl < 0 else ''))
            save(img_dir, n_asset, n, 'BC5')
        s_asset = '~~-gqxsq_%s_s' % stem.split('_')[1]
        if not os.path.isfile(os.path.join(img_dir, s_asset + '.dds')):
            r = Image.open(os.path.join(SNOW, stem + '_r.png')).convert('RGBA')
            R, G = r.getchannel('R'), r.getchannel('G')
            lvl = G.point(lambda v: int(30 + v * 0.5))          # metal -> stronger specular
            gloss = R.point(lambda v: int(20 + (255 - v) * 0.75))  # smooth -> glossier
            save(img_dir, s_asset, Image.merge('RGBA', (lvl, lvl, lvl, gloss)), 'DXT5')
        out[key] = {'color': c_asset, 'normal': n_asset, 'spec': s_asset}
    out['white_ao'] = 'qxsq_white_ao'
    save(img_dir, out['white_ao'], Image.new('RGB', (16, 16), (255, 255, 255)), 'DXT1')
    return out


def handle_images(img_dir):
    """BO2 minigun colour atlas tinted like the Blender preview: base(lin) * maprange(lum, .02-.12 -> .7-1.15)."""
    from PIL import Image
    src = Image.open(BO2_COL).convert('RGB')
    s2l = [((c / 255) / 12.92 if c / 255 <= 0.04045 else ((c / 255 + 0.055) / 1.055) ** 2.4) for c in range(256)]

    def l2s(x):
        x = max(0.0, min(1.0, x))
        return int(round(255 * (x * 12.92 if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055)))
    rgb = list(src.getdata())
    out = {}
    for name, srgb in HANDLE.items():
        base = [s2l[int(round(c * 255))] for c in srgb]
        px = []
        for r, g, b in rgb:
            L = 0.2126 * s2l[r] + 0.7152 * s2l[g] + 0.0722 * s2l[b]
            f = 0.7 + (min(max(L, 0.02), 0.12) - 0.02) / 0.10 * 0.45
            px.append((l2s(base[0] * f), l2s(base[1] * f), l2s(base[2] * f)))
        im = Image.new('RGB', src.size)
        im.putdata(px)
        asset = '~-gqxsq_%s_c' % name.split('_')[1]
        save(img_dir, asset, im, 'DXT1')
        out[name] = asset
    return out


def save(img_dir, asset, img, fmt):
    open(os.path.join(img_dir, asset + '.dds'), 'wb').write(CF.dds_with_mips(img, fmt))


def to_iwi(img_dir):
    dds = sorted(os.path.join(img_dir, f) for f in os.listdir(img_dir) if f.endswith('.dds'))
    r = subprocess.run([os.path.join(OAT, 'ImageConverter.exe'), '--t6'] + dds, capture_output=True, text=True,
                       errors='replace')
    for q in dds:
        if not os.path.isfile(q[:-4] + '.iwi'):
            raise SystemExit('ImageConverter failed for %s\n%s' % (q, r.stdout + r.stderr))
        os.remove(q)
    return sorted(f[:-4] for f in os.listdir(img_dir) if f.endswith('.iwi'))


# ---------------------------------------------------------------- killstreak icons

ICON_DIR = os.path.join(HERE, 'icons')                    # make_icons.py output (Blender render, same framing)
ICON_STOCK = os.path.join(paths.MATERIAL, 'Gatling', 'dm_icon', 'raw', 'materials')   # stock dump made from your own game
# image -> the stock materials that show it (see 素材\Gatling\dm_icon\REPORT.md); same-name image + material in
# mod.ff + pixels in mod.iwd, as the calling-card test (CLAUDE.md 6c)
ICONS = {'ks_menu_minigun_256': ['hud_ks_minigun_big', 'hud_ks_minigun_256'],   # earned popup (+ laser scan fx)
         'ks_menu_minigun_menu': ['hud_ks_minigun_menu'],                       # create-a-class streak tile
         'ks_menu_minigun_64': ['hud_ks_minigun'],                              # HUD / dpad streak icon
         'dmachine_drop': ['hud_ks_minigun_drop']}                              # care package holding it


def icon_assets(img_dir, mat_dir):
    """single-level DXT5 (stock: 1 mip, mipMap disabled), stock material json copied unchanged"""
    from PIL import Image
    os.makedirs(mat_dir, exist_ok=True)
    mats = []
    for img, ms in ICONS.items():
        im = Image.open(os.path.join(ICON_DIR, img + '.png')).convert('RGBA')
        im.save(os.path.join(img_dir, img + '.dds'), 'DDS', pixel_format='DXT5')
        for m in ms:
            shutil.copyfile(os.path.join(ICON_STOCK, m + '.json'), os.path.join(mat_dir, m + '.json'))
            mats.append(m)
    return mats


# ---------------------------------------------------------------- materials

def write_materials(mat_dir, snow, handles):
    os.makedirs(mat_dir, exist_ok=True)
    stock = json.load(open(os.path.join(MG, 'materials', 'mc', 'mtl_t6_wpn_minigun.json'), encoding='utf-8'))
    # opaque Snowbreak parts: the stock weapon material (weapon techset mc_lit_sm_r0c0n0s0o0, weapon thermal),
    # own colour / normal / spec, white occlusion, double-sided (the Snowbreak materials are TwoSided)
    opaque = json.loads(json.dumps(stock))
    for sb in opaque['stateBits']:
        sb['cullFace'] = 'none'
    # muzzle section (UE BLEND_Translucent): opaque too. v1 used the riot-shield glass (translucent, no depth
    # write, double-sided) and in game the back faces showed through the front (user, 2026-11-14).
    names = {}
    for mname, key, tpl in (('qxsq_body', 'body', opaque), ('qxsq_body_glass', 'body', opaque),
                            ('qxsq_mag', 'mag', opaque), ('qxsq_grip', 'grip', opaque)):
        m = json.loads(json.dumps(tpl))
        img = {'specularMap': snow[key]['spec'], 'normalMap': snow[key]['normal'], 'colorMap': snow[key]['color'],
               'occlusionMap': snow['white_ao']}
        for t in m['textures']:
            if t['semantic'] in img:
                t['image'] = img[t['semantic']]
        names[mname] = 'mc/mtl_' + mname
        json.dump(m, open(os.path.join(mat_dir, 'mtl_%s.json' % mname), 'w', encoding='utf-8'), indent=4)
    for mname, asset in handles.items():         # the copied side handles: stock material, tinted colour map
        m = json.loads(json.dumps(stock))
        for t in m['textures']:
            if t['semantic'] == 'colorMap':
                t['image'] = asset
        names[mname] = 'mc/mtl_' + mname
        json.dump(m, open(os.path.join(mat_dir, 'mtl_%s.json' % mname), 'w', encoding='utf-8'), indent=4)
    return names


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


def build_gltf(kind, geom, matnames, out_path):
    stock_path = os.path.join(MG, 'model_export', '%s_lod0.gltf' % MODELS[kind][0])
    st = json.load(open(stock_path, encoding='utf-8'))
    nodes = st['nodes']
    skin = st['skins'][0]
    joints = skin['joints']
    jname = [nodes[j]['name'] for j in joints]
    skel = [i for i, n in enumerate(nodes) if n.get('name', '').endswith('_skel')][0]
    # move tag_flash (local translation is in the parent's COD frame)
    fi = [i for i, n in enumerate(nodes) if n.get('name') == 'tag_flash'][0]
    nodes[fi]['translation'] = list(FLASH[kind])
    # world matrices of the joints (glTF space) -> inverse bind matrices
    parent = {c: i for i, n in enumerate(nodes) for c in n.get('children', [])}
    W = {}

    def world(i):
        if i not in W:
            n = nodes[i]
            L = mat4(n.get('translation', [0, 0, 0]), n.get('rotation', [0, 0, 0, 1]))
            W[i] = mm(world(parent[i]), L) if i in parent else L
        return W[i]
    ibm = [inv_rigid(world(j)) for j in joints]
    bone_ix = {n: k for k, n in enumerate(jname)}
    # buffers
    blob = bytearray()
    views, accs, meshes, new_nodes, mats = [], [], [], [], []

    def add(data, target=None):
        while len(blob) % 4:
            blob.append(0)
        off = len(blob)
        blob.extend(data)
        v = {'buffer': 0, 'byteOffset': off, 'byteLength': len(data)}
        if target:
            v['target'] = target
        views.append(v)
        return len(views) - 1

    def acc(view, ctype, count, typ, **kw):
        a = {'bufferView': view, 'componentType': ctype, 'count': count, 'type': typ}
        a.update(kw)
        accs.append(a)
        return len(accs) - 1
    ibm_flat = b''.join(struct.pack('<16f', *[m[r][c] for c in range(4) for r in range(4)]) for m in ibm)
    ibm_acc = acc(add(ibm_flat), 5126, len(ibm), 'MAT4')
    prims = []
    total_v = 0
    for mi, (mname, tris) in enumerate(sorted(geom.items())):
        mats.append({'name': matnames[mname]})
        index, verts, idx = {}, [], []
        for tri in tris:
            for v in tri:
                x, y, z, nx, ny, nz, u, vv, bone = v
                key = (x, y, z, nx, ny, nz, u, vv, bone)
                if key not in index:
                    index[key] = len(verts)
                    verts.append(key)
                idx.append(index[key])
        total_v += len(verts)
        # COD (x fwd, y left, z up) -> glTF (x, z, -y); uv v flipped
        P = [(v[0], v[2], -v[1]) for v in verts]
        N = [(v[3], v[5], -v[4]) for v in verts]
        pos = acc(add(b''.join(struct.pack('<3f', *p) for p in P), 34962), 5126, len(P), 'VEC3',
                  min=[min(p[k] for p in P) for k in range(3)], max=[max(p[k] for p in P) for k in range(3)])
        nor = acc(add(b''.join(struct.pack('<3f', *n) for n in N), 34962), 5126, len(N), 'VEC3')
        tex = acc(add(b''.join(struct.pack('<2f', v[6], 1.0 - v[7]) for v in verts), 34962), 5126, len(verts), 'VEC2')
        jo = acc(add(b''.join(struct.pack('<4B', bone_ix[v[8]], 0, 0, 0) for v in verts), 34962), 5121, len(verts),
                 'VEC4')
        we = acc(add(b''.join(struct.pack('<4f', 1, 0, 0, 0) for v in verts), 34962), 5126, len(verts), 'VEC4')
        ix = acc(add(struct.pack('<%dI' % len(idx), *idx), 34963), 5125, len(idx), 'SCALAR')
        meshes.append({'name': 'surf%d' % mi, 'primitives': [{'attributes': {'POSITION': pos, 'NORMAL': nor,
                       'TEXCOORD_0': tex, 'JOINTS_0': jo, 'WEIGHTS_0': we}, 'indices': ix, 'material': mi}]})
    # node list: joints (unchanged indices 0..), then mesh nodes, then the skeleton node
    keep = [i for i in range(len(nodes)) if 'mesh' not in nodes[i] and i != skel]
    remap = {old: new for new, old in enumerate(keep)}
    out_nodes = []
    for i in keep:
        n = dict(nodes[i])
        if 'children' in n:
            n['children'] = [remap[c] for c in n['children']]
        out_nodes.append(n)
    mesh_nodes = []
    for k in range(len(meshes)):
        out_nodes.append({'name': 'surf%d' % k, 'mesh': k, 'skin': 0})
        mesh_nodes.append(len(out_nodes) - 1)
    root_joint = remap[joints[0]] if joints[0] in remap else 0
    out_nodes.append({'name': nodes[skel]['name'], 'children': mesh_nodes + [root_joint]})
    g = {'asset': st.get('asset', {'version': '2.0'}),'scene': 0, 'scenes': [{'nodes': [len(out_nodes) - 1]}], 'nodes': out_nodes,
         'meshes': meshes, 'materials': mats, 'accessors': accs, 'bufferViews': views,
         'skins': [{'joints': [remap[j] for j in joints], 'inverseBindMatrices': ibm_acc}],
         'buffers': [{'byteLength': len(blob),
                      'uri': 'data:application/octet-stream;base64,' + base64.b64encode(bytes(blob)).decode()}]}
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    json.dump(g, open(out_path, 'w', encoding='utf-8'))
    log('%s: %d materials, %d verts, %d tris' % (os.path.basename(out_path), len(meshes), total_v,
                                                  sum(len(t) for t in geom.values())))
    return total_v


def write_xmodel(kind, raw):
    name = MODELS[kind][0]
    x = json.load(open(os.path.join(MG, 'xmodel', name + '.json'), encoding='utf-8'))
    dist = x['lods'][-1]['distance'] if kind == 'world' else x['lods'][0]['distance']
    x['lods'] = [{'distance': dist, 'file': 'model_export/%s_lod0.gltf' % name}]
    os.makedirs(os.path.join(raw, 'xmodel'), exist_ok=True)
    json.dump(x, open(os.path.join(raw, 'xmodel', name + '.json'), 'w', encoding='utf-8'), indent=4)


# ---------------------------------------------------------------- link

def link(raw_root, zone_lines):
    import re
    zs = os.path.join(raw_root, 'zone_source')
    os.makedirs(zs, exist_ok=True)
    refs = []
    miss = re.compile(r'Missing asset "([^"]+)" of type "([^"]+)"|Could not find [^"]*"([^"]+)"')
    for attempt in range(40):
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


def main():
    install = '--install' in sys.argv
    if os.path.isdir(BUILD):
        shutil.rmtree(BUILD)
    raw = os.path.join(BUILD, 'raw')
    img_dir = os.path.join(raw, 'images')
    os.makedirs(img_dir)
    snow = snow_images(img_dir)
    handles = handle_images(img_dir)
    icon_mats = icon_assets(img_dir, os.path.join(raw, 'materials'))
    images = to_iwi(img_dir)
    matnames = write_materials(os.path.join(raw, 'materials', 'mc'), snow, handles)
    matnames.update({m: m for m in icon_mats})
    for kind in ('view', 'world'):
        geom = json.load(open(os.path.join(WORK, 'geom_%s.json' % kind), encoding='utf-8'))
        build_gltf(kind, geom, matnames, os.path.join(raw, 'model_export', '%s_lod0.gltf' % MODELS[kind][0]))
        write_xmodel(kind, raw)
    lines = ['image,%s' % n for n in images]
    lines += ['material,%s' % n for n in sorted(matnames.values())]
    lines += ['xmodel,%s' % MODELS[k][0] for k in ('view', 'world')]
    # Stock images / materials pulled in through the copied stock handle material must stay references:
    # OAT-built T6 images carry no pixels (they come from mod.iwd), so packing e.g. weapon_camo_neutral would
    # blank it for every weapon. Relink until everything packed is ours.
    ours = set(images) | set(matnames.values()) | {MODELS[k][0] for k in MODELS}
    refs = []
    for _ in range(5):
        ff, out = link(BUILD, refs + lines)
        r = subprocess.run([os.path.join(OAT, 'Unlinker.exe'), '--list', ff], capture_output=True, text=True,
                           errors='replace')
        listed = [l.strip() for l in r.stdout.splitlines() if ', ' in l]
        packed = [(l.split(', ', 1)[0], l.split(', ', 1)[1]) for l in listed if not l.split(', ', 1)[1].startswith(',')]
        foreign = ['%s,,%s' % (t, n) for t, n in packed if t in ('image', 'material', 'xmodel') and n not in ours]
        if not foreign:
            break
        log('stock assets -> references:', ', '.join(foreign))
        refs += foreign
    else:
        raise SystemExit('stock assets still packed')
    iwd = os.path.join(BUILD, "zone_out", MOD, "mod.iwd")
    log('mod.ff %d bytes, mod.iwd %d bytes' % (os.path.getsize(ff), os.path.getsize(iwd) if os.path.isfile(iwd) else -1))
    log('\n'.join(listed))
    # read back: the two xmodels must be ours (vertex counts) and every packed image must be in mod.iwd
    import zipfile
    names = {os.path.splitext(os.path.basename(n))[0] for n in zipfile.ZipFile(iwd).namelist()}
    miss = [n for t, n in packed if t == 'image' and n not in names]
    if miss:
        raise SystemExit('images without pixels in mod.iwd: %s' % miss)
    rb = os.path.join(BUILD, 'readback')
    subprocess.run([os.path.join(OAT, 'Unlinker.exe'), '--include-assets', 'xmodel', '-o', rb, ff],
                   capture_output=True, text=True, errors='replace')
    for k in MODELS:
        p = os.path.join(rb, 'model_export', MODELS[k][0] + '_lod0.glb')
        g = None
        if os.path.isfile(p):
            b = open(p, 'rb').read()
            g = json.loads(b[20:20 + struct.unpack_from('<I', b, 12)[0]])
        nv = sum(g['accessors'][pr['attributes']['POSITION']]['count'] for m in g['meshes'] for pr in m['primitives']) if g else -1
        fl = [n.get('translation') for n in g['nodes'] if n.get('name') == 'tag_flash'] if g else None
        log('readback %s: %d verts, tag_flash %s, materials %s' % (MODELS[k][0], nv, fl,
                                                               [m.get('name') for m in g['materials']] if g else None))
    if install:
        import charpack
        if charpack.game_running():
            raise SystemExit('game is running: close Plutonium first')
        dst = os.path.join(GAME, 'storage', 't6', 'mods', MOD)
        os.makedirs(dst, exist_ok=True)
        shutil.copyfile(ff, os.path.join(dst, 'mod.ff'))
        shutil.copyfile(iwd, os.path.join(dst, 'mod.iwd'))
        json.dump({'name': MOD, 'author': 'QxsqDM', 'version': '1.0',
                   'description': 'Death machine skin: Snowbreak wp09a skin01 (personal use only)'},
                  open(os.path.join(dst, 'mod.json'), 'w', encoding='utf-8'), ensure_ascii=False)
        log('installed ->', dst)


if __name__ == '__main__':
    main()
