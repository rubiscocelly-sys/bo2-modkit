# Headless Blender preview for MW3 pistols (.44 / Deagle / Five-seven / MP412 / P99 / USP45) White-Gold partitions.
# Reuses render_shotguns.render_gun. ASCII only.
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_shotguns as R

R.OUTDIR = os.path.join(R.CAMO, 'whitegold', 'preview', 'pistols')
os.makedirs(R.OUTDIR, exist_ok=True)
MW3_MOD = R.MW3_MOD
KNIFE = {'tag_knife', 'tag_knife_fx'}
# revolver speed loader + loose rounds float beside the gun at rest (reload props): hidden in the preview only
LOADER = {'j_speed_loader', 'j_cylinder_ammo', 'j_ammo1', 'j_ammo2', 'j_ammo3', 'j_ammo4', 'j_ammo5', 'j_ammo6'}

GUNS = {
    '44magnum': dict(
        model=os.path.join(MW3_MOD, 'viewmodel_44_magnum_iw5_lod0.xmodel_export'),
        drop_bones=KNIFE | LOADER,
        a_shells={1, 3},  # frame + barrel shroud; cylinder / grip -> B
        x_shells=set(),
    ),
    'deserteagle': dict(
        model=os.path.join(MW3_MOD, 'viewmodel_desert_eagle_iw5_lod0.xmodel_export'),
        drop_bones=KNIFE,
        a_shells={0, 2},  # frame + slide
        x_shells=set(),
        b_tri_fn=lambda c: (c[2] < -0.9 and c[0] < 0.3),  # grip welded in frame S00
    ),
    'fnfiveseven': dict(
        model=os.path.join(MW3_MOD, 'viewmodel_fn_five_seven_iw5_lod0.xmodel_export'),
        drop_bones=KNIFE,
        a_shells={1, 2, 14, 48, 49},  # + front slide pieces (j_bolt) above the rail
        x_shells=set(),
        b_tri_fn=lambda c: (c[2] < -1.0 and c[0] < 0.0),  # grip welded in frame S01
    ),
    'mp412': dict(
        model=os.path.join(MW3_MOD, 'viewmodel_mp412_lod0.xmodel_export'),
        drop_bones=KNIFE | LOADER,
        a_shells={2, 3, 7},  # frame + top strap / barrel (break-top j_reload); cylinder / grip -> B
        x_shells=set(),
        b_tri_fn=lambda c: (c[2] < -1.0 and c[0] < 1.0),
    ),
    'p99': dict(
        model=os.path.join(MW3_MOD, 'viewmodel_walther_p99_iw5_lod0.xmodel_export'),
        drop_bones=KNIFE,
        a_shells={1, 2},
        x_shells=set(),
        b_tri_fn=lambda c: (c[2] < -1.0 and c[0] < 0.0),  # grip welded in frame S01
    ),
    'usp45': dict(
        model=os.path.join(MW3_MOD, 'viewmodel_usp45_iw5_lod0.xmodel_export'),
        drop_bones=KNIFE,
        a_shells={0},  # slide + frame welded in one shell
        x_shells=set(),
        b_tri_fn=lambda c: (c[2] < -1.0 and c[0] < 0.0),
    ),
}

if __name__ == '__main__':
    targets = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else list(GUNS.keys())
    for name in targets:
        R.render_gun(name, GUNS[name])
