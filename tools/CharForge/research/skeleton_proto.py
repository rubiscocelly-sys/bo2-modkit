"""Prototype: custom bind-pose skeleton (shoulders / hips / neck toward the MMD model) for CharForge bodies.

python -I proto.py <config.json> <outdir> <tag> a_sh=<0..1> a_hip=<0..1> a_neck=<0..1>
alpha 0 = stock COD joint, 1 = the MMD model's own joint (shoulders/hips: lateral; neck/head/shoulder: height).
Only local translations change (bone orientations stay stock, so stock animations still fit).
Writes outdir/<tag>/part<k>.gltf (body + attachments) and prints the joint changes.
"""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import paths
CF = os.path.join(paths.TOOLS, 'CharForge')
sys.path.insert(0, CF)
import charforge as C, pmx


def recompute(sk):
    sk.world = {}
    for i in range(len(sk.g['nodes'])):
        sk._world(i)
    nodes = sk.g['nodes']
    sk.pos = {nodes[j]['name']: sk.world[j][1] for j in sk.joint_nodes}
    ibm = []
    for j in sk.joint_nodes:
        R, t = sk.world[j]
        Rt = C.transpose(R)
        ti = C.mul(C.mvec(Rt, t), -1)
        ibm.append((Rt[0][0], Rt[1][0], Rt[2][0], 0.0, Rt[0][1], Rt[1][1], Rt[2][1], 0.0,
                    Rt[0][2], Rt[1][2], Rt[2][2], 0.0, ti[0], ti[1], ti[2], 1.0))
    sk.ibm = ibm


def node(sk, name):
    for i, n in enumerate(sk.g['nodes']):
        if n.get('name') == name:
            return i, n
    raise KeyError(name)


def scale_to(sk, bone, axis, target, log):
    """Scale the bone's local translation (direction kept = still 'along the bone') so that world[axis] of
    the joint = target."""
    i, n = node(sk, bone)
    PR, Pt = sk.world[sk.parent[i]]
    t = n.get('translation', [0, 0, 0])
    d = C.mvec(PR, t)
    f = (target - Pt[axis]) / d[axis]
    old = sk.world[i][1]
    n['translation'] = [c * f for c in t]
    recompute(sk)
    log.append('%-18s len x%.3f  %s -> %s' % (bone, f, [round(c, 2) for c in old],
                                               [round(c, 2) for c in sk.world[i][1]]))


def move_to(sk, bone, axis, target, log):
    """Move the joint (world[axis] = target) through its local translation; children follow."""
    i, n = node(sk, bone)
    PR, Pt = sk.world[sk.parent[i]]
    w = list(sk.world[i][1])
    old = tuple(w)
    w[axis] = target
    n['translation'] = list(C.mvec(C.transpose(PR), C.sub(tuple(w), Pt)))
    recompute(sk)
    log.append('%-18s moved   %s -> %s' % (bone, [round(c, 2) for c in old], [round(c, 2) for c in sk.world[i][1]]))


def lerp(a, b, t):
    return a + (b - a) * t


def custom_skeleton(P, a_sh, a_hip, a_neck, log):
    sk = C.Skeleton(C.TPL_BODY)
    J = sk.J
    Y, Z = 1, 2
    stock_sh = {s: J('j_shoulder_' + s) for _, s, _ in C.SIDES}
    # neck / head height (j_spine4 stays): the visible neck = shoulder line .. head
    if a_neck:
        scale_to(sk, 'j_neck', Y, lerp(J('j_neck')[Y], P('首')[Y], a_neck), log)
        scale_to(sk, 'j_head', Y, lerp(J('j_head')[Y], P('頭')[Y], a_neck), log)
    for ms, s, _ in C.SIDES:
        sg = math.copysign(1.0, stock_sh[s][Z])
        if a_sh or a_neck:
            # clavicle root: lateral toward the MMD 肩, height so the shoulder line sits like the model's
            move_to(sk, 'j_clavicle_' + s, Z, sg * lerp(abs(J('j_clavicle_' + s)[Z]), abs(P(ms + '肩')[Z]), a_sh), log)
            dy = a_neck * (P(ms + '腕')[Y] - stock_sh[s][Y])
            move_to(sk, 'j_clavicle_' + s, Y, J('j_clavicle_' + s)[Y] + dy, log)
            scale_to(sk, 'j_shoulder_' + s, Z, sg * lerp(abs(stock_sh[s][Z]), abs(P(ms + '腕')[Z]), a_sh), log)
            # deform helper near the shoulder: follow the shoulder joint halfway
            i, n = node(sk, 'j_shoulderraise_' + s)
            w = sk.world[i][1]
            dz = abs(stock_sh[s][Z]) - abs(J('j_shoulder_' + s)[Z])
            move_to(sk, 'j_shoulderraise_' + s, Z, w[Z] - sg * 0.5 * dz, log)
            move_to(sk, 'j_shoulderraise_' + s, Y, w[Y] + dy, log)
        if a_hip:
            hz = J('j_hip_' + s)[Z]
            scale_to(sk, 'j_hip_' + s, Z, math.copysign(lerp(abs(hz), abs(P(ms + '足')[Z]), a_hip), hz), log)
    return sk


def build(cfg_path, out, sk_factory):
    cfg = json.load(open(cfg_path, encoding='utf-8'))
    pm = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(cfg_path)), cfg['pmx']))
    model = pmx.load(pm)
    name = cfg['name']
    mat_names = ['mc/mtl_%s_%s' % (name, C.ascii_name(m['name'], 'm%d' % mi)) for mi, m in enumerate(model.materials)]
    P = C.body_point_fn(model, cfg.get('scale', 3.2))
    parts = [[int(x) for x in p.split(',') if x.strip()] for p in cfg['parts'].split(';')]
    sk = sk_factory(P)
    files = []
    for k, p in enumerate(parts):
        surfs, st = C.convert_mesh(model, sk, cfg.get('scale', 3.2), False, mat_names, set(p),
                                   cfg.get('torso_depth', 1.2), cfg.get('arm_thick', 1.15))
        f = os.path.join(out, 'part%d.gltf' % k)
        C.write_gltf(f, sk, surfs, None)
        files.append(f)
    return files


if __name__ == '__main__':
    cfg, out, tag = sys.argv[1:4]
    kw = dict(a.split('=') for a in sys.argv[4:])
    a = {k: float(kw.get(k, 0)) for k in ('a_sh', 'a_hip', 'a_neck')}
    log = []
    build(cfg, os.path.join(out, tag), lambda P: custom_skeleton(P, a['a_sh'], a['a_hip'], a['a_neck'], log))
    print('\n'.join(log))
