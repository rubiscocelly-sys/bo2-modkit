"""MW3 P90 (iw5_p90_mp) -> BO2 (weapon p90mw3_mp, statstable key 80)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import paths

GAME = paths.GAME
MW3_ROOT = os.path.join(GAME, '素材', 'iw5')
REF = os.path.join(paths.MW3_REF, 'acr_model_swap')
ANIMFORGE = os.path.join(paths.TOOLS, 'AnimForge')

GUNS = {}

GUNS['p90'] = dict(
    mod='mp_p90_mw3',
    weapon='p90mw3_mp',

    model=os.path.join(MW3_ROOT, r'model_export\viewmodel_p90_iw5_lod0.xmodel_export'),
    view='t6_wpn_smg_p90_mw3_view',
    mag='t6_wpn_smg_p90_mw3_clip',
    view_tpl='t6_wpn_smg_mp7_view',
    mag_tpl='t6_attach_mag_mp7_view',

    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_smg_mp7_camo1.json'),
    material='mc/mtl_t6_wpn_smg_p90_mw3',
    images={'colorMap': ('weapon_p90_iw5_col', 'weapon_p90_mw3_col'),
            'normalMap': ('weapon_p90_iw5_nml', 'weapon_p90_mw3_nml'),
            'specularMap': ('~weapon_p90_iw5_spc-rgb&weapo~22980460', 'weapon_p90_mw3_spc')},

    drop_bones=[],
    rename={'tag_sight_on': 'tag_sights'},

    anim_prefix='viewmodel_p90mw3_',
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

    mw3_weapon='iw5_p90_mp',
    times=['adsReloadTransTime', 'adsTransInTime', 'adsTransOutTime',
           'raiseTime', 'dropTime', 'emptyRaiseTime', 'emptyDropTime',
           'firstRaiseTime', 'quickRaiseTime', 'quickDropTime',
           'reloadTime', 'reloadEmptyTime', 'reloadAddTime',
           'sprintInTime', 'sprintLoopTime', 'sprintOutTime'],
    extra={'reloadQuickTime': 'reloadTime',
           'reloadQuickEmptyTime': 'reloadEmptyTime',
           'reloadQuickAddTime': 'reloadAddTime'},
    displayname='P90 (MW3)',
    stats=True,
    fields={'sprintLoopTime': '0.643',
            'attachWorldModel7': '', 'worldClipModel': '',
            'attachWorldModelOffsetX7': '0', 'attachWorldModelOffsetY7': '0', 'attachWorldModelOffsetZ7': '0'},   # 0.579 / 0.9; no world mag

    world='t6_wpn_smg_p90_mw3_world',
    world_mag=None,
    world_tpl='t6_wpn_smg_mp7_world',
    world_mag_tpl=None,
    world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_p90_iw5_lod%d.xmodel_export' % i)
                  for i in range(3)],
    world_shift=(-12.426, 0.0, -1.167),
    mw3_world_flash=(-1.767925, -0.000107, -0.427889),
    stock_world_flash=(0.5467, 0.0, -1.4505),
    stock_view_rail=2.564,
    stock_world_rail=0.587,

    gun='p90mw3',
    stock_gun='mp7',
    stock_statstable_atts='reflex steadyaim_smg silencer_smg dualclip holo grip_smg fastads_smg '
                          'fmj extbarrel rangefinder stalker_smg extclip sf rf_fast mms',
    statstable_key='12',
    optic_keys={'reflex', 'holo', 'rangefinder', 'mms'},
    camo_partition=dict(
        asset='camo_mw3_p90',
        base_camo='camo_mp7',
        mat_a='mc/mtl_t6_wpn_smg_p90_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_smg_p90_mw3_camo2',
        a_shells=[0],
        b_shells=[i for i in range(39) if i not in (0,)],
        b_tri_fn=lambda c: (c[2] > 3.92 and 2.7 < c[0] < 8.4),
    ),
)

MAKE_SCENE = {
    'p90': dict(
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_p90_iw5_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3_ROOT, 'xanim'),
        prefix='viewmodel_p90_',
        anims=['idle', 'fire', 'ads_fire', 'first_time_pullout', 'reload', 'reload_empty',
               'pullout', 'putaway', 'putaway_quick', 'sprint_in', 'sprint_loop', 'sprint_out',
               'ads_up', 'ads_down'],
        alias={'putaway_quick': 'quick_putaway'},
    ),
}

PACK_ANIMS = {
    'p90': dict(
        out_prefix='viewmodel_p90mw3_',
        bo2_ref='viewmodel_hk416_idle',
        slow={'sprint_loop': 10 / 9},
        extra_bones=['j_front_ring', 'j_reload_button'],
        notes='sounds.GUNS["p90"]["notes"]',
    ),
}

BO2_ONLY = {
    'p90': dict(
        stock_gun='mp7',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_smg_mp7_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        hand_delta=['crawl_left'],
        reuse={'pullout_quick': 'pullout'},
    ),
}

ATTACH_ANIMS = {
    'p90': dict(
        stock_gun='mp7',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_smg_mp7_view_lod0.glb'),
        mw3_flash=(9.425116, 0.0, 0.739413),
        stock_flash=(13.0983, 0.0, 0.4074),
        optic_shift=(2.70, 0.0, 1.70),
        laser=(6.0, -1.0, 1.5),
        optics={'reflex': 'reflex', 'holo': 'eotech', 'rangefinder': 'rangefinder', 'mms': 'mms'},
        transfer=['select_fire_in', 'select_fire_out'],
        grip=[],
    ),
}
