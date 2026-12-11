# T6 (Black Ops 2) Multiplayer Map Anatomy: `mp_nuketown_2020` vs Community `zm_ShepsNacht`

## Asset inventory

### Fastfile overview
- **Stock MP map (`mp_nuketown_2020`)**: `zone/all/mp_nuketown_2020.ff` (`38,472,064` bytes) paired with streamed texture archive `zone/all/mp_nuketown_2020.ipak` (`165,543,936` bytes), language soundbank fastfile `zone/english/en_mp_nuketown_2020.ff` (`832` bytes), and DLC loadscreen fastfile `zone/all/dlc0_load_mp.ff` (`2,880` bytes + `dlc0_load_mp.ipak` `688,128` bytes). (`Get-ChildItem` on `zone/all/` and `zone/english/`).
- **Community custom map (`zm_ShepsNacht` v1.4)**: extracted `zm_ShepsNacht/zm_transit.ff` into `tools/MapPort/work/nacht/zm_transit.ff` (`187,411,584` bytes). No `.ipak` is shipped with `zm_transit.ff` in `社区模组参考/zm_ShepsNacht_v1.4.zip` (zip entries: `zm_ShepsNacht/mod.ff`, `zm_ShepsNacht/zm_transit.ff`, `zm_ShepsNacht/zm_transit_patch.ff`).
- **Stock TranZit reference (`zone/all/zm_transit.ff`, `58,935,232` bytes)**: inspected with `Unlinker.exe --list` (`6,820` total assets) to distinguish inherited TranZit assets in Nacht from Nacht-specific additions.

### Per-type asset counts (`Unlinker.exe --list`)
Sources: `tools/MapPort/work/t6_nuketown/list.txt`, `tools/MapPort/work/nacht/list.txt`, and `tools/MapPort/research/A_t6_inventory.json`.

| Asset Type | `mp_nuketown_2020.ff` | Nacht `zm_transit.ff` | Stock `zm_transit.ff` (ref) | Notes |
|---|---:|---:|---:|---|
| `attachment` | 0 | 15 | 15 | ZM map bundles attachments |
| `attachmentunique` | 0 | 66 | 66 | ZM map bundles weapon variants |
| `camo` | 0 | 37 | 37 | ZM map bundles camos |
| `clipmap` | 1 | 1 | 1 | BSP collision (`maps/mp/<map>.d3dbsp`) |
| `comworld` | 1 | 1 | 1 | BSP primary/world lights (`maps/mp/<map>.d3dbsp`) |
| `destructibledef` | 9 | 0 | 0 | Nuketown mannequins + cars |
| `footstepfxtable` | 0 | 1 | 1 | |
| `footsteptable` | 7 | 6 | 6 | |
| `fx` | 155 | 165 | 159 | Particle effects |
| `fximpacttable` | 1 | 0 | 0 | `ImpactFx` |
| `gameworldmp` | 1 | 1 | 1 | BSP game/AI world (`maps/mp/<map>.d3dbsp`) |
| `gfxworld` | 1 | 1 | 1 | BSP render world (`maps/mp/<map>.d3dbsp`) |
| `glasses` | 1 | 0 | 0 | Breakable glass (`glasses(n=2)` in nuketown) |
| `image` | 1,231 | 2,511 | 1,908 | Textures, lightmaps, reflection probes |
| `keyvaluepairs` | 1 | 1 | 1 | Named `<map>` |
| `lightdef` | 2 | 8 | 8 | Light gobo/falloff definitions |
| `localize` | 0 | 78 | 0 | Nacht adds BO1 ZM weapon strings |
| `mapents` | 1 | 1 | 1 | Entity text (`maps/mp/<map>.d3dbsp`) |
| `material` | 897 | 2,376 | 1,988 | Surface/FX/UI materials |
| `physconstraints` | 7 | 0 | 0 | Car destructible constraints |
| `physpreset` | 21 | 7 | 7 | Physics presets |
| `rawfile` | 3 | 90 | 88 | Vision, sun, rumble, shock, atr, `<map>` |
| `script` | 14 | 2 | 2 | Compiled GSC/CSC bytecode |
| `skinnedverts` | 1 | 1 | 1 | Named `skinnedverts` |
| `soundbank` | 1 | 3 | 0 | `mpl_nuketown_2020.all` vs `zmb_nacht_*.all` |
| `stringtable` | 1 | 1 | 1 | `mp/configstrings/configstrings_<map>.csv` |
| `techniqueset` | 161 | 216 | 213 | Shader technique sets |
| `tracer` | 0 | 9 | 9 | |
| `vehicle` | 0 | 1 | 1 | `zombie_bus` |
| `weapon` | 1 | 135 | 107 | Nuketown: `vcs_controller_mp`; Nacht: BO1+BO2 ZM weapons |
| `xanim` | 9 | 1,843 | 1,392 | |
| `xglobals` | 0 | 1 | 1 | `xGlobalsSingleton` (in `frontend.ff` / ZM maps, not MP map FFs) |
| `xmodel` | 444 | 959 | 799 | Static/animated/destructible meshes |
| `zbarrier` | 0 | 5 | 5 | ZM barricades / magic box |
| **Total** | **2,972** | **8,542** | **6,820** | |

From `tools/MapPort/work/t6_nuketown/dump/zone_source/mp_nuketown_2020.zone` and `nacht/dump/zone_source/zm_transit.zone`, external asset references (`type,,name`) vs local assets (`type,name`):
- `mp_nuketown_2020.zone`: `2,706` local entries, `265` external references (`,,`).
- Nacht `zm_transit.zone`: `7,845` local entries, `619` external references (`,,`).

