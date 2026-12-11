"""MW3 SPAS-12 (iw5_spas12_mp) -> BO2 (weapon mw3_spas12_mp, statstable key 97, mod mp_spas12_mw3)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import paths

GAME = paths.GAME
MW3_ROOT = os.path.join(GAME, '素材', 'iw5')
REF = os.path.join(paths.MW3_REF, 'acr_model_swap')
ANIMFORGE = os.path.join(paths.TOOLS, 'AnimForge')

SHOTGUN_870_ATTS = (
    'reflex extbarrel dualclip_segmented steadyaim stalker silencer_shotgun extclip_sniper fastads mms'
)

GUNS = {}

GUNS['spas12'] = dict(
    mod='mp_spas12_mw3',
    weapon='mw3_spas12_mp',

    model=os.path.join(MW3_ROOT, r'model_export\viewmodel_spas12_iw5_lod0.xmodel_export'),
    view='t6_wpn_shotty_spas12_mw3_view',
    mag=None,
    view_tpl='t6_wpn_shotty_870mcs_view',
    mag_tpl=None,

    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_ar_hk416.json'),
    material='mc/mtl_t6_wpn_shotty_spas12_mw3',
    images={'colorMap': ('weapon_spas12_col', 'weapon_spas12_mw3_col'),
            'normalMap': ('weapon_spas12_nrml', 'weapon_spas12_mw3_nml'),
            'specularMap': ('~weapon_spas12_spec-rgb&weapo~b7ce92f9', 'weapon_spas12_mw3_spc')},
    extra_materials=[
        dict(material='mc/mtl_t6_wpn_mw3_spas12_iw5',
             images={'colorMap': ('spas_12_iw5_col', 'weapon_spas12_iw5_mw3_col'),
                     'normalMap': ('spas_12_iw5_nml', 'weapon_spas12_iw5_mw3_nml'),
                     'specularMap': ('~spas_12_iw5_spc-rgb&spas_12_~93015a58', 'weapon_spas12_iw5_mw3_spc')}),
        dict(material='mc/mtl_t6_wpn_mw3_spas12_ris',
             images={'colorMap': ('weapon_ris_mount_a_col', 'weapon_spas12_ris_mw3_col'),
                     'normalMap': ('weapon_ris_mount_a_nml', 'weapon_spas12_ris_mw3_nml'),
                     'specularMap': ('~weapon_ris_mount_a_spc-rgb&w~f81d5757', 'weapon_spas12_ris_mw3_spc')}),
        dict(material='mc/mtl_t6_wpn_mw3_spas12_sight',
             images={'colorMap': ('spas_12_iw5_col', 'weapon_spas12_iw5_mw3_col'),
                     'normalMap': ('spas_12_iw5_nml', 'weapon_spas12_iw5_mw3_nml'),
                     'specularMap': ('~spas_12_iw5_spc-rgb&spas_12_~93015a58', 'weapon_spas12_iw5_mw3_spc')}),
    ],
    material_map={
        'mc/mtl_weapon_spas_12_iw5': 'mc/mtl_t6_wpn_mw3_spas12_iw5',
        'mc/mtl_weapon_ris_mount_a': 'mc/mtl_t6_wpn_mw3_spas12_ris',
        'mc/mtl_weapon_spas_12_iron_sight_iw5': 'mc/mtl_t6_wpn_mw3_spas12_sight',
    },

    drop_bones=[],
    rename={'tag_sight_on': 'tag_sights'},

    anim_prefix='viewmodel_spas12mw3_',
    anims={
        'idleAnim': 'idle', 'emptyIdleAnim': 'idle',
        'fireAnim': 'fire', 'lastShotAnim': 'fire',
        'adsFireAnim': 'ads_fire', 'adsLastShotAnim': 'ads_fire',
        'rechamberAnim': 'rechamber', 'adsRechamberAnim': 'ads_rechamber',
        'reloadAnim': 'reload_loop', 'reloadStartAnim': 'reload_in', 'reloadEndAnim': 'reload_out',
        'reloadEmptyAnim': 'reload_loop',
        'raiseAnim': 'pullout', 'emptyRaiseAnim': 'pullout',
        'dropAnim': 'putaway', 'emptyDropAnim': 'putaway',
        'firstRaiseAnim': 'pullout', 'flourishAnim': 'pullout',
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

    mw3_weapon='iw5_spas12_mp',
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
    displayname='SPAS-12 (MW3)',
    stats=True,
    fields={'sprintLoopTime': '0.869', 'hideTags': '',
            'fireTime': '0.34', 'rechamberTime': '0.65', 'rechamberBoltTime': '0',
            'altRaiseAnim': '', 'altDropAnim': '',
            'viewShellEjectEffect': 'weapon/shellejects/fx_shotgun',
            'worldShellEjectEffect': 'weapon/shellejects/fx_shotgun'},

    world='t6_wpn_shotty_spas12_mw3_world',
    world_mag=None,
    world_tpl='t6_wpn_shotty_870mcs_world',
    world_mag_tpl=None,
    world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_spas12_iw5_lod%d.xmodel_export' % i)
                  for i in range(3)],
    world_shift=(-9.621, 0.0, -2.309),
    mw3_world_flash=(15.759, 0.0, -0.546),
    stock_world_flash=(12.117, 0.0, -0.8918),
    stock_view_rail=3.387,
    stock_world_rail=0.21,

    gun='mw3_spas12',
    stock_gun='870mcs',
    stock_statstable_atts=SHOTGUN_870_ATTS,
    statstable_key='97',
    optic_keys={'reflex', 'mms'},
    # --- fine-partitioned camo (A = white marble / primary pattern, B = dark gold / secondary solid) ---
    camo_partition=dict(
        asset='camo_mw3_spas12',
        base_camo='camo_870mcs',
        mat_a='mc/mtl_t6_wpn_shotty_spas12_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_shotty_spas12_mw3_camo2',
        a_shells=[0, 9],
        b_shells=[i for i in range(29) if i not in (0, 9)],
        # body uses mtl_weapon_spas_12_iw5 (own textures) -> partitioned via scope camo slots 3/4
        alt_src_mat='mc/mtl_weapon_spas_12_iw5',
        scope_base_mat='mc/mtl_t6_wpn_mw3_spas12_iw5',
        scope_mat_a='mc/mtl_t6_wpn_mw3_spas12_iw5_camo1',
        scope_mat_b='mc/mtl_t6_wpn_mw3_spas12_iw5_camo2',
    ),
)

MAKE_SCENE = {
    'spas12': dict(
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_spas12_iw5_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3_ROOT, 'xanim'),
        prefix='viewmodel_spas12_',
        anims=['idle', 'fire', 'ads_fire', 'rechamber', 'ads_rechamber',
               'reload_in', 'reload_loop', 'reload_out',
               'pullout', 'pullout_quick', 'putaway', 'putaway_quick',
               'sprint_in', 'sprint_loop', 'sprint_out', 'ads_up', 'ads_down'],
    ),
}

PACK_ANIMS = {
    'spas12': dict(
        out_prefix='viewmodel_spas12mw3_',
        bo2_ref='viewmodel_hk416_idle',
        extra_bones=['j_handle', 'j_pump', 'j_reload', 'j_reload_plate',
                     'j_ring_start', 'j_ring_end', 'j_stock', 'tag_clip', 'tag_flash'],
        slow={'sprint_loop': 1.5, 'fire': 0.833, 'ads_fire': 0.833},
        notes='sounds.GUNS["spas12"]["notes"]',
    ),
}

BO2_ONLY = {
    'spas12': dict(
        stock_gun='hk416',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_ar_hk416_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        hand_delta=[],
        limit_reach=[],
        reuse={},
    ),
}

ATTACH_ANIMS = {
    'spas12': dict(
        stock_gun='870mcs',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_shotty_870mcs_view_lod0.glb'),
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_spas12_iw5_lod0.xmodel_export'),
        mw3_flash=(23.556, 0.0, 1.325),
        stock_flash=(24.5624, 0.0, 2.6063),
        optic_shift=(-1.578, 0.0, -0.912),
        laser=(12.0, -1.5, 1.5),
        optics={'reflex': 'reflex', 'mms': 'mms'},
        grip=[],
        stock_select_fire=False,
        sf_anim_fix=False,
    ),
}
