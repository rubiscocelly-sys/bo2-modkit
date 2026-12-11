"""DRAFT config for MW3 FAD -> BO2 (weapon fadmw3_mp, statstable key 41, mod mp_fad_mw3).

NOT executed by the toolchain: this file only defines the dictionaries to paste into
_modtools\\MW3Port (build_mod.py / make_scene.py / pack_anims.py / bo2_only.py /
attach_anims.py).  Nothing here writes to the project directory.

Facts taken from the MW3 assets (measured with _recon.py / _parts.py / _tracks2.py / _mag.py,
2026-11-21; numbers in _recon_fad.txt):
  view model   model_export\\viewmodel_fad_iw5_lod0.xmodel_export   19 bones, 1937 verts,
               3332 tris, 3 materials (2030 fad / 322 fad_foregrip / 980 fad_sight_on)
  world models model_export\\weapon_fad_iw5_lod0..2.xmodel_export   767 / 563 / 329 verts
  clip model   model_export\\weapon_fad_clip_iw5_lod0/1  (16 verts, 1 bone tag_clip); the view
               model carries its own magazine as a clean 26-vert / 48-tri island on tag_clip
  MAGAZINE     single copy, skinned only to tag_clip (0 verts shared with j_gun), tag_clip is
               animated in reload / reload_empty -> normal BO2 attach-mag split.  The magazine is
               canted LEFT (mesh y +0.18..+2.99, tag_clip y +0.6218) - that is the real FAD's
               45-degree-left magwell, keep the MW3 y offset.
  bones        j_gun and tags only: tag_acog_2, tag_brass, tag_clip, tag_eotech, tag_flash,
               tag_foregrip, tag_hamr_hybrid, tag_heartbeat, tag_m203, tag_m320, tag_magnifier,
               tag_red_dot, tag_shotgun, tag_sight_off, tag_sight_on, tag_silencer,
               tag_thermal_scope, tag_tri_reflex
               ** NO j_bolt, NO j_reload / charging-handle bone, NO j_clip_release ** -> the
               charging handle and the bolt are part of the j_gun mesh and cannot move; MW3's FAD
               animations do not animate them either (only tag_clip / tag_brass / tag_ads /
               tag_knife_attach(2) / tag_weapon_left/right carry tracks).
  tag_flash    ( 21.7766,  0.0000, 2.6586)   fx muzzle
  tag_silencer ( 20.2762,  0.0000, 2.6586)   suppressor mount (1.50 in behind tag_flash)
  tag_clip     ( -3.2884,  0.6218, 1.3096)   view mag offset (canted left)
  world tag_clip (-17.8437, 0.0468, 0.1531)  tag_weapon space
  tag_red_dot  (  3.3583,  0.0000, 3.5584)   rail; top rail surface measured at 3.713
  iron sights  one deployed assembly on tag_sight_on (671 verts / 980 tris, own material); the
               tag_sight_off tag exists but has no geometry -> rename tag_sight_on to tag_sights
               so BO2 hideTags removes the iron sight when an optic is fitted; nothing to drop
  Actions      idle fire fire_ads reload reload_empty pullout pullout_fast putaway putaway_fast
               sprint_in sprint_loop sprint_out ADS_up ADS_down   (all 30 fps)
  Missing      first_time_pullout (MW3 firstRaiseAnim IS pullout), separate last-shot (fire),
               crawl x6 / dtp x3 (BO2-only), grip_* (no grip actions), select_fire (the MW3 FAD
               has no `sf` attachment at all), per-optic ADS (MW3 has 1-bone tag_ads variants for
               acog / eotech / reflex / thermal / hybrid - attach_anims regenerates those from the
               iron-sight curve instead), hybrid flip-scope anims (not ported, BO2 has no hybrid)
  Skin         slot0 mc/mtl_weapon_fad            2030 tris -> weapon_fad_col / _nml / _spc
               slot1 mc/mtl_weapon_fad_foregrip     322 tris -> same atlas
               slot2 mc/mtl_weapon_fad_sight_on     980 tris -> same atlas
               build_mod maps every slot to ONE new material (the foregrip / sight slots lose
               their own shader; same known limitation as G36C / CM901 / M4)
  INSURANCE    LEFT.  The model carries exactly one separate lever part on the receiver's LEFT
               flank: 39 verts / 60 tris, x 0.27..3.85, y +0.90..+1.03 (0.13 in thick, i.e. a
               flat lever lying on the left side), z 1.82..2.47, with a small serrated pivot at
               its forward end and a slot cut-out behind it (fad_L_parts2.png).  The mirrored
               region on the RIGHT is one plain surface with no lever, no recess and no pivot
               (fad_R_parts.png); tag_brass sits on the right (y -0.7069), so the left flank is
               not the ejection port.  The real FAD ejects to the right and its crescent charging
               handle is on the RIGHT, next to the ejection port (Wikipedia FAD), so the left
               part is a fire-control lever, not the charging handle.  -> LEFT, BO2 select-fire
               reference stays hk416, so NO sf_ref key here.  MW3's FAD has no sf animation to
               port in the first place (attachments list has no `sf`).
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
# build_mod.GUNS['fad']  (schema = GUNS['acr']; tool key 'fad', asset gun='fadmw3')
# =====================================================================================
GUNS = {}

GUNS['fad'] = dict(
    mod='mp_fad_mw3',
    weapon='mw3_fad_mp',

    # --- first person model ---------------------------------------------------------
    model=os.path.join(MW3_ROOT, r'model_export\viewmodel_fad_iw5_lod0.xmodel_export'),
    view='t6_wpn_ar_fad_mw3_view',
    mag='t6_wpn_ar_fad_mw3_clip',
    view_tpl='t6_wpn_ar_hk416_view',
    mag_tpl='t6_attach_mag_hk416_view',

    # --- material / textures --------------------------------------------------------
    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_ar_hk416.json'),
    material='mc/mtl_t6_wpn_ar_fad_mw3',
    # (MW3 iwi name, output name) -> build_mod converts IW5 iwi -> dds -> T6 iwi
    images={'colorMap': ('weapon_fad_col', 'weapon_fad_mw3_col'),
            'normalMap': ('weapon_fad_nml', 'weapon_fad_mw3_nml'),
            'specularMap': ('~weapon_fad_spc-rgb&weapon_fa~2b8244b2', 'weapon_fad_mw3_spc')},

    # the deployed iron sight is its own 980-tri assembly on tag_sight_on -> rename it so BO2
    # hideTags tag_sights hides it behind an optic.  tag_sight_off has no geometry, nothing to drop.
    drop_bones=[],
    rename={'tag_sight_on': 'tag_sights'},

    # --- animations -----------------------------------------------------------------
    anim_prefix='viewmodel_fadmw3_',
    anims={
        'idleAnim': 'idle', 'emptyIdleAnim': 'idle',
        'fireAnim': 'fire', 'lastShotAnim': 'fire',
        'adsFireAnim': 'ads_fire', 'adsLastShotAnim': 'ads_fire',
        'reloadAnim': 'reload', 'reloadEmptyAnim': 'reload_empty',
        'raiseAnim': 'pullout', 'emptyRaiseAnim': 'pullout',
        'dropAnim': 'putaway', 'emptyDropAnim': 'putaway',
        'firstRaiseAnim': 'pullout',            # MW3 firstRaiseAnim IS pullout
        'flourishAnim': 'pullout',
        'quickRaiseAnim': 'pullout_quick',      # MW3 quickRaiseAnim = viewmodel_fad_pullout_fast
        'quickDropAnim': 'putaway_quick',       # MW3 quickDropAnim = viewmodel_fad_putaway_fast
        'sprintInAnim': 'sprint_in', 'sprintLoopAnim': 'sprint_loop',
        'sprintOutAnim': 'sprint_out',
        'adsUpAnim': 'ads_up', 'adsDownAnim': 'ads_down',
        'crawlInAnim': 'crawl_in', 'crawlForwardAnim': 'crawl_forward',
        'crawlBackAnim': 'crawl_back', 'crawlRightAnim': 'crawl_right',
        'crawlLeftAnim': 'crawl_left', 'crawlOutAnim': 'crawl_out',
        'crawlEmptyInAnim': 'crawl_in', 'crawlEmptyForwardAnim': 'crawl_forward',
        'crawlEmptyBackAnim': 'crawl_back', 'crawlEmptyRightAnim': 'crawl_right',
        'crawlEmptyLeftAnim': 'crawl_left', 'crawlEmptyOutAnim': 'crawl_out',
        # MW3 has no dive-to-prone; idle avoids playing hk416's d2p on this layout
        'dtp_in': 'idle', 'dtp_loop': 'idle', 'dtp_out': 'idle',
    },

    # --- MW3 numbers / times --------------------------------------------------------
    mw3_weapon='iw5_fad_mp',
    times=['adsReloadTransTime', 'adsTransInTime', 'adsTransOutTime',
           'raiseTime', 'dropTime', 'emptyRaiseTime', 'emptyDropTime',
           'firstRaiseTime', 'quickRaiseTime', 'quickDropTime',
           'reloadTime', 'reloadEmptyTime', 'reloadAddTime',
           'sprintInTime', 'sprintLoopTime', 'sprintOutTime'],
    extra={'reloadQuickTime': 'reloadTime',
           'reloadQuickEmptyTime': 'reloadEmptyTime',
           'reloadQuickAddTime': 'reloadAddTime'},
    displayname='FAD (MW3)',
    stats=True,
    fields={'sprintLoopTime': '0.869'},   # old 0.579 x 1.5 (user 2026-11-20)

    # --- third person ---------------------------------------------------------------
    world='t6_wpn_ar_fad_mw3_world',
    world_mag='t6_wpn_ar_fad_mw3_clip_world',
    world_tpl='t6_wpn_ar_hk416_world',
    world_mag_tpl='t6_attach_mag_hk416_world',
    world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_fad_iw5_lod%d.xmodel_export' % i)
                  for i in range(3)],
    # view tag_flash (21.7766, 2.6586) -> world tag_flash (7.4824, 1.2471): shift (-14.2942,
    # -1.4115).  The world mesh is a different (767 vs 1937 vert) mesh, so this is the muzzle
    # delta, not a pure translation; the world tag_silencer is at the same point as tag_flash on
    # this model, so the suppressor should follow.  Third-person needs an in-game check.
    world_shift=(-14.2942, 0.0, -1.4115),
    mw3_world_flash=(7.4824, 0.0, 1.2471),
    stock_world_flash=(11.02, 0.0, -0.44),     # hk416 world tag_flash (ACR port measurement)
    stock_view_rail=3.96,                      # hk416 rail top (ACR port measurement)
    stock_world_rail=1.01,

    # --- attachments -----------------------------------------------------------------
    gun='mw3_fad',
    stock_gun='hk416',
    stock_statstable_atts='reflex fastads dualclip acog grip stalker rangefinder steadyaim sf '
                          'holo silencer fmj dualoptic extclip gl mms',
    statstable_key='41',
    optic_keys={'reflex', 'acog', 'holo', 'rangefinder', 'mms', 'dualoptic'},
    # no grip_view/grip_world/grip_*: MW3 FAD has NO grip actions (the folded foregrip is part of
    # the gun mesh on tag_foregrip) -> BO2 grip attachment keeps its numbers only
    fx_models=(
        ('fx_rifle_shell', 'fx_pistol_shell',
         os.path.join(MW3_ROOT, r'model_export\fx_rifle_shell_lod0.xmodel_export'), 'mc/mtl_fx_shell'),
        ('fx_rifle_shell_blur', 'fx_pistol_shell',
         os.path.join(MW3_ROOT, r'model_export\fx_rifle_shell_blur_lod0.xmodel_export'),
         'mc/mtl_fx_shell_alpha'),
    ),
    camo_partition=dict(
        asset='camo_mw3_fad',
        base_camo='camo_hk416',
        mat_a='mc/mtl_t6_wpn_ar_fad_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_ar_fad_mw3_camo2',
        a_shells=[0, 1, 3, 4],
        b_shells=[i for i in range(62) if i not in (0, 1, 3, 4)],
    ),
)


# =====================================================================================
# make_scene.GUNS['fad']
# =====================================================================================
MAKE_SCENE = {
    'fad': dict(
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_fad_iw5_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3_ROOT, 'xanim'),
        prefix='viewmodel_fad_',
        # output action names; alias maps an output name to the real MW3 file suffix
        anims=['idle', 'fire', 'ads_fire', 'reload', 'reload_empty',
               'pullout', 'putaway', 'pullout_quick', 'putaway_quick',
               'sprint_in', 'sprint_loop', 'sprint_out', 'ads_up', 'ads_down'],
        alias={'ads_fire': 'fire_ads',
               'pullout_quick': 'pullout_fast',
               'putaway_quick': 'putaway_fast'},
    ),
}

# =====================================================================================
# pack_anims.GUNS['fad']
# =====================================================================================
PACK_ANIMS = {
    'fad': dict(
        out_prefix='viewmodel_fadmw3_',
        # hk416 idle as the bone list / order template (same donor as G36C / CM901 / M4).
        # Measured real tracks on this model (_tracks2.py): tag_clip (reload / reload_empty),
        # tag_brass, tag_knife_attach2, tag_ads (handled by the tag_ads -> tag_torso conversion),
        # tag_weapon_left/right, j_ammo_shotgun, j_grenade_m203/m320, tag_screen_* (all viewhands
        # bones that BO2's template lacks -> skipped_bones, rest values; harmless).
        # tag_brass / tag_knife_attach2 are gun-side and not in hk416's rig -> extra_bones.
        bo2_ref='viewmodel_hk416_idle',
        slow={'sprint_loop': 1.5},   # sprint LOOP 1.5x longer (user 2026-11-20)
        extra_bones=['tag_brass', 'tag_knife_attach2'],
        # every animation is 30 fps in the MW3 files (checked one by one) -> no fps override
        # single source of truth: sounds_draft.py defines the note translation
        notes='sounds.GUNS["fad"]["notes"]',
    ),
}

# =====================================================================================
# bo2_only.GUNS['fad']   (crawl x6 from BO2 hk416; no quick / first copies needed)
# =====================================================================================
BO2_ONLY = {
    'fad': dict(
        stock_gun='hk416',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export',
                                 't6_wpn_ar_hk416_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right',
                  'crawl_out'],
        # hk416's crawl anims keep both wrists rigid to j_gun (same donor as ACR / M4 / G36C,
        # all accepted in game) -> no hand_delta
        hand_delta=[],
        # FAD has a real quick draw (pullout_fast), a real quick holster (putaway_fast) and a real
        # holster (putaway); its first draw IS the normal pullout -> nothing to copy
        reuse={},
    ),
}

# =====================================================================================
# attach_anims.GUNS['fad']
# =====================================================================================
ATTACH_ANIMS = {
    'fad': dict(
        stock_gun='hk416',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export',
                                 't6_wpn_ar_hk416_view_lod0.glb'),
        # suppressor mounts on MW3 tag_silencer (barrel thread, 1.50 in behind tag_flash)
        mw3_flash=(20.2762, 0.0, 2.6586),
        stock_flash=(22.677, -0.002, 2.43),
        # *** ESTIMATE, verify in Blender (side ortho: optic base vs top rail) ***
        # tag rule: MW3 tag_red_dot (3.3583, 0, 3.5584) - hk416 reflex mount (2.143, 0, 3.804)
        #   = (1.2153, 0, -0.2456).
        # rail cross-check: measured top rail surface 3.713 (verts near tag_red_dot, iron-sight
        #   verts excluded) vs hk416 3.96 -> z -0.247.  The two agree, so z = -0.246 is used.
        # x has no second measurement -> keep the tag value.
        # REMEMBER the M4 lesson: after changing optic_shift, re-run attach_anims, re-import
        # attach.json into Blender, re-export, pack, verify, build.
        optic_shift=(1.2153, 0.0, -0.2456),
        # no tag_laser on the FAD -> eyeballed on the right-hand side rail (the model's right rail
        # slots sit at x 7.9..17.1, y -0.29..-0.54, z 2.49..2.65)
        laser=(12.5, -0.9, 2.2),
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