### BSP core assets and what OAT 0.34.1 `Unlinker.exe` dumps to disk
All five primary BSP assets share the asset name `maps/mp/<mapname>.d3dbsp` in both `mp_nuketown_2020.ff` and `nacht/zm_transit.ff` (verified in `list.txt` and `.zone` files). Additionally, every tested stock BO2 MP map (`mp_carrier`, `mp_raid`, `mp_hijacked`, `mp_studio`, `mp_la`, `mp_express`, `mp_slums`, `mp_overflow`, `mp_meltdown`, `mp_nightclub`, `mp_socotra`, `mp_downhill`, `mp_hydro`, `mp_mirage`, `mp_skate`, `mp_takeoff` via `Unlinker.exe --list`) contains `clipmap`, `comworld`, `gfxworld`, `gameworldmp`, `mapents`, `skinnedverts`, `keyvaluepairs`, and `lightdef`.

| Asset Type | Role (observed / standard CoD BSP structure) | Written by OAT 0.34.1 `Unlinker.exe`? | Format & Size in Dumps |
|---|---|---|---|
| `mapents` | Plain-text entity lump (spawns, objectives, triggers, `worldspawn`, `node_pathnode`, script structs/origins/models/brushmodels, glass) | **Yes** (`maps/mp/<map>.d3dbsp.ents`) | **Text**: Nuketown `177,970` B (`1,276` entities); Nacht `122,812` B (`1,192` entities) |
| `lightdef` | Light falloff / gobo cookie definitions referenced by primary/spot lights | **Yes** (`lights/<name>`) | **Binary** (`b's' + gobo_image + b'\x00'`): Nuketown `2` files (`lava_lamp_gobo` 24 B `b'snt_2020_lava_lamp_gobo\x00'`, `white_light` 13 B `b'swhitesquare\x00'`); Nacht `8` files (`5`–`24` B) |
| `gfxworld` | Renderable BSP world geometry, surface/material batches, draw lists, lightgrid, lightmap & reflection probe references (inferred from standard CoD `GfxWorld` + `.zone` dependency ordering where `*reflection_probe*` and `*lightmap*` precede `gfxworld`) | **Nothing** written to disk (only `.zone` line `gfxworld,maps/mp/<map>.d3dbsp`) | N/A |
| `clipmap` | World & brushmodel collision planes, brushes, leaf brushes, static model collision, dynents (inferred from standard CoD `clipMap_t`; `mapents` brushmodels reference `*N` submodels) | **Nothing** written to disk (only `.zone` line `clipmap,maps/mp/<map>.d3dbsp`) | N/A |
| `comworld` | World primary lights (`ComPrimaryLight` array) and lightdef links (`.zone` groups `lightdef` entries immediately after `comworld`) | **Nothing** written to disk (only `.zone` line `comworld,maps/mp/<map>.d3dbsp`) | N/A |
| `gameworldmp` | Compiled MP AI/navigation world data (`GameWorldMp`), paired with `node_pathnode` / `node_negotiation_*` in `mapents` (present in all 17 checked stock MP maps and Nacht) | **Nothing** written to disk (only `.zone` line `gameworldmp,maps/mp/<map>.d3dbsp`) | N/A |
| `glasses` | Breakable glass pane definitions (`glasses(n=2)` in Nuketown, matching the `2` `glass` entities in `mp_nuketown_2020.d3dbsp.ents`; `n=43` in `mp_raid`, `n=10` in `mp_hijacked`, `n=40` in `mp_express`, `n=0`/absent in `mp_carrier` and `mp_la`) | **Nothing** written to disk (only `.zone` line `glasses,glasses(n=2)`) | N/A |
| `skinnedverts` | Shared vertex buffer pool (`skinnedverts`) | **Nothing** written to disk (only `.zone` line `skinnedverts,skinnedverts`) | N/A |
| `keyvaluepairs` | Map key-value table (`mp_nuketown_2020` / `zm_transit`) | **Nothing** written to disk (not even emitted in `.zone`) | N/A |
| `xglobals` | Global settings singleton (`xGlobalsSingleton`; present in Nacht, stock `zm_transit.ff`, and `frontend.ff`, absent in MP map FFs) | **Nothing** written to disk (only `.zone` line `xglobals,xGlobalsSingleton`) | N/A |
| `rawfile` (`<map>`) | Empty placeholder rawfile named after the map | **Yes** (`<map>`) | `0` bytes (`mp_nuketown_2020` 0 B, `zm_transit` 0 B) |
| `image` (lightmaps & reflection probes) | Baked lightmaps (`*lightmap*`) and cubemap reflection probes (`*reflection_probe*`) | **Yes** (`images/<name>.dds`) | **DDS**: Nuketown `2` lightmaps (`6,291,584` B + `3,145,856` B) & `25` probes (`416` B + `24 × 131,360` B); Nacht `3` lightmaps (`12,583,040` + `6,291,584` + `25,165,952` B) & `32` probes (`416` B + `31 × 131,360` B) |

Summary of OAT 0.34.1 `Unlinker.exe` output for `mp_nuketown_2020.ff`: of the `25` asset types in `list.txt`, Unlinker dumped `14` types to disk (`image`, `lightdef`, `mapents`, `material`, `physconstraints`, `physpreset`, `rawfile`, `script`, `soundbank`, `stringtable`, `techniqueset`, `weapon`, `xanim`, `xmodel`; counts verified in `task-15.log`), and wrote **nothing** to disk for `clipmap`, `comworld`, `gfxworld`, `gameworldmp`, `glasses`, `skinnedverts`, `keyvaluepairs`, `fx`, `destructibledef`, `footsteptable`, `fximpacttable`.

