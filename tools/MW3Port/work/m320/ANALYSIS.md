M320 (MW3 m320_mp) -> BO2 secondary launcher: reference weapon + explosion analysis
2026-11-19 (static analysis + Blender verification notes)

## 1. What MW3 m320_mp is
- Standalone secondary launcher (MW3 launcher slot, like SMAW/RPG/XM25), NOT an attachment.
  weaponType=projectile, weaponClass=grenade, inventoryType=primary, fireType Full Auto (but clip 1).
- Ammo: clipSize 1, startAmmo 2, maxAmmo 1 (1 in chamber + 1 spare) -> same ammo shape as BO2 usrpg_mp.
- Projectile: model projectile_m203grenade, speed 2400, up 10, activateDist 330, lifetime 30,
  projImpactExplode=1, stickiness none, impactType grenade_explode, projExplosionType grenade.
- Damage: direct 135, explosion radius 300, inner 110, outer 25, cone 180. fireTime 0.5, reload 2.63.
- fx fields (only 4): viewFlashEffect/worldFlashEffect muzzleflashes/m203_flshview,
  projDudEffect impacts/dudimpact_m203, projTrailEffect smoke/smoke_geotrail_m203.
- Own animations (9): viewmodel_m320_idle/fire/ADS_fire/ADS_up/ADS_down/reload/pullout/putaway/sprint_in/loop/out
  (no empty, quick, crawl variants). Models viewmodel_m320_gl (first person) / weapon_m320_gl (world).
  All present under user-dumped <IW5_DIR> (xanim, xmodel, projectile_m203grenade, images, sound).

## 2. Explosion: there is NO explosion fx field on either side
- MW3 weapon file: no projExplosionEffect. Explosion visuals = projExplosionType(grenade) + impactType
  (grenade_explode) -> engine surface table -> fx/explosions/grenadeexp_<surface>.
- BO2 weapon file: has projExplosionEffect*ForceNormalUp flags only; no effect-name field either.
  Explosion fx come from the global asset `fximpacttable,ImpactFx` (common_mp.zone line 9225),
  keyed by impactType x surface. Sound: projExplosionSound (wpn_grenade_explode on all GL/M32).
- Consequence: port keeps impactType=grenade_explode + projExplosionType=grenade; the explosion looks like
  BO2 stock M32/GL. To get MW3 look would need a T6 fximpacttable/fx compiler (not available; OAT T6 fx = no).
  Do NOT use impactType rocket_explode / projExplosionType rocket (that is the RPG explosion).
- Fields that DO carry over: explosionRadius/InnerDamage/OuterDamage, projectileSpeed/Lifetime/ActivateDist,
  projTrailEffect (BO2 stock weapon/grenade/fx_trail_grenade; MW3 trail not portable), projDudEffect
  (BO2 stock impacts/fx_dud_m203), muzzle flash (BO2 stock temp_effects/fx_tmp_m203_flash).

## 3. BO2 reference weapons (vanilla dumps in tools/WeaponForge/vanilla/weapons)
| weapon | role | take from it |
|---|---|---|
| usrpg_mp | launcher-slot skeleton (**primary reference**) | inventoryType=primary, ammoCounterClip=Rocket, ammoName/clipName, hud/kill/ammo icon wiring, drop ammo, ignoreAttachments, reloadShowRocketTime/reloadAddTime timing semantics, anim field set incl. empty/crawl/dtp variants, statstable row group weapon_launcher |
| gl_hk416_mp / gl_type95_mp | projectile behaviour (**secondary reference**) | weaponClass=grenade (required for TR_GRAVITY arc; see research/launchers/BALLISTICS.md), impactType=grenade_explode, projExplosionType=grenade, projExplosionSound, projDudEffect, projectile_m203grenade, speed 1800, explosion 256/135/50 |
| m32_mp | closest single weapon | weaponClass=grenade, primary, grenade_explode, stat group weapon_launcher (row 63, not selectable: unlock -1). Killstreak weapon; 6-round clip, so do not copy ammo/anims |
| smaw_mp, fhj18_mp | NOT suitable | lock-on/guided (Sidewinder), rocket explosion |

Recommended: copy usrpg_mp's 1027 fields, overwrite weaponClass=grenade and the projectile/explosion block
from gl_hk416_mp, then apply MW3 m320 numbers.

## 4. Field mapping (target = BO2 weapon `m320mw3_mp`, name must not collide)
- Note (later verified in research/launchers/BALLISTICS.md): weaponClass MUST be `grenade` (not `rocketlauncher`)
  so BO2 uses TR_GRAVITY parabolic arc instead of linear rocket physics.
- Keep from usrpg_mp: inventoryType primary, ammoCounterClip Rocket, fireType Single Shot,
  requireLockonToFire 0, guidedMissileType None, ignoreAttachments -> 1 and attachments empty,
  altWeapon empty, aimDownSight 1, adsFire 1.
- From gl_hk416_mp: weaponClass grenade, impactType grenade_explode, projExplosionType grenade,
  projExplosionSound, projDudEffect, projTrailEffect, projectileModel projectile_m203grenade,
  viewFlash/worldFlash, explosionCameraShake*.
- From MW3 (numbers): damage 135, explosionRadius 300 (BO2 units are the same inches), inner 110, outer 25,
  projectileSpeed 2400, projectileSpeedUp 10, projectileActivateDist 330, fireTime 0.5, reloadTime 2.63,
  raise 0.865, drop 0.6, sprint in/out 0.36, ADS 0.4.
- stat/CAC row: statstable.csv key **56** (row 58, empty, right after USRPG row 57) is free; copy the USRPG row
  and change name/key/icon, attachments column empty, group weapon_launcher, slot `secondary`.

## 5. Blender-side results
- make_scene.GUNS['m320'] / bo2_only.GUNS['m320'] / pack_anims.GUNS['m320'] added (pack_anims also got `extra_bones`:
  model-own bones j_aim_sight, j_grenade_m203, j_m203_tip, j_reload, tag_clip, tag_flash are not in any BO2 launcher
  anim, without them the reload barrel/shell motion would be dropped).
- MW3 first-person model viewmodel_m320_gl: bones j_gun, j_aim_sight, j_grenade_m203, j_reload, tag_clip, tag_flash
  (9.03,0,0.04), j_m203_tip (15.8). Reload checked in Blender (78 frames @30fps): breech opens, shell loaded
  at note weap_m320_load_plr frame 42 => reloadAddTime = 42/30 = 1.4 s; reloadTime = 78/30 = 2.6 s (MW3 field 2.63).
  Notes: lift 2, chamber_open 5, eject 18, load 42, chamber_close 56.
- ADS: ads_up end frame in Blender: flip-up ladder sight centered on the crosshair, no correction needed.
- Crawl (BO2-only): donor = BO2 usrpg crawl (stock exported to tools/AnimForge/stock). bo2_only `limit_reach`
  scales the gun delta per frame to keep both rigid-grip wrists in reach (smoothed): drift 0.00 in; wrists >=17 in
  from camera in every crawl.
- Third person: MW3 weapon_m320_gl world model (3 LODs) uses the same muzzle-at-origin convention as BO2 usrpg
  world model => use unshifted.
- First-person tag_flash is in the middle of the receiver (x 9.03) in MW3 too; BO2 launches the grenade from tag_flash,
  so it appears from there as in MW3.
- Packed to work\m320\xanim\viewmodel_m320mw3_* (17 files). Sound notes:
  sndnt#fly_m320mw3_{lift,chamber_open,eject,load,chamber_close}.
