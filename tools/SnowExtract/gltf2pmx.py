"""Snowbreak (UE4, Bip001 rig) glTF -> PMX for CharForge. Pure Python, run with `python -I`.

usage:
  python -I gltf2pmx.py --out <dir>/<name>.pmx --texroot <export root> \
      --mesh body.glb [--mesh face.glb --matrix "r00,r01,...,r23" --parent 頭] [--share shoe.glb] [--name NAME]

* First --mesh is the body (Bip001 skeleton). Each later --mesh may carry --matrix (12 numbers, row-major 3x4,
  glTF space, metres) and --parent (PMX bone its root joints hang from).
* --share meshes (shoes, extra body parts on the same Bip001 skeleton) are appended after all --mesh ones and
  reuse the already-created bones by name (2026-11-08, dorm outfits).
* Coordinates: PMX = (-z, y, -x) * 12.5 of glTF (metres): glTF is right-handed, PMX left-handed, so one
  axis MUST flip (MMD: front = -Z, character's left = +X; check that 左腕 has x > 0). The first version used
  the pure rotation (z, y, -x): the model came out mirrored, 左 bones at -x, and CharForge twisted the
  shoulders and hips into flat bars (user-tested). 1 MMD unit = 0.08 m.
* Bip001 core bones are renamed to MMD standard names (see BIP); everything else keeps its game name and
  CharForge folds it into the nearest mapped ancestor.
* Textures: diffuse = PM_Diffuse (or DiffuseColor) of the material-instance json CUE4Parse exported next to
  the textures; copied next to the PMX. Normal map path and BlendMode are printed for the CharForge config.
"""
import argparse, json, os, re, shutil, struct, sys

BIP = {'Bip001': 'センター', 'Bip001-Pelvis': '下半身', 'Bip001-Spine': '上半身', 'Bip001-Spine1': '上半身1',
       'Bip001-Spine2': '上半身2', 'Bip001-Neck': '首', 'Bip001-Head': '頭', 'root_01': '全ての親'}
FING = {'0': '親指', '1': '人指', '2': '中指', '3': '薬指', '4': '小指'}
for S, J in (('L', '左'), ('R', '右')):
    BIP.update({'Bip001-%s-Clavicle' % S: J + '肩', 'Bip001-%s-UpperArm' % S: J + '腕',
                'Bip001-%s-Forearm' % S: J + 'ひじ', 'Bip001-%s-Hand' % S: J + '手首',
                'Bip001-%sUpArmTwist' % S: J + '腕捩', 'Bip001-%sUpArmTwist1' % S: J + '腕捩1',
                'Bip001-%sForeTwist' % S: J + '手捩', 'Bip001-%sForeTwist1' % S: J + '手捩1',
                'Bip001-%s-ForeTwist' % S: J + '手捩', 'Bip001-%s-ForeTwist1' % S: J + '手捩1',
                'Bip001-%s-Thigh' % S: J + '足', 'Bip001-%s-Calf' % S: J + 'ひざ',
                'Bip001-%s-Foot' % S: J + '足首', 'Bip001-%s-Toe0' % S: J + 'つま先'})
    for f, jp in FING.items():
        # Bip finger chain: FingerN, FingerN1, FingerN2. MMD thumb is 親指０１２, others １２３.
        digits = '０１２' if f == '0' else '１２３'
        BIP['Bip001-%s-Finger%s' % (S, f)] = J + jp + digits[0]
        BIP['Bip001-%s-Finger%s1' % (S, f)] = J + jp + digits[1]
        BIP['Bip001-%s-Finger%s2' % (S, f)] = J + jp + digits[2]


def bip_for(joint_names):
    """BIP adjusted to this skeleton.  Some rigs (2026-11-30) have FOUR bones per finger:
    FingerN is a metacarpal sitting ~0.4 MMD units from the wrist, then FingerN1/N2/N3.  With the 3-bone table
    the metacarpal became 指１ and CharForge stretched wrist->metacarpal to the BO2 palm length (palm ~2.5x,
    hand a huge blob in game).  When FingerN3 exists the chain shifts by one: FingerN keeps its game name
    (unmapped -> folds into the wrist), N1/N2/N3 -> 指１２３.  Thumbs are never shifted."""
    m = dict(BIP)
    shifted = []
    for S, J in (('L', '左'), ('R', '右')):
        for f, jp in FING.items():
            if f == '0' or 'Bip001-%s-Finger%s3' % (S, f) not in joint_names:
                continue
            m.pop('Bip001-%s-Finger%s' % (S, f), None)
            m['Bip001-%s-Finger%s1' % (S, f)] = J + jp + '１'
            m['Bip001-%s-Finger%s2' % (S, f)] = J + jp + '２'
            m['Bip001-%s-Finger%s3' % (S, f)] = J + jp + '３'
            shifted.append(S + f)
    if shifted:
        print('4-bone fingers (metacarpal + 3): shifted', ' '.join(shifted))
    return m


