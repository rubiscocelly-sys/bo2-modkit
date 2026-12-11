"""Minimal reader for the Cast format (github.com/dtzxporter/cast) - models (skeletons) and animations.

Node: u32 id, u32 size, u64 hash, u32 propCount, u32 childCount, props..., children...
Prop: u16 type, u16 nameLen, u32 count, name, values
"""
import struct

NODE_IDS = {0x746F6F72: 'root', 0x6C646F6D: 'model', 0x6873656D: 'mesh', 0x68736C62: 'blendshape',
            0x6C656B73: 'skeleton', 0x656E6F62: 'bone', 0x6D696E61: 'animation', 0x76727563: 'curve',
            0x564F4D43: 'curvemodenoverride', 0x6669746E: 'notetrack', 0x6C74616D: 'material',
            0x656C6966: 'file', 0x74736E69: 'instance', 0x6174656D: 'metadata', 0x6E656373: 'scene',
            0x64726F63: 'ikhandle', 0x74736E63: 'constraint', 0x64686B67: 'hair', 0x63696d61: 'misc'}

PTYPES = {
    0x62: ('B', 1), 0x68: ('H', 1), 0x69: ('I', 1), 0x6C: ('Q', 1), 0x66: ('f', 1), 0x64: ('d', 1),
    0x7632: ('f', 2), 0x7633: ('f', 3), 0x7634: ('f', 4),
}


class Node:
    def __init__(self, kind, props, children):
        self.kind, self.props, self.children = kind, props, children

    def p(self, name, default=None):
        v = self.props.get(name)
        if v is None:
            return default
        return v

    def p1(self, name, default=None):
        v = self.props.get(name)
        if v is None:
            return default
        return v[0] if isinstance(v, list) else v

    def find(self, kind):
        out = []
        for c in self.children:
            if c.kind == kind:
                out.append(c)
            out.extend(c.find(kind))
        return out


def _read_node(b, o):
    nid, size, h, npr, nch = struct.unpack_from('<IIQII', b, o)
    end = o + size
    o += 24
    props = {}
    for _ in range(npr):
        ptype, nlen, count = struct.unpack_from('<HHI', b, o)
        o += 8
        name = b[o:o + nlen].decode('latin-1')
        o += nlen
        if ptype == 0x73:  # string
            e = b.index(b'\0', o)
            props[name] = b[o:e].decode('utf-8', 'replace')
            o = e + 1
            continue
        fmt, comp = PTYPES[ptype]
        n = count * comp
        sz = struct.calcsize('<' + fmt)
        vals = struct.unpack_from('<%d%s' % (n, fmt), b, o)
        o += n * sz
        if comp > 1:
            vals = [tuple(vals[i:i + comp]) for i in range(0, n, comp)]
        else:
            vals = list(vals)
        props[name] = vals
    children = []
    for _ in range(nch):
        c, o = _read_node(b, o)
        children.append(c)
    if o != end:
        o = end
    return Node(NODE_IDS.get(nid, hex(nid)), props, children), o


def read(path):
    b = open(path, 'rb').read()
    magic, ver, nroot, flags = struct.unpack_from('<IIII', b, 0)
    if magic != 0x74736163:
        raise ValueError('not a cast file')
    o = 16
    roots = []
    for _ in range(nroot):
        n, o = _read_node(b, o)
        roots.append(n)
    return roots


def skeleton(path):
    """-> list of dict(name, parent(index or -1), lp, lr(xyzw), wp, wr)"""
    roots = read(path)
    for r in roots:
        for sk in r.find('skeleton'):
            bones = []
            for bn in sk.children:
                if bn.kind != 'bone':
                    continue
                bones.append(dict(name=bn.p('n'), parent=bn.p1('p', -1),
                                  lp=bn.p1('lp'), lr=bn.p1('lr'), wp=bn.p1('wp'), wr=bn.p1('wr'),
                                  s=bn.p1('s')))
            for b in bones:
                if b['parent'] is not None and b['parent'] >= 0x7FFFFFFF:
                    b['parent'] = -1
            return bones
    return []


class CastAnim:
    def __init__(self):
        self.fps = 30.0
        self.looped = False
        self.curves = {}     # (bone, prop) -> (mode, frames list, values list)
        self.notes = []      # (name, frame)
        self.frames = 0


def animation(path):
    roots = read(path)
    a = CastAnim()
    for r in roots:
        for an in r.find('animation'):
            a.fps = an.p1('fr', 30.0)
            a.looped = bool(an.p1('lo', 0))
            for c in an.children:
                if c.kind == 'curve':
                    key = (c.p('nn'), c.p('kp'))
                    a.curves[key] = (c.p('m', 'absolute'), c.p('kb', []), c.p('kv', []))
                    if c.p('kb'):
                        a.frames = max(a.frames, max(c.p('kb')))
                elif c.kind == 'notetrack':
                    for f in c.p('kb', []):
                        a.notes.append((c.p('n'), f))
                        a.frames = max(a.frames, f)
            return a
    return a
