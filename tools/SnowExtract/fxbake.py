"""Static bake of Snowbreak character VFX materials (lv2_fx* / lv2_prop*) into plain RGBA textures.

The game draws these parts (lv2 skirt/boots/tail/props ...) with an unlit translucent VFX master
material: a channel-packed mask x two noise textures -> value -> row of a gradient atlas (HDR colour + alpha),
opacity x vertex colour R. There is no colour texture, so CharForge used to give them a grey slab.

This evaluates that graph once (time 0, no panning, no fresnel/dissolve/WPO) per texel of UV0, tone-maps the HDR
colour and writes <char_dir>/fx/<material>.png (RGBA 512) + fx/fxbake.json (parameters used) + fx/sheet.png.
The parameter meaning (Refine = power, add, multiply; ColorCurveIndex = 0-based row) is read from the material
instances, the master graph itself is not available -> an approximation, compare with the game.

    python -I fxbake.py <char_dir> [--size 512] [--exposure 0.6] [--white 0.05] [--alpha curve|value]
                        [--only lv2_fx01,lv2_fx03]
--white: HDR highlights go toward white (0 = pure per-channel, first version). --alpha value = first version
(opacity also x the noise value; in game far too thin). Defaults since 2026-11-12 v2: white 0.05, alpha curve.
v3 (2026-11-12): UV distortion by the n1/n2 noises (--no-distort = v2), bilinear sampling, default --alpha soft
(opacity = curve alpha x vertex R x smoothstep(0.02, --soft 0.3, value)).

<char_dir> is an extraction folder (cards/skins layout: orig/Game/Content/..., pmx/). Missing gradient curves are
exported with se.py into orig/Game/Content/Effects/03Textures/ColorCurve/.
"""
import glob, json, math, os, struct, subprocess, sys

SE = os.path.dirname(os.path.abspath(__file__))


# ---------------------------------------------------------------- glb
def read_glb(path):
    b = open(path, 'rb').read()
    n = struct.unpack('<I', b[12:16])[0]
    j = json.loads(b[20:20 + n])
    off = 20 + n + 8
    CT = {5126: 'f', 5123: 'H', 5121: 'B', 5125: 'I'}
    NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}

    def acc(i):
        a = j['accessors'][i]
        bv = j['bufferViews'][a['bufferView']]
        f = CT[a['componentType']]
        nc = NC[a['type']]
        sz = struct.calcsize(f)
        o = off + bv.get('byteOffset', 0) + a.get('byteOffset', 0)
        st = bv.get('byteStride', sz * nc)
        norm = a.get('normalized')
        out = []
        for k in range(a['count']):
            v = struct.unpack_from('<%d%s' % (nc, f), b, o + k * st)
            if norm:
                v = tuple(x / (255. if f == 'B' else 65535.) for x in v)
            out.append(v)
        return out

    prims = {}
    for m in j['meshes']:
        for p in m['primitives']:
            if p.get('material') is None:
                continue
            name = j['materials'][p['material']]['name']
            a = p['attributes']
            col = a.get('_UE_COLOR_0', a.get('COLOR_0'))
            idx = [i[0] for i in acc(p['indices'])]
            prims[name] = {'uv': acc(a['TEXCOORD_0']),
                           'col': acc(col) if col is not None else None,
                           'tris': [idx[k:k + 3] for k in range(0, len(idx), 3)]}
    return prims


# ---------------------------------------------------------------- curves
def load_curves(orig, names):
    """{curve asset name: [(times, values) per R,G,B,A]}; exports missing ones with se.py."""
    cdir = os.path.join(orig, 'Game', 'Content', 'Effects', '03Textures', 'ColorCurve')
    os.makedirs(cdir, exist_ok=True)
    missing = [n for n in names if not os.path.isfile(os.path.join(cdir, n + '.json'))]
    if missing:
        tmp = os.path.join(cdir, '_se')
        rx = r'ColorCurve/(%s)\b' % '|'.join(missing)
        r = subprocess.run([sys.executable, '-I', os.path.join(SE, 'se.py'), 'json', rx, tmp],
                           capture_output=True, text=True, encoding='utf-8', errors='replace')
        for f in glob.glob(os.path.join(tmp, '*.json')):
            stem = os.path.basename(f)[:-5].split('ColorCurve_', 1)[-1]
            os.replace(f, os.path.join(cdir, stem + '.json'))
        if os.path.isdir(tmp):
            os.rmdir(tmp)
        still = [n for n in names if not os.path.isfile(os.path.join(cdir, n + '.json'))]
        if still:
            raise SystemExit('could not export curves %s\n%s' % (still, r.stdout[-2000:] + r.stderr[-2000:]))
    out = {}
    for n in names:
        d = json.load(open(os.path.join(cdir, n + '.json'), encoding='utf-8'))
        o = d[0] if isinstance(d, list) else d
        fc = o.get('FloatCurves') or o.get('Properties', {}).get('FloatCurves')
        out[n] = [([k['Time'] for k in c['Keys']], [k['Value'] for k in c['Keys']]) for c in fc]
    return out


