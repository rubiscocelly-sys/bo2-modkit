"""BO2 first-person rig: stock viewhands skeleton + weapon model + magazine attachment, and FK.

Local transforms come from OAT glTF dumps (the root node carries a Y-up conversion which is dropped:
COD bone space = X forward, Y left, Z up, inches). The gun model's root j_gun hangs under the
viewhands' tag_weapon; the magazine model's root tag_clip hangs under j_gun with the weapon's
attachViewModelOffset (applied before the animated local transform).
"""
import json
import os
import struct

from qmath import T

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
VIEWHANDS_GLTF = os.path.join(TOOLS, 'CharForge', 'templates', 'c_usa_mp_seal6_longsleeve_viewhands_lod0.gltf')


def _load_gltf(path):
    b = open(path, 'rb').read()
    if b[:4] == b'glTF':
        n, = struct.unpack_from('<I', b, 12)
        return json.loads(b[20:20 + n])
    return json.loads(b)


def gltf_bones(path):
    """-> ordered list of (name, parent_name or None, T local); the skeleton root's own rotation is dropped."""
    j = _load_gltf(path)
    nodes = j['nodes']
    joints = set()
    for s in j.get('skins', []):
        joints.update(s['joints'])
    parent = {}
    for i, n in enumerate(nodes):
        for c in n.get('children', []):
            parent[c] = i
    out = []
    for i in sorted(joints):
        n = nodes[i]
        p = parent.get(i)
        pname = nodes[p]['name'] if p is not None and p in joints else None
        if pname is None:
            loc = T()  # root: drop glTF axis conversion
        else:
            loc = T(n.get('rotation', (0, 0, 0, 1)), n.get('translation', (0, 0, 0)))
        out.append((n['name'], pname, loc))
    return out


class Rig:
    def __init__(self, gun_glb, mag_glb=None, mag_offset=(0.0, 0.0, 0.0)):
        self.parent = {}
        self.rest = {}
        self.order = []
        # bones of the weapon / attachment models: their anim translation is an OFFSET from the
        # rest position (stock: j_bolt / j_handle / tag_clip are ~0 at rest; tested in game:
        # writing the absolute rest made the charging handle float 3 in above the gun).
        # Viewhands bones (incl. tag_weapon) take absolute local translations.
        self.relative = set()
        for name, p, loc in gltf_bones(VIEWHANDS_GLTF):
            self._add(name, p, loc)
        for name, p, loc in gltf_bones(gun_glb):
            self._add(name, p or 'tag_weapon', loc)
            if p:
                self.relative.add(name)
        self.mag_base = T(p=mag_offset)
        if mag_glb:
            for name, p, loc in gltf_bones(mag_glb):
                self._add(name, p or 'j_gun', loc)
                if p:
                    self.relative.add(name)

    def _add(self, name, parent, loc):
        if name in self.rest:
            return
        self.parent[name] = parent
        self.rest[name] = loc
        self.order.append(name)

    def local(self, anim, name, frame):
        """local transform of a bone at a frame: anim track if present, else rest."""
        r = self.rest[name]
        q = p = None
        if anim is not None:
            qs = anim.quats.get(name)
            ts = anim.trans.get(name)
            if qs:
                q = qs[min(frame, len(qs) - 1)]
            if ts:
                p = ts[min(frame, len(ts) - 1)]
        if name in self.relative:
            p = r.p if p is None else tuple(a + b for a, b in zip(r.p, p))
        loc = T(q if q is not None else r.q, p if p is not None else r.p)
        if name == 'tag_clip':
            loc = self.mag_base * T(q if q is not None else (0, 0, 0, 1), p if p is not None else (0, 0, 0))
        return loc

    def pose(self, anim=None, frame=0, locals_override=None):
        """world (tag_view space) transforms of every bone."""
        world = {}
        for name in self.order:
            if locals_override and name in locals_override:
                loc = locals_override[name]
                if name == 'tag_clip':
                    loc = self.mag_base * loc
            else:
                loc = self.local(anim, name, frame)
            p = self.parent[name]
            world[name] = (world[p] * loc) if p else loc
        return world
