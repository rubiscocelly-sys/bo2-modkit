"""MW3 KSG 12 (iw5_ksg_mp) -> BO2 (weapon mw3_ksg_mp, statstable key 96, mod mp_ksg_mw3)."""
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

GUNS['ksg'] = dict(
    mod='mp_ksg_mw3',
    weapon='mw3_ksg_mp',

    model=os.path.join(MW3_ROOT, r'model_export\viewmodel_ksg_iw5_lod0.xmodel_export'),
    view='t6_wpn_shotty_ksg_mw3_view',
    mag=None,
    view_tpl='t6_wpn_shotty_870mcs_view',
    mag_tpl=None,

    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_ar_hk416.json'),
    material='mc/mtl_t6_wpn_shotty_ksg_mw3',
    images={'colorMap': ('weapon_ksg_col', 'weapon_ksg_mw3_col'),
            'normalMap': ('weapon_ksg_nml', 'weapon_ksg_mw3_nml'),
            'specularMap': ('~weapon_ksg_spc-r47g47b47&wea~229065f7', 'weapon_ksg_mw3_spc')},
    extra_materials=[
        dict(material='mc/mtl_t6_wpn_mw3_ksg_foregrip',
             images={'colorMap': ('weapon_ksg_foregrip_col', 'weapon_ksg_foregrip_mw3_col'),
                     'normalMap': ('weapon_ksg_foregrip_nml', 'weapon_ksg_foregrip_mw3_nml'),
                     'specularMap': ('~weapon_ksg_foregrip_col-r-74~6da977d9', 'weapon_ksg_foregrip_mw3_spc')}),
    ],
    material_map={
        'mc/mtl_weapon_ksg_foregrip': 'mc/mtl_t6_wpn_mw3_ksg_foregrip',
    },

    drop_bones=['tag_sight_off'],
    rename={'tag_sight_on': 'tag_sights'},

    anim_prefix='viewmodel_ksgmw3_',
    anims={
        'idleAnim': 'idle', 'emptyIdleAnim': 'idle',
        'fireAnim': 'fire', 'lastShotAnim': 'fire',
        'adsFireAnim': 'ads_fire', 'adsLastShotAnim': 'ads_fire',
        'rechamberAnim': 'rechamber', 'adsRechamberAnim': 'ads_rechamber',
        'reloadAnim': 'reloadloop', 'reloadStartAnim': 'reloadin', 'reloadEndAnim': 'reloadout',
        'reloadEmptyAnim': 'reloadloop',
        'raiseAnim': 'pullout', 'emptyRaiseAnim': 'pullout',
        'dropAnim': 'putaway', 'emptyDropAnim': 'putaway',
        'firstRaiseAnim': 'pullout', 'flourishAnim': 'pullout',
        'quickRaiseAnim': 'pulloutquick', 'quickDropAnim': 'putaway_quick',
        'sprintInAnim': 'sprintin', 'sprintLoopAnim': 'sprintloop', 'sprintOutAnim': 'sprintout',
        'crawlInAnim': 'crawl_in', 'crawlForwardAnim': 'crawl_forward',
        'crawlBackAnim': 'crawl_back', 'crawlRightAnim': 'crawl_right',
        'crawlLeftAnim': 'crawl_left', 'crawlOutAnim': 'crawl_out',
        'crawlEmptyInAnim': 'crawl_in', 'crawlEmptyForwardAnim': 'crawl_forward',
        'crawlEmptyBackAnim': 'crawl_back', 'crawlEmptyRightAnim': 'crawl_right',
        'crawlEmptyLeftAnim': 'crawl_left', 'crawlEmptyOutAnim': 'crawl_out',
        'adsUpAnim': 'ads_up', 'adsDownAnim': 'ads_down',
        'dtp_in': 'idle', 'dtp_loop': 'idle', 'dtp_out': 'idle',
    },

    mw3_weapon='iw5_ksg_mp',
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
    displayname='KSG 12 (MW3)',
    stats=True,
    fields={'sprintLoopTime': '0.869', 'hideTags': '',
            'altRaiseAnim': '', 'altDropAnim': '',
            'viewShellEjectEffect': 'weapon/shellejects/fx_shotgun',
            'worldShellEjectEffect': 'weapon/shellejects/fx_shotgun'},

    world='t6_wpn_shotty_ksg_mw3_world',
    world_mag=None,
    world_tpl='t6_wpn_shotty_870mcs_world',
    world_mag_tpl=None,
    world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_ksg_iw5_lod%d.xmodel_export' % i)
                  for i in range(3)],
    world_shift=(-7.403, 0.0, -1.870),
    mw3_world_flash=(7.239, 0.0, 0.231),
    stock_world_flash=(12.117, 0.0, -0.8918),
    stock_view_rail=3.387,
    stock_world_rail=0.21,

    gun='mw3_ksg',
    stock_gun='870mcs',
    stock_statstable_atts=SHOTGUN_870_ATTS,
    statstable_key='96',
    optic_keys={'reflex', 'mms'},
    # --- fine-partitioned camo (A = white marble / primary pattern, B = dark gold / secondary solid) ---
    camo_partition=dict(
        asset='camo_mw3_ksg',
        base_camo='camo_870mcs',
        mat_a='mc/mtl_t6_wpn_shotty_ksg_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_shotty_ksg_mw3_camo2',
        a_shells=[0, 1],
        b_shells=[i for i in range(79) if i not in (0, 1)],
        b_tri_fn=lambda c: (c[2] < -0.9 and -5.5 < c[0] < 1.0) or (c[2] < -2.0 and -9.0 < c[0] <= -5.5),
    ),
)