---

## mapents

Source: `tools/MapPort/work/t6_nuketown/dump/maps/mp/mp_nuketown_2020.d3dbsp.ents` (`1,276` entities total, `177,970` bytes).

### Complete classname inventory (`mp_nuketown_2020`)

| Classname | Count | Role |
|---|---:|---|
| `node_pathnode` | 304 | AI/bot navigation pathnodes |
| `script_struct` | 163 | Lightweight script positions (ambient sound loopers/randoms `amb_wind`: 34, `wind_gust`: 19; KOTH visuals `visuals_1..4`: 42; `koth_zone_center`: 4; `endgame_camera_start`/`end`: 2; `air_support_height`/`qrdrone_height`: 2; un-named: 47; etc.) |
| `script_model` | 147 | Scripted/destructible/objective models (mannequins/cars `destructible`: 62, `hq_hardpoint`: 6, `exploder`: 5, `bombzone`: 2, `bombzone_dem`: 3, `ctf_flag_allies`/`axis`: 2, `sd_bomb`: 1, `sab_bomb`: 1, clocks, etc.) |
| `script_brushmodel` | 100 | Moving/colliding brush entities (objective clips for `twar dom hq sd dem`, `bombzone`, `bombzone_dem`, `hq`, `ctf dm tdm sab sd`, etc.) |
| `script_origin` | 79 | Script reference points (`remoteMissileSpawn`: 5, `heli_*`: 14, `koth_zone_center`: 4, `flag_descriptor`: 3, `minimap_corner`: 2, `artillery_allies`/`axis`: 2, `bomb_loc`: 1, prefab auto origins) |
| `trigger_multiple` | 62 | Reusable triggers (`ambient_package`: 23, `audio_bump_trigger`: 18, `radiotrigger`: 6, `audio_step_trigger`: 5, `koth_zone_trigger`: 4, `ctf_flag_pickup_trig`: 2, `ctf_flag_zone_trig`: 2, `sd_bomb_pickup_trig`: 1, `sab_bomb_pickup_trig`: 1) |
| `info_vehicle_node` | 40 | Helicopter / air-support spline path nodes |
| `mp_tdm_spawn` | 34 | TDM/KOTH/HQ/KC mid-game spawn points |
| `mp_dm_spawn` | 32 | Free-For-All (and fallback Gun Game) spawn points |
| `info_vehicle_node_rotate` | 21 | Chopper gunner spline rotation nodes (`chopper_gunner_start` + `pf1324_auto*`) |
| `node_negotiation_begin` | 19 | Mantle/traversal start nodes (`spawnflags "8388608"`) |
| `node_negotiation_end` | 19 | Mantle/traversal end nodes |
| `mp_dom_spawn` | 13 | Domination fallback/shared spawn points |
| `mp_dom_spawn_flag_a` | 13 | Domination flag A weighted spawns |
| `mp_ctf_spawn_allies` | 11 | CTF/One-Flag allies spawns |
| `mp_ctf_spawn_axis` | 11 | CTF/One-Flag axis spawns |
| `mp_dem_spawn_attacker` | 11 | Demolition attacker spawns |
| `mp_dem_spawn_defender` | 11 | Demolition defender spawns |
| `mp_dom_spawn_flag_c` | 11 | Domination flag C weighted spawns |
| `trigger_use_touch` | 11 | Plant/defuse zones (`bombzone` A/B + targets: 5, `bombzone_dem` A/B/OT + targets: 6) |
| `mp_ctf_spawn_allies_start` | 9 | CTF/One-Flag initial allies spawns |
| `mp_ctf_spawn_axis_start` | 9 | CTF/One-Flag initial axis spawns |
| `mp_dem_spawn_attackerOT_start` | 9 | Demolition overtime attacker start spawns |
| `mp_dem_spawn_attacker_start` | 9 | Demolition attacker start spawns |
| `mp_dem_spawn_defenderOT_start` | 9 | Demolition overtime defender start spawns |
| `mp_dem_spawn_defender_start` | 9 | Demolition defender start spawns |
| `mp_dom_spawn_allies_start` | 9 | Domination initial allies spawns |
| `mp_dom_spawn_axis_start` | 9 | Domination initial axis spawns |
| `mp_sd_spawn_attacker` | 9 | Search & Destroy attacker spawns |
| `mp_sd_spawn_defender` | 9 | Search & Destroy defender spawns |
| `mp_tdm_spawn_allies_start` | 9 | TDM/KOTH/HQ/KC initial allies spawns |
| `mp_tdm_spawn_axis_start` | 9 | TDM/KOTH/HQ/KC initial axis spawns |
| `mp_tdm_spawn_team1_start` | 6 | Multi-team TDM start spawns (team1) |
| `mp_tdm_spawn_team2_start` | 6 | Multi-team TDM start spawns (team2) |
| `mp_tdm_spawn_team3_start` | 6 | Multi-team TDM start spawns (team3) |
| `mp_tdm_spawn_team4_start` | 6 | Multi-team TDM start spawns (team4) |
| `mp_tdm_spawn_team5_start` | 6 | Multi-team TDM start spawns (team5) |
| `mp_tdm_spawn_team6_start` | 6 | Multi-team TDM start spawns (team6) |
| `trigger_radius` | 6 | `flag_primary` (`dom onslaught`, `_a`/`_b`/`_c`): 3; `no_fly_zone`: 3 |
| `occlusion_override` | 4 | Sound occlusion override brush volumes (`*18`–`*21`) |
| `trigger_hurt` | 3 | Out-of-bounds / hazard damage brushes (`*52`, `*55`, `*132`) |
| `glass` | 2 | Breakable glass brushes (`*51`, `*105`, `"type" "glass_dec_clear_mp"`) |
| `actor_enemy_dog_mp` | 1 | Killstreak dog spawner (`"targetname" "dog_spawner"`) |
| `heli_height_lock` | 1 | Helicopter ceiling brush volume (`*183`) |
| `info_player_start` | 1 | Default fallback camera/player start |
| `mp_global_intermission` | 1 | Intermission / spectator camera |
| `worldspawn` | 1 | Map-global render/fog/lighting/skybox keys |

