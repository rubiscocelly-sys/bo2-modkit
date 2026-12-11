"""MW3 L86 LSW (iw5_sa80_mp) -> BO2 (weapon mw3_sa80_mp, statstable key 87, mod mp_sa80_mw3)."""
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

GUNS['sa80'] = dict(
    mod='mp_sa80_mw3',
    weapon='mw3_sa80_mp',

    model=os.path.join(MW3_ROOT, r'model_export\viewmodel_sa80_iw5_lod0.xmodel_export'),
    view='t6_wpn_lmg_sa80_mw3_view',
    mag=None,
    view_tpl='t6_wpn_lmg_lsat_view',
    mag_tpl=None,

    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_lmg_lsat_camo1.json'),
    material='mc/mtl_t6_wpn_lmg_sa80_mw3',
    images={'colorMap': ('weapon_sa80_iw5_col', 'weapon_sa80_mw3_col'),
            'normalMap': ('weapon_sa80_iw5_nml', 'weapon_sa80_mw3_nml'),
            'specularMap': ('~weapon_sa80_iw5_spc-rgb&weap~e5a0d05e', 'weapon_sa80_mw3_spc')},
    extra_materials=[
        dict(material='mc/mtl_t6_wpn_mw3_sa80_drum',
             images={'colorMap': ('weapon_sa80_iw5_drum_col', 'weapon_sa80_drum_mw3_col'),
                     'normalMap': ('weapon_sa80_iw5_drum_nml', 'weapon_sa80_drum_mw3_nml'),
                     'specularMap': ('~weapon_sa80_iw5_drum_spc-rgb~35478a8f', 'weapon_sa80_drum_mw3_spc')}),
        dict(material='mc/mtl_t6_wpn_mw3_msr_bipod',
             images={'colorMap': ('weapon_remington_msr_bipod_col', 'weapon_msr_bipod_mw3_col'),
                     'normalMap': ('weapon_remington_msr_bipod_nml', 'weapon_msr_bipod_mw3_nml'),
                     'specularMap': ('~weapon_remington_msr_bipod_s~26dbbe82', 'weapon_msr_bipod_mw3_spc')}),
    ],
    material_map={
        'mc/mtl_weapon_sa80_iw5_drum': 'mc/mtl_t6_wpn_mw3_sa80_drum',
        'mc/mtl_weapon_remington_msr_bipod': 'mc/mtl_t6_wpn_mw3_msr_bipod',
    },

    drop_bones=[],
    rename={'tag_sight_on': 'tag_sights_on'},

    anim_prefix='viewmodel_sa80mw3_',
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

    mw3_weapon='iw5_sa80_mp',
    times=['adsReloadTransTime', 'adsTransInTime', 'adsTransOutTime',
           'raiseTime', 'dropTime', 'emptyRaiseTime', 'emptyDropTime',
           'firstRaiseTime', 'quickRaiseTime', 'quickDropTime',
           'reloadTime', 'reloadEmptyTime', 'reloadAddTime',
           'sprintInTime', 'sprintLoopTime', 'sprintOutTime'],
    extra={'reloadQuickTime': 'reloadTime',
           'reloadQuickEmptyTime': 'reloadEmptyTime',
           'reloadQuickAddTime': 'reloadAddTime',
           'reloadEmptyAddTime': 'reloadAddTime'},
    displayname='L86 LSW (MW3)',
    stats=True,
    fields={'sprintLoopTime': '1.02', 'hideTags': '',
            'adsViewKickCenterDuckedScale': '1.5', 'adsViewKickCenterProneScale': '1.9',
            'altRaiseAnim': '', 'altDropAnim': '',
            'viewShellEjectEffect': 'weapon/shellejects/fx_rifle',
            'worldShellEjectEffect': 'weapon/shellejects/fx_rifle'},

    world='t6_wpn_lmg_sa80_mw3_world',
    world_mag=None,
    world_tpl='t6_wpn_lmg_lsat_world',
    world_mag_tpl=None,
    world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_sa80_iw5_lod%d.xmodel_export' % i)
                  for i in range(3)],
    world_shift=(-5.8991, 0.0, -0.9932),   # wm tag_red_dot (-9.8683, 1.4332) - vm (-3.9692, 2.4264)
    mw3_world_flash=(16.1276, 0.0, 0.0),
    stock_world_flash=(13.3761, 0.0, 0.3794),
    stock_view_rail=4.767,
    stock_world_rail=1.558,

    gun='mw3_sa80',
    stock_gun='lsat',
    stock_statstable_atts=LSAT_STOCK_STATSTABLE_ATTS,
    statstable_key='87',
    optic_keys={'reflex', 'acog', 'holo', 'rangefinder', 'ir', 'vzoom', 'dualoptic'},

    grip_view='t6_attach_grip_sa80_mw3_view',
    grip_world='t6_attach_grip_sa80_mw3_world',
    grip_view_model=os.path.join(MW3_ROOT, r'model_export\viewmodel_remington_foregrip_lod0.xmodel_export'),
    grip_world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_remington_foregrip_lod%d.xmodel_export' % i)
                       for i in range(3)],
    grip_material='mc/mtl_t6_attach_grip_sa80_mw3',
    grip_images={'colorMap': 'weapon_remington_foregrip_col',
                 'normalMap': 'weapon_remington_foregrip_nml',
                 'specularMap': '~weapon_remington_foregrip_co~af898b21'},
    tag_foregrip=(6.7594, 0.0, 0.0703),
    world_tag_foregrip=(0.3453, -0.0001, -1.3532),
    camo_partition=dict(
        asset='camo_mw3_sa80',
        base_camo='camo_lsat',
        mat_a='mc/mtl_t6_wpn_lmg_sa80_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_lmg_sa80_mw3_camo2',
        a_shells=[2, 9, 29],
        b_shells=[i for i in range(66) if i not in (
            2, 9, 29,
            16, 22, 23, 32, 33, 34, 35, 36, 45, 46, 48, 49, 50, 51, 52, 55, 56, 57, 58, 59,
        )],
    ),
)

