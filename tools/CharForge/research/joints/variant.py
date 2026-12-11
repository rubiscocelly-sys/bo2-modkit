"""Offline variant build (body only, all non-excluded materials in one glTF; no Linker, no LODs).
python -I variant.py <config.json> <out.gltf> [extra rules JSON list] [extra config JSON object]
Extra rules go BEFORE the config's bone_rules (first match wins). The config object overrides keys."""
import json, os, sys
CF = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, CF)
import charforge as C  # noqa
import pmx  # noqa

def main():
    cfgp, out = sys.argv[1], sys.argv[2]
    extra = json.loads(sys.argv[3]) if len(sys.argv) > 3 else []
    over = json.loads(sys.argv[4]) if len(sys.argv) > 4 else {}
    cfg = json.load(open(cfgp, encoding='utf-8'))
    cfg.update(over)
    model = pmx.load(os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(cfgp)), cfg['pmx'])))
    scale = cfg.get('scale', 3.2)
    skel = cfg.get('skeleton') or {}
    S = C.Skeleton(C.TPL_BODY)
    P = C.body_point_fn(model, scale)
    stock_shoulder = None
    if skel.get('shoulder_bone') and skel.get('shoulder'):
        stock_shoulder = {s: S.J('j_shoulder_' + s)[2] for _, s, _ in C.SIDES}
    if any(float(skel.get(k, 0)) for k in C.SKELETON_KEYS) or skel.get('shoulder_bone') or skel.get('arm_bone'):
        C.adjust_skeleton(S, P, hip=float(skel.get('hip', 0)), neck=float(skel.get('neck', 0)),
                          spine=float(skel.get('spine', 0)), legs=float(skel.get('legs', 0)),
                          shoulder_bone=float(skel.get('shoulder_bone', 0)),
                          arm_bone=C.arm_bone_factors(skel.get('arm_bone', 1.0)))
    excl = set(cfg.get('exclude') or [])
    mats = set(range(len(model.materials))) - excl
    kw = {}
    for k in ('weights_from', 'joint_fix'):
        if k in cfg:
            kw[k] = cfg[k]
    surfs, st = C.convert_mesh(model, S, scale, False, C.material_ascii_names(model), mats,
                               cfg.get('torso_depth', 1.0), cfg.get('arm_thick', 1.0), float(skel.get('shoulder', 0)),
                               cfg.get('long_hair', 'chest'), cfg.get('head_bones', []), cfg.get('wrap'),
                               list(extra) + list(cfg.get('bone_rules', [])), (), stock_shoulder=stock_shoulder, **kw)
    C.write_gltf(out, S, surfs, None)
    print('variant %s: %d verts, missing %s' % (out, st['verts'], st['missing_frames']))

if __name__ == '__main__':
    main()