### Spawn points & objectives required by MP gametype scripts
Verified by decompiling `maps/mp/gametypes/{tdm,dm,dom,sd,ctf,koth,hq,dem,conf,gun,oneflag,_globallogic_defaults,_spawning}.gsc` into `tools/MapPort/work/scripts_A/out_gametypes/decompiled/t6/`:
- **Intermission / Spectator (`_globallogic_defaults.gsc` -> `default_onspawnintermission()`)**: requires `mp_global_intermission` (`spawnpoints = getentarray("mp_global_intermission", "classname")`).
- **TDM (`tdm.gsc`) & Kill Confirmed (`conf.gsc`)**: `mp_tdm_spawn` + `mp_tdm_spawn_allies_start` / `mp_tdm_spawn_axis_start` (and `mp_tdm_spawn_team1..6_start` when `level.multiteam` is active, per `_spawning.gsc`). Note `addspawnpoints` / `placespawnpoints` in `_spawnlogic.gsc` call `abortlevel()` if 0 matching spawnpoints exist!
- **FFA (`dm.gsc`) & Gun Game (`gun.gsc`)**: `mp_dm_spawn` (`gun.gsc` also checks `mp_wager_spawn` or falls back to `mp_dm_spawn`).
- **Domination (`dom.gsc`)**: spawns `mp_dom_spawn_allies_start`, `mp_dom_spawn_axis_start`, `mp_dom_spawn`, plus optional flag-near spawns (`mp_dom_spawn_flag_a`, `mp_dom_spawn_flag_c`); objectives: `flag_primary` (`trigger_radius` with `script_label` `_a`/`_b`/`_c`, `script_gameobjectname` `dom onslaught`) and `flag_descriptor` (`script_origin` linking flags).
- **Search & Destroy (`sd.gsc`)**: spawns `mp_sd_spawn_attacker`, `mp_sd_spawn_defender`; objectives: `sd_bomb` (`script_model`), `sd_bomb_pickup_trig` (`trigger_multiple`), `bombzone` (`trigger_use_touch` `_a`/`_b` targeting visual `script_model`s).
- **Demolition (`dem.gsc`)**: spawns `mp_dem_spawn_attacker_start`, `mp_dem_spawn_defender_start`, `mp_dem_spawn_attackerOT_start`, `mp_dem_spawn_defenderOT_start`, `mp_dem_spawn_attacker`, `mp_dem_spawn_defender` (and optional `_a`/`_b` variants); objectives: `bombzone_dem` (`trigger_use_touch` `_a`/`_b`/`_overtime`), `bombzone_clip_a`/`_b`/`_overtime` (`script_brushmodel`), `sd_bomb`.
- **CTF (`ctf.gsc`) & One-Flag (`oneflag.gsc`)**: spawns `mp_ctf_spawn_allies_start`, `mp_ctf_spawn_axis_start`, `mp_ctf_spawn_allies`, `mp_ctf_spawn_axis`; objectives: `ctf_flag_allies`/`ctf_flag_axis` (`script_model`), `ctf_flag_pickup_trig`, `ctf_flag_zone_trig` (`trigger_multiple`).
- **Hardpoint (`koth.gsc`)**: uses TDM spawns (`mp_tdm_spawn`, start spawns); objectives: `koth_zone_center` (`script_origin` targeting `visuals_1..4` `script_struct`s), `koth_zone_trigger` (`trigger_multiple`).
- **Headquarters (`hq.gsc`)**: uses TDM spawns; objectives: `hq_hardpoint` (`script_model` targeting clip `script_brushmodel`) and `radiotrigger` (`trigger_multiple`).
- **Minimap corners (`maps/mp/_compass.gsc` -> `setupminimap()`)**: requires **exactly two** entities with `"targetname" "minimap_corner"` (here `script_origin`s at `2546 2906 -72` and `-2574 -2214 -72`).
- **Bot navigation (`maps/mp/bots/_bot.gsc`)**: queries compiled pathnodes via `getnodesinradius()`, `getnode()`, `getvisiblenode()`, `findpath()`, and mantle traversals (`node_negotiation_begin` with `spawnflags & 8388608` targeting `node_negotiation_end`).

### Real excerpts from `mp_nuketown_2020.d3dbsp.ents`
```text
{
"maxlightgridcolors" "32000"
"lightgridoffset" "12"
"lutmaterial" "mp_nuketown2020_lut"
"lightingquality" "2000"
"fsi" "mp_nuketown_2020"
"fogtime" "1"
"wsi" "mp_nuketown_2020"
"newsun" "1"
"skyboxmodel" "skybox_mp_nuketown2020"
"classname" "worldspawn"
"guid" "91C1B689"
}
{
"origin" "-638 -855 417"
"classname" "mp_global_intermission"
"angles" "16 53 0.999999"
"guid" "D0051434"
}
{
"classname" "script_origin"
"targetname" "minimap_corner"
"origin" "2546 2906 -72"
"guid" "A6AAA589"
}
{
"classname" "mp_tdm_spawn"
"angles" "0 316.9 0"
"origin" "-1615.31 1179.21 -24"
"guid" "4BBABC1B"
}
{
"classname" "trigger_radius"
"radius" "160"
"height" "128"
"targetname" "flag_primary"
"origin" "1516.5 398.8 -64.8"
"script_gameobjectname" "dom onslaught"
"model" "mp_flag_neutral"
"script_index" "3"
"script_label" "_c"
"guid" "142763D2"
}
{
"origin" "1732 420 -40"
"classname" "node_pathnode"
"guid" "FD716E62"
}
```