MAKE_SCENE = {
    'sa80': dict(
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_sa80_iw5_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3_ROOT, 'xanim'),
        prefix='viewmodel_sa80lmg_',
        anims=['idle', 'fire', 'ads_fire', 'first_time_pullout', 'reload_empty',
               'pullout', 'putaway', 'sprint_in', 'sprint_loop', 'sprint_out',
               'ads_up', 'ads_down',
               'grip_idle', 'grip_fire', 'grip_ads_fire', 'grip_first_time_pullout',
               'grip_reload_empty', 'grip_pullout', 'grip_putaway',
               'grip_sprint_in', 'grip_sprint_loop', 'grip_sprint_out'],
        alias={'ads_fire': 'fire_ads', 'grip_ads_fire': 'grip_scope_ads_fire'},
    ),
}

PACK_ANIMS = {
    'sa80': dict(
        out_prefix='viewmodel_sa80mw3_',
        bo2_ref='viewmodel_lsat_idle',
        extra_bones=['j_reload', 'tag_brass'],
        slow={'sprint_loop': 1.5, 'grip_sprint_loop': 1.5},
        notes='sounds.GUNS["sa80"]["notes"]',
    ),
}

BO2_ONLY = {
    'sa80': dict(
        stock_gun='hk416',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_ar_hk416_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        grip_transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        hand_delta=[],
        limit_reach=[],
        reuse={'pullout_quick': 'pullout', 'putaway_quick': 'putaway', 'reload': 'reload_empty',
               'grip_pullout_quick': 'grip_pullout', 'grip_putaway_quick': 'grip_putaway',
               'grip_reload': 'grip_reload_empty'},
    ),
}

ATTACH_ANIMS = {
    'sa80': dict(
        stock_gun='lsat',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_lmg_lsat_view_lod0.glb'),
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_sa80_iw5_lod0.xmodel_export'),
        mw3_flash=(21.71, 0.0, 1.1238),
        stock_flash=(28.8884, 0.0, 3.3234),
        optic_shift=(-2.609, 0.0, -2.341),
        optic_extra={'ir': (-1.0, 0.0, 0.0)},
        laser=(6.8, -1.7, 1.1),
        optics={'reflex': 'reflex', 'acog': 'acog', 'holo': 'eotech',
                'rangefinder': 'rangefinder', 'ir': 'ir', 'vzoom': 'vzoom',
                'dualoptic': ('rmr_top', 'rmr_bottom')},
        transfer=['rmr_alt_raise_ads_up', 'rmr_alt_raise_ads_down'],
        grip=[],
        grip_model=os.path.join(MW3_ROOT, r'model_export\viewmodel_remington_foregrip_lod0.xmodel_export'),
    ),
}
