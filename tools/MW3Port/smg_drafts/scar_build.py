"""DRAFT config for MW3 SCAR-L -> BO2 (weapon mw3_scar_mp, statstable key 51, mod mp_scar_mw3).

NOT executed by the toolchain: this file only defines the dictionaries to paste into
_modtools\\MW3Port (build_mod.py / make_scene.py / pack_anims.py / bo2_only.py /
attach_anims.py).  Nothing here writes to the project directory.

Facts taken from the MW3 assets (measured with _recon.py / _parts.py / _tracks2.py / _mag.py /
_rail.py, 2026-11-21; numbers in _recon_scar.txt):
  view model   model_export\\viewmodel_scar_iw5_lod0.xmodel_export   19 bones, 2490 verts,
               4304 tris, 4 materials (1600 scar_l / 1520 scar_l_metal / 592 scar_l_aimup /
               592 scar_l_aimdown)
  world models model_export\\weapon_scar_iw5_lod0..2   903 / 552 / 287 verts
  clip model   model_export\\weapon_scar_clip_iw5_lod0/1 (33 / 27 verts, 1 bone tag_clip); the view
               model also carries its magazine as TWO clean islands on tag_clip (30 + 46 verts,
               0 verts shared with j_gun)
  MAGAZINE     -> normal BO2 attach-mag split (both islands move to t6_wpn_ar_scar_mw3_clip)
  bones        j_gun, j_reload (charging handle, 65 verts, rotates in fire / ads_fire /
               first_time_pullout), tag_acog_2, tag_brass, tag_clip, tag_eotech, tag_flash,
               tag_foregrip, tag_hamr_hybrid, tag_heartbeat, tag_m203, tag_m320, tag_magnifier,
               tag_red_dot, tag_shotgun, tag_sight_off, tag_sight_on, tag_silencer,
               tag_thermal_scope
               ** NO j_bolt ** (the bolt is part of j_gun; MW3 does not animate it either)
  tag_flash    ( 20.4538,  0.0000, 1.3949)   fx muzzle
  tag_silencer ( 19.2605,  0.0000, 1.3949)   suppressor mount (1.19 in behind tag_flash)
  tag_clip     (  4.2530,  0.0000, 1.0012)   view mag offset
  world tag_clip ( -7.0478, -0.0001, -0.6694) tag_weapon space
  tag_red_dot  (  3.3620,  0.0000, 3.1705)   rail; top rail surface measured 3.3244
  iron sights  BOTH sets have geometry: tag_sight_on = 303 verts / 592 tris (material
               scar_l_aimup), tag_sight_off = 303 verts / 592 tris (scar_l_aimdown, the folded
               sight).  -> drop tag_sight_off and rename tag_sight_on to tag_sights, exactly like
               the M4A1 port (BO2 hideTags tag_sights then hides the deployed sight under an optic)
  Actions      idle fire ads_fire first_time_pullout reload reload_empty_alt pullout putaway
               sprint_in sprint_loop sprint_out ads_up ads_down   (all 30 fps)
  Missing      pullout_fast / putaway_fast (quickRaiseAnim IS pullout, quickDropAnim IS putaway),
               separate last-shot, crawl x6 / dtp x3 (BO2-only), grip_*, select_fire (MW3 has no
               `sf` attachment), per-optic ADS (1-bone tag_ads variants; attach_anims regenerates)
  Skin         slot0 mc/mtl_weapon_scar_l            1600 tris -> weapon_scar_l_col/nml/spc
               slot1 mc/mtl_weapon_scar_l_metal      1520 tris -> same atlas
               slot2 mc/mtl_weapon_scar_l_aimup       592 tris -> same atlas
               slot3 mc/mtl_weapon_scar_l_aimdown     592 tris -> DROPPED with tag_sight_off
               build_mod maps every remaining slot to ONE new material (slot1 loses its own
               shader; same known limitation as G36C / CM901 / M4)
  INSURANCE    LEFT.  The fire-control detail exists only on the LEFT flank: a rounded
               paddle-plus-stem lever at x 2.57..2.94, y +0.67..+0.92, z 0.43..1.79 (36 verts /
               64 tris) plus two recessed plates (x 3.29..4.32 y +0.68..+1.11 z 0.59..0.91 and
               x 2.48..3.36 y +0.67..+0.87 z -0.28..0.25).  The mirrored region on the RIGHT is one
               plain surface: the only right-side islands are a flat 0.44 x 0.15 in plate at
               x -2.03..-1.59 z 2.92..3.07 and a 0.15 in plate at z 3.52..3.74 - no lever, no
               recess, no pivot (scar_fc_left.png / scar_fc_right.png).  tag_brass sits at
               y -0.41 (right side, the ejection port) and j_reload (charging handle) at
               x 8.14 y +0.07..+1.62 (left, forward) - the real SCAR-L's charging handle is on the
               left, so neither of those is a selector.  -> LEFT, BO2 select-fire reference stays
               hk416, so NO sf_ref key here.  Caveat: the real SCAR-L selector is AMBIDEXTROUS
               (levers on both sides); MW3's model only carries the left cluster, so "left" is both
               the model reading and a legal real-world answer.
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
# build_mod.GUNS['scar']  (schema = GUNS['acr']; tool key 'scar', asset gun='mw3_scar')
# =====================================================================================
GUNS = {}

GUNS['scar'] = dict(
    mod='mp_scar_mw3',
    weapon='mw3_scar_mp',

    # --- first person model ---------------------------------------------------------
    model=os.path.join(MW3_ROOT, r'model_export\viewmodel_scar_iw5_lod0.xmodel_export'),
    view='t6_wpn_ar_scar_mw3_view',
    mag='t6_wpn_ar_scar_mw3_clip',
    view_tpl='t6_wpn_ar_hk416_view',
    mag_tpl='t6_attach_mag_hk416_view',

    # --- material / textures --------------------------------------------------------
    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_ar_hk416.json'),
    material='mc/mtl_t6_wpn_ar_scar_mw3',
    # (MW3 iwi name, output name) -> build_mod converts IW5 iwi -> dds -> T6 iwi
    images={'colorMap': ('weapon_scar_l_col', 'weapon_scar_mw3_col'),
            'normalMap': ('weapon_scar_l_nml', 'weapon_scar_mw3_nml'),
            'specularMap': ('~weapon_scar_l_spc-r47g47b47&~6f808f9a', 'weapon_scar_mw3_spc')},

    # both iron-sight sets have geometry: drop the folded one, hide the deployed one under optics
    drop_bones=['tag_sight_off'],
    rename={'tag_sight_on': 'tag_sights'},

    # --- animations -----------------------------------------------------------------
    anim_prefix='viewmodel_mw3_scar_',
    anims={
        'idleAnim': 'idle', 'emptyIdleAnim': 'idle',
        'fireAnim': 'fire', 'lastShotAnim': 'fire',
        'adsFireAnim': 'ads_fire', 'adsLastShotAnim': 'ads_fire',
        'reloadAnim': 'reload', 'reloadEmptyAnim': 'reload_empty',
        'raiseAnim': 'pullout', 'emptyRaiseAnim': 'pullout',
        'dropAnim': 'putaway', 'emptyDropAnim': 'putaway',
        'firstRaiseAnim': 'first_time_pullout',   # MW3 firstRaiseAnim is a real 37-frame anim
        'flourishAnim': 'first_time_pullout',
        'quickRaiseAnim': 'pullout_quick',        # MW3 quickRaiseAnim IS pullout (aliased)
        'quickDropAnim': 'putaway_quick',         # MW3 quickDropAnim IS putaway (aliased)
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
    mw3_weapon='iw5_scar_mp',
    times=['adsReloadTransTime', 'adsTransInTime', 'adsTransOutTime',
           'raiseTime', 'dropTime', 'emptyRaiseTime', 'emptyDropTime',
           'firstRaiseTime', 'quickRaiseTime', 'quickDropTime',
           'reloadTime', 'reloadEmptyTime', 'reloadAddTime',
           'sprintInTime', 'sprintLoopTime', 'sprintOutTime'],
    extra={'reloadQuickTime': 'reloadTime',
           'reloadQuickEmptyTime': 'reloadEmptyTime',
           'reloadQuickAddTime': 'reloadAddTime'},
    displayname='SCAR-L (MW3)',
    stats=True,
    fields={'sprintLoopTime': '0.869'},   # MW3 0.579 x 1.5 (user 2026-11-20: sprint loop at 2/3 speed)

    # --- third person ---------------------------------------------------------------
    world='t6_wpn_ar_scar_mw3_world',
    world_mag='t6_wpn_ar_scar_mw3_clip_world',
    world_tpl='t6_wpn_ar_hk416_world',
    world_mag_tpl='t6_attach_mag_hk416_world',
    world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_scar_iw5_lod%d.xmodel_export' % i)
                  for i in range(3)],
    # view tag_flash (20.4538, 1.3949) -> world tag_flash (9.5923, 0.1117): shift (-10.8615,
    # -1.2832).  The world mesh is a different (903 vs 2490 vert) mesh, so this is the muzzle delta,
    # not a pure translation; the world tag_silencer delta is 0.011 in different in z.
    # Third-person needs an in-game check.
    world_shift=(-10.8615, 0.0, -1.2832),
    mw3_world_flash=(9.5923, 0.0, 0.1117),
    stock_world_flash=(11.02, 0.0, -0.44),     # hk416 world tag_flash (ACR port measurement)
    stock_view_rail=3.96,                      # hk416 rail top (ACR port measurement)
    stock_world_rail=1.01,

    # --- attachments -----------------------------------------------------------------
    gun='mw3_scar',
    stock_gun='hk416',
    stock_statstable_atts='reflex fastads dualclip acog grip stalker rangefinder steadyaim sf '
                          'holo silencer fmj dualoptic extclip mms',
    statstable_key='51',
    optic_keys={'reflex', 'acog', 'holo', 'rangefinder', 'mms', 'dualoptic'},
    # no grip_view/grip_world/grip_*: MW3 SCAR-L has tag_foregrip but NO grip actions -> stats only
    fx_models=(
        ('fx_rifle_shell', 'fx_pistol_shell',
         os.path.join(MW3_ROOT, r'model_export\fx_rifle_shell_lod0.xmodel_export'), 'mc/mtl_fx_shell'),
        ('fx_rifle_shell_blur', 'fx_pistol_shell',
         os.path.join(MW3_ROOT, r'model_export\fx_rifle_shell_blur_lod0.xmodel_export'),
         'mc/mtl_fx_shell_alpha'),
    ),
    camo_partition=dict(
        asset='camo_mw3_scar',
        base_camo='camo_hk416',
        mat_a='mc/mtl_t6_wpn_ar_scar_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_ar_scar_mw3_camo2',
        a_shells=[0, 21],
        b_shells=[i for i in range(66) if i not in (0, 21)],
        b_tri_fn=lambda c: (c[2] < -0.95 and -4.0 < c[0] < 2.2) or (c[2] > 2.95 and -3.0 < c[0] < 13.5),
    ),
)


# =====================================================================================
# make_scene.GUNS['scar']
# =====================================================================================
MAKE_SCENE = {
    'scar': dict(
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_scar_iw5_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3_ROOT, 'xanim'),
        prefix='viewmodel_scar_h_',        # note the MW3 "_h" branch in every SCAR anim name
        # output action names; alias maps an output name to the real MW3 file suffix
        anims=['idle', 'fire', 'ads_fire', 'first_time_pullout', 'reload', 'reload_empty',
               'pullout', 'pullout_quick', 'putaway', 'putaway_quick',
               'sprint_in', 'sprint_loop', 'sprint_out', 'ads_up', 'ads_down'],
        alias={'reload_empty': 'reload_empty_alt',   # MW3 has no plain reload_empty file
               'pullout_quick': 'pullout',           # MW3 quick draw IS the normal pullout
               'putaway_quick': 'putaway'},          # MW3 quick holster IS the normal putaway
    ),
}

# =====================================================================================
# pack_anims.GUNS['scar']
# =====================================================================================
PACK_ANIMS = {
    'scar': dict(
        out_prefix='viewmodel_mw3_scar_',
        # hk416 idle as the bone list / order template (same donor as G36C / CM901 / M4 / FAD).
        # Measured tracks on this model (_tracks2.py): j_reload (rot in fire / ads_fire /
        # first_time_pullout), tag_clip (reload / reload_empty_alt), tag_brass, tag_knife_attach2,
        # tag_weapon_left/right, j_motion_tracker_roty, tag_screen_* (viewhands bones BO2's template
        # lacks -> skipped, rest values; harmless).
        bo2_ref='viewmodel_hk416_idle',
        slow={'sprint_loop': 1.5},   # sprint LOOP 1.5x longer = 2/3 speed (user 2026-11-20)
        extra_bones=['j_reload', 'tag_brass', 'tag_knife_attach2', 'j_motion_tracker_roty'],
        # every MW3 animation is 30 fps (checked one by one) -> no fps override
        # single source of truth: sounds_draft.py defines the note translation
        notes='sounds.GUNS["scar"]["notes"]',
    ),
}

# =====================================================================================
# bo2_only.GUNS['scar']   (crawl x6 from BO2 hk416; no quick / first copies needed)
# =====================================================================================
BO2_ONLY = {
    'scar': dict(
        stock_gun='hk416',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export',
                                 't6_wpn_ar_hk416_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right',
                  'crawl_out'],
        # hk416's crawl anims keep both wrists rigid to j_gun -> no hand_delta
        hand_delta=[],
        # SCAR-L has a real first draw (first_time_pullout), a real holster (putaway) and its
        # quick draw / quick holster are the same files -> nothing to copy
        reuse={},
    ),
}

# =====================================================================================
# attach_anims.GUNS['scar']
# =====================================================================================
ATTACH_ANIMS = {
    'scar': dict(
        stock_gun='hk416',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export',
                                 't6_wpn_ar_hk416_view_lod0.glb'),
        # suppressor mounts on MW3 tag_silencer (barrel thread, 1.19 in behind tag_flash)
        mw3_flash=(19.2605, 0.0, 1.3949),
        stock_flash=(22.677, -0.002, 2.43),
        # *** ESTIMATE, verify in Blender (side ortho: optic base vs top rail) ***
        # tag rule: MW3 tag_red_dot (3.3620, 0, 3.1705) - hk416 reflex mount (2.143, 0, 3.804)
        #   = (+1.2190, 0, -0.6335).
        # rail cross-check: measured top rail surface 3.3244 (j_gun verts within +-1.5 in of the
        #   tag, iron-sight verts excluded) vs hk416 3.96 -> z -0.6356.  The two agree within
        #   0.002 in, so z = -0.635 is used.  x has no second measurement -> keep the tag value.
        optic_shift=(1.219, 0.0, -0.635),
        # no tag_laser on the SCAR -> eyeballed on the RIGHT-hand side of the handguard
        # (right surface y approx -0.75 at x 6..14, bore z 1.39)
        laser=(10.0, -1.05, 1.55),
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
