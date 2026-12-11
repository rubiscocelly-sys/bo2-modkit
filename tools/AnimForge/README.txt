AnimForge - port first-person weapon animations from newer CoD (here MWII / IW9) onto a BO2 (T6) weapon
=========================================================================================================
(See README.md for full setup, stock asset dumping, and stranger-usable onboarding.)

Status 2026-11-07: pack m16_hk416 (MWII M16 -> BO2 M27 / hk416_mp, 18 anims) merged into mp_weaponforge
through WeaponForge and tested in game: reloads, fast-mag reloads, raise / drop, first raise,
fire, last shot, sprint, select fire all OK.
Workflow + pitfalls for a new gun: skill skills/bo2-weapon-anim/SKILL.md;
per-pack cases: skills/bo2-weapon-anim/cases/m16_hk416.md, dg56_type25.md.
Status 2026-11-21: m16_hk416 final (in-game tested). dg56_type95: base anims tested 'mostly OK' (first raise was too fast ->
firstRaiseTime 1.667, grip combos written back to 1); that fix and the 7 GL anims are NOT tested. Stand-alone mod
mp_dg56_type25 (23 anims).
Pitfalls: never keep pack backups under work\packs\ (list_packages() would pick them up; use work\packs_backup\);
close the game before replacing a loaded mod's mod.ff (crash); retarget.run drops bone tracks not in `driven`.
Source: user-supplied .blend under sources\ (not shipped with this repository; see README.md).
Python 3.10+, standard library only (+ Pillow for previews). Blender 5.2 (4.x/5.x) for dumping the source rig.

Commands
  1. Dump the source rig's actions (Blender does the full FK; cast bone frames == Blender pose frames):
       blender -b sources\<your_gun>.blend --python blender_dump.py -- out.json x "?"     (list rigs / actions)
       blender -b sources\<your_gun>.blend --python blender_dump.py -- work\mw_m16_all.json COD20_M16_FirstPerson_Rig "#39" "#8" ...
     Actions by index (example rig): #39 idle (reference), #40/#41 ADS in/out, #8 reload, #10 reload empty,
     #7 fast reload, #9 fast empty reload, #1 raise, #4 drop, #2/#3 quick raise/drop, #5 first raise,
     #37/#38 hip fire / last, #35/#36 ADS fire / last (60 fps), #18 sprint loop, #31 walk->sprint,
     #21 sprint->walk, #42/#43 select semi off/on.
  2. Pack:     python -I animforge.py pack --spec packs\m16_hk416.json
     -> work\packs\m16_hk416\ : anim.json (manifest: xanims + weapon / attachmentunique field edits + report),
        raw\xanim\, preview.png (WeaponForge thumbnail), sheet.png (every anim, 7 frames each).
  3. Merge:    WeaponForge -> 模组管理 -> 武器动作 -> tick the pack -> 安装到游戏 (close the game first!).
  3b. Stand-alone mod of one pack (no WeaponForge):
       python -I animforge.py standalone --pack dg56_type95 --mod mp_dg56_type25 [--install]
       (pack xanims + its weapon / attachmentunique edits on the stock assets; Unlinker readback; installed.json)
  4. Checks:   python -I animforge.py selftest
     One anim:  python -I animforge.py convert --mw work\mw_m16_all.json --idle "#39" --action "#8" --out x --name x
     Preview:   python -I vmpreview.py out.png <xanim> [<xanim>...] --frames 0,10,20 [--side]
     Test mod:  python -I animforge.py testmod --spec test_reload.json --install   (mp_m16anim, stand-alone)

