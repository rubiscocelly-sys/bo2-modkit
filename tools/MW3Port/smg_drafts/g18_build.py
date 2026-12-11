"""MW3 G18 (iw5_g18_mp) -> BO2 (weapon mw3_g18_mp, statstable key 101, pistol)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import paths

GAME = paths.GAME
MW3_ROOT = os.path.join(GAME, '素材', 'iw5')
REF = os.path.join(paths.MW3_REF, 'acr_model_swap')
ANIMFORGE = os.path.join(paths.TOOLS, 'AnimForge')

GUNS = {}

GUNS['g18'] = dict(
    mod='mp_g18_mw3',
    weapon='mw3_g18_mp',

    model=os.path.join(MW3_ROOT, r'model_export\viewmodel_g18_iw5_lod0.xmodel_export'),
    view='t6_wpn_pistol_g18_mw3_view',
    mag='t6_wpn_pistol_g18_mw3_clip',
    view_tpl='t6_wpn_pistol_kard_view',
    mag_tpl='t6_attach_mag_mp7_view',

    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_smg_mp7_camo1.json'),
    material='mc/mtl_t6_wpn_pistol_g18_mw3',
    images={'colorMap': ('weapon_g18_iw5_col', 'weapon_g18_mw3_col'),
            'normalMap': ('weapon_g18_iw5_nml', 'weapon_g18_mw3_nml'),
            'specularMap': ('~weapon_g18_iw5_spc-rgb&weapo~1c32459f', 'weapon_g18_mw3_spc')},

    drop_bones=[],
    rename={},

    anim_prefix='viewmodel_g18mw3_',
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

    mw3_weapon='iw5_g18_mp',
    times=['adsReloadTransTime', 'adsTransInTime', 'adsTransOutTime',
           'raiseTime', 'dropTime', 'emptyRaiseTime', 'emptyDropTime',
           'firstRaiseTime', 'quickRaiseTime', 'quickDropTime',
           'reloadTime', 'reloadEmptyTime', 'reloadAddTime',
           'sprintInTime', 'sprintLoopTime', 'sprintOutTime'],
    extra={'reloadQuickTime': 'reloadTime',
           'reloadQuickEmptyTime': 'reloadEmptyTime',
           'reloadQuickAddTime': 'reloadAddTime'},
    displayname='G18 (MW3)',
    stats=True,
    fields={'weaponClass': 'pistol', 'fireType': 'Full Auto', 'hideTags': 'tag_rail',
            'attachWorldModel7': '', 'worldClipModel': '',
            'attachWorldModelOffsetX7': '0', 'attachWorldModelOffsetY7': '0', 'attachWorldModelOffsetZ7': '0'},

    world='t6_wpn_pistol_g18_mw3_world',
    world_mag=None,
    world_tpl='t6_wpn_pistol_kard_world',
    world_mag_tpl=None,
    world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_g18_iw5_lod%d.xmodel_export' % i)
                  for i in range(3)],
    world_shift=(-8.9204, 0.0, -0.7483),
    mw3_world_flash=(-3.3978, 0.0, 0.5036),
    stock_world_flash=(-1.7057, 0.0, 0.5887),
    stock_view_rail=2.573,
    stock_world_rail=1.582,

    gun='mw3_g18',
    stock_gun='kard',
    stock_statstable_atts='reflex_pistol extclip steadyaim extbarrel fmj dualclip silencer_shotgun dw',
    skip_atts={'gl', 'tacknife'},
    no_laser_model=True,
    hide_rail_without_optic=True,
    dw=dict(gun_key='g18', anim_prefix='viewmodel_g18mw3_dw_', statstable_key='105'),
    statstable_key='101',
    optic_keys={'reflex'},
    # --- fine-partitioned camo (A = white marble / primary pattern, B = dark gold / secondary solid) ---
    camo_partition=dict(
        asset='camo_mw3_g18',
        base_camo='camo_kard',
        mat_a='mc/mtl_t6_wpn_pistol_g18_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_pistol_g18_mw3_camo2',
        a_shells=[0, 2],
        b_shells=[i for i in range(44) if i not in (0, 2)],
        b_tri_fn=lambda c: (c[2] < -1.0 and c[0] < 0.0),
    ),
)

MAKE_SCENE = {
    'g18': dict(
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_g18_iw5_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3_ROOT, 'xanim'),
        prefix='viewmodel_glock_',
        anims=['idle', 'fire', 'ads_fire', 'reload', 'reload_empty',
               'pullout', 'putaway',
               'sprint_in', 'sprint_loop', 'sprint_out', 'ads_up', 'ads_down'],
        alias={'ads_fire': 'ADS_fire', 'ads_up': 'ADS_up', 'ads_down': 'ADS_down'},
    ),
}

PACK_ANIMS = {
    'g18': dict(
        out_prefix='viewmodel_g18mw3_',
        bo2_ref='viewmodel_hk416_idle',
        extra_bones=['j_bolt'],
        notes='sounds.GUNS["g18"]["notes"]',
    ),
}

BO2_ONLY = {
    'g18': dict(
        stock_gun='kard',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_pistol_kard_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        reuse={'pullout_quick': 'pullout', 'putaway_quick': 'putaway', 'first_time_pullout': 'pullout'},
    ),
}

ATTACH_ANIMS = {
    'g18': dict(
        stock_gun='kard',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_pistol_kard_view_lod0.glb'),
        mw3_flash=(5.5226, 0.0, 1.2519),
        stock_flash=(8.9977, 0.0, 1.5806),
        optic_shift=(-1.68, 0.0, -0.20),
        laser=(4.2, 0.0, 0.2),
        optics={'reflex': 'reflex'},
        transfer=[],
        grip=[],
    ),
}