def curve_eval(c, t):
    ts, vs = c
    if not ts:
        return 0.0
    if t <= ts[0]:
        return vs[0]
    if t >= ts[-1]:
        return vs[-1]
    for i in range(1, len(ts)):
        if t <= ts[i]:
            f = (t - ts[i - 1]) / max(1e-9, ts[i] - ts[i - 1])
            return vs[i - 1] + (vs[i] - vs[i - 1]) * f
    return vs[-1]


def atlas_rows(orig, atlas_obj_path):
    """GradientCurves of a CurveLinearColorAtlas -> list of curve names (0-based row)."""
    stem = atlas_obj_path.split('/')[-1].split('.')[0]
    cdir = os.path.join(orig, 'Game', 'Content', 'Effects', '03Textures', 'ColorCurve')
    p = os.path.join(cdir, stem + '.json')
    if not os.path.isfile(p):
        load_curves(orig, [stem])
    d = json.load(open(p, encoding='utf-8'))
    o = d[0] if isinstance(d, list) else d
    gc = o.get('GradientCurves') or o.get('Properties', {}).get('GradientCurves')
    return [g['ObjectName'].split("'")[1] for g in gc]


# ---------------------------------------------------------------- textures
class Tex:
    def __init__(self, path):
        from PIL import Image
        im = Image.open(path).convert('RGBA')
        self.w, self.h = im.size
        self.px = list(im.getdata())

    def sample(self, u, v, ch):
        """bilinear, wrap; ch = (r,g,b,a) weights"""
        fx, fy = u * self.w - 0.5, v * self.h - 0.5
        x0, y0 = int(math.floor(fx)), int(math.floor(fy))
        tx, ty = fx - x0, fy - y0
        acc = 0.0
        for dy, wy in ((0, 1 - ty), (1, ty)):
            row = ((y0 + dy) % self.h) * self.w
            for dx, wx in ((0, 1 - tx), (1, tx)):
                p = self.px[row + (x0 + dx) % self.w]
                acc += wx * wy * (p[0] * ch[0] + p[1] * ch[1] + p[2] * ch[2] + p[3] * ch[3])
        return acc / 255.0


def rgba(c, key, default):
    v = c.get(key)
    return (v['R'], v['G'], v['B'], v['A']) if v else default


def refine(x, r):
    """Refine_* = (power, add, multiply)"""
    x = max(0.0, min(1.0, x))
    return max(0.0, min(1.0, (x ** r[0]) * r[2] + r[1]))


def uv_xform(u, v, sr, op):
    """ScaleAndRotate (scale u, scale v, rotation deg) + OffsetAndPanner (offset u, offset v; panner ignored)"""
    u, v = u * sr[0], v * sr[1]
    if sr[2]:
        a = math.radians(sr[2])
        u, v = u * math.cos(a) - v * math.sin(a), u * math.sin(a) + v * math.cos(a)
    return u + op[0], v + op[1]


