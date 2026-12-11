"""Pose built CharForge glTFs (lod0 body + attachments, or the stock SEAL template) with a stock BO2
player xanim frame using linear blend skinning (what the engine does) and write a static OBJ for Blender.

python -I pose.py <out.obj> <xanim name|path> <frame|max:joint> <gltf> [<gltf> ...]
  frame: integer, or "max:j_knee_le" = the frame where that joint bends most, "max:elbows" etc.
Writes <out.obj> (+ .json with posed joint positions and the chosen frame)."""
import json, math, os, struct, sys
CF = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, CF)
import charforge as C  # noqa
import physbake  # noqa
import xanim  # noqa

STOCK = os.path.join(CF, 'work', '_stock_xanim', 'player')


def load_anim(name):
    p = name if os.path.isfile(name) else os.path.join(STOCK, name)
    data = open(p, 'rb').read()
    if data[6] & 2:
        return physbake.split(data)[0]
    return xanim.parse(data)


class Posed:
    def __init__(self, path):
        g, bufs = C.gltf_load(path)
        self.g, self.bufs = g, bufs
        self.nodes = g['nodes']
        self.parent = {c: i for i, n in enumerate(self.nodes) for c in n.get('children', [])}
        skin = g['skins'][0]
        self.joints = skin['joints']
        ibm = C.gltf_accessor(g, bufs, skin['inverseBindMatrices'])
        self.ibm = [((m[0], m[4], m[8], m[12]), (m[1], m[5], m[9], m[13]), (m[2], m[6], m[10], m[14])) for m in ibm]
        self.prims = []
        for mesh in g['meshes']:
            for p in mesh['primitives']:
                A = p['attributes']
                mat = g['materials'][p['material']]['name'] if 'material' in p else 'mat'
                self.prims.append((mat, C.gltf_accessor(g, bufs, A['POSITION']),
                                   C.gltf_accessor(g, bufs, A['TEXCOORD_0']),
                                   C.gltf_accessor(g, bufs, A['JOINTS_0']), C.gltf_accessor(g, bufs, A['WEIGHTS_0']),
                                   [i[0] for i in C.gltf_accessor(g, bufs, p['indices'])]))

    def world(self, anim=None, f=0):
        W = {}
        def rec(i):
            if i in W:
                return W[i]
            n = self.nodes[i]
            nm = n.get('name')
            q = n.get('rotation', [0, 0, 0, 1])
            t = tuple(n.get('translation', [0, 0, 0]))
            if anim is not None and anim.quats.get(nm) is not None:
                q = anim.quats[nm][f]
            if anim is not None and anim.trans.get(nm) is not None:
                t = C.add(t, anim.trans[nm][f])
            R = C.quat_mat(q)
            if i in self.parent:
                PR, Pt = rec(self.parent[i])
                R, t = C.mmul(PR, R), C.add(C.mvec(PR, t), Pt)
            W[i] = (R, t)
            return W[i]
        for i in range(len(self.nodes)):
            rec(i)
        return W

    def joint_pos(self, W):
        return {self.nodes[i].get('name'): W[i][1] for i in range(len(self.nodes))}

    def skin_mats(self, W):
        out = []
        for k, j in enumerate(self.joints):
            R, t = W[j]
            B = self.ibm[k]
            M = [[sum(R[r][c] * B[c][cc] for c in range(3)) + (t[r] if cc == 3 else 0.0) for cc in range(4)]
                 for r in range(3)]
            out.append(M)
        return out


def bend(J, a, b, c):
    d1, d2 = C.norm(C.sub(J[b], J[a])), C.norm(C.sub(J[c], J[b]))
    return math.degrees(math.acos(max(-1.0, min(1.0, C.dot(d1, d2)))))


BENDS = {'j_knee_le': ('j_hip_le', 'j_knee_le', 'j_ankle_le'), 'j_knee_ri': ('j_hip_ri', 'j_knee_ri', 'j_ankle_ri'),
         'j_elbow_le': ('j_shoulder_le', 'j_elbow_le', 'j_wrist_le'),
         'j_elbow_ri': ('j_shoulder_ri', 'j_elbow_ri', 'j_wrist_ri')}


def main():
    out, aname, fsel = sys.argv[1:4]
    models = [Posed(p) for p in sys.argv[4:]]
    anim = load_anim(aname)
    if fsel.startswith('max:'):
        js = fsel[4:].split(',')
        best = (-1, 0)
        for f in range(anim.frames + 1):
            J = models[0].joint_pos(models[0].world(anim, f))
            s = sum(bend(J, *BENDS[j]) for j in js)
            best = max(best, (s, f))
        frame = best[1]
    else:
        frame = int(fsel)
    lines, vbase, tbase = ['mtllib none'], 1, 1
    for mi, m in enumerate(models):
        W = m.world(anim, frame)
        S = m.skin_mats(W)
        for pi, (mat, P, UV, JJ, WW, idx) in enumerate(m.prims):
            lines.append('o m%d_%d_%s' % (mi, pi, mat.replace('/', '_')))
            lines.append('usemtl %s' % mat.replace('/', '_'))
            for v, jj, ww in zip(P, JJ, WW):
                x = y = z = 0.0
                for j, w in zip(jj, ww):
                    if w <= 0:
                        continue
                    M = S[j]
                    x += w * (M[0][0] * v[0] + M[0][1] * v[1] + M[0][2] * v[2] + M[0][3])
                    y += w * (M[1][0] * v[0] + M[1][1] * v[1] + M[1][2] * v[2] + M[1][3])
                    z += w * (M[2][0] * v[0] + M[2][1] * v[1] + M[2][2] * v[2] + M[2][3])
                lines.append('v %.5f %.5f %.5f' % (x, y, z))
            for u in UV:
                lines.append('vt %.5f %.5f' % (u[0], 1.0 - u[1]))
            for k in range(0, len(idx), 3):
                a, b, c = idx[k] + vbase, idx[k + 1] + vbase, idx[k + 2] + vbase
                ta, tb, tc = idx[k] + tbase, idx[k + 1] + tbase, idx[k + 2] + tbase
                lines.append('f %d/%d %d/%d %d/%d' % (a, ta, b, tb, c, tc))
            vbase += len(P)
            tbase += len(UV)
    open(out, 'w').write('\n'.join(lines) + '\n')
    J = models[0].joint_pos(models[0].world(anim, frame))
    info = {'anim': aname, 'frame': frame, 'joints': J,
            'bends': {k: bend(J, *v) for k, v in BENDS.items() if all(x in J for x in v)}}
    json.dump(info, open(out[:-4] + '.json', 'w'), indent=1)
    print('posed %s frame %d -> %s; bends %s' % (aname, frame, out,
          ', '.join('%s %.0f' % kv for kv in info['bends'].items())))


if __name__ == '__main__':
    main()
