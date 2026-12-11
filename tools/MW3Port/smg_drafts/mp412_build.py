"""MW3 MP412 (iw5_mp412_mp) -> BO2 (weapon mw3_mp412_mp, statstable key 111, dw key 117, pistol)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import paths

GAME = paths.GAME
MW3_ROOT = os.path.join(GAME, '素材', 'iw5')
REF = os.path.join(paths.MW3_REF, 'acr_model_swap')
ANIMFORGE = os.path.join(paths.TOOLS, 'AnimForge')

GUNS = {}

GUNS['mp412'] = dict(
    mod='mp_mp412_mw3',
    weapon='mw3_mp412_mp',

    model=os.path.join(MW3_ROOT, r'model_export\viewmodel_mp412_lod0.xmodel_export'),
    view='t6_wpn_pistol_mp412_mw3_view',
    mag=None,
    view_tpl='t6_wpn_pistol_kard_view',
    mag_tpl=None,

    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_smg_mp7_camo1.json'),
    material='mc/mtl_t6_wpn_pistol_mp412_mw3',
    images={'colorMap': ('weapon_mp412_col', 'weapon_mp412_mw3_col'),
            'normalMap': ('weapon_mp412_nml', 'weapon_mp412_mw3_nml'),
            'specularMap': ('~weapon_mp412_spc-rgb&weapon_~199ec72b', 'weapon_mp412_mw3_spc')},
    extra_materials=[dict(
        material='mc/mtl_t6_wpn_pistol_mp412_mw3_9mm',
        images={'colorMap': ('weapon_9mm_col', 'weapon_mp412_9mm_mw3_col'),
                'normalMap': ('weapon_9mm_nml', 'weapon_mp412_9mm_mw3_nml'),
                'specularMap': ('~weapon_9mm_spc-rgb&weapon_9m~b8905067', 'weapon_mp412_9mm_mw3_spc')},
    )],
    material_map={'mc/mtl_weapon_9mm': 'mc/mtl_t6_wpn_pistol_mp412_mw3_9mm'},

    drop_bones=['tag_knife', 'tag_knife_fx'],
    # 2026-12-02: break-top barrel folds on j_reload during reload -> silencer can rides on it
    silencer_bone='j_reload',
    drop_mesh_bones=['tag_knife'],
    tacknife_model='t6_wpn_knife_mw3_view',
    tacknife_material='mc/mtl_t6_wpn_knife_mw3',
    rename={},

    anim_prefix='viewmodel_mp412mw3_',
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

    mw3_weapon='iw5_mp412_mp',
    times=['adsReloadTransTime', 'adsTransInTime', 'adsTransOutTime',
           'raiseTime', 'dropTime', 'emptyRaiseTime', 'emptyDropTime',
           'firstRaiseTime', 'quickRaiseTime', 'quickDropTime',
           'rechamberTime',
           'reloadTime', 'reloadEmptyTime', 'reloadAddTime',
           'sprintInTime', 'sprintLoopTime', 'sprintOutTime'],
    extra={'reloadQuickTime': 'reloadTime',
           'reloadQuickEmptyTime': 'reloadEmptyTime',
           'reloadQuickAddTime': 'reloadAddTime'},
    displayname='MP412 (MW3)',
    stats=True,
    fields={'weaponClass': 'pistol', 'fireType': 'Single Shot',
            'attachViewModel7': '', 'attachWorldModel7': '', 'worldClipModel': '',
            'attachViewModelOffsetX7': '0', 'attachViewModelOffsetY7': '0', 'attachViewModelOffsetZ7': '0',
            'attachWorldModelOffsetX7': '0', 'attachWorldModelOffsetY7': '0', 'attachWorldModelOffsetZ7': '0',
            'viewShellEjectEffect': '', 'worldShellEjectEffect': '',
            'viewLastShotEjectEffect': '', 'worldLastShotEjectEffect': '',
            'shellCasing': '', 'shellCasingPlayer': ''},

    world='t6_wpn_pistol_mp412_mw3_world',
    world_mag=None,
    world_tpl='t6_wpn_pistol_kard_world',
    world_mag_tpl=None,
    world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_mp412_lod%d.xmodel_export' % i)
                  for i in range(3)],
    world_shift=(-11.2143, 0.0, -0.3408),
    mw3_world_flash=(-1.4061, 0.0, 1.3949),
    stock_world_flash=(-1.7057, 0.0, 0.5887),
    stock_view_rail=2.573,
    stock_world_rail=1.582,

    gun='mw3_mp412',
    stock_gun='kard',
    stock_statstable_atts='reflex_pistol extclip steadyaim extbarrel fmj dualclip silencer_shotgun tacknife dw',
    skip_atts={'gl'},
    no_laser_model=True,
    dw=dict(gun_key='mp412', anim_prefix='viewmodel_mp412mw3_dw_', statstable_key='117'),
    statstable_key='111',
    optic_keys={'reflex'},
    optic_tags={'reflex': 'j_reload'},
    # --- fine-partitioned camo (A = white marble / primary pattern, B = dark gold / secondary solid) ---
    camo_partition=dict(
        asset='camo_mw3_mp412',
        base_camo='camo_kard',
        mat_a='mc/mtl_t6_wpn_pistol_mp412_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_pistol_mp412_mw3_camo2',
        a_shells=[2, 3, 7],
        b_shells=[i for i in range(21) if i not in (2, 3, 7)],
        b_tri_fn=lambda c: (c[2] < -1.0 and c[0] < 1.0),
    ),
)

MAKE_SCENE = {
    'mp412': dict(
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_mp412_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3_ROOT, 'xanim'),
        prefix='viewmodel_mp412_',
        anims=['idle', 'fire', 'ads_fire', 'reload',
               'pullout', 'putaway',
               'sprint_in', 'sprint_loop', 'sprint_out', 'ads_up', 'ads_down'],
    ),
}

PACK_ANIMS = {
    'mp412': dict(
        out_prefix='viewmodel_mp412mw3_',
        bo2_ref='viewmodel_hk416_idle',
        extra_bones=['j_hammer', 'j_reload', 'j_cylinder_rot', 'j_cylinder',
                     'j_speed_loader', 'j_cylinder_ammo',
                     'j_ammo1', 'j_ammo2', 'j_ammo3', 'j_ammo4', 'j_ammo5', 'j_ammo6'],
        notes='sounds.GUNS["mp412"]["notes"]',
    ),
}

BO2_ONLY = {
    'mp412': dict(
        stock_gun='kard',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_pistol_kard_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        reuse={'pullout_quick': 'pullout', 'putaway_quick': 'putaway',
               'first_time_pullout': 'pullout', 'reload_empty': 'reload'},
    ),
}

ATTACH_ANIMS = {
    'mp412': dict(
        stock_gun='kard',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_pistol_kard_view_lod0.glb'),
        mw3_flash=(9.8082, 0.0, 1.7357),
        stock_flash=(8.9977, 0.0, 1.5806),
        optic_shift=(2.10, 0.0, -0.12),
        laser=(5.0, -0.7, 0.3),
        optics={'reflex': 'reflex'},
        transfer=[],
        grip=[],
    ),
}
