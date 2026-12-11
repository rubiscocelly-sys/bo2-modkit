"""Meshes of the attachment models for the Blender preview, in their own root space (COD axes, inches).

  python -I attach_preview.py --gun acr     -> work\\<gun>\\attach_preview.json
Blender: ATTACH_JSON = r'...\\attach_preview.json'; exec(open(r'...\\blender_attach.py').read())
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import paths  # noqa: E402
sys.path.insert(0, HERE)
import iw5port as P  # noqa: E402
sys.path.insert(0, os.path.join(P.TOOLS, 'AnimForge'))
import vmpreview as V  # noqa: E402

GLTF = os.path.join(paths.MW3_REF, 'acr_model_swap', 'ref_gltf', 'model_export')


def gltf_mesh(model):
    j, b = V._gltf(os.path.join(GLTF, model + '_lod0.gltf'))
    verts, tris = [], []
    for me in j['meshes']:
        for pr in me['primitives']:
            base = len(verts)
            for q in V._acc(j, b, pr['attributes']['POSITION']):
                verts.append([q[0], -q[2], q[1]])          # glTF -> COD
            idx = [i[0] for i in V._acc(j, b, pr['indices'])]
            for k in range(0, len(idx), 3):
                tris.append([base + idx[k], base + idx[k + 1], base + idx[k + 2]])
    return verts, tris


def xm_mesh(path):
    m = P.read_xmodel_export(path)
    verts = [list(p) for p, _ in m['verts']]
    tris = [[t[1][2], t[1][1], t[1][0]] for t in m['tris']]
    return verts, tris


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--gun', default='acr')
    args = ap.parse_args()
    work = os.path.join(HERE, 'work', args.gun)
    A = json.load(open(os.path.join(work, 'attach.json')))
    out = []
    seen = set()
    for key, m in sorted(A['mounts'].items()):
        if key.startswith('_') or '+' in key or m['new'] is None:
            continue
        if m['model'] in seen:
            continue
        seen.add(m['model'])
        v, t = gltf_mesh(m['model'])
        out.append(dict(name='att_' + key, verts=v, tris=t, offset=m['new'], roll=m['roll']))
    g = A['mounts'].get('_grip')
    if g:
        v, t = xm_mesh(g['model'])
        out.append(dict(name='att_grip', verts=v, tris=t, offset=g['offset'], roll=0.0, q=g['q']))
    json.dump(dict(gun=args.gun, meshes=out, optic_ends=A['optic_ends']),
              open(os.path.join(work, 'attach_preview.json'), 'w'))
    print('wrote', len(out), 'meshes:', [m['name'] for m in out])


if __name__ == '__main__':
    main()
