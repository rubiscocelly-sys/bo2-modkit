"""MW3 RSASS (iw5_rsass_mp) -> BO2 (weapon mw3_rsass_mp, statstable key 93, mod mp_rsass_mw3)."""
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

GUNS['rsass'] = dict(
    mod='mp_rsass_mw3',
    weapon='mw3_rsass_mp',

    model=os.path.join(MW3_ROOT, r'model_export\viewmodel_rsass_iw5_lod0.xmodel_export'),
    scope_model=os.path.join(MW3_ROOT, r'model_export\viewmodel_rsass_scope_iw5_lod0.xmodel_export'),
    scope_tag='tag_rsass_scope',
    scope_hide_tags='tag_rsass_scope',
    view='t6_wpn_sniper_rsass_mw3_view',
    mag='t6_attach_mag_rsass_mw3_view',
    view_tpl='t6_wpn_sniper_svu_view',
    mag_tpl='t6_attach_fastmag_svu_view',

    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_ar_hk416.json'),
    material='mc/mtl_t6_wpn_sniper_rsass_mw3',
    images={'colorMap': ('weapon_rsass_col', 'weapon_rsass_mw3_col'),
            'normalMap': ('weapon_rsass_nml', 'weapon_rsass_mw3_nml'),
            'specularMap': ('~weapon_rsass_spc-rgb&weapon_~f48109aa', 'weapon_rsass_mw3_spc')},
    extra_materials=[
        dict(material='mc/mtl_t6_wpn_mw3_rsass_bipod',
             images={'colorMap': ('weapon_remington_msr_bipod_col', 'weapon_rsass_bipod_mw3_col'),
                     'normalMap': ('weapon_remington_msr_bipod_nml', 'weapon_rsass_bipod_mw3_nml'),
                     'specularMap': ('~weapon_remington_msr_bipod_s~26dbbe82', 'weapon_rsass_bipod_mw3_spc')}),
        dict(material='mc/mtl_t6_wpn_mw3_rsass_bullet',
             images={'colorMap': ('weapon_bullet_iw5_col', 'weapon_rsass_bullet_mw3_col'),
                     'normalMap': ('weapon_rsass_nml', 'weapon_rsass_mw3_nml'),
                     'specularMap': ('~weapon_bullet_iw5_spc-rgb&we~3c23c3e5', 'weapon_rsass_bullet_mw3_spc')}),
        dict(material='mc/mtl_t6_wpn_mw3_rsass_scope',
             images={'colorMap': ('weapon_spr_scope_col', 'weapon_rsass_scope_mw3_col'),
                     'normalMap': ('weapon_spr_scope_nml', 'weapon_rsass_scope_mw3_nml'),
                     'specularMap': ('~weapon_spr_scope_spc-rgb&wea~f0550a2a', 'weapon_rsass_scope_mw3_spc')}),
        dict(material='mc/mtl_t6_wpn_mw3_rsass_acog_lens',
             material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_sniper_ballista_lens.json'),
             images={'colorMap': ('weapon_acog_2_lens_col', 'weapon_rsass_acog_lens_mw3_col'),
                     'normalMap': ('weapon_acog_2_lens_nml', 'weapon_rsass_acog_lens_mw3_nml'),
                     'specularMap': ('~weapon_acog_2_lens_spc-rgb&w~5428b2c7', 'weapon_rsass_acog_lens_mw3_spc')}),
        dict(material='mc/mtl_t6_wpn_mw3_rsass_lens',
             material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_sniper_ballista_lens.json'),
             images={'colorMap': ('mtl_weapon_scope_lens_col', 'weapon_rsass_lens_mw3_col'),
                     'normalMap': ('weapon_spr_scope_nml', 'weapon_rsass_scope_mw3_nml'),
                     'specularMap': ('~mtl_weapon_scope_lens_spc-rg~dc55ccbc', 'weapon_rsass_lens_mw3_spc')}),
    ],
    material_map={
        'mc/mtl_weapon_remington_msr_bipod': 'mc/mtl_t6_wpn_mw3_rsass_bipod',
        'mc/mtl_weapon_bullet_iw5': 'mc/mtl_t6_wpn_mw3_rsass_bullet',
        'mc/mtl_weapon_spr_scope': 'mc/mtl_t6_wpn_mw3_rsass_scope',
        'mc/mtl_weapon_acog_2_lens': 'mc/mtl_t6_wpn_mw3_rsass_acog_lens',
        'mc/mtl_weapon_scope_lens': 'mc/mtl_t6_wpn_mw3_rsass_lens',
    },

    drop_bones=['j_bullet'],
    rename={},

    anim_prefix='viewmodel_rsassmw3_',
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

    mw3_weapon='iw5_rsass_mp',
    times=['adsReloadTransTime', 'adsTransInTime', 'adsTransOutTime',
           'raiseTime', 'dropTime', 'emptyRaiseTime', 'emptyDropTime',
           'firstRaiseTime', 'quickRaiseTime', 'quickDropTime',
           'reloadTime', 'reloadEmptyTime', 'reloadAddTime',
           'sprintInTime', 'sprintLoopTime', 'sprintOutTime'],
    extra={'reloadQuickTime': 'reloadTime',
           'reloadQuickEmptyTime': 'reloadEmptyTime',
           'reloadQuickAddTime': 'reloadAddTime',
           'reloadEmptyAddTime': 'reloadAddTime'},
    displayname='RSASS (MW3)',
    stats=True,
    fields={'sprintLoopTime': '0.869', 'hideTags': '',
            'adsViewKickCenterDuckedScale': '1.5', 'adsViewKickCenterProneScale': '1.9',
            'altRaiseAnim': '', 'altDropAnim': '',
            'locHelmet': '1.5', 'locNeck': '1.1', 'locTorsoUpper': '1.1', 'locTorsoMid': '1.1', 'locTorsoLower': '1',
            'adsZoomFov1': '15', 'adsZoomFov2': '15', 'adsZoomFov3': '15',
            'attachViewModel1': '', 'attachWorldModel1': '',
            'attachViewModelOffsetX1': '0', 'attachViewModelOffsetY1': '0', 'attachViewModelOffsetZ1': '0',
            'attachWorldModelOffsetX1': '0', 'attachWorldModelOffsetY1': '0', 'attachWorldModelOffsetZ1': '0'},
    clear_sniper_gadgets=True,
    add_grip=True,

    world='t6_wpn_sniper_rsass_mw3_world',
    world_mag='t6_attach_mag_rsass_mw3_world',
    world_tpl='t6_wpn_sniper_svu_world',
    world_mag_tpl='t6_attach_fastmag_svu_world',
    world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_rsass_iw5_lod%d.xmodel_export' % i)
                  for i in range(3)],
    world_scope_models=[os.path.join(MW3_ROOT, r'model_export\weapon_rsass_scope_iw5_lod0.xmodel_export')] * 3,
    world_shift=(-10.5099, 0.0, -1.3884),
    mw3_world_flash=(15.8971, 0.0, -0.0103),
    stock_world_flash=(11.7405, 0.0, -0.4555),
    stock_view_rail=4.18,
    stock_world_rail=1.626,

    gun='mw3_rsass',
    stock_gun='svu',
    stock_statstable_atts=SVU_STOCK_STATSTABLE_ATTS,
    statstable_key='93',
    optic_keys={'acog', 'ir', 'vzoom'},
    # White-Gold A/B fine partition (1126, preview: Camo/whitegold/tools/render_launchers.py)
    camo_partition=dict(
        asset='camo_mw3_rsass',
        base_camo='camo_svu',
        mat_a='mc/mtl_t6_wpn_sniper_rsass_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_sniper_rsass_mw3_camo2',
        a_shells=[0, 1, 3, 6, 8],
        b_shells=[i for i in range(100) if i not in (0, 1, 3, 6, 8)],
        scope_base_mat='mc/mtl_t6_wpn_mw3_rsass_scope',
        scope_src_mat='mc/mtl_weapon_spr_scope',
        scope_mat_a='mc/mtl_t6_wpn_mw3_rsass_scope_camo1',
        scope_mat_b='mc/mtl_t6_wpn_mw3_rsass_scope_camo2',
        scope_a_shells=[0, 3],
    ),
)