# ---------------------------------------------------------------- raster of vertex colour R in UV0 space
def raster_vertex_r(prim, size, chan=0):
    cov = [None] * (size * size)
    uv, col = prim['uv'], prim['col']
    for t in prim['tris']:
        (u0, v0), (u1, v1), (u2, v2) = (uv[i][:2] for i in t)
        r0, r1, r2 = (col[i][chan] if col else 1.0 for i in t)
        x0, y0, x1, y1, x2, y2 = (u0 * size, v0 * size, u1 * size, v1 * size, u2 * size, v2 * size)
        den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(den) < 1e-12:
            continue
        xa, xb = max(0, int(min(x0, x1, x2))), min(size - 1, int(max(x0, x1, x2)) + 1)
        ya, yb = max(0, int(min(y0, y1, y2))), min(size - 1, int(max(y0, y1, y2)) + 1)
        for py in range(ya, yb + 1):
            cy = py + 0.5
            for px in range(xa, xb + 1):
                cx = px + 0.5
                a = ((y1 - y2) * (cx - x2) + (x2 - x1) * (cy - y2)) / den
                b = ((y2 - y0) * (cx - x2) + (x0 - x2) * (cy - y2)) / den
                c = 1 - a - b
                if a < -1e-4 or b < -1e-4 or c < -1e-4:
                    continue
                r = a * r0 + b * r1 + c * r2
                k = py * size + px
                if cov[k] is None or r > cov[k]:
                    cov[k] = r
    # dilate 6 texels so mips / bilinear filtering at island borders do not pull in garbage
    for _ in range(6):
        new = cov[:]
        for k in range(size * size):
            if cov[k] is None:
                y, x = divmod(k, size)
                nb = [cov[j] for j in (k - 1 if x else -1, k + 1 if x < size - 1 else -1,
                                       k - size, k + size) if 0 <= j < size * size and cov[j] is not None]
                if nb:
                    new[k] = max(nb)
        cov = new
    return cov


# ---------------------------------------------------------------- bake
def tonemap(c, exposure):
    return 1.0 - math.exp(-max(0.0, c) * exposure)


def hdr_rgb(rgb, exposure, white):
    """UE's filmic tonemapper + bloom push very bright colours toward white (R 50, G 0 reads pale pink, not
    magenta). Approximation: blend each channel toward the brightest one by 1-exp(-max*white), then tone-map."""
    m = max(rgb)
    s = 1.0 - math.exp(-max(0.0, m) * white) if white > 0 else 0.0
    return [tonemap(c + (m - c) * s, exposure) for c in rgb]


def to_srgb(x):
    x = max(0.0, min(1.0, x))
    return x * 12.92 if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055


