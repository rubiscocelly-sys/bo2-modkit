MW3Port: MW3 (IW5) first-person weapon -> BO2 (T6). Started 2026-11-18 with the ACR.
(See README.md for full Chinese onboarding, MW3 retail extraction, and ref/ bootstrap instructions.)

Key fact: MW3 viewmodel_base_viewhands and BO2 viewhands are the same skeleton with the same rest
offsets, so MW3 animations are copied as-is (no retarget). Only two engine differences are handled:
  1. hip pose: MW3 hip = tag_ads (-1.11, 0, 0) + tag_torso (-4.632, 0, -0.377) written by every hip
     anim; BO2 hip anims can't write tag_torso (rest -4.632, 0, -1.377). The difference is folded into
     tag_torso's children (tag_weapon, j_shoulder_le/ri) per frame -> MW3-exact world pose.
  2. ADS: MW3 ads_up/down animate tag_ads; BO2's animate tag_torso:
     torso_bo2(f) = tag_ads(f) * ADS_HIP^-1 * rest_torso.
Gun-model bones (j_bolt, tag_clip): translation written as offset from rest.
BO2 arms clip into the ACR less than MW3's own arms on every frame of all 13 anims (measured in
Blender), so the copied animations need no per-frame fixes for the arm swap.

Pipeline
  python -I extract_fx.py --export              -> <IW5_DIR>\fx (498 MW3 fx JSON, GrayWolf v0.13.0)
      OAT cannot dump IW5 FxEffectDef (official table: dumping/loading both no), so
      Unlinker --include-assets fx writes only zone_source and zero fx. GrayWolf reads the
      fastfile offline: disk-export <common_mp.ff> --game mw3 --install <MW3_GAME> --type fx.
      Measured 498/498, 19.4 MB, 0 failures, 1.4 s. '--check' verifies, '--audit' checks
      every dependency against the asset library.
  python -I extract_fx.py --gun acr             -> work\acr\fx.json (mw3 fx fields, BO2
      stock fx per field, child effects, materials/models/sounds, same-name portability)
  python -I make_scene.py --gun acr            -> work\acr\scene.json (rig, meshes, 13 actions)
  Blender:  SCENE_JSON = r'...\work\acr\scene.json'
            exec(open(r'...\blender_build.py', encoding='utf-8').read())
            -> collection MW3Port_acr: MW3Rig_acr (95 bones, Action per anim), gun_acr, arms_bo2,
               arms_mw3 (green reference, hidden), MW3Cam on tag_camera (cg_fov 65).
               N-panel tab "MW3Port": one button per animation, MW3 arms on/off.
            Edit keys on the rig (inches, COD axes: X forward, Y left, Z up).
  python -I bo2_only.py --gun acr              -> work\acr\bo2_only.json: BO2-only anims (crawl x6 from
                                                  hk416: gun motion as a delta in the gun frame, wrists rigid
                                                  to the MW3 idle grip, 2-bone arm IK; pullout/putaway_quick =
                                                  MW3 pullout/putaway + stock notes)
  Blender:  ADD_JSON = r'...\work\acr\bo2_only.json'
            exec(open(r'...\blender_build.py', encoding='utf-8').read())   (adds actions, no rebuild)
  python -I attach_anims.py --gun acr          -> work\acr\attach.json: optic ADS (sight placed exactly as on the
                                                  stock gun), grip_* variants (MW3 mg36 foregrip hold), select
                                                  fire / dual-optic flip from hk416, + attachment mounts
  python -I attach_preview.py --gun acr        -> attach_preview.json (attachment meshes)
  Blender:  ADD_JSON = attach.json -> blender_build.py;  ATTACH_JSON = attach_preview.json -> blender_attach.py
  Blender:  OUT_JSON = r'...\work\acr\edited.json'
            exec(open(r'...\blender_export.py', encoding='utf-8').read())
  python -I pack_anims.py --gun acr            -> work\acr\xanim\viewmodel_acr_* (T6 v19)
  python -I verify_pack.py --gun acr           -> FK BO2 rule vs MW3, must print ALL OK
                                                  (tolerance 0.1 in / 0.6 deg = xanim int16 quats near w=0)

  python -I build_mod.py --gun acr [--install] [--fx-shell] -> build\acr\zone_out\mp_acr_mw3\mod.ff + mod.iwd
      Default keeps BO2's xmodel,, references. --fx-shell replaces fx_rifle_shell[_blur]
      with the MW3 casing for every BO2 weapon that uses that fx while the mod is loaded
      (MP7 uses the stock fx_pistol_shell and is not affected).
      base = work\acr\base (acr_mp = full hk416_mp copy, statstable idx 33, localize, icons)
      + view model t6_wpn_ar_acr_mw3_view (MW3-native position, tag_sight_off mesh dropped,
      tag_sight_on -> tag_sights) + mag t6_attach_mag_acr_mw3_view (attachViewModel7, offset =
      MW3 tag_clip (6.116, 0, -1.042)) + material mc/mtl_t6_wpn_ar_acr_mw3 (stock hk416 weapon
      material, MW3 ACR col/nml/spc, white AO) + 21 xanims + MW3 timings.
      Stock assets are relinked as references; readback checks weapon fields, xanims, models.
      glTF facts: OAT root bone rotation = -90 deg about X (COD -> glTF (x, z, -y)), uv as in
      xmodel_export, triangle order reversed vs xmodel_export (same as stock in glTF space).

