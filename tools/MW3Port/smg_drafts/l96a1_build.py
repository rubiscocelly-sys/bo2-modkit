"""MW3 L118A / L96A1 (iw5_l96a1_mp) -> BO2 (weapon mw3_l96a1_mp, statstable key 91, mod mp_l96a1_mw3)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import paths

GAME = paths.GAME
MW3_ROOT = os.path.join(GAME, '素材', 'iw5')
REF = os.path.join(paths.MW3_REF, 'acr_model_swap')
ANIMFORGE = os.path.join(paths.TOOLS, 'AnimForge')

BALLISTA_REFLEX_STATSTABLE_ATTS = (
    'silencer swayreduc vzoom dualclip fmj acog_sniper extclip_sniper steadyaim_smg ir reflex'
)

GUNS = {}

GUNS['l96a1'] = dict(
    mod='mp_l96a1_mw3',
    weapon='mw3_l96a1_mp',

    model=os.path.join(MW3_ROOT, r'model_export\viewmodel_l96a1_iw5_lod0.xmodel_export'),
    scope_model=os.path.join(MW3_ROOT, r'model_export\viewmodel_l96a1_scope_iw5_lod0.xmodel_export'),
    scope_tag='tag_scope',
    scope_hide_tags='tag_scope',
    replace_is_with_reflex=True,
    reflex_att='reflex_sniper',   # sniper reflex variant (adsZoomInFrac 0.5), see attachments.py
    view='t6_wpn_sniper_l96a1_mw3_view',
    mag='t6_attach_mag_l96a1_mw3_view',
    view_tpl='t6_wpn_sniper_ballista_view',
    mag_tpl='t6_attach_fastmag_ballista_view',

    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_ar_hk416.json'),
    material='mc/mtl_t6_wpn_sniper_l96a1_mw3',
    images={'colorMap': ('weapon_l_96_a1_col', 'weapon_l96a1_mw3_col'),
            'normalMap': ('weapon_l_96_a1_nml', 'weapon_l96a1_mw3_nml'),
            'specularMap': ('~weapon_l_96_a1_spc-rgb&weapo~8180928d', 'weapon_l96a1_mw3_spc')},
    extra_materials=[
        dict(material='mc/mtl_t6_wpn_mw3_l96a1_scope',
             images={'colorMap': ('weapon_m14ebr_iw5_scope_col', 'weapon_l96a1_scope_mw3_col'),
                     'normalMap': ('weapon_m14ebr_iw5_scope_nml', 'weapon_l96a1_scope_mw3_nml'),
                     'specularMap': ('~weapon_m14ebr_iw5_scope_spc-~7370a692', 'weapon_l96a1_scope_mw3_spc')}),
        dict(material='mc/mtl_t6_wpn_mw3_l96a1_glass',
             material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_sniper_ballista_lens.json'),
             images={'colorMap': ('mtl_weapon_scope_lens_col', 'weapon_l96a1_glass_mw3_col'),
                     'normalMap': ('weapon_m14ebr_iw5_scope_nml', 'weapon_l96a1_scope_mw3_nml'),
                     'specularMap': ('~mtl_weapon_scope_lens_spc-rg~dc55ccbc', 'weapon_l96a1_glass_mw3_spc')}),
    ],
    material_map={
        'mc/mtl_weapon_m14ebr_iw5_scope': 'mc/mtl_t6_wpn_mw3_l96a1_scope',
        'mc/mtl_weapon_m14scope_glass': 'mc/mtl_t6_wpn_mw3_l96a1_glass',
        'mc/mtl_weapon_m14scope_glass2': 'mc/mtl_t6_wpn_mw3_l96a1_glass',
    },

    drop_bones=[],
    rename={},

    anim_prefix='viewmodel_l96a1mw3_',
    anims={
        'idleAnim': 'idle', 'emptyIdleAnim': 'idle',
        'fireAnim': 'fire', 'lastShotAnim': 'fire',
        'adsFireAnim': 'ads_fire', 'adsLastShotAnim': 'ads_fire',
        'rechamberAnim': 'rechamber', 'adsRechamberAnim': 'ads_rechamber',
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

    mw3_weapon='iw5_l96a1_mp',
    times=['adsReloadTransTime', 'adsTransInTime', 'adsTransOutTime',
           'raiseTime', 'dropTime', 'emptyRaiseTime', 'emptyDropTime',
           'firstRaiseTime', 'quickRaiseTime', 'quickDropTime',
           'reloadTime', 'reloadEmptyTime', 'reloadAddTime',
           'rechamberTime', 'rechamberBoltTime',
           'sprintInTime', 'sprintLoopTime', 'sprintOutTime'],
    extra={'reloadQuickTime': 'reloadTime',
           'reloadQuickEmptyTime': 'reloadEmptyTime',
           'reloadQuickAddTime': 'reloadAddTime',
           'reloadEmptyAddTime': 'reloadAddTime'},
    displayname='L118A (MW3)',
    stats=True,
    fields={'sprintLoopTime': '0.869', 'hideTags': '',
            'adsViewKickCenterDuckedScale': '1.5', 'adsViewKickCenterProneScale': '1.9', 'idleCrouchFactor': '0.9', 'idleProneFactor': '0.5',
            'altRaiseAnim': '', 'altDropAnim': '', 'boltAction': '1',
            'locHelmet': '1.5', 'locNeck': '1.5', 'locTorsoUpper': '1.5', 'locTorsoMid': '1.5', 'locTorsoLower': '1.1',
            'locRightArmUpper': '1', 'locLeftArmUpper': '1', 'locRightArmLower': '1', 'locLeftArmLower': '1',
            'attachViewModel1': '', 'attachWorldModel1': '',
            'attachViewModelOffsetX1': '0', 'attachViewModelOffsetY1': '0', 'attachViewModelOffsetZ1': '0',
            'attachWorldModelOffsetX1': '0', 'attachWorldModelOffsetY1': '0', 'attachWorldModelOffsetZ1': '0'},
    clear_sniper_gadgets=True,
    add_grip=True,

    world='t6_wpn_sniper_l96a1_mw3_world',
    world_mag='t6_attach_mag_l96a1_mw3_world',
    world_tpl='t6_wpn_sniper_ballista_world',
    world_mag_tpl='t6_attach_fastmag_ballista_world',
    world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_l96a1_iw5_lod%d.xmodel_export' % i)
                  for i in range(3)],
    world_scope_models=[os.path.join(MW3_ROOT, r'model_export\weapon_l96a1_scope_iw5_lod0.xmodel_export')] * 3,
    world_shift=(-9.1671, 0.0, -1.5737),
    mw3_world_flash=(33.8059, 0.0, 0.554),
    stock_world_flash=(24.2112, 0.0, 0.0),
    stock_view_rail=3.346,
    stock_world_rail=0.974,

    gun='mw3_l96a1',
    stock_gun='ballista',
    stock_statstable_atts=BALLISTA_REFLEX_STATSTABLE_ATTS,
    statstable_key='91',
    optic_keys={'reflex', 'acog', 'ir', 'vzoom'},
    # White-Gold A/B fine partition (1126, preview: Camo/whitegold/tools/render_launchers.py)
    camo_partition=dict(
        asset='camo_mw3_l96a1',
        base_camo='camo_dsr50',
        mat_a='mc/mtl_t6_wpn_sniper_l96a1_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_sniper_l96a1_mw3_camo2',
        a_shells=[0, 1, 4, 10, 13],
        b_shells=[i for i in range(27) if i not in (0, 1, 4, 10, 13)],
        scope_base_mat='mc/mtl_t6_wpn_mw3_l96a1_scope',
        scope_src_mat='mc/mtl_weapon_m14ebr_iw5_scope',
        scope_mat_a='mc/mtl_t6_wpn_mw3_l96a1_scope_camo1',
        scope_mat_b='mc/mtl_t6_wpn_mw3_l96a1_scope_camo2',
        scope_a_shells=[0],
    ),
)

MAKE_SCENE = {
    'l96a1': dict(
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_l96a1_iw5_lod0.xmodel_export'),
        scope_model=os.path.join(MW3_ROOT, r'model_export\viewmodel_l96a1_scope_iw5_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3_ROOT, 'xanim'),
        prefix='viewmodel_l96_',
        anims=['idle', 'fire', 'ads_fire', 'rechamber', 'ads_rechamber', 'reload', 'reload_empty',
               'pullout', 'putaway', 'pullout_quick', 'putaway_quick',
               'sprint_in', 'sprint_loop', 'sprint_out', 'ads_up', 'ads_down'],
        alias={'ads_fire': 'fire', 'ads_rechamber': 'rechamber_ads'},
    ),
}

PACK_ANIMS = {
    'l96a1': dict(
        out_prefix='viewmodel_l96a1mw3_',
        bo2_ref='viewmodel_hk416_idle',
        extra_bones=['j_bolt', 'j_reload', 'j_reload_pullback', 'j_ring', 'tag_clip', 'tag_brass',
                     'tag_scope', 'tag_acog_2', 'tag_thermal_scope'],
        slow={'sprint_loop': 1.5},
        notes='sounds.GUNS["l96a1"]["notes"]',
    ),
}

BO2_ONLY = {
    'l96a1': dict(
        stock_gun='hk416',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_ar_hk416_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        hand_delta=[],
        limit_reach=[],
        reuse={},
    ),
}

ATTACH_ANIMS = {
    'l96a1': dict(
        stock_gun='ballista',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_ar_hk416_view_lod0.glb'),
        replace_is_with_reflex=True,
        mw3_flash=(42.973, 0.0, 2.1277),
        stock_flash=(35.2001, 0.0, 2.1511),
        optic_shift=(1.0831, 0.0, -0.5981),
        optic_extra={'reflex': (4.6, 0.0, -1.33)},
        laser=(17.5, -1.6, 1.9),
        optics={'reflex': 'reflex', 'acog': 'acog', 'ir': 'ir'},
        transfer=[],
        grip=[],
    ),
}
