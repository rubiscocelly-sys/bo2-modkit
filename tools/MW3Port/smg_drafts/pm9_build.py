"""MW3 PM-9 (iw5_m9_mp) -> BO2 (weapon pm9mw3_mp, statstable key 79)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import paths

GAME = paths.GAME
MW3_ROOT = os.path.join(GAME, '素材', 'iw5')
REF = os.path.join(paths.MW3_REF, 'acr_model_swap')
ANIMFORGE = os.path.join(paths.TOOLS, 'AnimForge')

GUNS = {}

GUNS['pm9'] = dict(
    mod='mp_pm9_mw3',
    weapon='pm9mw3_mp',

    model=os.path.join(MW3_ROOT, r'model_export\viewmodel_uzi_m9_iw5_lod0.xmodel_export'),
    view='t6_wpn_smg_pm9_mw3_view',
    mag='t6_wpn_smg_pm9_mw3_clip',
    view_tpl='t6_wpn_smg_mp7_view',
    mag_tpl='t6_attach_mag_mp7_view',

    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_smg_mp7_camo1.json'),
    material='mc/mtl_t6_wpn_smg_pm9_mw3',
    images={'colorMap': ('uzi_m9_col', 'weapon_pm9_mw3_col'),
            'normalMap': ('uzi_m9_nml', 'weapon_pm9_mw3_nml'),
            'specularMap': ('~uzi_m9_spc-rgb&uzi_m9_cos-l-67', 'weapon_pm9_mw3_spc')},

    drop_bones=[],
    rename={},

    anim_prefix='viewmodel_pm9mw3_',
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
        'quickRaiseAnim': 'pullout_quick', 'quickDropAnim': 'putaway',
        'sprintInAnim': 'sprint_in', 'sprintLoopAnim': 'sprint_loop', 'sprintOutAnim': 'sprint_out',
        'crawlInAnim': 'crawl_in', 'crawlForwardAnim': 'crawl_forward', 'crawlBackAnim': 'crawl_back',
        'crawlRightAnim': 'crawl_right', 'crawlLeftAnim': 'crawl_left', 'crawlOutAnim': 'crawl_out',
        'crawlEmptyInAnim': 'crawl_in', 'crawlEmptyForwardAnim': 'crawl_forward',
        'crawlEmptyBackAnim': 'crawl_back', 'crawlEmptyRightAnim': 'crawl_right',
        'crawlEmptyLeftAnim': 'crawl_left', 'crawlEmptyOutAnim': 'crawl_out',
        'dtp_in': 'idle', 'dtp_loop': 'idle', 'dtp_out': 'idle',
    },

    mw3_weapon='iw5_m9_mp',
    times=['adsReloadTransTime', 'adsTransInTime', 'adsTransOutTime',
           'raiseTime', 'dropTime', 'emptyRaiseTime', 'emptyDropTime',
           'firstRaiseTime', 'quickRaiseTime', 'quickDropTime',
           'reloadTime', 'reloadEmptyTime', 'reloadAddTime',
           'sprintInTime', 'sprintLoopTime', 'sprintOutTime'],
    extra={'reloadQuickTime': 'reloadTime',
           'reloadQuickEmptyTime': 'reloadEmptyTime',
           'reloadQuickAddTime': 'reloadAddTime'},
    displayname='PM-9 (MW3)',
    stats=True,
    fields={'sprintLoopTime': '0.667'},   # 0.6 / 0.9 (9/10 speed)

    world='t6_wpn_smg_pm9_mw3_world',
    world_mag='t6_wpn_smg_pm9_mw3_clip_world',
    world_tpl='t6_wpn_smg_mp7_world',
    world_mag_tpl='t6_attach_mag_mp7_world',
    world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_uzi_m9_iw5_lod%d.xmodel_export' % i)
                  for i in range(3)],
    world_shift=(-9.411, 0.0, -2.042),
    mw3_world_flash=(-1.230570, -0.000107, -0.643945),
    stock_world_flash=(0.5467, 0.0, -1.4505),
    stock_view_rail=2.564,
    stock_world_rail=0.587,

    gun='pm9mw3',
    stock_gun='mp7',
    stock_statstable_atts='reflex steadyaim_smg silencer_smg dualclip holo grip_smg fastads_smg '
                          'fmj extbarrel rangefinder stalker_smg extclip sf rf_fast mms',
    statstable_key='1',
    optic_keys={'reflex', 'holo', 'rangefinder', 'mms'},
    camo_partition=dict(
        asset='camo_mw3_pm9',
        base_camo='camo_mp7',
        mat_a='mc/mtl_t6_wpn_smg_pm9_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_smg_pm9_mw3_camo2',
        a_shells=[0, 5, 27],
        b_shells=[i for i in range(34) if i not in (0, 5, 27)],
        b_tri_fn=lambda c: (c[2] < -0.55 and 2.5 < c[0] < 7.2),
    ),
)

MAKE_SCENE = {
    'pm9': dict(
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_uzi_m9_iw5_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3_ROOT, 'xanim'),
        prefix='viewmodel_uzi_m9_',
        anims=['idle', 'fire', 'ads_fire', 'reload', 'reload_empty',
               'pullout', 'putaway', 'sprint_in', 'sprint_loop', 'sprint_out', 'ads_up', 'ads_down'],
        alias={'ads_up': 'viewmodel_uzim9_ads_up', 'ads_down': 'viewmodel_uzim9_ads_down'},
    ),
}

PACK_ANIMS = {
    'pm9': dict(
        out_prefix='viewmodel_pm9mw3_',
        bo2_ref='viewmodel_hk416_idle',
        slow={'sprint_loop': 10 / 9},
        extra_bones=['j_back_ring', 'j_front_ring', 'j_open_reload',
                     'j_support_chin_arm', 'j_switch_auto_manual'],
        notes='sounds.GUNS["pm9"]["notes"]',
    ),
}

BO2_ONLY = {
    'pm9': dict(
        stock_gun='mp7',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_smg_mp7_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        hand_delta=['crawl_left'],
        reuse={'pullout_quick': 'pullout', 'first_time_pullout': 'pullout'},
    ),
}

ATTACH_ANIMS = {
    'pm9': dict(
        stock_gun='mp7',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_smg_mp7_view_lod0.glb'),
        mw3_flash=(8.180737, 0.0, 1.397942),
        stock_flash=(13.0983, 0.0, 0.4074),
        optic_shift=(-1.45, 0.0, 0.02),
        laser=(5.0, -0.9, 1.4),
        optics={'reflex': 'reflex', 'holo': 'eotech', 'rangefinder': 'rangefinder', 'mms': 'mms'},
        transfer=['select_fire_in', 'select_fire_out'],
        grip=[],
    ),
}
