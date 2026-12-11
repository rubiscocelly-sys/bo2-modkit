"""MW3 Dragunov (iw5_dragunov_mp) -> BO2 (weapon mw3_dragunov_mp, statstable key 90, mod mp_dragunov_mw3)."""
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

GUNS['dragunov'] = dict(
    mod='mp_dragunov_mw3',
    weapon='mw3_dragunov_mp',

    model=os.path.join(MW3_ROOT, r'model_export\viewmodel_dragunov_iw5_lod0.xmodel_export'),
    scope_model=os.path.join(MW3_ROOT, r'model_export\viewmodel_dragunov_scope_iw5_lod0.xmodel_export'),
    scope_tag='tag_dragunov_scope',
    scope_hide_tags='tag_dragunov_scope',
    view='t6_wpn_sniper_dragunov_mw3_view',
    mag='t6_attach_mag_dragunov_mw3_view',
    view_tpl='t6_wpn_sniper_svu_view',
    mag_tpl='t6_attach_fastmag_svu_view',

    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_ar_hk416.json'),
    material='mc/mtl_t6_wpn_sniper_dragunov_mw3',
    images={'colorMap': ('weapon_dragunov_iw5_col', 'weapon_dragunov_mw3_col'),
            'normalMap': ('weapon_dragunov_iw5_nml', 'weapon_dragunov_mw3_nml'),
            'specularMap': ('~weapon_dragunov_iw5_spc-r47g~04d1084c', 'weapon_dragunov_mw3_spc')},
    extra_materials=[
        dict(material='mc/mtl_t6_wpn_mw3_dragunov_scope',
             images={'colorMap': ('weapon_dragunov_iw5_scope_col', 'weapon_dragunov_scope_mw3_col'),
                     'normalMap': ('weapon_dragunov_iw5_scope_nml', 'weapon_dragunov_scope_mw3_nml'),
                     'specularMap': ('~weapon_dragunov_iw5_scope_sp~acd43eb0', 'weapon_dragunov_scope_mw3_spc')}),
        dict(material='mc/mtl_t6_wpn_mw3_dragunov_glass',
             material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_sniper_ballista_lens.json'),
             images={'colorMap': ('mtl_weapon_scope_lens_col', 'weapon_dragunov_glass_mw3_col'),
                     'normalMap': ('weapon_dragunov_iw5_scope_nml', 'weapon_dragunov_scope_mw3_nml'),
                     'specularMap': ('~mtl_weapon_scope_lens_spc-rg~dc55ccbc', 'weapon_dragunov_glass_mw3_spc')}),
        dict(material='mc/mtl_t6_wpn_mw3_dragunov_ak',
             images={'colorMap': ('weapon_ak47_iw5_col', 'weapon_dragunov_ak_mw3_col'),
                     'normalMap': ('weapon_ak47_iw5_nml', 'weapon_dragunov_ak_mw3_nml'),
                     'specularMap': ('~weapon_ak47_iw5_spc-rgb&weap~fa48e615', 'weapon_dragunov_ak_mw3_spc')}),
        dict(material='mc/mtl_t6_wpn_mw3_dragunov_rail',
             images={'colorMap': ('weapon_ak47_iw5_rail_col', 'weapon_dragunov_rail_mw3_col'),
                     'normalMap': ('weapon_ak47_iw5_rail_nml', 'weapon_dragunov_rail_mw3_nml'),
                     'specularMap': ('~weapon_ak47_iw5_rail_spc-rgb~f88626c2', 'weapon_dragunov_rail_mw3_spc')}),
    ],
    material_map={
        'mc/mtl_weapon_dragunov_iw5_scope': 'mc/mtl_t6_wpn_mw3_dragunov_scope',
        'mc/mtl_weapon_dragunov_iw5_glass1': 'mc/mtl_t6_wpn_mw3_dragunov_glass',
        'mc/mtl_weapon_ak47_iw5': 'mc/mtl_t6_wpn_mw3_dragunov_ak',
        'mc/mtl_weapon_ak47_iw5_rail': 'mc/mtl_t6_wpn_mw3_dragunov_rail',
    },

    drop_bones=[],
    rename={},

    anim_prefix='viewmodel_dragunovmw3_',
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

    mw3_weapon='iw5_dragunov_mp',
    times=['adsReloadTransTime', 'adsTransInTime', 'adsTransOutTime',
           'raiseTime', 'dropTime', 'emptyRaiseTime', 'emptyDropTime',
           'firstRaiseTime', 'quickRaiseTime', 'quickDropTime',
           'reloadTime', 'reloadEmptyTime', 'reloadAddTime',
           'sprintInTime', 'sprintLoopTime', 'sprintOutTime'],
    extra={'reloadQuickTime': 'reloadTime',
           'reloadQuickEmptyTime': 'reloadEmptyTime',
           'reloadQuickAddTime': 'reloadAddTime',
           'reloadEmptyAddTime': 'reloadAddTime'},
    displayname='Dragunov (MW3)',
    stats=True,
    fields={'sprintLoopTime': '0.869', 'hideTags': '',
            'adsViewKickCenterDuckedScale': '1.5', 'adsViewKickCenterProneScale': '1.9',
            'adsViewKickYawMin': '-27.5', 'adsViewKickYawMax': '25',
            'hipViewKickYawMin': '-27.5', 'hipViewKickYawMax': '25',
            'hipGunKickYawMin': '-17.5', 'hipGunKickYawMax': '17.5',
            'altRaiseAnim': '', 'altDropAnim': '',
            'locHelmet': '1.5', 'locNeck': '1.1', 'locTorsoUpper': '1.1', 'locTorsoMid': '1.1', 'locTorsoLower': '1',
            'adsZoomFov1': '15', 'adsZoomFov2': '15', 'adsZoomFov3': '15',
            'attachViewModel1': '', 'attachWorldModel1': '',
            'attachViewModelOffsetX1': '0', 'attachViewModelOffsetY1': '0', 'attachViewModelOffsetZ1': '0',
            'attachWorldModelOffsetX1': '0', 'attachWorldModelOffsetY1': '0', 'attachWorldModelOffsetZ1': '0'},
    clear_sniper_gadgets=True,
    add_grip=True,

    world='t6_wpn_sniper_dragunov_mw3_world',
    world_mag='t6_attach_mag_dragunov_mw3_world',
    world_tpl='t6_wpn_sniper_svu_world',
    world_mag_tpl='t6_attach_fastmag_svu_world',
    world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_dragunov_iw5_lod%d.xmodel_export' % i)
                  for i in range(3)],
    world_scope_models=[os.path.join(MW3_ROOT, r'model_export\weapon_dragunov_scope_iw5_lod0.xmodel_export')] * 3,
    world_shift=(-10.9258, -0.0001, -2.2819),
    mw3_world_flash=(28.9862, -0.0001, -0.1558),
    stock_world_flash=(11.7405, 0.0, -0.4555),
    stock_view_rail=4.18,
    stock_world_rail=1.626,

    gun='mw3_dragunov',
    stock_gun='svu',
    stock_statstable_atts=SVU_STOCK_STATSTABLE_ATTS,
    statstable_key='90',
    optic_keys={'acog', 'ir', 'vzoom'},
    # White-Gold A/B fine partition (1126, preview: Camo/whitegold/tools/render_launchers.py)
    camo_partition=dict(
        asset='camo_mw3_dragunov',
        base_camo='camo_svu',
        mat_a='mc/mtl_t6_wpn_sniper_dragunov_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_sniper_dragunov_mw3_camo2',
        a_shells=[0, 3],
        b_shells=[i for i in range(53) if i not in (0, 3)],
        scope_base_mat='mc/mtl_t6_wpn_mw3_dragunov_scope',
        scope_src_mat='mc/mtl_weapon_dragunov_iw5_scope',
        scope_mat_a='mc/mtl_t6_wpn_mw3_dragunov_scope_camo1',
        scope_mat_b='mc/mtl_t6_wpn_mw3_dragunov_scope_camo2',
        scope_a_shells=[0, 2],
    ),
)

