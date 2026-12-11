"""MW3 Model 1887 (iw5_1887_mp) -> BO2 (weapon mw3_1887_mp, statstable key 94, mod mp_1887_mw3)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import paths

GAME = paths.GAME
MW3_ROOT = os.path.join(GAME, '素材', 'iw5')
REF = os.path.join(paths.MW3_REF, 'acr_model_swap')
ANIMFORGE = os.path.join(paths.TOOLS, 'AnimForge')

SHOTGUN_1887_ATTS = 'extbarrel fastads steadyaim stalker dualclip_segmented extclip_sniper'

GUNS = {}

GUNS['1887'] = dict(
    mod='mp_1887_mw3',
    weapon='mw3_1887_mp',

    model=os.path.join(MW3_ROOT, r'model_export\viewmodel_model_1887_lod0.xmodel_export'),
    view='t6_wpn_shotty_1887_mw3_view',
    mag=None,
    view_tpl='t6_wpn_shotty_870mcs_view',
    mag_tpl=None,

    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_ar_hk416.json'),
    material='mc/mtl_t6_wpn_shotty_1887_mw3',
    images={'colorMap': ('weapon_1887_iw5_col', 'weapon_1887_mw3_col'),
            'normalMap': ('weapon_1887_iw5_nml', 'weapon_1887_mw3_nml'),
            'specularMap': ('~weapon_1887_iw5_spc-rgb&weap~9d0586a5', 'weapon_1887_mw3_spc')},

    drop_bones=[],
    rename={},

    anim_prefix='viewmodel_1887mw3_',
    anims={
        'idleAnim': 'idle', 'emptyIdleAnim': 'idle',
        'fireAnim': 'fire', 'lastShotAnim': 'fire',
        'adsFireAnim': 'ads_fire', 'adsLastShotAnim': 'ads_fire',
        'rechamberAnim': 'rechamber', 'adsRechamberAnim': 'ads_rechamber',
        'reloadAnim': 'reload_loop', 'reloadStartAnim': 'reload_start', 'reloadEndAnim': 'reload_end',
        'reloadEmptyAnim': 'reload_loop',
        'raiseAnim': 'pullout', 'emptyRaiseAnim': 'pullout_empty',
        'dropAnim': 'putaway', 'emptyDropAnim': 'putaway',
        'firstRaiseAnim': 'first_time_pullout', 'flourishAnim': 'first_time_pullout',
        'quickRaiseAnim': 'pullout_quick', 'quickDropAnim': 'putaway_quick',
        'sprintInAnim': 'sprint_in', 'sprintLoopAnim': 'sprint_loop', 'sprintOutAnim': 'sprint_out',
        'crawlInAnim': 'crawl_in', 'crawlForwardAnim': 'crawl_forward',
        'crawlBackAnim': 'crawl_back', 'crawlRightAnim': 'crawl_right',
        'crawlLeftAnim': 'crawl_left', 'crawlOutAnim': 'crawl_out',
        'crawlEmptyInAnim': 'crawl_in', 'crawlEmptyForwardAnim': 'crawl_forward',
        'crawlEmptyBackAnim': 'crawl_back', 'crawlEmptyRightAnim': 'crawl_right',
        'crawlEmptyLeftAnim': 'crawl_left', 'crawlEmptyOutAnim': 'crawl_out',
        'adsUpAnim': 'ads_up', 'adsDownAnim': 'ads_down',
        'dtp_in': 'idle', 'dtp_loop': 'idle', 'dtp_out': 'idle',
    },

    mw3_weapon='iw5_1887_mp',
    times=['adsReloadTransTime', 'adsTransInTime', 'adsTransOutTime',
           'raiseTime', 'dropTime', 'emptyRaiseTime', 'emptyDropTime',
           'firstRaiseTime', 'quickRaiseTime', 'quickDropTime',
           'reloadTime', 'reloadStartTime', 'reloadEndTime', 'reloadAddTime', 'reloadStartAddTime',
           'rechamberTime', 'rechamberBoltTime',
           'sprintInTime', 'sprintLoopTime', 'sprintOutTime'],
    extra={'reloadQuickTime': 'reloadTime',
           'reloadQuickEmptyTime': 'reloadTime',
           'reloadQuickAddTime': 'reloadAddTime',
           'reloadEmptyTime': 'reloadTime',
           'reloadEmptyAddTime': 'reloadAddTime'},
    displayname='Model 1887 (MW3)',
    stats=True,
    fields={'sprintLoopTime': '0.869', 'hideTags': '',
            'rechamberTime': '1.0', 'rechamberBoltTime': '0',
            'altRaiseAnim': '', 'altDropAnim': '',
            'viewShellEjectEffect': 'weapon/shellejects/fx_shotgun',
            'worldShellEjectEffect': 'weapon/shellejects/fx_shotgun'},

    world='t6_wpn_shotty_1887_mw3_world',
    world_mag=None,
    world_tpl='t6_wpn_shotty_870mcs_world',
    world_mag_tpl=None,
    world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_model1887_lod%d.xmodel_export' % i)
                  for i in range(3)],
    world_shift=(-10.401, 0.0, -1.593),
    mw3_world_flash=(19.042, 0.0, 0.967),
    stock_world_flash=(12.117, 0.0, -0.8918),
    stock_view_rail=3.387,
    stock_world_rail=0.21,

    gun='mw3_1887',
    stock_gun='870mcs',
    stock_statstable_atts=SHOTGUN_1887_ATTS,
    statstable_key='94',
    optic_keys=set(),
    # --- fine-partitioned camo (A = white marble / primary pattern, B = dark gold / secondary solid) ---
    camo_partition=dict(
        asset='camo_mw3_1887',
        base_camo='camo_870mcs',
        mat_a='mc/mtl_t6_wpn_shotty_1887_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_shotty_1887_mw3_camo2',
        a_shells=[0, 3, 16],
        b_shells=[i for i in range(24) if i not in (0, 3, 16)],
    ),
)

MAKE_SCENE = {
    '1887': dict(
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_model_1887_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3_ROOT, 'xanim'),
        prefix='viewmodel_model1887_',
        anims=['idle', 'fire', 'ads_fire', 'rechamber', 'ads_rechamber',
               'reload_start', 'reload_loop', 'reload_end',
               'pullout', 'pullout_empty', 'first_time_pullout', 'pullout_quick',
               'putaway', 'putaway_quick',
               'sprint_in', 'sprint_loop', 'sprint_out', 'ads_up', 'ads_down'],
    ),
}

PACK_ANIMS = {
    '1887': dict(
        out_prefix='viewmodel_1887mw3_',
        bo2_ref='viewmodel_hk416_idle',
        extra_bones=['j_action', 'j_ammo_01', 'j_ammo_02', 'j_ring', 'j_hammer', 'tag_flash'],
        slow={'sprint_loop': 1.5, 'fire': 0.625, 'ads_fire': 0.625},
        notes='sounds.GUNS["1887"]["notes"]',
    ),
}

BO2_ONLY = {
    '1887': dict(
        stock_gun='hk416',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_ar_hk416_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        hand_delta=[],
        limit_reach=[],
        reuse={},
    ),
}

ATTACH_ANIMS = {
    '1887': dict(
        stock_gun='870mcs',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_shotty_870mcs_view_lod0.glb'),
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_model_1887_lod0.xmodel_export'),
        mw3_flash=(29.443, 0.0, 2.56),
        stock_flash=(24.5624, 0.0, 2.6063),
        optic_shift=(0.0, 0.0, 0.0),
        laser=(12.0, -0.82, 2.5),
        optics={},
        grip=[],
        stock_select_fire=False,
        sf_anim_fix=False,
    ),
}
