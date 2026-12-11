"""Face placement from the body skeleton's `socket_face01` (UE socket on Bip001-Head). Run with `python -I`.

usage: python -I face_socket.py <body.glb> <body Skeleton json from `SnowExtract json`> [--check "12 numbers"]
prints the 12-number row-major 3x4 matrix (glTF space, metres) for gltf2pmx.py --matrix.

UE -> glTF (CUE4Parse): position (X, Y, Z) cm -> (X, Z, Y) / 100, i.e. C = [[1,0,0],[0,0,1],[0,1,0]];
a local rotation R_ue (column vectors) becomes C R_ue C. Verified on girl008b_03: matches the face position
registered against the sdy PMX (0.19 mm fit) to within ~1 mm / 0.5 deg.
"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gltf2pmx import Glb, mmul

def ue_rot(pitch, yaw, roll):
    p, y, r = (math.radians(v) for v in (pitch, yaw, roll))
    SP, CP, SY, CY, SR, CR = math.sin(p), math.cos(p), math.sin(y), math.cos(y), math.sin(r), math.cos(r)
    rows = [[CP * CY, CP * SY, SP],                                   # X axis
            [SR * SP * CY - CR * SY, SR * SP * SY + CR * CY, -SR * CP],  # Y axis
            [-(CR * SP * CY + SR * SY), CY * SR - CR * SP * SY, CR * CP]]  # Z axis
    return [[rows[c][r_] for c in range(3)] for r_ in range(3)]       # columns = axes

def socket(skel_json, name='socket_face01'):
    for o in json.load(open(skel_json, encoding='utf-8')):
        if o.get('Type') == 'SkeletalMeshSocket':
            p = o.get('Properties', {})
            if p.get('SocketName') == name:
                return p
    raise SystemExit('socket %s not found in %s' % (name, skel_json))

def main():
    body, skel = sys.argv[1], sys.argv[2]
    s = socket(skel)
    loc = s.get('RelativeLocation') or {}; rot = s.get('RelativeRotation') or {}
    L = [loc.get('X', 0) / 100.0, loc.get('Z', 0) / 100.0, loc.get('Y', 0) / 100.0]
    Rue = ue_rot(rot.get('Pitch', 0), rot.get('Yaw', 0), rot.get('Roll', 0))
    C = [[1, 0, 0], [0, 0, 1], [0, 1, 0]]
    m3 = lambda A, B: [[sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    R = m3(m3(C, Rue), C)
    S = [R[0] + [L[0]], R[1] + [L[1]], R[2] + [L[2]], [0, 0, 0, 1]]
    G = Glb(body); W, _ = G.worlds()
    hi = [i for i, nd in enumerate(G.g['nodes']) if nd.get('name') == s.get('BoneName', 'Bip001-Head')][0]
    M = mmul(W[hi], S)
    flat = [M[i][j] for i in range(3) for j in range(4)]
    print('socket', s.get('BoneName'), loc, rot)
    print('MATRIX', ','.join('%.5f' % v for v in flat))
    if '--check' in sys.argv:
        ref = [float(x) for x in sys.argv[sys.argv.index('--check') + 1].split(',')]
        dt = max(abs(flat[k] - ref[k]) for k in (3, 7, 11)) * 1000
        dr = max(abs(flat[k] - ref[k]) for k in range(12) if k not in (3, 7, 11))
        print('vs reference: translation max diff %.2f mm, rotation max element diff %.4f (~%.2f deg)' % (
            dt, dr, math.degrees(dr)))

if __name__ == '__main__':
    main()
