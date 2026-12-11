"""DRAFT config for MW3 Type 95 -> BO2 (weapon mw3_type95_mp, statstable key 52, mod mp_type95_mw3).

NOT executed by the toolchain: this file only defines the dictionaries to paste into
_modtools\\MW3Port (build_mod.py / make_scene.py / pack_anims.py / bo2_only.py /
attach_anims.py).  Nothing here writes to the project directory.

Facts taken from the MW3 assets (measured with _recon.py / _parts.py / _tracks2.py / _mag.py /
_rail.py, 2026-11-21; numbers in _recon_type95.txt):
  view model   model_export\\viewmodel_type95_iw5_lod0.xmodel_export   17 bones, 1731 verts,
               2854 tris, 2 materials (2624 type95 / 230 type95_sight_on)
  world models model_export\\weapon_type95_iw5_lod0..2   636 / 358 / 219 verts
  clip model   NONE: iw5_type95_mp has an EMPTY worldClipModel; the view model carries the whole
               magazine as one clean island on tag_clip (36 verts, 0 verts shared with j_gun) and
               the world mag is split out of the world model by build_mod.split_model()
  MAGAZINE     -> normal BO2 attach-mag split (t6_wpn_ar_type95_mw3_clip)
  bones        j_gun, j_reload (56 verts, rotates in fire and reload_empty), tag_acog_2, tag_brass,
               tag_clip, tag_eotech, tag_flash, tag_hamr_hybrid, tag_heartbeat, tag_m203,
               tag_m320, tag_magnifier, tag_red_dot, tag_shotgun, tag_sight_on, tag_silencer,
               tag_thermal_scope
               ** NO tag_foregrip, NO tag_sight_off, NO tag_laser, NO j_bolt **
  tag_flash    ( 16.3620,  0.0000, 1.2197)   fx muzzle
  tag_silencer ( 13.9572,  0.0000, 1.2197)   suppressor mount (2.40 in behind tag_flash)
  tag_clip     ( -8.3800,  0.0000, -0.6780)   view mag offset (BEHIND the grip: bullpup)
  world tag_clip (-17.4202, 0.0000, -2.1014) tag_weapon space
  tag_brass    ( -8.3783,  0.0000, 0.0044)   rear of the receiver, next to the magazine
  tag_red_dot  ( -1.1160,  0.0000, 5.2002)   optic position on top of the carry handle
  BULLPUP      x + is forward: muzzle tag_flash x +16.36, magazine tag_clip x -8.38.  The ejection
               port is therefore at the REAR (tag_brass x -8.38) - a right-handed shooter's cheek is
               next to it.  Nothing to author: BO2's shell-eject fx is the global fx_rifle_shell
               spawns at the gun's tag_brass-equivalent, but do not expect the casing to fly out
               where a SCAR/M4 throws it.  The BO2 sound/ejection reference gun is irrelevant here.
  iron sights  ONLY tag_sight_on exists (no folded set): 140 verts, part of the big welded island,
               material type95_sight_on, geometry = the full-length carry handle + front post.
               The MW3 optic tags sit ABOVE it (z 5.20..5.38 vs receiver top 2.76), i.e. MW3 mounts
               optics on top of the handle.  -> do NOT rename it to tag_sights: the handles must
               stay visible or the optic would float 2.4 in above the bare receiver.  The stock
               au hideTags (tag_sights) then matches nothing, exactly like the AK-47 port.
  Actions      idle fire fire_ads reload reload_empty pullout putaway sprint_in sprint_loop
               sprint_out ADS_up ADS_down   (all 30 fps; ADS_up/down are the only capitalised
               MW3 files, hence the alias entries below)
  Missing      first_time_pullout (firstRaiseAnim IS pullout -> aliased), pullout_fast /
               putaway_fast (quickRaise / quickDrop ARE pullout / putaway -> aliased), separate
               last-shot, crawl x6 / dtp x3 (BO2-only), grip_*, select_fire (MW3 has no `sf`),
               per-optic ADS (1-bone tag_ads variants; attach_anims regenerates them)
  Skin         slot0 mc/mtl_weapon_type95           2624 tris -> weapon_type95_col/nml/spc
               slot1 mc/mtl_weapon_type95_sight_on   230 tris -> same atlas (loses its own shader)
  INSURANCE    LEFT.  Side detail exists only on the LEFT flank: the 60-vert / 96-tri sling ring
               at x -4.99..-4.01, y +0.75..+0.92, z 0.31..1.29 and the 46-vert / 67-tri charging
               handle at x 9.62..9.86, y +0.77..+1.46, z 0.55..1.22.  The RIGHT flank in the same
               x/z window is one plain surface (type95_fc_left.png / type95_fc_right.png).  Real
               Type 95 (QBZ-95): the combined safety / fire-mode selector sits BEHIND THE MAGAZINE
               ON THE LEFT, i.e. exactly the flank the model details -> LEFT, so the BO2
               select-fire reference stays hk416 and NO sf_ref key is written.
  SF           MW3 attachments: acog eotech reflex thermal shotgun m320 hybrid heartbeat rof
               silencer xmags - there is NO `sf`.  The gun is 3-round burst in MW3; BO2's sf on a
               burst gun would have to switch to FULL AUTO (stock sig556 / xm8 direction), which
               attachments.make cannot express (it copies the hk416 sf delta = 3-round burst).
               -> sf is left OUT of the statstable list for this gun (REPORT.md section 7);
               select_fire_in/out anims are still generated because the au files reference them.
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
# build_mod.GUNS['type95']  (schema = GUNS['acr']; tool key 'type95', asset gun='mw3_type95')
# =====================================================================================
GUNS = {}

GUNS['type95'] = dict(
    mod='mp_type95_mw3',
    weapon='mw3_type95_mp',

    # --- first person model ---------------------------------------------------------
    model=os.path.join(MW3_ROOT, r'model_export\viewmodel_type95_iw5_lod0.xmodel_export'),
    view='t6_wpn_ar_type95_mw3_view',
    mag='t6_wpn_ar_type95_mw3_clip',
    view_tpl='t6_wpn_ar_hk416_view',
    mag_tpl='t6_attach_mag_hk416_view',

    # --- material / textures --------------------------------------------------------
    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_ar_hk416.json'),
    material='mc/mtl_t6_wpn_ar_type95_mw3',
    images={'colorMap': ('weapon_type95_col', 'weapon_type95_mw3_col'),
            'normalMap': ('weapon_type95_nml', 'weapon_type95_mw3_nml'),
            'specularMap': ('~weapon_type95_spc-rgb&weapon~428875c2', 'weapon_type95_mw3_spc')},

    # nothing to drop / hide: the carry handle must stay visible (optics sit on top of it)
    drop_bones=[],
    rename={},

    # --- animations -----------------------------------------------------------------
    anim_prefix='viewmodel_mw3_type95_',
    anims={
        'idleAnim': 'idle', 'emptyIdleAnim': 'idle',
        'fireAnim': 'fire', 'lastShotAnim': 'fire',
        'adsFireAnim': 'ads_fire', 'adsLastShotAnim': 'ads_fire',
        'reloadAnim': 'reload', 'reloadEmptyAnim': 'reload_empty',
        'raiseAnim': 'pullout', 'emptyRaiseAnim': 'pullout',
        'dropAnim': 'putaway', 'emptyDropAnim': 'putaway',
        'firstRaiseAnim': 'first_time_pullout',   # MW3 has none: pullout aliased in make_scene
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
    mw3_weapon='iw5_type95_mp',
    times=['adsReloadTransTime', 'adsTransInTime', 'adsTransOutTime',
           'raiseTime', 'dropTime', 'emptyRaiseTime', 'emptyDropTime',
           'firstRaiseTime', 'quickRaiseTime', 'quickDropTime',
           'reloadTime', 'reloadEmptyTime', 'reloadAddTime',
           'sprintInTime', 'sprintLoopTime', 'sprintOutTime'],
    extra={'reloadQuickTime': 'reloadTime',
           'reloadQuickEmptyTime': 'reloadEmptyTime',
           'reloadQuickAddTime': 'reloadAddTime'},
    displayname='Type 95 (MW3)',
    stats=True,
    fields={'sprintLoopTime': '0.869'},   # MW3 0.579 x 1.5 (user 2026-11-20: sprint loop 2/3 speed)

    # --- third person ---------------------------------------------------------------
    world='t6_wpn_ar_type95_mw3_world',
    world_mag='t6_wpn_ar_type95_mw3_clip_world',
    world_tpl='t6_wpn_ar_hk416_world',
    world_mag_tpl='t6_attach_mag_hk416_world',
    world_models=[os.path.join(MW3_ROOT, r'model_export\weapon_type95_iw5_lod%d.xmodel_export' % i)
                  for i in range(3)],
    # view tag_flash (16.3620, 1.2197) -> world tag_flash (7.9452, -0.6848): shift (-8.4168,
    # -1.9045).  Different mesh (636 vs 1731 verts) -> muzzle delta, not a pure translation; the
    # world tag_silencer delta differs by 0.56 in in x (bullpup: the world model's barrel is
    # shorter).  Third-person needs an in-game check.
    world_shift=(-8.4168, 0.0, -1.9045),
    mw3_world_flash=(7.9452, 0.0, -0.6848),
    stock_world_flash=(11.02, 0.0, -0.44),
    stock_view_rail=3.96,
    stock_world_rail=1.01,

    # --- attachments -----------------------------------------------------------------
    gun='mw3_type95',
    stock_gun='hk416',
    stock_statstable_atts='reflex fastads dualclip acog grip stalker rangefinder steadyaim '
                          'holo silencer fmj dualoptic extclip mms sf',
    # sf alias = full-auto version (2026-11-21), numbers derived from BO2 patch_mp pairs
    # sa58/sf_sa58 and saritch/sf_saritch (semi) resp. xm8/sf_xm8 and sig556/sf_sig556 (burst)
    sf_override={'fireType': 'Full Auto', 'fireTypeIcon': 'hud_mp_firerate_auto', 'fireTime': '0.075', 'flourishTime': '0.075', 'burstFireDelay': '0.1', 'maxDamageRange': '400', 'adsViewKickCenterSpeed': '800', 'hipViewKickCenterSpeed': '800'},
    statstable_key='52',
    optic_keys={'reflex', 'acog', 'holo', 'rangefinder', 'mms', 'dualoptic'},
    # no grip_view/grip_world/grip_*: MW3 Type 95 has no grip actions (and no tag_foregrip)
    fx_models=(
        ('fx_rifle_shell', 'fx_pistol_shell',
         os.path.join(MW3_ROOT, r'model_export\fx_rifle_shell_lod0.xmodel_export'), 'mc/mtl_fx_shell'),
        ('fx_rifle_shell_blur', 'fx_pistol_shell',
         os.path.join(MW3_ROOT, r'model_export\fx_rifle_shell_blur_lod0.xmodel_export'),
         'mc/mtl_fx_shell_alpha'),
    ),
    camo_partition=dict(
        asset='camo_mw3_type95',
        base_camo='camo_hk416',
        mat_a='mc/mtl_t6_wpn_ar_type95_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_ar_type95_mw3_camo2',
        a_shells=[0, 1, 2, 3, 5, 7],
        b_shells=[i for i in range(60) if i not in (0, 1, 2, 3, 5, 7)],
    ),
)


# =====================================================================================
# make_scene.GUNS['type95']
# =====================================================================================
MAKE_SCENE = {
    'type95': dict(
        model=os.path.join(MW3_ROOT, r'model_export\viewmodel_type95_iw5_lod0.xmodel_export'),
        anim_dir=os.path.join(MW3_ROOT, 'xanim'),
        prefix='viewmodel_type95_',
        anims=['idle', 'fire', 'ads_fire', 'first_time_pullout', 'reload', 'reload_empty',
               'pullout', 'pullout_quick', 'putaway', 'putaway_quick',
               'sprint_in', 'sprint_loop', 'sprint_out', 'ads_up', 'ads_down'],
        alias={'ads_fire': 'fire_ads',            # MW3 viewmodel_type95_fire_ads
               'ads_up': 'ADS_up',                # MW3 capitalises these two
               'ads_down': 'ADS_down',
               'first_time_pullout': 'pullout',   # MW3 has no first draw -> duplicate the pullout
               'pullout_quick': 'pullout',
               'putaway_quick': 'putaway'},
    ),
}

# =====================================================================================
# pack_anims.GUNS['type95']
# =====================================================================================
PACK_ANIMS = {
    'type95': dict(
        out_prefix='viewmodel_mw3_type95_',
        # hk416 idle as the bone list / order template.  Measured tracks (_tracks2.py): j_reload
        # (rot in fire / reload_empty), tag_clip (reload / reload_empty), tag_brass,
        # tag_knife_attach2, tag_weapon_left/right, j_motion_tracker_roty.
        bo2_ref='viewmodel_hk416_idle',
        slow={'sprint_loop': 1.5},   # sprint LOOP 1.5x longer = 2/3 speed (user 2026-11-20)
        extra_bones=['j_reload', 'tag_brass', 'tag_knife_attach2', 'j_motion_tracker_roty'],
        # every MW3 animation is 30 fps (checked one by one) -> no fps override
        notes='sounds.GUNS["type95"]["notes"]',
    ),
}

# =====================================================================================
# bo2_only.GUNS['type95']   (crawl x6 from BO2 hk416; no quick / first copies needed)
# =====================================================================================
BO2_ONLY = {
    'type95': dict(
        stock_gun='hk416',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export',
                                 't6_wpn_ar_hk416_view_lod0.glb'),
        transfer=['crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right',
                  'crawl_out'],
        # hk416's crawl anims keep both wrists rigid to j_gun -> no hand_delta
        hand_delta=[],
        # first_time_pullout / pullout_quick / putaway_quick are duplicated by make_scene's
        # alias entries, so there is nothing to copy here
        reuse={},
    ),
}

# =====================================================================================
# attach_anims.GUNS['type95']
# =====================================================================================
ATTACH_ANIMS = {
    'type95': dict(
        stock_gun='hk416',
        stock_model=os.path.join(ANIMFORGE, 'stock', 'model_export',
                                 't6_wpn_ar_hk416_view_lod0.glb'),
        # suppressor mounts on MW3 tag_silencer (barrel thread, 2.40 in behind tag_flash)
        mw3_flash=(13.9572, 0.0, 1.2197),
        stock_flash=(22.677, -0.002, 2.43),
        # *** ESTIMATE, verify in Blender (side ortho: optic base vs the carry-handle top) ***
        # tag rule: MW3 tag_red_dot (-1.1160, 0, 5.2002) - hk416 reflex mount (2.143, 0, 3.804)
        #   = (-3.2590, 0, +1.3962).  The rail measurement (+-2.5 in band, iron-sight verts
        #   excluded) gives 3.7101 -> z +(-0.2499) against the RECEIVER top, which is the wrong
        #   surface here: on this gun the optics sit on the carry handle (z 5.2), so the tag value
        #   is used.  The handle is NOT hidden (rename={}), so the optic has something to sit on.
        #   x = -3.259 moves the optic rearward on the handle; check it in a side ortho render.
        optic_shift=(-3.259, 0.0, 1.396),
        # no tag_laser -> eyeballed on the RIGHT-hand side of the handguard (right surface
        # y approx -0.82 at x 4.5..9.5, bore z 1.22)
        laser=(7.0, -1.05, 1.40),
        optics={'reflex': 'reflex', 'acog': 'acog', 'holo': 'eotech',
                'rangefinder': 'rangefinder', 'mms': 'mms',
                'dualoptic': ('rmr_top', 'rmr_bottom')},
        transfer=['select_fire_in', 'select_fire_out', 'rmr_alt_raise_up', 'rmr_alt_raise_down'],
        # INSURANCE LEFT (see the module docstring) -> no sf_ref, select-fire anims from hk416.
        # They are only needed because the au files reference them (sf itself is not listed).
        grip=[],
    ),
}


if __name__ == '__main__':
    for name in ('GUNS', 'MAKE_SCENE', 'PACK_ANIMS', 'BO2_ONLY', 'ATTACH_ANIMS'):
        print('%-12s %s' % (name, sorted(globals()[name])))
