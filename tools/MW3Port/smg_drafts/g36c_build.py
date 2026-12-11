"""DRAFT config for MW3 G36C -> BO2 (weapon g36cmw3_mp, statstable key 35, mod mp_g36c_mw3).

NOT executed by the toolchain: this file only defines the dictionaries to paste into
_modtools\\MW3Port (build_mod.py / make_scene.py / pack_anims.py / bo2_only.py /
attach_anims.py).  Nothing here writes to the project directory.

Facts taken from the MW3 assets (measured, not guessed):
  view model   model_export\\viewmodel_g36_iw5_lod0.xmodel_export   26 bones, 2148 verts,
               3604 tris, 3 materials (2810 g36_iw5 / 758 g36_iw5_iron_sight / 36 g36_iw5_rail)
  world models model_export\\weapon_g36_iw5_lod0..2.xmodel_export   999 / 446 / 217 verts
  clip model   model_export\\weapon_g36_clip_iw5_lod0/1  (24 / 16 verts, separate world mag); the
               world gun mesh itself also carries 24 verts on tag_clip
  MAGAZINE     the view model contains the magazine TWICE, identical geometry (42 verts / 72 tris
               each): tag_clip (the inserted mag, animated out first and back in) and tag_clip2
               (the spare, animated out later).  At idle tag_clip2 sits at offset
               (-39.33, 14.42, -21.03) i.e. off screen; both are animated in reload/reload_empty.
               -> split_model() would only take the tag_clip half and leave tag_clip2 static in
               the gun (wrong look), so this port keeps BOTH copies in the gun mesh and does not
               use BO2's attachViewModel7 (stock 870mcs / ksg / lsat / mk48 / smaw all leave
               attachViewModel7 + attachWorldModel7 + worldClipModel empty).  The weapon text
               blanks those three fields; mag / mag_tpl / world_mag / world_mag_tpl are None.
  bones        j_gun, j_clip_release, j_front_strap_base, j_front_strap, j_rear_strap_base,
               j_rear_strap, j_reload (charging handle), j_reload_end, j_ring (sling ring on the
               folding stock, swings in first_pullout), tag_clip, tag_clip2, tag_rail,
               tag_sight_on (the whole iron-sight assembly: 406 verts / 758 tris, own material
               g36_iw5_iron_sight), tag_acog_2 / eotech / hamr_hybrid / magnifier / red_dot /
               thermal_scope, tag_brass, tag_flash, tag_heartbeat, tag_m203, tag_m320, tag_shotgun,
               tag_silencer
               ** NO tag_sight_off, NO tag_foregrip, NO tag_laser **
  tag_flash    (16.3047,  0.0000, 1.2067)   fx muzzle
  tag_silencer (15.8553,  0.0000, 1.2067)   suppressor mount (0.45 in behind tag_flash)
  tag_clip     ( 4.7097,  0.0000, 0.4705)   view mag offset (not used as an attach mag)
  world tag_clip (-6.1244, 0.0000, -1.4123)
  Actions      idle fire fire_ads first_pullout reload reload_empty pullout pullout_fast
               putaway_fast sprint_in sprint_loop sprint_out ads_up ads_down
               (+ per-optic ADS, hybrid scope, m203/shotgun/heartbeat variants: NOT part of this)
  Missing      normal putaway (MW3's dropAnim IS putaway_fast), crawl x6, dtp x3 (BO2-only),
               grip_* (MW3 G36 has no grip actions) , no separate last-shot (fire)
  Skin         slot0 mc/mtl_weapon_g36_iw5             2810 tris -> weapon_g36_iw5_col/nml/spc
               slot1 mc/mtl_weapon_g36_iw5_iron_sight   758 tris -> shares the same atlas
               slot2 mc/mtl_weapon_g36_iw5_rail          36 tris -> shares the same atlas
               build_mod maps every slot to ONE new material (the iron-sight / rail slots lose
               their own shader; same known limitation as M4 / AK-47)
  INSURANCE    the G36 family has ambidextrous selectors (real gun), but the MW3 view model
               models only the LEFT one: a separate 54-vert / 96-tri thin lever island at
               x -2.05..-0.67, y +0.67..+1.15, z 2.05..2.30 (left of the receiver, above the
               pistol grip); the right side has no matching fire-control part at all.  The menu
               art (weapon_g36.iwi) also shows the left lever with red/white markings.
               -> LEFT -> BO2 select-fire reference stays hk416, so NO sf_ref key here.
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
# build_mod.GUNS['g36c']  (schema = GUNS['acr']; tool key 'g36c', asset gun='g36cmw3')
# =====================================================================================
GUNS = {}

GUNS['g36c'] = dict(
    mod='mp_g36c_mw3',
    weapon='mw3_g36c_mp',

    # --- first person model ---------------------------------------------------------
    model=os.path.join(MW3_ROOT, r'model_export\viewmodel_g36_iw5_lod0.xmodel_export'),
    view='t6_wpn_ar_g36c_mw3_view',
    # magazine stays inside the gun mesh (tag_clip + tag_clip2, both animated by MW3) -> no
    # attachViewModel7.  build_mod only writes mag fields when mag is set, and the weapon text
    # already has attachViewModel7 / attachWorldModel7 / worldClipModel blank.
    mag=None,
    mag_tpl=None,
    view_tpl='t6_wpn_ar_hk416_view',

    # --- material / textures --------------------------------------------------------
    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_ar_hk416.json'),
    material='mc/mtl_t6_wpn_ar_g36c_mw3',
    # (MW3 iwi name, output name) -> build_mod converts IW5 iwi -> dds -> T6 iwi
    images={'colorMap': ('weapon_g36_iw5_col', 'weapon_g36_mw3_col'),
            'normalMap': ('weapon_g36_iw5_nml', 'weapon_g36_mw3_nml'),
            'specularMap': ('~weapon_g36_iw5_spc-rgb&weapo~0ece2fd9', 'weapon_g36_mw3_spc')},

    # the iron sights are a separate 758-tri assembly on tag_sight_on -> BO2 hideTags tag_sights
    # can hide them when an optic is fitted.  No tag_sight_off on this model.
    drop_bones=[],
    rename={'tag_sight_on': 'tag_sights'},

    # --- animations -----------------------------------------------------------------
    anim_prefix='viewmodel_g36cmw3_',
    anims={
        'idleAnim': 'idle', 'emptyIdleAnim': 'idle',
        'fireAnim': 'fire', 'lastShotAnim': 'fire',
        'adsFireAnim': 'ads_fire', 'adsLastShotAnim': 'ads_fire',
        'reloadAnim': 'reload', 'reloadEmptyAnim': 'reload_empty',
        'raiseAnim': 'pullout', 'emptyRaiseAnim': 'pullout',
        'dropAnim': 'putaway', 'emptyDropAnim': 'putaway',
        'firstRaiseAnim': 'first_time_pullout',
        'flourishAnim': 'first_time_pullout',
        'quickRaiseAnim': 'pullout_quick',      # MW3 viewmodel_g36_pullout_fast
        'quickDropAnim': 'putaway_quick',       # MW3 viewmodel_g36_putaway_fast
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
    mw3_weapon='iw5_g36c_mp',
    times=['adsReloadTransTime', 'adsTransInTime', 'adsTransOutTime',
           'raiseTime', 'dropTime', 'emptyRaiseTime', 'emptyDropTime',
           'firstRaiseTime', 'quickRaiseTime', 'quickDropTime',
           'reloadTime', 'reloadEmptyTime', 'reloadAddTime',
           'sprintInTime', 'sprintLoopTime', 'sprintOutTime'],
    extra={'reloadQuickTime': 'reloadTime',
           'reloadQuickEmptyTime': 'reloadEmptyTime',
           'reloadQuickAddTime': 'reloadAddTime'},
    displayname='G36C (MW3)',
    stats=True,
    fields={'sprintLoopTime': '0.869'},   # old 0.579 x 1.5 (user 2026-11-20)

    # --- third person ---------------------------------------------------------------
    world='t6_wpn_ar_g36c_mw3_world',
    world_mag=None,
    world_tpl='t6_wpn_ar_hk416_world',
    world_mag_tpl=None,
    world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_g36_iw5_lod%d.xmodel_export' % i)
                  for i in range(3)],
    # view tag_flash (16.3047, 1.2067) -> world tag_flash (4.6951, -0.0905):
    # shift (-11.6096, -1.2972).  The world mesh is a different (999 vs 2148 vert) mesh, so this
    # is the muzzle delta; the world tag_silencer is at the same point as tag_flash here.
    world_shift=(-11.6096, 0.0, -1.2972),
    mw3_world_flash=(4.6951, 0.0, -0.0905),
    stock_world_flash=(11.02, 0.0, -0.44),     # hk416 world tag_flash (ACR port measurement)
    stock_view_rail=3.96,                      # hk416 rail top (ACR port measurement)
    stock_world_rail=1.01,

    # --- attachments -----------------------------------------------------------------
    gun='mw3_g36c',
    stock_gun='hk416',
    stock_statstable_atts='reflex fastads dualclip acog grip stalker rangefinder steadyaim sf '
                          'holo silencer fmj dualoptic extclip gl mms',
    statstable_key='35',
    optic_keys={'reflex', 'acog', 'holo', 'rangefinder', 'mms', 'dualoptic'},
    # no grip_view/grip_world/grip_*: MW3 G36C has no grip actions and no tag_foregrip
    # fx_models: only used with --fx-shell (global BO2 rifle casing override; see build_mod.py)
    fx_models=(
        ('fx_rifle_shell', 'fx_pistol_shell',
         os.path.join(MW3_ROOT, r'model_export\fx_rifle_shell_lod0.xmodel_export'), 'mc/mtl_fx_shell'),
        ('fx_rifle_shell_blur', 'fx_pistol_shell',
         os.path.join(MW3_ROOT, r'model_export\fx_rifle_shell_blur_lod0.xmodel_export'),
         'mc/mtl_fx_shell_alpha'),
    ),
    camo_partition=dict(
        asset='camo_mw3_g36c',
        base_camo='camo_hk416',
        mat_a='mc/mtl_t6_wpn_ar_g36c_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_ar_g36c_mw3_camo2',
        a_shells=[0, 1, 2, 3, 10, 26, 27],
        b_shells=[i for i in range(84) if i not in (0, 1, 2, 3, 10, 26, 27)],
    ),
)


# =====================================================================================
# make_scene.GUNS['g36c']
# =====================================================================================
MAKE_SCENE = {
    'g36c': dict(
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_g36_iw5_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3_ROOT, 'xanim'),
        prefix='viewmodel_g36_',
        # output action names; alias maps an output name to the real MW3 file suffix
        anims=['idle', 'fire', 'ads_fire', 'first_time_pullout', 'reload', 'reload_empty',
               'pullout', 'putaway', 'pullout_quick', 'putaway_quick',
               'sprint_in', 'sprint_loop', 'sprint_out', 'ads_up', 'ads_down'],
        alias={'ads_fire': 'fire_ads',
               'first_time_pullout': 'first_pullout',
               'putaway': 'putaway_fast',        # MW3 has no normal putaway
               'pullout_quick': 'pullout_fast',
               'putaway_quick': 'putaway_fast'},
    ),
}

# =====================================================================================
# pack_anims.GUNS['g36c']
# =====================================================================================
PACK_ANIMS = {
    'g36c': dict(
        out_prefix='viewmodel_g36cmw3_',
        # mp7 idle: it already has j_reload (the G36 charging handle) and tag_clip.  Measured real
        # tracks (raw_tracks != none) on this model: j_reload (translation, first_pullout /
        # reload_empty), j_reload_end (rotation), j_clip_release, j_ring (sling ring, first_pullout
        # / reload / pullout / sprint), tag_clip AND tag_clip2 (both magazines, every reload),
        # j_reload_shotgun (sprint).  j_reload_shotgun / j_reload_end / j_clip_release / j_ring /
        # tag_clip2 are not in any BO2 rifle idle -> extra_bones.
        bo2_ref='viewmodel_mp7_idle',
        slow={'sprint_loop': 1.5},   # sprint LOOP 1.5x longer (user 2026-11-20)
        extra_bones=['j_reload_end', 'j_clip_release', 'j_ring', 'tag_clip2', 'j_reload_shotgun'],
        # single source of truth: sounds_draft.py defines the note translation
        notes='sounds.GUNS["g36c"]["notes"]',
    ),
}

# =====================================================================================
# bo2_only.GUNS['g36c']   (crawl x6 from BO2 hk416; no quick/first copies needed)
# =====================================================================================
BO2_ONLY = {
    'g36c': dict(
        stock_gun='hk416',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export',
                                 't6_wpn_ar_hk416_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right',
                  'crawl_out'],
        # hk416's crawl anims keep both wrists rigid to j_gun (the ACR/M4 ports used the same
        # donor with no hand_delta and were tested in game) -> none needed here either.
        hand_delta=[],
        # G36C has a real first draw (first_pullout), a real quick draw (pullout_fast) and a real
        # quick holster (putaway_fast) -> no copies.
        reuse={},
    ),
}

# =====================================================================================
# attach_anims.GUNS['g36c']
# =====================================================================================
ATTACH_ANIMS = {
    'g36c': dict(
        stock_gun='hk416',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export',
                                 't6_wpn_ar_hk416_view_lod0.glb'),
        # suppressor mounts on MW3 tag_silencer (barrel thread, 0.45 in behind tag_flash)
        mw3_flash=(15.8553, 0.0, 1.2067),
        stock_flash=(22.677, -0.002, 2.43),
        # right wrist x: hk416 -3.81 / G36C -4.4712 -> -0.661; top rail z: 3.96 / 4.6339 -> +0.674.
        # *** z IS AN ESTIMATE ***: the generic rail rule catches the top of the deployed iron
        # sight (the G36 carry-handle sight is tall).  MW3 tag_red_dot (1.8902, 0, 3.6689) vs
        # hk416's stock reflex mount (2.143, 0, 3.804) says (-0.253, 0, -0.135) instead.
        # M4A1 lesson: the rule said +0.848 but the optic only needed +0.30 -> MEASURE IN BLENDER
        # (side ortho, look at the gap between the optic base and the top rail) and fix here.
        optic_shift=(-0.661, 0.0, 0.0),
        # no tag_laser on the G36C -> eyeballed on the right of the handguard side rail
        laser=(11.5, -1.1, 1.2),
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
