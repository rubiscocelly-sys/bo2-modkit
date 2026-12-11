"""MW3 PP90M1 (iw5_pp90m1_mp) -> BO2 (weapon pp90m1mw3_mp, statstable key 83)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import paths

GAME = paths.GAME
MW3_ROOT = os.path.join(GAME, '素材', 'iw5')
REF = os.path.join(paths.MW3_REF, 'acr_model_swap')
ANIMFORGE = os.path.join(paths.TOOLS, 'AnimForge')

GUNS = {}

GUNS['pp90m1'] = dict(
    mod='mp_pp90m1_mw3',
    weapon='pp90m1mw3_mp',

    model=os.path.join(MW3_ROOT, r'model_export\viewmodel_pp90m1_iw5_lod0.xmodel_export'),
    view='t6_wpn_smg_pp90m1_mw3_view',
    mag='t6_wpn_smg_pp90m1_mw3_clip',
    view_tpl='t6_wpn_smg_mp7_view',
    mag_tpl='t6_attach_mag_mp7_view',

    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_smg_mp7_camo1.json'),
    material='mc/mtl_t6_wpn_smg_pp90m1_mw3',
    images={'colorMap': ('weapon_pp90m1_col', 'weapon_pp90m1_mw3_col'),
            'normalMap': ('weapon_pp90m1_nml', 'weapon_pp90m1_mw3_nml'),
            'specularMap': ('~weapon_pp90m1_spc-rgb&weapon~91155ee3', 'weapon_pp90m1_mw3_spc')},

    drop_bones=[],
    rename={},

    anim_prefix='viewmodel_pp90m1mw3_',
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

    mw3_weapon='iw5_pp90m1_mp',
    times=['adsReloadTransTime', 'adsTransInTime', 'adsTransOutTime',
           'raiseTime', 'dropTime', 'emptyRaiseTime', 'emptyDropTime',
           'firstRaiseTime', 'quickRaiseTime', 'quickDropTime',
           'reloadTime', 'reloadEmptyTime', 'reloadAddTime',
           'sprintInTime', 'sprintLoopTime', 'sprintOutTime'],
    extra={'reloadQuickTime': 'reloadTime',
           'reloadQuickEmptyTime': 'reloadEmptyTime',
           'reloadQuickAddTime': 'reloadAddTime'},
    displayname='PP90M1 (MW3)',
    stats=True,
    fields={'sprintLoopTime': '0.643', 'hideTags': 'tag_rail'},   # 0.579 / 0.9; hide AK dovetail rail without optic

    world='t6_wpn_smg_pp90m1_mw3_world',
    world_mag='t6_wpn_smg_pp90m1_mw3_clip_world',
    world_tpl='t6_wpn_smg_mp7_world',
    world_mag_tpl='t6_attach_mag_mp7_world',
    world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_pp90m1_iw5_lod%d.xmodel_export' % i)
                  for i in range(3)],
    world_shift=(-11.966, 0.0, 0.879),
    mw3_world_flash=(4.709914, 0.0, 2.238382),
    stock_world_flash=(0.5467, 0.0, -1.4505),
    stock_view_rail=2.564,
    stock_world_rail=0.587,

    gun='pp90m1mw3',
    stock_gun='mp7',
    stock_statstable_atts='reflex steadyaim_smg silencer_smg dualclip holo grip_smg fastads_smg '
                          'fmj extbarrel rangefinder stalker_smg extclip sf rf_fast mms',
    statstable_key='85',
    optic_keys={'reflex', 'holo', 'rangefinder', 'mms'},
    hide_rail_without_optic=True,
    camo_partition=dict(
        asset='camo_mw3_pp90m1',
        base_camo='camo_mp7',
        mat_a='mc/mtl_t6_wpn_smg_pp90m1_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_smg_pp90m1_mw3_camo2',
        a_shells=[0, 7],
        b_shells=[i for i in range(36) if i not in (0, 7)],
        b_tri_fn=lambda c: (c[2] < -0.55 and -3.5 < c[0] < 1.0),
    ),
)

MAKE_SCENE = {
    'pp90m1': dict(
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_pp90m1_iw5_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3_ROOT, 'xanim'),
        prefix='viewmodel_pp90m1_',
        anims=['idle', 'fire', 'ads_fire', 'first_time_pullout', 'reload', 'reload_empty',
               'pullout', 'pullout_quick', 'putaway', 'sprint_in', 'sprint_loop', 'sprint_out',
               'ads_up', 'ads_down'],
        alias={'first_time_pullout': 'first_pullout'},
    ),
}

PACK_ANIMS = {
    'pp90m1': dict(
        out_prefix='viewmodel_pp90m1mw3_',
        bo2_ref='viewmodel_mp7_idle',
        slow={'sprint_loop': 10 / 9},
        extra_bones=['j_ring'],
        notes='sounds.GUNS["pp90m1"]["notes"]',
    ),
}

BO2_ONLY = {
    'pp90m1': dict(
        stock_gun='mp7',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_smg_mp7_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        hand_delta=['crawl_left'],
        reuse={},
    ),
}

ATTACH_ANIMS = {
    'pp90m1': dict(
        stock_gun='mp7',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_smg_mp7_view_lod0.glb'),
        mw3_flash=(15.830999, 0.0, 1.362335),
        stock_flash=(13.0983, 0.0, 0.4074),
        optic_shift=(-0.75, 0.0, 0.32),
        laser=(10.0, -0.9, 1.1),
        optics={'reflex': 'reflex', 'holo': 'eotech', 'rangefinder': 'rangefinder', 'mms': 'mms'},
        transfer=['select_fire_in', 'select_fire_out'],
        grip=[],
    ),
}
