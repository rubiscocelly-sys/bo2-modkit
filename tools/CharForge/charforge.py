"""CharForge: convert an MMD PMX character into BO2 (T6) player models via OpenAssetTools.

Outputs (in work/<name>/):
  raw/model_export/c_<name>_fb[_pN]_lod0..3.gltf  body + skinned attachments, stock SEAL skeleton
  raw/model_export/c_<name>_viewhands_lod0.gltf   first-person arms, stock viewhands skeleton
  raw/xmodel/*.json, raw/materials/mc/*.json, raw/images/*.iwi, charforge_<name>.gsc
  zone_source/<name>.zone -> zone_out/<name>/mod.ff + mod.iwd (OAT Linker), then hitbox.py patches mod.ff

Usage:
  python charforge.py info --pmx <file.pmx>            check bones, list materials, suggest --parts
  python charforge.py build --pmx <file.pmx> [--name mychar] [--parts ...] [see --help]
  python charforge.py install [--name mychar]
"""
import argparse, base64, json, math, os, re, shutil, struct, subprocess, sys, io

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import paths  # noqa: E402
sys.path.insert(0, HERE)
import pmx  # noqa: E402

GAME = paths.GAME
OAT = paths.OAT
TPL = os.path.join(HERE, 'templates')
TPL_BODY = os.path.join(TPL, 'c_usa_mp_seal6_assault_fb_lod0.gltf')
TPL_VH = os.path.join(TPL, 'c_usa_mp_seal6_longsleeve_viewhands_lod0.gltf')
TPL_MAT = os.path.join(TPL, 'mtl_c_usa_mp_seal6_ass_vest.json')
TPL_MAT_THERMAL = os.path.join(TPL, 'mtl_c_usa_mp_seal6_ass_vest_thermal.json')
TPL_MAT_BLEND = os.path.join(TPL, 'mtl_alpha_blend_shield_glass.json')
TPL_MAT_TEST = os.path.join(TPL, 'mtl_alpha_test_rcbomb.json')
TPL_MAT_UNLIT = os.path.join(TPL, 'mtl_unlit_blend_missing_fx.json')            # mc_unlit_blend (common_mp)
TPL_MAT_UNLIT_OPAQUE = os.path.join(TPL, 'mtl_unlit_replace_shield_light.json')  # mc_unlit_replace (common_mp)
UNLIT_MODES = ('unlit', 'unlit_opaque')
BONES_MAX = 131   # hard limit for body+attachments (user decision; 158 crashed, weapon+carried items <= ~27)
BONES_SAFE = 131
BLENDER = paths.BLENDER
HITBOX_ZONE, HITBOX_MODEL = 'faction_seals_mp.ff', 'c_usa_mp_seal6_assault_fb'  # same skeleton as TPL_BODY
LOD_DIST = (300.0, 600.0, 900.0, 11033.474609375)  # same switch distances as the stock SEAL body

# ---------------------------------------------------------------- vector math

def add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def mul(a, s): return (a[0] * s, a[1] * s, a[2] * s)
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def length(a): return math.sqrt(dot(a, a))
def norm(a):
    l = length(a)
    return mul(a, 1.0 / l) if l > 1e-12 else (0.0, 0.0, 0.0)
def mid(a, b): return mul(add(a, b), 0.5)

I3 = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))

def mmul(a, b):
    return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)) for i in range(3))

def mvec(m, v):
    return (dot(m[0], v), dot(m[1], v), dot(m[2], v))

def transpose(m):
    return tuple(tuple(m[j][i] for j in range(3)) for i in range(3))

def basis(primary, secondary):
    """Columns e1,e2,e3 as a matrix (rows = components)."""
    e1 = norm(primary)
    e2 = norm(sub(secondary, mul(e1, dot(secondary, e1))))
    e3 = cross(e1, e2)
    return tuple((e1[i], e2[i], e3[i]) for i in range(3))

def rot_between(a, b):
    """Minimal rotation taking direction a onto direction b."""
    a, b = norm(a), norm(b)
    c = dot(a, b)
    v = cross(a, b)
    s = length(v)
    if s < 1e-9:
        if c > 0:
            return I3
        # 180 degrees: pick any perpendicular axis
        p = norm(cross(a, (1, 0, 0) if abs(a[0]) < 0.9 else (0, 1, 0)))
        return tuple(tuple(2 * p[i] * p[j] - (1 if i == j else 0) for j in range(3)) for i in range(3))
    k = mul(v, 1.0 / s)
    K = ((0, -k[2], k[1]), (k[2], 0, -k[0]), (-k[1], k[0], 0))
    K2 = mmul(K, K)
    return tuple(tuple((1 if i == j else 0) + s * K[i][j] + (1 - c) * K2[i][j] for j in range(3)) for i in range(3))

def axis_scale(u, k):
    u = norm(u)
    return tuple(tuple((1 if i == j else 0) + (k - 1) * u[i] * u[j] for j in range(3)) for i in range(3))

# ---------------------------------------------------------------- glTF template

def gltf_load(path):
    g = json.load(open(path, encoding='utf-8'))
    bufs = [base64.b64decode(b['uri'].split(',', 1)[1]) for b in g['buffers']]
    return g, bufs

def gltf_accessor(g, bufs, i):
    a = g['accessors'][i]
    bv = g['bufferViews'][a['bufferView']]
    b = bufs[bv['buffer']]
    off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    ct = {5126: 'f', 5123: 'H', 5121: 'B', 5125: 'I'}[a['componentType']]
    n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[a['type']]
    st = bv.get('byteStride', struct.calcsize(ct) * n)
    return [struct.unpack_from('<%d%s' % (n, ct), b, off + k * st) for k in range(a['count'])]

def quat_mat(q):
    x, y, z, w = q
    return ((1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)),
            (2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)),
            (2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)))

class Skeleton:
    def __init__(self, path):
        self.g, self.bufs = gltf_load(path)
        g = self.g
        nodes = g['nodes']
        self.parent = {}
        for i, n in enumerate(nodes):
            for c in n.get('children', []):
                self.parent[c] = i
        self.world = {}
        for i in range(len(nodes)):
            self._world(i)
        skin = g['skins'][0]
        self.joint_nodes = skin['joints']
        self.joint_names = [nodes[j]['name'] for j in self.joint_nodes]
        self.jindex = {n: k for k, n in enumerate(self.joint_names)}
        self.pos = {nodes[j]['name']: self.world[j][1] for j in self.joint_nodes}
        self.ibm = gltf_accessor(g, self.bufs, skin['inverseBindMatrices'])

    def _world(self, i):
        if i in self.world:
            return self.world[i]
        n = self.g['nodes'][i]
        R = quat_mat(n.get('rotation', [0, 0, 0, 1]))
        t = tuple(n.get('translation', [0, 0, 0]))
        if i in self.parent:
            PR, Pt = self._world(self.parent[i])
            R, t = mmul(PR, R), add(mvec(PR, t), Pt)
        self.world[i] = (R, t)
        return self.world[i]

    def J(self, name):
        return self.pos[name]

# ---------------------------------------------------------------- bone mapping

SIDES = (('左', 'le', 'Left'), ('右', 'ri', 'Right'))
FINGERS = (('人指', 'index'), ('中指', 'mid'), ('薬指', 'ring'), ('小指', 'pinky'))
CENTER_PELVIS = ('全ての親', '操作中心', 'センター', 'グルーブ', '腰', '下半身', '腰キャンセル左', '腰キャンセル右')

def body_explicit_map():
    m = {n: 'pelvis' for n in CENTER_PELVIS}
    m.update({'上半身': 'back_low', '上半身1': 'back_mid', '上半身2': 'j_spine4', '首': 'neck', '頭': 'head',
              '両目': 'head', '左目': 'head', '右目': 'head'})
    for ms, s, _ in SIDES:
        upper = 'j_shoulder_le' if s == 'le' else 'shoulder'
        m.update({ms + '肩P': 'j_clavicle_' + s, ms + '肩': 'j_clavicle_' + s, ms + '肩C': 'j_clavicle_' + s,
                  ms + '腕': upper, ms + 'ひじ': 'j_elbow_' + s, ms + '手首': 'j_wrist_' + s, ms + 'ダミー': 'j_wrist_' + s,
                  ms + '足': 'j_hip_' + s, ms + 'ひざ': 'j_knee_' + s, ms + '足首': 'j_ankle_' + s,
                  ms + 'つま先': 'j_ball_' + s,
                  # MMD semi-standard "D" leg bones: many models weight the legs ONLY to these;
                  # unmapped they fall back to their parent 下半身 -> whole leg rigid on the pelvis.
                  ms + '足D': 'j_hip_' + s, ms + 'ひざD': 'j_knee_' + s, ms + '足首D': 'j_ankle_' + s,
                  ms + '足先EX': 'j_ball_' + s})
        for suf in ('', '1', '2', '3'):
            m[ms + '腕捩' + suf] = 'j_shouldertwist_' + s
            m[ms + '手捩' + suf] = 'j_wristtwist_' + s
        # Snowbreak (Bip001) forearm twist bones kept their game names (gltf2pmx's table missed the hyphen):
        # unmapped they fell back to the elbow -> forearm/wrist 0% wristtwist -> candy-wrapper wrist.
        L = 'L' if s == 'le' else 'R'
        for gn in ('Bip001-%s-ForeTwist' % L, 'Bip001-%s-ForeTwist1' % L) + tuple('Bone_Forearm_%s_%02d' % (L, k) for k in range(1, 5)):
            m[gn] = 'j_wristtwist_' + s
        # Snowbreak thigh twist bones: usually children of the leg (fall back to j_hip anyway), but some skins
        # (yao girl010a_03) parent them to 上半身 -> fell back to pelvis: upper thigh (and the thigh bottle
        # hanging from it) stayed on the hips while the leg moved.
        for gn in ('Bip001-%sThighTwist' % L, 'Bip001-%sThighTwist1' % L, 'Bip001-%sThighTwist2' % L) + \
                tuple('Bone_Thigh_%s%02d' % (L.lower(), k) for k in range(1, 4)):
            m[gn] = 'j_hip_' + s
        for k in range(3):
            m[ms + '親指' + '０１２'[k]] = 'j_thumb_%s_%d' % (s, k + 1)
            for jp, en in FINGERS:
                m[ms + jp + '１２３'[k]] = 'j_%s_%s_%d' % (en, s, k + 1)
    return m

def english_helper(name):
    low = name.lower()
    side = 'le' if low.startswith('left') else 'ri' if low.startswith('right') else None
    if not side:
        return None
    if 'forearmtw' in low:
        return 'j_wristtwist_' + side
    if 'uplegtw' in low:
        return 'j_hiptwist_' + side
    if 'armtwist' in low:
        return 'j_shouldertwist_' + side
    return None

def map_bones_body(model, long_hair='chest', head_bones=(), bone_rules=(), chains=()):
    """PMX bone index -> COD body target bone name.
    long_hair: 'chest' = hair / veil hanging below the neck is skinned to AND placed by the chest frame;
    'head' = skinned to j_spine4 but placed by the head frame (target 'j_spine4~head'): keeps the shape the
    model hangs in (the chest frame rotates/stretches it - one model's veil stuck out backwards).
    head_bones: bone-name prefixes skinned rigidly to the head, whole chain (a veil that should turn with the
    head like the hair, e.g. a veil prefix 'ts_') = bone_rules [{"prefix": p, "skin": "head"}].
    bone_rules: [{"prefix": str, "skin": COD bone (optional), "place": frame (optional)}] for whole chains,
    applied last. skin = the bone it moves with; place = the frame that positions it in the bind pose
    (e.g. "back_mid" for things hanging off the chest: the j_spine4 frame rotates ~20 deg to follow the neck
    and flings long back pieces outwards, e.g. long straps or back cloth; "pelvis" skin for a skirt
    chain hanging from 上半身2, e.g. qz_). "match" (regex, full name) instead of "prefix" picks single
    chains out of a ring named <prefix>_<level>_<chain> (e.g. a back skirt qz_*_0..3/16..18 -> back_mid)."""
    explicit = body_explicit_map()
    bones = model.bones
    neck_y = bones[model.bone_index['首']]['pos'][1]
    head_i = model.bone_index['頭']
    waist_y = bones[model.bone_index['上半身']]['pos'][1]
    rules = [{'prefix': p, 'skin': 'head'} for p in head_bones] + list(bone_rules)

    def is_under(i, anc):
        seen = 0
        while i >= 0 and seen < 512:
            if i == anc:
                return True
            i = bones[i]['parent']
            seen += 1
        return False

    out = {}
    for i, b in enumerate(bones):
        name = b['name']
        t = explicit.get(name) or english_helper(name)
        if t is None and i != head_i and is_under(i, head_i) and b['pos'][1] < neck_y:
            # long hair hanging below the neck follows the chest, not the head
            t = 'j_spine4~head' if long_hair == 'head' else 'j_spine4'
        if t is None:
            j = b['parent']
            hops = 0
            while j >= 0 and hops < 512:
                t = explicit.get(bones[j]['name']) or english_helper(bones[j]['name'])
                if t:
                    break
                j = bones[j]['parent']
                hops += 1
            if t == 'back_low' and b['pos'][1] < waist_y:
                # skirt / waist-cloth physics chains parented to 上半身: below the waist they must
                # follow the hips, not the rib cage (otherwise the legs swing through the skirt)
                t = 'pelvis'
        t = t or 'pelvis'
        for r in rules:
            if (name.startswith(r['prefix']) if 'prefix' in r else re.fullmatch(r['match'], name)):
                t = r.get('skin') or t.partition('~')[0]
                if r.get('place'):
                    t = t + '~' + r['place']
                break
        out[i] = t
    if chains:
        # kept chain bones (secondary motion baked into the player anims): every PMX bone whose nearest
        # chain-or-explicit ancestor (itself included) is a listed chain bone skins to that chain bone,
        # placed by the frame its first bone had without the chain (vertex positions stay unchanged)
        mark = {}
        for c in chains:
            first = model.bone_index[c['bones'][0]]
            place = c.get('place') or out[first].partition('~')[2] or out[first].partition('~')[0]
            for k, bn in enumerate(c['bones']):
                mark[model.bone_index[bn]] = '%s~%s' % (chain_bone_name(c, k), place)
        for i, b in enumerate(bones):
            j, hops = i, 0
            while j >= 0 and hops < 512:
                if j in mark:
                    out[i] = mark[j]
                    break
                if explicit.get(bones[j]['name']) or english_helper(bones[j]['name']):
                    break
                j = bones[j]['parent']
                hops += 1
    return out

def chain_bone_name(c, k):
    return 'j_sk_%s_%d' % (c['name'], k + 1)

def add_chain_bones(sk, model, chains, bmap, frames, P, log=print):
    """Append the chain bones to the template skeleton: node k is a child of node k-1 (the first one of
    c['parent']), local rotation identity (= the parent's orientation in the bind pose), placed where the
    PMX bone lands through the chain's placement frame. Baked anim tracks rotate these in that frame."""
    nodes = sk.g['nodes']
    index = {n.get('name'): i for i, n in enumerate(nodes)}
    for c in chains:
        if c['parent'] not in index:
            raise SystemExit('chain %s: parent bone %r is not in the skeleton' % (c['name'], c['parent']))
        par = index[c['parent']]
        for k, bn in enumerate(c['bones']):
            nm = chain_bone_name(c, k)
            place = bmap[model.bone_index[bn]].partition('~')[2]
            pos = frames[frame_for_target(place)].point(P(bn))
            PR, Pt = sk.world[par]
            local = mvec(transpose(PR), sub(pos, Pt))
            nodes.append({'name': nm, 'translation': list(local), 'rotation': [0.0, 0.0, 0.0, 1.0]})
            ni = len(nodes) - 1
            nodes[par].setdefault('children', []).append(ni)
            sk.parent[ni] = par
            sk.joint_nodes.append(ni)
            sk.world[ni] = (PR, pos)
            log('chain bone %-16s <- %-16s parent %-14s at (%.2f, %.2f, %.2f)'
                % (nm, bn, nodes[par]['name'], pos[0], pos[1], pos[2]))
            par = ni
    _skel_recompute(sk)
    sk.joint_names = [nodes[j]['name'] for j in sk.joint_nodes]
    sk.jindex = {n: k for k, n in enumerate(sk.joint_names)}

def body_to_viewhands(t):
    """COD body target -> viewhands target (None = not part of the arms)."""
    for s in ('le', 'ri'):
        if t in ('j_shoulder_' + s, 'j_shouldertwist_' + s) or (s == 'ri' and t == 'shoulder'):
            return 'j_shoulder_' + s
        if t in ('j_elbow_' + s, 'j_wristtwist_' + s, 'j_wrist_' + s):
            return t
    if t.startswith('j_thumb_') or any(t.startswith('j_%s_' % en) for _, en in FINGERS):
        base, n = t.rsplit('_', 1)
        return '%s_%d' % (base, int(n) - 1)
    return None

# ---------------------------------------------------------------- retarget frames

class Frame:
    """Maps a point from (scaled) MMD bind space to COD bind space: o_c + A (v - o_m)."""
    def __init__(self, o_m, o_c, R=I3, S=I3):
        self.o_m, self.o_c, self.R = o_m, o_c, R
        self.A = mmul(R, S)

    def point(self, v):
        return add(self.o_c, mvec(self.A, sub(v, self.o_m)))

FRONT = (1.0, 0.0, 0.0)  # +X = model front, both in converted MMD space and in COD glTF space

def frame_axis(pm0, pm1, pc0, pc1, scale_along=True, radial=1.0, depth=1.0):
    """Rotate bone pm0->pm1 onto pc0->pc1 and stretch along it. radial: thickness around the bone axis.
    depth: extra scale along the model's front axis (applied first, about pm0)."""
    dm, dc = sub(pm1, pm0), sub(pc1, pc0)
    R = rot_between(dm, dc)
    k = length(dc) / length(dm) if scale_along else 1.0
    u = norm(dm)
    S = tuple(tuple(radial * (1 if i == j else 0) + (k - radial) * u[i] * u[j] for j in range(3)) for i in range(3))
    if depth != 1.0:
        S = mmul(S, axis_scale(FRONT, depth))
    return Frame(pm0, pc0, R, S)

