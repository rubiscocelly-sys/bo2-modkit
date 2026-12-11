"""Dual-magazine reload anims for BaiShaZouMing_mp (stock SWAT-556 mechanism).

python -I make_dual.py [--check]

The M16 pack (AnimForge packs/m16_hk416.json) drives ONE BO2 mag (tag_clip) that switches from the old MW mag
(j_mag1) to the new one (j_mag2) mid-reload. Here the 4 reloads are retargeted again with retarget opt
`dual_mag`: tag_clip = old mag, tag_clip_full = new mag (a bone of the gun view model, rest DUAL_REST behind the
camera, build.py adds it + a magazine mesh); once the new mag is seated the roles swap so the anim ends in the
idle state. Output: work/xanim_dual/viewmodel_BaiShaZouMing_reload[_empty][_fast].
--check: also retarget without dual_mag and require byte equality with the pack's xanims (refactor regression).
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
AF = os.path.join(os.path.dirname(HERE), 'AnimForge')
sys.path.insert(0, AF)
import animforge as A  # noqa: E402
import retarget  # noqa: E402
import xanim  # noqa: E402

MAG_OFS = (3.389, 0.0, -0.383)                         # hk416 attachViewModelOffset7 (= rig mag_base)
DUAL_REST = (MAG_OFS[0] - 24.3, 0.0, MAG_OFS[2])       # tag_clip_full rest in j_gun space (SWAT-556: -20.9, 0, -0.8)
DUAL = {'bone': 'tag_clip_full', 'rest': DUAL_REST}
RELOADS = ('reload', 'reload_empty', 'reload_fast', 'reload_empty_fast')
OUT = os.path.join(HERE, 'work', 'xanim_dual')


def build(dual, names=RELOADS):
    spec = json.load(open(os.path.join(AF, 'packs', 'm16_hk416.json'), encoding='utf-8'))
    xs = [x for x in spec['anims'] if x['name'] in names]
    mw, _ = retarget.load_mw(os.path.join(AF, spec['mw_dump']), list(dict.fromkeys([spec['mw_idle']] + [x['action'] for x in xs])))
    idle = mw[spec['mw_idle']][0]
    out = {}
    for x in xs:
        tname = x.get('template') or x['replaces'][0]
        tmpl = A.stock_anim(tname)
        rt = A.build_retargeter(x.get('gun', spec['gun']), idle, tmpl, spec.get('source'))
        if 'end_blend' in x:
            rt.opts['end_blend'] = x['end_blend']
        rt.opts.update(x.get('opts') or {})
        if dual:
            rt.opts['dual_mag'] = DUAL
        frames = mw[x['action']]
        n = x.get('frames') or len(frames)
        frames = retarget.resample(frames, n)
        a = rt.run(frames, name=spec['prefix'] + x['name'], looped=bool(x.get('looped')),
                   blend_start=x.get('blend_start', True), blend_end=x.get('blend_end', True))
        a.notes, ev = A.make_notes(x.get('notes', 'none'), rt, a, tmpl, spec['gun'])
        out[x['name']] = (a, ev, rt.report)
    return out


def main():
    if '--check' in sys.argv:
        import tempfile
        res = build(False)
        for n, (a, ev, rep) in res.items():
            p = os.path.join(tempfile.gettempdir(), 'bszm_chk_' + n)
            xanim.write(a, p)
            ref = os.path.join(AF, 'work', 'packs', 'm16_hk416', 'raw', 'xanim', 'viewmodel_m16x_hk416_' + n)
            same = open(p, 'rb').read() == open(ref, 'rb').read()
            print('regression %-18s %s' % (n, 'IDENTICAL' if same else 'DIFFERENT'))
            if not same:
                raise SystemExit('retarget refactor changed the single-mag output')
    os.makedirs(OUT, exist_ok=True)
    for n, (a, ev, rep) in build(True).items():
        p = os.path.join(OUT, 'viewmodel_BaiShaZouMing_' + n)
        xanim.write(a, p)
        b = xanim.read(p)
        print('%-18s frames %d events %s dual frames %s mag_switch(single) %s' % (
            n, b.frames + 1, ev, rep.get('dual_frames'), rep.get('mag_switch')))


if __name__ == '__main__':
    main()
