"""MW3 Striker (iw5_striker_mp) -> BO2 (weapon mw3_striker_mp, statstable key 98, mod mp_striker_mw3)."""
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

GUNS['striker'] = dict(
    mod='mp_striker_mw3',
    weapon='mw3_striker_mp',

    model=os.path.join(MW3_ROOT, r'model_export\viewmodel_striker_iw5_lod0.xmodel_export'),
    view='t6_wpn_shotty_striker_mw3_view',
    mag=None,
    view_tpl='t6_wpn_shotty_870mcs_view',
    mag_tpl=None,

    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_ar_hk416.json'),
    material='mc/mtl_t6_wpn_shotty_striker_mw3',
    images={'colorMap': ('weapon_striker_iw5_col', 'weapon_striker_mw3_col'),
            'normalMap': ('weapon_striker_iw5_nml', 'weapon_striker_mw3_nml'),
            'specularMap': ('~weapon_striker_iw5_spc-rgb&w~7e950715', 'weapon_striker_mw3_spc')},
    extra_materials=[
        dict(material='mc/mtl_t6_wpn_mw3_striker_spas',
             images={'colorMap': ('weapon_spas12_col', 'weapon_spas12_mw3_col'),
                     'normalMap': ('weapon_spas12_nrml', 'weapon_spas12_mw3_nml'),
                     'specularMap': ('~weapon_spas12_spec-rgb&weapo~b7ce92f9', 'weapon_spas12_mw3_spc')}),
    ],
    material_map={
        'mc/mtl_weapon_spas12': 'mc/mtl_t6_wpn_mw3_striker_spas',
    },

    drop_bones=[],
    rename={'tag_sight_on': 'tag_sights'},

    anim_prefix='viewmodel_strikermw3_',
    anims={
        'idleAnim': 'idle', 'emptyIdleAnim': 'idle',
        'fireAnim': 'fire', 'lastShotAnim': 'fire',
        'adsFireAnim': 'fire_ads', 'adsLastShotAnim': 'fire_ads',
        'reloadAnim': 'reload_loop', 'reloadStartAnim': 'reload_intro', 'reloadEndAnim': 'reload_out',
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

    mw3_weapon='iw5_striker_mp',
    times=['adsReloadTransTime', 'adsTransInTime', 'adsTransOutTime',
           'raiseTime', 'dropTime', 'emptyRaiseTime', 'emptyDropTime',
           'firstRaiseTime', 'quickRaiseTime', 'quickDropTime',
           'reloadTime', 'reloadStartTime', 'reloadEndTime', 'reloadAddTime', 'reloadStartAddTime',
           'sprintInTime', 'sprintLoopTime', 'sprintOutTime'],
    extra={'reloadQuickTime': 'reloadTime',
           'reloadQuickEmptyTime': 'reloadTime',
           'reloadQuickAddTime': 'reloadAddTime',
           'reloadEmptyTime': 'reloadTime',
           'reloadEmptyAddTime': 'reloadAddTime'},
    displayname='Striker (MW3)',
    stats=True,
    fields={'sprintLoopTime': '0.869', 'hideTags': '',
            'boltAction': '0', 'rechamberTime': '0', 'rechamberBoltTime': '0',
            'rechamberAnim': '', 'adsRechamberAnim': '',
            'altRaiseAnim': '', 'altDropAnim': '',
            'viewShellEjectEffect': 'weapon/shellejects/fx_shotgun',
            'worldShellEjectEffect': 'weapon/shellejects/fx_shotgun'},

    world='t6_wpn_shotty_striker_mw3_world',
    world_mag=None,
    world_tpl='t6_wpn_shotty_870mcs_world',
    world_mag_tpl=None,
    world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_striker_iw5_lod%d.xmodel_export' % i)
                  for i in range(3)],
    world_shift=(-11.023, 0.0, -0.647),
    mw3_world_flash=(14.494, 0.0, -0.425),
    stock_world_flash=(12.117, 0.0, -0.8918),
    stock_view_rail=3.387,
    stock_world_rail=0.21,

    gun='mw3_striker',
    stock_gun='870mcs',
    stock_statstable_atts=SHOTGUN_870_ATTS,
    statstable_key='98',
    optic_keys={'reflex', 'mms'},
    # --- fine-partitioned camo (A = white marble / primary pattern, B = dark gold / secondary solid) ---
    camo_partition=dict(
        asset='camo_mw3_striker',
        base_camo='camo_870mcs',
        mat_a='mc/mtl_t6_wpn_shotty_striker_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_shotty_striker_mw3_camo2',
        a_shells=[1, 2, 7],
        b_shells=[i for i in range(44) if i not in (1, 2, 7)],
        b_tri_fn=lambda c: (c[2] < -1.0 and -4.0 < c[0] < 0.3),
    ),
)

MAKE_SCENE = {
    'striker': dict(
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_striker_iw5_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3_ROOT, 'xanim'),
        prefix='viewmodel_striker_',
        anims=['idle', 'fire', 'fire_ads',
               'reload_intro', 'reload_loop', 'reload_out',
               'pullout', 'pullout_quick', 'putaway', 'putaway_quick',
               'sprint_in', 'sprint_loop', 'sprint_out', 'ads_up', 'ads_down'],
    ),
}

PACK_ANIMS = {
    'striker': dict(
        out_prefix='viewmodel_strikermw3_',
        bo2_ref='viewmodel_hk416_idle',
        extra_bones=['j_ammo', 'j_ammo_cover',
                     'j_back_ring_01', 'j_back_ring_02', 'j_back_ring_03', 'j_button',
                     'j_front_ring_01', 'j_front_ring_02', 'j_front_ring_03',
                     'j_reload', 'tag_flash'],
        slow={'sprint_loop': 1.5},
        notes='sounds.GUNS["striker"]["notes"]',
    ),
}

BO2_ONLY = {
    'striker': dict(
        stock_gun='hk416',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_ar_hk416_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        hand_delta=[],
        limit_reach=[],
        reuse={},
    ),
}

ATTACH_ANIMS = {
    'striker': dict(
        stock_gun='870mcs',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_shotty_870mcs_view_lod0.glb'),
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_striker_iw5_lod0.xmodel_export'),
        mw3_flash=(22.981, 0.0, 0.574),
        stock_flash=(24.5624, 0.0, 2.6063),
        optic_shift=(-1.020, 0.0, -0.988),
        laser=(12.0, -1.5, 1.5),
        optics={'reflex': 'reflex', 'mms': 'mms'},
        grip=[],
        stock_select_fire=False,
        sf_anim_fix=False,
    ),
}