MAKE_SCENE = {
    'dragunov': dict(
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_dragunov_iw5_lod0.xmodel_export'),
        scope_model=os.path.join(MW3_ROOT, r'model_export\viewmodel_dragunov_scope_iw5_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3_ROOT, 'xanim'),
        prefix='viewmodel_dragunov_',
        anims=['idle', 'fire', 'ads_fire', 'reload', 'reload_empty',
               'pullout', 'putaway', 'pullout_quick', 'putaway_quick',
               'sprint_in', 'sprint_loop', 'sprint_out', 'ads_up', 'ads_down'],
        alias={'ads_fire': 'fire', 'pullout_quick': 'quick_pullout', 'putaway_quick': 'quick_putaway'},
    ),
}

PACK_ANIMS = {
    'dragunov': dict(
        out_prefix='viewmodel_dragunovmw3_',
        bo2_ref='viewmodel_hk416_idle',
        extra_bones=['j_bolt', 'tag_clip', 'tag_brass', 'tag_rail',
                     'tag_dragunov_scope', 'tag_acog_2', 'tag_thermal_scope'],
        slow={'sprint_loop': 1.5},
        notes='sounds.GUNS["dragunov"]["notes"]',
    ),
}

BO2_ONLY = {
    'dragunov': dict(
        stock_gun='hk416',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_ar_hk416_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        hand_delta=[],
        limit_reach=[],
        reuse={},
    ),
}

ATTACH_ANIMS = {
    'dragunov': dict(
        stock_gun='svu',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_ar_hk416_view_lod0.glb'),
        mw3_flash=(39.9119, 0.0, 2.1262),
        stock_flash=(23.3102, 0.0, 2.092),
        optic_shift=(3.3472, 0.0, -0.5883),
        laser=(17.5, -1.4, 2.1),
        optics={'acog': 'acog', 'ir': 'ir'},
        transfer=[],
        grip=[],
    ),
}