MAKE_SCENE = {
    'ksg': dict(
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_ksg_iw5_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3_ROOT, 'xanim'),
        prefix='viewmodel_ksg_',
        anims=['idle', 'fire', 'ads_fire', 'rechamber', 'ads_rechamber',
               'reloadin', 'reloadloop', 'reloadout',
               'pullout', 'pulloutquick', 'putaway', 'putaway_quick',
               'sprintin', 'sprintloop', 'sprintout', 'ads_up', 'ads_down'],
        # 2026-11-26: the KSG view model always shows its foregrip -> use MW3's grip_* hold for every hip anim
        # (ads_up/down only drive tag_ads, MW3 has no grip version)
        alias={'idle': 'grip_idle', 'fire': 'grip_fire', 'ads_fire': 'grip_ads_fire',
               'rechamber': 'grip_rechamber', 'ads_rechamber': 'grip_ads_rechamber',
               'reloadin': 'grip_reloadin', 'reloadloop': 'grip_reloadloop', 'reloadout': 'grip_reloadout',
               'pullout': 'grip_pullout', 'pulloutquick': 'grip_pulloutquick',
               'putaway': 'grip_putaway', 'putaway_quick': 'grip_putaway_quick',
               'sprintin': 'grip_sprint_in', 'sprintloop': 'grip_sprint_loop', 'sprintout': 'grip_sprint_out'},
    ),
}

PACK_ANIMS = {
    'ksg': dict(
        out_prefix='viewmodel_ksgmw3_',
        bo2_ref='viewmodel_hk416_idle',
        extra_bones=['j_pump', 'j_reload', 'tag_clip', 'tag_flash'],
        slow={'sprintloop': 1.5},
        notes='sounds.GUNS["ksg"]["notes"]',
    ),
}

BO2_ONLY = {
    'ksg': dict(
        stock_gun='hk416',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_ar_hk416_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        hand_delta=[],
        limit_reach=[],
        reuse={},
    ),
}

ATTACH_ANIMS = {
    'ksg': dict(
        stock_gun='870mcs',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_shotty_870mcs_view_lod0.glb'),
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_ksg_iw5_lod0.xmodel_export'),
        mw3_flash=(14.586, 0.0, 2.15),
        stock_flash=(24.5624, 0.0, 2.6063),
        optic_shift=(-3.015, 0.0, 0.651),
        laser=(10.0, -1.25, 1.8),
        optics={'reflex': 'reflex', 'mms': 'mms'},
        grip=[],
        stock_select_fire=False,
        sf_anim_fix=False,
    ),
}
