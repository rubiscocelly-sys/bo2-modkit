"""MW3 AS50 (iw5_as50_mp) -> BO2 (weapon mw3_as50_mp, statstable key 88, mod mp_as50_mw3)."""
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

GUNS['as50'] = dict(
    mod='mp_as50_mw3',
    weapon='mw3_as50_mp',

    model=os.path.join(MW3_ROOT, r'model_export\viewmodel_as50_iw5_lod0.xmodel_export'),
    scope_model=os.path.join(MW3_ROOT, r'model_export\viewmodel_as50_scope_iw5_lod0.xmodel_export'),
    scope_tag='tag_as50_scope',
    scope_hide_tags='tag_as50_scope',
    view='t6_wpn_sniper_as50_mw3_view',
    mag='t6_attach_mag_as50_mw3_view',
    view_tpl='t6_wpn_sniper_xpr50_view',
    mag_tpl='t6_attach_fastmag_xpr50_view',

    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_ar_hk416.json'),
    material='mc/mtl_t6_wpn_sniper_as50_mw3',
    images={'colorMap': ('weapon_as50_col', 'weapon_as50_mw3_col'),
            'normalMap': ('weapon_as50_nml', 'weapon_as50_mw3_nml'),
            'specularMap': ('~weapon_as50_spc-rgb&weapon_a~282b1eb1', 'weapon_as50_mw3_spc')},
    extra_materials=[
        dict(material='mc/mtl_t6_wpn_mw3_as50_scope',
             images={'colorMap': ('weapon_as50_scope_col', 'weapon_as50_scope_mw3_col'),
                     'normalMap': ('weapon_as50_scope_nml', 'weapon_as50_scope_mw3_nml'),
                     'specularMap': ('~weapon_as50_scope_spc-rgb&we~9f5d8c0f', 'weapon_as50_scope_mw3_spc')}),
        dict(material='mc/mtl_t6_wpn_mw3_as50_bullet',
             images={'colorMap': ('weapon_mg_bullet_col', 'weapon_as50_bullet_mw3_col'),
                     'normalMap': ('weapon_mg_bullet_nml', 'weapon_as50_bullet_mw3_nml'),
                     'specularMap': ('~weapon_mg_bullet_spc-rgb&wea~f4598e7e', 'weapon_as50_bullet_mw3_spc')}),
        dict(material='mc/mtl_t6_wpn_mw3_as50_xm25',
             images={'colorMap': ('weapon_xm25_col', 'weapon_as50_xm25_mw3_col'),
                     'normalMap': ('weapon_xm25_nml', 'weapon_as50_xm25_mw3_nml'),
                     'specularMap': ('~weapon_xm25_spc-rgb&weapon_x~dc50d0ce', 'weapon_as50_xm25_mw3_spc')}),
    ],
    material_map={
        'mc/mtl_weapon_as50_scope': 'mc/mtl_t6_wpn_mw3_as50_scope',
        'mc/mtl_weapon_mg_bullet': 'mc/mtl_t6_wpn_mw3_as50_bullet',
        'mc/mtl_weapon_xm25': 'mc/mtl_t6_wpn_mw3_as50_xm25',
    },

    drop_bones=[],
    rename={},

    anim_prefix='viewmodel_as50mw3_',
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

    mw3_weapon='iw5_as50_mp',
    times=['adsReloadTransTime', 'adsTransInTime', 'adsTransOutTime',
           'raiseTime', 'dropTime', 'emptyRaiseTime', 'emptyDropTime',
           'firstRaiseTime', 'quickRaiseTime', 'quickDropTime',
           'reloadTime', 'reloadEmptyTime', 'reloadAddTime',
           'sprintInTime', 'sprintLoopTime', 'sprintOutTime'],
    extra={'reloadQuickTime': 'reloadTime',
           'reloadQuickEmptyTime': 'reloadEmptyTime',
           'reloadQuickAddTime': 'reloadAddTime',
           'reloadEmptyAddTime': 'reloadAddTime'},
    displayname='AS50 (MW3)',
    stats=True,
    fields={'sprintLoopTime': '0.869', 'hideTags': '',
            'adsViewKickCenterDuckedScale': '1.5', 'adsViewKickCenterProneScale': '1.9',
            'altRaiseAnim': '', 'altDropAnim': '',
            'locHelmet': '1.5', 'locNeck': '1.5', 'locTorsoUpper': '1.5', 'locTorsoMid': '1.5', 'locTorsoLower': '1.1',
            'locRightArmUpper': '1', 'locLeftArmUpper': '1', 'locRightArmLower': '1', 'locLeftArmLower': '1',
            'adsZoomFov1': '25', 'adsZoomFov2': '25', 'adsZoomFov3': '25',
            'attachViewModel1': '', 'attachWorldModel1': '',
            'attachViewModelOffsetX1': '0', 'attachViewModelOffsetY1': '0', 'attachViewModelOffsetZ1': '0',
            'attachWorldModelOffsetX1': '0', 'attachWorldModelOffsetY1': '0', 'attachWorldModelOffsetZ1': '0'},
    clear_sniper_gadgets=True,
    add_grip=True,

    world='t6_wpn_sniper_as50_mw3_world',
    world_mag='t6_attach_mag_as50_mw3_world',
    world_tpl='t6_wpn_sniper_xpr50_world',
    world_mag_tpl='t6_attach_fastmag_xpr50_world',
    world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_as50_iw5_lod%d.xmodel_export' % i)
                  for i in range(3)],
    world_scope_models=[os.path.join(MW3_ROOT, r'model_export\weapon_as50_scope_iw5_lod0.xmodel_export')] * 3,
    world_shift=(-12.097, -0.0002, -1.4473),
    mw3_world_flash=(23.0502, -0.0002, 0.3634),
    stock_world_flash=(11.7405, 0.0, -0.4555),
    stock_view_rail=4.18,
    stock_world_rail=1.626,

    gun='mw3_as50',
    stock_gun='svu',
    stock_statstable_atts=SVU_STOCK_STATSTABLE_ATTS,
    statstable_key='88',
    add_reflex=True,
    reflex_att='reflex_sniper',   # sniper reflex variant (adsZoomInFrac 0.5), see attachments.py
    optic_keys={'reflex', 'acog', 'ir', 'vzoom'},
    camo_partition=dict(
        asset='camo_mw3_as50',
        base_camo='camo_svu',
        mat_a='mc/mtl_t6_wpn_sniper_as50_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_sniper_as50_mw3_camo2',
        a_shells=[0, 2, 5, 12, 24, 27],
        b_shells=[i for i in range(56) if i not in (0, 2, 5, 12, 22, 24, 27)],
        scope_base_mat='mc/mtl_t6_wpn_mw3_as50_scope',
        scope_src_mat='mc/mtl_weapon_as50_scope',
        scope_gun_mats=('mc/mtl_weapon_as50',),
        scope_mat_a='mc/mtl_t6_wpn_mw3_as50_scope_camo1',
        scope_mat_b='mc/mtl_t6_wpn_mw3_as50_scope_camo2',
        scope_a_shells=[0],
    ),
)

