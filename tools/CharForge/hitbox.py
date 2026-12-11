"""Give a CharForge-built mod.ff the stock player hitboxes.

OAT v0.34.0 computes XBoneInfo in model space (and always includes the origin), but the engine reads the
boxes in bone space, and it fills partClassification from the single-player csv. Result in game: hits on
the hair, no headshots. This step copies, by bone name, the stock body's XBoneInfo + partClassification
into the main model, and zeroes the XBoneInfo of the attachments (zero box = bone is never hit, like the
82 non-hit bones of the stock body).

python hitbox.py <mod.ff> <stock.ff> <stock_model> <main_model> [attachment ...] [--others=xm1,xm2]
"""
import os, struct, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import t6ff  # noqa: E402
import t6xmodel as X  # noqa: E402

OAT_CSV = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'OpenAssetTools', 'raw', 't6',
                       'partclassification.csv')


def zone_strings(z):
    count = struct.unpack_from('<I', z, 40)[0]
    ptrs = struct.unpack_from('<%dI' % count, z, 64)
    p = 64 + 4 * count
    out = []
    for v in ptrs:
        if v == 0xffffffff:
            e = z.index(b'\0', p)
            out.append(z[p:e].decode('latin-1'))
            p = e + 1
        else:
            out.append('')
    return out


def bone_names(z, ss, h, f):
    p = z.index(b'\0', h + X.XMODEL_SIZE) + 1
    return [ss[i] for i in struct.unpack_from('<%dH' % f['numBones'], z, p)], p


def find_classification(z, names, start, expect):
    """partClassification lies after boneNames; find the numBones-byte window matching `expect`."""
    n = len(names)
    want = bytes(expect.get(nm, 0) for nm in names)
    i = z.find(want, start, start + 20000 + 64 * n)
    if i < 0:
        raise ValueError('partClassification not found')
    return i


def oat_expected(names):
    exp = {}
    for line in open(OAT_CSV, encoding='ascii'):
        parts = [x.strip().lower() for x in line.split(',')]
        if len(parts) == 2 and parts[1] in X.HITLOCS and parts[0] not in exp:  # OAT keeps the first row
            exp[parts[0]] = X.HITLOCS.index(parts[1])
    return {nm: exp[nm] for nm in names if nm in exp}


CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'work', '_hitbox_stock_cache.json')


def stock_data(stock_ff, stock_model):
    """Stock XBoneInfo + partClassification by bone name. Finding them scans the zone byte by byte (~20 s),
    so the result is cached in work/, keyed by the stock ff's size and mtime."""
    import json
    st = os.stat(stock_ff)
    key = '%s|%s|%d|%d' % (os.path.basename(stock_ff).lower(), stock_model, st.st_size, int(st.st_mtime))
    try:
        with open(CACHE, encoding='ascii') as f:
            c = json.load(f)
        if c.get('key') == key:
            return {k: bytes.fromhex(v) for k, v in c['info'].items()}, c['cls']
    except (OSError, ValueError, KeyError):
        pass
    info, cls = _stock_data(stock_ff, stock_model)
    try:
        os.makedirs(os.path.dirname(CACHE), exist_ok=True)
        with open(CACHE, 'w', encoding='ascii') as f:
            json.dump({'key': key, 'info': {k: v.hex() for k, v in info.items()}, 'cls': cls}, f)
    except OSError:
        pass
    return info, cls


def _stock_data(stock_ff, stock_model):
    zone_name = os.path.splitext(os.path.basename(stock_ff))[0]
    z, _ = t6ff.unpack(open(stock_ff, 'rb').read(), zone_name)
    ss = zone_strings(z)
    h, f = X.find_xmodel(z, stock_model)
    names, p = bone_names(z, ss, h, f)
    n = len(names)
    # boneInfo: first non-trivial XBoneInfo array after the bone names that boxes the head
    q = p
    while True:
        q = _scan(z, q, n)
        recs = X.read_boneinfo(z, q, n)
        if recs[names.index('head')]['r2'] > 1 or recs[names.index('j_head')]['r2'] > 1:
            break
        q += 1
    info = {nm: z[q + k * X.BONEINFO_SIZE:q + (k + 1) * X.BONEINFO_SIZE] for k, nm in enumerate(names)}
    # partClassification: the stock MP table classifies j_head and head as head (2), j_wrist_le left_hand (12)
    ih, ihh, iw = names.index('j_head'), names.index('head'), names.index('j_wrist_le')
    for c in range(p, p + 20000):
        w = z[c:c + n]
        if w[ih] == 2 and w[ihh] == 2 and w[iw] == 12 and max(w) < len(X.HITLOCS):
            cls = {nm: w[k] for k, nm in enumerate(names)}
            break
    else:
        raise ValueError('stock partClassification not found')
    return info, cls


