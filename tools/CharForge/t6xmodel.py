"""Locate T6 XModel headers and their bone data inside a raw zone stream (from t6ff.unpack).

XModel (32-bit, 248 bytes): name, numBones, numRootBones, numsurfs, lodRampType, boneNames, parentList,
quats, trans, partClassification, baseMat, surfs, materialHandles, lodInfo[4] (28 bytes each),
collSurfs, numCollSurfs, contents, boneInfo, radius, mins[3], maxs[3], numLods, collLod, himipInvSqRadii,
memUsage, flags, bad, physPreset, numCollmaps, collmaps, physConstraints, lightingOriginOffset[3],
lightingOriginRange.  XBoneInfo: bounds[2][3], offset[3], radiusSquared, collmap (+pad) = 44 bytes.
"""
import struct

XMODEL_SIZE = 248
BONEINFO_SIZE = 44
HITLOCS = ['none', 'helmet', 'head', 'neck', 'torso_upper', 'torso_middle', 'torso_lower', 'right_arm_upper',
           'left_arm_upper', 'right_arm_lower', 'left_arm_lower', 'right_hand', 'left_hand', 'right_leg_upper',
           'left_leg_upper', 'right_leg_lower', 'left_leg_lower', 'right_foot', 'left_foot', 'gun', 'shield']


def find_xmodel(zone, name):
    """Return (offset_of_struct, fields) for the XModel whose inline name follows the struct."""
    key = name.encode() + b'\0'
    start = 0
    while True:
        i = zone.find(key, start)
        if i < 0:
            raise KeyError(name)
        h = i - XMODEL_SIZE
        if h >= 0 and zone[h:h + 4] == b'\xff\xff\xff\xff':
            return h, parse_header(zone, h)
        start = i + 1


def parse_header(z, h):
    f = {}
    f['numBones'], f['numRootBones'], f['numsurfs'], f['lodRampType'] = struct.unpack_from('<4B', z, h + 4)
    ptrs = struct.unpack_from('<8I', z, h + 8)
    for k, n in enumerate(['boneNames', 'parentList', 'quats', 'trans', 'partClassification', 'baseMat',
                           'surfs', 'materialHandles']):
        f[n] = ptrs[k]
    o = h + 40 + 4 * 28
    f['collSurfs'], f['numCollSurfs'], f['contents'], f['boneInfo'] = struct.unpack_from('<IiiI', z, o)
    f['radius'] = struct.unpack_from('<f', z, o + 16)[0]
    f['mins'] = struct.unpack_from('<3f', z, o + 20)
    f['maxs'] = struct.unpack_from('<3f', z, o + 32)
    f['numLods'], f['collLod'] = struct.unpack_from('<Hh', z, o + 44)
    f['himip'], f['memUsage'], f['flags'] = struct.unpack_from('<III', z, o + 48)
    f['physPreset'] = struct.unpack_from('<I', z, o + 64)[0]
    f['numCollmaps'] = z[o + 68]
    f['collmaps'], f['physConstraints'] = struct.unpack_from('<II', z, o + 72)
    return f


def boneinfo_ok(z, p, n):
    """Heuristic check that n XBoneInfo records start at p."""
    for k in range(n):
        b = struct.unpack_from('<10f', z, p + k * BONEINFO_SIZE)
        mn, mx, off, r2 = b[0:3], b[3:6], b[6:9], b[9]
        if any(abs(v) > 1e5 or v != v for v in b):
            return False
        if any(mn[i] > mx[i] + 1e-4 for i in range(3)):
            return False
        c = [(mn[i] + mx[i]) * 0.5 for i in range(3)]
        hs = sum((mx[i] - c[i]) ** 2 for i in range(3))
        if any(abs(c[i] - off[i]) > 1e-3 + 1e-4 * abs(off[i]) for i in range(3)):
            return False
        if abs(hs - r2) > 1e-2 + 1e-3 * abs(r2):
            return False
    return True


def find_boneinfo(zone, start, n, end=None):
    """Scan forward from start for an n-record XBoneInfo array (4-byte aligned)."""
    end = end or len(zone) - n * BONEINFO_SIZE
    p = start + ((-start) % 4)
    while p < end:
        if boneinfo_ok(zone, p, min(n, 8)) and boneinfo_ok(zone, p, n):
            return p
        p += 4
    return None


def read_boneinfo(z, p, n):
    out = []
    for k in range(n):
        b = struct.unpack_from('<10f', z, p + k * BONEINFO_SIZE)
        out.append({'min': b[0:3], 'max': b[3:6], 'offset': b[6:9], 'r2': b[9],
                    'collmap': struct.unpack_from('<b', z, p + k * BONEINFO_SIZE + 40)[0]})
    return out


def read_names_and_classification(z, h, f, script_strings):
    """boneNames (ushort per bone) follow the inline name; partClassification is found after them."""
    p = z.index(b'\0', h + XMODEL_SIZE) + 1
    ids = struct.unpack_from('<%dH' % f['numBones'], z, p)
    names = [script_strings[i] if i < len(script_strings) else '#%d' % i for i in ids]
    return names, p + 2 * f['numBones']


def script_strings(z):
    """XAssetList string list (inline after the 40-byte XFile header + 24-byte XAssetList)."""
    count = struct.unpack_from('<I', z, 40)[0]
    p = 40 + 24
    # pointer table: count * 4 bytes of -1, then the strings themselves
    p += 4 * count
    out = []
    for _ in range(count):
        e = z.index(b'\0', p)
        out.append(z[p:e].decode('latin-1'))
        p = e + 1
    return out
