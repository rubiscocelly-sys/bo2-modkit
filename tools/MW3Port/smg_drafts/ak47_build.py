"""DRAFT config for MW3 AK-47 -> BO2 (weapon ak47mw3_mp, statstable key 34, mod mp_ak47_mw3).

NOT executed by the toolchain: this file only defines the dictionaries to paste into
_modtools\\MW3Port (build_mod.py / make_scene.py / pack_anims.py / bo2_only.py /
attach_anims.py).  Nothing here writes to the project directory.

Facts taken from the MW3 assets (measured, not guessed):
  view model   model_export\\viewmodel_ak47_iw5_lod0.xmodel_export   22 bones, 2478 verts,
               4150 tris, 2 materials (3402 tris ak47_iw5 / 748 ak47_iw5_rail)
  world models model_export\\weapon_ak47_iw5_lod0..2.xmodel_export   858 / 427 / 151 verts
  clip models  weapon_ak47_clip_lod0..1 (56/38 verts) AND weapon_ak47_tactical_clip_lod0..1
               (32/16 verts, the one the weapon file's worldClipModel names).  The first-person
               magazine is skinned to tag_clip inside the view model (69 verts) and is split by
               split_model(); the world mag is split out of the world model (32 verts).
  bones        j_gun, j_back_ring, j_bolt2 (the bolt), j_front_ring_base, j_front_ring_end,
               j_gadget, j_trigger, tag_clip, tag_clip_02 (same position as tag_clip, no verts),
               tag_acog_2, tag_brass, tag_eotech, tag_flash, tag_gp25, tag_hamr_hybrid,
               tag_heartbeat, tag_m320, tag_magnifier, tag_red_dot, tag_shotgun,
               tag_silencer, tag_thermal_scope
               ** NO tag_sight_on and NO tag_sight_off ** -> the iron sights are part of the
               j_gun geometry and cannot be hidden by BO2's hideTags tag_sights.
  tag_flash    (25.7283, -0.5054, 1.5133)   fx muzzle
  tag_silencer (23.7326,  0.0000, 1.5064)   suppressor mount (1.996 in behind tag_flash)
  tag_clip     ( 4.2118,  0.0150, 0.2791)   view mag offset
  world tag_clip (-5.5102, -0.0101, -1.9024)
  Actions      idle fire ads_fire first_time_pullout reload reload_empty pullout pullout_quick
               putaway putaway_quick sprint_in sprint_loop sprint_out ads_up ads_down
               (+ per-optic ADS = the 23 files with prefix viewmodel_ak47_tac_)
  Missing      crawl x6, dtp x3 (BO2-only), grip_*, hybrid-scope ADS (separate prefix)
  Skin         slot0 mc/mtl_weapon_ak47_iw5       -> weapon_ak47_iw5_col/nml/spc (3402/4150 tris)
               slot1 mc/mtl_weapon_ak47_iw5_rail  -> weapon_ak47_iw5_rail_* (748 tris)
               build_mod maps every slot to ONE new material -> the rail loses its own shader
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
# build_mod.GUNS['ak47']  (schema = GUNS['acr']; the tool key is the gun id 'ak47', the aucfg gun='ak47mw3')
# =====================================================================================
GUNS = {}

GUNS['ak47'] = dict(
    mod='mp_ak47_mw3',
    weapon='mw3_ak47_mp',

    model=os.path.join(MW3_ROOT, r'model_export\viewmodel_ak47_iw5_lod0.xmodel_export'),
    view='t6_wpn_ar_ak47_mw3_view',
    mag='t6_wpn_ar_ak47_mw3_clip',
    view_tpl='t6_wpn_ar_hk416_view',
    mag_tpl='t6_attach_mag_hk416_view',

    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_ar_hk416.json'),
    material='mc/mtl_t6_wpn_ar_ak47_mw3',
    images={'colorMap': ('weapon_ak47_iw5_col', 'weapon_ak47_mw3_col'),
            'normalMap': ('weapon_ak47_iw5_nml', 'weapon_ak47_mw3_nml'),
            'specularMap': ('~weapon_ak47_iw5_spc-rgb&weap~fa48e615', 'weapon_ak47_mw3_spc')},

    # NO tag_sight_on / tag_sight_off on this model -> nothing to drop or rename
    drop_bones=[],
    rename={},

    anim_prefix='viewmodel_ak47mw3_',
    anims={
        'idleAnim': 'idle', 'emptyIdleAnim': 'idle',
        'fireAnim': 'fire', 'lastShotAnim': 'fire',
        'adsFireAnim': 'ads_fire', 'adsLastShotAnim': 'ads_fire',
        'reloadAnim': 'reload', 'reloadEmptyAnim': 'reload_empty',
        'raiseAnim': 'pullout', 'emptyRaiseAnim': 'pullout',
        'dropAnim': 'putaway', 'emptyDropAnim': 'putaway',
        'firstRaiseAnim': 'first_time_pullout',
        'flourishAnim': 'first_time_pullout',
        'quickRaiseAnim': 'pullout_quick',      # MW3 viewmodel_ak47_tac_pullout_quick
        'quickDropAnim': 'putaway_quick',       # MW3 viewmodel_ak47_tac_putaway_quick
        # fire-mode switch anims also at weapon level (in-game: auto->burst played putaway_quick, so the au altDrop/altRaise
        # anims were not used on this weapon); au_ak47mw3_sf keeps the same values
        'altDropAnim': 'select_fire_in', 'altRaiseAnim': 'select_fire_out',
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

    mw3_weapon='iw5_ak47_mp',
    times=['adsReloadTransTime', 'adsTransInTime', 'adsTransOutTime',
           'raiseTime', 'dropTime', 'emptyRaiseTime', 'emptyDropTime',
           'firstRaiseTime', 'quickRaiseTime', 'quickDropTime',
           'reloadTime', 'reloadEmptyTime', 'reloadAddTime',
           'sprintInTime', 'sprintLoopTime', 'sprintOutTime'],
    extra={'reloadQuickTime': 'reloadTime',
           'reloadQuickEmptyTime': 'reloadEmptyTime',
           'reloadQuickAddTime': 'reloadAddTime'},
    displayname='AK-47 (MW3)',
    stats=True,
    fields={'sprintLoopTime': '0.869'},   # old 0.579 x 1.5 (user 2026-11-20)

    world='t6_wpn_ar_ak47_mw3_world',
    world_mag='t6_wpn_ar_ak47_mw3_clip_world',
    world_tpl='t6_wpn_ar_hk416_world',
    world_mag_tpl='t6_attach_mag_hk416_world',
    world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_ak47_iw5_lod%d.xmodel_export' % i)
                  for i in range(3)],
    # view tag_flash (25.7283, 1.5133) -> world tag_flash (14.1396, -0.8270):
    # shift (-11.5887, -2.3403).  The world mesh is a different (858 vs 2478 vert) mesh and the
    # tag_silencer delta differs by 0.33 in, so this needs a third-person check.
    world_shift=(-11.5887, 0.0, -2.3403),
    mw3_world_flash=(14.1396, 0.0, -0.8270),
    stock_world_flash=(11.02, 0.0, -0.44),
    stock_view_rail=3.96,
    stock_world_rail=1.01,

    gun='mw3_ak47',
    stock_gun='hk416',
    stock_statstable_atts='reflex fastads dualclip acog grip stalker rangefinder steadyaim sf '
                          'holo silencer fmj dualoptic extclip gl mms',
    statstable_key='34',
    optic_keys={'reflex', 'acog', 'holo', 'rangefinder', 'mms', 'dualoptic'},
    # no grip_view/grip_*: the AK has no tag_foregrip and no grip actions -> stats only
    fx_models=(
        ('fx_rifle_shell', 'fx_pistol_shell',
         os.path.join(MW3_ROOT, r'model_export\fx_rifle_shell_lod0.xmodel_export'), 'mc/mtl_fx_shell'),
        ('fx_rifle_shell_blur', 'fx_pistol_shell',
         os.path.join(MW3_ROOT, r'model_export\fx_rifle_shell_blur_lod0.xmodel_export'),
         'mc/mtl_fx_shell_alpha'),
    ),
    camo_partition=dict(
        asset='camo_mw3_ak47',
        base_camo='camo_hk416',
        mat_a='mc/mtl_t6_wpn_ar_ak47_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_ar_ak47_mw3_camo2',
        a_shells=[2, 3, 10, 16, 48, 52, 53],
        b_shells=[i for i in range(72) if i not in (2, 3, 10, 16, 48, 52, 53)],
    ),
)


# =====================================================================================
# make_scene.GUNS['ak47']
# =====================================================================================
MAKE_SCENE = {
    'ak47': dict(
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_ak47_iw5_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3_ROOT, 'xanim'),
        prefix='viewmodel_ak47_tac_',
        anims=['idle', 'fire', 'ads_fire', 'first_time_pullout', 'reload', 'reload_empty',
               'pullout', 'putaway', 'pullout_quick', 'putaway_quick',
               'sprint_in', 'sprint_loop', 'sprint_out', 'ads_up', 'ads_down'],
        alias={},      # every output name is the real MW3 suffix
    ),
}

# =====================================================================================
# pack_anims.GUNS['ak47']
# =====================================================================================
PACK_ANIMS = {
    'ak47': dict(
        out_prefix='viewmodel_ak47mw3_',
        # use the BO2 hk416 idle for the arm/camera bone list (it also has tag_clip).  The AK's
        # own moving bones are not in any BO2 rifle idle -> extra_bones.
        # Measured tracks: j_bolt2 (bolt), j_front_ring_base / j_front_ring_end (folding stock
        # rings) move in fire / reload / pullout / sprint; j_trigger, j_back_ring, j_gadget and
        # tag_clip_02 carry no tracks (tag_clip_02 has no vertices at all).
        bo2_ref='viewmodel_hk416_idle',
        slow={'sprint_loop': 1.5},   # sprint LOOP 1.5x longer (user 2026-11-20)
        extra_bones=['j_bolt2', 'j_front_ring_base', 'j_front_ring_end'],
        notes='sounds.GUNS["ak47"]["notes"]',
    ),
}

# =====================================================================================
# bo2_only.GUNS['ak47']
# =====================================================================================
BO2_ONLY = {
    'ak47': dict(
        stock_gun='hk416',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export',
                                 't6_wpn_ar_hk416_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right',
                  'crawl_out'],
        hand_delta=[],      # hk416 donor keeps both wrists rigid to j_gun (ACR measurement)
        reuse={},           # real first_time_pullout / pullout_quick / putaway_quick exist
    ),
}

# =====================================================================================
# attach_anims.GUNS['ak47']
# =====================================================================================
ATTACH_ANIMS = {
    'ak47': dict(
        stock_gun='hk416',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export',
                                 't6_wpn_ar_hk416_view_lod0.glb'),
        # suppressor on tag_silencer (23.7326, 0, 1.5064), 2.0 in behind tag_flash
        mw3_flash=(23.7326, 0.0, 1.5064),
        stock_flash=(22.677, -0.002, 2.43),
        # right wrist x: hk416 -3.81 / AK -4.8577 -> -1.048; top rail z: 3.96 / 3.5756 -> -0.384.
        # CROSS-CHECK: MW3 tag_red_dot (1.9414, 0, 3.4642) vs hk416 stock reflex mount
        # (2.143, 0, 3.804) -> (-0.202, 0, -0.340): the two methods agree within 0.05 in in z.
        # AK-47 selector is on the RIGHT side of the receiver -> BO2 reference for select fire = an94 (user rule 2026-11-20)
        sf_ref=dict(gun='an94', model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_ar_an94_view_lod0.glb')),
        optic_shift=(-1.048, 0.0, -0.384),
        # no tag_laser on the AK: eyeballed on the right of the handguard (x 12.5, y -1.2, z 1.6)
        laser=(12.5, -1.2, 1.6),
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



