"""MW3 Five-seven (iw5_fnfiveseven_mp) -> BO2 (weapon mw3_fnfiveseven_mp, statstable key 110, pistol)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import paths

GAME = paths.GAME
MW3_ROOT = os.path.join(GAME, '素材', 'iw5')
REF = os.path.join(paths.MW3_REF, 'acr_model_swap')
ANIMFORGE = os.path.join(paths.TOOLS, 'AnimForge')

GUNS = {}

GUNS['fnfiveseven'] = dict(
    mod='mp_fnfiveseven_mw3',
    weapon='mw3_fnfiveseven_mp',

    model=os.path.join(MW3_ROOT, r'model_export\viewmodel_fn_five_seven_iw5_lod0.xmodel_export'),
    view='t6_wpn_pistol_fnfiveseven_mw3_view',
    mag=None,
    view_tpl='t6_wpn_pistol_kard_view',
    mag_tpl=None,

    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_smg_mp7_camo1.json'),
    material='mc/mtl_t6_wpn_pistol_fnfiveseven_mw3',
    images={'colorMap': ('mtl_weapon_fn_fiveseven_col', 'weapon_fnfiveseven_mw3_col'),
            'normalMap': ('mtl_weapon_fn_fiveseven_nml', 'weapon_fnfiveseven_mw3_nml'),
            'specularMap': ('~mtl_weapon_fn_fiveseven_spc-~6750f706', 'weapon_fnfiveseven_mw3_spc')},

    drop_bones=['tag_knife', 'tag_knife_fx'],
    drop_mesh_bones=['tag_knife'],
    tacknife_model='t6_wpn_knife_mw3_view',
    tacknife_material='mc/mtl_t6_wpn_knife_mw3',
    rename={},

    anim_prefix='viewmodel_fnfivesevenmw3_',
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

    mw3_weapon='iw5_fnfiveseven_mp',
    times=['adsReloadTransTime', 'adsTransInTime', 'adsTransOutTime',
           'raiseTime', 'dropTime', 'emptyRaiseTime', 'emptyDropTime',
           'firstRaiseTime', 'quickRaiseTime', 'quickDropTime',
           'reloadTime', 'reloadEmptyTime', 'reloadAddTime',
           'sprintInTime', 'sprintLoopTime', 'sprintOutTime'],
    extra={'reloadQuickTime': 'reloadTime',
           'reloadQuickEmptyTime': 'reloadEmptyTime',
           'reloadQuickAddTime': 'reloadAddTime'},
    displayname='Five-seven (MW3)',
    stats=True,
    fields={'weaponClass': 'pistol', 'fireType': 'Single Shot', 'fireTypeIcon': 'hud_mp_firerate_single',
            'attachViewModel7': '', 'attachWorldModel7': '', 'worldClipModel': '',
            'attachViewModelOffsetX7': '0', 'attachViewModelOffsetY7': '0', 'attachViewModelOffsetZ7': '0',
            'attachWorldModelOffsetX7': '0', 'attachWorldModelOffsetY7': '0', 'attachWorldModelOffsetZ7': '0'},

    world='t6_wpn_pistol_fnfiveseven_mw3_world',
    world_mag=None,
    world_tpl='t6_wpn_pistol_kard_world',
    world_mag_tpl=None,
    world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_fn_fiveseven_iw5_lod%d.xmodel_export' % i)
                  for i in range(3)],
    world_shift=(-9.6602, -0.0846, -0.7540),
    mw3_world_flash=(-3.6933, 0.0, 0.5388),
    stock_world_flash=(-1.7057, 0.0, 0.5887),
    stock_view_rail=2.573,
    stock_world_rail=1.582,

    gun='mw3_fnfiveseven',
    stock_gun='kard',
    stock_statstable_atts='reflex_pistol extclip steadyaim extbarrel fmj dualclip silencer_shotgun tacknife dw',
    skip_atts={'gl'},
    no_laser_model=True,
    dw=dict(gun_key='fnfiveseven', anim_prefix='viewmodel_fnfivesevenmw3_dw_', statstable_key='116'),
    statstable_key='110',
    optic_keys={'reflex'},
    optic_tags={'reflex': 'j_bolt'},
    # --- fine-partitioned camo (A = white marble / primary pattern, B = dark gold / secondary solid) ---
    camo_partition=dict(
        asset='camo_mw3_fnfiveseven',
        base_camo='camo_kard',
        mat_a='mc/mtl_t6_wpn_pistol_fnfiveseven_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_pistol_fnfiveseven_mw3_camo2',
        a_shells=[1, 2, 14, 48, 49],
        b_shells=[i for i in range(50) if i not in (1, 2, 14, 48, 49)],
        b_tri_fn=lambda c: (c[2] < -1.0 and c[0] < 0.0),
    ),
)

MAKE_SCENE = {
    'fnfiveseven': dict(
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_fn_five_seven_iw5_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3_ROOT, 'xanim'),
        prefix='viewmodel_fnfiveseven_',
        anims=['idle', 'fire', 'ads_fire', 'reload', 'reload_empty',
               'pullout', 'putaway',
               'sprint_in', 'sprint_loop', 'sprint_out', 'ads_up', 'ads_down'],
        alias={},
    ),
}

PACK_ANIMS = {
    'fnfiveseven': dict(
        out_prefix='viewmodel_fnfivesevenmw3_',
        bo2_ref='viewmodel_hk416_idle',
        extra_bones=['j_press_rear'],
        notes='sounds.GUNS["fnfiveseven"]["notes"]',
    ),
}

BO2_ONLY = {
    'fnfiveseven': dict(
        stock_gun='kard',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_pistol_kard_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        reuse={'pullout_quick': 'pullout', 'putaway_quick': 'putaway', 'first_time_pullout': 'pullout'},
    ),
}

ATTACH_ANIMS = {
    'fnfiveseven': dict(
        stock_gun='kard',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_pistol_kard_view_lod0.glb'),
        mw3_flash=(5.9669, 0.0846, 1.2928),
        stock_flash=(8.9977, 0.0, 1.5806),
        optic_shift=(-1.35, 0.0, -0.74),
        laser=(4.5, 0.0, 0.2),
        optics={'reflex': 'reflex'},
        transfer=[],
        grip=[],
    ),
}