Notes: MW3 notetracks are renamed to BO2 hk416 sound/rumble notes (pack_anims.GUNS[gun]['notes']);
'viewmodel_small' and 'interruptible' are dropped.
Re-running blender_build.py deletes the rig and its actions: export edits first.

Grip rule: only make grip_* anims when the MW3 gun has its own grip anims (MW3 LMGs / shotguns).
Otherwise set grip=[] (no grip_src) in attach_anims.GUNS and leave out grip_view & co in
build_mod.GUNS: the grip attachment then has NO model and plays the plain anims (stats only;
attachments.make clears the model, AnimMap falls back; build_mod refuses a mismatch). The ACR's 21 grip_*
(left hand borrowed from MW3 mg36) are the one exception, kept because they were tested.

MW3 assets: paths.IW5 (<IW5_DIR>, configured via BO2_IW5 or tools/config.local.json).

Sounds (sounds.py, ACR tested in game OK; MW3 alias -> wav / volume / pitch: python -I mw3_aliases.py "<regex>"):
MW3 wavs from <IW5_DIR>\sound (extracted from retail zone\<lang>\common.ff / localized_common_mp.ff).
Alias -> wav / pitch / volume read from the MW3 snd_alias_list records in the decompressed zone
(0x70-byte snd_alias_t; first use of a wav is inline right after its alias, later uses are zone pointers).
build_mod puts a soundbank asset (mpl_<gun>_mw3.all) into mod.ff: aliases.csv rows copied from
the stock hk416 aliases (bo2_alias_templates.csv), FileSource must end in .wav, wavs resampled to 48 kHz
(Linker warns otherwise). Linker writes <bank>.sabl next to mod.ff; --install copies it to the mod folder and
to mod\sound\. Reload foley = xanim notes sndnt#fly_<gun>_mw3_* (sounds.GUNS[gun]['notes'], used by pack_anims).
Fire / dryfire weapon fields and the silencer au point at the new aliases.
Check console.log for: Adding prioritized sound bank "mpl_acr_mw3.all".

Silencer (2026-12-02, models/positions finalized in game): au_<gun>_silencer uses the MW3 can
(viewmodel/weapon_silencer_01 AR/LMG/SMG, 02 revolvers, 03 snipers/shotguns) on the gun's tag_silencer at
offset 0, hideTags only tag_tip (Barrett/AS50 brake); no tag_silencer -> tag_flash. Non-revolver pistols +
machine pistols keep the stock BO2 pistol box (attachments.box_offset: 0.44 in behind the muzzle,
top +0.65 over the bore, capped at front sight +0.05, centred on j_gun y=0). Per gun: MW3_SIL_KIND
(attachments.py), cfg silencer_bone (mp412 -> j_reload), silencer_box_offset, silencer_hide_tags,
mw3_silencer=False/'01'/'02'/'03'. Table: research\silencer_1202\SILENCER_TABLE.md.

