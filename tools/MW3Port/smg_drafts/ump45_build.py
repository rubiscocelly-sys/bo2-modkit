"""DRAFT config for MW3 UMP45 -> BO2 (weapon ump45mw3_mp, statstable key 22).

NOT executed by the toolchain: this file only defines the dictionaries to paste into
_modtools\\MW3Port (build_mod.py / make_scene.py / pack_anims.py / bo2_only.py /
attach_anims.py). Nothing here writes to the project directory.

Facts taken from the MW3 assets (measured, not guessed):
  view model   model_export\\viewmodel_ump45_iw5_lod0.xmodel_export   14 bones
  world models model_export\\weapon_ump45_iw5_lod0..2.xmodel_export
  clip model   NONE! There is no weapon_ump45_clip_* file (the MP5 has one, the UMP45 does not).
               The first-person magazine is skinned to tag_clip and split_model() separates it;
               the world magazine is likewise split out of the world mesh.
  bones/tags   j_gun, j_bolt (the bolt; there is NO j_reload), j_string,
               tag_acog_2, tag_brass, tag_clip, tag_eotech, tag_flash, tag_hamr_hybrid,
               tag_heartbeat, tag_red_dot, tag_sight_on, tag_silencer, tag_thermal_scope.
               There is NO tag_sight_off and NO tag_foregrip.
  tag_flash    (16.3280, 0.0, 0.0)          fx muzzle
  tag_silencer (16.3280, 0.0, 0.0)          same point (no separate barrel thread)
  tag_clip     (6.4391, 0.0, -0.9172)       view mag offset
  world tag_clip (-5.2676, 0.0, -1.4434)
  Actions      idle fire fire_ads reload reload_empty pullout putaway sprint_in sprint_loop
               sprint_out ads_up ads_down (+ akimbo L/R set, per-optic ADS, hamr switch)
  Missing      first_time_pullout, putaway_quick, crawl x6, dtp x3, grip_*
  Skin         material mc/mtl_weapon_ump45_iw5, images weapon_ump45_iw5_col /
               weapon_ump45_iw5_nml / ~weapon_ump45_iw5_spc-rgb&wea~8681df49 (single slot)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import paths

GAME = paths.GAME
MW3_ROOT = os.path.join(GAME, '素材', 'iw5')
REF = os.path.join(paths.MW3_REF, 'acr_model_swap')
ANIMFORGE = os.path.join(paths.TOOLS, 'AnimForge')

# =====================================================================================
# build_mod.GUNS['ump45']  (schema = GUNS['mp7'])
# =====================================================================================
GUNS = {}

GUNS['ump45'] = dict(
    mod='mp_ump45_mw3',
    weapon='ump45mw3_mp',

    # --- first person model ---------------------------------------------------------
    model=os.path.join(MW3_ROOT, r'model_export\viewmodel_ump45_iw5_lod0.xmodel_export'),
    view='t6_wpn_smg_ump45_mw3_view',
    mag='t6_wpn_smg_ump45_mw3_clip',
    view_tpl='t6_wpn_smg_mp7_view',
    mag_tpl='t6_attach_mag_mp7_view',

    # --- material / textures --------------------------------------------------------
    # clone the stock BO2 MP7 default material (same material the MP7 port uses)
    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_smg_mp7_camo1.json'),
    material='mc/mtl_t6_wpn_smg_ump45_mw3',
    # (MW3 iwi name, output name) -> build_mod converts IW5 iwi -> dds -> T6 iwi
    images={'colorMap': ('weapon_ump45_iw5_col', 'weapon_ump45_mw3_col'),
            'normalMap': ('weapon_ump45_iw5_nml', 'weapon_ump45_mw3_nml'),
            'specularMap': ('~weapon_ump45_iw5_spc-rgb&wea~8681df49', 'weapon_ump45_mw3_spc')},

    # only tag_sight_on exists (no tag_sight_off) -> rename it for BO2's hideTags tag_sights
    drop_bones=[],
    rename={'tag_sight_on': 'tag_sights'},

    # --- animations -----------------------------------------------------------------
    anim_prefix='viewmodel_ump45mw3_',
    anims={
        'idleAnim': 'idle', 'emptyIdleAnim': 'idle',
        'fireAnim': 'fire', 'lastShotAnim': 'fire',
        'adsFireAnim': 'ads_fire', 'adsLastShotAnim': 'ads_fire',
        'reloadAnim': 'reload', 'reloadEmptyAnim': 'reload_empty',
        'raiseAnim': 'pullout', 'emptyRaiseAnim': 'pullout',
        'dropAnim': 'putaway', 'emptyDropAnim': 'putaway',
        'firstRaiseAnim': 'pullout',        # no first_time_pullout in MW3
        'altRaiseAnim': 'pullout', 'altDropAnim': 'putaway',
        'quickRaiseAnim': 'pullout_quick', 'quickDropAnim': 'putaway',
        'sprintInAnim': 'sprint_in', 'sprintLoopAnim': 'sprint_loop', 'sprintOutAnim': 'sprint_out',
        'crawlInAnim': 'crawl_in', 'crawlForwardAnim': 'crawl_forward', 'crawlBackAnim': 'crawl_back',
        'crawlRightAnim': 'crawl_right', 'crawlLeftAnim': 'crawl_left', 'crawlOutAnim': 'crawl_out',
        'crawlEmptyInAnim': 'crawl_in', 'crawlEmptyForwardAnim': 'crawl_forward',
        'crawlEmptyBackAnim': 'crawl_back', 'crawlEmptyRightAnim': 'crawl_right',
        'crawlEmptyLeftAnim': 'crawl_left', 'crawlEmptyOutAnim': 'crawl_out',
        'dtp_in': 'idle', 'dtp_loop': 'idle', 'dtp_out': 'idle',
    },

    # --- MW3 numbers / times --------------------------------------------------------
    mw3_weapon='iw5_ump45_mp',
    times=['adsReloadTransTime', 'adsTransInTime', 'adsTransOutTime',
           'raiseTime', 'dropTime', 'emptyRaiseTime', 'emptyDropTime',
           'firstRaiseTime', 'quickRaiseTime', 'quickDropTime',
           'reloadTime', 'reloadEmptyTime', 'reloadAddTime',
           'sprintInTime', 'sprintLoopTime', 'sprintOutTime'],
    extra={'reloadQuickTime': 'reloadTime',
           'reloadQuickEmptyTime': 'reloadEmptyTime',
           'reloadQuickAddTime': 'reloadAddTime'},
    displayname='UMP45 (MW3)',
    stats=True,
    fields={'sprintLoopTime': '0.643'},   # 0.579 / 0.9 (9/10 speed)

    # --- third person ---------------------------------------------------------------
    world='t6_wpn_smg_ump45_mw3_world',
    world_mag='t6_wpn_smg_ump45_mw3_clip_world',
    world_tpl='t6_wpn_smg_mp7_world',
    world_mag_tpl='t6_attach_mag_mp7_world',
    world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_ump45_iw5_lod%d.xmodel_export' % i)
                  for i in range(3)],
    # bbox shift view -> world: (-11.7645, -0.2183, 0.1060). The y difference is mesh variance
    # (world y size 3.076 vs view 2.881), so y is forced to 0; tag_flash difference x is
    # -11.273 and differs from the bbox x by ~0.5 in. Needs a third-person in-game check.
    world_shift=(-11.7645, 0.0, 0.1060),
    mw3_world_flash=(5.0550, 0.0, 0.0927),
    stock_world_flash=(0.5467, 0.0, -1.4505),
    stock_view_rail=2.564,
    stock_world_rail=0.587,

    # --- attachments -----------------------------------------------------------------
    gun='ump45mw3',
    stock_gun='mp7',
    stock_statstable_atts='reflex steadyaim_smg silencer_smg dualclip holo grip_smg fastads_smg '
                          'fmj extbarrel rangefinder stalker_smg extclip sf rf_fast mms',
    statstable_key='22',
    optic_keys={'reflex', 'holo', 'rangefinder', 'mms'},
    # no grip_view/grip_* : MW3 UMP45 has no tag_foregrip and no grip actions
    # no fx_models: BO2 MP7 uses fx_pistol_shell (common_mp defines it, shared by pistols)
    camo_partition=dict(
        asset='camo_mw3_ump45',
        base_camo='camo_mp7',
        mat_a='mc/mtl_t6_wpn_smg_ump45_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_smg_ump45_mw3_camo2',
        a_shells=[0, 11],
        b_shells=[i for i in range(51) if i not in (0, 11)],
        b_tri_fn=lambda c: (c[2] < -2.05 and -3.5 < c[0] < 1.8),
    ),
)


# =====================================================================================
# make_scene.GUNS['ump45']
# =====================================================================================
MAKE_SCENE = {
    'ump45': dict(
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_ump45_iw5_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3_ROOT, 'xanim'),
        prefix='viewmodel_ump45_',
        # output action names; alias maps an output name to the real MW3 file suffix
        anims=['idle', 'fire', 'ads_fire', 'reload', 'reload_empty',
               'pullout', 'putaway', 'sprint_in', 'sprint_loop', 'sprint_out', 'ads_up', 'ads_down'],
        alias={'ads_fire': 'fire_ads', 'ads_up': 'ads_up', 'ads_down': 'ads_down'},
    ),
}

# =====================================================================================
# pack_anims.GUNS['ump45']
# =====================================================================================
PACK_ANIMS = {
    'ump45': dict(
        out_prefix='viewmodel_ump45mw3_',
        # UMP45 uses j_bolt, which BO2 mp7 idle does NOT contain (MP7 uses j_reload) -> use the
        # BO2 hk416 idle as the bone template (it has j_bolt and tag_clip); j_string is appended.
        bo2_ref='viewmodel_hk416_idle',
        slow={'sprint_loop': 10 / 9},   # sprint LOOP at 9/10 speed (27 fps)
        extra_bones=['j_string'],
        # single source of truth: sounds_draft.py defines the note translation
        notes='sounds.GUNS["ump45"]["notes"]',
    ),
}

# =====================================================================================
# bo2_only.GUNS['ump45']   (crawl x6 from BO2 mp7, quick/first raise copies)
# =====================================================================================
BO2_ONLY = {
    'ump45': dict(
        stock_gun='mp7',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_smg_mp7_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        # TODO: measure the wrist-vs-j_gun deltas like MP7 (MP7 needed hand_delta=['crawl_left']);
        # not measured in this base-material pass.
        hand_delta=['crawl_left'],
        # MW3 has no first_time_pullout and no putaway_quick; quickDropAnim is the plain putaway.
        # The copies serve the grip/dualclip AnimMap and the copied quick raise.
        reuse={'pullout_quick': 'pullout', 'first_time_pullout': 'pullout'},
    ),
}

# =====================================================================================
# attach_anims.GUNS['ump45']
# =====================================================================================
ATTACH_ANIMS = {
    'ump45': dict(
        stock_gun='mp7',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_smg_mp7_view_lod0.glb'),
        # tag_silencer == tag_flash on the UMP45, so the ordinary muzzle delta works
        mw3_flash=(16.3280, 0.0, 0.0),
        stock_flash=(13.0983, 0.0, 0.4074),
        # TODO: MP7 needed 0 because both models share j_gun coordinates; the UMP45 top geometry
        # is lower (top z 2.895 vs MP7 3.39 under the same mesh rule) -> measure in Blender.
        optic_shift=(0.30, 0.0, -0.505),   # right wrist x -3.422 vs mp7 -3.725; rail top 2.895 vs 3.400 (measured)
        # TODO: BO2 au_mp7_steadyaim offset = (6.462, -0.914, 0.425); placeholder on the UMP45
        laser=(7.5, -0.914, 0.0),
        optics={'reflex': 'reflex', 'holo': 'eotech', 'rangefinder': 'rangefinder', 'mms': 'mms'},
        transfer=['select_fire_in', 'select_fire_out'],
        grip=[],
    ),
}


if __name__ == '__main__':
    for name in ('GUNS', 'MAKE_SCENE', 'PACK_ANIMS', 'BO2_ONLY', 'ATTACH_ANIMS'):
        print('%-12s %s' % (name, sorted(globals()[name])))
