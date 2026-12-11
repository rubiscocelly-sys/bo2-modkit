"""MW3 M60E4 (iw5_m60_mp) -> BO2 (weapon mw3_m60_mp, statstable key 79, mod mp_m60_mw3)."""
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

GUNS['m60'] = dict(
    mod='mp_m60_mw3',
    weapon='mw3_m60_mp',

    model=os.path.join(MW3_ROOT, r'model_export\viewmodel_m60_iw5_lod0.xmodel_export'),
    view='t6_wpn_lmg_m60_mw3_view',
    mag=None,
    view_tpl='t6_wpn_lmg_lsat_view',
    mag_tpl=None,

    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_lmg_lsat_camo1.json'),
    material='mc/mtl_t6_wpn_lmg_m60_mw3',
    images={'colorMap': ('weapon_m60_iw5_col', 'weapon_m60_mw3_col'),
            'normalMap': ('weapon_m60_iw5_nml', 'weapon_m60_mw3_nml'),
            'specularMap': ('~weapon_m60_iw5_spc-rgb&weapo~16f2b585', 'weapon_m60_mw3_spc')},
    extra_materials=[
        dict(material='mc/mtl_t6_wpn_mw3_m60_bipod',
             images={'colorMap': ('weapon_m60_iw5_bipod_col', 'weapon_m60_bipod_mw3_col'),
                     'normalMap': ('weapon_m60_iw5_bipod_nml', 'weapon_m60_bipod_mw3_nml'),
                     'specularMap': ('~weapon_m60_iw5_bipod_spc-rgb~b8de93c2', 'weapon_m60_bipod_mw3_spc')}),
        dict(material='mc/mtl_t6_wpn_mw3_mg_bullet',
             images={'colorMap': ('weapon_mg_bullet_col', 'weapon_mg_bullet_mw3_col'),
                     'normalMap': ('weapon_mg_bullet_nml', 'weapon_mg_bullet_mw3_nml'),
                     'specularMap': ('~weapon_mg_bullet_spc-rgb&wea~f4598e7e', 'weapon_mg_bullet_mw3_spc')}),
    ],
    material_map={
        'mc/mtl_weapon_m60_iw5_bipod': 'mc/mtl_t6_wpn_mw3_m60_bipod',
        'mc/mtl_weapon_mg_bullet': 'mc/mtl_t6_wpn_mw3_mg_bullet',
    },

    drop_bones=[],
    rename={'tag_sight_on': 'tag_sights_on'},

    anim_prefix='viewmodel_m60mw3_',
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

    mw3_weapon='iw5_m60_mp',
    times=['adsReloadTransTime', 'adsTransInTime', 'adsTransOutTime',
           'raiseTime', 'dropTime', 'emptyRaiseTime', 'emptyDropTime',
           'firstRaiseTime', 'quickRaiseTime', 'quickDropTime',
           'reloadTime', 'reloadEmptyTime', 'reloadAddTime',
           'sprintInTime', 'sprintLoopTime', 'sprintOutTime'],
    extra={'reloadQuickTime': 'reloadTime',
           'reloadQuickEmptyTime': 'reloadEmptyTime',
           'reloadQuickAddTime': 'reloadAddTime',
           'reloadEmptyAddTime': 'reloadAddTime'},
    displayname='M60E4 (MW3)',
    stats=True,
    fields={'sprintLoopTime': '1.02', 'hideTags': '',
            'adsViewKickCenterDuckedScale': '1.5', 'adsViewKickCenterProneScale': '1.9',
            'altRaiseAnim': '', 'altDropAnim': '',
            'viewShellEjectEffect': 'weapon/shellejects/fx_saw',
            'worldShellEjectEffect': 'weapon/shellejects/fx_saw'},

    world='t6_wpn_lmg_m60_mw3_world',
    world_mag=None,
    world_tpl='t6_wpn_lmg_lsat_world',
    world_mag_tpl=None,
    world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_m60_iw5_lod%d.xmodel_export' % i)
                  for i in range(3)],
    world_shift=(-7.5546, 0.0, -1.8136),   # wm tag_red_dot (-9.9668, 3.1003) - vm (-2.4122, 4.9139)
    mw3_world_flash=(16.678, 0.0, 0.6596),
    stock_world_flash=(13.3761, 0.0, 0.3794),
    stock_view_rail=4.767,
    stock_world_rail=1.558,

    gun='mw3_m60',
    stock_gun='lsat',
    stock_statstable_atts=LSAT_STOCK_STATSTABLE_ATTS,
    statstable_key='79',
    optic_keys={'reflex', 'acog', 'holo', 'rangefinder', 'ir', 'vzoom', 'dualoptic'},

    grip_view='t6_attach_grip_m60_mw3_view',
    grip_world='t6_attach_grip_m60_mw3_world',
    grip_view_model=os.path.join(MW3_ROOT, r'model_export\viewmodel_remington_foregrip_lod0.xmodel_export'),
    grip_world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_remington_foregrip_lod%d.xmodel_export' % i)
                       for i in range(3)],
    grip_material='mc/mtl_t6_attach_grip_m60_mw3',
    grip_images={'colorMap': 'weapon_remington_foregrip_col',
                 'normalMap': 'weapon_remington_foregrip_nml',
                 'specularMap': '~weapon_remington_foregrip_co~af898b21'},
    tag_foregrip=(12.5243, 0.0, 0.95),
    world_tag_foregrip=(3.2145, -0.0001, 0.85),
    camo_partition=dict(
        asset='camo_mw3_m60',
        base_camo='camo_lsat',
        mat_a='mc/mtl_t6_wpn_lmg_m60_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_lmg_m60_mw3_camo2',
        a_shells=[0, 4, 8, 15, 17, 35, 48, 65, 80],
        b_shells=[i for i in range(112) if i not in (
            0, 4, 8, 15, 17, 35, 48, 65, 80,
            1, 44, 45, 46, 47, 76, 77, 89, 90, 91, 92, 93, 94, 95, 96, 106, 107, 108, 109,
            50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63,
        )],
    ),
)