Pack spec (packs\<name>.json), per anim:
  action        source action ("#index")
  replaces      stock xanim names; every weapon / attachmentunique field of the gun holding one is redirected
  fields        {field: stock name}: only that field (lastShotAnim shares viewmodel_hk416_fire with fireAnim)
  template      stock xanim giving the bone list / notetracks (default: first of replaces)
  blend_start / blend_end   ease that end onto the exact BO2 idle (false for off-screen ends: raise start, drop end,
                sprint-loop side of sprint in/out); end_blend = frames (default 6)
  src_fps       60 for MW fire anims; frames = resample to N frames (time scaling); looped
  opts          retarget options, e.g. gun_move_scale 0.66 for sprint (MW holds the gun farther from the camera)
  notes         reload (events: mag out/in, bolt release) | raise (charging handle) | scale (stock notes rescaled) | none
  times         {weapon field: "length"} = anim length
  reload_times  reload*Time = length - 1 frame, reload*AddTime = mag-in frame
  extra_edits   plain field edits (here: Fast Mag keeps the normal magazine model)

Files
  xanim.py      read/write T6 compiled xanim (OAT v19 format); verified on all 4233 xanims of common_mp
  castfile.py   Cast reader (skeletons / anims). Some packs have hashed notetrack names -> unusable
  blender_dump.py  per-frame armature-space bone transforms of a rig's actions
  bo2rig.py     BO2 viewhands (CharForge template) + gun + mag skeleton, FK
  retarget.py   the retargeting (module docstring)
  animforge.py  commands; animpack.py = pack API shared with WeaponForge (installed.json: mod -> packs)
  vmpreview.py  PIL software renderer of the stock meshes posed by an xanim
  stock\        user-dumped OAT assets: viewmodel_hk416_* / type95_* xanims, gun + mag glb

Facts learned (all confirmed in game unless noted)
  - Weapon anim = name in a weapon field; attachmentunique combos override some. Alt weapons (sf_hk416_mp =
    burst of the select-fire attachment, dualoptic_hk416_mp) carry their own copies of the fields.
  - Translation tracks of weapon / attachment-model bones (j_bolt, j_handle, tag_bullet, tag_fast_mag) are
    OFFSETS from rest; viewhands bones (tag_weapon, arms, fingers) are absolute local values.
  - The mag is an attachment model, root tag_clip at j_gun + attachViewModelOffset; the anim's tag_clip track is
    local to that. Hidden mags are moved far off screen (stock does the same). One mag model only: MW's two-mag
    reload switches mags once the old one is 3 in out of the well.
  - Reload anims play at their own speed; reloadTime / reloadAddTime must match them. Transitions are CUT by the
    weapon time: the idle comes back when sprintOutTime ends (stock 0.2 s) -> sprint out made 0.5 s, sprintOutTime 0.5.
  - MW units cm (BO2 inches). MW gun j_gun hangs under j_wrist_ri; BO2 j_gun under tag_weapon (tag_torso child).
    ADS is tag_ads in MW and tag_torso in BO2: all anims are authored at the hip pose in tag_torso space.
  - M16 vs HK416 features differ by ~(8,0,2) in, not rigidly -> anchor-field offsets (grip, handguard, magwell,
    charging handle). Hands placed by the middle knuckle; orientation = stock-grip correction near the idle grip,
    anatomical (knuckle frame) away from it, fingers pointed like MW's away from the grip.
  - Elbow pole = BO2 idle pole turned by the MW pole's change; ends ease onto the BO2 idle (else arms pop).
  - Fire anims restart every shot: rear-sight wobble only shows on the last shot of a burst (accepted).
  - Replacing a loaded mod's mod.ff while the game runs -> crash when the mod is loaded again.

