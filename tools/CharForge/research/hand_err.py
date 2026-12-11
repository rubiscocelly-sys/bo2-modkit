"""Left wrist position in the tag_weapon_right frame (= relative to the gun), stock vs adjusted skeleton,
over stock anims. python -I hand_err.py <xanim dir> <stock.gltf> <custom.gltf> [anim ...]"""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import paths
sys.path.insert(0, os.path.join(paths.TOOLS, 'CharForge'))
from pose_anim import parse_any
from charforge import quat_mat, mmul, mvec, add, sub, transpose, length


def world(g, a, frame):
    nodes = g['nodes']
    parent = {c: i for i, n in enumerate(nodes) for c in n.get('children', [])}
    W = {}

    def w(i):
        if i in W:
            return W[i]
        n = nodes[i]
        b = n.get('name')
        q = n.get('rotation', [0, 0, 0, 1])
        t = n.get('translation', [0, 0, 0])
        if a and b != 'tag_origin' and b in a.bones:
            if a.quats.get(b):
                q = a.quats[b][frame]
            if a.trans.get(b):
                t = [x + y for x, y in zip(t, a.trans[b][frame])]
        R = quat_mat(q)
        if i in parent:
            PR, Pt = w(parent[i])
            R, t = mmul(PR, R), add(mvec(PR, t), Pt)
        W[i] = (R, tuple(t))
        return W[i]
    return {n.get('name'): w(i) for i, n in enumerate(nodes)}


def rel(Wd, a, b):
    Ra, ta = Wd[a]
    return mvec(transpose(Ra), sub(Wd[b][1], ta))


xdir, fs, fc = sys.argv[1:4]
gs, gc = json.load(open(fs)), json.load(open(fc))
for name in sys.argv[4:]:
    a = parse_any(open(os.path.join(xdir, name), 'rb').read())
    errs = []
    for fr in sorted({0, a.frames // 2}):
        ws, wc = world(gs, a, fr), world(gc, a, fr)
        e = sub(rel(wc, 'tag_weapon_right', 'j_wrist_le'), rel(ws, 'tag_weapon_right', 'j_wrist_le'))
        er = sub(rel(wc, 'j_spine4', 'tag_weapon_right'), rel(ws, 'j_spine4', 'tag_weapon_right'))
        errs.append('f%d left-hand-vs-gun %.2f in, gun-vs-chest %.2f in' % (fr, length(e), length(er)))
    print('%-28s %s' % (name, ' | '.join(errs)))
