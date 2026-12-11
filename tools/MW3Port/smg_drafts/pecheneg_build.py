"""MW3 PKP Pecheneg (iw5_pecheneg_mp) -> BO2 (weapon mw3_pecheneg_mp, statstable key 86, mod mp_pecheneg_mw3)."""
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

GUNS['pecheneg'] = dict(
    mod='mp_pecheneg_mw3',
    weapon='mw3_pecheneg_mp',

    model=os.path.join(MW3_ROOT, r'model_export\viewmodel_pecheneg_iw5_lod0.xmodel_export'),
    view='t6_wpn_lmg_pecheneg_mw3_view',
    mag=None,
    view_tpl='t6_wpn_lmg_lsat_view',
    mag_tpl=None,

    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_lmg_lsat_camo1.json'),
    material='mc/mtl_t6_wpn_lmg_pecheneg_mw3',
    images={'colorMap': ('weapon_pecheneg_col', 'weapon_pecheneg_mw3_col'),
            'normalMap': ('weapon_pecheneg_nml', 'weapon_pecheneg_mw3_nml'),
            'specularMap': ('~weapon_pecheneg_spc-rgb&weap~609005f3', 'weapon_pecheneg_mw3_spc')},
    extra_materials=[
        dict(material='mc/mtl_t6_wpn_mw3_mg_bullet',
             images={'colorMap': ('weapon_mg_bullet_col', 'weapon_mg_bullet_mw3_col'),
                     'normalMap': ('weapon_mg_bullet_nml', 'weapon_mg_bullet_mw3_nml'),
                     'specularMap': ('~weapon_mg_bullet_spc-rgb&wea~f4598e7e', 'weapon_mg_bullet_mw3_spc')}),
    ],
    material_map={
        'mc/mtl_weapon_mg_bullet': 'mc/mtl_t6_wpn_mw3_mg_bullet',
    },

    drop_bones=[],
    rename={'tag_sight_on': 'tag_sights_on'},

    anim_prefix='viewmodel_pechenegmw3_',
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

    mw3_weapon='iw5_pecheneg_mp',
    times=['adsReloadTransTime', 'adsTransInTime', 'adsTransOutTime',
           'raiseTime', 'dropTime', 'emptyRaiseTime', 'emptyDropTime',
           'firstRaiseTime', 'quickRaiseTime', 'quickDropTime',
           'reloadTime', 'reloadEmptyTime', 'reloadAddTime',
           'sprintInTime', 'sprintLoopTime', 'sprintOutTime'],
    extra={'reloadQuickTime': 'reloadTime',
           'reloadQuickEmptyTime': 'reloadEmptyTime',
           'reloadQuickAddTime': 'reloadAddTime',
           'reloadEmptyAddTime': 'reloadAddTime'},
    displayname='PKP Pecheneg (MW3)',
    stats=True,
    fields={'sprintLoopTime': '1.02', 'hideTags': '',
            'adsViewKickCenterDuckedScale': '1.5', 'adsViewKickCenterProneScale': '1.9',
            'altRaiseAnim': '', 'altDropAnim': '',
            'viewShellEjectEffect': 'weapon/shellejects/fx_saw',
            'worldShellEjectEffect': 'weapon/shellejects/fx_saw'},

    world='t6_wpn_lmg_pecheneg_mw3_world',
    world_mag=None,
    world_tpl='t6_wpn_lmg_lsat_world',
    world_mag_tpl=None,
    world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_pecheneg_iw5_lod%d.xmodel_export' % i)
                  for i in range(3)],
    world_shift=(-12.3087, 0.0, -2.5215),   # wm tag_red_dot (-5.806, 2.1208) - vm (6.5027, 4.6423)
    mw3_world_flash=(19.4617, 0.0, 0.0512),
    stock_world_flash=(13.3761, 0.0, 0.3794),
    stock_view_rail=4.767,
    stock_world_rail=1.558,

    gun='mw3_pecheneg',
    stock_gun='lsat',
    stock_statstable_atts=LSAT_STOCK_STATSTABLE_ATTS,
    statstable_key='86',
    optic_keys={'reflex', 'acog', 'holo', 'rangefinder', 'ir', 'vzoom', 'dualoptic'},

    grip_view='t6_attach_grip_pecheneg_mw3_view',
    grip_world='t6_attach_grip_pecheneg_mw3_world',
    grip_view_model=os.path.join(MW3_ROOT, r'model_export\viewmodel_remington_foregrip_lod0.xmodel_export'),
    grip_world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_remington_foregrip_lod%d.xmodel_export' % i)
                       for i in range(3)],
    grip_material='mc/mtl_t6_attach_grip_pecheneg_mw3',
    grip_images={'colorMap': 'weapon_remington_foregrip_col',
                 'normalMap': 'weapon_remington_foregrip_nml',
                 'specularMap': '~weapon_remington_foregrip_co~af898b21'},
    tag_foregrip=(14.0754, 0.0, -0.1236),
    world_tag_foregrip=(2.9443, -0.0001, -1.5059),
    camo_partition=dict(
        asset='camo_mw3_pecheneg',
        base_camo='camo_lsat',
        mat_a='mc/mtl_t6_wpn_lmg_pecheneg_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_lmg_pecheneg_mw3_camo2',
        a_shells=[0, 2, 9, 11, 14],
        b_shells=[i for i in range(78) if i not in (
            0, 2, 9, 11, 14,
            24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43,
        )],
    ),
)

