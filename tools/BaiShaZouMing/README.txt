BaiShaZouMing -- new assault rifle BaiShaZouMing_mp (does NOT replace the M27)
mod: <BO2_GAME>\storage\t6\mods\mp_BaiShaZouMing (mod.ff + mod.iwd + mod.json). Built 2026-11-21.
Note: No third-party models, textures, or stock game dumps are shipped; see tools/BaiShaZouMing/README.md for setup.

  model       = red-dot variant of tools/BaishaM27 (mp_bszm_m27_rds): external rifle model + recoloured stock reflex
                sight built into the gun on tag_sights (hidden when a real optic is attached)
  animations  = MWII M16 pack (generated locally in tools/AnimForge/work/packs/m16_hk416, 18 anims) + the rds ADS
                in/out of BaishaM27; idle / crawl / dive / optic ADS stay the stock hk416 anims
  stats       = hk416_mp (M27) copied field for field; reload / sprint-loop times are the M16 pack's (they follow the anims)
  attachments = M27's, minus the grenade launcher (gl). Grip shows no model (as BaishaM27). Fast mag = the M16 fast reload.

python -I build.py [--install]     (needs locally generated ../BaishaM27/work/geom_*.json and stock/ dumps; install refuses while the game runs)

Names (all BaiShaZouMing, mixed case):
  weapon      BaiShaZouMing_mp, sf_BaiShaZouMing_mp, dualoptic_BaiShaZouMing_mp
  au          au_BaiShaZouMing_* (18)
  xmodel      t6_wpn_ar_BaiShaZouMing_view/_world, t6_attach_mag_/fastmag_/extmag_BaiShaZouMing_view/_world
  xanim       viewmodel_BaiShaZouMing_* (20)
  icon        menu_mp_weapons_BaiShaZouMing (+ _big)
  statstable  key 130 (vanilla empty row; was 12 until 2026-12-03, which clashed with the MW3 P90 / mp_weaponforge merge), reference BaiShaZouMing, display "Sonata in Veil"
  ammoName / clipName / parentWeaponName / camo stay hk416 (as every MW3 port)

Dual magazine (2026-11-21, stock SWAT-556 mechanism; offline checks only, not tested in game)
  python -I make_dual.py --check    retargets the 4 M16 reloads with retarget opt dual_mag -> work/xanim_dual/
                                    (--check: same reloads WITHOUT dual_mag must equal the pack byte for byte)
  then python -I build.py           gun view model gets bone tag_clip_full (rest (-20.911, 0, -0.383) in j_gun space,
                                    behind the camera) + a copy of the magazine mesh on it
  rule per frame: the MW mag that sits in the well rides tag_clip, any other visible MW mag rides tag_clip_full
  (identical meshes, so which bone carries which mag can swap invisibly).
  Only the tactical reload has two mags in the MWII source (new j_mag2 arrives frame 15, seats 39; the old
  j_mag1 is pulled out 27..54 and stowed): second mag on screen frames 17..48. Empty / fast reloads reuse one MW
  mag that is off screen before it comes back, so they stay single-mag. Mag-in moved 66 -> 39 (= reloadAddTime 1.3).
  Extended Mag: au_*_extclip uses viewmodel_BaiShaZouMing_reload_single (old single-mag reload) + hideTags tag_clip_full.
  Checked: parked second mag never on screen in any of the 48 anims the weapon / attachments use.

Blender demo
  python -I demo_export.py          -> work/blender_demo.json (camera-space bake; bones without track = stock idle)
  in Blender: exec(open(r"<REPO>/tools/BaiShaZouMing/blender_demo.py", encoding="utf-8").read()); bszm_build()
  N panel tab "BaiShaZouMing": one button per animation, 1x / 0.5x / 0.25x, first-person / side camera,
  "Highlight 2nd magazine" (orange = whatever rides tag_clip_full).

Status 2026-11-21: built + read back OK, NOT tested in game.
Naming note: full-pinyin CamelCase; if a custom weapon is missing in game, try an all-lowercase name first.
Optics check (Blender, offline): all 7 aim points centred; Hybrid (dualoptic) clamp clips the handguard 0.24 in and the
side clamps ~0.1 in (receiver wider than a Picatinny) -> left as is.
Method / pitfalls: skills/bo2-weapon-model-swap/SKILL.md, skills/bo2-weapon-model-swap/cases/baisha_m27.md.