def frame_basis(pm0, pm_dir, pm_side, pc0, pc_dir, pc_side, k):
    Bm, Bc = basis(pm_dir, pm_side), basis(pc_dir, pc_side)
    R = mmul(Bc, transpose(Bm))
    S = ((k, 0, 0), (0, k, 0), (0, 0, k))
    return Frame(pm0, pc0, R, S)

def build_frames(P, sk, viewhands, torso_depth=1.0, arm_thick=1.0, shoulder=0.0,
                 stock_shoulder=None):
    """P(name) -> scaled MMD bone position; sk -> COD skeleton. Returns {target: Frame}.
    torso_depth: front-back scale of pelvis..chest; arm_thick: radial scale of upper arm + forearm.
    shoulder: 0..1, narrows the body's shoulders in the MESH only: the clavicle and the top of the upper arm
    are placed toward the PMX model's own width while the bones stay stock. (Moving the shoulder bones
    instead was tested in game: T6 has no standing/crouching left-hand IK, so the left hand came off the gun
    by twice the narrowing, ~4 in.) The upper arm then runs from the narrow shoulder to the stock elbow.
    stock_shoulder: optional {"le": z, "ri": z} with the j_shoulder z BEFORE skeleton.shoulder_bone moved it.
    When given, the mesh target is still lerp(stock_z, PMX_z, shoulder) (i.e. `shoulder` keeps its old
    meaning) and the mesh only fills the part the bone has not already narrowed; it never moves back out
    past the moved bone. Without it the old behavior is unchanged."""
    J = sk.J
    if not viewhands and shoulder:
        def J(name, _J=sk.J):
            p = _J(name)
            for ms, s, _ in SIDES:
                if name == 'j_shoulder_' + s and stock_shoulder and s in stock_shoulder:
                    # The bone may already be narrower than `shoulder`'s target. Keep the old target
                    # (fraction from the STOCK width to the PMX width) and take the narrower of it and the
                    # moved bone: the mesh adds only the remaining part and never widens back out.
                    pz, pmz, sz = abs(p[2]), abs(P(ms + '腕')[2]), abs(stock_shoulder[s])
                    target = sz + (pmz - sz) * shoulder
                    return (p[0], p[1], math.copysign(min(pz, target), p[2]))
                src = {'j_clavicle_' + s: ms + '肩', 'j_shoulder_' + s: ms + '腕'}.get(name)
                if src:
                    z = abs(p[2]) + (abs(P(src)[2]) - abs(p[2])) * shoulder
                    return (p[0], p[1], math.copysign(z, p[2]))
            return p
    F = {}
    if not viewhands:
        F['pelvis'] = Frame(mid(P('左足'), P('右足')), mid(J('j_hip_le'), J('j_hip_ri')),
                            S=axis_scale(FRONT, torso_depth))
        F['back_low'] = frame_axis(P('上半身'), P('上半身1'), J('j_spinelower'), J('j_spineupper'),
                                   depth=torso_depth)
        F['back_mid'] = frame_axis(P('上半身1'), P('上半身2'), J('j_spineupper'), J('j_spine4'),
                                   depth=torso_depth)
        F['j_spine4'] = frame_axis(P('上半身2'), P('首'), J('j_spine4'), J('j_neck'), depth=torso_depth)
        F['neck'] = frame_axis(P('首'), P('頭'), J('j_neck'), J('j_head'))
        F['head'] = Frame(P('頭'), J('j_head'))  # keep the face upright and at original size
    for ms, s, _ in SIDES:
        if not viewhands:
            F['j_clavicle_' + s] = frame_axis(P(ms + '肩'), P(ms + '腕'), J('j_clavicle_' + s), J('j_shoulder_' + s))
            F['j_hip_' + s] = frame_axis(P(ms + '足'), P(ms + 'ひざ'), J('j_hip_' + s), J('j_knee_' + s))
            F['j_knee_' + s] = frame_axis(P(ms + 'ひざ'), P(ms + '足首'), J('j_knee_' + s), J('j_ankle_' + s))
            F['j_ankle_' + s] = Frame(P(ms + '足首'), J('j_ankle_' + s))
        F['j_shoulder_' + s] = frame_axis(P(ms + '腕'), P(ms + 'ひじ'), J('j_shoulder_' + s), J('j_elbow_' + s),
                                          radial=arm_thick)
        F['j_elbow_' + s] = frame_axis(P(ms + 'ひじ'), P(ms + '手首'), J('j_elbow_' + s), J('j_wrist_' + s),
                                       radial=arm_thick)
        # hand: knuckle line names differ between body (index_1) and viewhands (index_0)
        f0 = 0 if viewhands else 1
        mside_m = sub(P(ms + '小指１'), P(ms + '人指１'))
        mside_c = sub(J('j_pinky_%s_%d' % (s, f0)), J('j_index_%s_%d' % (s, f0)))
        dm = sub(P(ms + '中指１'), P(ms + '手首'))
        dc = sub(J('j_mid_%s_%d' % (s, f0)), J('j_wrist_' + s))
        F['j_wrist_' + s] = frame_basis(P(ms + '手首'), dm, mside_m, J('j_wrist_' + s), dc, mside_c,
                                        length(dc) / length(dm))
        chains = [(ms + jp, en) for jp, en in FINGERS] + [(ms + '親指', 'thumb')]
        for jp, en in chains:
            digits = '０１２' if en == 'thumb' else '１２３'
            first = 0 if viewhands else 1
            cod = ['j_%s_%s_%d' % (en, s, first + k) for k in range(3)]
            nxt = 'j_%s_%s_%d' % (en, s, first + 3)
            for k in range(3):
                pm0 = P(jp + digits[k])
                if k < 2:
                    pa, pb = pm0, P(jp + digits[k + 1])
                else:
                    pa, pb = P(jp + digits[1]), P(jp + digits[2])
                if k < 2 or (viewhands and nxt in sk.pos):
                    ca, cb = J(cod[k]), J(cod[k + 1] if k < 2 else nxt)
                else:
                    ca, cb = J(cod[1]), J(cod[2])
                dm, dc = sub(pb, pa), sub(cb, ca)
                F[cod[k]] = frame_basis(pm0, dm, mside_m, J(cod[k]), dc, mside_c, length(dc) / length(dm))
    return F

# ---------------------------------------------------------------- per-character bind pose

SKELETON_KEYS = ('shoulder', 'hip', 'neck', 'spine', 'legs')
# New (2026-11-10): bone-level shoulder narrowing / arm shortening. These are NOT 0..1 fractions:
# shoulder_bone is inches of total shoulder narrowing, arm_bone is a length scale (1 = stock).
SKELETON_BONE_KEYS = ('shoulder_bone', 'arm_bone')

def arm_bone_factors(arm_bone):
    """arm_bone config -> (kL, kR). 1.0 / {"le": kL, "ri": kR} (missing side = 1.0)."""
    if isinstance(arm_bone, dict):
        bad = set(arm_bone) - {'le', 'ri'}
        if bad:
            raise ValueError('arm_bone takes {"le": kL, "ri": kR}, unknown key(s) %s'
                             % ', '.join(sorted(bad)))
        kL, kR = float(arm_bone.get('le', 1.0)), float(arm_bone.get('ri', 1.0))
    elif isinstance(arm_bone, (tuple, list)):
        if len(arm_bone) != 2:
            raise ValueError('arm_bone takes 2 scales (le, ri), got %r' % (arm_bone,))
        kL, kR = float(arm_bone[0]), float(arm_bone[1])
    else:
        kL = kR = float(arm_bone)
    for k in (kL, kR):
        if not math.isfinite(k) or k <= 0.0:
            raise ValueError('arm_bone scale must be > 0 (got %r)' % (arm_bone,))
    return kL, kR

def _skel_recompute(sk):
    sk.world = {}
    for i in range(len(sk.g['nodes'])):
        sk._world(i)
    nodes = sk.g['nodes']
    sk.pos = {nodes[j]['name']: sk.world[j][1] for j in sk.joint_nodes}
    ibm = []
    for j in sk.joint_nodes:
        R, t = sk.world[j]
        Rt = transpose(R)
        ti = mul(mvec(Rt, t), -1)
        ibm.append((Rt[0][0], Rt[1][0], Rt[2][0], 0.0, Rt[0][1], Rt[1][1], Rt[2][1], 0.0,
                    Rt[0][2], Rt[1][2], Rt[2][2], 0.0, ti[0], ti[1], ti[2], 1.0))
    sk.ibm = ibm

def _skel_node(sk, name):
    for i, n in enumerate(sk.g['nodes']):
        if n.get('name') == name:
            return i, n
    raise KeyError(name)

def _skel_scale_to(sk, bone, axis, target, log):
    """Scale the bone's local translation (direction kept) so that world[axis] of the joint = target."""
    i, n = _skel_node(sk, bone)
    PR, Pt = sk.world[sk.parent[i]]
    t = n.get('translation', [0, 0, 0])
    f = (target - Pt[axis]) / mvec(PR, t)[axis]
    n['translation'] = [c * f for c in t]
    _skel_recompute(sk)
    log.append('%-18s length x%.3f' % (bone, f))

def _skel_move_to(sk, bone, axis, target, log):
    """Move the joint so that world[axis] = target (through its local translation; children follow)."""
    i, n = _skel_node(sk, bone)
    PR, Pt = sk.world[sk.parent[i]]
    w = list(sk.world[i][1])
    d = target - w[axis]
    w[axis] = target
    n['translation'] = list(mvec(transpose(PR), sub(tuple(w), Pt)))
    _skel_recompute(sk)
    log.append('%-18s moved %+.2f on %s' % (bone, d, 'xyz'[axis]))

def _skel_scale_len(sk, bone, f, log):
    """Scale the bone's local translation (its distance to the parent joint) by f."""
    i, n = _skel_node(sk, bone)
    n['translation'] = [c * f for c in n.get('translation', [0, 0, 0])]
    _skel_recompute(sk)
    log.append('%-18s length x%.3f' % (bone, f))

def adjust_skeleton(sk, P, shoulder=0.0, hip=0.0, neck=0.0, spine=0.0, legs=0.0,
                    shoulder_bone=0.0, arm_bone=1.0):
    """Move joints of the stock body bind pose toward the PMX model's own proportions; 0 = stock,
    1 = the model's joint. Only local translations change, bone orientations stay stock: T6 applies anim
    rotations as absolute and anim translations as OFFSETS to the model's own XModel.trans (stock body
    anims translate only root / tag / helper bones), so stock animations keep these proportions.
    shoulder: clavicle root + shoulder joint sideways; hip: hip joints sideways;
    neck: j_neck / j_head height and the shoulder line height (fixes the long neck).
    legs: thigh / shin / foot lengths toward the model's, then j_mainroot drops so the ankles sit at the
    model's own ankle height (feet stay on the ground; stock anims translate j_mainroot by OFFSETS, crouch
    -19 in). Done first, so spine / neck are measured from the new hips. Returns a log.
    NOTE: the build passes shoulder=0 here and narrows the shoulders in the mesh (build_frames): moved
    shoulder bones put the left hand ~4 in off the gun in game (no standing left-hand IK in T6). The neck
    option lifts both clavicles equally, which keeps both hands on the gun (checked against stock anims).
    shoulder_bone: total shoulder narrowing in inches (each side moves in by half), implemented exactly
    like research/shoulderB/shoulder_b.py: shorten the local translation j_clavicle -> j_shoulder by
    |t| - shoulder_bone/2 along its own direction (the clavicle root stays). This is the opt-in bone move;
    `shoulder` keeps its old mesh-only meaning. arm_bone: upper arm (j_elbow) + forearm (j_wrist) local
    translation scale, 1.0 = stock, or {"le": kL, "ri": kR}. The body's build_frames runs on the already
    adjusted sk, so placed vertices follow both new options; with both shoulder options the mesh only
    fills the remaining gap to the PMX width (see build_frames). Viewhands are never adjusted by the build.
    """
    log = []
    kL, kR = arm_bone_factors(arm_bone)
    if not (shoulder or hip or neck or spine or legs or shoulder_bone or kL != 1.0 or kR != 1.0):
        return log
    J = sk.J
    X, Y, Z = 0, 1, 2
    lerp = lambda a, b, t: a + (b - a) * t
    if legs:
        stock_ankle = sum(J('j_ankle_' + s)[Y] for _, s, _ in SIDES) / 2
        model_ankle = sum(P(ms + '足首')[Y] for ms, _, _ in SIDES) / 2
        for ms, s, _ in SIDES:
            for bone, pa, pb in (('j_knee_' + s, ms + '足', ms + 'ひざ'), ('j_ankle_' + s, ms + 'ひざ', ms + '足首'),
                                 ('j_ball_' + s, ms + '足首', ms + 'つま先')):
                try:
                    lm = length(sub(P(pb), P(pa)))
                except KeyError:
                    continue
                i, n = _skel_node(sk, bone)
                ls = length(tuple(n.get('translation', [0, 0, 0])))
                if ls > 1e-6 and lm > 1e-6:
                    _skel_scale_len(sk, bone, lerp(1.0, lm / ls, legs), log)
        now = sum(J('j_ankle_' + s)[Y] for _, s, _ in SIDES) / 2
        _skel_move_to(sk, 'j_mainroot', Y, J('j_mainroot')[Y] + lerp(stock_ankle, model_ankle, legs) - now, log)
    stock_sh = {s: J('j_shoulder_' + s) for _, s, _ in SIDES}
    lift = 0.0  # how far the chest (j_spine4) moved up (the clavicles moved with it)
    if spine:
        # spine: waist (j_spinelower) and chest (j_spine4) toward the model's own torso, measured from the
        # hip joints (legs keep the stock length). Height: anime torsos are short (e.g. waist..chest 6.2 in
        # vs stock 9.3 -> 1.5x stretched waist). Front/back: MMD spines sit ~1.6 in in front of the hip
        # joints, stock ones right above them; without this the skirt (pelvis) and the belly (back_low)
        # do not meet. Both arms move together, so the hands stay on the gun (as with neck).
        hm = mid(P('左足'), P('右足'))
        hc = mid(J('j_hip_le'), J('j_hip_ri'))
        def target(src):
            return (hc[X] + (P(src)[X] - hm[X]) * 1.0, hc[Y] + P(src)[Y] - hm[Y])
        s4 = J('j_spine4')[Y]
        sl, su = J('j_spinelower'), J('j_spineupper')
        frac = (su[Y] - sl[Y]) / (s4 - sl[Y])  # where j_spineupper sits between waist and chest
        wx, wy = target('上半身')
        cx, cy = target('上半身2')
        _skel_move_to(sk, 'j_spinelower', X, lerp(sl[X], wx, spine), log)
        _skel_move_to(sk, 'j_spinelower', Y, lerp(sl[Y], wy, spine), log)
        new4 = (lerp(J('j_spine4')[X], cx, spine), lerp(s4, cy, spine))
        nl = J('j_spinelower')
        _skel_move_to(sk, 'j_spineupper', X, lerp(nl[X], new4[0], frac), log)
        _skel_move_to(sk, 'j_spineupper', Y, lerp(nl[Y], new4[1], frac), log)
        _skel_move_to(sk, 'j_spine4', X, new4[0], log)
        _skel_move_to(sk, 'j_spine4', Y, new4[1], log)
        lift = J('j_spine4')[Y] - s4
        # with spine, neck heights are taken relative to the (moved) chest instead of absolute
        off = J('j_spine4')[Y] - P('上半身2')[Y]
    else:
        off = 0.0
    if neck:
        _skel_scale_to(sk, 'j_neck', Y, lerp(J('j_neck')[Y], P('首')[Y] + off, neck), log)
        _skel_scale_to(sk, 'j_head', Y, lerp(J('j_head')[Y], P('頭')[Y] + off, neck), log)
    for ms, s, _ in SIDES:
        sg = math.copysign(1.0, stock_sh[s][Z])
        if shoulder or neck:
            _skel_move_to(sk, 'j_clavicle_' + s, Z,
                          sg * lerp(abs(J('j_clavicle_' + s)[Z]), abs(P(ms + '肩')[Z]), shoulder), log)
            dy = neck * (P(ms + '腕')[Y] + off - (stock_sh[s][Y] + lift))
            _skel_move_to(sk, 'j_clavicle_' + s, Y, J('j_clavicle_' + s)[Y] + dy, log)
            _skel_scale_to(sk, 'j_shoulder_' + s, Z,
                           sg * lerp(abs(stock_sh[s][Z]), abs(P(ms + '腕')[Z]), shoulder), log)
            # deform helper bone near the shoulder (animated with offsets): follow the shoulder halfway
            i, _ = _skel_node(sk, 'j_shoulderraise_' + s)
            w = sk.world[i][1]
            dz = abs(stock_sh[s][Z]) - abs(J('j_shoulder_' + s)[Z])
            _skel_move_to(sk, 'j_shoulderraise_' + s, Z, w[Z] - sg * 0.5 * dz, log)
            _skel_move_to(sk, 'j_shoulderraise_' + s, Y, w[Y] + dy, log)
        if hip:
            hz = J('j_hip_' + s)[Z]
            _skel_scale_to(sk, 'j_hip_' + s, Z, math.copysign(lerp(abs(hz), abs(P(ms + '足')[Z]), hip), hz), log)
    if shoulder_bone:
        # Bone-level narrowing (opt-in, off by default): same operation as shoulder_b.py's
        # modified_translations(): j_clavicle -> j_shoulder is the local segment; keep its direction and
        # shorten it by shoulder_bone/2 per side, so each shoulder joint moves toward the body centre.
        # Applied last so the neck/spine/hip code above (which may scale j_shoulder by a Z target) does not
        # undo it. skeleton.shoulder stays mesh-only; build_frames reads these new sk.J positions.
        for _, s, _ in SIDES:
            i, n = _skel_node(sk, 'j_shoulder_' + s)
            v = tuple(n.get('translation', [0.0, 0.0, 0.0]))
            lv = length(v)
            if lv > 1e-9:
                n['translation'] = [c * (max(0.05, lv - 0.5 * shoulder_bone) / lv) for c in v]
                _skel_recompute(sk)
                log.append('%-18s length %+.2f in (shoulder_bone)' % ('j_shoulder_' + s,
                                                                      length(n['translation']) - lv))
    if kL != 1.0 or kR != 1.0:
        # Upper arm + forearm local translations scale by k (rotations stay the animation's absolute
        # quats), exactly as shoulder_b.py. The wrist/hand mesh frames follow through sk.J.
        for _, s, _ in SIDES:
            k = kL if s == 'le' else kR
            if k != 1.0:
                for b in ('j_elbow_' + s, 'j_wrist_' + s):
                    _skel_scale_len(sk, b, k, log)
    return log

