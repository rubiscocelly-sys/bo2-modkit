"""DRAFT config for MW3 MK14 -> BO2 (weapon mw3_mk14_mp, statstable key 69, mod mp_mk14_mw3).

NOT executed by the toolchain: this file only defines the dictionaries to paste into
_modtools\\MW3Port (build_mod.py / make_scene.py / pack_anims.py / bo2_only.py /
attach_anims.py).  Nothing here writes to the project directory.

Facts taken from the MW3 assets (measured with _recon.py / _parts.py / _tracks2.py / _mag.py /
_rail.py, 2026-11-21; numbers in _recon_mk14.txt):
  view model   model_export\\viewmodel_m14_iw5_lod0.xmodel_export   21 bones, 2022 verts,
               3350 tris, 3 materials (2952 m14ebr / 328 m14ebr_bipod / 70 m14ebr_rail)
               (the weapon file's gunModel is viewmodel_m14_iw5; viewmodel_m14ebr_iw5 is the
               CLASSIC-camo variant that gunModel2 references - same rig, same animations)
  world models model_export\\weapon_m14_iw5_lod0..2   758 / 432 / 198 verts
  clip model   NONE and NO SPLIT (see below): iw5_mk14_mp has an empty worldClipModel, and the view
               model's magazine is one 40-vert island on tag_clip (0 verts shared with j_gun)
  bones        j_gun, j_reload (41 verts, RIGHT side x 6.38..10.33 y -1.88..-0.62: the M14 op-rod
               handle; rotates in fire / fire_ads / fire_last / pullout_first / reload_empty),
               j_bullet (26 verts, child of tag_clip, animated in reload_empty), tag_acog_2,
               tag_bipods (205 verts, deployed bipod), tag_brass, tag_clip, tag_eotech, tag_flash,
               tag_foregrip, tag_hamr_hybrid, tag_heartbeat, tag_m14_scope, tag_m203, tag_m320,
               tag_magnifier, tag_rail (52 verts), tag_red_dot, tag_shotgun, tag_silencer,
               tag_thermal_scope
               ** NO tag_sight_on / tag_sight_off ** (the iron sights are part of j_gun, like the
               AK-47 port -> optic hideTags has nothing to hide)
  tag_flash    ( 39.8635,  0.0000, 2.4688)   fx muzzle
  tag_silencer ( 35.5469,  0.0000, 2.4688)   suppressor mount (4.32 in behind tag_flash - the M14
               EBR barrel steps down well before the muzzle, so MW3 puts the suppressor far back)
  tag_clip     (  8.0000,  0.0000, 0.3402)   view mag offset
  world tag_clip ( -5.1336, -0.0001, -0.9680) tag_weapon space
  tag_brass    (  8.8163,  0.0000, 2.1299)
  tag_red_dot  (  9.5632,  0.0000, 3.9653)   rail; top rail surface measured 4.1783
  tag_m14_scope ( 7.7674,  0.0000, 5.3850)   M14 scope mount (unused by the port)
  MAGAZINE     *** NOT SPLIT (deliberate deviation) ***: tag_clip is the PARENT of the animated
               j_bullet bone.  build_mod.split_model() drops tag_clip from the view rig when it
               splits the mag, which would orphan j_bullet, so the mag stays inside the gun exactly
               like MW3 has it (tag_clip is animated in reload / reload_empty).  Therefore:
               mag=None (no attachViewModel7), world_mag=None, and the weapon text carries EMPTY
               attachViewModel7 / attachWorldModel7 / worldClipModel + 0 offsets.  Precedent: the
               CM901 port also kept its magazines in the gun.
  Actions      idle (1 frame, static) fire (23) fire_ads (7) fire_last (7) pullout_first (45)
               pullout (34) pullout_fast (28) putaway (25) reload (80) reload_empty (105)
               sprint_in sprint_loop sprint_out ads_up ads_down   (all 30 fps)
  Missing      putaway_fast (quickDropAnim IS putaway -> aliased), crawl x6 / dtp x3 (BO2-only),
               grip_*, select_fire (MW3 has no `sf`), per-optic ADS (1-bone tag_ads variants;
               attach_anims regenerates), hybrid flip-scope (not ported, BO2 has no hybrid)
  Skin         slot0 mc/mtl_weapon_m14ebr_iw5            2952 tris -> weapon_m14_ebr_iw5_col/nml/spc
               slot1 mc/mtl_weapon_m14ebr_iw5_bipod       328 tris -> same atlas
               slot2 mc/mtl_weapon_m14ebr_rail_iw5         70 tris -> same atlas
               build_mod maps every slot to ONE new material (bipod / rail lose their own shader)
  INSURANCE    RIGHT.  The selector is modelled only on the RIGHT flank: an 18-vert / 32-tri flat
               paddle at x 2.05..2.44, y -1.52..-1.14, z 1.33..2.44 (leaning forward, above/behind
               the trigger) plus a 10-vert / 14-tri plate at x 1.13..2.55, y -1.07..-0.77,
               z 1.90..2.36 (mk14_isl_r_R.png / mk14_isl_r2_R.png).  The LEFT flank at the same
               x/z has no counterpart: the left islands there are the symmetric receiver rails
               (x -11.06..0.73 on both sides) and one low part at x 0.58..5.35, z 0.02..0.61.
               Real M14: the selector knob sits on the RIGHT side of the receiver, behind the
               bolt track (TM 9-1005-223-12); most service M14s were later fitted with a selector
               lock, and the MK14 EBR is semi-auto only.  -> RIGHT, so the BO2 select-fire
               reference is an94: sf_ref below (select_fire_in/out from viewmodel_an94_*).
  SF           MW3 attachments: acog eotech reflex thermal shotgun m320 hybrid heartbeat rof
               silencer xmags - there is NO `sf` (semi-auto).  BO2 sf on a single-shot gun would
               have to switch to FULL AUTO (stock sa58 / saritch direction) - a 75-damage 20-round
               semi auto with full auto is not wanted, so sf is left OUT of the statstable list.
               The select_fire anims are still generated (an94 reference) because the au files
               reference them; if sf is ever enabled, build_mod needs a per-gun sf fire-type
               override (REPORT.md section 7).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import paths

GAME = paths.GAME
MW3_ROOT = os.path.join(GAME, '素材', 'iw5')
REF = os.path.join(paths.MW3_REF, 'acr_model_swap')
ANIMFORGE = os.path.join(paths.TOOLS, 'AnimForge')

# =====================================================================================
# build_mod.GUNS['mk14']  (schema = GUNS['acr']; tool key 'mk14', asset gun='mw3_mk14')
# =====================================================================================
GUNS = {}

GUNS['mk14'] = dict(
    mod='mp_mk14_mw3',
    weapon='mw3_mk14_mp',

    # --- first person model ---------------------------------------------------------
    model=os.path.join(MW3_ROOT, r'model_export\viewmodel_m14_iw5_lod0.xmodel_export'),
    view='t6_wpn_ar_mk14_mw3_view',
    mag=None,                 # magazine stays in the gun (j_bullet child of tag_clip), see above
    view_tpl='t6_wpn_ar_hk416_view',
    mag_tpl=None,

    # --- material / textures --------------------------------------------------------
    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_ar_hk416.json'),
    material='mc/mtl_t6_wpn_ar_mk14_mw3',
    images={'colorMap': ('weapon_m14_ebr_iw5_col', 'weapon_m14_mw3_col'),
            'normalMap': ('weapon_m14_ebr_iw5_nml', 'weapon_m14_mw3_nml'),
            'specularMap': ('~weapon_m14_ebr_iw5_spc-rgb&w~b1154264', 'weapon_m14_mw3_spc')},

    # nothing to drop / hide: no sight tags at all, the iron sights are part of j_gun
    drop_bones=[],
    rename={},

    # --- animations -----------------------------------------------------------------
    anim_prefix='viewmodel_mw3_mk14_',
    anims={
        'idleAnim': 'idle', 'emptyIdleAnim': 'idle',
        'fireAnim': 'fire', 'lastShotAnim': 'fire_last',     # MW3 has a real last-shot anim
        'adsFireAnim': 'ads_fire', 'adsLastShotAnim': 'fire_last',
        'reloadAnim': 'reload', 'reloadEmptyAnim': 'reload_empty',
        'raiseAnim': 'pullout', 'emptyRaiseAnim': 'pullout',
        'dropAnim': 'putaway', 'emptyDropAnim': 'putaway',
        'firstRaiseAnim': 'first_time_pullout',   # MW3 firstRaiseAnim = pullout_first
        'flourishAnim': 'first_time_pullout',
        'quickRaiseAnim': 'pullout_quick',        # MW3 quickRaiseAnim = pullout_fast
        'quickDropAnim': 'putaway_quick',         # MW3 quickDropAnim IS putaway (aliased)
        'sprintInAnim': 'sprint_in', 'sprintLoopAnim': 'sprint_loop',
        'sprintOutAnim': 'sprint_out',
        'adsUpAnim': 'ads_up', 'adsDownAnim': 'ads_down',
        'crawlInAnim': 'crawl_in', 'crawlForwardAnim': 'crawl_forward',
        'crawlBackAnim': 'crawl_back', 'crawlRightAnim': 'crawl_right',
        'crawlLeftAnim': 'crawl_left', 'crawlOutAnim': 'crawl_out',
        'crawlEmptyInAnim': 'crawl_in', 'crawlEmptyForwardAnim': 'crawl_forward',
        'crawlEmptyBackAnim': 'crawl_back', 'crawlEmptyRightAnim': 'crawl_right',
        'crawlEmptyLeftAnim': 'crawl_left', 'crawlEmptyOutAnim': 'crawl_out',
        'dtp_in': 'idle', 'dtp_loop': 'idle', 'dtp_out': 'idle',
    },

    # --- MW3 numbers / times --------------------------------------------------------
    mw3_weapon='iw5_mk14_mp',
    times=['adsReloadTransTime', 'adsTransInTime', 'adsTransOutTime',
           'raiseTime', 'dropTime', 'emptyRaiseTime', 'emptyDropTime',
           'firstRaiseTime', 'quickRaiseTime', 'quickDropTime',
           'reloadTime', 'reloadEmptyTime', 'reloadAddTime',
           'sprintInTime', 'sprintLoopTime', 'sprintOutTime'],
    extra={'reloadQuickTime': 'reloadTime',
           'reloadQuickEmptyTime': 'reloadEmptyTime',
           'reloadQuickAddTime': 'reloadAddTime'},
    displayname='MK14 (MW3)',
    stats=True,
    fields={'sprintLoopTime': '0.869'},   # MW3 0.579 x 1.5 (user 2026-11-20: sprint loop 2/3 speed)

    # --- third person ---------------------------------------------------------------
    world='t6_wpn_ar_mk14_mw3_world',
    world_mag=None,           # the world model keeps its magazine on tag_clip
    world_tpl='t6_wpn_ar_hk416_world',
    world_mag_tpl=None,
    world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_m14_iw5_lod%d.xmodel_export' % i)
                  for i in range(3)],
    # view tag_flash (39.8635, 2.4688) -> world tag_flash (19.2048, 0.4665): shift (-20.6587,
    # -2.0023).  Different mesh (758 vs 2022 verts) -> muzzle delta, not a pure translation; the
    # world tag_silencer delta differs by 0.36 in in z.  Third-person needs an in-game check.
    world_shift=(-20.6587, 0.0, -2.0023),
    mw3_world_flash=(19.2048, 0.0, 0.4665),
    stock_world_flash=(11.02, 0.0, -0.44),
    stock_view_rail=3.96,
    stock_world_rail=1.01,

    # --- attachments -----------------------------------------------------------------
    gun='mw3_mk14',
    stock_gun='hk416',
    stock_statstable_atts='reflex fastads dualclip acog grip stalker rangefinder steadyaim '
                          'holo silencer fmj dualoptic extclip mms sf',
    # sf alias = full-auto version (2026-11-21), numbers derived from BO2 patch_mp pairs
    # sa58/sf_sa58 and saritch/sf_saritch (semi) resp. xm8/sf_xm8 and sig556/sf_sig556 (burst)
    sf_override={'fireType': 'Full Auto', 'fireTypeIcon': 'hud_mp_firerate_auto', 'fireTime': '0.141', 'flourishTime': '0.141', 'maxDamageRange': '500', 'adsViewKickCenterSpeed': '1090', 'hipViewKickCenterSpeed': '1090'},
    statstable_key='69',
    optic_keys={'reflex', 'acog', 'holo', 'rangefinder', 'mms', 'dualoptic'},
    # no grip_view/grip_world/grip_*: MW3 MK14 has tag_foregrip but NO grip actions -> stats only
    fx_models=(
        ('fx_rifle_shell', 'fx_pistol_shell',
         os.path.join(MW3_ROOT, r'model_export\fx_rifle_shell_lod0.xmodel_export'), 'mc/mtl_fx_shell'),
        ('fx_rifle_shell_blur', 'fx_pistol_shell',
         os.path.join(MW3_ROOT, r'model_export\fx_rifle_shell_blur_lod0.xmodel_export'),
         'mc/mtl_fx_shell_alpha'),
    ),
    camo_partition=dict(
        asset='camo_mw3_mk14',
        base_camo='camo_hk416',
        mat_a='mc/mtl_t6_wpn_ar_mk14_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_ar_mk14_mw3_camo2',
        a_shells=[0, 2, 4, 24, 40, 56],
        b_shells=[i for i in range(70) if i not in (0, 2, 4, 24, 40, 56, 12, 13, 15, 19, 31, 34, 35, 38, 48)],
        b_tri_fn=lambda c: (c[2] > 3.68 and 5.0 < c[0] < 25.0),
    ),
)


# =====================================================================================
# make_scene.GUNS['mk14']
# =====================================================================================
MAKE_SCENE = {
    'mk14': dict(
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_m14_iw5_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3_ROOT, 'xanim'),
        prefix='viewmodel_m14ebr_',     # extracted files are lower case (the weapon file says M14ebr)
        anims=['idle', 'fire', 'ads_fire', 'fire_last', 'first_time_pullout', 'reload',
               'reload_empty', 'pullout', 'pullout_quick', 'putaway', 'putaway_quick',
               'sprint_in', 'sprint_loop', 'sprint_out', 'ads_up', 'ads_down'],
        alias={'ads_fire': 'fire_ads',              # viewmodel_m14ebr_fire_ads
               'first_time_pullout': 'pullout_first',
               'pullout_quick': 'pullout_fast',
               'putaway_quick': 'putaway'},
    ),
}

# =====================================================================================
# pack_anims.GUNS['mk14']
# =====================================================================================
PACK_ANIMS = {
    'mk14': dict(
        out_prefix='viewmodel_mw3_mk14_',
        # hk416 idle as the bone list / order template.  Measured tracks (_tracks2.py): j_reload,
        # j_bullet (reload_empty only), tag_clip (reload / reload_empty), tag_brass,
        # tag_knife_attach2, tag_weapon_left/right, j_motion_tracker_roty.  j_reload / j_bullet /
        # tag_bipods / tag_rail are not in hk416's rig -> extra_bones (otherwise the op-rod handle
        # and the reload_empty bullet would be dropped).
        bo2_ref='viewmodel_hk416_idle',
        slow={'sprint_loop': 1.5},   # sprint LOOP 1.5x longer = 2/3 speed (user 2026-11-20)
        extra_bones=['j_reload', 'j_bullet', 'tag_bipods', 'tag_rail', 'tag_brass',
                     'tag_knife_attach2', 'j_motion_tracker_roty'],
        # every MW3 animation is 30 fps (checked one by one) -> no fps override
        notes='sounds.GUNS["mk14"]["notes"]',
    ),
}

# =====================================================================================
# bo2_only.GUNS['mk14']   (crawl x6 from BO2 hk416; nothing else to copy)
# =====================================================================================
BO2_ONLY = {
    'mk14': dict(
        stock_gun='hk416',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export',
                                 't6_wpn_ar_hk416_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right',
                  'crawl_out'],
        hand_delta=[],
        # real pullout_first (first draw) and pullout_fast (quick draw); putaway_quick is the
        # normal putaway aliased in make_scene -> nothing to copy
        reuse={},
    ),
}

# =====================================================================================
# attach_anims.GUNS['mk14']
# =====================================================================================
ATTACH_ANIMS = {
    'mk14': dict(
        stock_gun='hk416',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export',
                                 't6_wpn_ar_hk416_view_lod0.glb'),
        # suppressor mounts on MW3 tag_silencer (barrel thread, 4.32 in behind tag_flash)
        mw3_flash=(35.5469, 0.0, 2.4688),
        stock_flash=(22.677, -0.002, 2.43),
        # *** ESTIMATE, verify in Blender (side ortho: optic base vs top rail) ***
        # tag rule: MW3 tag_red_dot (9.5632, 0, 3.9653) - hk416 reflex mount (2.143, 0, 3.804)
        #   = (+7.4202, 0, +0.1613).
        # rail cross-check: measured top rail surface 4.1783 -> z +0.2183.  The two z values differ
        #   by 0.057; the physical surface value (0.218) is used.
        # x = +7.42 puts the optic on the long forward rail (where MW3's own tag is).  If it looks
        #   too far forward in a side render, the rear rail section x 4..6 is the alternative.
        optic_shift=(7.420, 0.0, 0.218),
        # no tag_laser -> eyeballed on the RIGHT-hand side of the handguard (right surface
        # y approx -1.24 at x 13..24, bore z 2.47)
        laser=(19.0, -1.45, 2.40),
        optics={'reflex': 'reflex', 'acog': 'acog', 'holo': 'eotech',
                'rangefinder': 'rangefinder', 'mms': 'mms',
                'dualoptic': ('rmr_top', 'rmr_bottom')},
        # INSURANCE RIGHT -> select-fire anims come from BO2's an94, not hk416
        sf_ref=dict(gun='an94',
                    model=os.path.join(ANIMFORGE, 'stock', 'model_export',
                                       't6_wpn_ar_an94_view_lod0.glb')),
        transfer=['select_fire_in', 'select_fire_out', 'rmr_alt_raise_up', 'rmr_alt_raise_down'],
        grip=[],
    ),
}


if __name__ == '__main__':
    for name in ('GUNS', 'MAKE_SCENE', 'PACK_ANIMS', 'BO2_ONLY', 'ATTACH_ANIMS'):
        print('%-12s %s' % (name, sorted(globals()[name])))
