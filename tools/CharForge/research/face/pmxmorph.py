"""pmx.load + morph section (vertex morph offsets, group morphs names)."""
import os, sys, inspect, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
import paths
sys.path.insert(0, os.path.join(paths.TOOLS, 'CharForge'))
import pmx
src = inspect.getsource(pmx.load)
extra = '''
    nm = r.i32()
    m.morphs = []
    for _ in range(nm):
        name, name_en = txt(), txt()
        panel, typ = r.u8(), r.u8()
        cnt = r.i32()
        offs = []
        for _ in range(cnt):
            if typ == 1:
                offs.append((r.idx(vi, True), r.f(3)))
            elif typ == 0 or typ == 9:
                r.idx(mo); r.f(1)
            elif typ == 2:
                r.idx(bi); r.f(3); r.f(4)
            elif typ in (3, 4, 5, 6, 7):
                r.idx(vi, True); r.f(4)
            elif typ == 8:
                r.idx(mi); r.u8(); r.f(4); r.f(4); r.f(3); r.f(1); r.f(3); r.f(4); r.f(4); r.f(4); r.f(4)
            elif typ == 10:
                r.idx(rb); r.u8(); r.f(3); r.f(3)
        m.morphs.append({'name': name, 'name_en': name_en, 'panel': panel, 'type': typ, 'offsets': offs})
    return m
'''
src = src.replace('    return m\n', extra, 1)
ns = dict(pmx.__dict__)
exec(src, ns)
load = ns['load']
