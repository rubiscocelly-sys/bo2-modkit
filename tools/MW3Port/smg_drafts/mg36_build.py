"""MW3 MG36 (iw5_mg36_mp) -> BO2 (weapon mw3_mg36_mp, statstable key 80, mod mp_mg36_mw3)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import paths

GAME = paths.GAME
MW3_ROOT = os.path.join(GAME, '素材', 'iw5')
REF = os.path.join(paths.MW3_REF, 'acr_model_swap')
ANIMFORGE = os.path.join(paths.TOOLS, 'AnimForge')

LSAT_STOCK_STATSTABLE_ATTS = (
    'holo grip fmj reflex fastads_lmg rangefinder stalker_lmg acog '
    'steadyaim_sniper silencer vzoom_lmg extclip dualoptic rf ir_lmg'
)

GUNS = {}

GUNS['mg36'] = dict(
    mod='mp_mg36_mw3',
    weapon='mw3_mg36_mp',

    model=os.path.join(MW3_ROOT, r'model_export\viewmodel_mg36_lod0.xmodel_export'),
    view='t6_wpn_lmg_mg36_mw3_view',
    mag=None,
    view_tpl='t6_wpn_lmg_lsat_view',
    mag_tpl=None,

    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_lmg_lsat_camo1.json'),
    material='mc/mtl_t6_wpn_lmg_mg36_mw3',
    images={'colorMap': ('weapon_mg36_col', 'weapon_mg36_mw3_col'),
            'normalMap': ('weapon_mg36_nml', 'weapon_mg36_mw3_nml'),
            'specularMap': ('~weapon_mg36_spc-rgb&weapon_m~fb99f5da', 'weapon_mg36_mw3_spc')},
    extra_materials=[
        dict(material='mc/mtl_t6_wpn_mw3_m60_bipod',
             images={'colorMap': ('weapon_m60_iw5_bipod_col', 'weapon_m60_bipod_mw3_col'),
                     'normalMap': ('weapon_m60_iw5_bipod_nml', 'weapon_m60_bipod_mw3_nml'),
                     'specularMap': ('~weapon_m60_iw5_bipod_spc-rgb~b8de93c2', 'weapon_m60_bipod_mw3_spc')}),
        dict(material='mc/mtl_t6_wpn_mw3_sa80_drum',
             images={'colorMap': ('weapon_sa80_iw5_drum_col', 'weapon_sa80_drum_mw3_col'),
                     'normalMap': ('weapon_sa80_iw5_drum_nml', 'weapon_sa80_drum_mw3_nml'),
                     'specularMap': ('~weapon_sa80_iw5_drum_spc-rgb~35478a8f', 'weapon_sa80_drum_mw3_spc')}),
    ],
    material_map={
        'mc/mtl_weapon_m60_iw5_bipod': 'mc/mtl_t6_wpn_mw3_m60_bipod',
        'mc/mtl_weapon_sa80_iw5_drum': 'mc/mtl_t6_wpn_mw3_sa80_drum',
    },

    drop_bones=['tag_sight_off'],
    rename={'tag_sight_on': 'tag_sights_on'},

    anim_prefix='viewmodel_mg36mw3_',
    anims={
        'idleAnim': 'idle', 'emptyIdleAnim': 'idle',
        'fireAnim': 'fire', 'lastShotAnim': 'fire',
        'adsFireAnim': 'ads_fire', 'adsLastShotAnim': 'ads_fire',
        'reloadAnim': 'reload', 'reloadEmptyAnim': 'reload_empty',
        'raiseAnim': 'pullout', 'emptyRaiseAnim': 'pullout',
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

    mw3_weapon='iw5_mg36_mp',
    times=['adsReloadTransTime', 'adsTransInTime', 'adsTransOutTime',
           'raiseTime', 'dropTime', 'emptyRaiseTime', 'emptyDropTime',
           'firstRaiseTime', 'quickRaiseTime', 'quickDropTime',
           'reloadTime', 'reloadEmptyTime', 'reloadAddTime',
           'sprintInTime', 'sprintLoopTime', 'sprintOutTime'],
    extra={'reloadQuickTime': 'reloadTime',
           'reloadQuickEmptyTime': 'reloadEmptyTime',
           'reloadQuickAddTime': 'reloadAddTime',
           'reloadEmptyAddTime': 'reloadAddTime'},
    displayname='MG36 (MW3)',
    stats=True,
    fields={'sprintLoopTime': '1.02', 'hideTags': '',
            'adsViewKickCenterDuckedScale': '1.5', 'adsViewKickCenterProneScale': '1.9',
            'altRaiseAnim': '', 'altDropAnim': '',
            'reloadAddTime': '2.9', 'reloadEmptyAddTime': '2.9',
            'reloadQuickAddTime': '2.9',
            'viewShellEjectEffect': 'weapon/shellejects/fx_rifle',
            'worldShellEjectEffect': 'weapon/shellejects/fx_rifle'},

    world='t6_wpn_lmg_mg36_mw3_world',
    world_mag=None,
    world_tpl='t6_wpn_lmg_lsat_world',
    world_mag_tpl=None,
    world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_mg36_lod%d.xmodel_export' % i)
                  for i in range(3)],
    world_shift=(-8.3728, 0.0, -0.5616),   # wm tag_red_dot (-4.4184, 2.1208) - vm (3.9544, 2.6824)
    mw3_world_flash=(18.4161, 0.0, -0.4716),
    stock_world_flash=(13.3761, 0.0, 0.3794),
    stock_view_rail=4.767,
    stock_world_rail=1.558,

    gun='mw3_mg36',
    stock_gun='lsat',
    stock_statstable_atts=LSAT_STOCK_STATSTABLE_ATTS,
    statstable_key='80',
    optic_keys={'reflex', 'acog', 'holo', 'rangefinder', 'ir', 'vzoom', 'dualoptic'},

    grip_view='t6_attach_grip_mg36_mw3_view',
    grip_world='t6_attach_grip_mg36_mw3_world',
    grip_view_model=os.path.join(MW3_ROOT, r'model_export\viewmodel_remington_foregrip_lod0.xmodel_export'),
    grip_world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_remington_foregrip_lod%d.xmodel_export' % i)
                       for i in range(3)],
    grip_material='mc/mtl_t6_attach_grip_mg36_mw3',
    grip_images={'colorMap': 'weapon_remington_foregrip_col',
                 'normalMap': 'weapon_remington_foregrip_nml',
                 'specularMap': '~weapon_remington_foregrip_co~af898b21'},
    tag_foregrip=(12.9762, 0.0, -0.7532),
    world_tag_foregrip=(3.2145, -0.0001, -1.6024),
    camo_partition=dict(
        asset='camo_mw3_mg36',
        base_camo='camo_lsat',
        mat_a='mc/mtl_t6_wpn_lmg_mg36_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_lmg_mg36_mw3_camo2',
        a_shells=[0],
        b_shells=[i for i in range(78) if i not in (
            0,
            2, 21, 22, 23, 24, 33, 34, 43, 44, 45, 46, 47, 48, 49, 50, 57, 58, 59, 60,
        )],
        b_tri_fn=lambda c: (
            (c[2] < -1.55 and -3.8 < c[0] < 2.2)
            or (
                0.85 < c[2] < 1.31 and c[1] > 0.35 and (
                    13.90 < c[0] < 14.90 or 15.18 < c[0] < 16.13
                    or 16.38 < c[0] < 17.34 or 17.60 < c[0] < 18.58
                )
            )
        ),
    ),
)

MAKE_SCENE = {
    'mg36': dict(
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_mg36_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3_ROOT, 'xanim'),
        prefix='viewmodel_mg36_',
        anims=['idle', 'fire', 'ads_fire', 'reload', 'reload_empty', 'pullout', 'putaway',
               'sprint_in', 'sprint_loop', 'sprint_out', 'ads_up', 'ads_down',
               'grip_idle', 'grip_fire', 'grip_ads_fire', 'grip_reload', 'grip_reload_empty',
               'grip_pullout', 'grip_putaway', 'grip_sprint_in', 'grip_sprint_loop', 'grip_sprint_out'],
        alias={'ads_fire': 'fire_ads', 'grip_ads_fire': 'grip_fire_ads'},
    ),
}

PACK_ANIMS = {
    'mg36': dict(
        out_prefix='viewmodel_mg36mw3_',
        bo2_ref='viewmodel_lsat_idle',
        extra_bones=['j_bipod_le', 'j_bipod_ri', 'j_bipods', 'j_reload', 'j_reload_end', 'tag_brass'],
        slow={'sprint_loop': 1.5, 'grip_sprint_loop': 1.5},
        notes='sounds.GUNS["mg36"]["notes"]',
    ),
}

BO2_ONLY = {
    'mg36': dict(
        stock_gun='hk416',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_ar_hk416_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        grip_transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        hand_delta=[],
        limit_reach=[],
        reuse={'pullout_quick': 'pullout', 'putaway_quick': 'putaway',
               'first_time_pullout': 'pullout',
               'grip_pullout_quick': 'grip_pullout', 'grip_putaway_quick': 'grip_putaway',
               'grip_first_time_pullout': 'grip_pullout'},
    ),
}

ATTACH_ANIMS = {
    'mg36': dict(
        stock_gun='lsat',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_lmg_lsat_view_lod0.glb'),
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_mg36_lod0.xmodel_export'),
        mw3_flash=(29.2932, 0.0, 0.0),
        stock_flash=(28.8884, 0.0, 3.3234),
        optic_shift=(5.314, 0.0, -2.085),
        laser=(13.0, -1.2, 0.2),
        optics={'reflex': 'reflex', 'acog': 'acog', 'holo': 'eotech',
                'rangefinder': 'rangefinder', 'ir': 'ir', 'vzoom': 'vzoom',
                'dualoptic': ('rmr_top', 'rmr_bottom')},
        transfer=['rmr_alt_raise_ads_up', 'rmr_alt_raise_ads_down'],
        grip=[],
        grip_model=os.path.join(MW3_ROOT, r'model_export\viewmodel_remington_foregrip_lod0.xmodel_export'),
    ),
}
