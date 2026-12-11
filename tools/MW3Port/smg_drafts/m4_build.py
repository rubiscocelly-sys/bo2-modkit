"""DRAFT config for MW3 M4A1 -> BO2 (weapon m4mw3_mp, statstable key 23, mod mp_m4_mw3).

NOT executed by the toolchain: this file only defines the dictionaries to paste into
_modtools\\MW3Port (build_mod.py / make_scene.py / pack_anims.py / bo2_only.py /
attach_anims.py).  Nothing here writes to the project directory.

Facts taken from the MW3 assets (measured, not guessed):
  view model   model_export\\viewmodel_m4_iw5_lod0.xmodel_export    19 bones, 2342 verts,
               3516 tris, 3 materials (3008 tris m4_spr / 404 m4_iw5_sm / 104 m4_foregrip)
  world models model_export\\weapon_m4_iw5_lod0..2.xmodel_export    511 / 321 / 115 verts
  clip model   model_export\\weapon_m4_clip_iw5_lod0..1 (12 / 8 verts, 1 bone tag_clip; no LOD2)
               -> the first-person magazine is skinned to tag_clip inside the view model and is
               split by split_model(); the world mag is split out of the world model (12 verts)
  bones        j_gun, j_reload (charging handle; NO j_bolt), tag_foregrip,
               tag_acog_2, tag_brass, tag_clip, tag_eotech, tag_flash, tag_hamr_hybrid,
               tag_heartbeat, tag_laser, tag_m203, tag_magnifier, tag_red_dot, tag_shotgun,
               tag_sight_off, tag_sight_on, tag_silencer, tag_thermal_scope
  tag_flash    (24.1005,  0.0158, 2.5564)   fx muzzle
  tag_silencer (21.2570,  0.0000, 2.5564)   suppressor mount (barrel thread, 2.84 in behind)
  tag_clip     ( 4.2936, -0.0084, 1.2854)   view mag offset
  world tag_clip (-7.0841, -0.0100, -2.0572)
  tag_foregrip (11.6864,  0.0000, 1.2989)   exists, but MW3 M4 has NO grip actions -> grip=[] rule
  tag_laser    (14.7066,  0.7390, 1.9505)   MW3's own laser mount (y is +left; BO2's DBAL sits on
                                            the right -> the draft uses x/z from this tag, y picked)
  Actions      idle fire ads_fire first_time_pullout reload reload_empty pullout quick_pullout
               putaway quick_putaway sprint_in sprint_loop sprint_out ads_up ads_down
               (+ per-optic ADS, hybrid scope, m203 and shotgun variants: NOT part of this pack)
  Missing      crawl x6, dtp x3 (BO2-only, migrated by bo2_only), grip_*
  Skin         slot0 mc/mtl_weapon_m4_spr       -> weapon_m4_spr_col/nml/spc  (3008/3516 tris)
               slot1 mc/mtl_weapon_m4_iw5_sm    -> weapon_m16_iw5_sm_* (shared M16 texture)
               slot2 mc/mtl_weapon_m4_foregrip  -> weapon_m4_foregrip_*
               build_mod maps every slot to ONE new material -> slot1/slot2 lose their own shader
               (same known limitation as the MP5 port; the main body is slot0)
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
# build_mod.GUNS['m4']  (schema = GUNS['acr']; the tool key is the gun id 'm4', the aucfg gun='m4mw3')
# =====================================================================================
GUNS = {}

GUNS['m4'] = dict(
    mod='mp_m4_mw3',
    weapon='mw3_m4_mp',

    # --- first person model ---------------------------------------------------------
    model=os.path.join(MW3_ROOT, r'model_export\viewmodel_m4_iw5_lod0.xmodel_export'),
    view='t6_wpn_ar_m4_mw3_view',
    mag='t6_wpn_ar_m4_mw3_clip',
    view_tpl='t6_wpn_ar_hk416_view',
    mag_tpl='t6_attach_mag_hk416_view',

    # --- material / textures --------------------------------------------------------
    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_ar_hk416.json'),
    material='mc/mtl_t6_wpn_ar_m4_mw3',
    # (MW3 iwi name, output name) -> build_mod converts IW5 iwi -> dds -> T6 iwi
    images={'colorMap': ('weapon_m4_spr_col', 'weapon_m4_mw3_col'),
            'normalMap': ('weapon_m4_spr_nml', 'weapon_m4_mw3_nml'),
            'specularMap': ('~weapon_m4_spr_spc-rgb&weapon~15abc136', 'weapon_m4_mw3_spc')},

    # M4 has BOTH iron-sight sets: drop the folded one (tag_sight_off, 223 verts) and rename the
    # deployed one so BO2 optic hideTags can hide it
    drop_bones=['tag_sight_off'],
    rename={'tag_sight_on': 'tag_sights'},

    # --- animations -----------------------------------------------------------------
    anim_prefix='viewmodel_m4mw3_',
    anims={
        'idleAnim': 'idle', 'emptyIdleAnim': 'idle',
        'fireAnim': 'fire', 'lastShotAnim': 'fire',
        'adsFireAnim': 'ads_fire', 'adsLastShotAnim': 'ads_fire',
        'reloadAnim': 'reload', 'reloadEmptyAnim': 'reload_empty',
        'raiseAnim': 'pullout', 'emptyRaiseAnim': 'pullout',
        'dropAnim': 'putaway', 'emptyDropAnim': 'putaway',
        'firstRaiseAnim': 'first_time_pullout',
        'flourishAnim': 'first_time_pullout',
        'quickRaiseAnim': 'pullout_quick',      # MW3 viewmodel_m4_quick_pullout
        'quickDropAnim': 'putaway_quick',       # MW3 viewmodel_m4_quick_putaway
        # altRaiseAnim / altDropAnim are empty in MW3 -> not listed (build_mod writes prefix+name
        # for every key here, so empty values must be omitted, not written as '')
        'sprintInAnim': 'sprint_in', 'sprintLoopAnim': 'sprint_loop',
        'sprintOutAnim': 'sprint_out',
        'adsUpAnim': 'ads_up', 'adsDownAnim': 'ads_down',
        'crawlInAnim': 'crawl_in', 'crawlForwardAnim': 'crawl_forward',
        'crawlBackAnim': 'crawl_back', 'crawlRightAnim': 'crawl_right',
        'crawlLeftAnim': 'crawl_left', 'crawlOutAnim': 'crawl_out',
        'crawlEmptyInAnim': 'crawl_in', 'crawlEmptyForwardAnim': 'crawl_forward',
        'crawlEmptyBackAnim': 'crawl_back', 'crawlEmptyRightAnim': 'crawl_right',
        'crawlEmptyLeftAnim': 'crawl_left', 'crawlEmptyOutAnim': 'crawl_out',
        # MW3 has no dive-to-prone action; pointing at idle avoids playing hk416's d2p on this
        # gun (the hk416 d2p was authored for hk416's j_gun layout).  Blender stage may add
        # real d2p_* copies later and repoint these three.
        'dtp_in': 'idle', 'dtp_loop': 'idle', 'dtp_out': 'idle',
    },

    # --- MW3 numbers / times --------------------------------------------------------
    mw3_weapon='iw5_m4_mp',
    times=['adsReloadTransTime', 'adsTransInTime', 'adsTransOutTime',
           'raiseTime', 'dropTime', 'emptyRaiseTime', 'emptyDropTime',
           'firstRaiseTime', 'quickRaiseTime', 'quickDropTime',
           'reloadTime', 'reloadEmptyTime', 'reloadAddTime',
           'sprintInTime', 'sprintLoopTime', 'sprintOutTime'],
    extra={'reloadQuickTime': 'reloadTime',
           'reloadQuickEmptyTime': 'reloadEmptyTime',
           'reloadQuickAddTime': 'reloadAddTime'},
    displayname='M4A1 (MW3)',
    stats=True,
    fields={'sprintLoopTime': '0.869'},   # old 0.579 x 1.5 (user 2026-11-20)

    # --- third person ---------------------------------------------------------------
    world='t6_wpn_ar_m4_mw3_world',
    world_mag='t6_wpn_ar_m4_mw3_clip_world',
    world_tpl='t6_wpn_ar_hk416_world',
    world_mag_tpl='t6_attach_mag_hk416_world',
    world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_m4_iw5_lod%d.xmodel_export' % i)
                  for i in range(3)],
    # view tag_flash (24.1005, 2.5564) -> world tag_flash (13.4346, 0.0777): shift (-10.6659, -2.4787).
    # The world mesh is a different (511 vs 2342 vert) mesh, so this is the muzzle delta, not a pure
    # translation; the tag_silencer delta is 0.185 in different in x.  Needs a third-person check.
    world_shift=(-10.6659, 0.0, -2.4787),
    mw3_world_flash=(13.4346, 0.0, 0.0777),
    stock_world_flash=(11.02, 0.0, -0.44),     # hk416 world tag_flash (ACR port measurement)
    stock_view_rail=3.96,                      # hk416 rail top (ACR port measurement)
    stock_world_rail=1.01,

    # --- attachments -----------------------------------------------------------------
    gun='mw3_m4',
    stock_gun='hk416',
    stock_statstable_atts='reflex fastads dualclip acog grip stalker rangefinder steadyaim sf '
                          'holo silencer fmj dualoptic extclip gl mms',
    statstable_key='23',
    optic_keys={'reflex', 'acog', 'holo', 'rangefinder', 'mms', 'dualoptic'},
    # no grip_view/grip_world/grip_*: MW3 M4 has tag_foregrip but NO grip actions -> stats only
    # fx_models: only used with --fx-shell (global BO2 rifle casing override; see build_mod.py)
    fx_models=(
        ('fx_rifle_shell', 'fx_pistol_shell',
         os.path.join(MW3_ROOT, r'model_export\fx_rifle_shell_lod0.xmodel_export'), 'mc/mtl_fx_shell'),
        ('fx_rifle_shell_blur', 'fx_pistol_shell',
         os.path.join(MW3_ROOT, r'model_export\fx_rifle_shell_blur_lod0.xmodel_export'),
         'mc/mtl_fx_shell_alpha'),
    ),
    camo_partition=dict(
        asset='camo_mw3_m4',
        base_camo='camo_hk416',
        mat_a='mc/mtl_t6_wpn_ar_m4_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_ar_m4_mw3_camo2',
        a_shells=[0, 6, 10, 12, 19, 25, 27, 67],
        b_shells=[i for i in range(111) if i not in (0, 6, 10, 12, 19, 25, 27, 67)],
    ),
)


# =====================================================================================
# make_scene.GUNS['m4']
# =====================================================================================
MAKE_SCENE = {
    'm4': dict(
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_m4_iw5_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3_ROOT, 'xanim'),
        prefix='viewmodel_m4_',
        # output action names; alias maps an output name to the real MW3 file suffix
        anims=['idle', 'fire', 'ads_fire', 'first_time_pullout', 'reload', 'reload_empty',
               'pullout', 'putaway', 'pullout_quick', 'putaway_quick',
               'sprint_in', 'sprint_loop', 'sprint_out', 'ads_up', 'ads_down'],
        alias={'pullout_quick': 'quick_pullout', 'putaway_quick': 'quick_putaway'},
    ),
}

# =====================================================================================
# pack_anims.GUNS['m4']
# =====================================================================================
PACK_ANIMS = {
    'm4': dict(
        out_prefix='viewmodel_m4mw3_',
        # BO2 mp7 idle already has the two gun bones this model animates: j_reload (the M4
        # charging handle) and tag_clip (the magazine).  No other own bone carries tracks
        # (measured: fire/reload/first_time_pullout only animate j_reload + tag_clip).
        bo2_ref='viewmodel_mp7_idle',
        slow={'sprint_loop': 1.5},   # sprint LOOP 1.5x longer (user 2026-11-20)
        extra_bones=[],
        # single source of truth: sounds_draft.py defines the note translation
        notes='sounds.GUNS["m4"]["notes"]',
    ),
}

# =====================================================================================
# bo2_only.GUNS['m4']   (crawl x6 from BO2 hk416; no quick/first copies needed)
# =====================================================================================
BO2_ONLY = {
    'm4': dict(
        stock_gun='hk416',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export',
                                 't6_wpn_ar_hk416_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right',
                  'crawl_out'],
        # hk416's crawl anims keep both wrists rigid to j_gun (the ACR port used the same donor
        # with no hand_delta and was tested in game) -> none needed here either.
        hand_delta=[],
        # M4 has real quick_pullout / quick_putaway and a real first_time_pullout -> no copies.
        reuse={},
    ),
}

# =====================================================================================
# attach_anims.GUNS['m4']
# =====================================================================================
ATTACH_ANIMS = {
    'm4': dict(
        stock_gun='hk416',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export',
                                 't6_wpn_ar_hk416_view_lod0.glb'),
        # suppressor mounts on MW3 tag_silencer (barrel thread, 2.84 in behind tag_flash), NOT
        # tag_flash -- same rule as the MP5 / UMP45 ports.
        mw3_flash=(21.2570, 0.0, 2.5564),
        stock_flash=(22.677, -0.002, 2.43),
        # right wrist x: hk416 -3.81 / M4 -3.7267 -> +0.083; top rail z: 3.96 / 4.8078 -> +0.848.
        # CROSS-CHECK: MW3's own optic tag_red_dot is (2.8184, 0, 3.9032) vs hk416's stock reflex
        # mount (2.143, 0, 3.804) -> (+0.675, 0, +0.099).  The generic rail rule catches the tall
        # deployed rear sight on this gun, so MEASURE IN BLENDER and prefer the tag_red_dot value
        # if the optic sits visibly too high.
        optic_shift=(0.083, 0.0, 0.30),
        optic_extra={'rangefinder': (0.0, 0.0, -0.10)},   # rangefinder floated ~0.1 in above the rail (in-game report)
        # tag_laser x/z, y chosen for BO2's right-side DBAL (MW3's tag_laser y is +left)
        laser=(14.707, -0.9, 1.95),
        optics={'reflex': 'reflex', 'acog': 'acog', 'holo': 'eotech',
                'rangefinder': 'rangefinder', 'mms': 'mms',
                'dualoptic': ('rmr_top', 'rmr_bottom')},
        transfer=['select_fire_in', 'select_fire_out', 'rmr_alt_raise_up', 'rmr_alt_raise_down'],
        grip=[],
    ),
}


if __name__ == '__main__':
    for name in ('GUNS', 'MAKE_SCENE', 'PACK_ANIMS', 'BO2_ONLY', 'ATTACH_ANIMS'):
        print('%-12s %s' % (name, sorted(globals()[name])))