MAKE_SCENE = {
    'as50': dict(
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_as50_iw5_lod0.xmodel_export'),
        scope_model=os.path.join(MW3_ROOT, r'model_export\viewmodel_as50_scope_iw5_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3_ROOT, 'xanim'),
        prefix='viewmodel_as50_',
        anims=['idle', 'fire', 'ads_fire', 'reload', 'reload_empty',
               'pullout', 'putaway', 'pullout_quick', 'putaway_quick',
               'sprint_in', 'sprint_loop', 'sprint_out', 'ads_up', 'ads_down'],
        alias={'ads_fire': 'fire'},
    ),
}

PACK_ANIMS = {
    'as50': dict(
        out_prefix='viewmodel_as50mw3_',
        bo2_ref='viewmodel_hk416_idle',
        extra_bones=['j_bolt', 'j_bullet', 'j_recoil', 'tag_clip', 'tag_brass',
                     'tag_as50_scope', 'tag_acog_2', 'tag_thermal_scope'],
        slow={'sprint_loop': 1.5},
        notes='sounds.GUNS["as50"]["notes"]',
    ),
}

BO2_ONLY = {
    'as50': dict(
        stock_gun='hk416',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_ar_hk416_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        hand_delta=[],
        limit_reach=[],
        reuse={},
    ),
}

ATTACH_ANIMS = {
    'as50': dict(
        stock_gun='svu',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_ar_hk416_view_lod0.glb'),
        add_reflex=True,
        mw3_flash=(35.1473, 0.0, 1.8107),
        stock_flash=(23.3102, 0.0, 2.092),
        optic_shift=(1.2058, 0.015, -0.358),
        optic_extra={'reflex': (3.1, 0.0, -0.587)},
        laser=(17.5, -1.6, 1.8),
        optics={'reflex': 'reflex', 'acog': 'acog', 'ir': 'ir'},
        transfer=[],
        grip=[],
    ),
}
