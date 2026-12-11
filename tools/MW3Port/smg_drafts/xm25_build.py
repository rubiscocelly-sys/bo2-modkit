"""MW3 XM25 (iw5_xm25_mp) -> BO2 (weapon xm25mw3_mp, statstable key 122, mod mp_xm25_mw3).

Special features disabled per user request: no airburst (4-round mag, bolt rechamber impact grenade launcher).
Skeleton based on usrpg_mp; projectile/explosion based on m320mw3_mp.
Sound bank / notetrack mapping is TODO (handled in another task).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import paths

GAME = paths.GAME
MW3_ROOT = os.path.join(GAME, '素材', 'iw5')
REF = os.path.join(paths.MW3_REF, 'acr_model_swap')
ANIMFORGE = os.path.join(paths.TOOLS, 'AnimForge')

GUNS = {}

GUNS['xm25'] = dict(
    mod='mp_xm25_mw3',
    weapon='xm25mw3_mp',

    model=os.path.join(MW3_ROOT, r'model_export\viewmodel_xm25_lod0.xmodel_export'),
    view='viewmodel_xm25mw3',
    mag=None,
    mag_tpl=None,
    view_tpl='t6_wpn_launch_usrpg_view',

    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_launch_usrpg.json'),
    material='mc/mtl_t6_wpn_launch_xm25_mw3',
    material_map={'mc/mtl_weapon_xm25': 'mc/mtl_t6_wpn_launch_xm25_mw3'},
    images={
        'colorMap': ('weapon_xm25_col', 'weapon_xm25_mw3_col'),
        'normalMap': ('weapon_xm25_nml', 'weapon_xm25_mw3_nml'),
        'specularMap': ('~weapon_xm25_spc-rgb&weapon_x~dc50d0ce', 'weapon_xm25_mw3_spc'),
    },

    drop_bones=[],
    rename={},

    anim_prefix='viewmodel_xm25mw3_',
    anims={
        'idleAnim': 'idle',
        'emptyIdleAnim': 'idle',
        'fireAnim': 'fire',
        'lastShotAnim': 'fire',
        'adsFireAnim': 'ads_fire',
        'adsLastShotAnim': 'ads_fire',
        'rechamberAnim': 'rechamber',
        'adsRechamberAnim': 'ads_rechamber',
        'reloadAnim': 'reload_empty',
        'reloadEmptyAnim': 'reload_empty',
        'raiseAnim': 'pullout',
        'emptyRaiseAnim': 'pullout',
        'altRaiseAnim': 'pullout',
        'quickRaiseAnim': 'pullout',
        'firstRaiseAnim': 'pullout',
        'dropAnim': 'putaway',
        'emptyDropAnim': 'putaway',
        'altDropAnim': 'putaway',
        'quickDropAnim': 'putaway',
        'sprintInAnim': 'sprint_in',
        'sprintLoopAnim': 'sprint_loop',
        'sprintOutAnim': 'sprint_out',
        'sprintInEmptyAnim': 'sprint_in',
        'sprintLoopEmptyAnim': 'sprint_loop',
        'sprintOutEmptyAnim': 'sprint_out',
        'crawlInAnim': 'crawl_in',
        'crawlForwardAnim': 'crawl_forward',
        'crawlBackAnim': 'crawl_back',
        'crawlRightAnim': 'crawl_right',
        'crawlLeftAnim': 'crawl_left',
        'crawlOutAnim': 'crawl_out',
        'crawlEmptyInAnim': 'crawl_in',
        'crawlEmptyForwardAnim': 'crawl_forward',
        'crawlEmptyBackAnim': 'crawl_back',
        'crawlEmptyRightAnim': 'crawl_right',
        'crawlEmptyLeftAnim': 'crawl_left',
        'crawlEmptyOutAnim': 'crawl_out',
        'adsUpAnim': 'ads_up',
        'adsDownAnim': 'ads_down',
        'dtp_in': 'idle',
        'dtp_loop': 'idle',
        'dtp_out': 'idle',
        'dtp_empty_in': 'idle',
        'dtp_empty_loop': 'idle',
        'dtp_empty_out': 'idle',
    },

    mw3_weapon=None,
    times=[],
    extra={},
    displayname='XM25 (MW3)',
    stats=False,

    world='weapon_xm25mw3',
    world_tpl='t6_wpn_launch_usrpg_world',
    world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_xm25_lod%d.xmodel_export' % i)
                  for i in range(3)],
    world_mag=None,
    world_mag_tpl=None,

    gun='xm25',
    stock_gun='usrpg',
    no_attachments=True,
    statstable_key='122',
    optic_keys=set(),

    fields={
        'boltAction': '1',
        'rechamberTime': '1.1',
        'rechamberBoltTime': '1.1',
        'clipSize': '4',
        'projectileSpeedUp': '10',
        # 1125 user: XM25 as a gravity grenade, speed unchanged (2500).  Same as M320: Ballistic = gravity arc, no drift
        # (MW3 itself flies it flat as a rocket).  speedUp 10 like M320 / BO2 GLs (MW3's 1000 would lob it 22 deg up).
        'guidedMissileType': 'Ballistic', 'destabilizationRateTime': '0',
        'adsZoomFov1': '40', 'adsZoomFov2': '40', 'adsZoomFov3': '40',  # MW3 adsZoomFov (Claude 1125)
        'sprintLoopTime': '1.13',  # 待 Claude 定 (16f @ 30fps, slow=2 -> 1.067s * 1.06)
        'adsOverlayShader': 'scope_overlay_xm25mw3',     # overlay (hydrogen 1125)
        'adsOverlayShaderLowRes': '',                    # overlay (hydrogen 1125)
        'adsOverlayReticle': 'crosshair',                # overlay (hydrogen 1125)
        'adsOverlayInterface': 'None',                   # overlay (hydrogen 1125)
        'adsOverlayWidth': '1920',                       # overlay (hydrogen 1125)
        'adsOverlayHeight': '480',                       # overlay (hydrogen 1125)
        'adsOverlayAlphaScale': '1',                     # overlay (hydrogen 1125)
        'adsZoomInFrac': '0',                            # overlay (hydrogen 1125)
        'adsZoomOutFrac': '0.05',                        # overlay (hydrogen 1125)
    },
    # White-Gold A/B fine partition (1126, preview: Camo/whitegold/tools/render_launchers.py)
    camo_partition=dict(
        asset='camo_mw3_xm25',
        base_camo='camo_usrpg',
        mat_a='mc/mtl_t6_wpn_launch_xm25_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_launch_xm25_mw3_camo2',
        a_shells=[0, 1, 4],
        b_shells=[i for i in range(60) if i not in (0, 1, 4)],
    ),
)

MAKE_SCENE = {
    'xm25': dict(
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_xm25_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3_ROOT, 'xanim'),
        prefix='viewmodel_xm25_',
        # MW3 XM25 has fire only (adsFireAnim = fire) -> alias ads_fire -> fire;
        # has rechamber, ads_rechamber, reload_empty (no non-empty reload)
        anims=[
            'idle', 'fire', 'ads_fire', 'rechamber', 'ads_rechamber', 'reload_empty',
            'pullout', 'putaway',
            'sprint_in', 'sprint_loop', 'sprint_out', 'ads_up', 'ads_down',
        ],
        alias={'ads_fire': 'fire'},
    ),
}

PACK_ANIMS = {
    'xm25': dict(
        out_prefix='viewmodel_xm25mw3_',
        bo2_ref='viewmodel_usrpg_idle',
        extra_bones=['j_reload', 'tag_brass', 'tag_flash'],
        # Per-anim fps checked via iw5port.load_iw5_anim (all 30 fps):
        #   viewmodel_xm25_ads_down      fps=30, frames=12
        #   viewmodel_xm25_ads_rechamber fps=30, frames=37
        #   viewmodel_xm25_ads_up        fps=30, frames=11
        #   viewmodel_xm25_fire          fps=30, frames=18
        #   viewmodel_xm25_idle          fps=30, frames=1
        #   viewmodel_xm25_pullout       fps=30, frames=30
        #   viewmodel_xm25_putaway       fps=30, frames=15
        #   viewmodel_xm25_rechamber     fps=30, frames=37
        #   viewmodel_xm25_reload_empty  fps=30, frames=133
        #   viewmodel_xm25_sprint_in     fps=30, frames=6
        #   viewmodel_xm25_sprint_loop   fps=30, frames=16 (looped=True)
        #   viewmodel_xm25_sprint_out    fps=30, frames=9
        fps=30,
        slow={'sprint_loop': 2},
        notes='TODO',
    ),
}

BO2_ONLY = {
    'xm25': dict(
        stock_gun='usrpg',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_launch_usrpg_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        limit_reach=['crawl_left', 'crawl_right'],
        reuse={},
    ),
}
