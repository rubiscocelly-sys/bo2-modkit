"""MW3 AA-12 (iw5_aa12_mp) -> BO2 (weapon mw3_aa12_mp, statstable key 95, mod mp_aa12_mw3)."""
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

GUNS['aa12'] = dict(
    mod='mp_aa12_mw3',
    weapon='mw3_aa12_mp',

    model=os.path.join(MW3_ROOT, r'model_export\viewmodel_aa12_iw5_lod0.xmodel_export'),
    view='t6_wpn_shotty_aa12_mw3_view',
    mag=None,
    view_tpl='t6_wpn_shotty_saiga_view',
    mag_tpl=None,

    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_ar_hk416.json'),
    material='mc/mtl_t6_wpn_shotty_aa12_mw3',
    images={'colorMap': ('weapon_aa12_iw5_col', 'weapon_aa12_mw3_col'),
            'normalMap': ('weapon_aa12_iw5_nml', 'weapon_aa12_mw3_nml'),
            'specularMap': ('~weapon_aa12_iw5_spc-rgb&weap~2fe94956', 'weapon_aa12_mw3_spc')},

    drop_bones=[],
    rename={'tag_sight_on': 'tag_sights'},

    anim_prefix='viewmodel_aa12mw3_',
    anims={
        'idleAnim': 'idle', 'emptyIdleAnim': 'idle',
        'fireAnim': 'fire', 'lastShotAnim': 'fire',
        'adsFireAnim': 'fire_ads', 'adsLastShotAnim': 'fire_ads',
        'reloadAnim': 'reload', 'reloadEmptyAnim': 'reload_empty',
        'raiseAnim': 'pullout', 'emptyRaiseAnim': 'pullout',
        'dropAnim': 'putaway', 'emptyDropAnim': 'putaway',
        'firstRaiseAnim': 'pullout', 'flourishAnim': 'pullout',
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

    mw3_weapon='iw5_aa12_mp',
    times=['adsReloadTransTime', 'adsTransInTime', 'adsTransOutTime',
           'raiseTime', 'dropTime', 'emptyRaiseTime', 'emptyDropTime',
           'firstRaiseTime', 'quickRaiseTime', 'quickDropTime',
           'reloadTime', 'reloadEmptyTime', 'reloadAddTime',
           'sprintInTime', 'sprintLoopTime', 'sprintOutTime'],
    extra={'reloadQuickTime': 'reloadTime',
           'reloadQuickEmptyTime': 'reloadEmptyTime',
           'reloadQuickAddTime': 'reloadAddTime',
           'reloadEmptyAddTime': 'reloadAddTime'},
    displayname='AA-12 (MW3)',
    stats=True,
    fields={'sprintLoopTime': '0.938', 'hideTags': '', 'fireType': 'Full Auto',
            'attachViewModel7': '', 'attachWorldModel7': '', 'worldClipModel': '',
            'attachViewModelOffsetX7': '0', 'attachViewModelOffsetY7': '0', 'attachViewModelOffsetZ7': '0',
            'attachWorldModelOffsetX7': '0', 'attachWorldModelOffsetY7': '0', 'attachWorldModelOffsetZ7': '0',
            'altRaiseAnim': '', 'altDropAnim': '',
            'viewShellEjectEffect': 'weapon/shellejects/fx_shotgun',
            'worldShellEjectEffect': 'weapon/shellejects/fx_shotgun'},

    world='t6_wpn_shotty_aa12_mw3_world',
    world_mag=None,
    world_tpl='t6_wpn_shotty_saiga_world',
    world_mag_tpl=None,
    world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_aa12_iw5_lod%d.xmodel_export' % i)
                  for i in range(3)],
    world_shift=(-7.754, 0.0, -2.342),
    mw3_world_flash=(9.449, 0.0, -0.161),
    stock_world_flash=(17.7123, 0.0, -0.472),
    stock_view_rail=2.261,
    stock_world_rail=1.36,

    gun='mw3_aa12',
    stock_gun='saiga12',
    stock_statstable_atts=SAIGA_STOCK_STATSTABLE_ATTS,
    statstable_key='95',
    optic_keys={'reflex', 'mms'},
    # --- fine-partitioned camo (A = white marble / primary pattern, B = dark gold / secondary solid) ---
    camo_partition=dict(
        asset='camo_mw3_aa12',
        base_camo='camo_saiga',
        mat_a='mc/mtl_t6_wpn_shotty_aa12_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_shotty_aa12_mw3_camo2',
        a_shells=[1, 3, 4, 6],
        b_shells=[i for i in range(34) if i not in (1, 3, 4, 6)],
        b_tri_fn=lambda c: (c[2] < -1.2 and -5.0 < c[0] < 1.0),
    ),
)

_AA12_ANIMS = [
    'idle', 'fire', 'fire_ads', 'reload', 'reload_empty',
    'pullout', 'pullout_quick', 'putaway', 'putaway_quick',
    'sprint_in', 'sprint_loop', 'sprint_out', 'ads_up', 'ads_down',
]

MAKE_SCENE = {
    'aa12': dict(
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_aa12_iw5_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3_ROOT, 'xanim'),
        prefix='viewmodel_aa12_',
        anims=_AA12_ANIMS,
    ),
}

PACK_ANIMS = {
    'aa12': dict(
        out_prefix='viewmodel_aa12mw3_',
        bo2_ref='viewmodel_hk416_idle',
        extra_bones=['j_reload', 'j_bullet', 'j_reload_end', 'tag_clip', 'tag_flash'],
        fps=24,
        slow={'sprint_loop': 1.5},
        notes='sounds.GUNS["aa12"]["notes"]',
    ),
}

BO2_ONLY = {
    'aa12': dict(
        stock_gun='hk416',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_ar_hk416_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        hand_delta=[],
        limit_reach=[],
        reuse={},
    ),
}

ATTACH_ANIMS = {
    'aa12': dict(
        stock_gun='saiga12',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_shotty_saiga_view_lod0.glb'),
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_aa12_iw5_lod0.xmodel_export'),
        mw3_flash=(23.19, 0.0, 1.969),
        stock_flash=(30.3772, 0.0, 0.3044),
        optic_shift=(-1.959, 0.0, 2.301),
        laser=(12.0, -1.5, 1.5),
        optics={'reflex': 'reflex', 'mms': 'mms'},
        grip=[],
        stock_select_fire=False,
        sf_anim_fix=False,
    ),
}
