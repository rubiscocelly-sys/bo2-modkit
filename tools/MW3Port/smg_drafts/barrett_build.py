"""MW3 Barrett .50cal (iw5_barrett_mp) -> BO2 (weapon mw3_barrett_mp, statstable key 89, mod mp_barrett_mw3)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import paths

GAME = paths.GAME
MW3_ROOT = os.path.join(GAME, '素材', 'iw5')
REF = os.path.join(paths.MW3_REF, 'acr_model_swap')
ANIMFORGE = os.path.join(paths.TOOLS, 'AnimForge')

SVU_STOCK_STATSTABLE_ATTS = (
    'silencer_svu swayreduc vzoom dualclip fmj acog_sniper extclip steadyaim_smg ir'
)

GUNS = {}

GUNS['barrett'] = dict(
    mod='mp_barrett_mw3',
    weapon='mw3_barrett_mp',

    model=os.path.join(MW3_ROOT, r'model_export\viewmodel_m82_iw5_lod0.xmodel_export'),
    scope_model=os.path.join(MW3_ROOT, r'model_export\viewmodel_m82_scope_iw5_lod0.xmodel_export'),
    scope_tag='tag_m82_scope',
    scope_hide_tags='tag_m82_scope',
    view='t6_wpn_sniper_barrett_mw3_view',
    mag='t6_attach_mag_barrett_mw3_view',
    view_tpl='t6_wpn_sniper_xpr50_view',
    mag_tpl='t6_attach_fastmag_xpr50_view',

    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_ar_hk416.json'),
    material='mc/mtl_t6_wpn_sniper_barrett_mw3',
    images={'colorMap': ('weapon_m82_iw5_col', 'weapon_barrett_mw3_col'),
            'normalMap': ('weapon_m82_iw5_nml', 'weapon_barrett_mw3_nml'),
            'specularMap': ('~weapon_m82_iw5_spc-rgb&weapo~512bc6cf', 'weapon_barrett_mw3_spc')},
    extra_materials=[
        dict(material='mc/mtl_t6_wpn_mw3_barrett_scope',
             images={'colorMap': ('weapon_m82scope_col', 'weapon_barrett_scope_mw3_col'),
                     'normalMap': ('weapon_m82scope_nml', 'weapon_barrett_scope_mw3_nml'),
                     'specularMap': ('~weapon_m82scope_spc-rgb&weap~510a9849', 'weapon_barrett_scope_mw3_spc')}),
        dict(material='mc/mtl_t6_wpn_mw3_barrett_glass',
             material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_sniper_ballista_lens.json'),
             images={'colorMap': ('mtl_weapon_scope_lens_col', 'weapon_barrett_glass_mw3_col'),
                     'normalMap': ('weapon_m82scope_nml', 'weapon_barrett_scope_mw3_nml'),
                     'specularMap': ('~mtl_weapon_scope_lens_spc-rg~dc55ccbc', 'weapon_barrett_glass_mw3_spc')}),
    ],
    material_map={
        'mc/mtl_weapon_m82scope': 'mc/mtl_t6_wpn_mw3_barrett_scope',
        'mc/mtl_weapon_m82scope_glass': 'mc/mtl_t6_wpn_mw3_barrett_glass',
        'mc/mtl_weapon_m82scope_glass2': 'mc/mtl_t6_wpn_mw3_barrett_glass',
        'mc/mtl_weapon_m82_tip_iw5': 'mc/mtl_t6_wpn_sniper_barrett_mw3',
        'mc/lambert1': 'mc/mtl_t6_wpn_sniper_barrett_mw3',
    },

    drop_bones=[],
    rename={},

    anim_prefix='viewmodel_barrettmw3_',
    anims={
        'idleAnim': 'idle', 'emptyIdleAnim': 'idle',
        'fireAnim': 'fire', 'lastShotAnim': 'fire',
        'adsFireAnim': 'ads_fire', 'adsLastShotAnim': 'ads_fire',
        'reloadAnim': 'reload', 'reloadEmptyAnim': 'reload_empty',
        'raiseAnim': 'pullout', 'emptyRaiseAnim': 'pullout',
        'dropAnim': 'putaway', 'emptyDropAnim': 'putaway',
        'firstRaiseAnim': 'pullout', 'flourishAnim': 'pullout',
        'quickRaiseAnim': 'pullout_quick', 'quickDropAnim': 'putaway_quick',
        'sprintInAnim': 'sprint_in', 'sprintLoopAnim': 'sprint_loop', 'sprintOutAnim': 'sprint_out',
        'crawlInAnim': 'crawl_in', 'crawlForwardAnim': 'crawl_forward',
        'crawlBackAnim': 'crawl_back', 'crawlRightAnim': 'crawl_right',
        'crawlLeftAnim': 'crawl_left', 'crawlOutAnim': 'crawl_out',
        'crawlEmptyInAnim': 'crawl_in', 'crawlEmptyForwardAnim': 'crawl_forward',
        'crawlEmptyBackAnim': 'crawl_back', 'crawlEmptyRightAnim': 'crawl_right',
        'crawlEmptyLeftAnim': 'crawl_left', 'crawlEmptyOutAnim': 'crawl_out',
        'adsUpAnim': 'ads_up', 'adsDownAnim': 'ads_down',
        'dtp_in': 'idle', 'dtp_loop': 'idle', 'dtp_out': 'idle',
    },

    mw3_weapon='iw5_barrett_mp',
    times=['adsReloadTransTime', 'adsTransInTime', 'adsTransOutTime',
           'raiseTime', 'dropTime', 'emptyRaiseTime', 'emptyDropTime',
           'firstRaiseTime', 'quickRaiseTime', 'quickDropTime',
           'reloadTime', 'reloadEmptyTime', 'reloadAddTime',
           'sprintInTime', 'sprintLoopTime', 'sprintOutTime'],
    extra={'reloadQuickTime': 'reloadTime',
           'reloadQuickEmptyTime': 'reloadEmptyTime',
           'reloadQuickAddTime': 'reloadAddTime',
           'reloadEmptyAddTime': 'reloadAddTime'},
    displayname='Barrett .50cal (MW3)',
    stats=True,
    fields={'sprintLoopTime': '0.869', 'hideTags': '',
            'adsViewKickCenterDuckedScale': '1.5', 'adsViewKickCenterProneScale': '1.9',
            'altRaiseAnim': '', 'altDropAnim': '',
            'locHelmet': '1.5', 'locNeck': '1.5', 'locTorsoUpper': '1.5', 'locTorsoMid': '1.5', 'locTorsoLower': '1.1',
            'locRightArmUpper': '1', 'locLeftArmUpper': '1', 'locRightArmLower': '1', 'locLeftArmLower': '1',
            'adsZoomFov1': '15', 'adsZoomFov2': '15', 'adsZoomFov3': '15',
            'attachViewModel1': '', 'attachWorldModel1': '',
            'attachViewModelOffsetX1': '0', 'attachViewModelOffsetY1': '0', 'attachViewModelOffsetZ1': '0',
            'attachWorldModelOffsetX1': '0', 'attachWorldModelOffsetY1': '0', 'attachWorldModelOffsetZ1': '0'},
    clear_sniper_gadgets=True,
    add_grip=True,

    world='t6_wpn_sniper_barrett_mw3_world',
    world_mag='t6_attach_mag_barrett_mw3_world',
    world_tpl='t6_wpn_sniper_xpr50_world',
    world_mag_tpl='t6_attach_fastmag_xpr50_world',
    world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_m82_iw5_lod%d.xmodel_export' % i)
                  for i in range(3)],
    world_scope_models=[os.path.join(MW3_ROOT, r'model_export\weapon_m82_scope_iw5_lod0.xmodel_export')] * 3,
    world_shift=(-16.884, -0.0002, -2.4684),
    mw3_world_flash=(25.611, -0.0002, -0.1044),
    stock_world_flash=(11.7405, 0.0, -0.4555),
    stock_view_rail=4.18,
    stock_world_rail=1.626,

    gun='mw3_barrett',
    stock_gun='svu',
    stock_statstable_atts=SVU_STOCK_STATSTABLE_ATTS,
    statstable_key='89',
    optic_keys={'acog', 'ir', 'vzoom'},
    camo_partition=dict(
        asset='camo_mw3_barrett',
        base_camo='camo_svu',
        mat_a='mc/mtl_t6_wpn_sniper_barrett_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_sniper_barrett_mw3_camo2',
        a_shells=[0, 34],
        b_shells=[i for i in range(72) if i not in (0, 34)],
        b_tri_fn=lambda c: 2.0 <= c[0] <= 5.8 and 0.20 <= c[1] <= 0.88 and 2.50 <= c[2] <= 3.38,  # 3.38 (was 3.45): keeps outer bevel tri 617 on A (1127)
        scope_base_mat='mc/mtl_t6_wpn_mw3_barrett_scope',
        scope_src_mat='mc/mtl_weapon_m82scope',
        scope_mat_a='mc/mtl_t6_wpn_mw3_barrett_scope_camo1',
        scope_mat_b='mc/mtl_t6_wpn_mw3_barrett_scope_camo2',
        scope_a_shells=[0],
    ),
)

MAKE_SCENE = {
    'barrett': dict(
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_m82_iw5_lod0.xmodel_export'),
        scope_model=os.path.join(MW3_ROOT, r'model_export\viewmodel_m82_scope_iw5_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3_ROOT, 'xanim'),
        prefix='viewmodel_barrett_',
        anims=['idle', 'fire', 'ads_fire', 'reload', 'reload_empty',
               'pullout', 'putaway', 'pullout_quick', 'putaway_quick',
               'sprint_in', 'sprint_loop', 'sprint_out', 'ads_up', 'ads_down'],
        alias={'ads_fire': 'fire'},
    ),
}

PACK_ANIMS = {
    'barrett': dict(
        out_prefix='viewmodel_barrettmw3_',
        bo2_ref='viewmodel_hk416_idle',
        fps=24,
        extra_bones=['j_bolt', 'j_handle', 'j_recoil', 'j_trigger', 'tag_clip', 'tag_brass',
                     'tag_m82_scope', 'j_front_cover', 'j_rear_cover', 'tag_acog_2', 'tag_thermal_scope'],
        slow={'sprint_loop': 1.5},
        notes='sounds.GUNS["barrett"]["notes"]',
    ),
}

BO2_ONLY = {
    'barrett': dict(
        stock_gun='hk416',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_ar_hk416_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        hand_delta=[],
        limit_reach=[],
        reuse={},
    ),
}

ATTACH_ANIMS = {
    'barrett': dict(
        stock_gun='svu',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_ar_hk416_view_lod0.glb'),
        mw3_flash=(42.495, 0.0, 2.364),
        stock_flash=(23.3102, 0.0, 2.092),
        optic_shift=(1.4688, 0.015, -0.4524),
        laser=(18.0, -1.5, 2.2),
        optics={'acog': 'acog', 'ir': 'ir'},
        transfer=[],
        grip=[],
    ),
}
