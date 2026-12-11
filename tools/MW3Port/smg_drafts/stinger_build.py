"""MW3 Stinger (stinger_mp) -> BO2 (weapon stingermw3_mp, statstable key 121, mod mp_stinger_mw3).

Keeps air lock-on targeting based on BO2 FHJ-18 (fhj18_mp).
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

GUNS['stinger'] = dict(
    mod='mp_stinger_mw3',
    weapon='stingermw3_mp',

    model=os.path.join(MW3_ROOT, r'model_export\viewmodel_stinger_lod0.xmodel_export'),
    view='viewmodel_stingermw3',
    mag=None,
    mag_tpl=None,
    view_tpl='t6_wpn_launch_fhj18_view',

    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_launch_fhj18.json'),
    material='mc/mtl_t6_wpn_launch_stinger_mw3',
    extra_materials=[
        dict(
            material='mc/mtl_t6_wpn_launch_stinger_mw3_glass',
            material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_launch_usrpg_alpha.json'),
            images={
                'colorMap': ('weapon_stinger_iw5_glass_col', 'weapon_stinger_glass_mw3_col'),
                'normalMap': ('weapon_stinger_iw5_glass_nml', 'weapon_stinger_glass_mw3_nml'),
                'specularMap': ('~weapon_stinger_iw5_glass_spc~b1b44aa5', 'weapon_stinger_glass_mw3_spc'),
            },
            # 1125 user: lens nearly opaque from glare.  usrpg_alpha template = Reflection/Specular 2.5; use the values of
            # the approved MW3 sniper lens ports (barrett / msr / rsass: same technique, 0.2 / 1.0)
            constants={'Reflection_Amount': 0.2, 'Specular_Amount': 1.0},
        ),
    ],
    material_map={
        'mc/mtl_weapon_stinger_iw5': 'mc/mtl_t6_wpn_launch_stinger_mw3',
        'mc/mtl_weapon_stinger_iw5_glass': 'mc/mtl_t6_wpn_launch_stinger_mw3_glass',
    },
    images={
        'colorMap': ('weapon_stinger_iw5_col', 'weapon_stinger_mw3_col'),
        'normalMap': ('weapon_stinger_iw5_nml', 'weapon_stinger_mw3_nml'),
        'specularMap': ('~weapon_stinger_iw5_spc-rgb&w~3bffc303', 'weapon_stinger_mw3_spc'),
    },

    drop_bones=[],
    rename={},

    anim_prefix='viewmodel_stingermw3_',
    anims={
        'idleAnim': 'idle',
        'emptyIdleAnim': 'idle',
        'fireAnim': 'fire',
        'lastShotAnim': 'fire',
        'adsFireAnim': 'ads_fire',
        'adsLastShotAnim': 'ads_fire',
        'reloadAnim': 'reload',
        'reloadEmptyAnim': 'reload',
        'raiseAnim': 'pullout',
        'emptyRaiseAnim': 'pullout',
        'altRaiseAnim': 'pullout',
        'quickRaiseAnim': 'pullout',
        'firstRaiseAnim': 'first_time_pullout',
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
    displayname='Stinger (MW3)',
    stats=False,

    world='weapon_stingermw3',
    world_tpl='t6_wpn_launch_fhj18_world',
    world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_stinger_lod%d.xmodel_export' % i)
                  for i in range(3)],
    world_mag=None,
    world_mag_tpl=None,

    gun='stinger',
    stock_gun='fhj18',
    no_attachments=True,
    statstable_key='121',
    optic_keys=set(),

    fields={
        'requireLockonToFire': '1',
        'guidedMissileType': 'Sidewinder',
        'projectileSpeedUp': '0',
        'destabilizationRateTime': '0',  # 1125 ballistics: MW3 Sidewinder never drifts; BO2 Sidewinder would
        # 1125 audit: fhj18 base keeps lastShotSound = BO2 strela fire; clip 1 -> every shot is the last shot
        'lastShotSound': '', 'lastShotSoundPlayer': '',  # cleared: fireSound* (MW3) plays instead
        'adsZoomFov1': '25', 'adsZoomFov2': '25', 'adsZoomFov3': '25',  # MW3 adsZoomFov (Claude 1125)
        'sprintLoopTime': '2.12',  # 待 Claude 定 (30f @ 30fps, slow=2 -> 2.0s * 1.06)
    },
    # White-Gold A/B fine partition (1126, preview: Camo/whitegold/tools/render_launchers.py)
    camo_partition=dict(
        asset='camo_mw3_stinger',
        base_camo='camo_fhj18',
        mat_a='mc/mtl_t6_wpn_launch_stinger_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_launch_stinger_mw3_camo2',
        a_shells=[15],
        b_shells=[i for i in range(36) if i not in (15,)],
    ),
)

MAKE_SCENE = {
    'stinger': dict(
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_stinger_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3_ROOT, 'xanim'),
        prefix='viewmodel_stinger_',
        # MW3 Stinger has ads_fire only (no separate hip fire) -> alias fire -> ads_fire
        anims=[
            'idle', 'fire', 'ads_fire', 'reload',
            'pullout', 'first_time_pullout', 'putaway',
            'sprint_in', 'sprint_loop', 'sprint_out', 'ads_up', 'ads_down',
        ],
        alias={'fire': 'ads_fire'},
    ),
}

PACK_ANIMS = {
    'stinger': dict(
        out_prefix='viewmodel_stingermw3_',
        # NOTE: viewmodel_fhj18_idle is not present in _modtools\AnimForge\stock\xanim;
        # using viewmodel_smaw_idle (same BO2 launcher viewhands bone list) until fhj18 xanims are dumped.
        bo2_ref='viewmodel_smaw_idle',
        extra_bones=['j_aim', 'tag_flash', 'tag_flash_silenced'],
        # Per-anim fps checked via iw5port.load_iw5_anim (all 30 fps):
        #   viewmodel_stinger_ads_down           fps=30, frames=13
        #   viewmodel_stinger_ads_fire           fps=30, frames=10
        #   viewmodel_stinger_ads_up             fps=30, frames=13
        #   viewmodel_stinger_first_time_pullout fps=30, frames=44
        #   viewmodel_stinger_idle               fps=30, frames=2
        #   viewmodel_stinger_pullout            fps=30, frames=30
        #   viewmodel_stinger_putaway            fps=30, frames=20
        #   viewmodel_stinger_reload             fps=30, frames=100
        #   viewmodel_stinger_sprint_in          fps=30, frames=10
        #   viewmodel_stinger_sprint_loop        fps=30, frames=30 (looped=True)
        #   viewmodel_stinger_sprint_out         fps=30, frames=10
        fps=30,
        slow={'sprint_loop': 2},
        notes='TODO',
    ),
}

BO2_ONLY = {
    'stinger': dict(
        # NOTE: t6_wpn_launch_fhj18_view_lod0.glb and viewmodel_fhj18_* are NOT in
        # _modtools\AnimForge\stock\; fallback to smaw (present in AnimForge\stock\model_export and xanim).
        # (t6_wpn_launch_fhj18_view_lod0.glb exists in _modtools\Camo\shared\gun_models\dump_xmodel\model_export\,
        # but viewmodel_fhj18_* xanims are not extracted yet.)
        stock_gun='smaw',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_launch_smaw_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        limit_reach=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        reuse={},
    ),
}
