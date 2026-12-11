"""MW3 USAS 12 (iw5_usas12_mp) -> BO2 (weapon mw3_usas12_mp, statstable key 99, mod mp_usas12_mw3)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import paths

GAME = paths.GAME
MW3_ROOT = os.path.join(GAME, '素材', 'iw5')
REF = os.path.join(paths.MW3_REF, 'acr_model_swap')
ANIMFORGE = os.path.join(paths.TOOLS, 'AnimForge')

SAIGA_STOCK_STATSTABLE_ATTS = (
    'reflex extbarrel dualclip steadyaim stalker silencer_shotgun extclip_sniper fastads mms'
)

GUNS = {}

GUNS['usas12'] = dict(
    mod='mp_usas12_mw3',
    weapon='mw3_usas12_mp',

    model=os.path.join(MW3_ROOT, r'model_export\viewmodel_usas12_iw5_lod0.xmodel_export'),
    view='t6_wpn_shotty_usas12_mw3_view',
    mag=None,
    view_tpl='t6_wpn_shotty_saiga_view',
    mag_tpl=None,

    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_ar_hk416.json'),
    material='mc/mtl_t6_wpn_shotty_usas12_mw3',
    images={'colorMap': ('usas12_col', 'weapon_usas12_mw3_col'),
            'normalMap': ('usas12_nml', 'weapon_usas12_mw3_nml'),
            'specularMap': ('~usas12_spc-rgb&usas12_cos-l-67', 'weapon_usas12_mw3_spc')},
    extra_materials=[
        dict(material='mc/mtl_t6_wpn_mw3_usas12_rubber',
             images={'colorMap': ('usas12_col', 'weapon_usas12_mw3_col'),
                     'normalMap': ('usas12_nml', 'weapon_usas12_mw3_nml'),
                     'specularMap': ('~usas12_spc-rgb&usas12_cos-l-67', 'weapon_usas12_mw3_spc')}),
    ],
    material_map={
        'mc/mtl_weapon_usas12_rubber': 'mc/mtl_t6_wpn_mw3_usas12_rubber',
    },

    drop_bones=[],
    rename={'tag_sight_on': 'tag_sights'},

    anim_prefix='viewmodel_usas12mw3_',
    anims={
        'idleAnim': 'idle', 'emptyIdleAnim': 'idle',
        'fireAnim': 'fire', 'lastShotAnim': 'fire',
        'adsFireAnim': 'ads_fire', 'adsLastShotAnim': 'ads_fire',
        'reloadAnim': 'reload', 'reloadEmptyAnim': 'reload_empty',
        'raiseAnim': 'pullout', 'emptyRaiseAnim': 'pullout',
        'dropAnim': 'putaway', 'emptyDropAnim': 'putaway',
        'firstRaiseAnim': 'pullout_first', 'flourishAnim': 'pullout_first',
        'quickRaiseAnim': 'pullout_quick', 'quickDropAnim': 'putaway_quick',
        'sprintInAnim': 'sprint_in', 'sprintLoopAnim': 'sprint_loop', 'sprintOutAnim': 'sprint_out',
        'sprintInEmptyAnim': 'sprint_in', 'sprintLoopEmptyAnim': 'sprint_loop', 'sprintOutEmptyAnim': 'sprint_out',
        'crawlInAnim': 'crawl_in', 'crawlForwardAnim': 'crawl_forward',
        'crawlBackAnim': 'crawl_back', 'crawlRightAnim': 'crawl_right',
        'crawlLeftAnim': 'crawl_left', 'crawlOutAnim': 'crawl_out',
        'crawlEmptyInAnim': 'crawl_in', 'crawlEmptyForwardAnim': 'crawl_forward',
        'crawlEmptyBackAnim': 'crawl_back', 'crawlEmptyRightAnim': 'crawl_right',
        'crawlEmptyLeftAnim': 'crawl_left', 'crawlEmptyOutAnim': 'crawl_out',
        'adsUpAnim': 'ads_up', 'adsDownAnim': 'ads_down',
        'dtp_in': 'idle', 'dtp_loop': 'idle', 'dtp_out': 'idle',
    },

    mw3_weapon='iw5_usas12_mp',
    times=['adsReloadTransTime', 'adsTransInTime', 'adsTransOutTime',
           'raiseTime', 'dropTime', 'emptyRaiseTime', 'emptyDropTime',
           'firstRaiseTime', 'quickRaiseTime', 'quickDropTime',
           'reloadTime', 'reloadEmptyTime', 'reloadAddTime',
           'sprintInTime', 'sprintLoopTime', 'sprintOutTime'],
    extra={'reloadQuickTime': 'reloadTime',
           'reloadQuickEmptyTime': 'reloadEmptyTime',
           'reloadQuickAddTime': 'reloadAddTime',
           'reloadEmptyAddTime': 'reloadAddTime'},
    displayname='USAS 12 (MW3)',
    stats=True,
    fields={'sprintLoopTime': '0.869', 'hideTags': '', 'fireType': 'Full Auto',
            'attachViewModel7': '', 'attachWorldModel7': '', 'worldClipModel': '',
            'attachViewModelOffsetX7': '0', 'attachViewModelOffsetY7': '0', 'attachViewModelOffsetZ7': '0',
            'attachWorldModelOffsetX7': '0', 'attachWorldModelOffsetY7': '0', 'attachWorldModelOffsetZ7': '0',
            'altRaiseAnim': '', 'altDropAnim': '',
            'viewShellEjectEffect': 'weapon/shellejects/fx_shotgun',
            'worldShellEjectEffect': 'weapon/shellejects/fx_shotgun'},

    world='t6_wpn_shotty_usas12_mw3_world',
    world_mag=None,
    world_tpl='t6_wpn_shotty_saiga_world',
    world_mag_tpl=None,
    world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_usas12_iw5_lod%d.xmodel_export' % i)
                  for i in range(3)],
    world_shift=(-10.691, 0.0, -2.856),
    mw3_world_flash=(10.97, 0.0, -0.498),
    stock_world_flash=(17.7123, 0.0, -0.472),
    stock_view_rail=2.261,
    stock_world_rail=1.36,

    gun='mw3_usas12',
    stock_gun='saiga12',
    stock_statstable_atts=SAIGA_STOCK_STATSTABLE_ATTS,
    statstable_key='99',
    optic_keys={'reflex', 'mms'},
    # --- fine-partitioned camo (A = white marble / primary pattern, B = dark gold / secondary solid) ---
    camo_partition=dict(
        asset='camo_mw3_usas12',
        base_camo='camo_saiga',
        mat_a='mc/mtl_t6_wpn_shotty_usas12_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_shotty_usas12_mw3_camo2',
        a_shells=[0],
        b_shells=[i for i in range(41) if i not in (0,)],
    ),
)

MAKE_SCENE = {
    'usas12': dict(
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_usas12_iw5_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3_ROOT, 'xanim'),
        prefix='viewmodel_usas12_',
        anims=['idle', 'fire', 'ads_fire', 'reload', 'reload_empty',
               'pullout', 'pullout_first', 'pullout_quick', 'putaway', 'putaway_quick',
               'sprint_in', 'sprint_loop', 'sprint_out', 'ads_up', 'ads_down'],
    ),
}

PACK_ANIMS = {
    'usas12': dict(
        out_prefix='viewmodel_usas12mw3_',
        bo2_ref='viewmodel_hk416_idle',
        extra_bones=['j_reload', 'j_bullet', 'tag_clip', 'tag_flash'],
        slow={'sprint_loop': 1.5},
        notes='sounds.GUNS["usas12"]["notes"]',
    ),
}

BO2_ONLY = {
    'usas12': dict(
        stock_gun='hk416',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_ar_hk416_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        hand_delta=[],
        limit_reach=[],
        reuse={},
    ),
}

ATTACH_ANIMS = {
    'usas12': dict(
        stock_gun='saiga12',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_shotty_saiga_view_lod0.glb'),
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_usas12_iw5_lod0.xmodel_export'),
        mw3_flash=(25.696, 0.0, 1.676),
        stock_flash=(30.3772, 0.0, 0.3044),
        optic_shift=(2.124, 0.0, 3.068),
        laser=(12.0, -1.5, 1.5),
        optics={'reflex': 'reflex', 'mms': 'mms'},
        grip=[],
        stock_select_fire=False,
        sf_anim_fix=False,
    ),
}
