"""DRAFT config for MW3 MP5 -> BO2 (weapon mp5mw3_mp, statstable key 21).

NOT executed by the toolchain: this file only defines the dictionaries to paste into
_modtools\\MW3Port (build_mod.py / make_scene.py / pack_anims.py / bo2_only.py /
attach_anims.py). Nothing here writes to the project directory.

Facts taken from the MW3 assets (measured, not guessed):
  view model   model_export\\viewmodel_mp5_iw5_lod0.xmodel_export   18 bones
  world models model_export\\weapon_mp5_iw5_lod0..2.xmodel_export
  clip model   model_export\\weapon_mp5_clip_lod0..2.xmodel_export  (world only; the
               first-person magazine is skinned to tag_clip inside the view model -> split_model()
               separates it at build time)
  bones/tags   j_gun, j_clip_release, j_reload (charging handle; there is NO j_bolt),
               j_front_strap_base/j_rear_strap_base/j_front_strap/j_rear_strap,
               tag_acog_2, tag_brass, tag_clip, tag_eotech, tag_flash, tag_foregrip,
               tag_hamr_hybrid, tag_red_dot, tag_sight_on, tag_silencer, tag_thermal_scope.
               There is NO tag_sight_off. tag_foregrip exists, but MW3 MP5 has NO grip
               actions (no viewmodel_mp5_grip_*) -> grip=[] rule.
  tag_flash    (17.2377, 0.8117, 2.2658)   fx muzzle
  tag_silencer (14.2113, 0.0, 2.2685)      suppressor mount (barrel thread, behind tag_flash)
  tag_clip     (4.7097, 0.0, 0.4705)       view mag offset
  world tag_clip (-5.8525, 0.0, -1.8338)
  Actions      idle fire new_ads_fire first_time_pullout reload reload_empty pullout putaway
               sprint_in sprint_loop sprint_out new_ads_up new_ads_down (+ per-optic ADS)
  Missing      putaway_quick, crawl x6, dtp x3, grip_*
  Skin         material mc/mtl_weapon_mp5_new, images weapon_mp5_new_col / weapon_mp5_new_nml /
               ~weapon_mp5_new_spc-rgb&weapo~5b226dd0 ; second slot
               mc/mtl_weapon_mp5_new_iron_sight (build_mod maps every material slot to the
               single new material, so the iron sight loses its separate shader)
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
# build_mod.GUNS['mp5']  (schema = GUNS['mp7'])
# =====================================================================================
GUNS = {}

GUNS['mp5'] = dict(
    mod='mp_mp5_mw3',
    weapon='mp5mw3_mp',

    # --- first person model ---------------------------------------------------------
    model=os.path.join(MW3_ROOT, r'model_export\viewmodel_mp5_iw5_lod0.xmodel_export'),
    view='t6_wpn_smg_mp5_mw3_view',
    mag='t6_wpn_smg_mp5_mw3_clip',
    view_tpl='t6_wpn_smg_mp7_view',
    mag_tpl='t6_attach_mag_mp7_view',

    # --- material / textures --------------------------------------------------------
    # clone the stock BO2 MP7 default material (there is no plain mc/mtl_t6_wpn_smg_mp7)
    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_smg_mp7_camo1.json'),
    material='mc/mtl_t6_wpn_smg_mp5_mw3',
    # (MW3 iwi name, output name) -> build_mod converts IW5 iwi -> dds -> T6 iwi
    images={'colorMap': ('weapon_mp5_new_col', 'weapon_mp5_mw3_col'),
            'normalMap': ('weapon_mp5_new_nml', 'weapon_mp5_mw3_nml'),
            'specularMap': ('~weapon_mp5_new_spc-rgb&weapo~5b226dd0', 'weapon_mp5_mw3_spc')},

    # only tag_sight_on exists (no tag_sight_off) -> rename it for BO2's hideTags tag_sights
    drop_bones=[],
    rename={'tag_sight_on': 'tag_sights'},

    # --- animations -----------------------------------------------------------------
    anim_prefix='viewmodel_mp5mw3_',
    anims={
        'idleAnim': 'idle', 'emptyIdleAnim': 'idle',
        'fireAnim': 'fire', 'lastShotAnim': 'fire',
        'adsFireAnim': 'ads_fire', 'adsLastShotAnim': 'ads_fire',
        'reloadAnim': 'reload', 'reloadEmptyAnim': 'reload_empty',
        'raiseAnim': 'pullout', 'emptyRaiseAnim': 'pullout',
        'dropAnim': 'putaway', 'emptyDropAnim': 'putaway',
        'firstRaiseAnim': 'first_time_pullout',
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
    mw3_weapon='iw5_mp5_mp',
    times=['adsReloadTransTime', 'adsTransInTime', 'adsTransOutTime',
           'raiseTime', 'dropTime', 'emptyRaiseTime', 'emptyDropTime',
           'firstRaiseTime', 'quickRaiseTime', 'quickDropTime',
           'reloadTime', 'reloadEmptyTime', 'reloadAddTime',
           'sprintInTime', 'sprintLoopTime', 'sprintOutTime'],
    extra={'reloadQuickTime': 'reloadTime',
           'reloadQuickEmptyTime': 'reloadEmptyTime',
           'reloadQuickAddTime': 'reloadAddTime'},
    displayname='MP5 (MW3)',
    stats=True,
    fields={'sprintLoopTime': '0.643'},   # 0.579 / 0.9 (9/10 speed)

    # --- third person ---------------------------------------------------------------
    world='t6_wpn_smg_mp5_mw3_world',
    world_mag='t6_wpn_smg_mp5_mw3_clip_world',
    world_tpl='t6_wpn_smg_mp7_world',
    world_mag_tpl='t6_attach_mag_mp7_world',
    world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_mp5_iw5_lod%d.xmodel_export' % i)
                  for i in range(3)],
    # bbox shift view -> world: (-10.0293, -0.0002, -1.7292). NOT the tag_flash difference
    # (-12.9199, -0.8117, -1.9103): the MP5 world mesh is a different (779 vs 1674 vert) mesh
    # and its tag_flash sits ~2.4 in behind the muzzle. Needs a third-person in-game check.
    world_shift=(-10.0293, 0.0, -1.7292),
    mw3_world_flash=(4.3178, 0.0, 0.3555),
    stock_world_flash=(0.5467, 0.0, -1.4505),
    stock_view_rail=2.564,
    stock_world_rail=0.587,

    # --- attachments -----------------------------------------------------------------
    gun='mp5mw3',
    stock_gun='mp7',
    stock_statstable_atts='reflex steadyaim_smg silencer_smg dualclip holo grip_smg fastads_smg '
                          'fmj extbarrel rangefinder stalker_smg extclip sf rf_fast mms',
    statstable_key='21',
    optic_keys={'reflex', 'holo', 'rangefinder', 'mms'},
    # --- fine-partitioned camo (A = white marble / primary pattern, B = dark gold / secondary solid) ---
    camo_partition=dict(
        asset='camo_mp5mw3',
        base_camo='camo_mp7',
        mat_a='mc/mtl_t6_wpn_smg_mp5_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_smg_mp5_mw3_camo2',
        a_shells=sorted({0, 10, 12, 15, 19, 20, 21, 28, 32, 33, 42, 44} | set(range(49, 77))),
        b_shells=[
            1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 13, 14, 16, 17, 18,
            22, 23, 24, 25, 26, 27, 29, 30, 31, 34, 35, 36, 37, 38,
            39, 40, 41, 43, 45, 46, 47, 48, 77, 78,
        ],
        whitegold_raw=os.path.join(paths.TOOLS, 'Camo', 'whitegold', 'build', 'raw'),
    ),
    # no grip_view/grip_world/grip_* : MW3 MP5 has a tag_foregrip and a separate mp5k foregrip
    # model, but NO grip actions -> BO2 grip attachment = stats only (grip=[] rule)
    # no fx_models: BO2 MP7 uses fx_pistol_shell (common_mp defines it, shared by pistols)
)


# =====================================================================================
# make_scene.GUNS['mp5']
# =====================================================================================
MAKE_SCENE = {
    'mp5': dict(
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_mp5_iw5_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3_ROOT, 'xanim'),
        prefix='viewmodel_mp5_',
        # output action names; alias maps an output name to the real MW3 file suffix
        anims=['idle', 'fire', 'ads_fire', 'first_time_pullout', 'reload', 'reload_empty',
               'pullout', 'putaway', 'sprint_in', 'sprint_loop', 'sprint_out', 'ads_up', 'ads_down'],
        alias={'ads_fire': 'new_ads_fire', 'ads_up': 'new_ads_up', 'ads_down': 'new_ads_down'},
    ),
}

# =====================================================================================
# pack_anims.GUNS['mp5']
# =====================================================================================
PACK_ANIMS = {
    'mp5': dict(
        out_prefix='viewmodel_mp5mw3_',
        # BO2 mp7 idle already has j_reload + tag_clip (the MP5 charging handle and mag bone).
        # It lacks the MP5-only bones below -> extra_bones appends them in ref order.
        bo2_ref='viewmodel_mp7_idle',
        slow={'sprint_loop': 10 / 9},   # sprint LOOP at 9/10 speed (27 fps)
        extra_bones=['j_clip_release', 'j_front_strap_base', 'j_rear_strap_base',
                     'j_front_strap', 'j_rear_strap'],
        # single source of truth: sounds_draft.py defines the note translation
        notes='sounds.GUNS["mp5"]["notes"]',
    ),
}

# =====================================================================================
# bo2_only.GUNS['mp5']   (crawl x6 from BO2 mp7, quick pullout copy)
# =====================================================================================
BO2_ONLY = {
    'mp5': dict(
        stock_gun='mp7',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_smg_mp7_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out'],
        # TODO: measure the wrist-vs-j_gun deltas like MP7 (MP7 needed hand_delta=['crawl_left']);
        # not measured in this base-material pass.
        hand_delta=['crawl_left'],
        # MW3 has no putaway_quick; quickDropAnim is the plain putaway. first_time_pullout is a
        # real MW3 action here, but the grip-au AnimMap still asks for the copied name, so keep
        # the reuse copy (it is identical to pullout).
        reuse={'pullout_quick': 'pullout'},
    ),
}

# =====================================================================================
# attach_anims.GUNS['mp5']
# =====================================================================================
ATTACH_ANIMS = {
    'mp5': dict(
        stock_gun='mp7',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export', 't6_wpn_smg_mp7_view_lod0.glb'),
        # silencer mount = MW3 tag_silencer (14.2113, 0, 2.2685), NOT tag_flash (17.2377,
        # 0.8117, 2.2658): the MP5 has a barrel thread behind the flash hider.
        mw3_flash=(14.2113, 0.0, 2.2685),
        stock_flash=(13.0983, 0.0, 0.4074),
        # TODO: MP7 needed 0 because both models share j_gun coordinates; the MP5 top geometry
        # is higher (top z 4.63 vs MP7 3.39 under the same mesh rule) -> measure the rail in
        # Blender before shipping. 0 is only a starting value.
        optic_shift=(-1.14, 0.0, 1.23),   # right wrist x -4.869 vs mp7 -3.725; rail top 4.634 vs 3.400 (measured)
        # TODO: BO2 au_mp7_steadyaim offset = (6.462, -0.914, 0.425); placeholder on the MP5
        laser=(8.0, -0.914, 2.285),
        optics={'reflex': 'reflex', 'holo': 'eotech', 'rangefinder': 'rangefinder', 'mms': 'mms'},
        transfer=['select_fire_in', 'select_fire_out'],
        grip=[],
    ),
}


if __name__ == '__main__':
    # Plain introspection only; importing/executing this file does not touch the project.
    for name in ('GUNS', 'MAKE_SCENE', 'PACK_ANIMS', 'BO2_ONLY', 'ATTACH_ANIMS'):
        print('%-12s %s' % (name, sorted(globals()[name])))
