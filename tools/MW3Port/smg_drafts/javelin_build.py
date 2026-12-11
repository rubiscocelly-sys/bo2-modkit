"""MW3 Javelin (javelin_mp) -> BO2 (weapon javelinmw3_mp, statstable key 120, mod mp_javelin_mw3).

Special features disabled per user request: no lock-on / top-attack (direct-fire unguided rocket).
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

GUNS['javelin'] = dict(
    mod='mp_javelin_mw3',
    weapon='javelinmw3_mp',

    model=os.path.join(MW3_ROOT, r'model_export\viewmodel_javelin_lod0.xmodel_export'),
    view='viewmodel_javelinmw3',
    mag=None,
    mag_tpl=None,
    view_tpl='t6_wpn_launch_smaw_view',

    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_launch_smaw.json'),
    material='mc/mtl_t6_wpn_launch_javelin_mw3',
    material_map={'mc/mtl_weapon_javelin_iw5': 'mc/mtl_t6_wpn_launch_javelin_mw3'},
    images={
        'colorMap': ('javelin_iw5_col', 'javelin_mw3_col'),
        'normalMap': ('javelin_iw5_nml', 'javelin_mw3_nml'),
        'specularMap': ('~javelin_iw5_spc-rgb&javelin_~93015a58', 'javelin_mw3_spc'),
    },

    drop_bones=[],
    rename={},

    anim_prefix='viewmodel_javelinmw3_',
    anims={
        'idleAnim': 'idle',
        'emptyIdleAnim': 'idle',
        # MW3 Javelin has no fire / ads_fire animation; javelin_mp uses viewmodel_javelin_idle
        'fireAnim': 'idle',
        'lastShotAnim': 'idle',
        'adsFireAnim': 'idle',
        'adsLastShotAnim': 'idle',
        'reloadAnim': 'reload',
        'reloadEmptyAnim': 'reload',
        'raiseAnim': 'pullout',
        'emptyRaiseAnim': 'pullout',
        'altRaiseAnim': 'pullout',
        'quickRaiseAnim': 'pullout',
        'firstRaiseAnim': 'pullout_first',
        'dropAnim': 'putaway',
        'emptyDropAnim': 'putaway',
        'altDropAnim': 'putaway',
        'quickDropAnim': 'putaway_fast',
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
    displayname='Javelin (MW3)',
    stats=False,

    world='weapon_javelinmw3',
    world_tpl='t6_wpn_launch_smaw_world',
    world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_javelin_lod%d.xmodel_export' % i)
                  for i in range(3)],
    world_mag=None,
    world_mag_tpl=None,

    gun='javelin',
    stock_gun='smaw',
    no_attachments=True,
    statstable_key='120',
    optic_keys=set(),

    fields={
        'requireLockonToFire': '0',
        'guidedMissileType': 'None',
        'projectileSpeedUp': '0',
        'destabilizationRateTime': '0',  # 1125 ballistics: MW3 javelin never drifts (guided); straight like MW3
        'adsZoomFov1': '25', 'adsZoomFov2': '25', 'adsZoomFov3': '25',  # MW3 adsZoomFov (Claude 1125)
        'sprintLoopTime': '2.12',  # 待 Claude 定 (30f @ 30fps, slow=2 -> 2.0s * 1.06)
        'adsOverlayShader': 'scope_overlay_javelinmw3',  # overlay (hydrogen 1125)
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
        asset='camo_mw3_javelin',
        base_camo='camo_smaw',
        mat_a='mc/mtl_t6_wpn_launch_javelin_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_launch_javelin_mw3_camo2',
        a_shells=[0, 2],
        b_shells=[i for i in range(36) if i not in (0, 2)],
    ),
)

MAKE_SCENE = {
    'javelin': dict(
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_javelin_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3_ROOT, 'xanim'),
        prefix='viewmodel_javelin_',
        anims=[
            'idle', 'ads_up', 'ads_down',
            'pullout', 'pullout_first', 'putaway', 'putaway_fast',
            'reload', 'sprint_in', 'sprint_loop', 'sprint_out',
        ],
        alias={},
    ),
}

PACK_ANIMS = {
    'javelin': dict(
        out_prefix='viewmodel_javelinmw3_',
        bo2_ref='viewmodel_smaw_idle',
        extra_bones=['j_lid', 'tag_clip', 'tag_flash', 'tag_flash_silenced'],
        # Per-anim fps checked via iw5port.load_iw5_anim (all 30 fps):
        #   viewmodel_javelin_ads_down       fps=30, frames=20
        #   viewmodel_javelin_ads_up         fps=30, frames=25
        #   viewmodel_javelin_idle           fps=30, frames=0
        #   viewmodel_javelin_pullout        fps=30, frames=42
        #   viewmodel_javelin_pullout_first  fps=30, frames=68
        #   viewmodel_javelin_putaway        fps=30, frames=23
        #   viewmodel_javelin_putaway_fast   fps=30, frames=7
        #   viewmodel_javelin_reload         fps=30, frames=135
        #   viewmodel_javelin_sprint_in      fps=30, frames=10
        #   viewmodel_javelin_sprint_loop    fps=30, frames=30 (looped=True)
        #   viewmodel_javelin_sprint_out     fps=30, frames=10
        fps=30,
        slow={'sprint_loop': 2},
        notes='TODO',
    ),
}

BO2_ONLY = {
    'javelin': dict(
        stock_gun='smaw',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_launch_smaw_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        limit_reach=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        reuse={},
    ),
}