---

## Scripts

All extracted/decompiled scripts are saved under `tools/MapPort/work/scripts_A/` (decompiled via `_modtools/gsc-tool/gsc-tool.exe -m decomp -g t6 -s pc`).

### Map scripts in `mp_nuketown_2020.ff` vs `patch_mp.ff` / `common_mp.ff`
- **Inside `zone/all/mp_nuketown_2020.ff` (`14` `script` assets in `list.txt`)**:
  - Map server scripts: `maps/mp/mp_nuketown_2020.gsc` (`10,276` B compiled), `maps/mp/mp_nuketown_2020_fx.gsc` (`3,956` B), `maps/mp/mp_nuketown_2020_amb.gsc` (`170` B), `maps/mp/createfx/mp_nuketown_2020_fx.gsc` (`21,417` B), `maps/mp/createart/mp_nuketown_2020_art.gsc` (`226` B), plus helper `maps/mp/_events.gsc` (`1,454` B) and dog AI scripts `aitype/enemy_dog_mp.gsc`, `character/character_mp_german_shepherd.gsc` (and their `clientscripts/` counterparts).
  - Map client scripts: `clientscripts/mp/mp_nuketown_2020.csc` (`3,281` B), `clientscripts/mp/mp_nuketown_2020_fx.csc` (`4,961` B), `clientscripts/mp/mp_nuketown_2020_amb.csc` (`2,990` B), `clientscripts/mp/createfx/mp_nuketown_2020_fx.csc` (`21,429` B).
- **Overridden / shared in `zone/all/patch_mp.ff` (`Unlinker.exe --list` on `patch_mp.ff`)**:
  - `patch_mp.ff` ships updated `maps/mp/mp_nuketown_2020.gsc` (`13,276` B compiled in `<LOCAL_DUMPS>/patch_mp/` -> `17,904` B decompiled in `tools/MapPort/work/scripts_A/out_patch_mp/decompiled/t6/mp_nuketown_2020.gsc`, adding `spawncollision(...)` calls and `nuked_end_game`), `clientscripts/mp/mp_nuketown_2020.csc` (`3,329` B compiled), `maps/mp/_load.gsc`, `clientscripts/mp/_load.csc`, gametype scripts (`maps/mp/gametypes/*.gsc`), and bot scripts (`maps/mp/bots/*.gsc`).
  - Core shared MP scripts (`_compass.gsc`, `_art.gsc`, `_createfx.gsc`, `_utility.gsc`, etc.) live in `common_mp.ff` and/or are patched in `patch_mp.ff`.

### What `maps/mp/mp_nuketown_2020.gsc` and `maps/mp/_load.gsc` expect from a map
From `tools/MapPort/work/scripts_A/out_patch_mp/decompiled/t6/mp_nuketown_2020.gsc`:
1. `main()` sets `level.levelspawndvars = ::levelspawndvars`, runs `maps\mp\mp_nuketown_2020_fx::main()` (which precaches FX via `loadfx()`, loads `fxanim_props`, calls `createfx\mp_nuketown_2020_fx::main()` and `createart\mp_nuketown_2020_art::main()` -> `visionsetnaked("mp_nuketown_2020", 1)`).
2. Calls `maps\mp\_load::main()`.
3. Calls `maps\mp\mp_nuketown_2020_amb::main()` and `maps\mp\_compass::setupminimap("compass_map_mp_nuketown_2020")`, plus `setdvar("compassmaxrange", "2100")`.
4. Initializes map-specific features (`nuked_population_sign_think`, `nuked_mannequin_init`, `nuked_powerlevel_think`, `nuked_bomb_drop_think`, `do_vcs`, `spawncollision`).

From `tools/MapPort/work/scripts_A/out_patch_mp/decompiled/t6/_load.gsc` (`main()` lines 33–213):
- Calls `struct_class_init()` and initializes `level.flag`, `level.timeofday = "day"`, `scr_RequiredMapAspectratio = "1"`.
- In non-Zombies (`!sessionmodeiszombiesgame()`): starts `_spawning::init()`, `_tweakables::init()`, `_destructible::init()`, `_riotshield::register()`, `_vehicles::init()`, `_dogs::init()`, `_ai_tank`, `_rcbomb`, `_helicopter_guard`, `_trophy_system`, `_proximity_grenade`, `_audio::init()`, `_busing::businit()`, `_music::music_init()`, `_fxanim::init()`.
- Calls `visionsetnight("default_night")`, `setup_traversals()` (iterates `getallnodes()` and initializes `node.type == "Begin"` traversal nodes), `maps\mp\_art::main()` (sets default DoF and `level.script = tolower(getdvar(#"mapname"))`), `setupexploders()` (scans `script_brushmodel`, `script_model`, `item_health` with `script_exploder`), `parse_structs()` (checks `level.struct` for `flak_fire_fx`, `fake_fire_fx`, `spotlight_fx`), `_createfx::fx_init()`, `_global_fx::main()`, `_demo::init()`, and wires `script_exploder` triggers on all `trigger_*` classnames.
- Client side (`clientscripts/mp/mp_nuketown_2020.csc` + `_load.csc`): `mp_nuketown_2020.csc` sets `level.worldmapx/y/lat/long`, calls `clientscripts\mp\_load::main()`, `clientscripts\mp\mp_nuketown_2020_fx::main()`, `_audio::audio_init(0)`, `mp_nuketown_2020_amb::main()` (which declares ambient rooms & reverbs matching `ambient_package` triggers in `mapents`!).

