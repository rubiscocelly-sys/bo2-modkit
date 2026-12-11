"""MW3 FMG9 (iw5_fmg9_mp) -> BO2 (weapon mw3_fmg9_mp, statstable key 100, pistol)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import paths

GAME = paths.GAME
MW3_ROOT = os.path.join(GAME, '素材', 'iw5')
REF = os.path.join(paths.MW3_REF, 'acr_model_swap')
ANIMFORGE = os.path.join(paths.TOOLS, 'AnimForge')

GUNS = {}

GUNS['fmg9'] = dict(
    mod='mp_fmg9_mw3',
    weapon='mw3_fmg9_mp',

    model=os.path.join(MW3_ROOT, r'model_export\viewmodel_fmg_iw5_lod0.xmodel_export'),
    view='t6_wpn_pistol_fmg9_mw3_view',
    mag=None,
    view_tpl='t6_wpn_pistol_kard_view',
    mag_tpl=None,

    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_smg_mp7_camo1.json'),
    material='mc/mtl_t6_wpn_pistol_fmg9_mw3',
    images={'colorMap': ('weapon_fmg_col', 'weapon_fmg9_mw3_col'),
            'normalMap': ('weapon_fmg_nml', 'weapon_fmg9_mw3_nml'),
            'specularMap': ('~weapon_fmg_spc-rgb&weapon_fm~3c07027b', 'weapon_fmg9_mw3_spc')},

    drop_bones=[],
    rename={'tag_sight_on': 'tag_sights'},

    anim_prefix='viewmodel_fmg9mw3_',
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

    mw3_weapon='iw5_fmg9_mp',
    times=['adsReloadTransTime', 'adsTransInTime', 'adsTransOutTime',
           'raiseTime', 'dropTime', 'emptyRaiseTime', 'emptyDropTime',
           'firstRaiseTime', 'quickRaiseTime', 'quickDropTime',
           'reloadTime', 'reloadEmptyTime', 'reloadAddTime',
           'sprintInTime', 'sprintLoopTime', 'sprintOutTime'],
    extra={'reloadQuickTime': 'reloadTime',
           'reloadQuickEmptyTime': 'reloadEmptyTime',
           'reloadQuickAddTime': 'reloadAddTime'},
    displayname='FMG9 (MW3)',
    stats=True,
    fields={'weaponClass': 'pistol', 'fireType': 'Full Auto',
            'attachViewModel7': '', 'attachWorldModel7': '', 'worldClipModel': '',
            'attachViewModelOffsetX7': '0', 'attachViewModelOffsetY7': '0', 'attachViewModelOffsetZ7': '0',
            'attachWorldModelOffsetX7': '0', 'attachWorldModelOffsetY7': '0', 'attachWorldModelOffsetZ7': '0'},

    world='t6_wpn_pistol_fmg9_mw3_world',
    world_mag=None,
    world_tpl='t6_wpn_pistol_kard_world',
    world_mag_tpl=None,
    world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_fmg_iw5_lod%d.xmodel_export' % i)
                  for i in range(3)],
    world_shift=(-8.7040, 0.0, -0.6930),
    mw3_world_flash=(-0.7944, 0.0, 2.0559),
    stock_world_flash=(-1.7057, 0.0, 0.5887),
    stock_view_rail=2.573,
    stock_world_rail=1.582,

    gun='mw3_fmg9',
    stock_gun='kard',
    stock_statstable_atts='reflex_pistol extclip steadyaim extbarrel fmj dualclip silencer_shotgun dw',
    skip_atts={'gl', 'tacknife'},
    no_laser_model=True,
    scope_hide_tags=['tag_sights'],
    dw=dict(gun_key='fmg9', anim_prefix='viewmodel_fmg9mw3_dw_', statstable_key='104'),
    statstable_key='100',
    optic_keys={'reflex'},
    # --- fine-partitioned camo (A = white marble / primary pattern, B = dark gold / secondary solid) ---
    camo_partition=dict(
        asset='camo_mw3_fmg9',
        base_camo='camo_kard',
        mat_a='mc/mtl_t6_wpn_pistol_fmg9_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_pistol_fmg9_mw3_camo2',
        a_shells=[0, 1, 2, 3, 17, 26],
        b_shells=[i for i in range(50) if i not in (0, 1, 2, 3, 17, 26, 34)],
    ),
)

MAKE_SCENE = {
    'fmg9': dict(
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_fmg_iw5_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3_ROOT, 'xanim'),
        prefix='viewmodel_fmg_',
        anims=['idle', 'fire', 'ads_fire', 'reload', 'reload_empty',
               'pullout', 'putaway', 'first_time_pullout',
               'sprint_in', 'sprint_loop', 'sprint_out', 'ads_up', 'ads_down'],
        alias={'ads_fire': 'fire_ads', 'pullout': 'pullout_fast', 'first_time_pullout': 'pullout_alt'},
    ),
}

PACK_ANIMS = {
    'fmg9': dict(
        out_prefix='viewmodel_fmg9mw3_',
        bo2_ref='viewmodel_hk416_idle',
        extra_bones=['j_gun_child', 'j_back', 'j_bolt1', 'j_bolt2', 'j_forgrip', 'j_grip',
                     'j_guard1', 'j_guard2', 'j_reload', 'tag_mag'],
        notes='sounds.GUNS["fmg9"]["notes"]',
    ),
}

BO2_ONLY = {
    'fmg9': dict(
        stock_gun='kard',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_pistol_kard_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        reuse={'pullout_quick': 'pullout', 'putaway_quick': 'putaway'},
    ),
}

ATTACH_ANIMS = {
    'fmg9': dict(
        stock_gun='kard',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_pistol_kard_view_lod0.glb'),
        mw3_flash=(7.9096, 0.0, 2.7489),
        stock_flash=(8.9977, 0.0, 1.5806),
        optic_shift=(2.21, 0.0, 1.08),
        laser=(6.0, -0.8, 2.0),
        optics={'reflex': 'reflex'},
        transfer=[],
        grip=[],
    ),
}