def _scan(z, q, n):
    while q < len(z) - n * X.BONEINFO_SIZE:
        if X.boneinfo_ok(z, q, 4) and X.boneinfo_ok(z, q, n):
            recs = X.read_boneinfo(z, q, n)
            if sum(r['r2'] > 0.01 for r in recs) > 5:
                return q
        q += 1
    raise ValueError('boneInfo not found')


def patch(mod_ff, stock_ff, stock_model, main_model, attachments, other_models=(), zone_name='mod'):
    """other_models: remaining xmodels of the zone (e.g. viewhands), only used to find where data ends."""
    return patch_many(mod_ff, stock_ff, stock_model, [(main_model, attachments)], other_models, zone_name)


def patch_many(mod_ff, stock_ff, stock_model, characters, other_models=(), zone_name='mod'):
    """Patch several characters with one unpack / repack of mod_ff (the slow part).
    characters: [(main_model, [attachment, ...]), ...], patched in this order (same result as calling
    patch() once per character). other_models: further xmodels of the zone (e.g. viewhands)."""
    s_info, s_cls = stock_data(stock_ff, stock_model)
    original = open(mod_ff, 'rb').read()
    z, _ = t6ff.unpack(original, zone_name)
    # guard: our packer must reproduce the Linker's file byte for byte before we trust it with a patch
    # (a near-miss container crashed the game on load: 0x8000 instead of 0x7FC0 plaintext per chunk)
    if t6ff.pack(z, zone_name) != original:
        raise ValueError('t6ff.pack does not reproduce the Linker output; refusing to patch')
    z = bytearray(z)
    ss = zone_strings(z)
    # every xmodel header in zone order, to anchor boneInfo (it ends right before the next asset)
    jobs = [(m, main) for main, att in characters for m in [main] + list(att)]
    heads = {m: X.find_xmodel(z, m)[0] for m in [m for m, _ in jobs] + list(other_models)}
    report = []
    for m, main_model in jobs:
        h, f = X.find_xmodel(z, m)
        names, p = bone_names(z, ss, h, f)
        n = len(names)
        # boneInfo of this model: the n*44 bytes ending right before the next XModel header
        later = [o for o in heads.values() if o > h]
        if not later:
            raise ValueError('%s is the last xmodel in the zone; pass the next one in other_models' % m)
        nxt = min(later)
        bi = nxt - n * X.BONEINFO_SIZE
        if not X.boneinfo_ok(z, bi, n):
            raise ValueError('%s: boneInfo not at expected place' % m)
        if m == main_model:
            # CharForge chain bones (j_sk_*, secondary motion) are not in the stock body: never hit
            missing = [nm for nm in names if nm not in s_info and not nm.startswith('j_sk_')]
            if missing:
                raise ValueError('bones missing in stock model: %s' % missing)
            zero = bytes(X.BONEINFO_SIZE)
            for k, nm in enumerate(names):
                z[bi + k * X.BONEINFO_SIZE:bi + (k + 1) * X.BONEINFO_SIZE] = s_info.get(nm, zero)
            pc = find_classification(z, names, p, oat_expected(names))
            for k, nm in enumerate(names):
                z[pc + k] = s_cls.get(nm, 0)
            report.append('%s: %d boxes + classification copied from %s' % (
                m, sum(1 for nm in names if struct.unpack_from('<f', s_info.get(nm, zero), 36)[0] > 0.01),
                stock_model))
        else:
            z[bi:bi + n * X.BONEINFO_SIZE] = bytes(n * X.BONEINFO_SIZE)
            report.append('%s: %d boxes zeroed' % (m, n))
    packed = t6ff.pack(bytes(z), zone_name)
    check, _ = t6ff.unpack(packed, zone_name)
    if check != bytes(z):
        raise ValueError('repack verification failed')
    open(mod_ff, 'wb').write(packed)
    return report


if __name__ == '__main__':
    # last argument may be '--others=a,b' for xmodels that follow in the zone
    args = sys.argv[1:]
    others = []
    if args[-1].startswith('--others='):
        others = args.pop()[9:].split(',')
    for line in patch(args[0], args[1], args[2], args[3], args[4:], others):
        print(line)