def frame_for_target(t):
    if t == 'shoulder':
        return 'j_shoulder_ri'
    for s in ('le', 'ri'):
        if t == 'j_shouldertwist_' + s:
            return 'j_shoulder_' + s
        if t == 'j_wristtwist_' + s:
            return 'j_elbow_' + s
        if t == 'j_hiptwist_' + s:
            return 'j_hip_' + s
        if t == 'j_ball_' + s:
            return 'j_ankle_' + s
    return t

# ---------------------------------------------------------------- conversion

def conv_point(p, s):
    """MMD (left-handed, +X = model left, -Z = front) -> COD glTF (Y up, +X front, -Z = model left)."""
    return (-p[2] * s, p[1] * s, -p[0] * s)

def conv_dir(n):
    return (-n[2], n[1], -n[0])

def ascii_name(s, fallback):
    table = {'顔': 'face', '頭部細部': 'facedetail'}
    if s in table:
        return table[s]
    a = ''.join(c for c in s.lower() if c.isascii() and (c.isalnum() or c == '_'))
    return a or fallback

def unique_ascii(items, fallback):
    """ascii_name for a list of (key, source name); different keys whose ASCII names collide (e.g. the
    Chinese-only names 身体1.png / 衣服1.png both -> "1", seen on one model: the clothes got the body
    texture) get a suffix. Names that do not collide stay as before, so existing builds are unchanged."""
    out, owner = [], {}
    for i, (key, src) in enumerate(items):
        n = ascii_name(src, fallback % i)
        if owner.get(n, key) != key:
            n = '%s_%s' % (n, fallback % i)
        owner.setdefault(n, key)
        out.append(n)
    return out

def material_ascii_names(model):
    return unique_ascii([(mi, m['name']) for mi, m in enumerate(model.materials)], 'm%d')

def body_point_fn(model, scale):
    """P(name) -> scaled bone position. A model without the optional bone 上半身1 gets a virtual one at the
    midpoint of 上半身 and 上半身2 (no vertex is weighted to it; back_mid keeps its stock frame)."""
    def P(name):
        if name == '上半身1' and name not in model.bone_index:
            a = model.bones[model.bone_index['上半身']]['pos']
            b = model.bones[model.bone_index['上半身2']]['pos']
            return conv_point(tuple((x + y) / 2 for x, y in zip(a, b)), scale)
        return conv_point(model.bones[model.bone_index[name]]['pos'], scale)
    return P

def cloth_wrap(model, scale, vw, wrap, log=print):
    """Weight transfer for skirts: a cloth vertex blends its own (mapped) weights with the averaged weights
    of the body vertices around it - fully at <= near inches, not at all beyond far. Close to the body the
    cloth then moves (and is placed) exactly like the skin under it, so hips / thighs / a bending waist
    no longer poke through a skirt that is rigid on the pelvis. wrap = {"cloth": [material idx],
    "body": [material idx], "near": in, "far": in}. Modifies vw (per-vertex {target: weight}) in place."""
    near, far = float(wrap.get('near', 0.75)), float(wrap.get('far', 3.0))
    # "keep": [COD targets] - cloth verts mostly (> half) on these keep their own weights (e.g. a back
    # skirt rides on back_mid so it lifts off the hips when bending; wrapping would glue it back to the hips)
    keep = set(wrap.get('keep', ()))
    def verts(ms):
        out = set()
        for mi in ms:
            a, b = model.materials[int(mi)]['faces']
            for f in model.faces[a:b]:
                out.update(f)
        return out
    body, cloth = verts(wrap.get('body', [])), verts(wrap.get('cloth', [])) - verts(wrap.get('body', []))
    if wrap.get('bones'):
        # "bones": regex (full PMX bone name) - only cloth verts with > half their weight on matching bones
        # (e.g. hip-side panels, without the long ribbons of the same material)
        rx = re.compile(wrap['bones'])
        def on_bones(v):
            w = model.weights[v]
            tot = sum(x for _, x in w) or 1.0
            return sum(x for bi, x in w if rx.fullmatch(model.bones[bi]['name'])) > 0.5 * tot
        cloth = {v for v in cloth if on_bones(v)}
    pos = {v: conv_point(model.pos[v], scale) for v in body | cloth}
    cell = 1.0
    grid = {}
    for v in body:
        grid.setdefault(tuple(int(math.floor(c / cell)) for c in pos[v]), []).append(v)
    reach = int(math.ceil(far / cell))
    changed = 0
    kept = 0
    for v in cloth:
        if keep:
            tot = sum(vw[v].values()) or 1.0
            if sum(x for bt, x in vw[v].items() if bt.partition('~')[0] in keep) > 0.5 * tot:
                kept += 1
                continue
        k = tuple(int(math.floor(c / cell)) for c in pos[v])
        cand = []
        for dx in range(-reach, reach + 1):
            for dy in range(-reach, reach + 1):
                for dz in range(-reach, reach + 1):
                    for b in grid.get((k[0] + dx, k[1] + dy, k[2] + dz), ()):
                        d = length(sub(pos[b], pos[v]))
                        if d < far:
                            cand.append((d, b))
        if not cand:
            continue
        cand.sort()
        d0 = cand[0][0]
        t = 1.0 if d0 <= near else (far - d0) / (far - near)
        # average the body weights within 1 in of the nearest one (smooth between the legs)
        acc, wsum = {}, 0.0
        for d, b in cand:
            if d > d0 + 1.0:
                break
            g = 1.0 / (0.25 + d)
            tot = sum(vw[b].values()) or 1.0
            for bt, x in vw[b].items():
                acc[bt] = acc.get(bt, 0.0) + g * x / tot
            wsum += g
        own = vw[v]
        tot = sum(own.values()) or 1.0
        new = {bt: (1 - t) * x / tot for bt, x in own.items()}
        for bt, x in acc.items():
            new[bt] = new.get(bt, 0.0) + t * x / wsum
        vw[v] = new
        changed += 1
    log('cloth wrap: %d of %d cloth verts take body weights (near %.2f in, far %.2f in)'
        % (changed, len(cloth), near, far) + (', %d kept on %s' % (kept, ','.join(sorted(keep))) if keep else ''))

def cloth_push(model, scale, push, vertex, out_pos, out_nrm, log=print):
    """Rest-pose clearance for tight cloth (towels, swimsuits): where the cloth sat outside the skin in the
    source model (clearance s0 > 0 along the nearest skin vertex's normal) but the COD conversion left it
    inside (s1 < target), move the cloth vertex out along the skin normal. push = {"cloth": [material idx],
    "body": [material idx], "margin": in (default 0.15), "max": in (default 3.0)}. Positions only (weights
    are untouched, so the offset follows the skinning in every pose)."""
    margin, cap = float(push.get('margin', 0.15)), float(push.get('max', 3.0))
    def verts(ms):
        out = set()
        for mi in ms:
            a, b = model.materials[int(mi)]['faces']
            for f in model.faces[a:b]:
                out.update(f)
        return out
    body = verts(push.get('body', []))
    cloth = verts(push.get('cloth', [])) - body
    for v in body | cloth:
        vertex(v)
    src = {v: conv_point(model.pos[v], scale) for v in body | cloth}
    grid = {}
    for b in body:
        grid.setdefault(tuple(int(math.floor(c)) for c in src[b]), []).append(b)
    moved, worst = 0, 0.0
    for v in cloth:
        k = tuple(int(math.floor(c)) for c in src[v])
        best = None
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for b in grid.get((k[0] + dx, k[1] + dy, k[2] + dz), ()):
                        d = length(sub(src[b], src[v]))
                        if best is None or d < best[0]:
                            best = (d, b)
        if not best or best[0] > 1.0:
            continue
        b = best[1]
        n0 = norm(conv_dir(model.nrm[b]))
        s0 = dot(sub(src[v], src[b]), n0)
        if s0 <= 0:
            continue
        s1 = dot(sub(out_pos[v], out_pos[b]), out_nrm[b])
        target = max(s0, margin)
        if s1 < target:
            d = min(target - s1, cap)
            out_pos[v] = add(out_pos[v], mul(out_nrm[b], d))
            moved += 1
            worst = max(worst, d)
    log('cloth push: %d of %d cloth verts moved out (max %.2f in, margin %.2f in)' % (moved, len(cloth), worst, margin))


def thumb_slimming(sk, out_pos, out_w, k, inward=0.0, log=print):
    """Viewhands only: slim the thumb root. The Snowbreak hands have a fat thenar (thumb ball) on a coarse
    mesh that reads as a swollen thumb base next to the stock hands. Every vertex weighted to j_thumb_<s>_0 is
    pulled toward the axis j_thumb_<s>_0 -> j_thumb_<s>_1 by k * weight (bind pose, so every pose follows)."""
    n = 0
    for s in ('le', 'ri'):
        a, b = 'j_thumb_%s_0' % s, 'j_thumb_%s_1' % s
        if a not in sk.pos or b not in sk.pos:
            continue
        p0, p1 = sk.pos[a], sk.pos[b]
        u = norm(sub(p1, p0))
        # palm direction: from the thumb root toward the middle-finger knuckle, minus its component along the thumb axis
        mid = sk.pos['j_mid_%s_0' % s]
        pd = sub(mid, p0)
        pd = norm(sub(pd, mul(u, dot(pd, u))))
        for vi, ws in out_w.items():
            w0 = sum(x for t, x in ws if t == a)
            if w0 <= 0 or vi not in out_pos:
                continue
            r = sub(out_pos[vi], p0)
            t = dot(r, u)
            perp = sub(r, mul(u, t))
            out_pos[vi] = add(add(add(p0, mul(u, t)), mul(perp, 1.0 - k * w0)), mul(pd, inward * w0))
            n += 1
    log('thumb slim: %d viewhands verts pulled toward the thumb axis (k %.2f, %.2f in toward the palm)' % (n, k, inward))


def forearm_thicken(sk, out_pos, k, log=print):
    """Viewhands only: the Snowbreak forearm / wrist is much thinner than the stock arm. Radial scale around the
    elbow -> wrist axis: 1 at the elbow end, k from 0.35 to 0.9 of the forearm, back to 1 by 1.25 (palm), so the
    wrist is thickened but the hand and fingers keep their size."""
    n = 0
    for s in ('le', 'ri'):
        e, w = sk.pos['j_elbow_' + s], sk.pos['j_wrist_' + s]
        L = length(sub(w, e))
        u = norm(sub(w, e))
        for vi, p in list(out_pos.items()):
            r = sub(p, e)
            t = dot(r, u)
            tt = t / L
            if tt < 0.0 or tt > 1.25:
                continue
            perp = sub(r, mul(u, t))
            if length(perp) > 6.0:      # the other arm / unrelated geometry
                continue
            if tt < 0.35:
                f = 1.0 + (k - 1.0) * smoothstep(0.0, 0.35, tt) * 0.5
            elif tt <= 0.9:
                f = 1.0 + (k - 1.0) * (0.5 + 0.5 * smoothstep(0.35, 0.9, tt))
            else:
                f = 1.0 + (k - 1.0) * (1.0 - smoothstep(0.9, 1.25, tt))
            out_pos[vi] = add(add(e, mul(u, t)), mul(perp, f))
            n += 1
    log('viewhands forearm thicken: %d verts (k %.2f)' % (n, k))


JOINT_FIX_DEFAULT = {'knee': 2.0, 'elbow': 2.0}
JOINT_FIX_CENTER = 0.25  # transition centre, inches into the lower segment (hand-rigged PMX / stock profile)