---

## Support assets

| Support Asset | Location / Zone | Observed Details |
|---|---|---|
| **Loadscreen** | `zone/all/dlc0_load_mp.ff` (for `mp_nuketown_2020`); `zone/all/patch_mp.ff` (for the 14 base maps); `zone/all/dlc1..4_load_mp.ff` (for DLC1–4 maps) | `dlc0_load_mp.ff` contains `image, loadscreen_mp_nuketown_2020` + `material, loadscreen_mp_nuketown_2020` (`patch_mp.ff` contains `loadscreen_mp_<map>` for `carrier`, `dockside`, `drone`, `express`, `hijacked`, `la`, `meltdown`, `nightclub`, `overflow`, `raid`, `slums`, `socotra`, `turbine`, `village`). |
| **Minimap / compass material** | `zone/all/mp_nuketown_2020.ff` | `image, compass_map_mp_nuketown2020` (`512x512` DXT5, `262,272` B), `material, compass_map_mp_nuketown_2020`, `material, compass_map_mp_nuketown_2020_scrambled`. Loaded by GSC `maps\mp\_compass::setupminimap("compass_map_mp_nuketown_2020")` using the two `minimap_corner` entities. Note: `mapstable.csv` also lists `compass_overlay_map_nuketown2025` in column `h7` (location not found in checked FFs; see Unconfirmed). |
| **Lobby map preview image/material** | `zone/all/patch_ui_mp.ff` (and `ui_mp.ff` for base/BO1 legacy assets) | `patch_ui_mp.ff` contains `image, menu_mp_map_select_nuketown2020_final` and `material, menu_mp_nuketown_2020_map_select_final` (plus `*_final` preview materials for all 14 base and 16 DLC maps). |
| **Map name & description localize strings** | `zone/english/en_patch_mp.ff` | `MPUI_NUKETOWN2025_CAPS` (`"NUKETOWN 2025"`), `MPUI_NUKETOWN2025` (`"Nuketown 2025"`), `MPUI_DESC_MAP_NUKETOWN2025`, `MPUI_NUKETOWN2025_LOC` (`"NEVADA, U.S.A."`), `PRESENCE_MP_NUKETOWN2020` (`Unlinker --list` + dumped `.str`). |
| **`mapsTable` & `gametypesTable`** | `zone/all/patch_mp.ff` | `mp/mapstable.csv` (`maxnum_map,31`; row 17: `mp_nuketown_2020,seals,pmc,MPUI_NUKETOWN2025,menu_mp_nuketown2025_map_select_final,14,MPUI_DESC_MAP_NUKETOWN2025,compass_overlay_map_nuketown2025,SMALL,NO,YES,1,MPUI_SEALS_SHORT,MPUI_PMC_SHORT,faction_seals,faction_pmc,`) and `mp/gametypestable.csv`. |
| **Skybox** | `zone/all/mp_nuketown_2020.ff` | `xmodel, skybox_mp_nuketown2020` + `material, mc/mtl_skybox_mp_nuketown2020` (`mc_skycubemaphdr_1f117w7u`) + `image, skybox_mp_nuketown2020_ft` (`512x512` cubemap DDS, `1,572,992` B), referenced by `worldspawn` `"skyboxmodel" "skybox_mp_nuketown2020"`. |
| **Sun / `lightdef` / vision** | `zone/all/mp_nuketown_2020.ff` (and `common_mp.ff` for shared visions/sun flares) | `lightdef`: `lava_lamp_gobo`, `white_light`; `vision/mp_nuketown_2020.vision` (`1,124` B), `vision/blackout.vision` (`1,064` B); sun lens flare `fx, lens_flares/fx_lf_mp_nuketown_sun1`. No `sun/*.sun` rawfile is in `mp_nuketown_2020.ff` (unlike Nacht which has `rawfile, sun/zm_transit.sun`). |
| **Sounds / ambient** | `zone/all/mp_nuketown_2020.ff` + `zone/english/en_mp_nuketown_2020.ff` | `soundbank, mpl_nuketown_2020.all` (aliases CSV `3,437,583` B, reverbs CSV `949` B) + `mpl_nuketown_2020.english`; ambient rooms declared in `clientscripts/mp/mp_nuketown_2020_amb.csc` matching `ambient_package` triggers in `mapents`. |
| **FX** | `zone/all/mp_nuketown_2020.ff` (shared FX referenced externally via `fx,,...` from `common_mp.ff`) | `155` `fx` entries in `mp_nuketown_2020.ff`, precached in `mp_nuketown_2020_fx.gsc`/`.csc` and placed via `createfx/mp_nuketown_2020_fx.gsc`/`.csc`. |

---

## Nacht comparison

Comparing stock `mp_nuketown_2020.ff` (`38.5 MB`) and stock `zm_transit.ff` (`58.9 MB`) against Shep's community-built `zm_transit.ff` (`187.4 MB`, Nacht der Untoten):

