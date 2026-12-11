"""Per-material alpha usage: samples the colour texture's alpha at every triangle's centroid and corners
(UV space) and prints which materials are see-through. usage: python -I research/mat_alpha.py <config.json>"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pmx, charforge
from PIL import Image
sys.stdout.reconfigure(encoding="utf-8")

cfg = json.load(open(sys.argv[1], encoding='utf-8'))
p = os.path.normpath(os.path.join(os.path.dirname(sys.argv[1]), cfg['pmx']))
m = pmx.load(p)
names = charforge.material_ascii_names(m)
excl = set(cfg.get('exclude', []))
cache = {}
for i, mat in enumerate(m.materials):
    if mat['tex'] < 0:
        continue
    rel = m.textures[mat['tex']]
    if rel not in cache:
        im = Image.open(os.path.join(os.path.dirname(p), rel.replace(chr(92), os.sep))).convert('RGBA')
        cache[rel] = (im.getchannel('A').load(), im.size)
    A, (w, h) = cache[rel]
    lo, hi = mat['faces']
    n = cut = part = 0
    for f in m.faces[lo:hi]:
        uvs = [m.uv[v] for v in f]
        pts = uvs + [(sum(u[0] for u in uvs) / 3, sum(u[1] for u in uvs) / 3)]
        for u, v in pts:
            a = A[int((u % 1.0) * (w - 1)), int((v % 1.0) * (h - 1))]
            n += 1; cut += a < 128; part += 0 < a < 250
    flag = 'test' if cut / n > 0.02 and part / n < 0.15 else 'blend' if part / n > 0.05 else ''
    if flag:
        print('#%-2d %-12s %-16s cut(<128) %5.1f%%  partial %5.1f%%  -> %s%s' % (
            i, names[i], mat['name'][:16], 100 * cut / n, 100 * part / n, flag, '  (excluded)' if i in excl else ''))