MAKE_SCENE = {
    'm60': dict(
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_m60_iw5_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3_ROOT, 'xanim'),
        prefix='viewmodel_m60_',
        anims=['idle', 'fire', 'ads_fire', 'reload', 'pullout', 'putaway',
               'sprint_in', 'sprint_loop', 'sprint_out', 'ads_up', 'ads_down',
               'grip_idle', 'grip_fire', 'grip_ads_fire', 'grip_reload', 'grip_pullout', 'grip_putaway',
               'grip_sprint_in', 'grip_sprint_loop', 'grip_sprint_out', 'grip_ads_up', 'grip_ads_down'],
    ),
}

PACK_ANIMS = {
    'm60': dict(
        out_prefix='viewmodel_m60mw3_',
        bo2_ref='viewmodel_lsat_idle',
        extra_bones=['j_bullets0', 'j_bullets1', 'j_bullets10', 'j_bullets11', 'j_bullets12', 'j_bullets13',
                     'j_bullets2', 'j_bullets3', 'j_bullets4', 'j_bullets5', 'j_bullets6',
                     'j_bullets7', 'j_bullets8', 'j_bullets9', 'j_handle', 'j_lid',
                     'j_pod_left', 'j_pod_right', 'j_reload_cover', 'tag_brass', 'tag_magnifier'],
        slow={'sprint_loop': 1.5, 'grip_sprint_loop': 1.5},
        notes='sounds.GUNS["m60"]["notes"]',
    ),
}

BO2_ONLY = {
    'm60': dict(
        stock_gun='hk416',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_ar_hk416_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        grip_transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        hand_delta=[],
        limit_reach=[],
        reuse={'pullout_quick': 'pullout', 'putaway_quick': 'putaway',
               'first_time_pullout': 'pullout', 'reload_empty': 'reload',
               'grip_pullout_quick': 'grip_pullout', 'grip_putaway_quick': 'grip_putaway',
               'grip_first_time_pullout': 'grip_pullout', 'grip_reload_empty': 'grip_reload'},
    ),
}

ATTACH_ANIMS = {
    'm60': dict(
        stock_gun='lsat',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_lmg_lsat_view_lod0.glb'),
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_m60_iw5_lod0.xmodel_export'),
        mw3_flash=(26.4101, 0.0, 2.7086),
        stock_flash=(28.8884, 0.0, 3.3234),
        optic_shift=(-1.052, 0.0, 0.147),
        laser=(12.5, -1.7, 2.5),
        optics={'reflex': 'reflex', 'acog': 'acog', 'holo': 'eotech',
                'rangefinder': 'rangefinder', 'ir': 'ir', 'vzoom': 'vzoom',
                'dualoptic': ('rmr_top', 'rmr_bottom')},
        transfer=['rmr_alt_raise_ads_up', 'rmr_alt_raise_ads_down'],
        grip=[],
        grip_offset=(12.5243, 0.0, 0.95),
        grip_model=os.path.join(MW3_ROOT, r'model_export\viewmodel_remington_foregrip_lod0.xmodel_export'),
    ),
}