1. **Template-based override vs clean build**:
   - Nacht was built by unlinking/re-linking stock `zm_transit.ff` (`tools/MapPort/work/nacht/dump/zone_source/zm_transit.zone` still keeps `level.ipak_read,zm_transit`, `zombie_bus`, `vision/zm_transit_*.vision`, `sun/zm_transit.sun`, `rawfile, zm_transit` 0 B, `keyvaluepairs, zm_transit`, `xglobals, xGlobalsSingleton`, and all `8` stock `zm_transit` `lightdef`s), while embedding BO1 Nacht textures, models, weapons, sounds, `vision/nacht.vision`, and rebuilt BSP assets directly inside the `187 MB` `.ff` (no custom `.ipak` shipped).
2. **`gameworldmp` & pathnodes**:
   - Both stock `mp_nuketown_2020.ff` and Nacht `zm_transit.ff` contain `gameworldmp, maps/mp/<map>.d3dbsp` AND `node_pathnode` entities inside `mapents` (`304` pathnodes + `19` negotiation pairs in Nuketown; `998` pathnodes + `12` negotiation pairs in Nacht).
   - This shows a custom BSP for BO2 (especially with bots or AI) must provide **both** `node_pathnode` / `node_negotiation_*` entities in `mapents` and a matching compiled `gameworldmp` asset (OAT 0.34.1 does not dump `gameworldmp` internals, so its binary structure could not be inspected directly).
3. **Lightmaps**:
   - Stock `mp_nuketown_2020.ff` uses `*lightmap0_secondary` (`512x3072`, `6.29 MB`) and `*lightmap1_secondary` (`512x1536`, `3.15 MB`).
   - Nacht `zm_transit.ff` carries `*lightmap0_secondary` (`1024x3072`, `12.58 MB`) and `*lightmap1_secondary` (`512x3072`, `6.29 MB`) from TranZit's zone, **plus** a dedicated `*nacht_lightmap` (`1024x6144`, `25.17 MB`, uncompressed RGBA/BGRA DDS with non-zero baked pixels `nz=3985/4096`), explicitly wired in `worldspawn` via `"lightmap" "*nacht_lightmap"`. This matches `tools/MapPort/README.md` noting Nacht uses real rebuilt BO1 lightmaps.
4. **Reflection probes**:
   - Stock `mp_nuketown_2020` has `25` probes (`*reflection_probe0` `4x4` DXT5 `416` B + `*reflection_probe1..24` `128x128` DXT5 cubemaps `131,360` B each).
   - Nacht has `32` probes (`*reflection_probe0` `4x4` `416` B + `*reflection_probe1..31` `128x128` DXT5 `131,360` B each, with non-zero pixel data).
5. **`xglobals`**:
   - Present as `xglobals, xGlobalsSingleton` in Nacht, stock `zm_transit.ff`, and `frontend.ff`, but **absent** in `mp_nuketown_2020.ff` and all checked stock MP map FFs (`mp_carrier`, `mp_raid`, `mp_hijacked`, `mp_studio`, `mp_la`). An MP map override does **not** need `xglobals` in the map `.ff`.
6. **`glasses` & `destructibledef` & `skybox`**:
   - Nacht omits `glasses` (not used in Nacht/TranZit) and uses 6 separate sky faces (`_k_sky_nx/ny/nz/px/py/pz.dds`, `512x512` DXT1) alongside stock `skybox_zm_transit`, whereas `mp_nuketown_2020` uses a single cubemap DDS `skybox_mp_nuketown2020_ft.dds` (`512x512`x6 DXT5) and `glasses(n=2)` matching `2` `glass` entities in `mapents`.