def bake(inst, prim, tex_root, rows, curves, size, exposure, white=0.0, alpha_mode='curve', distort=True,
         soft_hi=0.3, vscale=1.0, wmix=1.0):
    from PIL import Image
    T, C, S = inst['Textures'], inst['Colors'], inst.get('Scalars', {})
    translucent = bool(inst.get('IsTranslucent'))

    def tex(param):
        t = T.get(param)
        if not t:
            return None
        rel = t['ObjectPath'].split('.')[0]
        p = os.path.join(tex_root, rel.replace('/', os.sep) + '.png')
        return Tex(p) if os.path.isfile(p) else None

    mask, mask2 = (tex('MaskNoiseTex') if S.get('UseMaskTex') else None), None
    if S.get('UseMaskTex2'):
        mask2 = mask  # fx07: second channel of the same mask texture
    t1 = tex('MainTex1') if S.get('UseMainTex1') else None
    t2 = tex('Main2Tex') if S.get('UseMainTex2') else None
    one = (1.0, 1.0, 1.0, 1.0)
    p = {
        'm': (rgba(C, 'Channel_m', (1, 0, 0, 0)), rgba(C, 'Refine_m', (1, 0, 1, 0)),
              rgba(C, 'ScaleAndRotate_m', (1, 1, 0, 0)), rgba(C, 'OffsetAndPanner_m', (0, 0, 0, 0))),
        'm2': (rgba(C, 'Channel_m2', (0, 1, 0, 0)), rgba(C, 'Refine_m2', (1, 0, 1, 0)),
               rgba(C, 'ScaleAndRotate_m2', (1, 1, 0, 0)), rgba(C, 'OffsetAndPanner_m2', (0, 0, 0, 0))),
        't1': (rgba(C, 'AlphaChannel_t1', (1, 0, 0, 0)), rgba(C, 'AlphaRefine_t1', (1, 0, 1, 0)),
               rgba(C, 'ScaleAndRotate_t1', (1, 1, 0, 0)), rgba(C, 'OffsetAndPanner_t', (0, 0, 0, 0))),
        't2': (rgba(C, 'AlphaChannel_t2', (1, 0, 0, 0)), rgba(C, 'AlphaRefine_t2', (1, 0, 1, 0)),
               rgba(C, 'ScaleAndRotate_t2', (1, 1, 0, 0)), rgba(C, 'OffsetAndPanner_t2', (0, 0, 0, 0))),
    }
    # UV distortion (what makes the flame tongues): two noise channels n1/n2 (separate NoiseTex1/2, or the G/B
    # channels of the channel-packed MaskNoiseTex), NoiseIntensity_<layer> = (n1->u, n1->v, n2->u, n2->v); centred
    # noise; x vertex colour B when NoiseMultiplyVertexColorB_<layer>. Interpretation guessed from parameter names.
    nt1 = tex('NoiseTex1') or mask if S.get('UseNoiseTex1') else None
    nt2 = tex('NoiseTex2') or mask if S.get('UseNoiseTex2') else None
    p['n1'] = (rgba(C, 'Channel_n1', (0, 1, 0, 0)), rgba(C, 'Refine_n1', (1, 0, 1, 0)),
               rgba(C, 'ScaleAndRotate_n1', (1, 1, 0, 0)), rgba(C, 'OffsetAndPanner_n1', (0, 0, 0, 0)))
    p['n2'] = (rgba(C, 'Channel_n2', (0, 0, 1, 0)), rgba(C, 'Refine_n2', (1, 0, 1, 0)),
               rgba(C, 'ScaleAndRotate_n2', (1, 1, 0, 0)), rgba(C, 'OffsetAndPanner_n2', (0, 0, 0, 0)))
    NI = {k: rgba(C, 'NoiseIntensity_' + k, (0, 0, 0, 0)) for k in ('t1', 't2', 'm')}
    VB = {'t1': S.get('NoiseMultiplyVertexColorB_t1'), 't2': S.get('NoiseMultiplyVertexColorB_t2'),
          'm': S.get('NoiseMultiplyVertexColorB_m1')}
    vb = raster_vertex_r(prim, size, 2) if prim['col'] is not None and any(VB.values()) and distort else None
    row = int(round(S.get('ColorCurveIndex', 0)))
    cname = rows[row]
    curve = curves[cname]
    use_vr = bool(S.get('UseAlpha_VertexColorR')) and prim['col'] is not None
    vr = raster_vertex_r(prim, size) if use_vr else None
    if vr is None:
        cov = raster_vertex_r({'uv': prim['uv'], 'col': None, 'tris': prim['tris']}, size)
    else:
        cov = vr
    add, mul = S.get('Add', 0.0), S.get('Multiply', 1.0)

    def layer(tx, key, u, v, d=(0.0, 0.0)):
        ch, rf, sr, op = p[key]
        uu, vv = uv_xform(u, v, sr, op)
        return refine(tx.sample(uu + d[0], vv + d[1], ch), rf)

    def disp(key, n1, n2, k):
        ni = NI[key]
        f = 1.0
        if VB[key] and vb is not None:
            f = vb[k] if vb[k] is not None else 0.0
        return ((ni[0] * n1 + ni[2] * n2) * f, (ni[1] * n1 + ni[3] * n2) * f)

    out = Image.new('RGBA', (size, size))
    data = []
    for k in range(size * size):
        y, x = divmod(k, size)
        u, v = (x + 0.5) / size, (y + 0.5) / size
        n1 = layer(nt1, 'n1', u, v) - 0.5 if (distort and nt1 is not None) else 0.0
        n2 = layer(nt2, 'n2', u, v) - 0.5 if (distort and nt2 is not None) else 0.0
        main = 1.0
        if t1 is not None:
            main *= layer(t1, 't1', u, v, disp('t1', n1, n2, k))
        if t2 is not None:
            main *= layer(t2, 't2', u, v, disp('t2', n1, n2, k))
        main = main * mul + add
        m = layer(mask, 'm', u, v, disp('m', n1, n2, k)) if mask is not None else 1.0
        if mask2 is not None:
            m *= layer(mask2, 'm2', u, v)
        val = max(0.0, min(1.0, main * m)) * vscale
        rgb = [curve_eval(curve[c], val) for c in range(3)]
        a = curve_eval(curve[3], val) if len(curve) > 3 else 1.0
        if translucent:
            r = cov[k] if (use_vr and cov[k] is not None) else 1.0
            # 'curve': opacity = curve alpha (a step just above 0) x vertex R -> the dense, fluffy look of the game;
            # 'value': also x value (first version: far too thin and dark in game)
            if alpha_mode == 'soft':      # solid core, flame tips fade out: smoothstep(0.02, soft_hi, value)
                e = max(0.0, min(1.0, (val - 0.02) / (soft_hi - 0.02)))
                alpha = a * r * e * e * (3 - 2 * e)
            elif alpha_mode == 'mask':      # BLEND_Masked (clip 0.333) with a soft edge instead of a hard cut
                e = max(0.0, min(1.0, (val - 0.25) / 0.17))
                alpha = e * e * (3 - 2 * e) * r
            else:
                alpha = max(0.0, min(1.0, a * r * (val if alpha_mode == 'value' else 1.0)))
        else:
            alpha = 1.0
        cw = hdr_rgb(rgb, exposure, white)
        if wmix < 1.0:
            cp = hdr_rgb(rgb, exposure, 0.0)
            cw = [x + (y - x) * wmix for x, y in zip(cp, cw)]
        data.append(tuple(int(round(255 * to_srgb(c))) for c in cw) +
                    (int(round(255 * alpha)),))
    out.putdata(data)
    info = {'white_mix': wmix, 'vscale': vscale, 'distort': distort, 'soft_hi': soft_hi, 'white': white, 'alpha_mode': alpha_mode, 'translucent': translucent, 'curve': cname, 'row': row, 'vertex_r': use_vr,
            'textures': {k: T[k]['ObjectPath'].split('/')[-1].split('.')[0]
                         for k in ('MaskNoiseTex', 'MainTex1', 'Main2Tex') if k in T}}
    return out, info


