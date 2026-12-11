"""DRAFT config for MW3 CM901 -> BO2 (weapon cm901mw3_mp, statstable key 40, mod mp_cm901_mw3).

NOT executed by the toolchain: this file only defines the dictionaries to paste into
_modtools\\MW3Port (build_mod.py / make_scene.py / pack_anims.py / bo2_only.py /
attach_anims.py).  Nothing here writes to the project directory.

Facts taken from the MW3 assets (measured, not guessed):
  view model   model_export\\viewmodel_cm901_lod0.xmodel_export   20 bones, 2523 verts, 4138 tris,
               1 material (mc/mtl_weapon_cm901)
  world models model_export\\weapon_cm901_lod0..2.xmodel_export   951 / 582 / 249 verts;
               2 materials (cm901 + m4_foregrip, 48 tris in the foregrip slot)
  clip model   NONE: the MW3 weapon's worldClipModel is weapon_m4_clip_iw5 (the CM901 reuses the
               M4 magazine).  The first-person magazine is a single copy skinned to tag_clip
               (88 verts / 124 tris) -> the normal split_model() attach-mag split applies; the
               world mag is split out of the world mesh (32 verts on tag_clip, same offsets as
               the M4).
  bones        j_gun, j_reload (charging handle; 135 verts, animated in first_time_pullout),
               tag_clip, tag_foregrip, tag_laser, tag_acog_2, tag_eotech, tag_hamr_hybrid,
               tag_magnifier, tag_red_dot, tag_thermal_scope, tag_brass, tag_flash, tag_heartbeat,
               tag_m203, tag_m320, tag_shotgun, tag_silencer, tag_sight_on, tag_sight_off
               (the CM901 rig positions are the MW3 M4 rig positions -- same tag_clip / tag_brass /
               tag_foregrip / tag_laser / tag_m203 values)
  tag_flash    (21.6197,  0.0158, 2.7556)   fx muzzle
  tag_silencer (18.7277,  0.0000, 2.7556)   suppressor mount (2.89 in behind tag_flash)
  tag_clip     ( 4.2936, -0.0084, 1.2854)   view mag offset (M4 values)
  world tag_clip (-7.0841, -0.0100, -2.0572)
  IRON SIGHTS  ** both sets exist and are modelled: tag_sight_on (158 verts / 300 tris, deployed,
               up to z 5.507) and tag_sight_off (158 verts / 300 tris, folded, up to z 4.604) **
               -> drop tag_sight_off, rename tag_sight_on -> tag_sights (BO2 hideTags), exactly
               like the M4A1 port.  The deployed rear sight is TALL: the generic rail-top rule
               gives +1.547 in for optic_shift z, MW3's own tag_red_dot (2.8184, 0, 3.9032) says
               +0.099 -- measure in Blender (see the ATTACH_ANIMS comment).
  Actions      idle fire ads_fire first_time_pullout reload reload_empty pullout putaway
               sprint_in sprint_loop sprint_out ads_up ads_down
               (+ per-optic ADS: reflex/acog/eotech/thermal = 8 files; hybrid scope, m320 and
               shotgun variants: NOT part of this pack)
  Missing      quick_pullout / quick_putaway (MW3's own quickRaiseAnim IS `pullout` and
               quickDropAnim IS `putaway` -> the BO2 quick fields point at those two actions),
               crawl x6, dtp x3 (BO2-only), grip_* (MW3 CM901 has tag_foregrip but no grip
               actions), no separate last-shot (fire)
  Skin         slot0 mc/mtl_weapon_cm901 -> weapon_cm901_col/nml/spc (4138 tris)
               (the world foregrip slot mc/mtl_weapon_m4_foregrip loses its own shader because
               build_mod maps every slot to ONE new material; same known limitation as M4)
  INSURANCE    the Colt CM901 has fully ambidextrous controls (selector on both sides) in real
               life.  MW3 view model: the left side of the receiver is flat above the trigger;
               the visible fire-control lever is the long paddle above the pistol grip seen in
               the menu art (weapon_cm901.iwi, left view) and the colour texture paints
               SEMI/AUTO on that left receiver panel.  The separate parts on the right at
               x -1.6..0.7 / z 2.5..3.1 sit directly under j_reload (x -1.53, z 3.21) and look
               like the right-side charging-handle latch, not a selector.  -> treat as LEFT
               (primary modelled side) -> BO2 select-fire reference stays hk416, NO sf_ref key.
               If the Blender side view shows a right-side selector as well, switch to
               sf_ref=dict(gun='an94', model=...\\t6_wpn_ar_an94_view_lod0.glb).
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
# build_mod.GUNS['cm901']  (schema = GUNS['acr']; tool key 'cm901', asset gun='cm901mw3')
# =====================================================================================
GUNS = {}

GUNS['cm901'] = dict(
    mod='mp_cm901_mw3',
    weapon='mw3_cm901_mp',

    # --- first person model ---------------------------------------------------------
    model=os.path.join(MW3_ROOT, r'model_export\viewmodel_cm901_lod0.xmodel_export'),
    view='t6_wpn_ar_cm901_mw3_view',
    mag='t6_wpn_ar_cm901_mw3_clip',
    view_tpl='t6_wpn_ar_hk416_view',
    mag_tpl='t6_attach_mag_hk416_view',

    # --- material / textures --------------------------------------------------------
    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_ar_hk416.json'),
    material='mc/mtl_t6_wpn_ar_cm901_mw3',
    images={'colorMap': ('weapon_cm901_col', 'weapon_cm901_mw3_col'),
            'normalMap': ('weapon_cm901_nml', 'weapon_cm901_mw3_nml'),
            'specularMap': ('~weapon_cm901_spc-rgb&weapon_~c484c8ef', 'weapon_cm901_mw3_spc')},

    # both iron-sight sets are modelled: drop the folded one, rename the deployed one for hideTags
    drop_bones=['tag_sight_off'],
    rename={'tag_sight_on': 'tag_sights'},

    # --- animations -----------------------------------------------------------------
    anim_prefix='viewmodel_cm901mw3_',
    anims={
        'idleAnim': 'idle', 'emptyIdleAnim': 'idle',
        'fireAnim': 'fire', 'lastShotAnim': 'fire',
        'adsFireAnim': 'ads_fire', 'adsLastShotAnim': 'ads_fire',
        'reloadAnim': 'reload', 'reloadEmptyAnim': 'reload_empty',
        'raiseAnim': 'pullout', 'emptyRaiseAnim': 'pullout',
        'dropAnim': 'putaway', 'emptyDropAnim': 'putaway',
        'firstRaiseAnim': 'first_time_pullout',
        'flourishAnim': 'first_time_pullout',
        'quickRaiseAnim': 'pullout_quick',      # MW3 quickRaiseAnim = viewmodel_cm901_pullout
        'quickDropAnim': 'putaway_quick',       # MW3 quickDropAnim = viewmodel_cm901_putaway
        'sprintInAnim': 'sprint_in', 'sprintLoopAnim': 'sprint_loop',
        'sprintOutAnim': 'sprint_out',
        'adsUpAnim': 'ads_up', 'adsDownAnim': 'ads_down',
        'crawlInAnim': 'crawl_in', 'crawlForwardAnim': 'crawl_forward',
        'crawlBackAnim': 'crawl_back', 'crawlRightAnim': 'crawl_right',
        'crawlLeftAnim': 'crawl_left', 'crawlOutAnim': 'crawl_out',
        'crawlEmptyInAnim': 'crawl_in', 'crawlEmptyForwardAnim': 'crawl_forward',
        'crawlEmptyBackAnim': 'crawl_back', 'crawlEmptyRightAnim': 'crawl_right',
        'crawlEmptyLeftAnim': 'crawl_left', 'crawlEmptyOutAnim': 'crawl_out',
        # MW3 has no dive-to-prone; idle avoids playing hk416's d2p on this layout
        'dtp_in': 'idle', 'dtp_loop': 'idle', 'dtp_out': 'idle',
    },

    # --- MW3 numbers / times --------------------------------------------------------
    mw3_weapon='iw5_cm901_mp',
    times=['adsReloadTransTime', 'adsTransInTime', 'adsTransOutTime',
           'raiseTime', 'dropTime', 'emptyRaiseTime', 'emptyDropTime',
           'firstRaiseTime', 'quickRaiseTime', 'quickDropTime',
           'reloadTime', 'reloadEmptyTime', 'reloadAddTime',
           'sprintInTime', 'sprintLoopTime', 'sprintOutTime'],
    extra={'reloadQuickTime': 'reloadTime',
           'reloadQuickEmptyTime': 'reloadEmptyTime',
           'reloadQuickAddTime': 'reloadAddTime'},
    displayname='CM901 (MW3)',
    stats=True,
    fields={'sprintLoopTime': '0.869'},   # old 0.579 x 1.5 (user 2026-11-20)

    # --- third person ---------------------------------------------------------------
    world='t6_wpn_ar_cm901_mw3_world',
    world_mag='t6_wpn_ar_cm901_mw3_clip_world',
    world_tpl='t6_wpn_ar_hk416_world',
    world_mag_tpl='t6_attach_mag_hk416_world',
    world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_cm901_lod%d.xmodel_export' % i)
                  for i in range(3)],
    # view tag_flash (21.6197, 2.7556) -> world tag_flash (11.1274, -0.1695):
    # shift (-10.4923, -2.9251).  The world mesh is a different (951 vs 2523 vert) mesh, so this
    # is the muzzle delta; the world tag_silencer delta differs by 1.18 in in x -> third-person
    # attachment positions need an in-game check.
    world_shift=(-10.4923, 0.0, -2.9251),
    mw3_world_flash=(11.1274, 0.0, -0.1695),
    stock_world_flash=(11.02, 0.0, -0.44),     # hk416 world tag_flash (ACR port measurement)
    stock_view_rail=3.96,                      # hk416 rail top (ACR port measurement)
    stock_world_rail=1.01,

    # --- attachments -----------------------------------------------------------------
    gun='mw3_cm901',
    stock_gun='hk416',
    stock_statstable_atts='reflex fastads dualclip acog grip stalker rangefinder steadyaim sf '
                          'holo silencer fmj dualoptic extclip gl mms',
    statstable_key='40',
    optic_keys={'reflex', 'acog', 'holo', 'rangefinder', 'mms', 'dualoptic'},
    # no grip_view/grip_world/grip_*: MW3 CM901 has tag_foregrip but NO grip actions -> stats only
    fx_models=(
        ('fx_rifle_shell', 'fx_pistol_shell',
         os.path.join(MW3_ROOT, r'model_export\fx_rifle_shell_lod0.xmodel_export'), 'mc/mtl_fx_shell'),
        ('fx_rifle_shell_blur', 'fx_pistol_shell',
         os.path.join(MW3_ROOT, r'model_export\fx_rifle_shell_blur_lod0.xmodel_export'),
         'mc/mtl_fx_shell_alpha'),
    ),
    camo_partition=dict(
        asset='camo_mw3_cm901',
        base_camo='camo_hk416',
        mat_a='mc/mtl_t6_wpn_ar_cm901_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_ar_cm901_mw3_camo2',
        a_shells=[0, 8],
        b_shells=[i for i in range(82) if i not in (0, 8)],
        b_tri_fn=lambda c: (c[2] < -0.15 and -4.0 < c[0] < 1.5) or (c[2] > 3.72 and -4.0 < c[0] < 16.0),
    ),
)


# =====================================================================================
# make_scene.GUNS['cm901']
# =====================================================================================
MAKE_SCENE = {
    'cm901': dict(
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_cm901_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3_ROOT, 'xanim'),
        prefix='viewmodel_cm901_',
        anims=['idle', 'fire', 'ads_fire', 'first_time_pullout', 'reload', 'reload_empty',
               'pullout', 'putaway', 'pullout_quick', 'putaway_quick',
               'sprint_in', 'sprint_loop', 'sprint_out', 'ads_up', 'ads_down'],
        # MW3 has no separate quick actions: quickRaiseAnim is pullout, quickDropAnim is putaway.
        # They are exported under the BO2 quick names because the stock hk416 au files reference
        # viewmodel_hk416_[grip_]pullout_quick / putaway_quick (AnimMap requires those assets).
        alias={'pullout_quick': 'pullout', 'putaway_quick': 'putaway'},
    ),
}

# =====================================================================================
# pack_anims.GUNS['cm901']
# =====================================================================================
PACK_ANIMS = {
    'cm901': dict(
        out_prefix='viewmodel_cm901mw3_',
        # hk416 idle for the arm/camera bone list (it also has tag_clip).  Measured real tracks
        # (raw_tracks != none) on this model: j_reload (translation, first_time_pullout), tag_clip
        # (rotation+translation, reload / reload_empty), tag_brass (const + anim in pullout),
        # j_motion_tracker_roty (heartbeat sensor, const/none + anim in pullout / sprint).
        # j_reload / tag_brass / j_motion_tracker_roty are not in the hk416 idle -> extra_bones.
        bo2_ref='viewmodel_hk416_idle',
        slow={'sprint_loop': 1.5},   # sprint LOOP 1.5x longer (user 2026-11-20)
        extra_bones=['j_reload', 'tag_brass', 'j_motion_tracker_roty'],
        notes='sounds.GUNS["cm901"]["notes"]',
    ),
}

# =====================================================================================
# bo2_only.GUNS['cm901']   (crawl x6 from BO2 hk416; no quick/first copies needed)
# =====================================================================================
BO2_ONLY = {
    'cm901': dict(
        stock_gun='hk416',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export',
                                 't6_wpn_ar_hk416_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right',
                  'crawl_out'],
        hand_delta=[],      # hk416 donor keeps both wrists rigid to j_gun (ACR/M4 measurement)
        # real first_time_pullout exists; quick draw / quick holster = the same pullout / putaway
        # actions (MW3's own quick fields), so no copies.
        reuse={},
    ),
}

# =====================================================================================
# attach_anims.GUNS['cm901']
# =====================================================================================
ATTACH_ANIMS = {
    'cm901': dict(
        stock_gun='hk416',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export',
                                 't6_wpn_ar_hk416_view_lod0.glb'),
        # suppressor mounts on MW3 tag_silencer (barrel thread, 2.89 in behind tag_flash)
        mw3_flash=(18.7277, 0.0, 2.7556),
        stock_flash=(22.677, -0.002, 2.43),
        # right wrist x: hk416 -3.81 / CM901 -3.9350 -> -0.125; top rail z: 3.96 / 5.5070 -> +1.547.
        # *** z IS AN ESTIMATE ***: the generic rail rule catches the TOP OF THE DEPLOYED REAR
        # SIGHT (tag_sight_on reaches z 5.507), not the rail.  MW3 tag_red_dot
        # (2.8184, 0, 3.9032) vs hk416's stock reflex mount (2.143, 0, 3.804) says
        # (+0.675, 0, +0.099) -- the same +0.099 as the M4, whose real answer was +0.30.
        # MEASURE IN BLENDER (side ortho: optic base vs rail top) and fix this value.
        optic_shift=(-0.125, 0.0, 0.1),
        # MW3's own tag_laser (14.7066, 0.7390, 1.9505); y picked for BO2's right-side DBAL
        # (MW3's tag_laser y is +left, same as the M4)
        laser=(14.707, -0.9, 1.95),
        optics={'reflex': 'reflex', 'acog': 'acog', 'holo': 'eotech',
                'rangefinder': 'rangefinder', 'mms': 'mms',
                'dualoptic': ('rmr_top', 'rmr_bottom')},
        transfer=['select_fire_in', 'select_fire_out', 'rmr_alt_raise_up', 'rmr_alt_raise_down'],
        # INSURANCE LEFT (see the module docstring) -> select-fire stays on hk416, no sf_ref.
        grip=[],
    ),
}


if __name__ == '__main__':
    for name in ('GUNS', 'MAKE_SCENE', 'PACK_ANIMS', 'BO2_ONLY', 'ATTACH_ANIMS'):
        print('%-12s %s' % (name, sorted(globals()[name])))
