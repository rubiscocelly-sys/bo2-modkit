"""MW3 MSR (iw5_msr_mp) -> BO2 (weapon mw3_msr_mp, statstable key 92, mod mp_msr_mw3)."""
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

GUNS['msr'] = dict(
    mod='mp_msr_mw3',
    weapon='mw3_msr_mp',

    model=os.path.join(MW3_ROOT, r'model_export\viewmodel_remington_msr_iw5_lod0.xmodel_export'),
    scope_model=os.path.join(MW3_ROOT, r'model_export\viewmodel_remington_msr_scope_iw5_lod0.xmodel_export'),
    scope_tag='tag_scope',
    scope_hide_tags='tag_scope',
    replace_is_with_reflex=True,
    reflex_att='reflex_sniper',   # sniper reflex variant (adsZoomInFrac 0.5), see attachments.py
    view='t6_wpn_sniper_msr_mw3_view',
    mag='t6_attach_mag_msr_mw3_view',
    view_tpl='t6_wpn_sniper_dsr50_view',
    mag_tpl='t6_attach_fastmag_dsr50_view',

    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_ar_hk416.json'),
    material='mc/mtl_t6_wpn_sniper_msr_mw3',
    images={'colorMap': ('weapon_remington_msr_col', 'weapon_msr_mw3_col'),
            'normalMap': ('weapon_remington_msr_nml', 'weapon_msr_mw3_nml'),
            'specularMap': ('~weapon_remington_msr_spc-rgb~655e7a06', 'weapon_msr_mw3_spc')},
    extra_materials=[
        dict(material='mc/mtl_t6_wpn_mw3_msr_bipod',
             images={'colorMap': ('weapon_remington_msr_bipod_col', 'weapon_msr_bipod_mw3_col'),
                     'normalMap': ('weapon_remington_msr_bipod_nml', 'weapon_msr_bipod_mw3_nml'),
                     'specularMap': ('~weapon_remington_msr_bipod_s~26dbbe82', 'weapon_msr_bipod_mw3_spc')}),
        dict(material='mc/mtl_t6_wpn_mw3_msr_scope',
             images={'colorMap': ('weapon_remington_msr_scope_col', 'weapon_msr_scope_mw3_col'),
                     'normalMap': ('weapon_remington_msr_scope_nml', 'weapon_msr_scope_mw3_nml'),
                     'specularMap': ('~weapon_remington_msr_scope_s~c85c584d', 'weapon_msr_scope_mw3_spc')}),
        dict(material='mc/mtl_t6_wpn_mw3_msr_lens',
             material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_sniper_ballista_lens.json'),
             images={'colorMap': ('mtl_weapon_scope_lens_col', 'weapon_msr_lens_mw3_col'),
                     'normalMap': ('weapon_remington_msr_scope_nml', 'weapon_msr_scope_mw3_nml'),
                     'specularMap': ('~mtl_weapon_scope_lens_spc-rg~dc55ccbc', 'weapon_msr_lens_mw3_spc')}),
    ],
    material_map={
        'mc/mtl_weapon_remington_msr_bipod': 'mc/mtl_t6_wpn_mw3_msr_bipod',
        'mc/mtl_weapon_remington_msr_scope': 'mc/mtl_t6_wpn_mw3_msr_scope',
        'mc/mtl_weapon_scope_lens': 'mc/mtl_t6_wpn_mw3_msr_lens',
    },

    drop_bones=[],
    rename={},

    anim_prefix='viewmodel_msrmw3_',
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

    mw3_weapon='iw5_msr_mp',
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
    displayname='MSR (MW3)',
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

    world='t6_wpn_sniper_msr_mw3_world',
    world_mag='t6_attach_mag_msr_mw3_world',
    world_tpl='t6_wpn_sniper_dsr50_world',
    world_mag_tpl='t6_attach_fastmag_dsr50_world',
    world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_remington_msr_iw5_lod%d.xmodel_export' % i)
                  for i in range(3)],
    world_scope_models=[os.path.join(MW3_ROOT, r'model_export\weapon_remington_msr_scope_iw5_lod0.xmodel_export')] * 3,
    world_shift=(-5.9635, 0.0, -1.5357),
    mw3_world_flash=(30.3418, 0.0, 0.0165),
    stock_world_flash=(24.2112, 0.0, 0.0),
    stock_view_rail=3.346,
    stock_world_rail=0.974,

    gun='mw3_msr',
    stock_gun='ballista',
    stock_statstable_atts=BALLISTA_REFLEX_STATSTABLE_ATTS,
    statstable_key='92',
    optic_keys={'reflex', 'acog', 'ir', 'vzoom'},
    camo_partition=dict(
        asset='camo_mw3_msr',
        base_camo='camo_ballista',
        mat_a='mc/mtl_t6_wpn_sniper_msr_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_sniper_msr_mw3_camo2',
        a_shells=[0, 1, 3, 4, 8, 17],
        b_shells=[i for i in range(103) if i not in (0, 1, 3, 4, 8, 17)],
        scope_base_mat='mc/mtl_t6_wpn_mw3_msr_scope',
        scope_src_mat='mc/mtl_weapon_remington_msr_scope',
        scope_mat_a='mc/mtl_t6_wpn_mw3_msr_scope_camo1',
        scope_mat_b='mc/mtl_t6_wpn_mw3_msr_scope_camo2',
        scope_a_shells=[0],
    ),
)

MAKE_SCENE = {
    'msr': dict(
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_remington_msr_iw5_lod0.xmodel_export'),
        scope_model=os.path.join(MW3_ROOT, r'model_export\viewmodel_remington_msr_scope_iw5_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3_ROOT, 'xanim'),
        prefix='viewmodel_msr_',
        anims=['idle', 'fire', 'ads_fire', 'rechamber', 'ads_rechamber', 'reload', 'reload_empty',
               'pullout', 'putaway', 'pullout_quick', 'putaway_quick',
               'sprint_in', 'sprint_loop', 'sprint_out', 'ads_up', 'ads_down'],
        alias={'ads_fire': 'fire', 'ads_rechamber': 'rechamber_ads'},
    ),
}

PACK_ANIMS = {
    'msr': dict(
        out_prefix='viewmodel_msrmw3_',
        bo2_ref='viewmodel_hk416_idle',
        extra_bones=['j_bolt', 'j_le_bipod', 'j_ri_bipod', 'j_ring', 'tag_clip', 'tag_brass',
                     'tag_scope', 'tag_acog_2', 'tag_thermal_scope'],
        slow={'sprint_loop': 1.5},
        notes='sounds.GUNS["msr"]["notes"]',
    ),
}

BO2_ONLY = {
    'msr': dict(
        stock_gun='hk416',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_ar_hk416_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        hand_delta=[],
        limit_reach=[],
        reuse={},
    ),
}

ATTACH_ANIMS = {
    'msr': dict(
        stock_gun='ballista',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_ar_hk416_view_lod0.glb'),
        replace_is_with_reflex=True,
        mw3_flash=(36.3054, 0.0, 1.5522),
        stock_flash=(35.2001, 0.0, 2.1511),
        optic_shift=(1.2352, 0.0, -0.5981),
        optic_extra={'reflex': (4.6, 0.0, -1.10)},
        laser=(17.5, -1.6, 1.4),
        optics={'reflex': 'reflex', 'acog': 'acog', 'ir': 'ir'},
        transfer=[],
        grip=[],
    ),
}