def sheet(images, path):
    from PIL import Image, ImageDraw
    W = 256
    sh = Image.new('RGB', (W * 3 + 20, (W + 16) * len(images)), (30, 30, 30))
    d = ImageDraw.Draw(sh)
    for i, (name, im) in enumerate(images):
        y = i * (W + 16)
        small = im.resize((W, W))
        chk = Image.new('RGBA', (W, W))
        chk.putdata([(90, 90, 90, 255) if ((xx // 16 + yy // 16) % 2) else (150, 150, 150, 255)
                     for yy in range(W) for xx in range(W)])
        sh.paste(Image.alpha_composite(chk, small).convert('RGB'), (0, y + 16))
        sh.paste(small.convert('RGB'), (W + 10, y + 16))
        a = small.getchannel('A')
        sh.paste(Image.merge('RGB', (a, a, a)), (2 * W + 20, y + 16))
        d.text((2, y + 2), '%s   over checker | RGB | alpha' % name, fill=(255, 255, 0))
    sh.save(path)


def mesh_fx_inst(path):
    """raw CUE4Parse json of a VFX_Base_MeshRibbon_mat instance (Niagara mesh particles, e.g. Mia's ears) -> the
    simplified Textures/Colors/Scalars dict bake() reads (MaskTex -> MaskNoiseTex)."""
    d = json.load(open(path, encoding='utf-8'))
    o = [x for x in d if x['Type'] == 'MaterialInstanceConstant'][0]['Properties']
    T = {}
    for t in o.get('TextureParameterValues', []):
        v = t.get('ParameterValue')
        if v:
            n = t['ParameterInfo']['Name']
            T['MaskNoiseTex' if n == 'MaskTex' else n] = {'ObjectPath': v['ObjectPath']}
    C = {c['ParameterInfo']['Name']: c['ParameterValue'] for c in o.get('VectorParameterValues', [])}
    S = {c['ParameterInfo']['Name']: c['ParameterValue'] for c in o.get('ScalarParameterValues', [])}
    S.update({'UseMaskTex': 1, 'UseMainTex1': 1, 'UseMainTex2': 1})
    bp = o.get('BasePropertyOverrides', {})
    return {'Textures': T, 'Colors': C, 'Scalars': S, 'IsTranslucent': bp.get('BlendMode') != 'BLEND_Opaque'}


def main():
    a = sys.argv[1:]
    if '--mesh-fx' in a:
        # fxbake.py <char_dir> --mesh-fx "<inst json>|<static glb>|<out name>|<alpha curve|value|mask>[|nomask]" ...
        char_dir = os.path.abspath(a[0]); orig = os.path.join(char_dir, 'orig')
        size = int(a[a.index('--size') + 1]) if '--size' in a else 512
        exposure = float(a[a.index('--exposure') + 1]) if '--exposure' in a else 0.6
        white = float(a[a.index('--white') + 1]) if '--white' in a else 0.05
        wmix = float(a[a.index('--white-mix') + 1]) if '--white-mix' in a else 1.0
        out_dir = os.path.join(char_dir, 'fx'); os.makedirs(out_dir, exist_ok=True)
        ims, log = [], {}
        for k, x in enumerate(a):
            if x != '--mesh-fx':
                continue
            f = a[k + 1].split('|')
            inst = mesh_fx_inst(f[0])
            if len(f) > 4 and f[4] == 'nomask':
                inst['Scalars']['UseMaskTex'] = 0
            prim = list(read_glb(f[1]).values())[0]
            ap = inst['Textures']['ColorCurve']['ObjectPath']
            rows = atlas_rows(orig, ap)
            cname = rows[int(round(inst['Scalars'].get('ColorCurveIndex', 0)))]
            im, info = bake(inst, prim, orig, rows, load_curves(orig, [cname]), size, exposure, white, f[3],
                            wmix=wmix)
            im.save(os.path.join(out_dir, f[2] + '.png'))
            info['source'] = os.path.basename(f[0]); log[f[2]] = info; ims.append((f[2], im))
            print('%-12s curve %-24s alpha %s' % (f[2], cname, f[3]))
        lp = os.path.join(out_dir, 'fxbake.json')
        prev = json.load(open(lp, encoding='utf-8')) if os.path.isfile(lp) else {}
        prev.update(log)
        json.dump(prev, open(lp, 'w', encoding='utf-8'), indent=2, ensure_ascii=False)
        sheet(ims, os.path.join(out_dir, 'sheet_mesh.png'))
        return
    if not a:
        print(__doc__)
        sys.exit(2)
    char_dir = os.path.abspath(a[0])
    size = int(a[a.index('--size') + 1]) if '--size' in a else 512
    exposure = float(a[a.index('--exposure') + 1]) if '--exposure' in a else 0.6
    white = float(a[a.index('--white') + 1]) if '--white' in a else 0.05
    alpha_mode = a[a.index('--alpha') + 1] if '--alpha' in a else 'soft'
    soft_hi = float(a[a.index('--soft') + 1]) if '--soft' in a else 0.3
    distort = '--no-distort' not in a
    wmix = float(a[a.index('--white-mix') + 1]) if '--white-mix' in a else 1.0  # blend pure / whitened colour
    vscale = float(a[a.index('--vscale') + 1]) if '--vscale' in a else 1.0   # <1: less of the white curve end
    only = set(a[a.index('--only') + 1].split(',')) if '--only' in a else None
    orig = os.path.join(char_dir, 'orig')
    insts = {}
    for f in glob.glob(os.path.join(orig, '**', '*_inst*.json'), recursive=True):
        d = json.load(open(f, encoding='utf-8'))
        if 'ColorCurve' in d.get('Textures', {}):
            insts[os.path.basename(f)[:-5]] = d
    if not insts:
        raise SystemExit('no VFX (ColorCurve) materials under %s' % orig)
    prims = {}
    for g in glob.glob(os.path.join(orig, '**', '*.glb'), recursive=True):
        for name, pr in read_glb(g).items():
            if name in insts:
                prims[name] = pr
    atlas = {d['Textures']['ColorCurve']['ObjectPath'] for d in insts.values()}
    rows = {ap: atlas_rows(orig, ap) for ap in atlas}
    need = sorted({rows[d['Textures']['ColorCurve']['ObjectPath']][int(round(d['Scalars'].get('ColorCurveIndex', 0)))]
                   for d in insts.values()})
    curves = load_curves(orig, need)
    out_dir = os.path.join(char_dir, 'fx')
    os.makedirs(out_dir, exist_ok=True)
    log, ims = {}, []
    for inst_name in sorted(insts):
        if inst_name not in prims:
            print('skip %s: not used by any exported mesh' % inst_name)
            continue
        # PMX material name = glb material without the "girlNNNx_" prefix and "_inst" suffix (gltf2pmx naming)
        mname = inst_name.rsplit('_inst', 1)[0].split('_', 1)[1]
        if only and mname not in only:
            continue
        d = insts[inst_name]
        im, info = bake(d, prims[inst_name], orig, rows[d['Textures']['ColorCurve']['ObjectPath']], curves,
                        size, exposure, white, alpha_mode, distort, soft_hi, vscale, wmix)
        im.save(os.path.join(out_dir, mname + '.png'))
        info['exposure'] = exposure
        log[mname] = info
        ims.append((mname, im))
        print('%-12s curve %-24s %s  vertexR %s' % (mname, info['curve'],
                                                    'translucent' if info['translucent'] else 'opaque',
                                                    info['vertex_r']))
    prev = {}
    lp = os.path.join(out_dir, 'fxbake.json')
    if os.path.isfile(lp):
        prev = json.load(open(lp, encoding='utf-8'))
    prev.update(log)
    json.dump(prev, open(lp, 'w', encoding='utf-8'), indent=2, ensure_ascii=False)
    sheet(ims, os.path.join(out_dir, 'sheet.png'))
    print('->', out_dir)


if __name__ == '__main__':
    main()
