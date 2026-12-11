# Headless Blender preview for MW3 machine pistols (G18 / MP9 / Skorpion) White-Gold partitions.
# Reuses render_shotguns.render_gun. ASCII only.
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_shotguns as R

R.OUTDIR = os.path.join(R.CAMO, 'whitegold', 'preview', 'mpistols')
os.makedirs(R.OUTDIR, exist_ok=True)
MW3_MOD = R.MW3_MOD

GUNS = {
    'g18': dict(
        model=os.path.join(MW3_MOD, 'viewmodel_g18_iw5_lod0.xmodel_export'),
        drop_bones={'tag_rail'},  # hideTags tag_rail in game
        a_shells={0, 2},
        x_shells=set(),
        # Split welded grip in frame S02 -> B (gold)
        b_tri_fn=lambda c: (c[2] < -1.0 and c[0] < 0.0),
    ),
    'mp9': dict(
        model=os.path.join(MW3_MOD, 'viewmodel_mp9_iw5_lod0.xmodel_export'),
        drop_bones=set(),
        a_shells={0},
        x_shells=set(),
    ),
    'skorpion': dict(
        model=os.path.join(MW3_MOD, 'viewmodel_skorpion_iw5_lod0.xmodel_export'),
        drop_bones={'tag_rail'},  # hideTags tag_rail in game
        a_shells={1, 12, 14},
        x_shells=set(),
    ),
}

if __name__ == '__main__':
    targets = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else list(GUNS.keys())
    for name in targets:
        R.render_gun(name, GUNS[name])