SCALE = 12.5  # MMD units per metre

# ------------------------------------------------------------------ math
def mmul(A, B):
    return [[sum(A[i][k] * B[k][j] for k in range(4)) for j in range(4)] for i in range(4)]

def trs(nd):
    t = nd.get('translation', [0, 0, 0]); x, y, z, w = nd.get('rotation', [0, 0, 0, 1]); s = nd.get('scale', [1, 1, 1])
    R = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
         [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
         [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    return [[R[i][0] * s[0], R[i][1] * s[1], R[i][2] * s[2], t[i]] for i in range(3)] + [[0, 0, 0, 1]]

def xf(M, p, w=1.0):
    return [M[i][0] * p[0] + M[i][1] * p[1] + M[i][2] * p[2] + M[i][3] * w for i in range(3)]

def to_pmx(p, scale=SCALE):
    return (-p[2] * scale, p[1] * scale, -p[0] * scale)

# ------------------------------------------------------------------ glTF
CT = {5120: 'b', 5121: 'B', 5122: 'h', 5123: 'H', 5125: 'I', 5126: 'f'}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}

UV1_RE = None  # --uv1 REGEX: materials whose game shader has UseUV1 = 1 sample TEXCOORD_1 (e.g. girl014 hair01)


def uvkey(G, pr, at):
    import re
    if UV1_RE is not None and 'TEXCOORD_1' in at and 'material' in pr:
        nm = G.g['materials'][pr['material']].get('name', '')
        if re.search(UV1_RE, nm):
            return 'TEXCOORD_1'
    return 'TEXCOORD_0'



class Glb:
    def __init__(self, path):
        b = open(path, 'rb').read()
        n = struct.unpack_from('<I', b, 12)[0]
        self.g = json.loads(b[20:20 + n])
        o = 20 + n
        bl = struct.unpack_from('<I', b, o)[0]
        self.bin = b[o + 8:o + 8 + bl]
        self.path = path

    def acc(self, i):
        a = self.g['accessors'][i]; bv = self.g['bufferViews'][a['bufferView']]
        c = CT[a['componentType']]; k = NC[a['type']]; sz = struct.calcsize(c)
        st = bv.get('byteStride', sz * k); base = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
        out = [struct.unpack_from('<%d%s' % (k, c), self.bin, base + j * st) for j in range(a['count'])]
        if a.get('normalized'):
            mx = {'B': 255.0, 'H': 65535.0, 'b': 127.0, 'h': 32767.0}[c]
            out = [tuple(v / mx for v in t) for t in out]
        return out

    def worlds(self):
        nodes = self.g['nodes']; par = {}
        for i, nd in enumerate(nodes):
            for ch in nd.get('children', []):
                par[ch] = i
        W = {}
        def w(i):
            if i not in W:
                W[i] = mmul(w(par[i]), trs(nodes[i])) if i in par else trs(nodes[i])
            return W[i]
        for i in range(len(nodes)):
            w(i)
        return W, par

# ------------------------------------------------------------------ PMX writer
def wtxt(s):
    b = s.encode('utf-16-le'); return struct.pack('<i', len(b)) + b

def write_pmx(path, name, verts, faces, textures, materials, bones):
    o = bytearray(b'PMX ' + struct.pack('<f', 2.0) + bytes([8, 0, 0, 4, 4, 4, 4, 4, 4]))
    o += wtxt(name) + wtxt(name) + wtxt('converted by SnowExtract/gltf2pmx.py') + wtxt('')
    o += struct.pack('<i', len(verts))
    for p, n, uv, w in verts:
        o += struct.pack('<8f', *p, *n, *uv)
        if len(w) == 1:
            o += struct.pack('<Bi', 0, w[0][0])
        elif len(w) == 2:
            o += struct.pack('<Biif', 1, w[0][0], w[1][0], w[0][1])
        else:
            w = (w + [(0, 0.0)] * 4)[:4]
            o += struct.pack('<B4i4f', 2, *[x[0] for x in w], *[x[1] for x in w])
        o += struct.pack('<f', 1.0)
    o += struct.pack('<i', len(faces) * 3)
    for f in faces:
        o += struct.pack('<3i', *f)
    o += struct.pack('<i', len(textures))
    for t in textures:
        o += wtxt(t)
    o += struct.pack('<i', len(materials))
    for m in materials:
        o += wtxt(m['name']) + wtxt(m['name'])
        o += struct.pack('<4f3ff3f', 1, 1, 1, 1, 0, 0, 0, 5.0, 0.5, 0.5, 0.5)
        o += struct.pack('<B4ff', 0x01 | 0x02 | 0x04 | 0x08, 0, 0, 0, 1, 1.0)   # double-sided, shadows
        o += struct.pack('<iiBBB', m['tex'], -1, 0, 1, 0)                         # tex, sphere, mode, shared toon 0
        o += wtxt(m.get('memo', '')) + struct.pack('<i', m['count'] * 3)
    o += struct.pack('<i', len(bones))
    for b in bones:
        o += wtxt(b['name']) + wtxt(b['name']) + struct.pack('<3fi', *b['pos'], b['parent'])
        o += struct.pack('<iH3f', 0, 0x0002 | 0x0008 | 0x0010 | (0x0004 if b['parent'] < 0 else 0), 0, 0, 0)
    o += struct.pack('<i', 0)                                                     # morphs
    o += struct.pack('<i', 2)                                                     # display frames
    o += wtxt('Root') + wtxt('Root') + struct.pack('<Bi', 1, 1) + struct.pack('<Bi', 0, 0)
    o += wtxt('表情') + wtxt('Exp') + struct.pack('<Bi', 1, 0)
    o += struct.pack('<i', 0) + struct.pack('<i', 0)                              # rigid bodies, joints
    open(path, 'wb').write(o)

# ------------------------------------------------------------------ rigid static meshes (2026-11-12, Mia lv2 ears)
def add_static(spec, a, verts, faces, materials, bone_of, body_W, body_idx):
    path, node, q, t, sc, mname = spec.split('|')
    qx, qy, qz, qw = [float(x) for x in q.split(',')]
    t = [float(x) for x in t.split(',')]; sc = float(sc)
    R = [[1 - 2 * (qy * qy + qz * qz), 2 * (qx * qy - qz * qw), 2 * (qx * qz + qy * qw)],
         [2 * (qx * qy + qz * qw), 1 - 2 * (qx * qx + qz * qz), 2 * (qy * qz - qx * qw)],
         [2 * (qx * qz - qy * qw), 2 * (qy * qz + qx * qw), 1 - 2 * (qx * qx + qy * qy)]]
    sw = lambda v: [v[0], v[2], v[1]]                      # glTF <-> UE (its own inverse)
    rot = lambda v: [sum(R[r][c] * v[c] for c in range(3)) for r in range(3)]
    ni = body_idx[node]; Wb = body_W[ni]; bi = bone_of[(0, ni)]
    def world(v, w=1.0):
        u = sw([c * 100 for c in v])
        p = rot([sc * c for c in u])
        if w:
            p = [x + y for x, y in zip(p, t)]
        l = [c / 100 for c in sw(p)]
        return [sum(Wb[r][c] * l[c] for c in range(3)) + Wb[r][3] * w for r in range(3)]
    G = Glb(path)
    base = len(verts); ntri = 0
    for mesh in G.g['meshes']:
        for pr in mesh['primitives']:
            at = pr['attributes']
            P = G.acc(at['POSITION']); N = G.acc(at['NORMAL']); UV = G.acc(at[uvkey(G, pr, at)]); I = G.acc(pr['indices'])
            b0 = len(verts)
            for k in range(len(P)):
                n = world(N[k], 0.0); nl = sum(c * c for c in n) ** 0.5 or 1.0
                verts.append((to_pmx(world(P[k])), to_pmx([c / nl for c in n], 1.0), UV[k][:2], [(bi, 1.0)]))
            tri = [tuple(b0 + I[k + j][0] for j in range(3)) for k in range(0, len(I), 3)]
            if a.flip:
                tri = [(x[0], x[2], x[1]) for x in tri]
            # VFX shells drawn two-sided may have normals against the winding (Mia ear_out: 0% agree) -> flip normals
            agree = 0
            for x in tri:
                p = [verts[i][0] for i in x]
                e1 = [p[1][k] - p[0][k] for k in range(3)]; e2 = [p[2][k] - p[0][k] for k in range(3)]
                n = [e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]]
                vn = [sum(verts[i][1][k] for i in x) for k in range(3)]
                agree += sum(u * v for u, v in zip(n, vn)) > 0
            if tri and agree < len(tri) / 2:
                for i in range(b0, len(verts)):
                    pp, nn, uu, ww = verts[i]
                    verts[i] = (pp, [-c for c in nn], uu, ww)
                print('  %s: normals flipped (only %d/%d triangles agreed)' % (os.path.basename(path), agree, len(tri)))
            faces += tri; ntri += len(tri)
    materials.append({'name': mname, 'tex': -1, 'count': ntri, 'memo': 'static %s on %s' % (os.path.basename(path), node)})
    print('material %2d %-22s verts %5d tris %5d static on %s' % (len(materials) - 1, mname, len(verts) - base, ntri, node))

