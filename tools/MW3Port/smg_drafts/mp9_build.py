"""MW3 MP9 (iw5_mp9_mp) -> BO2 (weapon mw3_mp9_mp, statstable key 102, pistol)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import paths

GAME = paths.GAME
MW3_ROOT = os.path.join(GAME, '素材', 'iw5')
REF = os.path.join(paths.MW3_REF, 'acr_model_swap')
ANIMFORGE = os.path.join(paths.TOOLS, 'AnimForge')

GUNS = {}

GUNS['mp9'] = dict(
    mod='mp_mp9_mw3',
    weapon='mw3_mp9_mp',

    model=os.path.join(MW3_ROOT, r'model_export\viewmodel_mp9_iw5_lod0.xmodel_export'),
    view='t6_wpn_pistol_mp9_mw3_view',
    mag='t6_wpn_pistol_mp9_mw3_clip',
    view_tpl='t6_wpn_pistol_kard_view',
    mag_tpl='t6_attach_mag_mp7_view',

    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_smg_mp7_camo1.json'),
    material='mc/mtl_t6_wpn_pistol_mp9_mw3',
    images={'colorMap': ('weapon_mp9_iw5_col', 'weapon_mp9_mw3_col'),
            'normalMap': ('weapon_mp9_iw5_nml', 'weapon_mp9_mw3_nml'),
            'specularMap': ('~weapon_mp9_iw5_spc-rgb&weapo~2f248e1c', 'weapon_mp9_mw3_spc')},

    drop_bones=[],
    rename={},

    anim_prefix='viewmodel_mp9mw3_',
    anims={
        'idleAnim': 'idle', 'emptyIdleAnim': 'idle',
        'fireAnim': 'fire', 'lastShotAnim': 'fire',
        'adsFireAnim': 'ads_fire', 'adsLastShotAnim': 'ads_fire',
        'adsUpAnim': 'ads_up', 'adsDownAnim': 'ads_down',
        'reloadAnim': 'reload', 'reloadEmptyAnim': 'reload_empty',
        'raiseAnim': 'pullout', 'emptyRaiseAnim': 'pullout',
        'dropAnim': 'putaway', 'emptyDropAnim': 'putaway',
        'firstRaiseAnim': 'first_time_pullout',
        'altRaiseAnim': 'pullout', 'altDropAnim': 'putaway',
        'quickRaiseAnim': 'pullout_quick', 'quickDropAnim': 'putaway_quick',
        'sprintInAnim': 'sprint_in', 'sprintLoopAnim': 'sprint_loop', 'sprintOutAnim': 'sprint_out',
        'crawlInAnim': 'crawl_in', 'crawlForwardAnim': 'crawl_forward', 'crawlBackAnim': 'crawl_back',
        'crawlRightAnim': 'crawl_right', 'crawlLeftAnim': 'crawl_left', 'crawlOutAnim': 'crawl_out',
        'crawlEmptyInAnim': 'crawl_in', 'crawlEmptyForwardAnim': 'crawl_forward',
        'crawlEmptyBackAnim': 'crawl_back', 'crawlEmptyRightAnim': 'crawl_right',
        'crawlEmptyLeftAnim': 'crawl_left', 'crawlEmptyOutAnim': 'crawl_out',
        'dtp_in': 'idle', 'dtp_loop': 'idle', 'dtp_out': 'idle',
    },

    mw3_weapon='iw5_mp9_mp',
    times=['adsReloadTransTime', 'adsTransInTime', 'adsTransOutTime',
           'raiseTime', 'dropTime', 'emptyRaiseTime', 'emptyDropTime',
           'firstRaiseTime', 'quickRaiseTime', 'quickDropTime',
           'reloadTime', 'reloadEmptyTime', 'reloadAddTime',
           'sprintInTime', 'sprintLoopTime', 'sprintOutTime'],
    extra={'reloadQuickTime': 'reloadTime',
           'reloadQuickEmptyTime': 'reloadEmptyTime',
           'reloadQuickAddTime': 'reloadAddTime'},
    displayname='MP9 (MW3)',
    stats=True,
    fields={'weaponClass': 'pistol', 'fireType': 'Full Auto'},

    world='t6_wpn_pistol_mp9_mw3_world',
    world_mag='t6_wpn_pistol_mp9_mw3_clip_world',
    world_tpl='t6_wpn_pistol_kard_world',
    world_mag_tpl='t6_attach_mag_mp7_world',
    world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_mp9_iw5_lod%d.xmodel_export' % i)
                  for i in range(3)],
    world_shift=(-9.0363, -0.0001, -2.0379),
    mw3_world_flash=(-2.9281, -0.0001, -1.1344),
    stock_world_flash=(-1.7057, 0.0, 0.5887),
    stock_view_rail=2.573,
    stock_world_rail=1.582,

    gun='mw3_mp9',
    stock_gun='kard',
    stock_statstable_atts='reflex_pistol extclip steadyaim extbarrel fmj dualclip silencer_shotgun dw',
    skip_atts={'gl', 'tacknife'},
    no_laser_model=True,
    dw=dict(gun_key='mp9', anim_prefix='viewmodel_mp9mw3_dw_', statstable_key='106'),
    statstable_key='102',
    optic_keys={'reflex'},
    # --- fine-partitioned camo (A = white marble / primary pattern, B = dark gold / secondary solid) ---
    camo_partition=dict(
        asset='camo_mw3_mp9',
        base_camo='camo_kard',
        mat_a='mc/mtl_t6_wpn_pistol_mp9_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_pistol_mp9_mw3_camo2',
        a_shells=[0],
        b_shells=[i for i in range(62) if i not in (0,)],
    ),
)

MAKE_SCENE = {
    'mp9': dict(
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_mp9_iw5_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3_ROOT, 'xanim'),
        prefix='viewmodel_tmp_',
        anims=['idle', 'fire', 'ads_fire', 'reload', 'reload_empty',
               'pullout', 'putaway',
               'sprint_in', 'sprint_loop', 'sprint_out', 'ads_up', 'ads_down'],
        alias={'ads_fire': 'fire_ads', 'ads_up': 'ADS_up', 'ads_down': 'ADS_down'},
    ),
}

PACK_ANIMS = {
    'mp9': dict(
        out_prefix='viewmodel_mp9mw3_',
        bo2_ref='viewmodel_hk416_idle',
        extra_bones=['j_reload'],
        notes='sounds.GUNS["mp9"]["notes"]',
    ),
}

BO2_ONLY = {
    'mp9': dict(
        stock_gun='kard',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_pistol_kard_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        reuse={'pullout_quick': 'pullout', 'putaway_quick': 'putaway', 'first_time_pullout': 'pullout'},
    ),
}

ATTACH_ANIMS = {
    'mp9': dict(
        stock_gun='kard',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_pistol_kard_view_lod0.glb'),
        mw3_flash=(6.1082, 0.0, 0.9035),
        stock_flash=(8.9977, 0.0, 1.5806),
        optic_shift=(-1.11, 0.0, -0.32),
        laser=(4.5, -0.8, 0.5),
        optics={'reflex': 'reflex'},
        transfer=[],
        grip=[],
    ),
}
