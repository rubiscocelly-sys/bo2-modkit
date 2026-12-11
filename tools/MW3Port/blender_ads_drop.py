"""Blender: raise the iron-sight ADS pose of a gun relative to the camera (sight picture fix).

    GUN = 'mp7'; DROP = 0.14           # inches
    exec(open(r'...\blender_ads_drop.py', encoding='utf-8').read())

Bakes DROP * progress into tag_ads z of <gun>_ads_up / <gun>_ads_down (progress = distance along the tag_ads path,
0 at hip, 1 at full ADS).  Run ONCE per rebuilt scene (blender_build.py recreates the actions).  Then the exported
edited.json already contains it -> keep pack_anims GUNS[gun]['ads_drop'] = 0 (it is the same fix done at pack time).
Why (MP7, 2026-11-18): MW3's data put the rear sight's top edge exactly on the screen centre: only the front post
was visible.  +0.14 in puts the rear wings ~15 px above centre with the post inside the notch (700x525 render).
"""
import bpy


def run(gun, drop):
    for nm in ('ads_up', 'ads_down'):
        a = bpy.data.actions['%s_%s' % (gun, nm)]
        if a.get('mw3port_ads_drop'):
            print(a.name, 'already baked', a['mw3port_ads_drop'])
            continue
        path = 'pose.bones["tag_ads"].location'
        fc = {}
        for c in a.fcurves if hasattr(a, 'fcurves') else [f for l in a.layers for s in l.strips for b in s.channelbags for f in b.fcurves]:
            if c.data_path == path:
                fc[c.array_index] = c
        n = len(fc[2].keyframe_points)
        pts = [tuple(fc[i].keyframe_points[k].co[1] for i in range(3)) for k in range(n)]
        up = nm == 'ads_up'
        p_end, p_start = (pts[-1], pts[0]) if up else (pts[0], pts[-1])
        span = sum((x - y) ** 2 for x, y in zip(p_end, p_start)) ** 0.5 or 1.0
        for k in range(n):
            s = min(1.0, sum((x - y) ** 2 for x, y in zip(pts[k], p_start)) ** 0.5 / span)
            kp = fc[2].keyframe_points[k]
            kp.co[1] += drop * s
            kp.handle_left[1] += drop * s
            kp.handle_right[1] += drop * s
        a['mw3port_ads_drop'] = drop
        print(a.name, 'baked drop', drop, 'over', n, 'keys')


run(GUN, DROP)  # noqa: F821
