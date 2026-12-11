"""DRAFT config for MW3 M16A4 -> BO2 (weapon m16mw3_mp, statstable key 46, mod mp_m16_mw3).

NOT executed by the toolchain: this file only defines the dictionaries to paste into
_modtools\\MW3Port (build_mod.py / make_scene.py / pack_anims.py / bo2_only.py /
attach_anims.py).  Nothing here writes to the project directory.

Facts taken from the MW3 assets (measured with _recon.py / _parts.py / _tracks2.py / _mag.py,
2026-11-21; numbers in _recon_m16.txt):
  view model   model_export\\viewmodel_m16_iw5_lod0.xmodel_export   21 bones, 1985 verts,
               2856 tris, 2 materials (1984 m16_iw5 / 872 m16_iron_sight_iw5)
  world models model_export\\weapon_m16_iw5_lod0..2.xmodel_export   547 / 366 / 158 verts
  clip model   model_export\\weapon_m16_clip_iw5_lod0/1  (16 verts, 1 bone tag_clip); the view
               model carries its own magazine as three clean islands on tag_clip
               (18 + 40 + 40 = 98 verts, 0 verts shared with j_gun)
  MAGAZINE     -> normal BO2 attach-mag split (same pattern as CM901 / M4)
  bones        j_gun, j_front_ring (55 verts, animated in most actions), j_reload (charging
               handle, 122 verts, rotation in first_time_pullout), tag_acog_2, tag_brass,
               tag_clip, tag_eotech, tag_flash, tag_foregrip, tag_hamr_hybrid, tag_heartbeat,
               tag_laser, tag_m203, tag_m320, tag_magnifier, tag_red_dot, tag_shotgun,
               tag_sight_off, tag_sight_on, tag_silencer, tag_thermal_scope
               ** NO j_bolt ** (the bolt is part of j_gun; MW3 does not animate it either)
  tag_flash    ( 28.4564,  0.0158, 2.5564)   fx muzzle
  tag_silencer ( 26.2908,  0.0000, 2.5564)   suppressor mount (2.17 in behind tag_flash)
  tag_clip     (  4.2936, -0.0084, 1.2854)   view mag offset
  world tag_clip ( -6.1776, -0.0100, -1.8840) tag_weapon space
  tag_red_dot  (  2.8184,  0.0000, 3.9032)   rail; top rail surface measured at 4.019
  tag_laser    ( 14.7066,  0.7390, 1.9505)   MW3's own laser mount (y is +left; BO2's DBAL sits
               on the right -> the draft uses x/z from this tag, y chosen)
  iron sights  one deployed assembly on tag_sight_on (583 verts / 872 tris, own material: the
               detachable carry handle + rear sight); tag_sight_off exists but has no geometry
               -> rename tag_sight_on to tag_sights so BO2 hideTags removes the carry handle when
               an optic is fitted (this is what MW3 does too); nothing to drop
  Actions      idle fire fire_ads first_time_pullout reload reload_empty pullout putaway
               putaway_quick sprint_in sprint_loop sprint_out ADS_up ADS_down   (all 30 fps)
  Missing      pullout_fast (MW3 quickRaiseAnim IS pullout), putaway_fast (quickDropAnim IS
               putaway_quick), separate last-shot, crawl x6 / dtp x3 (BO2-only), grip_*, select
               fire (MW3 M16A4 has no `sf` attachment), per-optic ADS variants (1-bone tag_ads
               anims in MW3; attach_anims regenerates them from the iron-sight curve)
  HYBRID       iw5_m16_mp carries `altAdjustAnim = viewmodel_m16_hybrid_idle` (1 frame, only
               tag_ads) plus hybrid_ads_up/down, hybrid_eotech_ads_*, hybrid_scope_up (43 f) /
               down (32 f) and `tag_hamr_hybrid` on the rail, and `hybrid` is in its attachment
               list -> the hybrid (HAMR-style flip magnifier) is an OPTIONAL MW3 attachment, not
               part of the default model (the default model shows the iron sight / carry handle).
               Port impact: `altAdjustAnim` is a MW3-only field (BO2 weapon files have no such
               field), and BO2 has no hybrid scope, so nothing is written for it; the flip-scope
               animations are not exported.  BO2's own dualoptic attachment (stock hk416 au,
               `rmr_alt_raise_*` from attach_anims) is the closest equivalent and is what this
               port ships.  If a hybrid is ever wanted, it must be built as a BO2 dualoptic with
               a magnifier model - out of scope here.
  Skin         slot0 mc/mtl_weapon_m16_iw5           1984 tris -> weapon_m16_iw5_col / _nml / _spc
               slot1 mc/mtl_weapon_m16_iron_sight_iw5  872 tris -> same atlas
               build_mod maps both slots to ONE new material (the iron-sight slot loses its own
               shader; same known limitation as G36C / CM901 / M4)
  INSURANCE    LEFT.  Component analysis + annotated side renders (m16_L_parts.png /
               m16_R_parts.png) show, on the LEFT side of the lower receiver directly above the
               pistol grip, a round pivot with a lever arm pointing up-forward (the AR-15
               thumb-operated selector: red part 29 tris + green part 22 tris, x -0.07..0.50 /
               -0.45..0.19, y +0.48..+0.61, z 0.58..1.43), plus the bolt catch cylinder above the
               magazine well (x 2.60..2.95, y +0.53..+0.71, z 1.72..2.29).  The RIGHT side has no
               lever at all - only a serrated round knob at the rear of the upper receiver
               (x -1.60..-1.39, y -1.34..-0.76, z 2.29..2.88, 36 verts / 52 tris: the forward
               assist), which is the normal AR-15 layout.  -> LEFT, BO2 select-fire reference
               stays hk416, NO sf_ref key.  Cross-check: real M16A4 selector is on the left,
               above the pistol grip (AWM / FM 22-9, links in REPORT.md section 9).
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
# build_mod.GUNS['m16']  (schema = GUNS['acr']; tool key 'm16', asset gun='m16mw3')
# =====================================================================================
GUNS = {}

GUNS['m16'] = dict(
    mod='mp_m16_mw3',
    weapon='mw3_m16_mp',

    # --- first person model ---------------------------------------------------------
    model=os.path.join(MW3_ROOT, r'model_export\viewmodel_m16_iw5_lod0.xmodel_export'),
    view='t6_wpn_ar_m16_mw3_view',
    mag='t6_wpn_ar_m16_mw3_clip',
    view_tpl='t6_wpn_ar_hk416_view',
    mag_tpl='t6_attach_mag_hk416_view',

    # --- material / textures --------------------------------------------------------
    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_ar_hk416.json'),
    material='mc/mtl_t6_wpn_ar_m16_mw3',
    images={'colorMap': ('weapon_m16_iw5_col', 'weapon_m16_mw3_col'),
            'normalMap': ('weapon_m16_iw5_nml', 'weapon_m16_mw3_nml'),
            'specularMap': ('~weapon_m16_iw5_spc-rgb&weapo~6e40c98e', 'weapon_m16_mw3_spc')},

    # the deployed iron sight / carry handle is its own 872-tri assembly on tag_sight_on
    drop_bones=[],
    rename={'tag_sight_on': 'tag_sights'},

    # --- animations -----------------------------------------------------------------
    anim_prefix='viewmodel_m16mw3_',
    anims={
        'idleAnim': 'idle', 'emptyIdleAnim': 'idle',
        'fireAnim': 'fire', 'lastShotAnim': 'fire',
        'adsFireAnim': 'ads_fire', 'adsLastShotAnim': 'ads_fire',
        'reloadAnim': 'reload', 'reloadEmptyAnim': 'reload_empty',
        'raiseAnim': 'pullout', 'emptyRaiseAnim': 'pullout',
        'dropAnim': 'putaway', 'emptyDropAnim': 'putaway',
        'firstRaiseAnim': 'first_time_pullout',   # MW3 firstRaiseAnim = first_time_pullout
        'flourishAnim': 'first_time_pullout',
        'quickRaiseAnim': 'pullout_quick',        # MW3 quickRaiseAnim = viewmodel_m16_pullout
        'quickDropAnim': 'putaway_quick',         # MW3 quickDropAnim = viewmodel_m16_putaway_quick
        'sprintInAnim': 'sprint_in', 'sprintLoopAnim': 'sprint_loop',
        'sprintOutAnim': 'sprint_out',
        'adsUpAnim': 'ads_up', 'adsDownAnim': 'ads_down',
        'crawlInAnim': 'crawl_in', 'crawlForwardAnim': 'crawl_forward',
        'crawlBackAnim': 'crawl_back', 'crawlRightAnim': 'crawl_right',
        'crawlLeftAnim': 'crawl_left', 'crawlOutAnim': 'crawl_out',
        'crawlEmptyInAnim': 'crawl_in', 'crawlEmptyForwardAnim': 'crawl_forward',
        'crawlEmptyBackAnim': 'crawl_back', 'crawlEmptyRightAnim': 'crawl_right',
        'crawlEmptyLeftAnim': 'crawl_left', 'crawlEmptyOutAnim': 'crawl_out',
        'dtp_in': 'idle', 'dtp_loop': 'idle', 'dtp_out': 'idle',
    },

    # --- MW3 numbers / times --------------------------------------------------------
    mw3_weapon='iw5_m16_mp',
    times=['adsReloadTransTime', 'adsTransInTime', 'adsTransOutTime',
           'raiseTime', 'dropTime', 'emptyRaiseTime', 'emptyDropTime',
           'firstRaiseTime', 'quickRaiseTime', 'quickDropTime',
           'reloadTime', 'reloadEmptyTime', 'reloadAddTime',
           'sprintInTime', 'sprintLoopTime', 'sprintOutTime'],
    extra={'reloadQuickTime': 'reloadTime',
           'reloadQuickEmptyTime': 'reloadEmptyTime',
           'reloadQuickAddTime': 'reloadAddTime'},
    displayname='M16A4 (MW3)',
    stats=True,
    fields={'sprintLoopTime': '0.869'},   # old 0.579 x 1.5 (user 2026-11-20)

    # --- third person ---------------------------------------------------------------
    world='t6_wpn_ar_m16_mw3_world',
    world_mag='t6_wpn_ar_m16_mw3_clip_world',
    world_tpl='t6_wpn_ar_hk416_world',
    world_mag_tpl='t6_attach_mag_hk416_world',
    world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_m16_iw5_lod%d.xmodel_export' % i)
                  for i in range(3)],
    # view tag_flash (28.4564, 2.5564) -> world tag_flash (17.9971, 0.0855): shift (-10.4593,
    # -2.4709).  Different mesh (547 vs 1985 verts) -> muzzle delta, not a pure translation;
    # world tag_silencer delta differs by ~0.3 in in x.  Third-person needs an in-game check.
    world_shift=(-10.4593, 0.0, -2.4709),
    mw3_world_flash=(17.9971, 0.0, 0.0855),
    stock_world_flash=(11.02, 0.0, -0.44),     # hk416 world tag_flash (ACR port measurement)
    stock_view_rail=3.96,                      # hk416 rail top (ACR port measurement)
    stock_world_rail=1.01,

    # --- attachments -----------------------------------------------------------------
    gun='mw3_m16',
    stock_gun='hk416',
    stock_statstable_atts='reflex fastads dualclip acog grip stalker rangefinder steadyaim sf '
                          'holo silencer fmj dualoptic extclip gl mms',
    statstable_key='46',
    optic_keys={'reflex', 'acog', 'holo', 'rangefinder', 'mms', 'dualoptic'},
    # no grip_view/grip_world/grip_*: MW3 M16A4 has NO grip actions -> BO2 grip keeps numbers only
    fx_models=(
        ('fx_rifle_shell', 'fx_pistol_shell',
         os.path.join(MW3_ROOT, r'model_export\fx_rifle_shell_lod0.xmodel_export'), 'mc/mtl_fx_shell'),
        ('fx_rifle_shell_blur', 'fx_pistol_shell',
         os.path.join(MW3_ROOT, r'model_export\fx_rifle_shell_blur_lod0.xmodel_export'),
         'mc/mtl_fx_shell_alpha'),
    ),
    camo_partition=dict(
        asset='camo_mw3_m16',
        base_camo='camo_hk416',
        mat_a='mc/mtl_t6_wpn_ar_m16_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_ar_m16_mw3_camo2',
        a_shells=[2, 4, 8, 17, 23, 24, 26],
        b_shells=[i for i in range(94) if i not in (2, 4, 8, 17, 23, 24, 26)],
    ),
)


# =====================================================================================
# make_scene.GUNS['m16']
# =====================================================================================
MAKE_SCENE = {
    'm16': dict(
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_m16_iw5_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3_ROOT, 'xanim'),
        prefix='viewmodel_m16_',
        anims=['idle', 'fire', 'ads_fire', 'first_time_pullout', 'reload', 'reload_empty',
               'pullout', 'pullout_quick', 'putaway', 'putaway_quick',
               'sprint_in', 'sprint_loop', 'sprint_out', 'ads_up', 'ads_down'],
        # no MW3 pullout_fast: the BO2 quick draw re-uses the normal pullout file (MW3's own
        # quickRaiseAnim points at viewmodel_m16_pullout)
        alias={'ads_fire': 'fire_ads',
               'pullout_quick': 'pullout'},
    ),
}

# =====================================================================================
# pack_anims.GUNS['m16']
# =====================================================================================
PACK_ANIMS = {
    'm16': dict(
        out_prefix='viewmodel_m16mw3_',
        # hk416 idle as the bone list / order template (same donor as G36C / CM901 / M4).
        # Measured real tracks (_tracks2.py) on this model: tag_clip (reload / reload_empty),
        # j_reload (charging handle, rotation in first_time_pullout), j_front_ring (rotation in
        # most actions), tag_brass, tag_knife_attach2, j_motion_tracker_roty (viewhands tag).
        # j_reload / j_front_ring / tag_brass / tag_knife_attach2 are not in hk416's rig ->
        # extra_bones (otherwise the charging-handle pull would be dropped).
        bo2_ref='viewmodel_hk416_idle',
        slow={'sprint_loop': 1.5},   # sprint LOOP 1.5x longer (user 2026-11-20)
        extra_bones=['j_front_ring', 'j_reload', 'tag_brass', 'tag_knife_attach2',
                     'j_motion_tracker_roty'],
        # every animation is 30 fps in the MW3 files (checked one by one) -> no fps override
        notes='sounds.GUNS["m16"]["notes"]',
    ),
}

# =====================================================================================
# bo2_only.GUNS['m16']   (crawl x6 from BO2 hk416; no quick / first copies needed)
# =====================================================================================
BO2_ONLY = {
    'm16': dict(
        stock_gun='hk416',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export',
                                 't6_wpn_ar_hk416_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right',
                  'crawl_out'],
        # hk416's crawl anims keep both wrists rigid to j_gun -> no hand_delta
        hand_delta=[],
        # M16A4 has a real first draw (first_time_pullout) and a real quick holster
        # (putaway_quick); its quick draw IS the normal pullout -> nothing to copy
        reuse={},
    ),
}

# =====================================================================================
# attach_anims.GUNS['m16']
# =====================================================================================
ATTACH_ANIMS = {
    'm16': dict(
        stock_gun='hk416',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export',
                                 't6_wpn_ar_hk416_view_lod0.glb'),
        # suppressor mounts on MW3 tag_silencer (barrel thread, 2.17 in behind tag_flash)
        mw3_flash=(26.2908, 0.0, 2.5564),
        stock_flash=(22.677, -0.002, 2.43),
        # *** ESTIMATE, verify in Blender (side ortho: optic base vs top rail) ***
        # MW3 tag_red_dot (2.8184, 0, 3.9032) is EXACTLY the M4A1's (same upper receiver / rail),
        # and the measured top rail surface here is 4.019 vs the M4A1's 4.060.  The M4A1 port's
        # in-Blender-fitted x = +0.083 (right-wrist delta of the same AR lower) and z = +0.30 are
        # therefore reused, with z shifted by the rail difference: 0.30 + (4.019 - 4.060) = 0.259.
        # Cross-check from the pure tag rule: (2.8184-2.143, 3.9032-3.804) = (+0.675, +0.099) --
        # that is the MW3 optic's own mount, ~0.16 lower than what the BO2 reflex needs.
        optic_shift=(0.083, 0.0, 0.26),
        # MW3 tag_laser x/z (14.7066, 1.9505), y chosen for BO2's right-side DBAL (MW3 y is +left)
        laser=(14.707, -0.9, 1.95),
        optics={'reflex': 'reflex', 'acog': 'acog', 'holo': 'eotech',
                'rangefinder': 'rangefinder', 'mms': 'mms',
                'dualoptic': ('rmr_top', 'rmr_bottom')},
        transfer=['select_fire_in', 'select_fire_out', 'rmr_alt_raise_up', 'rmr_alt_raise_down'],
        # INSURANCE LEFT (see the module docstring) -> select-fire stays on hk416, no sf_ref.
        grip=[],
    ),
}


if __name__ == '__main__':
    for name in ('GUNS', 'MAKE_SCENE', 'PACK_ANIMS', 'BO2_ONLY', 'ATTACH_ANIMS'):
        print('%-12s %s' % (name, sorted(globals()[name])))