def smoothstep(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def joint_fix_weights(sk, out_pos, out_w, cfg, log=print):
    """Re-profile the upper/lower-bone weight transition at the knees and elbows (body only; bind shape unchanged).
    Game rigs (Snowbreak / UE) spread it over ~6-8 in and keep the limb's volume with pose-driven corrective bones
    (Bone_knee_*, Bone_Forearm_*) that BO2 cannot drive: mapped to their parent joint, the limb bends like a
    rubber hose. Every vertex weighted only to the two segments of a joint, between 75% of the upper and 75% of
    the lower segment length, gets the lower segment's share smoothstep(c - h, c + h, s): s = signed distance
    along the limb axis, c = +0.25 in, h = half width. h 2.0 matches stock and standard MMD weights
    (~0 at -2 in, ~0.5 at +0.25, ~1 at +2.5). Narrower (1.25 / 1.5, first test) pinched the inner elbow
    and left a bump where it faded back to the game weights (tested in game). The split inside each segment
    keeps its proportions, except that the forearm twist bone gets nothing above the elbow and ramps in over the
    first 3 in below it (the game's elbow correctives Bone_Forearm_* sit there, partly ABOVE the elbow).
    cfg: true or {"knee": h, "elbow": h} (inches; 0 = leave that joint)."""
    cfg = dict(JOINT_FIX_DEFAULT, **(cfg if isinstance(cfg, dict) else {}))
    bad = set(cfg) - set(JOINT_FIX_DEFAULT)
    if bad:
        raise SystemExit('"joint_fix" takes knee / elbow half widths in inches (got %r)' % sorted(bad))
    J = sk.J
    specs = []
    for _, sd, _ in SIDES:
        up_arm = ['j_shoulder_' + sd, 'j_shouldertwist_' + sd] + (['shoulder'] if sd == 'ri' else [])
        main_up_arm = 'j_shoulder_le' if sd == 'le' else 'shoulder'
        specs.append(('knee', ['j_hip_' + sd, 'j_hiptwist_' + sd], 'j_hip_' + sd,
                      ['j_knee_' + sd, 'j_knee_bulge_' + sd], 'j_knee_' + sd, None,
                      J('j_hip_' + sd), J('j_knee_' + sd), J('j_ankle_' + sd), 4.5))
        specs.append(('elbow', up_arm, main_up_arm, ['j_elbow_' + sd, 'j_wristtwist_' + sd], 'j_elbow_' + sd,
                      'j_wristtwist_' + sd, J('j_shoulder_' + sd), J('j_elbow_' + sd), J('j_wrist_' + sd), 3.5))
    changed = {}
    for kind, up, main_up, lo, main_lo, twist, a, b, c, radius in specs:
        h = float(cfg[kind])
        if h <= 0:
            continue
        group = set(up) | set(lo)
        n_ax = norm(add(norm(sub(b, a)), norm(sub(c, b))))
        lo_lim, hi_lim = -0.75 * length(sub(b, a)), 0.75 * length(sub(c, b))
        for vi, ws in out_w.items():
            tot = sum(x for _, x in ws)
            if tot <= 0 or sum(x for t, x in ws if t in group) < 0.999 * tot:
                continue
            v = out_pos[vi]
            sv = dot(sub(v, b), n_ax)
            if not lo_lim <= sv <= hi_lim:
                continue
            def seg_d(p, q):
                d = sub(q, p)
                t = max(0.0, min(1.0, dot(sub(v, p), d) / (dot(d, d) or 1.0)))
                return length(sub(v, add(p, mul(d, t))))
            if min(seg_d(a, b), seg_d(b, c)) > radius:
                continue
            wu = {t: x for t, x in ws if t in up}
            wl = {t: x for t, x in ws if t in lo}
            if twist and twist in wl:
                cap = smoothstep(0.0, 3.0, sv) * sum(wl.values())
                if wl[twist] > cap:
                    wl[main_lo] = wl.get(main_lo, 0.0) + wl[twist] - cap
                    wl[twist] = cap
            su, sl = sum(wu.values()), sum(wl.values())
            f = smoothstep(JOINT_FIX_CENTER - h, JOINT_FIX_CENTER + h, sv)
            new = {}
            for grp, sg, main, share in ((wu, su, main_up, 1 - f), (wl, sl, main_lo, f)):
                if share <= 0:
                    continue
                if sg > 0:
                    for t, x in grp.items():
                        if x > 0:
                            new[t] = new.get(t, 0.0) + tot * share * x / sg
                else:
                    new[main] = new.get(main, 0.0) + tot * share
            items = sorted(new.items(), key=lambda kv: -kv[1])[:4]
            st = sum(x for _, x in items) or 1.0
            out_w[vi] = [(t, x / st) for t, x in items if x > 0]
            changed[kind] = changed.get(kind, 0) + 1
    log('joint fix: %s' % (', '.join('%s %d verts (h %.2f in)' % (k, n, float(cfg[k])) for k, n in sorted(changed.items()))
                           or 'no limb verts in this model'))


def convert_mesh(model, sk, scale, viewhands, mat_asset_names, only_materials=None, torso_depth=1.0,
                 arm_thick=1.0, shoulder=0.0, long_hair='chest', head_bones=(), wrap=None, bone_rules=(),
                 chains=(), stock_shoulder=None, joint_fix=None, push=None, thumb_slim=0.0, thumb_in=0.0, vh_arm_thick=1.0, foot_lift=0.0,
                 face_rig=False, log=print):
    """Returns (surfaces, stats). surface = dict(material, pos, nrm, uv, joints, weights, indices).
    chains (body only): kept secondary-motion bones, added to sk (see add_chain_bones).
    stock_shoulder: see build_frames (only needed when shoulder_bone moved the shoulder bones).
    face_rig (body only): Snowbreak face rig -> stock face bones (see FACE_RIG_MAP)."""
    face_cfg = face_rig_config(face_rig)
    face_rig = bool(face_rig) and not viewhands
    rules = (face_rig_rules(model) if face_rig else []) + list(bone_rules or [])
    bmap = map_bones_body(model, long_hair, head_bones, rules, () if viewhands else chains)
    P = body_point_fn(model, scale)
    frames = build_frames(P, sk, viewhands, torso_depth, arm_thick, shoulder, stock_shoulder)
    if chains and not viewhands:
        add_chain_bones(sk, model, chains, bmap, frames, P)
    if face_rig:
        place_face_bones(sk, model, frames, P, log, face_cfg['lid_depth'])

    # per-vertex mapped weights
    vw = []
    for w in model.weights:
        acc = {}
        for b, x in w:
            t = bmap.get(b, 'pelvis')
            if viewhands:
                t = body_to_viewhands(t)
                if t is None:
                    t = '__none__'
            acc[t] = acc.get(t, 0.0) + x
        if face_rig and face_cfg['lid_gain'] != 1.0:
            for t in [t for t in acc if t.startswith('j_eye_lid')]:
                moved = acc[t] * (1.0 - face_cfg['lid_gain'])
                acc[t] -= moved
                acc['head'] = acc.get('head', 0.0) + moved
        vw.append(acc)
    if wrap and not viewhands:
        # a list of wraps runs in order: e.g. outer skirt onto the skin first, then an inner layer onto the
        # (already wrapped) outer skirt + skin so both layers move together (haru's black underskirt, 2026-11-11)
        for w in (wrap if isinstance(wrap, list) else [wrap]):
            cloth_wrap(model, scale, vw, w)

    keep_vert = None
    if viewhands:
        keep_vert = []
        for acc in vw:
            tot = sum(acc.values()) or 1.0
            keep_vert.append(acc.get('__none__', 0.0) / tot < 0.5)

    def final_weights(acc, vi):
        acc = dict(acc)
        if viewhands and '__none__' in acc:
            # leftover non-arm influence: hand it to the nearest arm root
            x = acc.pop('__none__')
            side = 'le' if model.pos[vi][0] > 0 else 'ri'
            acc['j_shoulder_' + side] = acc.get('j_shoulder_' + side, 0.0) + x
        items = sorted(acc.items(), key=lambda kv: -kv[1])[:4]
        tot = sum(x for _, x in items) or 1.0
        return [(t, x / tot) for t, x in items]

    missing = set()
    out_pos, out_nrm, out_w = {}, {}, {}

    def vertex(vi):
        if vi in out_pos:
            return
        ws = final_weights(vw[vi], vi)
        p0 = conv_point(model.pos[vi], scale)
        n0 = conv_dir(model.nrm[vi])
        p = (0.0, 0.0, 0.0)
        n = (0.0, 0.0, 0.0)
        merged = {}
        for t, x in ws:
            bone, _, place = t.partition('~')  # 'skin bone~placement frame'
            fr = frames.get(frame_for_target(place or bone))
            if fr is None:
                missing.add(t)
                fr = Frame(p0, p0)
            p = add(p, mul(fr.point(p0), x))
            n = add(n, mul(mvec(fr.R, n0), x))
            merged[bone] = merged.get(bone, 0.0) + x
        out_pos[vi] = p
        out_nrm[vi] = norm(n)
        out_w[vi] = sorted(merged.items(), key=lambda kv: -kv[1])

    surfaces = []
    for mi, mat in enumerate(model.materials):
        if only_materials is not None and mi not in only_materials:
            continue
        a, b = mat['faces']
        faces = model.faces[a:b]
        if viewhands:
            faces = [f for f in faces if all(keep_vert[v] for v in f)]
        if not faces:
            continue
        chunk_faces = []
        chunk_verts = {}
        def flush():
            if chunk_faces:
                surfaces.append(make_surface(mat_asset_names[mi], chunk_faces, chunk_verts))
        for f in faces:
            new = sum(1 for v in f if v not in chunk_verts)
            if len(chunk_verts) + new > 65000:
                flush()
                chunk_faces, chunk_verts = [], {}
            for v in f:
                if v not in chunk_verts:
                    chunk_verts[v] = len(chunk_verts)
                    vertex(v)
            chunk_faces.append(f)
        flush()

    if foot_lift and not viewhands:
        foot_lifting(sk, out_pos, float(foot_lift))

    if push and not viewhands:
        cloth_push(model, scale, push, vertex, out_pos, out_nrm)

    if joint_fix and not viewhands:
        joint_fix_weights(sk, out_pos, out_w, joint_fix)

    if viewhands and (thumb_slim or thumb_in):
        thumb_slimming(sk, out_pos, out_w, float(thumb_slim), float(thumb_in))
    if viewhands and vh_arm_thick and float(vh_arm_thick) != 1.0:
        forearm_thicken(sk, out_pos, float(vh_arm_thick))

    for s in surfaces:
        order = s.pop('_order')
        s['pos'] = [out_pos[v] for v in order]
        s['nrm'] = [out_nrm[v] for v in order]
        s['uv'] = [model.uv[v] for v in order]
        jw = [out_w[v] for v in order]
        s['joints'] = [[sk.jindex[t] for t, _ in w] + [0] * (4 - len(w)) for w in jw]
        s['weights'] = [[x for _, x in w] + [0.0] * (4 - len(w)) for w in jw]
    stats = {'missing_frames': sorted(missing), 'verts': len(out_pos),
             'tris': sum(len(s['indices']) // 3 for s in surfaces), 'surfaces': len(surfaces)}
    return surfaces, stats

def foot_lifting(sk, out_pos, lift, log=print):
    """foot_lift (inches): high heels put the toes ~1 in below the stock sole (e.g. -1.1 vs stock
    -0.12 at bind). Raise everything below the knee by lift * t, t = 0 at the knee .. 1 at the ankle and
    below (the shin shortens a little, the foot and shoe move up rigidly). Bones are not moved."""
    idx = {n.get('name'): i for i, n in enumerate(sk.g['nodes'])}
    ky = sum(sk.world[idx['j_knee_' + s]][1][1] for s in ('le', 'ri')) / 2
    ay = sum(sk.world[idx['j_ankle_' + s]][1][1] for s in ('le', 'ri')) / 2
    n = 0
    for v, p in out_pos.items():
        if p[1] < ky:
            t = min(1.0, (ky - p[1]) / max(ky - ay, 1e-6))
            out_pos[v] = (p[0], p[1] + lift * t, p[2])
            n += 1
    log('foot lift: %.2f in (knee y %.1f, ankle y %.1f), %d verts' % (lift, ky, ay, n))

def make_surface(material, faces, verts):
    order = [None] * len(verts)
    for v, k in verts.items():
        order[k] = v
    idx = []
    for f in faces:
        # conv_point mirrors (det -1): reverse the winding so front faces stay front faces
        # (checked against the stock glTF: winding must agree with the vertex normals)
        idx.extend((verts[f[0]], verts[f[2]], verts[f[1]]))
    return {'material': material, '_order': order, 'indices': idx}

# ---------------------------------------------------------------- glTF writer

def pruned_joints(sk, surfaces):
    """Weighted joints + their ancestors (attachments: the engine counts every attached model's bones
    into the entity's DObj, limit 160 bones in total)."""
    joint_nodes = sk.g['skins'][0]['joints']
    jset = set(joint_nodes)
    closure = set()
    for s in surfaces:
        for j, w in zip(s['joints'], s['weights']):
            for a, x in zip(j, w):
                n = joint_nodes[a] if x > 0 else None
                while n in jset and n not in closure:
                    closure.add(n)
                    n = sk.parent.get(n, -1)
    return [k for k, n in enumerate(joint_nodes) if n in closure]

def winding_agreement(surfaces):
    good = total = 0
    for s in surfaces:
        P, N, I = s['pos'], s['nrm'], s['indices']
        for k in range(0, len(I), 3):
            a, b, c = I[k:k + 3]
            d = dot(cross(sub(P[b], P[a]), sub(P[c], P[a])), add(add(N[a], N[b]), N[c]))
            good += d > 0
            total += d != 0
    return good / max(1, total)

def write_gltf(path, sk, surfaces, keep_joint=None):
    """keep_joint: indices into the template joint list to keep (None = full skeleton)."""
    tg = sk.g
    joint_nodes = tg['skins'][0]['joints']
    if keep_joint is None:
        keep_joint = list(range(len(joint_nodes)))
    drop = set(joint_nodes) - set(joint_nodes[k] for k in keep_joint)
    if drop:
        new_index = {old: new for new, old in enumerate(keep_joint)}
        surfaces = [dict(s, joints=[[new_index[a] if w[i] > 0 else 0 for i, a in enumerate(j)]
                                    for j, w in zip(s['joints'], s['weights'])]) for s in surfaces]
    tg = dict(tg, nodes=[dict(n, mesh=0) if i in drop else n for i, n in enumerate(tg['nodes'])])
    blob = bytearray()
    views, accs = [], []

    def push(data, ctype, typ, count, target=None, minmax=None):
        while len(blob) % 4:
            blob.append(0)
        bv = {'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(data)}
        if target:
            bv['target'] = target
        blob.extend(data)
        views.append(bv)
        a = {'bufferView': len(views) - 1, 'componentType': ctype, 'count': count, 'type': typ}
        if minmax:
            a['min'], a['max'] = minmax
        accs.append(a)
        return len(accs) - 1

    # nodes: copy every template node that carries no mesh, keep indices stable
    nodes = []
    remap = {}
    for i, n in enumerate(tg['nodes']):
        if 'mesh' in n:
            continue
        remap[i] = len(nodes)
        nodes.append(dict(n))
    for n in nodes:
        if 'children' in n:
            n['children'] = [remap[c] for c in n['children'] if c in remap]
    root = remap[tg['scenes'][0]['nodes'][0]]
    joints = [remap[joint_nodes[k]] for k in keep_joint]
    ibm = b''.join(struct.pack('<16f', *sk.ibm[k]) for k in keep_joint)
    ibm_acc = push(ibm, 5126, 'MAT4', len(keep_joint))

    mats = []
    mat_index = {}
    meshes = []
    for k, s in enumerate(surfaces):
        if s['material'] not in mat_index:
            mat_index[s['material']] = len(mats)
            mats.append({'name': s['material'], 'pbrMetallicRoughness': {'metallicFactor': 0.0}, 'doubleSided': True})
        n = len(s['pos'])
        mn = [min(p[c] for p in s['pos']) for c in range(3)]
        mx = [max(p[c] for p in s['pos']) for c in range(3)]
        a_pos = push(b''.join(struct.pack('<3f', *p) for p in s['pos']), 5126, 'VEC3', n, 34962, (mn, mx))
        a_nrm = push(b''.join(struct.pack('<3f', *p) for p in s['nrm']), 5126, 'VEC3', n, 34962)
        a_col = push(struct.pack('<4f', 1, 1, 1, 1) * n, 5126, 'VEC4', n, 34962)
        a_uv = push(b''.join(struct.pack('<2f', *p) for p in s['uv']), 5126, 'VEC2', n, 34962)
        a_j = push(b''.join(struct.pack('<4B', *j) for j in s['joints']), 5121, 'VEC4', n, 34962)
        a_w = push(b''.join(struct.pack('<4f', *w) for w in s['weights']), 5126, 'VEC4', n, 34962)
        a_i = push(struct.pack('<%dH' % len(s['indices']), *s['indices']), 5123, 'SCALAR', len(s['indices']), 34963)
        meshes.append({'primitives': [{'attributes': {'POSITION': a_pos, 'NORMAL': a_nrm, 'COLOR_0': a_col,
                                                      'TEXCOORD_0': a_uv, 'JOINTS_0': a_j, 'WEIGHTS_0': a_w},
                                       'indices': a_i, 'material': mat_index[s['material']]}]})
        nodes.append({'name': 'surf%d' % k, 'mesh': k, 'skin': 0})
        nodes[root].setdefault('children', []).append(len(nodes) - 1)

    g = {'asset': {'version': '2.0', 'generator': 'CharForge (OAT layout)'},
         'scene': 0, 'scenes': [{'nodes': [root]}], 'nodes': nodes, 'meshes': meshes, 'materials': mats,
         'skins': [{'inverseBindMatrices': ibm_acc, 'skeleton': remap[tg['skins'][0].get('skeleton', 0)], 'joints': joints}],
         'accessors': accs, 'bufferViews': views,
         'buffers': [{'byteLength': len(blob),
                      'uri': 'data:application/octet-stream;base64,' + base64.b64encode(bytes(blob)).decode()}]}
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as fp:
        json.dump(g, fp, separators=(',', ':'))
    return len(joints)

def read_glb_surfaces(path, sk):
    """Read a Blender-exported GLB (CharForge LOD) back into surfaces on the template skeleton."""
    b = open(path, 'rb').read()
    jl = struct.unpack_from('<I', b, 12)[0]
    g = json.loads(b[20:20 + jl])
    bl = struct.unpack_from('<I', b, 20 + jl)[0]
    bufs = [b[28 + jl:28 + jl + bl]]
    names = [g['nodes'][j]['name'] for j in g['skins'][0]['joints']]
    surfaces = []
    for mesh in g['meshes']:
        for p in mesh['primitives']:
            A = p['attributes']
            J = gltf_accessor(g, bufs, A['JOINTS_0'])
            W = gltf_accessor(g, bufs, A['WEIGHTS_0'])
            joints, weights = [], []
            for j, w in zip(J, W):
                tot = sum(w) or 1.0
                joints.append([sk.jindex[names[x]] if y > 0 else 0 for x, y in zip(j, w)])
                weights.append([y / tot for y in w])
            surfaces.append({'material': g['materials'][p['material']]['name'],
                             'pos': gltf_accessor(g, bufs, A['POSITION']),
                             'nrm': [norm(n) for n in gltf_accessor(g, bufs, A['NORMAL'])],
                             'uv': gltf_accessor(g, bufs, A['TEXCOORD_0']),
                             'joints': joints, 'weights': weights,
                             'indices': [i[0] for i in gltf_accessor(g, bufs, p['indices'])]})
    return surfaces

def blender_lods(blender, src_gltf, prefix, ratios, keep=None):
    """keep: {material name (without the "mc/" prefix): [ratio for lod1, lod2, ...]} from the config's
    "lod_keep" ({"hair01": [1, 0.6, 0.35]}): those meshes are decimated less (thin hair cards collapse and
    leave gaps / vanish at the global ratios; yao's bangs were gone at lod3). Absent = old behaviour."""
    script = os.path.join(HERE, 'blender_lod.py')
    extra = [json.dumps(keep)] if keep else []
    r = subprocess.run([blender, '-b', '--factory-startup', '--python', script, '--', src_gltf, prefix,
                        ','.join('%g' % x for x in ratios)] + extra, capture_output=True, text=True, errors='replace')
    outs = ['%s_%d.glb' % (prefix, k) for k in range(1, len(ratios) + 1)]
    if r.returncode != 0 or not all(os.path.isfile(o) for o in outs):
        raise SystemExit('Blender LOD step failed:\n' + (r.stdout + r.stderr)[-3000:])
    return outs

# ---------------------------------------------------------------- images / materials

def dds_with_mips(img, pixel_format):
    """Encode img (PIL) with a full mip chain using Pillow's DDS encoder per level."""
    from PIL import Image
    levels = []
    w, h = img.size
    cur = img
    while True:
        ew, eh = max(4, w), max(4, h)
        lvl = cur if cur.size == (ew, eh) else cur.resize((ew, eh), Image.LANCZOS)
        b = io.BytesIO()
        lvl.save(b, 'DDS', pixel_format=pixel_format)
        d = b.getvalue()
        hdr = 148 if d[84:88] == b'DX10' else 128
        levels.append((d[:hdr], d[hdr:]))
        if w == 1 and h == 1:
            break
        w, h = max(1, w // 2), max(1, h // 2)
        cur = img.resize((max(4, w), max(4, h)), Image.LANCZOS) if (w, h) != img.size else img
    header = bytearray(levels[0][0])
    if len(header) == 148 and struct.unpack_from('<I', header, 128)[0] == 82:
        struct.pack_into('<I', header, 128, 83)  # Pillow writes BC5_TYPELESS; OAT wants BC5_UNORM
    struct.pack_into('<I', header, 8, struct.unpack_from('<I', header, 8)[0] | 0x20000)  # DDSD_MIPMAPCOUNT
    struct.pack_into('<I', header, 28, len(levels))
    struct.pack_into('<I', header, 108, struct.unpack_from('<I', header, 108)[0] | 0x400008)  # COMPLEX|MIPMAP
    return bytes(header) + b''.join(d for _, d in levels)

def material_kind(asset_suffix):
    """skin / eye / hair / cloth, from the ASCII material name (face, facedetail, eye, eyebrow, hair...)."""
    n = asset_suffix.lower()
    if 'hair' in n:
        return 'hair'
    if 'eye' in n and 'brow' not in n:
        return 'eye'
    if any(k in n for k in ('face', 'skin', 'body', 'head', 'brow', 'mouth', 'teeth')):
        return 'skin'
    return 'cloth'

def normal_curl(img, size=256):
    """Sign of corr(d nx / dy, d ny / dx) of a tangent-space normal map. Stock BO2 normal maps give a
    positive value (measured on the SEAL textures, +0.4..+0.8); a negative value means the green channel
    uses the other convention and must be flipped."""
    im = img.convert('RGB').resize((size, size))
    px = im.load()
    num = da = db = 0.0
    for y in range(1, size - 1):
        for x in range(1, size - 1):
            a = px[x, y + 1][0] - px[x, y - 1][0]
            b = px[x + 1, y][1] - px[x - 1, y][1]
            num += a * b
            da += a * a
            db += b * b
    return num / ((da * db) ** 0.5 + 1e-9)

def find_normal(pmx_dir, color_rel):
    """<Prefix>_*norm*.png next to the colour texture (Cloth_SiwaStatic -> Cloth_NormalRGB)."""
    d = os.path.dirname(os.path.join(pmx_dir, color_rel.replace('\\', os.sep)))
    prefix = os.path.basename(color_rel).split('_')[0].lower() + '_'
    if not os.path.isdir(d):
        return None
    for f in sorted(os.listdir(d)):
        fl = f.lower()
        if fl.startswith(prefix) and 'norm' in fl and fl.endswith(('.png', '.tga', '.jpg', '.bmp')):
            return os.path.join(d, f)
    return None

def make_spec(kind, color, ilm, size):
    """COD specularMap: RGB = specular level, A = gloss (stock SEAL gear ~50/255 and ~25..65)."""
    from PIL import Image
    if kind == 'skin':
        return Image.new('RGBA', (16, 16), (28, 28, 28, 36))
    if kind == 'eye':
        return Image.new('RGBA', (16, 16), (80, 80, 80, 170))
    lum = color.convert('L').resize((size, size))
    if kind == 'hair':
        spec = lum.point(lambda v: int(28 + v * 0.12))
        gloss = Image.new('L', (size, size), 80)
    elif ilm is not None:
        # toon ILM map: B = shading / crease detail, G = special-material mask (metal trims)
        ilm = ilm.convert('RGBA').resize((size, size))
        b, g = ilm.getchannel('B'), ilm.getchannel('G')
        spec = b.point(lambda v: int(22 + v * 38 / 255))
        gloss = b.point(lambda v: int(30 + v * 30 / 255))
        metal = g.point(lambda v: 255 if v > 128 else 0)
        spec = Image.composite(Image.new('L', (size, size), 150), spec, metal)
        gloss = Image.composite(Image.new('L', (size, size), 150), gloss, metal)
    else:
        spec = lum.point(lambda v: int(30 + v * 0.08))
        gloss = Image.new('L', (size, size), 45)
    return Image.merge('RGBA', (spec, spec, spec, gloss))

THERMAL_STOCK = 'mc/mtl_c_usa_secserv_sam_head_thermal'  # patch_mp, always loaded

def thermal_mode():
    """'stock' (default, user's choice 2026-11-13): every opaque material's thermalMaterial = patch_mp's stock head
    thermal material (external reference, no own images). 'own' / 'white' / 'char' = per-material _thermal
    materials with generated IR maps (CHARFORGE_THERMAL env var; diagnostics)."""
    return os.environ.get('CHARFORGE_THERMAL') or 'stock'

def make_ir(kind, color, size=256):
    """Thermal_Map for the stock thermal gradient: grey value = heat. Stock SEAL: skin 140..190, gear 20..130."""
    from PIL import Image
    if os.environ.get('CHARFORGE_THERMAL') == 'white':  # diagnostic: everything maximally hot
        return Image.new('RGB', (16, 16), (255, 255, 255))
    if kind == 'skin':
        return Image.new('RGB', (16, 16), (200, 200, 200))
    if kind == 'eye':
        return Image.new('RGB', (16, 16), (60, 60, 60))
    if kind == 'hair':
        return Image.new('RGB', (16, 16), (90, 90, 90))
    lum = color.convert('L').resize((size, size))
    g = lum.point(lambda v: int(50 + v * 0.35))
    return Image.merge('RGB', (g, g, g))

def write_textures(model, pmx_dir, img_dir, name, max_size, overrides=None, log=print):
    """Colour (DXT1), normal (BC5) and specular+gloss (DXT5) images per PMX material.
    overrides: {material: {"normal": path|"", "flip_green": bool, "ilm": path, "kind": str}} (paths relative
    to the PMX folder). Returns {material index: {'color','normal','spec'}} and the image asset names."""
    from PIL import Image
    overrides = overrides or {}
    os.makedirs(img_dir, exist_ok=True)
    pv = os.path.join(img_dir, '..', '..', 'preview_tex')
    os.makedirs(pv, exist_ok=True)

    def save(asset, img, fmt):
        open(os.path.join(img_dir, asset + '.dds'), 'wb').write(dds_with_mips(img, fmt))

    def fit(im, size):
        if max(im.size) > size:
            f = size / max(im.size)
            im = im.resize((max(4, int(im.size[0] * f)), max(4, int(im.size[1] * f))), Image.LANCZOS)
        return im

    colors = {}
    stems = unique_ascii([(rel.lower(), os.path.splitext(os.path.basename(rel))[0]) for rel in model.textures],
                         't%d')
    mnames = material_ascii_names(model)
    for ti, rel in enumerate(model.textures):
        stem = stems[ti]
        asset = '~-g%s_%s_c' % (name, stem)
        im = fit(Image.open(os.path.join(pmx_dir, rel.replace('\\', os.sep))).convert('RGB'), max_size)
        save(asset, im, 'DXT1')
        im.resize((256, 256)).save(os.path.join(pv, asset + '.png'))
        colors[ti] = (asset, im)
    flat_n = '%s_flat_n' % name
    save(flat_n, Image.new('RGB', (16, 16), (128, 128, 255)), 'BC5')
    normals, out = {}, {}
    for mi, mat in enumerate(model.materials):
        mname = mnames[mi]
        ov = overrides.get(mname, {})
        kind = ov.get('kind') or material_kind(mname)
        color_asset, color_img = colors.get(mat['tex'], (flat_n, Image.new('RGB', (4, 4), (128, 128, 128))))
        if ov.get('color') and ov.get('alpha') not in UNLIT_MODES:
            # "color" on a normal lit material (2026-11-13: a texture-less foam mesh -> a plain white image)
            cim = fit(Image.open(os.path.join(pmx_dir, ov['color'])).convert('RGB'), max_size)
            color_asset = '~-g%s_%s_c' % (name, mname)
            save(color_asset, cim, 'DXT1')
            color_img = cim
        rel = model.textures[mat['tex']] if 0 <= mat['tex'] < len(model.textures) else ''
        if 'normal' in ov:
            npath = os.path.join(pmx_dir, ov['normal']) if ov['normal'] else None
        else:
            npath = find_normal(pmx_dir, rel) if rel and kind in ('cloth', 'hair') else None
        normal_asset = flat_n
        if npath:
            if npath not in normals:
                nim = Image.open(npath).convert('RGB')
                flip = ov.get('flip_green')
                curl = normal_curl(nim)
                if flip is None:
                    flip = curl < 0
                if flip:
                    r, g, b = nim.split()
                    nim = Image.merge('RGB', (r, g.point(lambda v: 255 - v), b))
                stem = ascii_name(os.path.splitext(os.path.basename(npath))[0], 'n%d' % mi)
                normal_asset_new = '%s_%s_n' % (name, stem)
                if normal_asset_new in normals.values():  # another file with the same ASCII name
                    normal_asset_new = '%s_%s_n%d_n' % (name, stem, mi)
                save(normal_asset_new, fit(nim, max_size), 'BC5')
                normals[npath] = normal_asset_new
                log('法线 %-12s <- %s（旋度 %+.2f，%s）' % (mname, os.path.basename(npath), curl,
                                                         '翻转绿通道' if flip else '不翻转'))
            normal_asset = normals[npath]
        alpha = ov.get('alpha')
        if alpha in UNLIT_MODES:
            # "alpha": "unlit" / "unlit_opaque" (2026-11-12): self-lit VFX parts (Snowbreak lv2_fx*), colour from
            # "color" (a baked RGBA, path relative to the PMX folder, see SnowExtract/fxbake.py) or the PMX texture;
            # no normal/spec/thermal images (the unlit techsets only read colorMap). "glow" = scaleRGB.
            src = os.path.join(pmx_dir, ov['color']) if ov.get('color') else (
                os.path.join(pmx_dir, rel.replace('\\', os.sep)) if rel else None)
            if not src or not os.path.isfile(src):
                raise SystemExit('materials.%s: alpha %s needs a colour texture ("color": path), got %r'
                                 % (mname, alpha, src))
            u_asset = '~-g%s_%s_u' % (name, mname)
            uim = fit(Image.open(src).convert('RGBA'), max_size)
            save(u_asset, uim if alpha == 'unlit' else uim.convert('RGB'), 'DXT5' if alpha == 'unlit' else 'DXT1')
            uim.resize((256, 256)).save(os.path.join(pv, u_asset + '.png'))
            log('自发光 %-12s %-12s <- %s（glow %s）' % (mname, alpha, os.path.basename(src), ov.get('glow', 1.0)))
            out[mi] = {'color': u_asset, 'alpha': alpha, 'glow': float(ov.get('glow', 1.0)),
                       'two_sided': bool(ov.get('two_sided', True))}
            continue
        ilm = Image.open(os.path.join(pmx_dir, ov['ilm'])) if ov.get('ilm') else None
        spec_asset = '~~-g%s_%s_s' % (name, mname)
        save(spec_asset, make_spec(kind, color_img, ilm, min(512, max_size)), 'DXT5')
        log('高光 %-12s 类型 %-5s%s' % (mname, kind, '（ILM ' + os.path.basename(ov['ilm']) + '）' if ilm else ''))
        # thermal-vision map (only opaque materials get a thermal material, see write_materials)
        ir_asset = '%s_%s_ir' % (name, mname)
        if thermal_mode() != 'stock':
            save(ir_asset, make_ir(kind, color_img, min(256, max_size)), 'DXT1')
        # "alpha": "blend" (translucent) / "test" (cut-out at alpha 128): colour keeps its alpha channel (DXT5)
        alpha = ov.get('alpha')
        if alpha not in (None, 'blend', 'test'):
            raise SystemExit('materials.%s.alpha must be "blend", "test", "unlit" or "unlit_opaque", got %r'
                             % (mname, alpha))
        if alpha and 0 <= mat['tex'] < len(model.textures):
            ti = mat['tex']
            if ('a', ti) not in colors:
                rgba = fit(Image.open(os.path.join(pmx_dir, rel.replace('\\', os.sep))).convert('RGBA'), max_size)
                a_asset = '~-g%s_%s_ca' % (name, stems[ti])
                save(a_asset, rgba, 'DXT5')
                colors[('a', ti)] = a_asset
                hist = rgba.getchannel('A').resize((256, 256)).histogram()
                log('透明 %-12s %-5s <- %s（alpha<128 占 %.1f%%，0<alpha<255 占 %.1f%%）' % (
                    mname, alpha, os.path.basename(rel), sum(hist[:128]) / 655.36, sum(hist[1:255]) / 655.36))
            color_asset = colors[('a', ti)]
        out[mi] = {'color': color_asset, 'normal': normal_asset, 'spec': spec_asset, 'alpha': alpha, 'ir': ir_asset,
                   'two_sided': bool(ov.get('two_sided'))}
    # OAT's T6 loader reads .iwi only: convert every .dds with OAT ImageConverter
    dds = sorted(os.path.join(img_dir, f) for f in os.listdir(img_dir) if f.endswith('.dds'))
    r = subprocess.run([os.path.join(OAT, 'ImageConverter.exe'), '--t6'] + dds,
                       capture_output=True, text=True, errors='replace')
    for q in dds:
        if not os.path.isfile(q[:-4] + '.iwi'):
            raise SystemExit('ImageConverter failed for %s\n%s' % (q, r.stdout + r.stderr))
        os.remove(q)
    images = sorted(f[:-4] for f in os.listdir(img_dir) if f.endswith('.iwi'))
    return out, images

def alpha_template(path):
    """Stock common_mp materials whose techsets work on skinned models (the dog's fur uses mc_lit_sm_b0c0):
    blend = mtl_t6_wpn_shield_glass (mc_lit_sm_b0c0n0s0, litTrans, srcalpha/invsrcalpha, no depth write),
    test  = mtl_t5_veh_rcbomb_allies (mc_lit_sm_t0c0n0s0, alpha >= 128, depth write, casts shadow).
    Both made double-sided (cloth sheets; the game's masked materials are TwoSided)."""
    t = json.load(open(path, encoding='utf-8'))
    t.pop('thermalMaterial', None)
    for sb in t['stateBits']:
        sb['cullFace'] = 'none'
    return t

def write_materials(model, mat_dir, name, per_mat):
    tpl = json.load(open(TPL_MAT, encoding='utf-8'))
    tpl.pop('thermalMaterial', None)  # set per material below
    tpls = {None: tpl, 'blend': alpha_template(TPL_MAT_BLEND), 'test': alpha_template(TPL_MAT_TEST),
            'unlit': alpha_template(TPL_MAT_UNLIT), 'unlit_opaque': alpha_template(TPL_MAT_UNLIT_OPAQUE)}
    asset_names, written = [], {}
    os.makedirs(mat_dir, exist_ok=True)
    ttpl = json.load(open(TPL_MAT_THERMAL, encoding='utf-8'))
    for mi, mat in enumerate(model.materials):
        asset = 'mc/mtl_%s_%s' % (name, material_ascii_names(model)[mi])
        asset_names.append(asset)
        if asset in written:
            continue
        m = json.loads(json.dumps(tpls[per_mat[mi].get('alpha')]))
        if per_mat[mi].get('alpha') in UNLIT_MODES:
            for c in m['constants']:
                if c['name'] == 'scaleRGB':
                    c['literal'][0] = per_mat[mi]['glow']
            if not per_mat[mi]['two_sided']:
                for sb in m['stateBits']:
                    sb['cullFace'] = 'back'
            for t in m['textures']:
                t['image'] = per_mat[mi]['color']
            q = os.path.join(mat_dir, asset.split('/', 1)[1] + '.json')
            json.dump(m, open(q, 'w', encoding='utf-8'), indent=4)
            written[asset] = q
            continue
        if not per_mat[mi].get('alpha'):
            # thermal vision (FLIR / thermal scopes) draws the material's thermalMaterial: without one the
            # model is invisible there. Alpha materials stay without (the thermal techset has no blending).
            if thermal_mode() == 'stock':
                m['thermalMaterial'] = THERMAL_STOCK
                written[',' + THERMAL_STOCK] = ''  # external reference, not packed
            else:
                tasset = asset + '_thermal'
                tm = json.loads(json.dumps(ttpl))
                if thermal_mode() == 'char':
                    tm['techniqueSet'] = 'mc_sw4_3d_thermal_char_17f49w63'
                for t in tm['textures']:
                    if t['name'] == 'Thermal_Map':
                        t['image'] = per_mat[mi]['ir']
                    elif t['name'] == 'Normal_Map':
                        t['image'] = per_mat[mi]['normal']
                if per_mat[mi].get('two_sided'):
                    for sb in tm['stateBits']:
                        sb['cullFace'] = 'none'
                tq = os.path.join(mat_dir, tasset.split('/', 1)[1] + '.json')
                json.dump(tm, open(tq, 'w', encoding='utf-8'), indent=4)
                m['thermalMaterial'] = tasset
                written[tasset] = tq
        if per_mat[mi].get('two_sided'):
            # "two_sided": true for opaque cloth whose game material is TwoSided (ribbons, single-layer sheets:
            # seen from the other side they were culled away, haru's back ribbons 2026-11-11)
            for sb in m['stateBits']:
                sb['cullFace'] = 'none'
        img = {'specularMap': per_mat[mi]['spec'], 'normalMap': per_mat[mi]['normal'],
               'colorMap': per_mat[mi]['color']}
        for t in m['textures']:
            t['image'] = img[t['semantic']]
        q = os.path.join(mat_dir, asset.split('/', 1)[1] + '.json')
        json.dump(m, open(q, 'w', encoding='utf-8'), indent=4)
        written[asset] = q
    # thermal materials first: OAT resolves thermalMaterial only against already loaded assets
    return asset_names, sorted(written, key=lambda n: (not n.endswith('_thermal'), n))

def write_xmodel(path, lods, kind):
    """lods: [(distance or None, gltf_rel), ...]"""
    if kind == 'viewhands':
        x = {'flags': 4718592, 'type': 'viewhands', 'dist': 4915.2177734375}
    else:
        x = {'flags': 524288, 'type': 'animated', 'dist': 11033.474609375}
    j = {'$schema': 'http://openassettools.dev/schema/xmodel.v1.json', '_game': 't6', '_type': 'xmodel',
         '_version': 2, 'flags': x['flags'], 'lightingOriginOffset': {'x': 0.0, 'y': 0.0, 'z': 0.5},
         'lightingOriginRange': 0.5,
         'lods': [{'distance': d if d is not None else x['dist'], 'file': f} for d, f in lods], 'type': x['type']}
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(j, open(path, 'w', encoding='utf-8'), indent=4)

# ---------------------------------------------------------------- commands

BUILD_DEFAULTS = {'name': 'mychar', 'scale': 3.2, 'tex': 1024, 'torso_depth': 1.2, 'arm_thick': 1.15,
                  'blender': BLENDER, 'lods': '0.35,0.15,0.06', 'parts': None, 'factions': ['seals'],
                  'label': None, 'materials': {}, 'skeleton': {}, 'classes': [], 'exclude': [],
                  'long_hair': 'chest', 'head_bones': [], 'wrap': {},
                  'bone_rules': [], 'chains': [], 'prune_face': False, 'face_rig': False, 'face_anims': False, 'joint_fix': None, 'push': None, 'thumb_slim': 0.0, 'thumb_in': 0.0, 'vh_arm_thick': 1.0, 'move': [], 'drop': [], 'hand_scale': 1.0, 'foot_lift': 0.0,
                  'lod_keep': {}, 'copy_weights': [], 'face_donor': None, 'viewhands_pmx': None, 'viewhands_materials': {},
                  'viewhands_use': None}

# stock face rig bones (driven only by the pf_* face anims); CharForge bodies never weight them.
# "prune_face": true drops them from the main model (21 bones of the 160 budget, for physics chains; all leaves under head)
FACE_BONES = {'j_brow_le', 'j_brow_ri', 'j_cheek_le', 'j_cheek_ri', 'j_cheekpuff_le', 'j_cheekpuff_ri',
              'j_eye_lid_bot_le', 'j_eye_lid_bot_ri', 'j_eye_lid_top_le', 'j_eye_lid_top_ri', 'j_eyeball_le',
              'j_eyeball_ri', 'j_jaw', 'j_levator_le', 'j_levator_ri', 'j_lip_bot_le', 'j_lip_bot_ri',
              'j_lip_top_le', 'j_lip_top_ri', 'j_mouth_le', 'j_mouth_ri'}  # not j_head_end: parent of j_helmet

# "face_rig": true (2026-12-03, research cases\face_research.md): skin the Snowbreak face rig (44 bones under
# Bone_face0xx) to the stock face bones instead of the head, and move those bones to the character's own
# pivots (eye centre, jaw hinge, lips, brows). Stock face anims: translations are offsets on the bind pose,
# rotations absolute -> the stock local rotations are kept, only the positions change.
# (regex on the PMX bone name, COD bone); _L = model left = _le
FACE_RIG_MAP = []
for _s, _c in (('L', 'le'), ('R', 'ri')):
    # second spelling = newer rig (2026-12-03): Eye_uppereyelid01_L, Mouth_upperLip_01_L, ...
    FACE_RIG_MAP += [(r'(highlight|EyeJoint|PupilJoint|PupilJoint_\d+|Eyeball_\d+)_%s' % _s, 'j_eyeball_' + _c),
                     (r'upperLidMain\d+_%s|Eye_uppereyelid\d+_%s' % (_s, _s), 'j_eye_lid_top_' + _c),
                     (r'lowerLidMain\d+_%s|Eye_lowereyelid\d+_%s' % (_s, _s), 'j_eye_lid_bot_' + _c),
                     (r'LipJoint_%s' % _s, 'j_mouth_' + _c),
                     (r'upperLipJoint\d+_%s|Mouth_upperLip_\d+_%s' % (_s, _s), 'j_lip_top_' + _c),
                     (r'lowerLipJoint\d+_%s|Mouth_Lowerlip_?\d+_%s' % (_s, _s), 'j_lip_bot_' + _c),
                     (r'EyeBrow\w*Joint_%s|EyeBrow_\d+_%s' % (_s, _s), 'j_brow_' + _c)]
FACE_RIG_MAP.append((r'JawJoint_M|lowerTeethJoint_M|Tongue\d+Joint_M|JawJoint_\d+|JawJoint_\d+_M|Tongue_\d+|Tongue_\d+_M|Toothlower_\d+', 'j_jaw'))
# COD face bone -> PMX bone whose position becomes its pivot (stock: lids share the eyeball's pivot)
FACE_RIG_PIVOT = {'j_jaw': 'JawJoint_M'}
for _s, _c in (('L', 'le'), ('R', 'ri')):
    FACE_RIG_PIVOT.update({'j_eyeball_' + _c: 'EyeJoint_' + _s, 'j_eye_lid_top_' + _c: 'EyeJoint_' + _s,
                           'j_eye_lid_bot_' + _c: 'EyeJoint_' + _s, 'j_mouth_' + _c: 'LipJoint_' + _s,
                           'j_lip_top_' + _c: 'upperLipJoint3_' + _s, 'j_lip_bot_' + _c: 'lowerLipJoint3_' + _s,
                           'j_brow_' + _c: 'EyeBrowMid2Joint_' + _s})


FACE_RIG_DEFAULTS = {'lid_depth': 1.4, 'lid_gain': 1.0}
FACE_BONE_PREFIX = r'(?:Bone_)?'


def face_pivot_bones(model, pb, cod=None):
    """PMX bones standing in for pivot pb: exact name, "Bone_" + name, else (numbered lip joints differ per rig,
    e.g. some rigs have lowerLipJoint4/8 instead of 3) every bone with the same stem and side."""
    for n in (pb, 'Bone_' + pb):
        if n in model.bone_index:
            return [n]
    m = re.fullmatch(r'(\w*?)\d+(_[LRM])', pb)
    if m:
        rx = re.compile(FACE_BONE_PREFIX + re.escape(m.group(1)) + r'\d+' + re.escape(m.group(2)))
        hit = [b['name'] for b in model.bones if rx.fullmatch(b['name'])]
        if hit:
            return hit
    # eyeball / lid pivots (2026-12-03): some rigs without EyeJoint_L/R
    # have the eye centre only as Eyeball_01_L or PupilJoint_L
    if cod and cod.startswith('j_eye'):
        side = pb[-2:]
        for stem in (r'Eyeball(?:_\d+)?', r'PupilJoint(?:_\d+)?'):
            rx = re.compile(FACE_BONE_PREFIX + stem + re.escape(side))
            hit = [b['name'] for b in model.bones if rx.fullmatch(b['name'])]
            if hit:
                return hit
    # other naming scheme: mean of the bones the FACE_RIG_MAP rule skins to cod (jaw: the jaw joint only)
    rxs = [rx for rx, c in FACE_RIG_MAP if c == cod and cod and not cod.startswith('j_eye')]
    if cod == 'j_jaw':
        rxs = [r'JawJoint_\w+']
    rxs = [re.compile(FACE_BONE_PREFIX + '(?:%s)' % rx) for rx in rxs]
    return [b['name'] for b in model.bones if any(rx.fullmatch(b['name']) for rx in rxs)]


def face_rig_config(v):
    """"face_rig": true or {"lid_depth": in}. lid_depth: the lid pivots sit this far BEHIND the eye centre
    (2026-12-03, Blender): anime eyes are flat and the lid is level with the eye centre, so a rotation about the
    centre swings it forward and even 65 deg only reaches mid-iris; a pivot ~1.4 in back turns the stock-sized
    ~25 deg blink into a near-vertical sweep that closes the eye (facetune.py remaps the angles).
    lid_gain (2026-12-03): share of the eyelid weight kept on the lid bones, the rest goes to head (their parent), so the lids
    travel lid_gain x as far for the same (shared) pf_* angle. For characters whose open eye is narrow
    (e.g. where the 14 deg death lid closed the eye fully and ~10 deg already does); blinks must still close at 25."""
    cfg = dict(FACE_RIG_DEFAULTS)
    if isinstance(v, dict):
        bad = set(v) - set(cfg)
        if bad:
            raise SystemExit('"face_rig": unknown keys %s (valid: %s)' % (sorted(bad), sorted(cfg)))
        cfg.update({k: float(x) for k, x in v.items()})
    return cfg


def face_rig_rules(model):
    """bone_rules entries (skin = face bone, placed by the head frame) for the PMX bones present."""
    # some extractions prefix every bone with "Bone_" (2026-12-03)
    rules = [{'match': FACE_BONE_PREFIX + '(?:%s)' % rx, 'skin': cod, 'place': 'head'} for rx, cod in FACE_RIG_MAP]
    hits = [r for r in rules if any(re.fullmatch(r['match'], b['name']) for b in model.bones)]
    if not hits:
        raise SystemExit('"face_rig": no Snowbreak face bones (EyeJoint_L, JawJoint_M, ...) in this PMX')
    return hits


def place_face_bones(sk, model, frames, P, log=print, lid_depth=0.0):
    """Move the stock face bones (children of head) to the character's pivots, stock local rotation kept.
    Eyelid pivots go lid_depth inches behind the eye centre (-X = back in the bind pose)."""
    nodes = sk.g['nodes']
    index = {n.get('name'): i for i, n in enumerate(nodes)}
    fr = frames['head']
    for cod, pb in sorted(FACE_RIG_PIVOT.items()):
        pbs = face_pivot_bones(model, pb, cod)
        if not pbs or cod not in index:
            continue
        i = index[cod]
        PR, Pt = sk.world[sk.parent[i]]
        pts = [fr.point(P(n)) for n in pbs]
        pos = tuple(sum(q[k] for q in pts) / len(pts) for k in range(3))
        pb = '+'.join(pbs)
        if cod.startswith('j_eye_lid'):
            pos = (pos[0] - lid_depth, pos[1], pos[2])
        old = sk.world[i][1]
        nodes[i]['translation'] = list(mvec(transpose(PR), sub(pos, Pt)))
        log('face bone %-18s <- %-20s moved %.2f in' % (cod, pb, length(sub(pos, old))))
    _skel_recompute(sk)

def resolve_build_args(a):
    """--config characters/<x>.json supplies defaults; explicit command-line values win."""
    cfg = {}
    if a.config:
        cfg = json.load(open(a.config, encoding='utf-8'))
        base = os.path.dirname(os.path.abspath(a.config))
        if cfg.get('pmx') and not os.path.isabs(cfg['pmx']):
            cfg['pmx'] = os.path.normpath(os.path.join(base, cfg['pmx']))
    for k, v in BUILD_DEFAULTS.items():
        if getattr(a, k, None) is None:
            setattr(a, k, cfg.get(k, v))
    if not a.pmx:
        a.pmx = cfg.get('pmx')
    if not a.pmx:
        raise SystemExit('need --pmx or a config with "pmx"')
    if isinstance(a.factions, str):
        a.factions = [f for f in a.factions.replace(',', ' ').split() if f]
    if not a.parts:
        raise SystemExit('need --parts (run "charforge.py info --pmx ..." for a suggestion)')
    return a

def apply_drops(model, drops, log=print):
    """"drop" (2026-11-13): delete faces by region before conversion (e.g. oversized fur puff sleeves).
    Each entry {"material": PMX material name or index, "box": [x0,x1,y0,y1,z0,z1] (PMX units, rest pose),
    "abs_x": true = test |x| (both sides)}: faces of that material whose centroid is inside are removed.
    Material indices and order stay the same. Without "drop" nothing changes."""
    if not drops:
        return
    kill = set()
    for d in drops:
        mat = d['material']
        mi = mat if isinstance(mat, int) else [m['name'] for m in model.materials].index(mat)
        x0, x1, y0, y1, z0, z1 = d['box']
        a, b = model.materials[mi]['faces']
        n = 0
        for fi in range(a, b):
            f = model.faces[fi]
            c = [sum(model.pos[v][i] for v in f) / 3.0 for i in range(3)]
            cx = abs(c[0]) if d.get('abs_x') else c[0]
            if x0 <= cx <= x1 and y0 <= c[1] <= y1 and z0 <= c[2] <= z1:
                kill.add(fi); n += 1
        log('drop: material %s: %d of %d faces removed' % (model.materials[mi]['name'], n, b - a))
    new = []
    for m in model.materials:
        a, b = m['faces']
        keep = [model.faces[fi] for fi in range(a, b) if fi not in kill]
        m['faces'] = (len(new), len(new) + len(keep))
        new.extend(keep)
    model.faces = new


def apply_hand_scale(model, f, log=print):
    """"hand_scale" (2026-11-13): scale the hands about the wrist before conversion (e.g. claw gauntlets are
    ~40% bigger than the other characters' hands and look swollen on the stock skeleton). Vertices are scaled by
    1 - (1 - f) * h, h = weight share on the wrist's descendant bones (+ half the wrist bone itself), so the forearm
    side blends out smoothly. f = 1 or missing: nothing changes."""
    if not f or abs(f - 1.0) < 1e-6:
        return
    nb = len(model.bones)
    for side in ('左', '右'):
        wr = [i for i, b in enumerate(model.bones) if b['name'] == side + '手首']
        if not wr:
            continue
        wr = wr[0]
        desc = set()
        for i in range(nb):
            q = model.bones[i]['parent']
            while q is not None and q >= 0:
                if q == wr:
                    desc.add(i)
                    break
                q = model.bones[q]['parent']
        c = model.bones[wr]['pos']
        n = 0
        for v, w in enumerate(model.weights):
            h = sum(x for b, x in w if b in desc) + 0.5 * sum(x for b, x in w if b == wr)
            if h <= 0:
                continue
            k = 1.0 - (1.0 - f) * min(1.0, h)
            p = model.pos[v]
            model.pos[v] = (c[0] + (p[0] - c[0]) * k, c[1] + (p[1] - c[1]) * k, c[2] + (p[2] - c[2]) * k)
            n += 1
        log('hand_scale %.2f: %s hand %d verts (%d descendant bones)' % (f, side, n, len(desc)))


def apply_moves(model, moves, log=print):
    """"move": re-pose a separate piece of the PMX before conversion (2026-11-11, e.g. a fur stole: from the
    left upper arm onto the left shoulder, hanging down the back). Each entry:
      {"bones": regex (full PMX bone name; the piece = vertices weighted >= 99% to matching bones),
       "pivot": PMX bone name (rotation centre), "rotate": [y, x, z] degrees applied in that order
       (PMX axes: x = model's left, y = up, z = back), "translate": [x, y, z] PMX units,
       "skin": [[y, PMX bone], ...] (optional) replace the piece's weights by height: at or above the
       first y -> first bone, linear blend between consecutive entries, at or below the last -> last bone,
       "taper": [y_top, y_bottom] (optional: the translate fades in linearly between these heights, so a hanging
       strap can be pulled toward the leg at its tip while its top stays on the bag)}.
    Positions and normals are changed in place; without "move" nothing changes."""
    for mv in moves or []:
        if set(mv) - {'bones', 'pivot', 'rotate', 'translate', 'skin', 'taper'} or not mv.get('bones') or not mv.get('pivot'):
            raise SystemExit('bad move entry %r (bones regex, pivot PMX bone, rotate [y,x,z], translate, skin)' % (mv,))
        pat = re.compile(mv['bones'])
        sel = {i for i, b in enumerate(model.bones) if pat.fullmatch(b['name'])}
        if not sel or mv['pivot'] not in model.bone_index:
            raise SystemExit('move %r: no bones match or pivot not found' % mv['bones'])
        verts = [v for v, w in enumerate(model.weights) if sum(x for b, x in w if b in sel) > 0.99]
        piv = model.bones[model.bone_index[mv['pivot']]]['pos']
        ry, rx, rz = [math.radians(x) for x in mv.get('rotate', [0, 0, 0])]
        tx, ty, tz = mv.get('translate', [0, 0, 0])

        def rot(x, y, z):
            x, z = x * math.cos(ry) + z * math.sin(ry), -x * math.sin(ry) + z * math.cos(ry)
            y, z = y * math.cos(rx) - z * math.sin(rx), y * math.sin(rx) + z * math.cos(rx)
            x, y = x * math.cos(rz) - y * math.sin(rz), x * math.sin(rz) + y * math.cos(rz)
            return x, y, z
        skin = [(float(y), model.bone_index[n]) for y, n in mv.get('skin', [])]
        if any(n not in model.bone_index for _, n in mv.get('skin', [])):
            raise SystemExit('move %r: skin bone not found' % mv['bones'])
        pos, nrm, wts = list(model.pos), list(model.nrm), list(model.weights)
        for v in verts:
            p = pos[v]
            q = rot(p[0] - piv[0], p[1] - piv[1], p[2] - piv[2])
            f = 1.0
            if mv.get('taper'):   # [y_top, y_bottom]: translate is scaled 0 at/above y_top .. 1 at/below y_bottom (original y)
                yt, yb = mv['taper']
                f = min(1.0, max(0.0, (yt - p[1]) / (yt - yb)))
            pos[v] = (q[0] + piv[0] + tx * f, q[1] + piv[1] + ty * f, q[2] + piv[2] + tz * f)
            nrm[v] = rot(*nrm[v])
            if skin:
                y = pos[v][1]
                if y >= skin[0][0]:
                    wts[v] = [(skin[0][1], 1.0)]
                elif y <= skin[-1][0]:
                    wts[v] = [(skin[-1][1], 1.0)]
                else:
                    for (y0, b0), (y1, b1) in zip(skin, skin[1:]):
                        if y1 <= y <= y0:
                            t = (y0 - y) / (y0 - y1) if y0 > y1 else 0.0
                            wts[v] = [(b0, 1.0 - t), (b1, t)] if b0 != b1 else [(b0, 1.0)]
                            break
        model.pos, model.nrm, model.weights = pos, nrm, wts
        log('move %s: %d verts, pivot %s, rotate %s, translate %s%s'
            % (mv['bones'], len(verts), mv['pivot'], mv.get('rotate'), mv.get('translate'),
               ', skin by height %s' % mv['skin'] if skin else ''))


def apply_copy_weights(model, entries, base_dir, log=print):
    """"copy_weights" (2026-11-13): copy skin weights from a sibling PMX of the same body
    for vertices near (within "tol" PMX units, default 0.5) the source vertices that use a twist bone. Needed when one variant of a costume has the forearm
    twist weights (Bip001-*-ForeTwist) and the other does not (weight all on the elbow bone -> thin / creased
    wrists). Each entry: {"pmx": path (relative to the config), "src_materials": [i], "dst_materials": [i],
    "only_if_src_has": regex on PMX bone names (default "ForeTwist|捩"; only vertices whose source weights use a
    matching bone are copied), vertices with finger weights (> 0.02) or > 50% on the wrist bone are never touched, "tol": 0.5}. Bones are matched by name. Without it nothing changes."""
    for en in entries or []:
        ref_path = en['pmx'] if os.path.isabs(en['pmx']) else os.path.normpath(os.path.join(base_dir, en['pmx']))
        ref = pmx.load(ref_path)
        pat = re.compile(en.get('only_if_src_has', 'ForeTwist|捩'))
        tol = float(en.get('tol', 0.5))

        def mverts(m, ids):
            out = set()
            for mi in ids:
                lo, hi = m.materials[mi]['faces']
                for t in m.faces[lo:hi]:
                    out.update(t)
            return out
        names = [b['name'] for b in ref.bones]
        cand = [(ref.pos[v], ref.weights[v]) for v in mverts(ref, en['src_materials'])
                if any(pat.search(names[b]) and x > 0 for b, x in ref.weights[v])]
        wts = list(model.weights)
        n = 0
        t2 = tol * tol
        fing = {i for i, b in enumerate(model.bones) if '指' in b['name']}
        wrist = {i for i, b in enumerate(model.bones) if '手首' in b['name']}
        for v in mverts(model, en['dst_materials']):
            if sum(x for b, x in model.weights[v] if b in fing) > 0.02 or                     sum(x for b, x in model.weights[v] if b in wrist) > 0.5:
                continue   # never touch the hand: finger weights / wrist-dominated vertices keep their own (thumb deformed otherwise)
            p = model.pos[v]
            best, bd = None, t2
            for cp, cw in cand:
                d = (p[0] - cp[0]) ** 2 + (p[1] - cp[1]) ** 2 + (p[2] - cp[2]) ** 2
                if d < bd:
                    best, bd = cw, d
            if best is None:
                continue
            new = []
            for b, x in best:
                if names[b] not in model.bone_index:
                    new = None
                    break
                new.append((model.bone_index[names[b]], x))
            if new:
                wts[v] = new
                n += 1
        model.weights = wts
        log('copy_weights from %s: %d verts' % (os.path.basename(ref_path), n))


def apply_face_donor(model, cfg, base_dir, log=print):
    """"face_donor" (2026-12-03): the PMX has no Snowbreak face bones (community rebuilds: face = morphs only), so
    borrow them from the game extraction of the SAME character: {"pmx": path, "tol": 0.08, "dst_materials": [i]}.
    The donor's face bones are added under 頭 at the donor positions fitted onto this model (uniform scale +
    translation, trimmed ICP on the face vertices); every vertex within tol PMX units of a donor vertex that has
    face-bone weights takes that vertex's face weights (the rest of its weight stays as it was). Afterwards the
    normal face_rig / face_anims machinery works as if the PMX had the bones."""
    if not cfg:
        return
    ref_path = cfg['pmx'] if os.path.isabs(cfg['pmx']) else os.path.normpath(os.path.join(base_dir, cfg['pmx']))
    tol = float(cfg.get('tol', 0.25))
    D = pmx.load(ref_path)
    rxs = [re.compile(FACE_BONE_PREFIX + '(?:%s)' % rx) for rx, _ in FACE_RIG_MAP]
    dface = {i for i, b in enumerate(D.bones) if any(rx.fullmatch(b['name']) for rx in rxs)}
    if not dface:
        raise SystemExit('face_donor: no face bones in %s' % ref_path)
    dverts = set()   # every vertex of the donor's face / eye meshes (also the ones with no face weight: they keep 頭)
    for m_ in D.materials:
        if re.match(r'(face|eye)\d', m_['name']):
            lo, hi = m_['faces']
            for t_ in D.faces[lo:hi]:
                dverts.update(t_)
    dverts = sorted(dverts) or [v for v, w in enumerate(D.weights) if any(b in dface for b, x in w)]
    A = [D.pos[v] for v in dverts]
    head_i = model.bone_index['頭']
    H = {model.bone_index[n] for n in ('頭', '両目', '左目', '右目') if n in model.bone_index}
    sel = None
    dm = cfg.get('dst_materials')
    if dm is None:   # default: the face meshes by name (脸 眉毛 牙齿 舌头 口腔 眼白 眼睛 白目 表情)
        dm = [i for i, m_ in enumerate(model.materials) if re.match(r'脸|眉|牙齿|舌|口腔|眼|白目|表情|face|eye|brow|teeth|tongue', m_['name'])]
    if dm:
        sel = set()
        for mi in dm:
            lo, hi = model.materials[mi]['faces']
            for t in model.faces[lo:hi]:
                sel.update(t)
    B = [v for v, w in enumerate(model.weights)
         if (v in sel if sel is not None else sum(x for b, x in w if b in H) >= 0.5)]
    # grid for nearest-neighbour queries on the target head vertices
    cell = max(tol, 0.05)
    def key(p):
        return (int(p[0] // cell), int(p[1] // cell), int(p[2] // cell))
    def build(pts):
        g = {}
        for i, p in enumerate(pts):
            g.setdefault(key(p), []).append(i)
        return g
    def nn(g, pts, q, rad):
        k = key(q); r = int(rad // cell) + 1; best, bd = -1, rad * rad
        for dx in range(-r, r + 1):
            for dy in range(-r, r + 1):
                for dz in range(-r, r + 1):
                    for i in g.get((k[0] + dx, k[1] + dy, k[2] + dz), ()):
                        p = pts[i]
                        d = (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 + (p[2] - q[2]) ** 2
                        if d < bd:
                            best, bd = i, d
        return best, bd ** 0.5
    Bp = [model.pos[v] for v in B]
    gB = build(Bp)
    # trimmed ICP donor -> target: x' = s * x + t
    ca = [sum(p[k] for p in A) / len(A) for k in range(3)]
    s = 1.0
    eyes = [model.bones[model.bone_index[n]]['pos'] for n in ('左目', '右目') if n in model.bone_index]
    de = [D.bones[i]['pos'] for i in range(len(D.bones)) if re.fullmatch(r'(?:Bone_)?(EyeJoint|Eyeball_\d+|PupilJoint(?:_\d+)?)_[LR]', D.bones[i]['name'])]
    if eyes and de:
        te = [sum(e[k] for e in eyes) / len(eyes) for k in range(3)]
        dd = [sum(e[k] for e in de) / len(de) for k in range(3)]
        t = [te[k] - dd[k] for k in range(3)]
        t[2] -= 0.0
    else:
        t = [sum(model.pos[v][k] for v in B) / len(B) - ca[k] for k in range(3)]
    def eye_centres(M, rx):
        out = {}
        for m_ in M.materials:
            if re.match(rx, m_['name']):
                lo, hi = m_['faces']
                for t_ in M.faces[lo:hi]:
                    for v in t_:
                        out.setdefault(M.pos[v][0] > 0, {})[v] = M.pos[v]
        if len(out) != 2:
            return None
        return [[sum(p[k] for p in out[side].values()) / len(out[side]) for k in range(3)] for side in (True, False)]
    te_ = eye_centres(model, r'眼|白目|eye')
    de_ = eye_centres(D, r'eye01$')
    fixed = False
    if te_ and de_ and abs(de_[0][0] - de_[1][0]) > 0.1:
        # same game rig, different mesh: line the two eye pairs up (scale from the eye spacing)
        s = (te_[0][0] - te_[1][0]) / (de_[0][0] - de_[1][0])
        tm = [(te_[0][k] + te_[1][k]) / 2 for k in range(3)]
        dm_ = [(de_[0][k] + de_[1][k]) / 2 for k in range(3)]
        t = [tm[k] - s * dm_[k] for k in range(3)]
        fixed = True
    sub = A[::max(1, len(A) // 4000)]
    rad = 1.0
    for it in range(0 if fixed else 25):
        pairs = []
        for a_ in sub:
            q = (s * a_[0] + t[0], s * a_[1] + t[1], s * a_[2] + t[2])
            i, d = nn(gB, Bp, q, rad)
            if i >= 0:
                pairs.append((d, a_, Bp[i]))
        pairs.sort(key=lambda x: x[0])
        pairs = pairs[:max(10, int(len(pairs) * 0.6))]
        ma = [sum(p[1][k] for p in pairs) / len(pairs) for k in range(3)]
        mb = [sum(p[2][k] for p in pairs) / len(pairs) for k in range(3)]
        num = sum((p[1][k] - ma[k]) * (p[2][k] - mb[k]) for p in pairs for k in range(3))
        den = sum((p[1][k] - ma[k]) ** 2 for p in pairs for k in range(3)) or 1.0
        s = min(1.3, max(0.7, num / den))
        t = [mb[k] - s * ma[k] for k in range(3)]
        rad = max(0.25, rad * 0.8)
    rms = (sum(p[0] ** 2 for p in pairs) / len(pairs)) ** 0.5 if not fixed else 0.0
    log('face_donor %s: fit scale %.3f shift (%.2f, %.2f, %.2f) rms %.3f (%d donor / %d target verts)'
        % (os.path.basename(ref_path), s, t[0], t[1], t[2], rms, len(A), len(B)))
    # add the donor's face bones under 頭
    newidx = {}
    for i in sorted(dface):
        b = D.bones[i]
        if b['name'] in model.bone_index:
            raise SystemExit('face_donor: bone %s already in the target PMX' % b['name'])
        p = b['pos']
        model.bones.append({'name': b['name'], 'name_en': b['name'], 'pos': tuple(s * p[k] + t[k] for k in range(3)),
                            'parent': head_i})
        newidx[i] = len(model.bones) - 1
        model.bone_index[b['name']] = newidx[i]
    D_ids = dverts
    D_pts = [D.pos[v] for v in D_ids]
    D_fit = [(s * p[0] + t[0], s * p[1] + t[1], s * p[2] + t[2]) for p in D_pts]
    gD = build(D_fit)
    wts = list(model.weights)
    n = 0
    for v in B:
        i, d = nn(gD, D_fit, model.pos[v], tol)
        if i < 0:
            continue
        dw = [(newidx[b], x) for b, x in D.weights[D_ids[i]] if b in dface]
        if not dw:
            continue
        face_sum = sum(x for b, x in dw)
        rest = [(b, x) for b, x in model.weights[v]]
        tot = sum(x for b, x in rest) or 1.0
        wts[v] = dw + [(b, x / tot * max(0.0, 1.0 - face_sum)) for b, x in rest if x / tot * (1.0 - face_sum) > 1e-4]
        n += 1
    model.weights = wts
    log('face_donor: %d of %d head vertices took face weights' % (n, len(B)))


def blender_preview_for(name, log=print):
    """work/<name>/preview_blender.png (headless Blender EEVEE, blender_preview.py). cmd_build clears work/<name>,
    so every rebuild would otherwise leave WeaponForge with the PIL preview.png (2026-12-03 regression).
    CHARFORGE_NO_BLENDER_PREVIEW=1 skips it (batch builds: run blender_preview.py once afterwards)."""
    if os.environ.get('CHARFORGE_NO_BLENDER_PREVIEW'):
        log('blender preview: skipped (CHARFORGE_NO_BLENDER_PREVIEW) - run blender_preview.py %s' % name)
        return
    try:
        import blender_preview
        res = blender_preview.build_previews([name], force=True, jobs=1)
        if res['failed']:
            log('blender preview FAILED: %s' % res['failed'])
        else:
            log('blender preview: work/%s/preview_blender.png' % name)
    except Exception as e:  # never fail a build over a thumbnail
        log('blender preview FAILED: %r (run blender_preview.py --force %s)' % (e, name))


def cmd_build(a):
    a = resolve_build_args(a)
    import charpack
    for f in a.factions:
        if f not in charpack.FACTIONS:
            raise SystemExit('unknown faction %r (valid: %s)' % (f, ', '.join(charpack.FACTIONS)))
    if isinstance(a.classes, str):
        a.classes = [c for c in a.classes.replace(',', ' ').split() if c]
    for c in a.classes:
        if c not in charpack.CLASSES:
            raise SystemExit('unknown class %r (valid: %s)' % (c, ', '.join(charpack.CLASSES)))
    work = os.path.join(HERE, 'work', a.name)
    raw = os.path.join(work, 'raw')
    if os.path.isdir(work):  # clear contents (the folder itself may be some shell's cwd on Windows)
        for e in os.listdir(work):
            q = os.path.join(work, e)
            shutil.rmtree(q) if os.path.isdir(q) else os.remove(q)
    model = pmx.load(a.pmx)
    print('PMX: %d verts, %d tris, %d materials, %d bones' % (len(model.pos), len(model.faces),
                                                              len(model.materials), len(model.bones)))
    apply_moves(model, a.move)
    apply_drops(model, getattr(a, 'drop', None))
    apply_hand_scale(model, getattr(a, 'hand_scale', 1.0))
    apply_copy_weights(model, a.copy_weights, os.path.dirname(os.path.abspath(a.config)) if a.config else '.')
    apply_face_donor(model, a.face_donor, os.path.dirname(os.path.abspath(a.config)) if a.config else '.')
    per_mat, images = write_textures(model, os.path.dirname(os.path.abspath(a.pmx)), os.path.join(raw, 'images'),
                                     a.name, a.tex, a.materials)
    mat_names, mat_assets = write_materials(model, os.path.join(raw, 'materials', 'mc'), a.name, per_mat)
    vmodel = v_mat_names = None
    if a.viewhands_pmx:
        # first-person arms from ANOTHER PMX (2026-11-13: when one outfit variant's arms deform in first person,
        # while another variant's arms are fine). Its own textures / materials, named <name>_vh_*.
        vpath = a.viewhands_pmx if os.path.isabs(a.viewhands_pmx) else os.path.normpath(
            os.path.join(os.path.dirname(os.path.abspath(a.config)) if a.config else '.', a.viewhands_pmx))
        vmodel = pmx.load(vpath)
        v_per_mat, v_images = write_textures(vmodel, os.path.dirname(vpath), os.path.join(raw, 'images'),
                                             a.name + '_vh', a.tex, a.viewhands_materials)
        v_mat_names, v_mat_assets = write_materials(vmodel, os.path.join(raw, 'materials', 'mc'), a.name + '_vh',
                                                    v_per_mat)
        images = sorted(set(images) | set(v_images))
        mat_assets = sorted(set(mat_assets) | set(v_mat_assets), key=lambda n: (not n.endswith('_thermal'), n))
        print('viewhands from %s (materials %s)' % (os.path.basename(vpath), a.viewhands_use))
    # The engine allows 32767 verts per LOD of an animated model: split the body into a main model
    # (gets the hit detection) plus skinned attachments. Part 0 must contain the head and limbs.
    parts = [[int(x) for x in p.split(',') if x.strip()] for p in a.parts.split(';')]
    # "exclude": material indices left out entirely (props held in the hand, effects...)
    excl = sorted({int(x) for x in (a.exclude.replace(',', ' ').split() if isinstance(a.exclude, str)
                                    else a.exclude or [])})
    used = sorted(x for p in parts for x in p)
    if sorted(used + excl) != list(range(len(model.materials))):
        raise SystemExit('--parts + "exclude" must list every material index once: parts %s, exclude %s'
                         % (used, excl))
    for r in a.bone_rules or []:
        if (bool(r.get('prefix')) == bool(r.get('match')) or not (r.get('skin') or r.get('place'))
                or set(r) - {'prefix', 'match', 'skin', 'place'}):
            raise SystemExit('bad bone_rules entry %r (prefix or match, + skin and/or place)' % (r,))
        if r.get('match'):
            re.compile(r['match'])
    for c in a.chains or []:
        if (set(c) - {'name', 'parent', 'bones', 'place', 'sim'} or not re.fullmatch(r'[a-z0-9]+', c.get('name', ''))
                or not c.get('parent') or not c.get('bones')):
            raise SystemExit('bad chains entry %r (name [a-z0-9]+, parent COD bone, bones [PMX names], '
                             'optional place)' % (c,))
        for bn in c['bones']:
            if bn not in model.bone_index:
                raise SystemExit('chain %s: PMX bone %r not found' % (c['name'], bn))
    if a.long_hair not in ('chest', 'head'):
        raise SystemExit('"long_hair" is chest or head (got %r)' % a.long_hair)
    if excl:
        print('excluded materials: %s' % ', '.join('%d %s' % (i, model.materials[i]['name']) for i in excl))
    jobs = [('c_%s_fb' % a.name if k == 0 else 'c_%s_fb_p%d' % (a.name, k), TPL_BODY, False, set(p))
            for k, p in enumerate(parts)]
    jobs.append(('c_%s_viewhands' % a.name, TPL_VH, True,
                 (set(int(x) for x in a.viewhands_use) if a.viewhands_use else None) if vmodel is not None else
                 (set(range(len(model.materials))) - set(excl) if excl else None)))
    ratios = [float(x) for x in a.lods.split(',') if x.strip()] if a.lods else []
    if ratios and not os.path.isfile(a.blender):
        raise SystemExit('Blender not found: %s (use --blender or --lods "")' % a.blender)
    if a.skeleton is not None and not isinstance(a.skeleton, dict):
        raise SystemExit('"skeleton" must be an object (got %r)' % (a.skeleton,))
    skel_cfg = a.skeleton or {}
    skel = {k: float(skel_cfg.get(k, 0.0)) for k in SKELETON_KEYS}
    bad = set(skel_cfg) - set(SKELETON_KEYS) - set(SKELETON_BONE_KEYS)
    if bad or any(not 0.0 <= v <= 1.0 for v in skel.values()):
        raise SystemExit('"skeleton" takes %s, each 0..1, plus shoulder_bone (inches) / arm_bone '
                         '(scale or {"le", "ri"}) (got %r)'
                         % ('/'.join(SKELETON_KEYS), a.skeleton))
    try:
        shoulder_bone = float(skel_cfg.get('shoulder_bone', 0.0))
        arm_le, arm_ri = arm_bone_factors(skel_cfg.get('arm_bone', 1.0))
    except (TypeError, ValueError) as e:
        raise SystemExit('"skeleton": %s (got %r)' % (e, a.skeleton))
    if not math.isfinite(shoulder_bone) or shoulder_bone < 0.0:
        raise SystemExit('"skeleton.shoulder_bone" is the total narrowing in inches, >= 0 (got %r)'
                         % (skel_cfg.get('shoulder_bone'),))
    bone_skel = bool(shoulder_bone or arm_le != 1.0 or arm_ri != 1.0)
    models = []
    dobj_bones = 0
    for asset, tpl, vh, mats in jobs:
        sk = Skeleton(tpl)
        # Mesh shoulder target: capture the stock z BEFORE shoulder_bone moves the joint, so `shoulder`
        # keeps its old 0..1 meaning and the mesh only fills what the bone did not narrow already.
        stock_shoulder = None
        if not vh and shoulder_bone and skel['shoulder']:
            stock_shoulder = {s: sk.J('j_shoulder_' + s)[2] for _, s, _ in SIDES}
        if not vh and (any(skel.values()) or bone_skel):
            # body + attachments share one adjusted bind pose (the first-person arms keep theirs)
            slog = adjust_skeleton(sk, body_point_fn(model, a.scale), hip=skel['hip'], neck=skel['neck'],
                                   spine=skel['spine'], legs=skel['legs'],
                                   shoulder_bone=shoulder_bone, arm_bone=(arm_le, arm_ri))
            if asset == jobs[0][0]:
                extra = (' + shoulder_bone %.2f in, arm_bone le %.3f ri %.3f'
                         % (shoulder_bone, arm_le, arm_ri)) if bone_skel else ''
                print('skeleton %s (shoulder: mesh only)%s:\n  %s' % (skel, extra, '\n  '.join(slog)))
        surfs, st = convert_mesh(vmodel if (vh and vmodel is not None) else model, sk, a.scale, vh,
                                 v_mat_names if (vh and vmodel is not None) else mat_names, mats, a.torso_depth,
                                 a.arm_thick,
                                 0.0 if vh else skel['shoulder'], a.long_hair, a.head_bones, a.wrap,
                                 a.bone_rules, a.chains, stock_shoulder=stock_shoulder,
                                 face_rig=a.face_rig,
                                 log=print if asset == jobs[0][0] else (lambda *_: None),
                                 **({'joint_fix': a.joint_fix} if a.joint_fix else {}),
                                 **({'push': a.push} if a.push else {}),
                                 **({'foot_lift': a.foot_lift} if a.foot_lift else {}),
                                 **({'thumb_slim': a.thumb_slim, 'thumb_in': a.thumb_in, 'vh_arm_thick': a.vh_arm_thick} if vh else {}))
        print('%-20s %6d verts %6d tris %2d surfaces' % (asset, st['verts'], st['tris'], st['surfaces']))
        if st['missing_frames']:
            raise SystemExit('unmapped targets: %s' % st['missing_frames'])
        if st['verts'] > 32767:
            raise SystemExit('%s has %d verts (> 32767): change --parts' % (asset, st['verts']))
        wa = winding_agreement(surfs)
        if wa < 0.9:
            raise SystemExit('%s: only %.1f%% of triangles face along their normals' % (asset, 100 * wa))
        keep = pruned_joints(sk, surfs) if (asset != jobs[0][0] and not vh) else None
        if asset == jobs[0][0] and a.prune_face:
            used = {sk.joint_names[j] for s_ in surfs for jj, ww in zip(s_['joints'], s_['weights'])
                    for j, w in zip(jj, ww) if w > 0}
            keep = [k for k, n in enumerate(sk.joint_names) if n not in FACE_BONES or n in used]
            print('%-20s prune_face: %d face bones dropped' % ('', len(sk.joint_names) - len(keep)))
        rel = 'model_export/%s_lod0.gltf' % asset
        bones = write_gltf(os.path.join(raw, rel), sk, surfs, keep)
        print('%-20s %6d bones, winding ok %.1f%%' % ('', bones, 100 * wa))
        lods = [(LOD_DIST[0] if (not vh and ratios) else None, rel)]
        if not vh and ratios:
            # the engine handles skinned-vertex cache overflow by dropping to lower LODs:
            # without LODs the models flicker in and out (seen in game)
            glbs = blender_lods(a.blender, os.path.join(raw, rel), os.path.join(work, 'lod_tmp', asset), ratios,
                                {'mtl_%s_%s' % (a.name, k): v for k, v in (a.lod_keep or {}).items()})
            for k, glb in enumerate(glbs, 1):
                ls = read_glb_surfaces(glb, sk)
                lrel = 'model_export/%s_lod%d.gltf' % (asset, k)
                write_gltf(os.path.join(raw, lrel), sk, ls, keep)
                nv = sum(len(x['pos']) for x in ls)
                print('%-20s lod%d %6d verts %6d tris, winding ok %.1f%%' % (
                    '', k, nv, sum(len(x['indices']) // 3 for x in ls), 100 * winding_agreement(ls)))
                lods.append((LOD_DIST[k], lrel))
        if not vh:
            dobj_bones += bones
        write_xmodel(os.path.join(raw, 'xmodel', asset + '.json'), lods, 'viewhands' if vh else 'fb')
        models.append(asset)
    # The 160-bone DObj limit also counts what the player holds / carries: gun world model + attachment
    # models (stock guns up to 8 bones), stowed riot shield (10), carried sentry (15), trophy (17).
    # 158 crashed in game ("dobj ... has more than 160 bones" on spawn); 141 tested OK.
    print('dobj bones: body + attachments = %d (keep <= %d; the held weapon adds more)' % (dobj_bones, BONES_SAFE))
    if dobj_bones > BONES_MAX:
        raise SystemExit('body + attachments have %d bones: the engine limit is 160 per player INCLUDING the '
                         'held weapon -> keep it <= %d (put every material with hand weights into part 0, '
                         'so attachments carry no finger bones)' % (dobj_bones, BONES_SAFE))
    if dobj_bones > BONES_SAFE:
        print('  warning: %d bones leaves little room for weapon / riot shield / sentry (<= %d recommended)'
              % (dobj_bones, BONES_SAFE))
    skel_manifest = dict(skel)
    if 'shoulder_bone' in skel_cfg:
        skel_manifest['shoulder_bone'] = shoulder_bone
    if 'arm_bone' in skel_cfg:
        skel_manifest['arm_bone'] = {'le': arm_le, 'ri': arm_ri}
    manifest = {'name': a.name, 'label': a.label or a.name, 'factions': a.factions, 'body': models[0],
                'parts': models[1:-1], 'viewhands': models[-1], 'images': images, 'materials': mat_assets,
                'xmodels': models, 'pmx': os.path.abspath(a.pmx), 'skeleton': skel_manifest,
                'classes': list(a.classes)}
    if a.chains and not os.environ.get('CF_NO_BAKE'):  # CF_NO_BAKE=1: keep chain bones, skip physbake
        # secondary motion: chain tracks simulated into every stock full-body player anim (physbake.py)
        import physbake
        physbake.ensure_stock()
        pdir = os.path.join(work, 'phys_xanim')
        names = physbake.bake_package(os.path.join(raw, 'model_export', '%s_lod0.gltf' % models[0]), a.chains, pdir)
        shutil.copytree(pdir, os.path.join(raw, 'xanim'), dirs_exist_ok=True)
        manifest['phys'] = {'bones': [b for c in a.chains for b in physbake.chain_bones(c)], 'xanims': names}
        print('物理动画：%d 个全身动画带 %d 根链骨骼' % (len(names), len(manifest['phys']['bones'])))
    face_lines = []
    if a.face_anims:
        # EXPERIMENT (2026-12-03, cases/face_research.md 6.3): toned-down pf_* (facetune.py) override the stock
        # face anims, and a patched clientscripts/mp/_load.csc turns the stock face system on in MP (it is
        # ZM-only in stock). The csc is global: every player with face bones animates while this mod is loaded.
        fdir = os.path.join(HERE, 'research', 'face')
        pf = os.path.join(fdir, 'tuned_pf')
        # every csc staged by csc_override/build_csc.py (_load.csc: face system on in MP; _callbacks.csc: corpse
        # gets pf_death, else it keeps the copied idle loop and blinks after death - user test 2026-12-03)
        sdir = os.path.join(fdir, 'csc_override', 'build', 'staging', 'raw')
        cscs = sorted(os.path.relpath(os.path.join(d, f), sdir).replace(os.sep, '/')
                      for d, _, fs in os.walk(os.path.join(sdir, 'clientscripts')) for f in fs if f.endswith('.csc'))
        if 'clientscripts/mp/_load.csc' not in cscs:
            raise SystemExit('face_anims: run research/face/csc_override/build_csc.py first (no staged _load.csc)')
        os.makedirs(os.path.join(raw, 'xanim'), exist_ok=True)
        pfn = [n for n in sorted(os.listdir(pf)) if n.startswith('pf_')]
        for n in pfn:
            shutil.copyfile(os.path.join(pf, n), os.path.join(raw, 'xanim', n))
        # stock death anims minus their face tracks (facetune.strip_face, user test 5 2026-12-03: back knife /
        # back shot corpses only half closed the eyes). A physics-baked copy already in raw/xanim is stripped
        # in place instead of overwritten.
        import facetune
        dd = os.path.join(fdir, 'tuned_death')
        if not os.path.isdir(dd) or not os.listdir(dd):
            raise SystemExit('face_anims: run facetune.py first (no research/face/tuned_death)')
        fb = facetune.face_bones()
        for n in sorted(os.listdir(dd)):
            dst = os.path.join(raw, 'xanim', n)
            if os.path.isfile(dst):
                out = facetune.strip_face(open(dst, 'rb').read(), fb)
                if out is not None:
                    open(dst, 'wb').write(out)
            else:
                shutil.copyfile(os.path.join(dd, n), dst)
            pfn.append(n)
        for c in cscs:
            os.makedirs(os.path.dirname(os.path.join(raw, c)), exist_ok=True)
            shutil.copyfile(os.path.join(sdir, c), os.path.join(raw, c))
        face_lines = ['xanim,%s' % n for n in pfn] + ['script,%s' % c for c in cscs]
        manifest['face'] = {'xanims': pfn, 'scripts': cscs}
        print('face anims: %d pf_* / stripped death anims + %s' % (len(pfn), ', '.join(cscs)))
    zs = os.path.join(work, 'zone_source')
    os.makedirs(zs, exist_ok=True)
    # T6 images built by OAT carry no pixel data in the ff; the engine loads images/<name>.iwi from an iwd
    # next to mod.ff (Plutonium searches iwds in the mod folder). Without it everything renders black.
    lines = ['>game,T6', '>name,mod', '>iwd,mod', ''] + charpack.zone_lines([manifest])  # includes face_anims lines
    open(os.path.join(zs, a.name + '.zone'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    cmd = [os.path.join(OAT, 'Linker.exe'), '--base-folder', work,
           '--load', os.path.join(GAME, 'zone', 'all', 'patch_mp.ff'),
           '--load', os.path.join(GAME, 'zone', 'all', 'common_mp.ff'), a.name]
    print('Linker:', ' '.join(cmd[1:]))
    r = subprocess.run(cmd, capture_output=True, text=True, errors='replace')
    tail = [l for l in (r.stdout + r.stderr).splitlines() if not l.startswith(('Loaded ', 'Unloaded '))]
    print('\n'.join(tail[-25:]))
    ff = os.path.join(work, 'zone_out', a.name, 'mod.ff')
    if r.returncode != 0 or not os.path.isfile(ff) or not os.path.isfile(ff[:-3] + '.iwd'):
        raise SystemExit('Linker failed')
    # OAT's XBoneInfo is in the wrong space and its partClassification is the SP table: copy the stock
    # body's hitboxes into the main model, zero the attachments' boxes (tested in game: hits on the hair,
    # no headshots without this)
    charpack.post_link(ff, [dict(manifest, dir=work)], log=print)
    charpack.write_manifest(work, manifest)
    charpack.preview_path(dict(manifest, dir=work), make=True)  # PIL fallback thumbnail
    blender_preview_for(a.name)   # the WeaponForge mod manager shows preview_blender.png (this build just wiped it)
    print('built %s (%.1f MB) + mod.iwd (%.1f MB)' % (ff, os.path.getsize(ff) / 1048576,
                                                     os.path.getsize(ff[:-3] + '.iwd') / 1048576))

REQUIRED_BONES = ['左足', '右足', '上半身', '上半身2', '首', '頭'] + [
    side + b for side in ('左', '右') for b in
    ['肩', '腕', 'ひじ', '手首', '足', 'ひざ', '足首', '親指０', '親指１', '親指２'] +
    [f + d for f in ('人指', '中指', '薬指', '小指') for d in '１２３']]
REGIONS = ('head', 'arms', 'hands', 'legs', 'torso')
MAX_VERTS = 32000  # engine limit 32767 per LOD of an animated model, keep a margin

def region_of(t):
    if t in ('head', 'neck'):
        return 'head'
    if t.startswith(('j_thumb', 'j_index', 'j_mid', 'j_ring', 'j_pinky', 'j_wrist_')):
        return 'hands'
    if t.startswith(('j_shoulder', 'shoulder', 'j_elbow', 'j_wristtwist', 'j_clavicle')):
        return 'arms'
    if t.startswith(('j_hip', 'j_knee', 'j_ankle', 'j_ball')):
        return 'legs'
    return 'torso'

def cmd_info(a):
    """Pre-flight for a new PMX: which bones CharForge needs are missing, and how to split the body."""
    model = pmx.load(a.pmx)
    print('PMX: %s | %d verts, %d tris, %d materials, %d bones' % (
        model.name, len(model.pos), len(model.faces), len(model.materials), len(model.bones)))
    missing = [b for b in REQUIRED_BONES if b not in model.bone_index]
    print('required bones missing: %s' % (missing or 'none'))
    if missing:
        print('  -> map them in body_explicit_map()/build_frames() before building (e.g. a model without')
        print('     上半身3 needs back_low/back_mid frames re-pointed). 上半身1 is optional (virtual midpoint).')
        return
    bmap = map_bones_body(model)
    rows = []
    for mi, mat in enumerate(model.materials):
        lo, hi = mat['faces']
        verts = set(v for f in model.faces[lo:hi] for v in f)
        cov = dict.fromkeys(REGIONS, 0.0)
        for v in verts:
            for b, x in model.weights[v]:
                cov[region_of(bmap.get(b, 'pelvis'))] += x
        rows.append((mi, mat['name'], hi - lo, len(verts), cov))
    print('%3s %-16s %7s %7s  %s' % ('idx', 'material', 'tris', 'verts', '  '.join('%6s' % r for r in REGIONS)))
    for mi, name, tris, nv, cov in rows:
        print('%3d %-16s %7d %7d  %s' % (mi, name[:16], tris, nv, '  '.join('%6d' % cov[r] for r in REGIONS)))
    # main model = hit detection carrier: it must cover head + limbs; extra parts are attached skinned.
    # Greedy: materials covering head/arms/hands/legs go to the main model first (most limb coverage
    # first), everything else is first-fit-decreasing packed into attachments.
    def limb_score(r):
        c = r[4]
        return c['head'] + c['arms'] + c['hands'] + c['legs']
    main, size = [], 0
    for r in sorted(rows, key=lambda r: -limb_score(r) / max(1, r[3])):
        if limb_score(r) > 0.2 * r[3] and size + r[3] <= MAX_VERTS:
            main.append(r[0]); size += r[3]
    parts = [main]
    sizes = [size]
    for r in sorted((r for r in rows if r[0] not in main), key=lambda r: -r[3]):
        if r[3] > MAX_VERTS:
            print('material %d alone has %d verts > %d: split it (or decimate) before building' % (
                r[0], r[3], MAX_VERTS))
            return
        for k in range(1, len(parts)):
            if sizes[k] + r[3] <= MAX_VERTS:
                parts[k].append(r[0]); sizes[k] += r[3]
                break
        else:
            parts.append([r[0]]); sizes.append(r[3])
    covered = set(REGIONS[:4])
    have = set(reg for r in rows if r[0] in main for reg in REGIONS[:4] if r[4][reg] > 0)
    print('suggested --parts "%s"   (verts per model: %s)' % (
        ';'.join(','.join(str(x) for x in sorted(p)) for p in parts), sizes))
    if covered - have:
        print('  warning: main model does not cover %s -> no hits there; move a material into part 0'
              % sorted(covered - have))
    print('  bone budget (160 per player) is checked by build after pruning the attachments.')

def cmd_install(a):
    import charpack
    charpack.install_standalone(a.name, log=print)

def cmd_install_merged(a):
    """Several built packages -> one mod (e.g. per-class characters of one faction set)."""
    import charpack
    charpack.install_merged(a.mod, [n for n in a.names.replace(',', ' ').split() if n], log=print)

def cmd_uninstall(a):
    """Removes mod.ff / mod.iwd / mod.json of mp_<name> only (the game keeps player data in the folder)."""
    import charpack
    charpack.uninstall_standalone(a.name, log=print)

def main():
    ap = argparse.ArgumentParser()
    sub_ = ap.add_subparsers(dest='cmd', required=True)
    b = sub_.add_parser('build')
    b.add_argument('--config', help='characters/<name>.json (pmx, parts, factions, per-material maps)')
    b.add_argument('--pmx')
    b.add_argument('--name')
    b.add_argument('--label', help='display name (WeaponForge list)')
    b.add_argument('--factions', help='factions to replace, e.g. "seals" or "seals,pmc"')
    b.add_argument('--scale', type=float)
    b.add_argument('--tex', type=int)
    b.add_argument('--torso-depth', type=float, help='front-back scale of crotch..chest (default 1.2)')
    b.add_argument('--arm-thick', type=float, help='thickness scale of upper arm + forearm (default 1.15)')
    b.add_argument('--blender')
    b.add_argument('--lods', help='decimation ratios for lod1..3 ("" = no LODs)')
    b.add_argument('--parts', help='material indices per model, ";" between models; first = main body')
    n = sub_.add_parser('info')
    n.add_argument('--pmx', required=True)
    i = sub_.add_parser('install')
    i.add_argument('--name', default='mychar')
    mm = sub_.add_parser('install-merged', help='link several built packages into one mod')
    mm.add_argument('--mod', required=True, help='mod folder name, must start with mp_ (e.g. mp_mychars)')
    mm.add_argument('--names', required=True, help='package names, comma separated')
    u = sub_.add_parser('uninstall', help='remove mod.ff/mod.iwd/mod.json of mp_<name> (player data is kept)')
    u.add_argument('--name', default='mychar')
    a = ap.parse_args()
    {'build': cmd_build, 'install': cmd_install, 'info': cmd_info, 'uninstall': cmd_uninstall,
     'install-merged': cmd_install_merged}[a.cmd](a)

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