7. **Takeaways for an IW5 -> T6 MP map port**:
   - Because T6 loads map BSPs from `zone/all/<mapname>.ff` (overridable via a mod's identically named `<mapname>.ff`), a custom-built T6 MP map must supply:
     1. All 5 BSP core assets (`gfxworld`, `clipmap`, `comworld`, `gameworldmp`, `mapents`) named `maps/mp/<target_map>.d3dbsp`, plus `skinnedverts`, `lightdef` (at least `white_light`), and `glasses` if breakable glass exists.
     2. Real/valid lightmap DDS + reflection probe DDS cubemaps (or dark/neutral fallbacks, though Nacht proves real lightmaps can be baked and referenced via `worldspawn`).
     3. Complete MP `mapents`: `worldspawn`, `mp_global_intermission`, `info_player_start`, two `minimap_corner` entities, `node_pathnode` + `node_negotiation_*` for bots, and per-gametype spawn & objective entities (`tdm`, `dm`, `dom`, `sd`, `dem`, `ctf`, `koth`, `hq`).
     4. Map GSC/CSC (`<map>.gsc`, `_fx`, `_amb`, `createfx`, `createart`, `.csc` equivalents) calling `maps\mp\_load::main()` and `maps\mp\_compass::setupminimap()`, plus minimap material/image (`compass_map_<map>`), vision file, skybox, and (if replacing an existing stock map) either reusing or overriding `dlc*_load_mp.ff` / `patch_mp` loadscreen & UI preview materials if desired.

---

## Sources

### Commands run
- `<OAT_341>/Unlinker.exe --help`
- `<OAT_341>/Unlinker.exe --no-color --list "zone\all\mp_nuketown_2020.ff"` -> `tools/MapPort/work/t6_nuketown/list.txt`
- `<OAT_341>/Unlinker.exe --no-color --list "tools/MapPort\work\nacht\zm_transit.ff"` -> `tools/MapPort/work/nacht/list.txt`
- `<OAT_341>/Unlinker.exe --no-color -o "tools/MapPort\work\t6_nuketown\dump" --search-path "zone\all;zone\english;sound" "zone\all\mp_nuketown_2020.ff"` (task-15)
- `<OAT_341>/Unlinker.exe --no-color -o "tools/MapPort\work\nacht\dump" --search-path "zone\all;zone\english;sound" "tools/MapPort\work\nacht\zm_transit.ff"` (task-16)
- `<OAT_341>/Unlinker.exe --no-color --list` on `dlc0_load_mp.ff`, `dlc1_load_mp.ff`, `en_mp_nuketown_2020.ff`, `common_mp.ff`, `patch_mp.ff`, `en_patch_mp.ff`, `ui_mp.ff`, `patch_ui_mp.ff`, `en_ui_mp.ff`, `common_patch_mp.ff`, `code_post_gfx_mp.ff`, `frontend.ff`, `zm_transit.ff`, and 16 additional `zone/all/mp_*.ff` files
- `<OAT_341>/Unlinker.exe` selective dumps of `patch_mp.ff` (`stringtable`) -> `tools/MapPort/work/t6_nuketown/patch_tables/` and `en_patch_mp.ff` (`localize`) -> `tools/MapPort/work/t6_nuketown/en_patch_loc/`
- `_modtools/gsc-tool/gsc-tool.exe -m decomp -g t6 -s pc` on Nuketown `.gsc`/`.csc`, `_load.gsc`/`.csc`, `_compass.gsc`, `_art.gsc`, `_spawnlogic.gsc`, `_spawning.gsc`, `_bot.gsc`, `_globallogic_defaults.gsc`, and MP gametype `.gsc` scripts into `tools/MapPort/work/scripts_A/`
- Python inspection scripts over `list.txt`, `.ents`, `.zone`, `.dds` headers, and task logs to build `tools/MapPort/research/A_t6_inventory.json`

### Files read
- `tools/MapPort/README.md`
- `CLAUDE.md`
- `tools/MapPort/work/t6_nuketown/dump/maps/mp/mp_nuketown_2020.d3dbsp.ents`
- `tools/MapPort/work/t6_nuketown/dump/zone_source/mp_nuketown_2020.zone`
- `tools/MapPort/work/t6_nuketown/dump/mp_nuketown_2020`, `vision/mp_nuketown_2020.vision`, `mp/configstrings/configstrings_mp_nuketown_2020.csv`, `soundbank/mpl_nuketown_2020.all.aliases.csv`
- `tools/MapPort/work/t6_nuketown/patch_tables/mp/mapstable.csv`, `mp/gametypestable.csv`
- `tools/MapPort/work/nacht/dump/maps/mp/zm_transit.d3dbsp.ents`, `zone_source/zm_transit.zone`, `sun/zm_transit.sun`, `vision/nacht.vision`
- Decompiled scripts under `tools/MapPort/work/scripts_A/` (`mp_nuketown_2020.gsc`/`.csc`, `_fx`, `_amb`, `createfx`, `createart`, `_events.gsc`, `enemy_dog_mp.gsc`, `_load.gsc`/`.csc`, `_compass.gsc`, `_art.gsc`, `_spawnlogic.gsc`, `_spawning.gsc`, `_bot.gsc`, `_globallogic_defaults.gsc`, and gametype `.gsc` files)

---

## Unconfirmed

1. **Binary internals of non-dumped BSP assets (`clipmap`, `comworld`, `gfxworld`, `gameworldmp`, `glasses`, `skinnedverts`, `xglobals`, `keyvaluepairs`)**: OAT 0.34.1 `Unlinker.exe` writes nothing to disk for these types, so exact field layouts, triangle/brush counts, lightgrid resolution, and whether `gameworldmp` contains compiled pathnode graphs vs other data could not be directly inspected from dumped files.
2. **Source of Nacht's `*lightmap0_secondary`, `*lightmap1_secondary`, and `*reflection_probe0..31` pixel data**: `Unlinker.exe` dumped those DDS files without warnings while `zone/all` was in `--search-path`; we did not re-run `Unlinker.exe` without `zone/all` or compare hashes against stock `zm_transit.ff` dumps to verify whether those images are embedded inline in Nacht's `zm_transit.ff` or inherited/loaded from stock `zm_transit` / `base.ipak`.
3. **Location of `compass_overlay_map_nuketown2025`**: `mp/mapstable.csv` lists `compass_overlay_map_nuketown2025` (col `h7`) and `menu_mp_nuketown2025_map_select_final` (col `e4`), whereas `mp_nuketown_2020.ff` uses `compass_map_mp_nuketown_2020` and `patch_ui_mp.ff` contains `menu_mp_nuketown_2020_map_select_final`. No asset named `compass_overlay_map_nuketown2025` appeared in `--list` of `mp_nuketown_2020.ff`, `common_mp.ff`, `patch_mp.ff`, `ui_mp.ff`, `patch_ui_mp.ff`, `dlc0_load_mp.ff`, `frontend.ff`, or `code_post_gfx_mp.ff`.
4. **UI Lua lookup logic (`ui/t6/mapinfoimage.lua`, `ui/t6/mapvoter.lua`)**: these files in `<LOCAL_DUMPS>/patch_mp/ui/t6/` are compiled Lua bytecode and were not decompiled.
5. **Contents of `zm_ShepsNacht/mod.ff` and `zm_ShepsNacht/zm_transit_patch.ff`**: per Goal 1, only `zm_ShepsNacht/zm_transit.ff` was extracted from `社区模组参考/zm_ShepsNacht_v1.4.zip`, so the exact contents of `mod.ff` and `zm_transit_patch.ff` were not inspected directly.
6. **Runtime / in-game behavior**: no game launch or runtime test was performed (per task constraints).