MAKE_SCENE = {
    'pecheneg': dict(
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_pecheneg_iw5_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3_ROOT, 'xanim'),
        prefix='viewmodel_pecheneg_',
        anims=['idle', 'fire', 'ads_fire', 'reload_empty', 'pullout', 'putaway',
               'sprint_in', 'sprint_loop', 'sprint_out', 'ads_up', 'ads_down',
               'grip_idle', 'grip_fire', 'grip_ads_fire', 'grip_reload_empty',
               'grip_pullout', 'grip_putaway', 'grip_sprint_in', 'grip_sprint_loop',
               'grip_sprint_out', 'grip_ads_up', 'grip_ads_down'],
    ),
}

PACK_ANIMS = {
    'pecheneg': dict(
        out_prefix='viewmodel_pechenegmw3_',
        bo2_ref='viewmodel_lsat_idle',
        extra_bones=['j_ammo_01', 'j_ammo_010', 'j_ammo_011', 'j_ammo_012', 'j_ammo_013',
                     'j_ammo_014', 'j_ammo_015', 'j_ammo_016', 'j_ammo_017', 'j_ammo_018',
                     'j_ammo_019', 'j_ammo_02', 'j_ammo_020', 'j_ammo_03', 'j_ammo_04',
                     'j_ammo_05', 'j_ammo_06', 'j_ammo_07', 'j_ammo_08', 'j_ammo_09',
                     'j_ammo_cover', 'j_ammo_cover_flap', 'j_clip_cover', 'j_reload',
                     'tag_brass', 'tag_magnifier'],
        slow={'sprint_loop': 1.5, 'grip_sprint_loop': 1.5},
        notes='sounds.GUNS["pecheneg"]["notes"]',
    ),
}

BO2_ONLY = {
    'pecheneg': dict(
        stock_gun='hk416',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_ar_hk416_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        grip_transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        hand_delta=[],
        limit_reach=[],
        reuse={'pullout_quick': 'pullout', 'putaway_quick': 'putaway',
               'first_time_pullout': 'pullout', 'reload': 'reload_empty',
               'grip_pullout_quick': 'grip_pullout', 'grip_putaway_quick': 'grip_putaway',
               'grip_first_time_pullout': 'grip_pullout', 'grip_reload': 'grip_reload_empty'},
    ),
}

ATTACH_ANIMS = {
    'pecheneg': dict(
        stock_gun='lsat',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_lmg_lsat_view_lod0.glb'),
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_pecheneg_iw5_lod0.xmodel_export'),
        mw3_flash=(37.4098, 0.0, 2.0481),
        stock_flash=(28.8884, 0.0, 3.3234),
        optic_shift=(7.863, 0.0, -0.125),
        laser=(14.1, -1.35, 1.9),
        optics={'reflex': 'reflex', 'acog': 'acog', 'holo': 'eotech',
                'rangefinder': 'rangefinder', 'ir': 'ir', 'vzoom': 'vzoom',
                'dualoptic': ('rmr_top', 'rmr_bottom')},
        transfer=['rmr_alt_raise_ads_up', 'rmr_alt_raise_ads_down'],
        grip=[],
        grip_model=os.path.join(MW3_ROOT, r'model_export\viewmodel_remington_foregrip_lod0.xmodel_export'),
    ),
}