MAKE_SCENE = {
    'rsass': dict(
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_rsass_iw5_lod0.xmodel_export'),
        scope_model=os.path.join(MW3_ROOT, r'model_export\viewmodel_rsass_scope_iw5_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3_ROOT, 'xanim'),
        prefix='viewmodel_rsass_',
        anims=['idle', 'fire', 'ads_fire', 'reload', 'reload_empty',
               'pullout', 'putaway', 'pullout_quick', 'putaway_quick',
               'sprint_in', 'sprint_loop', 'sprint_out', 'ads_up', 'ads_down'],
        alias={'ads_up': 'scope_ads_up', 'ads_down': 'scope_ads_down', 'ads_fire': 'fire'},
    ),
}

PACK_ANIMS = {
    'rsass': dict(
        out_prefix='viewmodel_rsassmw3_',
        bo2_ref='viewmodel_hk416_idle',
        extra_bones=['j_bolt', 'j_bullet', 'j_le_bipod', 'j_ri_bipod', 'tag_clip', 'tag_brass',
                     'tag_rsass_scope', 'tag_acog_2', 'tag_thermal_scope'],
        slow={'sprint_loop': 1.5},
        notes='sounds.GUNS["rsass"]["notes"]',
    ),
}

BO2_ONLY = {
    'rsass': dict(
        stock_gun='hk416',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_ar_hk416_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        hand_delta=[],
        limit_reach=[],
        reuse={},
    ),
}

ATTACH_ANIMS = {
    'rsass': dict(
        stock_gun='svu',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_ar_hk416_view_lod0.glb'),
        mw3_flash=(26.407, 0.0, 1.3781),
        stock_flash=(23.3102, 0.0, 2.092),
        optic_shift=(2.9501, 0.0, -1.4321),
        laser=(17.5, -1.7, 1.6),
        optics={'acog': 'acog', 'ir': 'ir'},
        transfer=[],
        grip=[],
    ),
}