Pack dg56_type95 (2026-11-14, base tested; GL + firstRaiseTime fix NOT tested in game yet)
  MWIII DG-56 (qbravo97) -> BO2 Type 25 (type95_mp), 16 base anims (+ 7 GL anims): reload / empty / fast / fast empty,
  raise / drop / quick, first raise, fire, last shot, ADS fire, sprint in / loop / out (RPK sprint set),
  select fire (Type 25 only has select_fire_in). Source: user-supplied .blend in sources\. Dump: work\mw_dg56_all.json
  (rig COD20_DG56_FirstPerson_Rig). Actions: #42 idle, #8 reload, #10 empty, #7 fast, #9 fast empty, #1/#4 raise/drop,
  #2/#3 quick, #5 first raise, #38/#39 hip fire / last (60 fps), #36 ADS fire (60 fps), #19 sprint loop,
  #32 walk->sprint, #22 sprint->walk, #48 select semi on.
  Differences handled (retarget.DEFAULT_CFG, set per gun in animforge.GUNS[gun]['retarget'] and per source in the
  spec's "source"; defaults = M16 -> hk416, whose pack rebuilds byte-identical):
  - DG-56 has no bolt bone; charging handle j_charging_handle. Type 25 has no j_bolt / j_handle: bolt + handle are
    one bone j_reload (3.27 in travel, translation only; stock fire kicks it back on frame 0 -> "handle_blend": false
    on the fire anims so the end blend does not erase it).
  - Handle anchor = knob centres (DG-56 (-7.36,0,1.87), Type 25 (0.25,0,2.84), gun space): right-hand-grip aligned,
    the Type 25 knob is ~1 in higher, its carry handle ~1.8 in higher.
  - MWIII holds the bolt open on empty (handle 3.13 in back) and the empty reload only pulls it 0.9 in further:
    handle_hold_open keeps only the pull, stretched to 3.27; handle_follow moves the handle anchor with the knobs so
    the left hand stays on the knob through the longer pull.
  - Magazines: DG-56 j_mag1 sits mid-magazine, BO2 tag_clip at the top; the Type 25 mag is 8.5 in long and leans
    18 deg forward -> src/dst_mag_center: the BO2 mag follows the DG-56 mag about its centre. One mag bone only (the
    same j_mag1 leaves and comes back), so no mag switch.
  - The right hand swaps the mag in the normal / empty reloads (left hand in the fast ones): mag_hands le + ri.
  - gun_shift (gun rotation pivot) = mean of the four anchor offsets (7.7, 0, -0.2).
  - Fixes after Blender preview (2026-11-14): (1) normal / empty reload, right hand pushing the mag home:
    index / middle fingers sank into the mag (BO2 hand bigger, Type 25 mag 8.5 in long, 3.5 in front-back, curved)
    -> the carrying hand is placed relative to the mag shape (src/dst_mag_axis + mid-plane src/dst_mag_profile) and
    opts.palm_on_base: while the source palm is at the lower end of the mag (pushing it home), the BO2 right palm
    is put flat on the Type 25 base plate (GUNS dst_mag_base: centre + normal, palm up, fingers 30 deg front-left),
    released over 4-6.5 in palm-to-mag distance (frames 65-71). (carry_hand_shift exists but is unused: shifting
    the hand either sank the thumb into the mag or left the hand floating below the base.) (2) fast reloads:
    opts.carry_push moves the left hand + mag 3 in down / 0.8 in left (tag_torso) from 0.3 in out of the well,
    so they leave the screen (frames 13-29).
  Blender preview of the pack anims: per-frame vertex caches (.pc2) + MESH_CACHE.
  - GL sprint (2026-11-14, not installed): spec anims may set "gun" (rig variant, e.g. type95_gl = stock GL idle as the
    reference); the manifest records it under "guns" for previews. GUNS[...]['attach'] = extra rigid view models
    (glb, viewModelOffset) for previews only.

Pack dg56_type95 follow-ups (2026-11-14, see skills/bo2-weapon-anim/cases/dg56_type25.md)
  - firstRaiseTime 1.0 -> 1.667 s (= anim length; raise-type anims scale with the time field); the two grip combos
    write firstRaiseTime back to 1 (0 would inherit the weapon value).
  - GL anims for au_type95_gl: gl_sprint_in/loop/out (spec anim option "gun": type95_gl, GUNS['type95_gl'] = stock GL idle as
    reference, left hand on the M320 grip; sprintLoopTime 3.3 s; shoulder reach 1.43 in) and gl_reload / gl_reload_empty /
    gl_reload_fast / gl_reload_empty_fast. Stand-alone mod mp_dg56_type25 = 23 anims. Not tested in game.
  - retarget opt dual_mag (2026-11-21, for BaiShaZouMing): second visible mag rides bone tag_clip_full; without it output is
    byte-identical. New bones must be added to `driven` or retarget.run strips their tracks.
