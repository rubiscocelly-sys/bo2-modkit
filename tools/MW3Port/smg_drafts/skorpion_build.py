"""MW3 Skorpion (iw5_skorpion_mp) -> BO2 (weapon mw3_skorpion_mp, statstable key 103, pistol)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import paths

GAME = paths.GAME
MW3_ROOT = os.path.join(GAME, '素材', 'iw5')
REF = os.path.join(paths.MW3_REF, 'acr_model_swap')
ANIMFORGE = os.path.join(paths.TOOLS, 'AnimForge')

GUNS = {}

GUNS['skorpion'] = dict(
    mod='mp_skorpion_mw3',
    weapon='mw3_skorpion_mp',

    model=os.path.join(MW3_ROOT, r'model_export\viewmodel_skorpion_iw5_lod0.xmodel_export'),
    view='t6_wpn_pistol_skorpion_mw3_view',
    mag='t6_wpn_pistol_skorpion_mw3_clip',
    view_tpl='t6_wpn_pistol_kard_view',
    mag_tpl='t6_attach_mag_mp7_view',

    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_smg_mp7_camo1.json'),
    material='mc/mtl_t6_wpn_pistol_skorpion_mw3',
    images={'colorMap': ('skorpion_iw5_col', 'weapon_skorpion_mw3_col'),
            'normalMap': ('skorpion_iw5_nml', 'weapon_skorpion_mw3_nml'),
            'specularMap': ('~skorpion_iw5_spc-rgb&skorpio~daef31d6', 'weapon_skorpion_mw3_spc')},

    drop_bones=[],
    rename={},

    anim_prefix='viewmodel_skorpionmw3_',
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

    mw3_weapon='iw5_skorpion_mp',
    times=['adsReloadTransTime', 'adsTransInTime', 'adsTransOutTime',
           'raiseTime', 'dropTime', 'emptyRaiseTime', 'emptyDropTime',
           'firstRaiseTime', 'quickRaiseTime', 'quickDropTime',
           'reloadTime', 'reloadEmptyTime', 'reloadAddTime',
           'sprintInTime', 'sprintLoopTime', 'sprintOutTime'],
    extra={'reloadQuickTime': 'reloadTime',
           'reloadQuickEmptyTime': 'reloadEmptyTime',
           'reloadQuickAddTime': 'reloadAddTime'},
    displayname='Skorpion (MW3)',
    stats=True,
    fields={'weaponClass': 'pistol', 'fireType': 'Full Auto', 'hideTags': 'tag_rail'},

    world='t6_wpn_pistol_skorpion_mw3_world',
    world_mag='t6_wpn_pistol_skorpion_mw3_clip_world',
    world_tpl='t6_wpn_pistol_kard_world',
    world_mag_tpl='t6_attach_mag_mp7_world',
    world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_skorpion_iw5_lod%d.xmodel_export' % i)
                  for i in range(3)],
    world_shift=(-8.5757, 0.9008, -2.0595),
    mw3_world_flash=(0.0797, 0.9008, -0.5243),
    stock_world_flash=(-1.7057, 0.0, 0.5887),
    stock_view_rail=2.573,
    stock_world_rail=1.582,

    gun='mw3_skorpion',
    stock_gun='kard',
    stock_statstable_atts='reflex_pistol extclip steadyaim extbarrel fmj dualclip silencer_shotgun dw',
    skip_atts={'gl', 'tacknife'},
    no_laser_model=True,
    hide_rail_without_optic=True,
    dw=dict(gun_key='skorpion', anim_prefix='viewmodel_skorpionmw3_dw_', statstable_key='107'),
    statstable_key='103',
    optic_keys={'reflex'},
    # --- fine-partitioned camo (A = white marble / primary pattern, B = dark gold / secondary solid) ---
    camo_partition=dict(
        asset='camo_mw3_skorpion',
        base_camo='camo_kard',
        mat_a='mc/mtl_t6_wpn_pistol_skorpion_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_pistol_skorpion_mw3_camo2',
        a_shells=[1, 12, 14],
        b_shells=[i for i in range(52) if i not in (1, 12, 14)],
    ),
)

MAKE_SCENE = {
    'skorpion': dict(
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_skorpion_iw5_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3_ROOT, 'xanim'),
        prefix='viewmodel_skorpion_',
        anims=['idle', 'fire', 'ads_fire', 'reload', 'reload_empty',
               'pullout', 'putaway',
               'sprint_in', 'sprint_loop', 'sprint_out', 'ads_up', 'ads_down'],
        alias={'ads_fire': 'ADS_fire', 'ads_up': 'ADS_up', 'ads_down': 'ADS_down'},
    ),
}

PACK_ANIMS = {
    'skorpion': dict(
        out_prefix='viewmodel_skorpionmw3_',
        bo2_ref='viewmodel_hk416_idle',
        extra_bones=['j_bolt'],
        notes='sounds.GUNS["skorpion"]["notes"]',
    ),
}

BO2_ONLY = {
    'skorpion': dict(
        stock_gun='kard',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_pistol_kard_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        reuse={'pullout_quick': 'pullout', 'putaway_quick': 'putaway', 'first_time_pullout': 'pullout'},
    ),
}

ATTACH_ANIMS = {
    'skorpion': dict(
        stock_gun='kard',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_pistol_kard_view_lod0.glb'),
        mw3_flash=(8.6554, 0.0, 1.5352),
        stock_flash=(8.9977, 0.0, 1.5806),
        optic_shift=(1.97, 0.0, 0.55),
        laser=(6.5, -0.8, 1.0),
        optics={'reflex': 'reflex'},
        transfer=[],
        grip=[],
    ),
}
