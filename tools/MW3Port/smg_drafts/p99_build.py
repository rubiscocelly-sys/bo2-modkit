"""MW3 P99 (iw5_p99_mp) -> BO2 (weapon mw3_p99_mp, statstable key 112, pistol)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import paths

GAME = paths.GAME
MW3_ROOT = os.path.join(GAME, '素材', 'iw5')
REF = os.path.join(paths.MW3_REF, 'acr_model_swap')
ANIMFORGE = os.path.join(paths.TOOLS, 'AnimForge')

GUNS = {}

GUNS['p99'] = dict(
    mod='mp_p99_mw3',
    weapon='mw3_p99_mp',

    model=os.path.join(MW3_ROOT, r'model_export\viewmodel_walther_p99_iw5_lod0.xmodel_export'),
    view='t6_wpn_pistol_p99_mw3_view',
    mag='t6_wpn_pistol_p99_mw3_clip',
    view_tpl='t6_wpn_pistol_kard_view',
    mag_tpl='t6_attach_mag_mp7_view',

    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_smg_mp7_camo1.json'),
    material='mc/mtl_t6_wpn_pistol_p99_mw3',
    images={'colorMap': ('weapon_walther_p99_col', 'weapon_p99_mw3_col'),
            'normalMap': ('weapon_walther_p99_nml', 'weapon_p99_mw3_nml'),
            'specularMap': ('~weapon_walther_p99_spc-rgb&w~7ab52bb8', 'weapon_p99_mw3_spc')},

    drop_bones=['tag_knife', 'tag_knife_fx'],
    drop_mesh_bones=['tag_knife'],
    tacknife_model='t6_wpn_knife_mw3_view',
    tacknife_material='mc/mtl_t6_wpn_knife_mw3',
    rename={},

    anim_prefix='viewmodel_p99mw3_',
    anims={
        'idleAnim': 'idle', 'emptyIdleAnim': 'idle',
        'fireAnim': 'fire', 'lastShotAnim': 'fire',
        'adsFireAnim': 'ads_fire', 'adsLastShotAnim': 'ads_fire',
        'adsUpAnim': 'ads_up', 'adsDownAnim': 'ads_down',
        'meleeAnim': 'tac_melee', 'meleeChargeAnim': 'tac_melee',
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

    mw3_weapon='iw5_p99_mp',
    times=['adsReloadTransTime', 'adsTransInTime', 'adsTransOutTime',
           'raiseTime', 'dropTime', 'emptyRaiseTime', 'emptyDropTime',
           'firstRaiseTime', 'quickRaiseTime', 'quickDropTime',
           'reloadTime', 'reloadEmptyTime', 'reloadAddTime',
           'sprintInTime', 'sprintLoopTime', 'sprintOutTime'],
    extra={'reloadQuickTime': 'reloadTime',
           'reloadQuickEmptyTime': 'reloadEmptyTime',
           'reloadQuickAddTime': 'reloadAddTime'},
    displayname='P99 (MW3)',
    stats=True,
    fields={'weaponClass': 'pistol', 'fireType': 'Single Shot', 'fireTypeIcon': 'hud_mp_firerate_single',
            'attachWorldModel7': '', 'worldClipModel': '',
            'attachWorldModelOffsetX7': '0', 'attachWorldModelOffsetY7': '0', 'attachWorldModelOffsetZ7': '0'},

    world='t6_wpn_pistol_p99_mw3_world',
    world_mag=None,
    world_tpl='t6_wpn_pistol_kard_world',
    world_mag_tpl=None,
    world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_walther_p99_iw5_lod%d.xmodel_export' % i)
                  for i in range(3)],
    world_shift=(-9.3471, -0.0846, -0.6729),
    mw3_world_flash=(-4.8305, 0.0, 0.5143),
    stock_world_flash=(-1.7057, 0.0, 0.5887),
    stock_view_rail=2.573,
    stock_world_rail=1.582,

    gun='mw3_p99',
    stock_gun='kard',
    stock_statstable_atts='reflex_pistol extclip steadyaim extbarrel fmj dualclip silencer_shotgun tacknife dw',
    skip_atts={'gl'},
    no_laser_model=True,
    dw=dict(gun_key='p99', anim_prefix='viewmodel_p99mw3_dw_', statstable_key='118'),
    statstable_key='112',
    optic_keys={'reflex'},
    optic_tags={'reflex': 'j_bolt'},
    # --- fine-partitioned camo (A = white marble / primary pattern, B = dark gold / secondary solid) ---
    camo_partition=dict(
        asset='camo_mw3_p99',
        base_camo='camo_kard',
        mat_a='mc/mtl_t6_wpn_pistol_p99_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_pistol_p99_mw3_camo2',
        a_shells=[1, 2],
        b_shells=[i for i in range(19) if i not in (1, 2)],
        b_tri_fn=lambda c: (c[2] < -1.0 and c[0] < 0.0),
    ),
)

MAKE_SCENE = {
    'p99': dict(
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_walther_p99_iw5_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3_ROOT, 'xanim'),
        prefix='viewmodel_p99_',
        anims=['idle', 'fire', 'ads_fire', 'reload', 'reload_empty',
               'pullout', 'putaway',
               'sprint_in', 'sprint_loop', 'sprint_out', 'ads_up', 'ads_down'],
        alias={},
    ),
}

PACK_ANIMS = {
    'p99': dict(
        out_prefix='viewmodel_p99mw3_',
        bo2_ref='viewmodel_hk416_idle',
        extra_bones=['j_press_rear', 'j_saftey_clip', 'tag_clip2'],
        notes='sounds.GUNS["p99"]["notes"]',
    ),
}

BO2_ONLY = {
    'p99': dict(
        stock_gun='kard',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_pistol_kard_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        reuse={'pullout_quick': 'pullout', 'putaway_quick': 'putaway', 'first_time_pullout': 'pullout'},
    ),
}

ATTACH_ANIMS = {
    'p99': dict(
        stock_gun='kard',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_pistol_kard_view_lod0.glb'),
        mw3_flash=(4.5166, 0.0846, 1.1872),
        stock_flash=(8.9977, 0.0, 1.5806),
        optic_shift=(2.582, 0.0, -0.928),
        laser=(4.5, 0.0, 0.2),
        optics={'reflex': 'reflex'},
        transfer=[],
        grip=[],
    ),
}