# ------------------------------------------------------------------ main
def find_json(texroot, matname):
    for dp, _, fs in os.walk(texroot):
        if matname + '.json' in fs:
            return os.path.join(dp, matname + '.json')
    return None

def obj_png(texroot, objpath):
    # "Game/Content/.../x_d.0" -> <texroot>/Game/Content/.../x_d.png
    rel = objpath.rsplit('.', 1)[0] + '.png'
    p = os.path.join(texroot, rel)
    if os.path.exists(p):
        return p
    # some textures export as a folder: x_d/x_d1.png (dorm hair, 2026-11-08)
    d = p[:-4]
    if os.path.isdir(d):
        pngs = sorted(f for f in os.listdir(d) if f.lower().endswith('.png'))
        if pngs:
            return os.path.join(d, pngs[0])
    return None

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--uv1', default=None, help='regex of material names that use TEXCOORD_1 (UseUV1=1)')
    ap.add_argument('--out', required=True)
    ap.add_argument('--texroot', required=True)
    ap.add_argument('--mesh', action='append', required=True)
    ap.add_argument('--matrix', action='append', default=[])
    ap.add_argument('--parent', action='append', default=[])
    ap.add_argument('--name', default=None)
    ap.add_argument('--share', action='append', default=[],
                    help='extra mesh on the body skeleton (shoes, body02): reuse body bones by name, add only missing ones')
    ap.add_argument('--static', action='append', default=[],
                    help='rigid VFX static mesh on a body bone (Niagara mesh particle in local space): '
                         '"<glb>|<body node>|qx,qy,qz,qw|tx,ty,tz|scale|<material name>" - quaternion/offset (cm) in UE '
                         'socket space, glTF<->UE = swap Y/Z; all vertices weighted 1.0 to that bone, no texture')
    ap.add_argument('--flip', type=int, default=1, help='reverse triangle winding (needed with the mirror; check normals agree like the sdy PMX)')
    a = ap.parse_args()
    global UV1_RE
    UV1_RE = a.uv1
    shared = a.share
    a.mesh = a.mesh + shared
    outdir = os.path.dirname(os.path.abspath(a.out)); os.makedirs(outdir, exist_ok=True)

    verts, faces, textures, materials, bones = [], [], [], [], []
    bone_of = {}         # (mesh_index, node_index) -> pmx bone index
    tex_index = {}
    body_W = body_idx = None
    for mi, path in enumerate(a.mesh):
        G = Glb(path); g = G.g
        T = [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]
        is_shared = mi >= len(a.mesh) - len(shared)
        if mi > 0 and not is_shared and mi - 1 < len(a.matrix) and a.matrix[mi - 1]:
            v = [float(x) for x in a.matrix[mi - 1].split(',')]
            T = [v[0:4], v[4:8], v[8:12], [0, 0, 0, 1]]
        W, par = G.worlds()
        if mi == 0:
            body_W, body_idx = W, {nd.get('name'): i for i, nd in enumerate(g['nodes'])}
        joints = g['skins'][0]['joints']; jset = set(joints)
        if mi == 0:
            BIPX = bip_for({g['nodes'][j].get('name') for j in joints})
        parent_name = a.parent[mi - 1] if mi > 0 and not is_shared and mi - 1 < len(a.parent) else None
        # bones in hierarchy order (parents first)
        order = []
        def visit(i):
            if i in jset and (mi, i) not in bone_of and i not in order:
                order.append(i)
            for ch in g['nodes'][i].get('children', []):
                visit(ch)
        roots = [i for i in range(len(g['nodes'])) if i not in par]
        for r in roots:
            visit(r)
        name_idx = {b['name']: k for k, b in enumerate(bones)}
        for i in order:
            nm = g['nodes'][i].get('name') or 'node%d' % i
            nm = BIPX.get(nm, nm) if (mi == 0 or is_shared) else nm
            if is_shared and nm in name_idx:
                bone_of[(mi, i)] = name_idx[nm]
                continue
            if nm in name_idx:
                nm = '%s_%d' % (nm, mi)
            p = i
            while p in par and par[p] not in jset:
                p = par[p]
            pidx = bone_of.get((mi, par[p])) if p in par else None
            if pidx is None:
                pidx = name_idx.get(parent_name, -1) if parent_name else -1
            pos = to_pmx(xf(T, [W[i][0][3], W[i][1][3], W[i][2][3]]))
            bone_of[(mi, i)] = len(bones); name_idx[nm] = len(bones)
            bones.append({'name': nm, 'pos': pos, 'parent': pidx})
        # meshes
        for mesh in g['meshes']:
            for pr in mesh['primitives']:
                at = pr['attributes']
                P = G.acc(at['POSITION']); N = G.acc(at['NORMAL']); UV = G.acc(at[uvkey(G, pr, at)])
                J = G.acc(at['JOINTS_0']); WT = G.acc(at['WEIGHTS_0']); I = G.acc(pr['indices'])
                base = len(verts)
                for k in range(len(P)):
                    wl = {}
                    for j, w in zip(J[k], WT[k]):
                        if w > 1e-4:
                            bi = bone_of[(mi, joints[j])]; wl[bi] = wl.get(bi, 0) + w
                    s = sum(wl.values()) or 1.0
                    wl = sorted(((b, w / s) for b, w in wl.items()), key=lambda x: -x[1])
                    n = xf(T, N[k], 0.0); nl = sum(c * c for c in n) ** 0.5 or 1.0
                    verts.append((to_pmx(xf(T, P[k])), to_pmx([c / nl for c in n], 1.0), UV[k][:2], wl))
                tri = [tuple(base + I[k + j][0] for j in range(3)) for k in range(0, len(I), 3)]
                if a.flip:
                    tri = [(t[0], t[2], t[1]) for t in tri]
                faces += tri
                mname = g['materials'][pr['material']]['name']
                js = find_json(a.texroot, mname)
                diff = norm = None; blend = None
                if js:
                    jd = json.load(open(js, encoding='utf-8'))
                    tx = jd.get('Textures', {}); blend = jd.get('BlendMode')
                    d = tx.get('PM_Diffuse') or tx.get('DiffuseColor')
                    nn = tx.get('PM_Normals') or tx.get('NormalMap')
                    diff = d and obj_png(a.texroot, d['ObjectPath'])
                    norm = nn and obj_png(a.texroot, nn['ObjectPath'])
                ti = -1
                if diff:
                    fn = os.path.basename(diff)
                    if fn not in tex_index:
                        shutil.copyfile(diff, os.path.join(outdir, fn)); tex_index[fn] = len(textures); textures.append(fn)
                    ti = tex_index[fn]
                # girl008c_04_body00_inst -> body00, girl008b_face01_inst_2 -> face01_2
                short = re.sub(r'^girl\d+[a-z]?(_\d+)?(_a)?_', '', mname.replace('_inst', ''))
                materials.append({'name': short, 'tex': ti, 'count': len(tri),
                                  'memo': 'src=%s blend=%s' % (mname, blend)})
                if norm and os.path.basename(norm) not in ('baseTex_n.png',):
                    nfn = os.path.basename(norm)
                    if not os.path.exists(os.path.join(outdir, nfn)):
                        shutil.copyfile(norm, os.path.join(outdir, nfn))
                print('material %2d %-22s verts %5d tris %5d diffuse=%s normal=%s blend=%s' % (
                    len(materials) - 1, short, len(P), len(tri), diff and os.path.basename(diff),
                    norm and os.path.basename(norm), blend))
    for spec in a.static:
        add_static(spec, a, verts, faces, materials, bone_of, body_W, body_idx)
    write_pmx(a.out, a.name or os.path.splitext(os.path.basename(a.out))[0], verts, faces, textures, materials, bones)
    print('wrote %s: %d verts, %d tris, %d materials, %d bones, %d textures' % (
        a.out, len(verts), len(faces), len(materials), len(bones), len(textures)))

if __name__ == '__main__':
    main()