Status: mp_acr_mw3 tested in game: anims, MW3 stats, attachments, third person, sounds OK.
Full case write-up: skills/bo2-mw3-weapon-port/cases/acr.md.
FX (offline only): extraction solved with GrayWolf (498/498 fx JSON, 19.4 MB, 1.4 s). build_mod can also
replace the two MW3 shell-eject models (fx_rifle_shell, fx_rifle_shell_blur; stock BO2 materials
mc/mtl_fx_shell[_alpha]) but only with --fx-shell, because fx_rifle_shell is shared by every BO2 rifle:
while the mod is loaded the stock rifles would use the MW3 casing too. Default build keeps BO2's xmodel,,
references. MP7 uses fx_pistol_shell, which common_mp defines itself (all pistols share it), so --fx-shell
is a no-op for MP7. MW3 muzzle-flash materials have no BO2 same-name counterpart and BO2's gfx_fxt_* are
global, so the port keeps BO2's stock flash; 1:1 flash needs a T6 fx compiler (OAT and GrayWolf cannot build T6 fx).
Not done: grenade launcher attachment (deferred), dive-to-prone (hk416 does not set those fields).
Fast mag = BO2 generic dualclip reloadTimeScale 0.675 (shared by all guns), no special anims.

MP7 (mp_mp7_mw3, tested OK; case: skills/bo2-mw3-weapon-port/cases/mp7.md)
  Names must differ from the stock reference gun: anim prefix viewmodel_mp7mw3_, build_mod gun='mp7mw3'
  (au_mp7mw3_*, sf_mp7mw3_mp). Same-name assets in mod.ff override the stock MP7.
  Blender: several guns in one session -> export with GUN='mp7' (blender_export.py). Iron-sight ADS raise:
  blender_ads_drop.py (GUN='mp7'; DROP=0.14), run once per rebuilt scene, keep pack_anims ads_drop = 0.

Demo panel: blender_panel.py v2 - N panel tab MW3Port, per-gun animation list (grouped), click = play +
camera (first person / side / top / 3-4 rear) + speed + 'Play all'. exec it in Blender after the scene is built
(blender_build.py also installs it). Per-gun configs in smg_drafts\ loaded by smg_guns.py.

----------------------------------------------------------------------
Update (full port rules in skills/bo2-mw3-weapon-port/guns_status.md and SKILL.md)
- Weapon names: rifles are mw3_<name>_mp / gun='mw3_<name>'; SMG / launchers keep <name>mw3_mp.
  Never reuse the reference gun's names for anims / au / sf / models (same-name assets override stock).
- Guns added through smg_guns.py loader: drafts in smg_drafts\<gun>_build.py / <gun>_sounds.py.
- install_all.py installs every single-gun mod + collections (game must be closed). Collection build:
  tools/WeaponForge/collection.py build mp_mw3_rifles --install (rerun after any single-gun rebuild).
- hud_icons.py: small HUD icon = MW3's own hud_<gun> gray image (not weapon_<gun>).
- Defaults for every new gun: sprint_loop slow 1.5 + sprintLoopTime 0.869 (launchers 2.0); check MW3 anim fps (RPG-7 = 24);
  after any optic_shift change re-run attach_anims -> ADD_JSON into Blender -> export -> pack -> verify -> build.
- Selector side: left = hk416 select_fire reference, right (AK, MK14) = an94 via attach_anims.GUNS[gun]['sf_ref'].
- Demo panel: blender_panel.py (N panel tab MW3Port). Weapon list: MW3_MP_WEAPONS.md / mw3_mp_weapons.csv.
- camo_partition alt_src_mat: a second MW3 material that should still take the A/B camo (SPAS12 body) ->
  set alt_src_mat=<MW3 material>, scope_base_mat=<its material_map target>, scope_mat_a/b=<new names>;
  it reuses the scope camo slots 3/4. Materials left in material_map without it stay stock (no camo).
