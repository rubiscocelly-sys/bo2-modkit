"""MW3 MK46 (iw5_mk46_mp) -> BO2 (weapon mw3_mk46_mp, statstable key 83, mod mp_mk46_mw3)."""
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

GUNS['mk46'] = dict(
    mod='mp_mk46_mw3',
    weapon='mw3_mk46_mp',

    model=os.path.join(MW3_ROOT, r'model_export\viewmodel_mk46_iw5_lod0.xmodel_export'),
    view='t6_wpn_lmg_mk46_mw3_view',
    mag=None,
    view_tpl='t6_wpn_lmg_lsat_view',
    mag_tpl=None,

    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_lmg_lsat_camo1.json'),
    material='mc/mtl_t6_wpn_lmg_mk46_mw3',
    images={'colorMap': ('weapon_mk46_col', 'weapon_mk46_mw3_col'),
            'normalMap': ('weapon_mk46_nml', 'weapon_mk46_mw3_nml'),
            'specularMap': ('~weapon_mk46_spc-rgb&weapon_m~3d3a79f1', 'weapon_mk46_mw3_spc')},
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
    rename={},

    anim_prefix='viewmodel_mk46mw3_',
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

    mw3_weapon='iw5_mk46_mp',
    times=['adsReloadTransTime', 'adsTransInTime', 'adsTransOutTime',
           'raiseTime', 'dropTime', 'emptyRaiseTime', 'emptyDropTime',
           'firstRaiseTime', 'quickRaiseTime', 'quickDropTime',
           'reloadTime', 'reloadEmptyTime', 'reloadAddTime',
           'sprintInTime', 'sprintLoopTime', 'sprintOutTime'],
    extra={'reloadQuickTime': 'reloadTime',
           'reloadQuickEmptyTime': 'reloadEmptyTime',
           'reloadQuickAddTime': 'reloadAddTime',
           'reloadEmptyAddTime': 'reloadAddTime'},
    displayname='MK46 (MW3)',
    stats=True,
    fields={'sprintLoopTime': '1.02', 'hideTags': '',
            'adsViewKickCenterDuckedScale': '1.5', 'adsViewKickCenterProneScale': '1.9',
            'altRaiseAnim': '', 'altDropAnim': '',
            'viewShellEjectEffect': 'weapon/shellejects/fx_saw',
            'worldShellEjectEffect': 'weapon/shellejects/fx_saw'},

    world='t6_wpn_lmg_mk46_mw3_world',
    world_mag=None,
    world_tpl='t6_wpn_lmg_lsat_world',
    world_mag_tpl=None,
    world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_mk46_iw5_lod%d.xmodel_export' % i)
                  for i in range(3)],
    world_shift=(-13.2917, 0.0, -2.77),   # wm tag_red_dot (-7.744, 2.4502) - vm (5.5477, 5.0197) with -0.20 Z fit
    mw3_world_flash=(10.8654, 0.0, 0.5311),
    stock_world_flash=(13.3761, 0.0, 0.3794),
    stock_view_rail=4.767,
    stock_world_rail=1.558,

    gun='mw3_mk46',
    stock_gun='lsat',
    stock_statstable_atts=LSAT_STOCK_STATSTABLE_ATTS,
    statstable_key='83',
    optic_keys={'reflex', 'acog', 'holo', 'rangefinder', 'ir', 'vzoom', 'dualoptic'},

    grip_view='t6_attach_grip_mk46_mw3_view',
    grip_world='t6_attach_grip_mk46_mw3_world',
    grip_view_model=os.path.join(MW3_ROOT, r'model_export\viewmodel_remington_foregrip_lod0.xmodel_export'),
    grip_world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_remington_foregrip_lod%d.xmodel_export' % i)
                       for i in range(3)],
    grip_material='mc/mtl_t6_attach_grip_mk46_mw3',
    grip_images={'colorMap': 'weapon_remington_foregrip_col',
                 'normalMap': 'weapon_remington_foregrip_nml',
                 'specularMap': '~weapon_remington_foregrip_co~af898b21'},
    tag_foregrip=(14.0754, 0.0, 0.7331),
    world_tag_foregrip=(1.7048, -0.0001, -1.5628),
    camo_partition=dict(
        asset='camo_mw3_mk46',
        base_camo='camo_lsat',
        mat_a='mc/mtl_t6_wpn_lmg_mk46_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_lmg_mk46_mw3_camo2',
        a_shells=[0, 2, 4, 5, 6],
        b_shells=[i for i in range(117) if i not in (
            0, 2, 4, 5, 6,
            30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47,
        )],
    ),
)

MAKE_SCENE = {
    'mk46': dict(
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_mk46_iw5_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3_ROOT, 'xanim'),
        prefix='viewmodel_mk46_',
        anims=['idle', 'fire', 'ads_fire', 'reload_empty', 'pullout', 'putaway',
               'sprint_in', 'sprint_loop', 'sprint_out', 'ads_up', 'ads_down',
               'grip_idle', 'grip_fire', 'grip_ads_fire', 'grip_reload_empty',
               'grip_pullout', 'grip_putaway', 'grip_sprint_in', 'grip_sprint_loop', 'grip_sprint_out'],
    ),
}

PACK_ANIMS = {
    'mk46': dict(
        out_prefix='viewmodel_mk46mw3_',
        bo2_ref='viewmodel_lsat_idle',
        extra_bones=['j_ammo_01', 'j_ammo_010', 'j_ammo_011', 'j_ammo_012', 'j_ammo_013',
                     'j_ammo_014', 'j_ammo_015', 'j_ammo_016', 'j_ammo_017', 'j_ammo_018',
                     'j_ammo_019', 'j_ammo_02', 'j_ammo_020', 'j_ammo_03', 'j_ammo_04',
                     'j_ammo_05', 'j_ammo_06', 'j_ammo_07', 'j_ammo_08', 'j_ammo_09',
                     'j_ammo_cover', 'j_clip_cover', 'j_reload', 'tag_brass', 'tag_magnifier'],
        slow={'sprint_loop': 1.5, 'grip_sprint_loop': 1.5},
        notes='sounds.GUNS["mk46"]["notes"]',
    ),
}

BO2_ONLY = {
    'mk46': dict(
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
    'mk46': dict(
        stock_gun='lsat',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_lmg_lsat_view_lod0.glb'),
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_mk46_iw5_lod0.xmodel_export'),
        mw3_flash=(26.5516, 0.0, 2.7086),
        stock_flash=(28.8884, 0.0, 3.3234),
        optic_shift=(6.908, 0.0, 0.173),
        laser=(14.1, -1.5, 2.5),
        optics={'reflex': 'reflex', 'acog': 'acog', 'holo': 'eotech',
                'rangefinder': 'rangefinder', 'ir': 'ir', 'vzoom': 'vzoom',
                'dualoptic': ('rmr_top', 'rmr_bottom')},
        transfer=['rmr_alt_raise_ads_up', 'rmr_alt_raise_ads_down'],
        grip=[],
        grip_model=os.path.join(MW3_ROOT, r'model_export\viewmodel_remington_foregrip_lod0.xmodel_export'),
    ),
}
