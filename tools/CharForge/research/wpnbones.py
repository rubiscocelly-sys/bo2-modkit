import sys, re, os, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import paths
sys.path.insert(0, os.path.join(paths.TOOLS, 'CharForge'))
import t6ff
from t6xmodel import XMODEL_SIZE, parse_header
res = {}
for ff in sys.argv[1:]:
    z = t6ff.unpack(open(ff, 'rb').read(), os.path.basename(ff)[:-3])
    z = z[0] if isinstance(z, tuple) else z
    for m in re.finditer(rb'\xff\xff\xff\xff', z):
        h = m.start()
        e = z.find(b'\0', h + XMODEL_SIZE, h + XMODEL_SIZE + 80)
        if e < 0: continue
        nm = z[h + XMODEL_SIZE:e]
        if not re.fullmatch(rb'[a-z0-9_]{4,64}', nm): continue
        f = parse_header(z, h)
        if 0 < f['numBones'] and f['numRootBones'] <= f['numBones'] and 1 <= f['numLods'] <= 4:
            res[nm.decode()] = (f['numBones'], os.path.basename(ff))
wpn = {k: v for k, v in res.items() if k.startswith('t6_wpn_') and 'view' not in k}
att = {k: v for k, v in wpn.items() if k.startswith('t6_wpn_attach') or '_attach' in k}
gun = {k: v for k, v in wpn.items() if k not in att}
print('gun world models: %d, max bones' % len(gun))
for k, v in sorted(gun.items(), key=lambda x: -x[1][0])[:12]: print(' ', v[0], k, v[1])
print('attachment models: %d' % len(att))
for k, v in sorted(att.items(), key=lambda x: -x[1][0])[:12]: print(' ', v[0], k, v[1])
print('attachment bone histogram', sorted(collections.Counter(v[0] for v in att.values()).items()))
print('sample attach names', sorted(att)[:15])

# per-weapon worst case: gun world model + its 3 heaviest attachment world models
D = os.path.join(paths.TOOLS, 'dumps', 'common_mp')
def fields(p):
    t = open(p, encoding='latin-1').read().split(chr(92))
    return dict(zip(t[1::2], t[2::2]))
def bones(m):
    return res.get(m, (0,))[0] if m else 0
au = collections.defaultdict(list)
for fn in os.listdir(os.path.join(D, 'attachmentunique')):
    f = fields(os.path.join(D, 'attachmentunique', fn))
    base = fn[3:]
    au[base].append((bones(f.get('worldModel')), f.get('worldModel'), fn))
rows = []
for fn in os.listdir(os.path.join(D, 'weapons')):
    f = fields(os.path.join(D, 'weapons', fn))
    wm = f.get('worldModel')
    if not wm: continue
    b = bones(wm)
    key = fn.replace('_mp', '')
    atts = sorted([x for k, v in au.items() if k.startswith(key + '_') for x in v], reverse=True)
    top = atts[:3]
    rows.append((b + sum(x[0] for x in top), b, fn, wm, [(x[0], x[2]) for x in top]))
rows.sort(reverse=True)
print('worst gun + 3 attachments:')
for r in rows[:12]: print(' ', r)
att_models = {k: v for k, v in res.items() if k.startswith('t6_attach') and 'view' not in k}
print('t6_attach world models max', sorted(att_models.items(), key=lambda x: -x[1][0])[:6])
