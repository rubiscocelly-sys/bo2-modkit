# BO2 Mod Toolchain Development Log (CHANGELOG)

本文件为 BO2（Plutonium T6）离线 Mod 工具链的公开开发变更日志，按时间线保留各阶段的测试轮次、根因定位、修复方案、实测数值及清理记录。持久化规则与操作指南见 `CLAUDE.md` 与 `skills/`。

> 说明：`NOT tested` / `未实测` 表示仅完成静态检查、编译构建或 Blender 预览；`tested PASS` / `finalized` / `实测通过` 表示已通过游戏内实测。

## 2026-12-08 Open-source prep phases 1-3 (inventory, export manifest, path de-localisation) - static checks only, no build tested
- Open-source prep workspace: inventory (~9k rows classified in 7 batches via sub-agent), decisions.json (owner defaults; raw Plutonium RE diff scripts excluded, conclusions rewritten with evidence), export manifest (~680 files / 6 MB, audited: no game files, secrets, or >1 MB binaries).
- paths.py v2: env BO2_* > `tools/config.local.json` (local PC paths; never exported) > default; GAME auto = parent when it has zone\all. New constants added: SEVENZ, CLEAN_PACK, REA_PROJ (etc.).
- Phase 3 (delegated across 4 sub-agent tasks): ~210 files across all tools now take paths from `tools/paths.py` (no hardcoded absolute paths or `join(GAME,'_modtools',..)` ); VS build `.bat` use `vswhere`. CardTest / PrestigeClear also updated.
- Verified: check_tool.py PASS for all 24 tool groups; --help / import smoke for main entry points OK; all 88 smg_drafts modules load; gsc_check OK. NOT verified: an actual build (needs user).
- Repaired 5 pre-existing octal-escape bytes in the source changelog.

## 2026-12-06 mp_shipment reflection probe v5 (stock probe, SH0.xyz scaled x0.2) installed (standalone + merged ff only), NOT tested
- v4 in-game: very dark gold. Cause: the camo VS multiplies the reflection by gridSH / max(reflectionSH, 0.1). Stock maps keep the probe SH and the light grid on the same HDR scale (~3-5; stock cube mean radiance 2.8/3.7/4.9, top face 5.7-10.6); our light grid is 0.1-0.5, so the stock probe SH gave a ratio of ~0.06.
- refSH = scalar * SH0.xyz (scalar = dp4(SH1, N,1) + dp4(SH2, ..) + SH0.w * ..), so scaling only SH0.xyz scales refSH: lightgrid_patch.py REFL_SH_SCALE (default 0.2) -> SH0 = (0.160, 0.198, 0.245, 0.732). Scale 0.2 chosen so the brightness matches the v3 look that was 'normal' (stock cube ~3x brighter than the synthetic one) while keeping the stock cube's contrast and tint.
- Only the map zone changed (cube image unchanged): patched dist_rp4 -> lg\mp_shipment_rp5.ff (MD5 c5350862...), copied to mods\mp_shipment and mods\mp_weaponforge (no WeaponForge rebuild needed); old ffs archived locally .
- Tune: REFL_SH_SCALE (smaller = brighter reflection, larger = darker) -> re-run lightgrid_patch.py on dist_rp4\mp_shipment.ff and copy; no relink.

## 2026-12-06 mp_shipment reflection probe v4 (stock mp_nuketown_2020 probe 17: cube map + SH copied) installed (standalone + merged), NOT tested
- v3 in-game: better but not fully right (still not vivid). User: gold camo looks nearly the same in every stock map -> copy a stock probe instead of hand tuning.
- v4: mp_nuketown_2020 has 25 probes (GfxReflectionProbe array of 25 x 76 bytes at unpacked-zone offset 0x3CA5210; probe 0 = all zero placeholder). Probe 17 (origin 24,-720,19: open street) chosen: image = dump\images\_reflection_probe17.dds (128x128 DXT5 cube with 8 mips -> ImageConverter --t6 gives IWI format 0x0d flags 0x04, same header style as stock probe iwi) used as build\art\cubem1.dds (synthetic v3 kept as build\art\cubem1_synth_v3.dds); SH = its reflectionLightingSH, 12 floats copied byte-exact: 0.7983 0.9888 1.2239 0.7319 | 0.1786 -0.0979 2.8703 3.7972 | -0.036 -0.4023 0.0727 -0.017, stored in tools\refl_probe_stock.json (lightgrid_patch.py fix_reflection_probe uses it unless env REFL_SRC=synthetic).
- Built dist_rp4 -> lg\mp_shipment_rp4.ff (MD5 0b60a6f9...), mod.iwd 37,130,014 B (cubem1.iwi 131,296 B). Installed standalone (previous archived locally) and rebuilt mp_weaponforge (rebuild_cli.py).
- If still off: PROBE_IDX env in the extraction step (try 12 / 16, high probes with more sky) - re-extract SH + DDS and rebuild.

## 2026-12-06 mp_shipment reflection probe v3 (high-contrast warm cube) installed (standalone + merged), NOT tested
- v2 in-game: brightness normal, but gold looked flat khaki (not vivid): the cube was too uniform (1.4 / 1.4 / 0.7) so the reflection had no tonal range.
- v3 cube (mkcube2.py env CUBE_SKY / CUBE_HORIZ / CUBE_GROUND): sky 1.10/0.95/0.75, horizon 2.00/1.70/1.25, ground 0.45/0.38/0.28 (stored alpha 0.4), REFL_SH_K 0.25 unchanged. Built dist_rp3; map zone unchanged (md5 04944a19..., only mod.iwd/cubem1.iwi differ); standalone mp_shipment reinstalled (previous archived locally) and mp_weaponforge rebuilt (merged mod.iwd cubem1.iwi tail pixel 2e 27 1d 66 = new cube, 188 shipment images).
- Unverified: cube up-axis convention in the engine (vertical gradient assumed Y-up); next idea if still flat = bright sun spot on the cube, which needs the axis convention checked first. The cube is shared by every camo that samples the probe (diamond gets a slight warm tint).

## 2026-12-06 mp_shipment reflection probe v2 (warm-white HDR cube, K 0.25) installed (standalone + merged), NOT tested
- v1 in-game: gold camo no longer black (cube map recognised by the engine, mapType 0 in the zone image is fine) but dark / olive ("brown"): the cube was blue-grey (sky 0.55/0.68/0.95) and low (0.5-0.8), gold x blue-grey = olive.
- v2: cube = warm white HDR (build\art\cubem1.dds via mkcube2.py params: stored alpha 0.4, radiance = rgb / alpha: sky 1.45/1.40/1.30, horizon 1.50/1.42/1.28, ground 0.75/0.68/0.55) and REFL_SH_K 0.25 (reflection ~ 1/K). Built dist_rp2 -> lg\mp_shipment_rp2.ff (MD5 04944a19...), installed standalone (previous archived locally) and rebuilt mp_weaponforge (rebuild_cli.py; merged mod.iwd cubem1.iwi tail pixel 4d 45 38 66 = new cube, mp_shipment.ff md5 matches).
- Tune knobs: cube brightness / colour (env CUBE_ALPHA / CUBE_SKY / CUBE_HORIZ / CUBE_GROUND for the generator, then relink) and REFL_SH_K (patch only).

## 2026-12-06 mp_shipment: gold / diamond camo black in the map -> real reflection probe cube map; installed (standalone + merged), NOT tested
- User: with the map (merged mp_weaponforge works, map loads) gold / diamond camo guns have fully black gold parts. static RE (sub-agent): the camo pixel shaders (mc_sw4_3d_weapon_camo / _sparkles) sample reflectionProbeSampler = a TextureCube at t15 (world reflection probe image, bound by sub_74ECF0 / sub_773170 etc.) and multiply the whole reflection term by it. The Linker writes the probe as ",$black" = the built-in 1x1 2D image (engine has no built-in cube default; stock zones have no MAPTYPE_CUBE image) -> sampled as 0 -> black metal. Probe SH (reflectionLightingSH, cb3[8..10]) is only a divisor (max(...,0.1)) so SH = 0 amplifies the reflection ~10x instead of zeroing it.
- Fix (zone length unchanged): tools\lightgrid_patch.py fix_reflection_probe(): the probe image reference ",$black\0" -> ",cubem1\0" (same 8 bytes) + GfxReflectionProbe[0] SH (probe +0x0C, 48 bytes) = SH0 (1,1,1,0), SH1 (0,0,0,K), SH2 0 with K = env REFL_SH_K (default 0.3) so reflectionSH = K*(1,1,1). Probe struct = name offset + 0x5FF in this layout (asserted: 60 zero bytes + offset pointer 0xA...). The image itself: build\art\cubem1.dds (16x16 RGBA8 cube: sky / horizon / ground gradient, made by a throw-away script), ImageConverter --t6 gives an IWI with the cube flag; link_map.py adds it to ART_IMAGES, the mod shell zone (image,cubem1 -> mod.ff) and mod.iwd. Name resolution is by full name among LOADED .ff assets, so it has to live in mod.ff (a bare .iwi in the iwd is not enough).
- Built dist_rp1 -> lg\mp_shipment_rp1.ff (MD5 484c0911...), mod.ff 2,880 B (Unlinker list: image, cubem1), mod.iwd 37,004,926 B (cubem1.iwi present). Installed standalone mp_shipment (old ff / mod.ff / mod.iwd archived locally) and rebuilt + installed mp_weaponforge via rebuild_cli.py (merged mod.ff contains image cubem1, merged mod.iwd contains cubem1.iwi, mp_shipment.ff = the new one).
- Unverified: whether the engine treats the zone image as a cube (OAT writes mapType 0 for every IWI-based image, incl. the working compass; stock probes have mapType 5); fallback = patch the GfxImage mapType byte to 5 in mod.ff (the merged mod.ff is re-linked, so that would need a post-patch). Brightness of the reflection depends on cube radiance and REFL_SH_K.
- Tool pitfalls noted: heredoc python patch scripts silently failed once (the && chain stopped, the link ran with the old script) and produced NUL bytes from "\x00" escapes - patch scripts should be written to a file and their result checked.

## 2026-12-05 mp_shipment x mp_weaponforge compatibility (merged install) installed, NOT tested
- Problem: one mod at a time -> the map mod and mp_weaponforge could not be used together. Fix: WeaponForge merges mp_shipment (profile merge_mods += mp_shipment; forge_core.py _install_map_zones copies <map>.ff next to mod.ff and appends the map's textures to the merged mod.iwd; wf_mapzones.json manifest; uninstall removes them; backup forge_core.py.bak_1205, profile.json.bak_1205). New rebuild_cli.py (headless install; py -3.11 -X utf8, needs PIL).
- Rebuilt + installed mp_weaponforge (log tools/WeaponForge/rebuild_1205.log): mod.ff 75,012,672 B (merged 11 mods incl. mp_shipment: 2 images / 2 materials / 2 rawfiles / 1 techset; Unlinker list shows vision/mp_shipment.vision + compass/loadscreen), mod.iwd 359 MB (+186 map textures, 188 shipment images present, 0 missing), mp_shipment.ff 26,643,392 B copied. Player data (mpStats, mpClassSets) untouched. The old weapon-duplicate warning (mw3_m60 / mg36 / mk46 / pecheneg / sa80 same-name files) is pre-existing.
- The standalone mp_shipment mod stays installed and usable.
- Unverified in game: map selectable and loads under mp_weaponforge, textures / minimap / loadscreen / vision, weapon + character content intact, no pool overflow (weapons 258/256 note in WeaponForge DEV_NOTES applies to the full pack).

## 2026-12-05 MapPort Shipment v0.11 tested PASS - mp_shipment port FINISHED
- User in-game: no problems; the Shipment (MW3) port ends here. Final installed build: lg\mp_shipment_gt2.ff (MD5 fbbbb48c...) + dist_gt2\mod.iwd-equivalent mod files (mod.ff / mod.iwd / mod.json from dist_shadow_wpc3, unchanged since). Rebuild recipe: tools\run_col.py (Blender, col/entities only) -> SHADOW_RECV=1 SHADOW_MODE=wpc LINK_OUT=<dir> py -3.12 -I tools\link_map.py -> py -3.12 -I tools\lightgrid_patch.py <dir>\mp_shipment.ff lg\cells.bin <out.ff> (re-run lightgrid_bake.py via Blender if the collision changes) -> lightgrid_verify.py. Not done: CTF / SD / DEM / HQ objective entities.

## 2026-12-05 MapPort Shipment v0.11 (hardpoint zones trimmed to 3, shp_giveks removed) installed, NOT tested
- User: of the 4 one-way containers only 2 are really open: south pair keep the inner one, north pair keep the outer one, the other two are fully enclosed. Read as: south = the pair that was left of the minimap before the 90 deg CCW rotation (x -708 / -608), north = the pair on the right (x 576 / 680) -> kept (-608, 82) and (680, 95); assumption, flip if wrong.
- tools\gametype_ents.py KOTH_ZONES = crossroad + (-608,82) + (680,95) (3 zones; backup .bak_1205); link_map.py submodel check = 5 (world + heli_height_lock + 3 koth triggers; heli lock is now *4). Link: 937 ents, 0 broken targets, brushes 1511, pathnodes 575.
- scripts\maps\mp\mp_shipment.gsc: removed the shp_giveks dvar init and ks_test_watcher() (backup .bak_1205); the default-off shp_colscan collision scan stays. Map script compiles at link time (link OK).
- Built dist_gt2, patched (grid + shadowGeom + surface flags, 0 mismatches) -> lg\mp_shipment_gt2.ff (MD5 fbbbb48c...), installed with the game closed (mod.iwd unchanged); previous ff archived locally
- Done list of the 2026-12-04/05 MapPort Shipment work: collision / bots / killstreak entities / light grid / sun shadows / lit world / sky / minimap / Domination + Hardpoint. Not done: CTF / SD / DEM / HQ objective entities.

## 2026-12-05 MapPort Shipment v0.10 (Domination flags + Hardpoint zones) installed, NOT tested
- v0.9-shadow11 in-game: door plates now show one big soft shadow, user accepts. Next request: objective points for the other modes.
- User layout: tian-grid of container blocks with a crossroad in the middle; Hardpoint = crossroad + the 4 one-way-open containers (2 per side); Domination = flag next to the green car, crossroad, and the diagonal-opposite spot.
- Layout facts from map_col.glb: crossroad centre ~ (0, 62); green car (545, -481); one-way containers = colbrush_me_cargocontainersingleface_green_0037/39 (left, closed end y=209, open towards -y, x -757..-559) and _0041/42 (right, closed end y=-33, open towards +y, x 527..729), 98 wide, ~255 long, floor z 196, 100 high; ground z 192-194.
- tools\gametype_ents.py (new, called from build_shipment_scene.build): Domination 3x trigger_radius flag_primary (radius 160, height 128, script_label _a/_b/_c, script_index 1..3, script_gameobjectname 'dom onslaught', model mp_flag_neutral) at A (467,-404) next to the green car, B (0,62), C (-467,528) = mirror of A through the centre; 3 flag_descriptor script_origins (flag1 <-> flag2 <-> flag3). Hardpoint 5x trigger_multiple koth_zone_trigger (brush entity, trigger material, model '*') + koth_zone_center script_origin (script_index 1..5): crossroad 220x220x120, containers (-708,82), (-608,82), (576,95), (680,95) boxes 84x230x96. dom/koth spawns come from the existing auto-expanded spawn classes. build_shipment_scene.py backup .bak_1205; tools\run_col.py rebuilds only the collision/entity glb (geo\mp_shipment_v08_col.blend -> geo\map_col.glb, copy saved as mp_shipment_v09_col.blend; old glb geo\map_col.glb.bak_1205).
- link_map.py: verify_clipmap now expects 7 submodels (world + heli_height_lock + 5 koth triggers; heli lock became *6, check relaxed to any non-world submodel). Link: 941 ents (+16), 0 broken targets, brushes 1513, submodels 7, pathnodes 575 unchanged (existing .paths kept).
- Built dist_gt1, patched (grid + shadowGeom + surface flags, verify 0 mismatches) -> lg\mp_shipment_gt1.ff (MD5 99069dd7...), installed with the game closed (mod.iwd unchanged); previous ff archived locally
- Unverified in game: dom flag/descriptor linking, koth zones being non-solid for players (trigger material is solid,detail), zones lying inside the containers, bots using the objectives. Not done: CTF / SD / DEM / HQ objective entities (no positions given).

## 2026-12-05 MapPort Shipment v0.9-shadow11 (door-plate baked colour median filter, all NO_CAST diagnostics reverted) installed, NOT tested
- v0.9-shadow9 in-game: door streaks STILL there even with doors / hinges / locking bars / trims not casting -> not the engine sun shadow. Cause (data): the Cycles-baked vertex colours of the blue door material have luminance 0.33..1.00 over only ~3785 vertices (~120 per door); the baked rod / hinge shadow edges interpolate into wide diagonal streaks across the low-poly plates, and the lit techset (vertex colour squared) makes them visible. User note that the frame ring has no shadow fits (frame casts nothing onto the door in the bake).
- link_map.py: FLATTEN_MATS (default the 3 coloured ext_door + me_cargocontainer_exteriordoor) get a spatial median filter on COLOR_0 (radius FLATTEN_RADIUS = 48 units, same primitive, alpha kept) in glb_fix when SHADOW_RECV; a first try with per-connected-component median was useless (687 tiny pieces) and was replaced. NO_CAST default is now empty (hinge / bar / trim / door materials cast again; frame ring now shades the door for real).
- Built dist_shadow_wpc7, patched -> lg\mp_shipment_wpc8.ff (MD5 23df1842...), installed with the game closed (mod.iwd unchanged); previous ff archived locally (that one = component-median build).
- Unverified: radius 48 (too big may blur real gradients, too small leaves streaks); other low-poly baked-shadow cases (other doors / walls with rods) would need the same filter via FLATTEN_MATS.

## 2026-12-05 MapPort Shipment v0.9-shadow9 (DIAGNOSTIC 2: container doors + trims do not cast) installed, NOT tested
- v0.9-shadow8 in-game: door-face streaks still there. Zone diff shadow7->shadow8 = exactly 5 bytes (the 5 door materials' gameFlags 0x52 -> 0x12, i.e. CASTS_SHADOW 0x40 cleared), so the flag edit works and door plates / hinges / locking bars are NOT the source. Guess: the vertical rods are the container trim materials (trimtall / trimwide / trimcorner / exttrim).
- This build: NO_CAST also covers me_cargocontainer_exttrim*, me_cargocontainer{blue,green,white}_trim* (26 materials in total). Built dist_shadow_wpc5, patched -> lg\mp_shipment_wpc6.ff (MD5 7014e9d2...), installed with the game closed (mod.iwd unchanged); previous ff archived locally
- Reading: streaks gone -> trims were casting; streaks remain -> source is the container walls themselves or a shadow-map precision / bias artefact (next: sm_* dvars set from the map gsc, e.g. sm_polygonOffsetBias / sm_sunSampleSizeNear, and test other faces).

## 2026-12-05 MapPort Shipment v0.9-shadow8 (DIAGNOSTIC: container door materials do not cast) installed, NOT tested
- v0.9-shadow7 in-game: minimap rotation correct (done). Door-face diagonal streak shadows unchanged although hinge / locking-bar materials no longer cast -> they are not the (only) source. User's observation: it looks as if the protruding door frame ring casts nothing and only things mounted on the door cast.
- Hypothesis (unverified): door plate surface self-shadow streaks (acne) or the plate/rods in me_cargocontainer*_ext_door. link_map.py NO_CAST env (comma separated material prefixes) now sets the list; this build: hinge*, lockingbar, me_cargocontainer{blue,green,white}_ext_door, me_cargocontainer_exteriordoor, me_cargocontainer_interiordoor.
- Built dist_shadow_wpc4, patched -> lg\mp_shipment_wpc5.ff (MD5 143bcb55...), installed with the game closed (mod.iwd unchanged); previous ff archived locally
- Reading: streaks gone -> door plate is the culprit (then keep frame/trim casting, find a gentler fix); streaks remain -> source is the frame / other surfaces (possible shadow-map bias issue).

## 2026-12-05 MapPort Shipment v0.9-shadow7 (no hardware shadows + minimap rotated) installed, NOT tested
- v0.9-shadow6 in-game: characters now darken behind cover (fixed). New: container door faces show streaky wrong shadows (hinge / locking-bar geometry standing off the door casts onto it); minimap must be rotated 90 deg counter-clockwise.
- link_map.py: with SHADOW_RECV the materials mtl_cargocontainerdoorhinge* (4) and mtl_cargocontainerlockingbar lose gameFlags CASTS_SHADOW (NO_CAST_PREFIXES) so they never enter the sun shadow map. If other thin parts cast odd shadows, add their material prefixes there.
- tools\minimap_rotate.py (Blender headless): build\art\minimap_raw.png -> compass_map_mp_shipment.dds rotated numpy rot90 k=1 (counter-clockwise on a top-first image; direction derived, not eyeballed; env MINIMAP_ROT90=-1 for clockwise), old dds kept as .bak_1205. Only the image is rotated, the minimap corner entities were not touched.
- Built dist_shadow_wpc3, patched (light grid + shadowGeom + surface flags, verify 0 mismatches / flags OK) -> lg\mp_shipment_wpc4.ff (MD5 3582c63e...), mod.iwd = dist_shadow_wpc3\mod.iwd (MD5 7119fbd0..., rotated compass); installed with the game closed; previous ff+iwd archived locally

## 2026-12-05 MapPort Shipment v0.9-shadow6 (GfxSurface.flags bit0 -> world really casts sun shadows) installed, NOT tested
- v0.9-shadow5 in-game: floor shadows OK, everything else OK, but characters indoors / behind containers still as bright as in the open (the shadowGeom fill did nothing).
- static RE of `<BO2_GAME>/games/t6mp.exe` (sub-agent): sun shadow casters are gathered by 0x76e800 (task r_add_bsp_sun) -> 0x76e5a0 over [litSurfsBegin,litSurfsEnd) and [emissiveOpaqueBegin,End) only, requiring surfaceVisData[1+cascade][i] and surfaceCastsSunShadow[i] (1 byte per surface). surfaceCastsSunShadow/surfaceCastsShadow are runtime-filled by 0x751d80: castsShadow[i] = material.gameFlags & 0x40 (CASTS_SHADOW); castsSunShadow[i] = that AND GfxSurface.flags & 0x01. shadowGeom[] is NOT used for the sun (only spot-light shadows, 0x76e980). Linker writes GfxSurface.flags = 0 for all 233 surfaces (mp_studio: 0x10/0x11 etc, 1777 of 4231 with bit0) -> nothing ever enters the sun shadow map.
- Fix: lightgrid_patch.py fix_surface_flags(): GfxSurface array (0x50 bytes each, flags at +0x37) is located right after dpvs.sortedSurfIndex (identity permutation, no static models); bit 0 set on the lit opaque surfaces litSurfsBegin..litSurfsEnd (0..163) only (sky = emissiveOpaque must stay out). 164 bytes changed, zone size unchanged; array offset 0x501452f matches independent static RE. lightgrid_verify.py checks flags (lit range = 1, rest = 0) and that no other bytes changed. The earlier shadowGeom fill is harmless but unused by the sun.
- Patched dist_shadow_wpc2 -> lg\mp_shipment_wpc3.ff (MD5 181aa15d...), installed with the game closed (mod.iwd unchanged); previous ff archived locally
- Unverified: back-end sun shadow depth rendering of these surfaces; possible self-shadowing artefacts; shadow-map range (beyond it entities use the light grid sun visibility).

## 2026-12-05 MapPort Shipment v0.9-shadow5 (world casts sun shadows + lit ground blend layers) installed, NOT tested
- v0.9-shadow4 in-game: all earlier problems fixed (colours, back faces, far buildings, sky). New: a character indoors / behind a container looks as bright as in the open; entity shadows do not land on the floor.
- Cause 1 (confirmed in the zone): Linker's GfxWorld.shadowGeom[0..1] each declare surfaceCount = staticSurfaceCount (233) but sortedSurfIndex is all zero -> the sun shadow map only draws surface 0, the world casts nothing, so entities in the shadow-map range get sunVis=1 everywhere (the light grid sun visibility is only used beyond the shadow-map range). dpvs.sortedSurfIndex is identity, litSurfs = sorted 0..163, emissive/trans after.
- Cause 2: ground = opaque lit ground + 24 blend layers (gravel/grass decals/asphalt patches, wpc_lit_sm_b0c0) that were converted to UNLIT blend and painted over the lit ground, hiding shadows.
- Fixes: lightgrid_patch.py fix_shadow_geom(): fills the sun entry (light index = sunPrimaryLightIndex) of shadowGeom.sortedSurfIndex with surfaces litSurfsBegin..litSurfsEnd, rest padded with the first id; array lengths unchanged (no size shift); sky / emissive / transparent surfaces deliberately not listed (a sky cube in the shadow map would black out the scene). link_map.py SHADOW_MODE=wpc now keeps the b0c0 blend materials lit (glb nodes stay lit_transparent). lightgrid_verify.py checks the new array (0 other bytes changed).
- Built dist_shadow_wpc2, patched lg\mp_shipment_wpc2.ff (MD5 e7685770...) + dist_shadow_wpc2\mod.iwd (MD5 3d6b2588...), installed with the game closed; previous shadow4 ff+iwd archived locally
- Unverified: that shadowGeom ids are indices in the dpvs sorted-surface space (identity here, so same either way); possible new artefacts (self-shadowing / acne) now that the world casts; ground colour may change slightly with lit blend layers.

## 2026-12-05 MapPort Shipment v0.9-shadow4 (wpc lightmap techset) installed (MD5 cd818333...), NOT tested
- v0.9-shadow3 in-game (lit mc_lit_sm_r0c0 world): textures correct, shadows work, but faces away from the sun pure black and far buildings black again; overall brightness otherwise OK (user: do not change overall brightness); sky glare patch too grey. Cause (inferred, matches v0.3): mc_lit (lprobe) takes ambient / far sun vis from the per-draw model light grid coords (cb3[4]) which world static surfaces do not get -> 0.
- static RE (sub-agent): world technique wpc_lit_sm_r0c0_73z9fq5w reads lightmapSamplerSecondary (t13) bands at lmapCoord (u, v/3 + k/3): band0 ambient = rgb/(a+1e-6), band1 dir colour, band2 dir vector (*2-1) + alpha = far sun vis (used when beyond shadow-map range); mp_studio lightmap = 512x3072 RGBA8 no mips non-sRGB; Linker writes ',$gray' reference and lmapCoord (0,0), so a uniform grey should give ambient ~grey, no dir term, far vis ~1. Material change = techniqueSet + gameFlags '2' only (same 2 textures, 36 stateBitsEntry); no tangent needed; vertex colour: only RGB read, squared with colorMap. A custom lightmap (4x12 RGBA8 spec in the task reply) was NOT needed yet; engine GfxWorldDraw lightmapSecondaryTextures is 0 in our zone (unverified whether the engine needs it).
- link_map.py SHADOW_MODE=wpc: mc_lit_sm_r0c0 world materials -> wpc_lit_sm_r0c0_73z9fq5w (+gameFlags '2'). Built dist_shadow_wpc, light grid patched (0 mismatches), INSTALLED (game closed, MD5 cd818333... / iwd fd02d891...): lg\mp_shipment_wpc.ff + dist_shadow_wpc\mod.iwd (milder sky: SKY_KNEE 0.80 SLOPE 0.55 DIM 0.06 CONE 20 deg, peak 0.91). Previous (shadow3) ff+iwd archived locally
- Risk: vertex colours (baked lighting) are multiplied again by engine light -> may be brighter / shadows darker; fix idea = pull vertex colours toward white for lit nodes. $gray actual value unverified.

## 2026-12-05 MapPort Shipment v0.9-shadow3 (lit world materials + real light grid) installed, NOT tested
- v0.9-shadow2 in-game (screenshot of a closed container): converted bakedlit materials lose almost all colour, only faint texture detail in grey-blue; flat normal map did not help -> mc_sw4_3d_phong_bakedlighting abandoned for the world.
- v0.9-shadow3: link_map.py SHADOW_RECV=1 SHADOW_MODE=lit keeps the original mc_lit_sm_r0c0 world materials (v0.3 showed correct colours; its black shadow sides were the placeholder light grid, now replaced) and the lit_opaque glb nodes; alphatest/blend stay unlit. Output dist_shadow_lit; light grid patched + verified (0 mismatches); installed lg\mp_shipment_lit.ff (MD5 see install log) over the shadow2 ff (archived archived locally); mod.iwd unchanged (sky tonemap already in).
- Expect: lit world = albedo*(vertex colour)^2*(sun*vis + grid ambient): may be darker / more contrast than the baked look; tune LG_AMB_MAX (grid ambient, also affects entities) and re-run lightgrid_patch.py; outside the 2048-unit grid square: full sun + open-sky ambient.

## 2026-12-05 MapPort Shipment v0.9-shadow2 installed, NOT tested
- v0.9-shadow1 in-game: entity shadows appear, but most converted (bakedlit) world materials look grey-blue (grass/ground-cover unlit materials fine; shadows only land on the converted ones). User also wants less sky glare toward the sun.
- Cause of grey-blue NOT confirmed (generated material JSON checked: techset/colorMap/constants correct). Suspect: $identitynormalmap in both normal slots decodes as a tilted normal in this shader -> v0.9-shadow2 keeps the template's stock flat map global_normal_flat_16x16. If still grey-blue, need to know: texture detail kept but hue shifted, or flat colour.
- tools\sky_tonemap.py (Blender headless): soft knee (KNEE 0.60, SLOPE 0.30) + dimming up to 30% within 40 deg of the sun on the 6 sky faces; sky_*.png untouched, old shp_sky_*.dds saved as .bak_1205; peak luminance 1.00 -> 0.72. Sun azimuth check OK. Env SKY_KNEE/SKY_SLOPE/SKY_DIM/SKY_CONE_DEG.
- Rebuilt dist_shadow (SHADOW_RECV=1 BAKED_INTENSITY=0.6), light grid patched + verified (0 mismatches), installed lg\mp_shipment_shadow2.ff (MD5 04e4b234...) and dist_shadow\mod.iwd (MD5 476c7cdd..., new sky). Previous shadow1 ff + iwd archived locally; lg\mp_shipment.ff = v0.9-lg (no shadows) is the safe rollback (its mod.iwd = old sky).

## 2026-12-05 MapPort Shipment v0.9-lg tested PASS (entities lit); v0.9-shadow (world receives cast shadows) installed, NOT tested
- v0.9-lg in-game: entities now have map light/shadow shading. Remaining: entities cast no shadows on world surfaces.
- Cause (static analysis of common_mp / mp_studio techsets + disassembled pixel shaders): our unlit world techset wpc_unlit_replace has no shadowmapSamplerSun, so it cannot receive the sun shadow map. Stock lit techsets get ambient/far-sun-vis from the lightmap (we have none) or the model light grid. Found a stock lit techset that needs neither: common_mp mc_sw4_3d_phong_bakedlighting_q65j9w91 (ambient = vertex colour * BakedLightingIntensity; diffuse = N.L * sunVis(shadow map PCF) * sunDiffuse + ambient; textures ColorMap / Normal_Map / Normal_Detail_Map / SpecularAndGloss; constants BakedLightingIntensity, SpecularAmount, ReflectionAmount, Normal_Detail_Height/Scale). Not verified in game: vertex tangents on Linker world vertices, whether the world draw fills cb3[4].w (far sun vis).
- link_map.py (backup link_map.py.bak_1205): env SHADOW_RECV=1 converts the 141 opaque (mc_lit_sm_r0c0) world materials to that techset (template templates\bakedlit.json = stock mtl_veh_t6_air_fa38_cockpit_baked_low, spec/reflection 0, flat normals, BAKED_INTENSITY default 0.6) and keeps those glb nodes lit_opaque; alphatest/blend stay unlit. LINK_OUT env redirects the output dir (default dist). lightgrid_patch.py / lightgrid_verify.py now locate the placeholder grid by signature instead of fixed offsets.
- Built to work\shipment\dist_shadow (link OK, pathnodes 575, mapents 925), light grid patched (verify: 0 mismatches), lg\mp_shipment_shadow.ff (26,616,064 B, MD5 87711f15...) installed over the v0.9-lg ff (kept as lg\mp_shipment.ff, MD5 a6271fcd...); mod.iwd image CRCs identical, mod.ff/mod.json identical. dist\ (v0.8) and dist_v0.8_backup untouched.
- To test: entity shadows on ground/walls; overall world brightness/contrast (vertex colour now linear ambient, plus an extra sun term): tune with BAKED_INTENSITY and re-link (SHADOW_RECV=1 BAKED_INTENSITY=x LINK_OUT=...dist_shadow py -3.12 -I tools\link_map.py, then lightgrid_patch.py). Rollback: copy lg\mp_shipment.ff over the installed mp_shipment.ff.

## 2026-12-05 MapPort Shipment v0.8 tested PASS; v0.9-lg (light grid patch) installed, NOT tested
- v0.8 in-game: Escort Drone height, Dragonfire placement, Warthog interval, Stealth Chopper all OK (user). New finding: ALL dynamic entities (characters, helis, dogs, sentries) ignore map light/shadow, constant brightness.
- Root cause (dumped from mp_shipment.ff): the BSP Linker writes a placeholder GfxLightGrid - rowDataStart all 0 (row 0 has colCount 0 -> every lookup NULL), 60000 identical entries, 4096 identical colors (0x2d = clamped white, linear ~1.0), sun visibility fixed. Grid bounds also span the whole sky cube (802x802x402).
- Engine format reverse engineered from `<BO2_GAME>/games/t6mp.exe` (sub-agent static RE; sampler chain 0x75bb80 -> 0x75b860 -> 0x75b4b0): rowDataStart unit = 4 bytes (0xffff = empty row); row = colStart,colCount,zStart,zCount (u16) + firstEntry u32 + RLE records [colRunLen,zRunLen,zStartOffset(u8 if zCount<=255)]; coeffCount==0 -> colors[colorsIndex] (56 rgb, linear=(v/255)^2*32); entry.visibility = sun shadow 0..255; out-of-grid -> sun fully visible + colors[0/1]. The open-source branch (row header order, padding) is NOT what the engine reads.
- New tools in tools/MapPort/work/shipment/tools: lightgrid_bake.py (Blender headless, BVH over map_col.glb brushes + terrain minus mantle/perimeter clip: sun vis 5 rays, sky vis 16 cosine rays on a 64x64x20 lattice, world X/Y -1024..1024, Z 0..1216; points inside solids filled from air neighbours), lightgrid_patch.py (re-cuts rowDataStart/rawRowData/entries/colors inside their original byte span: same zone size, no offsets move, only 3 header counts change), lightgrid_verify.py (independent engine-lookup decoder: 0 mismatches on 4000 samples, 0 bytes changed elsewhere). Ambient = 0.08..0.50 by sky visibility (env LG_AMB_MIN / LG_AMB_MAX), cool tint.
- Archived v0.8 mp_shipment.ff archived locally; installed work\shipment\lg\mp_shipment.ff (MD5 a6271fcd..., 26,572,544 B; other mod files and .paths unchanged). dist\ still holds the v0.8 build.
- To test: characters / helis / dogs / sentries should darken under containers and ship, bright in sun; outside the 2048-unit square they fall back to full sun + open-sky ambient. If too dark/bright tune LG_AMB_* and re-run lightgrid_patch.py. Rebuilding with link_map.py resets the grid to the placeholder: run lightgrid_patch.py again (it asserts the placeholder offsets, which may move if the map changes).

## 2026-12-05 MapPort Shipment v0.8 (installed, NOT tested)
- Confirmed no plutonium/t6 game processes running; archived v0.7 (`mod.ff`, `mod.iwd`, `mod.json`, `mp_shipment.ff`) to `archived locally` (mod folder, logs and the 575-node `.paths` kept).
- v0.8 changes (`tools\killstreak_ents.py`): Escort Drone `heli_height_lock` -> high slab `origin=(0,68,920)`, world Z 880..960; Warthog `_warthog_nodes()` -> 23-node +-22,800 loop, ~11.5s between strafes.
- Installed from `work\shipment\dist\` (`mp_shipment.ff` 26,552,384 B, `mod.ff` 2,816 B, `mod.iwd` 36,998,608 B, `mod.json` 140 B; MD5 matched dist). `pathnodes=575` unchanged, no `g_connectpaths 1` needed.
- To verify in game (`shp_giveks`): `helicopter_guard_mp` height; `qrdrone_mp` Dragonfire still placeable (heli_height_lock bottom now Z=880); `straferun_mp` interval; `helicopter_comlink_mp` (untested before).
- Backlog: characters/dynamic models ignore map shadows (lightgrid investigation); gametype objective ents; gate `shp_giveks`.

## 2026-12-04 MapPort Shipment v0.7 (installed, NOT tested)
- Confirmed v0.6 in-game ALL PASS from user feedback (shadows, color tone, collision, bots normal).
- Confirmed no game or bootstrapper processes running; archived v0.6 (`mod.ff`, `mod.iwd`, `mod.json`, `mp_shipment.ff`) and old `mp_shipment.d3dbsp.paths` (283,034 B) to `archived locally` (mod folder and logs preserved).
- Reused v0.6 baked `geo\map_gfx.glb` (no GPU re-bake); rebuilt `geo\map_col.glb` (`src_scene()` `view_layers[0].update()` fix + `build(do_gfx=False)`) and linked v0.7 (`*.bak_1204v6` backups saved):
  - Out-of-bounds perimeter clip (`tools\killstreak_ents.py`): 4 pairs of standalone vertical `terrain` quads (`clip_player_ai`, `playerclip | monsterclip | detail`, no `vehicleclip`) around the fence, tightening pathnodes from 1148 to **575** inside the yard.
  - BO2 scorestreaks/killstreaks: `air_support_height`/`qrdrone_height`/`remote_mortar_height` (`script_struct`), `heli_height_lock` (`model="*1"`, `submodels=2`), `remoteMissileSpawn` (5), full `heli_start`/`heli_dest`/`heli_loop_start`/`heli_gunner_loop_start`/`heli_attack_area`/`heli_leave`/`heli_crash_start` graphs inside ±12817 sky cube, `warthog_start` (`info_vehicle_node` x20 dual-pass closed loop), K9 `dog_spawner` + 8 `spawn` / 8 `exit` nodes + dog assets linked from `mp_studio.ff` (`enemy_dog_mp.gsc/.csc`, `german_shepherd`).
  - Offline verification: `brushes=1508 verts=58,036 (<65,535) tris=42,796 parts=23,123 submodels=2 max_vol=240.56 max_thick=0.04784" pathnodes=575`, `mapents=922` (0 broken targets/duplicate keys); `mp_shipment.gsc` (`shp_giveks` test watcher) passed `tools/gsc_check.py`.
- Installed v0.7 (`mp_shipment.ff` 26,552,320 B, `mod.ff` 2,816 B, `mod.iwd` 36,998,608 B, `mod.json` 140 B) to `%LOCALAPPDATA%\Plutonium\<BO2_GAME>/storage/t6/mods/mp_shipment\`. Ready for in-game testing (`set g_connectpaths 1` before `map mp_shipment`).

## 2026-12-04 MapPort Shipment v0.6 (installed, NOT tested)
- Confirmed no game or bootstrapper (`plutonium-bootstrapper*`, `t6*`) processes running.
- Archived v0.5's 4 files (`mod.ff`, `mod.iwd`, `mod.json`, `mp_shipment.ff`) and old `mp_shipment.d3dbsp.paths` (1145 nodes) to `archived locally` (mod folder and logs preserved).
- Installed v0.6's 4 files (`mp_shipment.ff` 26,308,992 B, 1148 pathnodes) to `%LOCALAPPDATA%\Plutonium\<BO2_GAME>/storage/t6/mods/mp_shipment\`. Ready for in-game testing (`set g_connectpaths 1` before `map mp_shipment`).

## 2026-12-04 MapPort Shipment t5 PASS + v0.6 built to dist/ (NOT installed, NOT tested)
- `mp_shipment_t5` test: ALL PASS (overhead air wall gone, both red tunnel entrances open, closed containers solid, yellow/green cars and dirt mound collision normal).
- Archived `mp_shipment_t1..t5` mod files from `%LOCALAPPDATA%\Plutonium\<BO2_GAME>/storage/t6/mods/` to `archived locally` (folders kept per hard rule).
- Merged collision fixes + 3 visual/lighting fixes into main pipeline (`*.bak_1204v5` backups created) and built v0.6 to `work\shipment\dist\` (NOT installed yet; awaiting user preview sign-off and game close):
  - Collision (`build_shipment_scene.py`, `link_map.py`): open-ended tunnels omit end brushes, car heights clamped (yellow<=252 w/ mantle_on, green<=248), `split_terrain_sharp_edges()` + `verify_clipmap()` (`brushes=1507`, `verts=58004`, `max_vol=240.56`, `max_thick=0.04784 in`, `pathnodes=1148`).
  - Lighting & sky (`light_shipment.py`): welded vertices (`remove_doubles 0.02`) + `EDGE_IN=28` + normal-aware bake smoothing (`dot>0.7`) + grass shadow off; fixed `NO_DENSIFY` regex & zero-light `0.119` chroma bug (1% COLOR_0 now `0.328`); attenuated glaring horizon haze (`aerosol=0.35`, `dust=0.35`, `ground_rgb=(2.4,2.7,3.2)`, smoothstep dim).
  - `mp_shipment.gsc`: default `shp_colscan` set to `0` (`tools/gsc_check.py` OK).
  - Note: pathnodes changed `1145 -> 1148`, so `.paths` must be archived when installing v0.6.

## 2026-12-04 MapPort Shipment t1-t3 test + collision root causes + mp_shipment_t5 (installed, NOT tested)
- Bisection test results:
  - `t1`: air wall unchanged -> ruled out `triEdgeIsWalkable` and brush `fabs(dist)`; skipped `t4`.
  - `t2` (0 brushes): red tunnel passable and yellow car has no collision (and walk-in containers fall out of map), but overhead air wall still present -> confirmed air wall is in terrain.
  - `t3` (2-tri flat floor terrain + all brushes): overhead air wall GONE; red tunnel still blocked and closed containers partially penetrable.
- Proven root causes from binary `clipMap` inspection:
  - Overhead air wall: T6 treats each `CollisionPartition` as the 3D convex hull of its `uinds` vertices. LJW OAT BSP 2.0 pairs edge-sharing triangles without coplanarity checks, turning 90-degree perimeter wall corners (`shp/me_cinderblock_wall2` `part[13290]` 75.6M cu in, `part[13247]` 19.5M cu in) into huge sloped tetrahedra across the yard (644 phantom tetrahedra total).
  - Red tunnel entrances blocked: `contbrush_01` and `contbrush_06` are open at both ends (no `interiordoor`), yet `find_containers()` emitted 17 solid `*_end*` brushes.
  - Cars hard/impossible to mantle: SW yellow car (`yeldest_0186`) OBB topped at `z=277` (height 87 > 80, no `mantle_on`); SE green car (`greendest_0083`) topped at `z=258.3`.
- Built, verified (`tools/gsc_check.py`, `Unlinker --list`, binary `clipMap` check), and installed `mp_shipment_t5` (NOT tested in game; `mods/mp_shipment` and `.paths` untouched) via `tools/build_t5_colfix.py`:
  - Split non-coplanar terrain creases (`dot < 0.999999`) by 0.1 in along group tangent: `vertCount=57996` (< 65535), max 4-vert partition thickness `0.04784 in` (max vol `240.56`, 0 phantom tetrahedra remaining).
  - Removed the 17 red-tunnel end brushes (`numBrushes: 1532 -> 1515`), clamped yellow car `z<=252` and green car `z<=248`, and added a `mantle_on` box for the yellow car.

## 2026-12-04 MapPort Shipment v0.5 test + air-wall bisection builds mp_shipment_t1..t4 (installed, NOT tested)
- v0.5 test:
  - Baked vertex-colour shadows work and overall cool tone looks good, but ground has patchy triangle shading (unwelded MeshAcc + densify T-splits + grass shadow casting; fix after air-wall).
  - Sky overhead good, horizon haze too bright/glaring (fix after air-wall).
  - Air walls unchanged; `cg_drawViewpos` / `viewpos` gave no visible output.
- Binary clipMap inspection of v0.5 `mp_shipment.ff`:
  - Confirmed `triEdgeIsWalkable` (16,040 B) is all `0x01`, and 4,827 / 9,716 brush planes had negative `dist` flipped by `fabs(dist)`.
  - Verified `tools/CharForge/t6ff.py` reproduces Linker `mp_shipment.ff` byte-for-byte (note: OAT `Unlinker.exe` derives zone key from `.ff` filename).
- Built, verified (`tools/gsc_check.py`, `Unlinker --list`, `clipMap` invariants), and installed 4 new bisection mods (all NOT tested in game; `mods/mp_shipment` and `.paths` untouched), each with a GSC HUD origin/eye printer + Use(F) logger:
  - `mp_shipment_t1`: full v0.5 + `triEdgeIsWalkable=0xFF` + signed brush `planeDist` fix (0 flipped planes).
  - `mp_shipment_t4`: full v0.5 + `triEdgeIsWalkable=0xFF` only (4,827 flipped planes).
  - `mp_shipment_t2`: 0 brushes (`numBrushes=0`), all 42,768 terrain tris kept.
  - `mp_shipment_t3`: flat 2-triangle horizontal terrain (`z=192`) + all 1,532 brushes.

## 2026-12-04 MapPort Shipment v0.5 (installed, NOT tested)
- Confirmed no Plutonium/T6 processes running.
- Archived v0.4's 4 files (`mod.ff`, `mod.iwd`, `mod.json`, `mp_shipment.ff`) from `%LOCALAPPDATA%\Plutonium\<BO2_GAME>/storage/t6/mods/mp_shipment\` to `archived locally` (mod folder, `games_mp.log`, `console_mp.log`, and `.paths` kept; pathnode count unchanged at 1145).
- Installed v0.5's 4 files from `work\shipment\dist\` (`mp_shipment.ff` 27,071,168 B). Ready for in-game testing (baked vertex-colour shadows + air-wall coordinate capture).

## 2026-12-04 MapPort Shipment v0.5 (built, NOT installed, NOT tested) + handoff
- v0.4 test:
  - No black any more, good brightness, but no shadows at all.
  - Air walls unchanged. About 310 fps (the earlier 115/120 was a frame cap).
- Root cause of all lighting results since v0.2: glTF export used `export_vertex_color="MATERIAL"`, so COLOR_0 was 1.0 everywhere and the bake never shipped.
  - Fixed: NAME + "Color".
  - Re-exported with `tools/reexport_glb.py`; COLOR_0 median is now 0.37.
- The LJW GfxWorldLinker has no lightmap input (lmapCoord 0, primary lightmap null, secondary $gray); vertex colour is the only channel.
- Air wall still unexplained.
  - Next suspect: LJW `triEdgeIsWalkable` memset(1) on a bit-packed array.
  - Plan: bisection builds.
- Not installed: the game was running at handoff.
- Handoff doc: `tools/MapPort/work/shipment/HANDOFF_SHIPMENT.md`.

## 2026-12-04 MapPort Shipment v0.4 (installed, NOT tested in game)
- v0.3 test:
  - Shadow sides still pure black and distant buildings black; overall brightness OK.
  - Crouch-only invisible ceiling over the NE half (diagonal NW-SE border), an air wall at the tilted red container passage, and the yellow car cannot be mantled.
  - 115 fps vs 240 on stock maps.
  - colscan: player-hull traces hit nothing in the open NE yard. Bots have died of MOD_DROWN since v0.1.
- World lighting is now unlit: lit world techsets need a lightmap, which the BSP Linker never writes.
  - `link_map.to_unlit()` maps lit materials to wpc_unlit_replace / mc_unlit_alphatest (common_mp) / wpc_unlit_blend (mp_raid). The unlit pixel shader reads COLOR0.
  - glb node types lit_* become emissive_*; the Linker gets extra loads mp_raid.ff and common_mp.ff.
- Brush workaround for the LJW `fabs(planeDist)` (all hull faces become sides):
  - mantle helpers are now terrain;
  - rotated brushes are cut into axis-aligned strips (`emit_brush`, 1532 pieces).
  - Inference: point-contents ignores the brush bounds. Not verified on the engine side.
- Densify 32/192 -> 48/288. Tone TOP 1.0 / GAMMA 0.40 / FLOOR 0.34.
- The v0.3 build, its .paths cache and its test log are in `archived locally`.

## 2026-12-04 MapPort Shipment v0.3 (installed, NOT tested in game)
- v0.2 user test:
  - Containers are now enterable; sky and lighting look good; minimap and loadscreen work.
  - Container shadow sides are very dark, and the east buildings turn black with distance.
  - Crouch-only invisible ceiling in the NE of the map (unknown whether v0.1 had it).
  - User prefers the bright, white-ish look of the source-scene AgX render.
- Lighting:
  - Lifted the baked shadows: GAMMA 0.55 -> 0.42, FLOOR 0.12 -> 0.30, BAKE_SUN 8 -> 6.
  - Game sun intensity 2 -> 1. Theory: beyond the sun shadow-map range only the vertex colour is left.
- NE ceiling:
  - map_col.glb shows nothing static. LJW Linker source review found brush plane `fabs(dist)`, hull per primitive, and terrain partitions of at most 2 adjacent tris; no direct cause.
  - Added an in-game `colscan()` in the map gsc (player-hull traces, 48 grid, `SHPCOL` lines in games_mp.log, `shp_colscan 0` disables it) plus `tools/colscan_report.py` (overlay on the minimap).
- The v0.2 build, its .paths cache and its test log are in `archived locally`.

## 2026-12-04 MapPort Shipment v0.2 (installed, NOT tested in game)
- v0.1 user test: textures / collision / mantle / bots / fps OK. The 5 walk-in containers were blocked at the door, and minimap + loadscreen showed a checkerboard.
- Container fix (cause of the door block still unknown):
  - Walk-in containers are detected from `me_cargocontainer_interiorwall` quad pairs: 8 found, 5 in the play area.
  - Their meshes are no longer terrain collision; each gets 5 slab brushes instead.
- Lighting:
  - The BSP Linker has no lightmap, so a Cycles sun+sky diffuse bake goes into vertex colours (`tools/light_shipment.py`, densified to 3.26M loops, bake about 4 min on GPU).
  - Sun is set to 10 am, cool grade via `vision/mp_shipment.vision` (`visionsetnaked` in own `maps/mp/mp_shipment.gsc`).
  - Game sun intensity changed from 3415 to 2.
- Sky: rendered sky + clouds cube on 6 unlit quads (`shp/sky_*`).
- Minimap and loadscreen: rendered in Blender, materials `compass_map_mp_shipment` / `loadscreen_mp_shipment` in mod.ff.
- Old build moved to `archived locally`.
- First load of v0.2 failed with "Path node count mismatch in bsp file". Cause: the cached `raw/maps/mp/mp_shipment.d3dbsp.paths` from v0.1 had 1162 nodes, but v0.2 has 1159. The cache was moved to the same archive folder. Rule: move this cache away on every reinstall. Details are in `tools/MapPort/README.md` item 5.

## 2026-12-04 MapPort research kickoff (MW3 map -> BO2 MP), nothing tested in game
- New `tools/MapPort/` (README = plan + summary; `research/` A-E reports (delegated to a sub-agent, all PASS on `checks/check.py`); `work/` = Unlinker dumps, rebuildable).
- Reference mod zm_ShepsNacht v1.4 overrides the stock map by a same-name `zm_transit.ff` in the mod folder; built with LJW-Dev OAT BSP fork (glTF -> T6 BSP) + ShepFX/BO1-to-BO2-Porter.
- Local GrayWolf 0.13.0 can extract MW3 map geometry/collision/ents offline; OAT 0.34.1 cannot dump IW5 BSP. MW3 Bot Warfare (`storage/iw5/z_svr_bots.iwd`) has waypoints for every MW3 map.
- Open risk: Plutonium changelog says unsigned custom map ff loading arrived in r5124; r4047 untested (milestone 0).
- Local verification config backed up.
- Milestone 0 (same day, user test): r4047 ZM loads zm_ShepsNacht (loadscreen + zm_transit.ff + script OK) then crashes; no crashdump. PoolExpand aborted itself in t6zm (not the cause). First fault t6zm.exe 0x005FFD13, struct pointer field contains ASCII node. Suspect r4047 lacks the r5124 custom-map fix; details in tools/MapPort/README.md.
- **Task F (sub-agent static analysis, not tested in game)**: official Plutonium r5369 vs r4047, see `tools/MapPort/research\F_plutonium_r5369_vs_r4047.md`. Milestone 0 crash 0x5FFD13 = `sub_5ffb30` reading pathnode links; Nacht keeps nodeCount=0 and its nodes are in mapents. r5369 (r5140+) zeroes totalLinkCount when there is no `.paths` file and supports `g_connectpaths` / raw `.paths`. r5369 stores mod saves in `players\mods\<mod>\`; raw LUI loads only when a mod is loaded; client plugins are banned. Next: start a Nacht match on r5369 in LAN mode.
- **Milestone 0 passed (user test, 2026-12-04)**: on official Plutonium r5369 in LAN mode, zm_ShepsNacht plays a full match and zombies path normally (r4047 crashed). MapPort now targets r5369. Task G (static analysis): r5369 does not raise T6 weapon limits (256 indices, [256] clip/ammo tables untouched; the "Too many weapons" fixes are for T5), so PoolExpand weaptables is still needed.
- **Milestone 1a passed (user test, 2026-12-04)**: built the LJW-Dev OAT BSP 2.0 example map `mp_test` (`--load mp_studio.ff`, 233 KB, all 6 BSP assets). Installed it on r5369 as `mods\mp_maptest` (plus a minimal mod.ff). Loaded with `map mp_test` in LAN mode and played normally; only the loadscreen and configStrings csv were missing. Correction to task F: the r5369 client in LAN mode does load `plugins\*.dll`. The old plugin PoolExpand aborted (`xanim capacity is 10400`), so r5369 xanim = 10400.
- **Milestone 1b built, not tested in game (2026-12-04)**: own Blender box room `mp_mapport_box` (1024x1024, 256-high walls, pillar + 2 low walls + 2 metal partitions + 4 crates; mp_studio wpc/ materials). Script `tools/MapPort/work/m1b_box/build_box_scene.py` builds the scene and exports `map_gfx.glb` (lit_opaque meshes + sun) and `map_col.glb` (floor/walls terrain, cover brush, solid contentflags; worldspawn/intermission/player_start, 10 TDM + 12 FFA spawns, 80 node_pathnode). BSP Linker OK (169 KB, same 7 lookup 'errors' as mp_test); Unlinker dump: 80 pathnodes + all spawn classes. Linker writes every `spawnpoint` with angles `270 0 0` (spawn facing not settable that way). Installed on r5369 as new folder `mods\mp_mapport_box` (mp_mapport_box.ff + shell mod.ff + mod.json).
- **Milestone 1b v0.1 user test (2026-12-04)**: map loads, collision OK. Problems: crates / low walls cannot be mantled; bullet impacts show FX but no bullet holes. Bots not tested. Mantle = separate nonsolid brushes with stock clip materials `mantle_on` / `mantle_over` (surfaceflags `noimpact, nomarks, nodraw, nonsolid, nocastshadow, mantleon|mantleover`, contentflags `interactible, detail`), found by decompiling mp_studio with the BSP Unlinker. **v0.2 built, not tested in game**: mantle brushes on crates (on), low walls and metal partitions (over); old ff in `archived locally`. Bullet holes unresolved (suspect the BSP compiler's GfxWorld). Bots: stock `_bot.gsc` reads `bot_friends` / `bot_enemies` / `bot_difficulty` at map start, so set them before `map` (untested). Script backup `tools/MapPort/work/m1b_box/build_box_scene.py.bak_1204`.
- **Milestone 1b v0.2 user test (2026-12-04)**: mantle and vault work (also over the 72-high partitions). Bots join but never move and keep looking straight up. Cause 1: `g_connectpaths` was still 0 when the map loaded (no "Connecting paths...", no `raw/maps/mp/mp_mapport_box.d3dbsp.paths`); r5369 connects paths at map load, so it must be set before `map`. Delete that .paths file after changing pathnodes. Cause 2: the Linker writes builtin `spawnpoint` angles as `270 0 0`. **v0.3 built, not tested in game**: spawns written as explicit spawn-class entities (same 30 classes the Linker expands to, `SPAWN_CLASSES` in `build_box_scene.py`), mapents now `0 <yaw> 0`. v0.2 ff archived under `archived locally`.
- **Milestone 1b v0.3 user test (2026-12-04): pass.** Spawn view level; with `set g_connectpaths 1` before `map` bots path and fight. Milestone 1b done. Bullet holes: mp_test also has none on BSP world geometry (only on the target / bookshelf xmodels) -> compiler-side, deferred.
- **Milestone 2 (Shipment) started**: source = Plutonium IW5 usermap `mp_shipment.ff` (ZoneTool: 21-byte header `IWffu100` v2000 + one zstd frame; decompressed with Node 24 zstd). Rewrapped as unsigned IW5 ff, OAT fails `invalid block 11` -> format study + converter delegated to a sub-agent (`tools/MapPort/work/shipment`, check `check.py S`).
- **Shipment v0.1 built and installed (r5369 `mods/mp_shipment`), not tested in game**: `convert_zone.py` (sub-agent) (ZoneTool: XOR'd techset/fx_map/com_map headers, 18 heap pointers, uncompressed rawfile) and `build_textures.py` (199 T6 materials `shp/*` from 5 mp_studio templates, 180 images IW5->T6 `shp_*`) both passed their checks. `build_shipment_scene.py` (world + 1370 static models -> 203 gfx nodes; terrain 47k tris + 561 OBB brushes + 193 mantle_on; spawns mapped to T6 classes; 1162 pathnodes flood-filled from spawns) and `link_map.py` (Linker needs float COLOR_0 -> glb rewrite; mod.iwd = zip of iwi). Details in `tools/MapPort/README.md`.

## 2026-12-03 Face retrofit to all PMX chars (+ face_donor, preview fix)
- All 63 listed characters (plus the 5 baseline pack-B characters, done earlier) now have `face_rig` + `face_anims`. 7 had no `EyeJoint_*` (only Eyeball_01 / PupilJoint): `face_pivot_bones` falls back to them, FACE_RIG_MAP also matches `Eyeball_##`, `PupilJoint_##`, `JawJoint_##_M`, `Tongue_##_M`.
- New config key `face_donor` (charforge `apply_face_donor`): community PMX rebuilds (6 alternate/rebuilt skins across chars A/B/C) have no face bones; the game extraction of the same skin donates them (eye pairs aligned, nearest-vertex face weights on the face materials). BONES_MAX / BONES_SAFE 130 -> 131 (2 rebuilt characters reach 131).
- `research/charpanel/prep.py`: no convert_log.txt -> material/texture map read from the PMX (`parse_pmx`).
- Regression: `charforge build` wipes `work/<name>/`, so batch rebuilds deleted preview_blender.png and WeaponForge fell back to the PIL render. build now calls `blender_preview_for()`; the 69 packages that had lost it were re-rendered with blender_preview.py. Skill step 6b updated.
- Backups: `charforge.py.bak_1203`, `prep.py.bak_1203`, `characters/*.json.bak_1203`.

## 2026-12-03 Face test 5: stock death anims with face tracks (user test PASSED)
- User test 4 result: early-ragdoll fix and narrow-eye `lid_gain` OK; back knife / back shot deaths still half-closed eyes.
- Cause: 23 stock pb_*death* xanims (melee_back, headshot, shotgun, crouch melee, stand_death_legs, neckdeath_thrash,
  shieldbash_front) animate the face bones (near-neutral) and blend with the face-tree pf_death.
- Fix: `facetune.py` writes copies without face-bone tracks to `research/face/tuned_death/` (`strip_face`, read-back
  checked); charforge packs them with the pf_* anims (physics-baked copies are stripped in place); charpack dedupes
  zone lines. Rebuilt + reinstalled swimsuit-themed pack B and single-char face test mod.
- User test 5: every death anim now closes the eyes as set. Face expression R&D done for these mods; `.bak_1203*` moved to `archived locally`.

## 2026-12-03 Face test 4: death face at ragdoll + narrow-eye lid_gain (installed, NOT tested in game)
- Test 4 result: corpse faces no longer change (re-apply loop works). But death eyes were less closed on back-fall / face-plant deaths than on the knife neck-grab, and the narrow-eye character's death eyes closed fully.
- Cause 1: the corpse face seems to freeze when ragdoll starts (start_ragdoll notetrack: faceplant f12, flyback f14, armslegsforward f7, neckdeath_thrash f34; air deaths ragdoll at once), and pf_death eased in over 12 frames + 0.1 s blend. Fix: facetune --death-ramp default 0 (target pose from frame 0), corpse setanimknob blend 0.
- Cause 2: char D's open eye is narrow (~10 deg closes it vs ~25 for the others). New `face_rig` key `lid_gain` (`tools/CharForge/charforge.py`): keeps that share of the eyelid weight on the lid bones, rest to `head`; char D `lid_gain` 0.4 (Blender: death half-closed with iris visible, 25 deg blink still closes).
- Also found: 22 stock death anims carry their own (near-neutral) face tracks; not changed.
- Rebuilt the 5 pack-B characters + single-char face test package, reinstalled swimsuit-themed pack B + single-char face test mod, Unlinker readback matches. Old builds archived locally.

## 2026-12-03 Face test 3: corpse face re-apply loop (installed, NOT tested in game)
- Test 3 result: swimsuit-themed pack B faces / blinks / pain OK, death lids 14 deg acceptable (a bit less closed than Blender). Some corpses kept animating, mostly after knife kills, across any character.
- Stock script has no melee-specific corpse path (cloneplayer + delaystartragdoll); likely the engine resets the corpse anim state after CodeCallback_CreatingCorpse (ragdoll start etc.), wiping the one-shot setanimknob.
- _callbacks.csc: new local charface_corpse() re-applies pf_death via setanimknob every 0.25 s for 6 s (setanimknob does not restart; setanimknobrestart is separate). Rebuilt 5 pack-B chars + single-char face test package, reinstalled swimsuit-themed pack B + single-char face test mod, Unlinker readback matches. Old builds archived locally.

## 2026-12-03 Face test 2 + face anims for 5-char swimsuit-themed pack B (installed, NOT tested in game)
- User test 2: corpse no longer blinks, dazed death face holds, pain face OK; wants eyes a bit more closed -> facetune --death-lid default 11 -> 14 deg.
- Swimsuit-themed pack B (5 characters A–E) rebuilt with `face_rig` + `face_anims`; `charpack` `install-merged` now carries `pf_*` + csc (`face_assets`/`copy_raw`/`zone_lines`; WeaponForge uses the same functions, so a WeaponForge rebuild with these characters would also carry face anims - not tested). `charface.gsc` default gate uses the `fs_game` filter.
- Source face rigs use three naming schemes: scheme B bones prefixed "Bone_", lips 4/8, no LipJoint; scheme C newer names (`Eye_uppereyelid01_L`, `Mouth_upperLip_01_L`, `Mouth_Lowerlip01_L`, `JawJoint_01`, `Tongue_01`, `Toothlower_01`, `EyeBrow_01_L`). `FACE_RIG_MAP` + `face_pivot_bones` handle all three. First scheme-C build silently matched eyeballs only - check the "face bone" log lines for every new character.
- Blender sheet (`tools/CharForge/research/face/`, idle / blink / death x5). Death mouth shows a little teeth on all, most on char E. Old builds archived locally (swimsuit-themed pack B, single-char face test mod `2_lid11`). Single-char face test mod reinstalled with lid 14. Tool/config backups saved.

## 2026-12-03 Face test 1 + dazed death face + corpse fix (reinstalled, fix NOT tested)
- User test (dummy bots): idle and death face anims play, look normal -> csc override via mod.ff works on r4047. Bug: corpse keeps blinking (corpse copies the looping idle head anim; stock MP never calls do_corpse_face_hack).
- Sub-agent: override `clientscripts/mp/_callbacks.csc` (corpse gets pf_death when the face system is on) + csc_override\build_csc.py one-command build. CharForge face_anims now packs every staged csc.
- facetune.py death_face: lids 11 deg, jaw 3 deg with lower lips carried round the jaw pivot, corners 0.5, brows 0.3, ease 12 frames then hold (stock death mouth looked like a smirk; jaw 6 deg showed teeth). Blender death-face contact sheet generated. Single-char face test mod rebuilt + reinstalled, old build archived locally.

## 2026-12-03 Face driver B: mod.ff override of clientscripts/mp/_load.csc (installed, NOT tested in game)
- Research + tools (`tools/CharForge/research/face/csc_override/`: NOTES.md, fix_name.py, charface.gsc). Patched _load.csc runs init_clientfaceanim() + sets level._faceanimcbfunc in MP; compiled with gsc-tool, embedded name fixed to clientscripts/mp/_load.csc by fix_name.py; OAT `script,` asset. Server bridge scripts/mp/charface.gsc (new, gated on fs_game containing "_face").
- CharForge face_anims key (packs tuned pf_* + the csc). Installed single-char face test mod under `<BO2_GAME>/storage/t6/mods/` (new folder). charforge.gsc regenerated by install. Backup charforge.py.bak_1203b.

## 2026-12-03 Anime blinks (Blender only, not tested in game)
- CharForge face_rig gains lid_depth (default 1.4 in): eyelid pivots moved behind the eyeball so a ~25 deg lid rotation closes a flat anime eye (pivot at the eye centre only reached mid-iris at 65 deg). Test character A rebuilt.
- facetune.py blink remap (default on, --no-blink off): blink factor from the mean of both stock upper-lid angles, smoothstep 14..21 deg -> both upper lids 25 deg, lower lids 7.5 deg; stock half-lowered rest and one-sided squint become open eyes. casual idle 3 blinks, alert idle 10, melee 1. Blender blink-remap contact sheet generated. Approved by the user in Blender. Not built into any mod.

## 2026-12-03 Face anims toned down for anime faces (Blender only)
- User: stock mouth motion too big (bared teeth). New tools/CharForge/facetune.py scales pf_* per bone group; mouth x0.4, jaw x0.5 -> research\face\tuned_pf\ (read-back ok). Panel shows "Face (stock)" and "Face (toned down)"; compare sheet generated. User: smaller still -> mouth x0.25, jaw x0.35, approved by the user in Blender (sheet has 3 rows: stock / 0.4+0.5 / 0.25+0.35). Not built into any mod.

## 2026-12-03 Face rig step 1: CharForge face_rig + Blender demo (not built into any mod, not tested in game)
- charforge.py "face_rig": Snowbreak face bones -> 15 stock face bones placed at the character's pivots (stock local rotations kept). Test package (character A), 96 / 109 bones. Backups charforge.py.bak_1203, research\charpanel\prep.py.bak_1203 (prep: Face overlay group).
- Blender: mouth expressions (jaw open, firing grimace, melee, pain, death) and eye rotation work; stock blink only half-closes the big anime eyes, stock lip offsets too large for the small mouth, brows barely move -> face anims need per-character amplitudes. Contact sheet generated in `tools/CharForge/research/face/`.

## 2026-12-03 Face expression research (5-char swimsuit-themed pack as example) - research only, nothing built
- Goal: facial motion (mouth / blink / eyes) for CharForge characters. Static asset/script/anim audit + `t6mp.exe` strings + full GSC grep (delegated to a sub-agent).
- Stock: MP bodies carry 21 face bones; exposed-face models skin them, masked ones don't. 6 face xanims pf_* on a separate `head : client separate` anim tree (multiplayer.atr). Translations are offsets on bind, rotations absolute.
- Driver = _serverfaceanim_mp.gsc + _clientfaceanim_mp.csc state machine, but both inits run only in the zombies branch of _load -> in MP matches pf_* never play (inferred from scripts). 15 body anims carry broken eyeball tracks (up to 157 deg). No lipsync / viseme / auto-blink in the exe. Plutonium r4047 loads no custom CSC.
- Sample PMX: 0 morphs, but a 44-bone face rig (eyes, jaw, lips, brows, 16 lid bones) -> maps onto the 21 BO2 bones.
- Plan (not started): CharForge face_rig option, Blender demo of `pf_*` on character A, then bake face tracks into body anims (physbake route) and/or test re-enabling the stock face system via a mod.ff _load.csc override.
- Write-up: skills/bo2-player-model\cases\face_research.md; evidence: tools/CharForge\research\face\.

## 2026-12-02 MP main menu background (mp_mainmenubg) - final
- Goal: replace the MP main menu background (3 soldiers) with 3 custom characters (char A / char B / char C); user draws custom artwork.
- Sub-agent RE: asset = image+material `menu_mp_soldiers` (ui_mp.ff, 1024 DXT1, drawn 1280x720 from mainmenu.lua:42) -> `tools/MainMenuBG\RESEARCH.md`, `orig\`. Snowbreak AVG dialogue portraits are Spine 3.8.86 (no static PNGs; `PlotRoleImg` ImgPath empty) + 394 dialogue backgrounds `UI/Picture/Dialogue/Dialogue_BG*` -> `local story dialogue assets`. `spine_compose.py` (sub-agent) (setup pose + anim t=0); round 1 ignored clipping/path constraints -> torn hair; round 2 fixed (clipping mask, path constraint, updateCache order, rotate UVs, per-mesh layer) -> clean composites in `_composed\`. User then spotted character A's left arm broken: `_apply_ik_2` returned early on mix 0 without `child.updateWorldTransform()` (spine-ts 3.8 apply2 does it) -> fixed, all 16 re-rendered with Python311 + numpy, pack 04-06 refreshed.
- User art v1 (1376x768) -> standalone `mp_mainmenubg`, user tested in game: OK. v2 = 1920x1080 version of the same picture, built + installed (v1 archived). Merge into mp_weaponforge passed to the packing stage (`tools/MainMenuBG/MERGE_PROMPT.txt`).
- Blender three-views of the 3 character PMXs, local reference pack (render variants + background candidates), `tools/MainMenuBG\build.py` (16:9 -> squashed square, RGBA8 or DXT1, Linker, readback; dry run with a placeholder passed).

## 2026-12-02 MW3 port silenced fire sounds: P90 (finalized in game); pistol change reverted
- User: ACR/M4A1/AK47/CM901/FAD/P90 silenced sound differs from their class; semi-auto pistols' silenced sound too heavy.
- Cause, rifles: MW3 itself has two families - m4silenced (acr, m4, ak47, cm901, fad; weap_m4_silencer_*_2b, pitch 0.95-1.05) and magpulsilenced (g36c, m16, mk14, scar, type95; weap_magpulsilenced_*_3d3, 0.73-0.83). Faithful port; MW3 _plr aliases are unresolved zone ptrs, files taken from the _aki aliases. User chose to keep rifles as MW3.
- Cause, P90: draft used weap_p90_silencer_*_1 at 0.93-1.03; MW3 P90 soundOverrides = weap_mp5sd like the other SMGs -> now weap_mp5_silencer_*_2d at 0.8-0.9 (smg_drafts\p90_sounds.py, .bak_1202).
- Pistols: Five-Seven / P99 / USP .45 silenced fire usp45sd 0.75-0.85 -> machine-pistol weap_mp5_silencer_*_2d at 0.95-1.05 (user choice; Deagle / .44 / MP412 unchanged). Dual wield uses the same silencer au/alias. Built wavs + pitch columns identical to G18 / MP5.
- Rebuilt with OAT 0.34.1: 4 guns, mp_mw3_smgs, mp_mw3_pistols, lite, weaponforge; old builds -> archived locally
- User tested: P90 fixed (finalized). User then reverted the pistol change: Five-Seven / P99 / USP back to usp45sd 0.75-0.85 (*_sounds.py restored from .bak_1202). Rebuilt 3 pistols + mp_mw3_pistols + lite + mp_weaponforge (old builds *_pre_1202bg); the same weaponforge build merges mp_mainmenubg (profile merge_mods, profile.json.bak_1202). Silencer work finalized.

## 2026-12-02 MW3 port silencer placement / sniper silenced sound (finalized in game)
- User report after the OAT 0.34.1 fix: many silencers too low / not past the muzzle / covering the front sight (rifles + snipers worst), sniper silenced sound and can model wrong, Barrett brake visible with a silencer.
- Root cause: au_*_silencer kept the stock BO2 slide-over can + stock offset + (mw3_flash - stock_flash); the stock offset carries ~7.2/5.0/3.8 in of insertion depth (AR/LMG/SMG) -> can swallowed sights; draft mw3_flash values inconsistent (MSR can floated 5.7 in ahead); snipers used BO2 cans; Barrett/AS50 brake = MW3 bone tag_tip, never hidden; 6 sniper *_sounds.py used a foley placeholder at pitch 0.6.
- New rule (tools/MW3Port/attachments.py MW3_SIL_KIND / mw3_silencer / box_offset, build_mod.py sil block + mc/mtl_t6_attach_suppressor_mw3): MW3 viewmodel/weapon_silencer_01 (AR/LMG/SMG), 02 (revolvers), 03 (snipers/shotguns) on tag_silencer, offset 0, hideTags only tag_tip; no tag_silencer -> can at tag_flash (44magnum). Sniper sounds -> weap_snipersilenced_slst/slmn, pitch 0.95-1.05. 49-gun table + previews: tools/MW3Port/research/silencer_1202/.
- User review: keep the stock BO2 pistol box for non-revolver pistols + machine pistols (Deagle, Five-Seven, P99, USP, FMG9, G18, MP9, Skorpion): box on tag_silencer, rear 0.44 in behind the muzzle, bore high in the box (top +0.65), lowered if the top would be > front sight + 0.05 (none needed; P99 closest, +0.027). MP412: can on the folding j_reload (silencer_bone), checked at reload frame 91 (57.6 deg fold).
- User review 2: Five-Seven box shifted left -> MW3 tag_silencer off-axis (fiveseven y +0.085, deserteagle -0.123); box now centred on j_gun y=0 (box_offset y = -tag y, world y unscaled). All other guns' mounts within 0.02 of the centreline.
- Rebuilt with OAT 0.34.1: 43 guns build_mod --install (-> tools/WeaponForge/weapon_mods; mp_mp7_mw3 also copied back to storage), 7 collections (launchers untouched), mp_mw3_weapons_lite, mp_weaponforge. Old builds -> archived locally Backups: attachments.py.bak_1202, build_mod.py.bak_1202b, 6 sniper *_sounds.py.bak_1202, mp412_build.py.bak_1202. Not checked separately: dual-wield left-hand cans, third-person placement.
- User tested in game 2026-12-02: silencer models / positions all correct -> finalized. Model backups -> archived locally; sniper silenced sound also confirmed by the user -> all finalized, sound backups archived too.

## 2026-12-02 Silencer sound / flash on mod weapons: root cause found (static, not tested in game)
- Re-audit of earlier silencer static research: its static work used the exe text-parser offsets (WeaponFullDef, fireSound@0x37C = 0x2CC + 0xB0) as runtime layout, so all "no reader" results were void; 0x0324CD88 IS the WeaponVariantDef* table (0x2CC each); find.log 8-hit cap truncated exact matches.
- Phase 1 (delegated sub-agent group, 5/5 pass): OAT v0.34.0 T6 layouts (A), zone-stream parser zoneparse.py + binary diff stock vs mp_mw3_smgs (B), OAT round-trip of stock mp7_mp (C), old-log re-read (D), web (E).
- Finding: our au_*_silencer binaries are fine (soundOverrides=3, effectOverrides=3, same as stock). The only real difference is au_*_none (attachmentUniques[0]): stock 3/3, OAT 0.34.0 writes 0/0 (also after a plain round trip of stock mp7_mp). Verified by re-reading the binary dumps.
- Upstream confirms: OAT PR #1090 (merged 2026-11-12, released in v0.34.1 on 2026-11-18) "save combined sound and effect overrides in none attachment unique" - T6 checks the first au of a weapon for sound/fx overrides and ignores all slot overrides unless its flags are set; fix ORs every au's soundOverrides/effectOverrides into au_*_none. Explains ACR/MP7 silencer and the grip test (C1).
- Local OAT is v0.34.0. User chose OAT v0.34.1: downloaded oat-windows.zip (GitHub release, sha256 5475af58...) -> tools/OpenAssetTools_0.34.1\ (old OpenAssetTools\ untouched). tools/MW3Port/build_mod.py now uses paths.OAT (BO2_OAT env), backup build_mod.py.bak_1202.
- Test build: BO2_OAT=<BO2_OAT_341> build_mod.py --gun mp7 (readback OK). au_mp7mw3_none now 3/3, silencer 3/3. Zone byte diff vs the 11-28 single build: only those 2 bytes + one 48-index triangle block in reversed triangle order (same triangles, same winding). Installed as NEW folder <BO2_GAME>/storage/t6/mods/mp_mp7_mw3 (did not exist; fresh save). Not tested in game yet.
- Note: WeaponForge merges re-link with forge_core cfg oat_dir (default OpenAssetTools\ = 0.34.0) -> merged packs would lose the flags again unless they also use 0.34.1.
- User tested mp_mp7_mw3: silencer sound + muzzle flash fully correct -> fix confirmed in game.
- give_weapon.gsc: gives "<gun>+silencer" by default when getweaponsupportedattachments lists it; "12n" = plain, dvar give_weapon_sil 0 = plain default (backup give_weapon.gsc.bak_1202). gsc_check OK.
- Toolchain default switched: build_mod.py OAT = BO2_OAT or OpenAssetTools_0.34.1; new tools/WeaponForge/config.json oat_dir = OpenAssetTools_0.34.1. CharForge / camo builds still use OpenAssetTools\ (0.34.0).
- Rebuilt with 0.34.1 (log tools/WeaponForge/rebuild_1202.log, all rc=0): 8 mp_mw3_* collections, mp_mw3_weapons_lite (all lite checks PASS, weapons 245/256), mp_weaponforge (headless). Single gun mods in weapon_mods\ were not rebuilt (packs relink from text, so flags are recomputed). Old builds -> archived locally
- Check (unpack + read every au_*_none vs OR of sibling au flags): all packs 0 bad (rifles 10, smgs 6, lmgs 5, snipers 6, shotguns 6, mpistols 4, pistols 6, lite 43, weaponforge 83 none slots); the old smgs pack showed 6/6 bad as control. Only MP7 tested in game so far.

## 2026-11-30 AA-12 / USAS 12 empty-mag sprint (stock jammed into the camera)
- Cause: both use the saiga12 weapon template, whose sprintIn/Loop/OutEmptyAnim kept viewmodel_saiga12_sprint_*_empty (stock BO2 hip, no MW3 tag_torso conversion); the drafts never mapped them. Only saiga12 / usrpg stock guns carry empty sprint anims; xm25 / javelin / stinger already mapped.
- Fix (delegated to a sub-agent, verified): smg_drafts\aa12_build.py and usas12_build.py map the three fields to sprint_in / sprint_loop / sprint_out. Readback of both weapons shows the mw3 sprint anims; no saiga12_sprint in the zones.
- Rebuilt: build_mod --install aa12 / usas12 (-> tools/WeaponForge/weapon_mods; old single builds overwritten, reproducible), mp_mw3_shotguns, mp_mw3_weapons_lite, mp_weaponforge (headless). Old pack builds -> archived locally Log tools/WeaponForge/rebuild_1130.log. User tested 2026-11-30: empty-mag sprint OK on both, finalized.

## 2026-11-30 Gown-themed 5-character pack (FBI by class)
- Character E (MG, bare-leg variant): tights material `body03` kept as geometry, retextured with another skin variant's `body00` skin (Cycles selected-to-active bake onto `body03` UV, gain R .911 / G .896 / B .863 to match chest skin, dark slits under the strap refilled). Output in `tools/CharForge/sources/<barelegs_dir>/`. User approved the look in Blender.
- Character A (AR) re-exported with `--uv1 "body01_inst$"`; skirt chain `Bone_BJ_*` pinned to `pelvis` (was flung 2-4 m up via `back_low`).
- Configs for the 5 gown characters built, CharPose 8-pose check OK, `install-merged` -> `<BO2_GAME>/storage/t6/mods/<gown_pack>`, `gsc_check` OK. Known: char C crystal tail and char A back panels rise when prone (rigid on `pelvis`). Not tested in game.
- Audit and configs completed locally.
- User test round 1: char A pleated skirt shrunk together; char C palms blown up (4-bone finger skeleton); asked to check toes.
  Causes: char A pleated skirt `Bone_QB_*` -> `back_mid` (+ char B `Spine1_`/`Spine2_` panels -> `back_mid`/`j_spine4`), char C rig has 4-bone fingers (metacarpal `FingerN` read as 指１, palm stretched ~2.5x), `convert_log.txt` written with BOM so CharPose lost char A `body01` texture.
  Fixes: `bone_rules` `pelvis` for `Bone_QB_`/`Spine1_`/`Spine2_`; `gltf2pmx.py` `bip_for()` shifts 4-bone fingers, char C re-exported with finger fix; `foot_lift` char A 1.45 / char B 0.5 / char C 1.4 / char D -0.5 / char E 1.45 (soles now -0.10..-0.14 vs stock -0.12). 4-bone finger scan of 303 PMX: only 2 base skeletons have 4-bone fingers.
  Rebuilt, CharPose re-checked, old build archived locally, reinstalled, `gsc_check` OK.
- User test round 2: all fine -> gown pack final. gltf2pmx.py 4-bone finger fix confirmed in game; backup archived locally

## 2026-11-29 Javelin -> TV-guided missile feasibility (research only)
- Report: tools/MW3Port/research\launchers\TV_GUIDED.md. Verdict: feasible. Hellstorm = magicbullet("remote_missile_missile_mp") + engine builtin linktomissile (Hellfire guidance only; engine steers from the player's view, speed hardcoded 3000 / boost 6000). Stock refs decompiled to tvguided_ref\; engine notes (spot-checked) tvguided_notes_engine.md; BO1 Valkyrie notes tvguided_notes_bo1.md.
- Prototype (sub-agent draft, reviewed; HUD default changed to 2): research\launchers\proto\tvjavelin.gsc, script-only (option A, no mod rebuild / no new weapon index), gsc_check OK. Not deployed, not tested in game. Next: user test of option A, then option B (javelinmw3_mp guidedMissileType=Hellfire + link the real missile).
- Same day, user: Hellstorm steering is clamped (sky-down only, cannot level out). Static RE: `linktomissile` only sets ps+0x100 |= 0x10000000 and ps+0x474 = missile; clamp lives in hardcoded player view code, no dvar -> options A/B likely useless from the ground. Added mode 2 (default): script_model missile steered toward the view each 0.05 s (turn-rate dvar, no pitch limit), camera via camerasetposition/cameraactivate, impact = point-blank magicbullet javelinmw3_mp (javelin damage/kill credit). Mode 1 = Hellfire link kept for comparison. Installed scripts/mp/tvjavelin.gsc (new file), gsc_check all OK. Not tested in game.
- User test of mode 2 (v2): camera switch works and is smooth (slight vertical bob), NO steering, second fire only ended guidance (no blast), view returned OK. v3 installed: hold via playerlinktodelta anchor (dvar scr_tvjavelin_hold, 1 = old freeze), steering from per-tick view delta with setplayerangles re-centre + move keys (getnormalizedmovement), debug input print (scr_tvjavelin_debug 1), camera moved directly instead of linkto, blast = magicbullet + detonate. Previous script in research\launchers\proto\tvjavelin.gsc.bak_1129b. gsc_check OK, not tested.
- User test v3: no on-screen debug (iprintln not drawn under cameraactivate), rocket climbs with no input, bobs, view rolls clockwise each bob, uncontrollable -> setplayerangles re-centre fed back into the per-tick delta. v4 installed: no setplayerangles, absolute target = launch angles + (view - launch view) + move-key offset, rate limited; diagnostics via println -> console.log "[script]: tvj4:", debug default 1; scr_tvjavelin_cam 0 = no camera for diagnosis. v3 kept as tvjavelin.gsc.bak_1129c. gsc_check OK, not tested.
- User test v4: server froze right after launch ("lost connection"), game crashed seconds later. console.log: launch log, then repeated "^3potential infinite loop in script", no tick log. Cause: while-loop angle wrap fed an unclamped accumulated move-key offset (getnormalizedmovement suspected garbage while linked). v5 installed: loop-free floor() wrap, tvj_finite/NaN-safe clamp on every input, raw inputs logged first ("[script]: tvj5:"), default input = view only. v4 kept as .bak_1129d. gsc_check OK, not tested. Lesson: never loop on a float in GSC without a cap; Plutonium kills the server.
- User test v5: mouse steering WORKS (camera on and off); shake grows with steering; WASD does nothing (log line containing getnormalizedmovement never printed -> unusable while playerlinktodelta'd); body/view pinned during flight, control returns after the blast. Early detonate not tried. v6 installed: turn-speed low-pass scr_tvjavelin_smooth 0.3, A/B scr_tvjavelin_move 1 = direct origin/angles set. v5 kept as .bak_1129e. gsc_check OK, not tested.
- User test v6: move 0 (moveto/rotateto) shakes and keeps shaking after hard turns (slow decay); move 1 (direct origin/angles) basically fine; mid-air detonate works. User asked for a warhead camera + XM25 scope overlay. v7 installed: move 1 default, target low-pass (no overshoot) replaces turn-speed low-pass, camera 12 u ahead of the rocket with the rocket setinvisibletoplayer(owner), overlay scope_overlay_xm25mw3 as a centred 1920x480 client hud elem (dvars scr_tvjavelin_camview / camfwd / overlay / overlay_w / overlay_h). v6 kept as .bak_1129f. gsc_check OK, not tested.
- User test v7: smooth, no shake ("silky"); warhead camera OK. Only flaw: XM25 overlay squeezed left-right. Cause (confirmed in t6mp.exe hudelem netfield table: width = 2-byte field, 10 bits): hud width/height max 1023, 1920 wrapped to 896. v8 installed: overlay with fullscreen alignment, width 1023, height from aspect (16:9 -> 341) + black bars top/bottom; dvars scr_tvjavelin_ovl_aspect / ovl_ratio / ovl_bars. v7 kept as .bak_1129g. gsc_check OK, not tested. Full-height overlay would need a cropped copy of the image built into the mod.
- User test v8: OK, accepted as final ("mod is fine like this"). v9 = v8 + fs_game gate (init returns unless fs_game contains one of scr_tvjavelin_mods = mp_mw3_launchers / mp_mw3_weapons_lite / mp_weaponforge, so nothing is precached under other mods) + overlay off value "none" ("" is treated as unset). Installed, gsc_check OK; the gate itself not re-tested in game.
- Rebuild (game closed, user request), also finishing the pending shotgun-laser chain: build_mod --install 1887 / ksg / spas12 / striker (steadyaim viewModelTag cleared, readback OK) -> mp_mw3_shotguns -> mp_mw3_weapons_lite (verify ALL PASS, weapon 245/256; installed ff == build; lite raw au_*_steadyaim tags empty) -> mp_weaponforge headless (first try failed before touching files: python -I -c had no WeaponForge on sys.path; rerun OK: 9 merged mods incl. lite, 30 characters, mod.ff 75 MB / iwd 312 MB, scripts regenerated, mpStats / mpClassSets kept, gsc_check all OK). Old builds copied archived locally Log tools/WeaponForge/rebuild_1129.log / rebuild_1129_wf.log.
- Installer v2.1: make_mw3lite_installer.py ships tvjavelin.gsc; uninstall.bat deletes it; readme v2.1 (changes, TV javelin usage + dvars, overwrite/upgrade section). Built tools/Release/MW3Lite_20261129\ (main SFX 173 MB, bots 0.2 MB). Mock root test: clean class.lua -> old 11-25 SFX -> fake mpStats/mpClassSets -> new SFX with overwrite -> check.bat 11/11 OK -> uninstall.bat: mod files + scripts gone, saves kept, class.lua md5 = clean original. Backups tools/Release/*.bak_1129. Not tested in game on another PC.

## 2026-11-29 MW3 shotgun laser (steadyaim) at map origin
- Symptom (user): 1887 / KSG / SPAS-12 first-person laser not visible -> it was sitting near the map centre.
- Cause: stock au_870mcs_steadyaim has viewModelTag tag_pump; attachments.make rewrote only the offsets (j_gun space, cfg laser) and kept the tag. MW3 models have no tag_pump -> engine puts the attachment at world origin. Striker (also 870mcs) had the same bug; AA-12 / USAS-12 (saiga12, empty tag) were fine.
- Fix (delegated to a sub-agent, reviewed): attachments.make reads the view model bones always; a stock viewModelTag / worldModelTag not in the port model is cleared with a warning. Backup attachments.py.bak_1129. Rebuilt 1887 / ksg / spas12 / striker / aa12 (no install): all six steadyaim au now have an empty tag, offsets unchanged.
- Not installed yet (game was running; user: install later). To do: build_mod --install for the 4 guns -> collection.py build mp_mw3_shotguns --install -> rebuild mp_mw3_weapons_lite -> mp_weaponforge; then test laser in game.

## 2026-11-29 WeaponForge previews (sub-agent, reviewed)
- Sidebar preview click-to-zoom (Toplevel, PIL ImageTk, <=85% screen, click/Esc closes). charpack.preview_path prefers work/<name>/preview_blender.png. New tools/CharForge/blender_preview.py renders all 76 packs with tools/SnowExtract/render_pmx.py + CharForge config (exclude hidden), --force/--jobs; 76/76 done, 0 failed. Note: pmx/sheet.png in the local character libraries is PIL (pmxsheet.py), not Blender; the per-skin Blender cache local source assets was deleted in the 11-21 cache cleanup (the 22 per-girl sheets remain). User confirmed the GUI (click-to-zoom + Blender previews) -> finalized; backups archived locally

## 2026-11-29 Dance-themed 5-character pack (SEALS)
- AR char A, SMG char B, SG char C (PMX re-exported with `--uv1`), LMG char D (original proportions like small-body char), SNP char E (initially another LMG candidate, then adjusted to char D LMG and char C SG).
- char B elbow ribbons (`Bone_C_pd_11/22`) dropped; char E long skirt `wrap` / thigh `bone_rules` both tried and reverted (stance splays the panels); `foot_lift` 1.1 on char A + char E.
- Char D waist ruffle drooped (user request): `droop.py` rotates each `PD_LOD0` chain about its root along the waist tangent, weight-blended (target 68 deg); reinstalled, v1 build archived locally.
- `install-merged` for dance pack (`mod.ff` 9.5 MB + iwd 19.0 MB), `gsc_check` OK.
- User tested the drooped-ruffle build in game: no problems -> finalized.

## 2026-11-29 Daily-wear 5-character pack (ISA; upper/lower mesh stitch)
- AR char A (assault): upper body/arms/head from skin A stitched to lower body from skin B. Both skins are hollow under clothing, so the seam is skin A's midriff-band bottom ring; skin B trimmed below it, zipper strip (84 tris, own 512x4 gradient texture), B radial fit + radial smoothing, welded-normal harmonise + smoothing, seam weights averaged with 3 cm ramps, B vest-edge AO painted out (`_d_fix`/`_n_fix`). Tool `stitch.py` (runs in Blender).
- Skin A spine is degenerate (`上半身->上半身1` = 1 mm + `Bip001-Spine3`): merged skeleton uses skin B's spine, skin A spine weights split by height. Without it skin B's lower garment became a thigh-long apron in CharForge.
- SNP char B / SMG char C / SG char D / LMG char E configs drafted by sub-agent (reviewed). Char D PMX re-exported with `--uv1`. `bone_rules`: char B coat tails `Bone_PD_11/13/14` -> `pelvis`; char D ribbon on L clavicle chain `_03` `back_mid`, `_04-06` `pelvis`.
- 2026-11-29: user accepted (all five, in game) -> finalized.
- Round 3 (first person): char A left hand missing (skin A's left-hand skin + glove cuff are islands below 1.15 m, dropped by the component filter) -> arm-weighted islands kept; char D thin left wrist -> `vh_arm_thick` 1.35. Reinstalled; v3 build archived locally. `scripts/mp/bots_dummy.gsc` `dummy_lineup` 1 = allies, 2 = axis (other non-zero = dummy_team; non-team modes ignore with iprintln), reviewed, gsc_check OK, untested.
- Round 2 (in game): char A missing skin in the front cutout window (an 18-face skin island dropped as 'small island') -> islands kept; toes under the floor: `foot_lift` char A 1.1 (-1.19 -> -0.09 in), char B 3.0 (-3.12 -> -0.12 in). Reinstalled; v2 build archived locally.
- Round 1 user review: char E stockings (`body02` = the stockings, alpha blend showed sparse skin patches) -> opaque; char E skirt `QZ` chains wrap onto thighs/stockings. Char A waist sides still showed a raised seam + tone step: measured 2.4-4.4 mm groove under the ring -> v2 Hermite band fairing (<= 1.2 mm) + per-angle tone match over 4 cm. Reinstalled; v1 build archived locally.
- Installed `install-merged` daily-wear pack (`mod.ff` 7.5 MB + iwd 23.6 MB), `gsc_check` OK. installed.json backup installed.json.bak_1129. Not tested in game.

## 2026-11-29 Unusual-form 5-character pack renamed (Cordis Die)
- Renamed the Cordis Die unusual-form 5-character pack (`lv2` / `burst` / dorm variant). Copied `mpStats` + `mpClassSets` into the new folder; old `mod.*` archived locally; `install-merged` with the same 5 characters. `mod.ff` md5 identical to the old build, `iwd` entries identical (CRC). `charforge.gsc` regenerated (no old mod name left), `gsc_check` OK. Old folder kept as empty shell with player data. Not tested in game after the rename.

## 2026-11-29 Red Chinese-style 5-character pack (PLA)
- New configs for 5 PLA characters: AR char A (wide-sleeve), SMG char B, shotgun char C, LMG char D, sniper char E (lv2 with effects excluded).
- Char E lv2 recolor: `recolor.py` copies base `_d`/`_n` pixels onto LV2 UV islands shared with base (head/arm/torso of `body01`, head/arm of `body04`) -> red top, sleeves, headdress, back ornament.
- All 5 built (bones 81-109), `install-merged` -> `<BO2_GAME>/storage/t6/mods/<pla_pack>`, `gsc_check` OK. Blender CharPose checked (8 poses). Not tested in game.
- Fixes: CharPose prep.py texture lookup case-insensitive (.bak_1129); work\_stock_xanim had been deleted -> re-exported with physbake.ensure_stock().
- User Blender review round 1: char A sleeve ends not on the hands (sleeve chains `PD_07-14` hung off the upper arm -> `bone_rules` to `wristtwist`/`wrist`), hip-side panels through the thighs (new `wrap` key `"bones"` = PMX bone regex, wrap only `PD_18/22`), char D cloth into the belly (front panel chain top -> `back_low`; LBS-measured crouch worst 0.81 -> 0.39 in; `push` tried and dropped), char A/B toes below ground (new key `foot_lift`, -1.1 -> -0.1 in). Regression on char C byte-identical. Reinstalled (old archived locally). Not tested in game.
- User in-game test: all normal -> PLA 5-char pack final. Tool backups (charforge.py / prep.py .bak_1129) -> archived locally

## 2026-11-27 Barrett White-Gold sliver fix; dual-wield attachment compat (sub-agent)
- Barrett (mw3_barrett_mp) White-Gold: a long thin gold triangle on the left receiver. Cause: camo_partition b_tri_fn (ejection recess box, centroid test) also caught view tri 617, an outer top-left bevel tri spanning x -3.98..12.95 (centroid z 3.41). Fix: box z max 3.45 -> 3.38 in smg_drafts\barrett_build.py and tools/Camo/whitegold\tools\render_snipers.py (.bak_1127); recess tris (centroid z <= 3.33) unchanged, only 617 drops out. Rule: a centroid box can catch long sliver tris whose body lies outside it -- list hits with vertex extents.
- Blender preview re-rendered (preview\barrett_whitegold_leftside / left34 / right34). Single mod rebuilt + installed to tools/WeaponForge/weapon_mods (old -> archived locally).
- Dual wield + fmj / steadyaim / extbarrel / silencer / dualclip / extclip (delegated to a sub-agent): tools/WeaponForge/dwcompat.py, profile dw_attach_compat (default on), attachmenttable col 11 edited both ways on one shared table with dualmag (dualmag._edit_rows now idempotent); GUI checkbox; docs in DEV_NOTES 8 / 使用说明. Accepted: selftests pass, scope diff clean, nothing under storage written by the worker. OPEN RISK (static RE of `t6mp.exe` `getloadoutweapon` `0x00855430`): with dw the loadout name is built as <gun>_dw_<att>_mp, an asset that does not exist; whether the sidearm still spawns needs an in-game test. Baking combo weapon assets would blow the 256 weapon limit (~20 combos x 2 assets x 16 pistols).
- User test: Barrett sliver fixed. Dual wield + attachment: sidearm slot broken (cannot switch to it, not even the knife fallback an empty slot gives) -- confirms the <gun>_dw_<att>_mp naming risk.
- dw_attach_compat default -> off (dwcompat.enabled default False, profile.json false, .bak_1127 / .bak_1127b); mp_weaponforge reinstalled without the table edit (old -> archived locally).
- Experiment `dw_attach_variant` (delegated to a sub-agent): tools/WeaponForge/dwvariant.py gives the 15 dw/lh pairs found at build time (5 stock + 10 MW3) attachments lists + clean au none / extclip / silencer per hand (template au_kard_none, 88 au); `weaponforge_dwvariant.gsc` replacefuncs `_class::giveloadout` (stock body verbatim, diffed) and rewrites <base>_dw_<atts>_mp -> <base>_dw_mp+<atts>. Static RE: `+` variants reuse the weapon index (0 new, 249/256), lh weapon keeps the attachment bits (BG_GetDualWieldWeapon 0x00554d60), empty attachmentUniques with attachments = crash (BG_GetAttachmentUnique 0x0068dde0). ranked.gsc also replaces giveloadout but only on dedicated + scr_useItemRestrictions -> no clash offline. Checks rerun: selftest, gsc_check, forge_core selftest OK. Installed 21:13 with profile dw_attach_variant=true (game closed; old -> archived locally); installed gsc identical to the reviewed one, gsc_check OK.
- User test 1 (dwvariant): map load error "Unresolved external givekillstreaks ... weaponforge_dwvariant.gsc". Cause: it was qualified as maps\mp\killstreaks\_killstreaks::givekillstreaks; it is defined in _class.gsc (line 349). Fixed in forge_core DWVARIANT_SCRIPT (.bak_1127c) and the installed gsc (mod.ff unchanged). Checked the rest: all other qualified calls exist in the named file (_killstreaks::iskillstreakweapon per ranked.gsc), every unqualified call is a t6mp.exe builtin string (getfunction / replacefunc = Plutonium). Lesson: when copying a stock function, qualify unqualified calls with the file that DEFINES them (grep ^name( in decompiled), not a guess.
- User test 2: dual wield + attachment works on stock and MW3 pistols. GUI: the table-only checkbox (dw_attach_compat) removed, the dw_attach_variant box relabelled "双持可与...同装（需副武器枪手）"; docs marked tested. MP sidearms have 1 attachment slot (dw fills it); Secondary Gunfighter gives the 2nd. Tool backups -> archived locally
- Reinstalled (game closed): mp_mw3_snipers (collection.py), mp_mw3_weapons_lite (build_lite verify all PASS), mp_weaponforge (headless; carries dw table edit). Old builds -> archived locally. Not tested in game.

## 2026-11-26 Launchers + L118A / SVD / RSASS fine-partitioned camo; normal camos unlocked for MW3 ports
- White-Gold A/B partition for M320 / SMAW / RPG-7 / Javelin / Stinger / XM25 / L96A1 / Dragunov / RSASS (user approved previews). Preview: tools/Camo/whitegold/tools/render_launchers.py (all 9, incl. scopes and the RPG rocket), sheets preview\launchers_snipers_left34/right34.png.
- camo_partition written: build_mod.py (m320 / smaw / rpg, .bak_1126_camo) and smg_drafts javelin / stinger / xm25 / l96a1 / dragunov / rsass _build.py (.bak_1124_camo). Asset camo_mw3_<gun>, base camo: usrpg (m320 / rpg / xm25), smaw (smaw / javelin), fhj18 (stinger), dsr50 (l96a1), svu (dragunov / rsass). Kept own materials: M320 grenade, Stinger glass, SVD rail mount, RSASS bipod.
- RPG rocket (user request): build_mod.py rocket merge now honours camo; cp['rocket_a_fn'] (warhead + rear taper x -5.6..4.8 -> A, probe / motor / fins -> B) and the rocket centroids go into the world LOD nearest-centroid table.
- Normal camos locked on MW3 ports (sub-agent RE): camo unlocks are rows of mp/statsmilestones1.csv per weapon group (col 3 group, col 2 target, col 9 camo, col 13 include list, col 8 exclude); BG_UnlockablesItemOptionLockedByChallenge locks while the per-itemIndex stat < target, target 0 skips. Fix: tools/WeaponForge/camo_unlock.py ships statsmilestones1 with col 2 = 0 on the 203 camo rows (not digital_unlock), hooked into collection.py (mp_mw3_* only) and build_lite.py (stringtable check + EXPECTED_CAMOS +9). Side effect: gold / diamond also unlocked for every weapon, stock guns included.
- Rebuilt + installed: 9 single mods (tools/WeaponForge/weapon_mods), all 8 mp_mw3_* collections, mp_mw3_weapons_lite (verify all PASS), mp_weaponforge (headless). Old builds -> archived locally (weapon_mods\*, <collection>\pre_unlock, mp_weaponforge_v3). Readback: camo assets / weapon camo field / view + world split per material OK; installed packs carry statsmilestones1 with no camo row gated. Not tested in game.
- Known: M320 world model is all B layer (first person fine).
- User test 1: camos OK on most MW3 guns, but the MW3 launchers' CAMO page showed only diamond. Cause: weapon_launcher camo rows are per weapon (col 13 include list 'usrpg' / 'smaw' / 'fhj18', one 15-row ladder each); a new launcher matches no row and the page only lists camos with a challenge for the item (diamond is a group row). Fix: camo_unlock.py appends new statstable refs of such groups to the usrpg ladder (m320mw3 smawmw3 rpgmw3 javelinmw3 stingermw3 xm25mw3, 15 rows each incl. gold); modpack.py merges mp/statsmilestones1.csv itself (camo_unlock.merge_file: min target, include-list union) -- before, it kept the first copy and mp_mw3_lmgs (no launcher refs) won inside mp_weaponforge. Rebuilt mp_mw3_launchers / mp_mw3_weapons_lite / mp_weaponforge (old -> pre_launcher_fix / pre_merge_fix); readback: each MW3 launcher on 15 camo rows in all three. User test 2: fixed (launchers show the full camo set).
- Status: partitions of all 9 guns tested OK in game; normal camo unlock tested OK. Rules -> skill bo2-weapon-camo pit table + bo2-mw3-weapon-port guns_status.md. Tool backups -> archived locally (MW3Port, WeaponForge).

## 2026-11-26 Sniper reflex: FOV snap at ADS end -> reflex_sniper attachment
- User: MSR + reflex, the view jumps the moment ADS completes. RE of t6mp: CG ADS FOV 0x797eb0 keeps the hip FOV until adsFrac > 1 - adsZoomInFrac, adsFrac == 1 returns adsZoomFov; zoomInFrac getter 0x613f90 (attachment +0x44 when it differs from the default attachment, else weapon +0x230). MSR / L118A / AS50 bases have adsZoomInFrac 0 and stock attachment `reflex` has 0 -> 65 for the whole ADS-in, then snap to 50.
- Fix: new attachment asset reflex_sniper (stock reflex + adsZoomInFrac 0.5 / adsZoomOutFrac 0.4 like `is`), used in the weapon attachments list and statstable like stock reflex_pistol. attachments.py (reflex_att, REFLEX_VARIANTS, reflex_variant), build_mod.py, smg_drafts msr / l96a1 / as50 _build.py (.bak_1126).
- Rebuilt mp_msr_mw3 / mp_l96a1_mw3 / mp_as50_mw3. Readback: attachment reflex_sniper own asset, differs from stock reflex only in the two fracs; weapon attachments list reflex_sniper.
- Installed: the 3 single mods (-> tools/WeaponForge/weapon_mods), mp_mw3_snipers (collection.py), mp_mw3_weapons_lite (build_lite verify all PASS, weapon 245/256, au 1019/2048), mp_weaponforge (headless forge_core build/install/install_scripts from profile.json, it merges the lite pack). Old builds -> archived locally (mp_mw3_snipers, mp_mw3_weapons_lite_v4, mp_weaponforge_v2). Installed readback: all 3 packs own reflex_sniper (0.5 / 0.4) and MSR / L118A / AS50 list it instead of reflex. Not tested in game.
- Note: collection.py --install overwrites mod.* without archiving; archive by hand first.

## 2026-11-26 MW3 pistols (6): fine-partitioned camo + WF rebuild
- camo_partition (base camo_kard) for .44 Magnum / Desert Eagle / Five-seveN / MP412 / P99 / USP45 (*_build.py.bak_1124_camo = before): A = frame + slide (revolvers: frame + barrel shroud / top strap), B = grip (b_tri_fn split), cylinder, controls, sights, rails, USP light. Five-seveN front slide pieces (S14/48/49) moved to A after self-check. Preview: tools/Camo/whitegold/tools/render_pistols.py, preview\sheet_pistols_left34/right34.png, whitegold_<gun>.blend (revolver speedloader hidden in preview only). User approved.
- Rebuilt 6 single mods, mp_mw3_pistols, mp_mw3_weapons_lite (EXPECTED_CAMOS +6 -> 40, verify all PASS) and mp_weaponforge (headless: forge_core build/install/install_scripts from profile.json). Old builds -> archived locally (mp_mw3_pistols, mp_mw3_weapons_lite_v3, mp_weaponforge).
- Readback: weapon camo field = camo_mw3_<gun> for all single / dw / lh variants (pistols 18/18; WF 33/33 for the 15 guns of this round); pistol view + dw glbs split camo1/camo2; MP412 loose rounds keep mtl_..._9mm.
- Note: collection.py crashes printing its warning sign on a GBK console -> run with python -X utf8. Warning itself = shared MW3 tac-knife model in all 6 pistol mods (identical up to float rounding), harmless.
- User test (2026-11-26): pistol camo OK in game. Build backups *_build.py.bak_1124_camo archived locally

## 2026-11-26 KSG left hand now holds the built-in foregrip (MW3 grip_* anims)
- User test: shotgun camo works on KSG. Desert Eagle shows no camo: the 6 mp_mw3_pistols guns have no camo_partition, so they use stock camo_kard (overrides only KARD materials) -> not a regression, pistols never had it.
- Bug: KSG view model always shows its foregrip (tag_foregrip, own material) but the port used MW3's no-grip anims (left hand on the pump).
- Fix: ksg_build.py (.bak_1126) MAKE_SCENE alias -> viewmodel_ksg_grip_* for all 15 hip anims (ads_up/down unchanged: they only drive tag_ads). Old work\ksg had no hand edits (edited.json == scene + bo2_only + attach up to q sign), so regenerated make_scene -> bo2_only -> attach_anims -> merged edited.json -> pack -> verify ALL OK. Backup: archived locally
- Check: left wrist 3.1-3.3 in from the grip centre in every frame of fire / rechamber / reload / sprint / crawl (old: on the pump); notes follow the grip anims (+-1 frame). Blender side view confirms the grip hold.
- Rebuilt mp_ksg_mw3, mp_mw3_shotguns, mp_mw3_weapons_lite (verify all PASS); old builds -> archived locally Installed ff anims = new pack (27/27). Not tested in game.

## 2026-11-26 MW3 shotguns + machine pistols: fine-partitioned camo (A white marble / B dark gold)
- camo_partition added to 1887 / AA12 / KSG / SPAS12 / Striker / USAS12 / G18 / MP9 / Skorpion (*_build.py.bak_1124_camo = before). Assets camo_mw3_<gun>; base camo 870mcs (1887/KSG/SPAS/Striker), saiga (AA12/USAS), kard (pistols). Grip welded in body split with b_tri_fn (AA12, KSG, Striker, G18).
- User review tweaks: SPAS pump, KSG stock cheek riser, AA12 side shell carrier -> B (gold).
- Preview: tools/Camo/whitegold/tools/render_shotguns.py / render_mpistols.py (+ contact_sheet.py), sheets preview\sheet_sg_mp_left34/right34.png, whitegold_<gun>.blend.
- build_mod.py (.bak_1126): new camo_partition key alt_src_mat -- SPAS12 body is a second MW3 material (mtl_weapon_spas_12_iw5, own textures) that material_map kept out of camo; now partitioned via the scope camo slots 3/4 (scope_base_mat / scope_mat_a/b).
- Stays stock (material_map, not camo): KSG foregrip, SPAS ris + iron sights, Striker drum shells, USAS rubber.
- Rebuilt 9 single mods (tools/WeaponForge/weapon_mods) + mp_mw3_shotguns / mp_mw3_mpistols (old builds -> archived locally). Unlinker readback: weapon camo fields, camo baseMaterials and view/world/dw glb materials all point at the new camo1/camo2. Not tested in game.
- mp_mw3_weapons_lite rebuilt + installed with the 9 new camos: build_lite.py (.bak_1126) EXPECTED_CAMOS 25 -> 34; verify all PASS (weapon 245/256, au 1019/2048); old build -> archived locally; readback same tri splits as the collections. mp_weaponforge not rebuilt.

## 2026-11-25 mp_weaponforge: MW3 guns silent after merging -> alias table clash fixed
- Symptom (user): WF build with mp_mw3_lmgs + mp_mw3_weapons_lite merged -> MW3 guns have no fire / reload / chamber sound; BO2 sounds fine.
- Cause: both collections ship soundbank "mpl_merged.all"; modpack._copy_tree treated the second soundbank/mpl_merged.all.aliases.csv as a clash and kept the first (lmgs, 61 aliases) -> lite's 553 aliases dropped, sabl 7.6 MB.
- Fix: modpack.merge_aliases() merges same-named alias tables by alias Name (later mod wins). Rebuilt + installed WF headless from profile.json: "新增 492 条", sabl 64.5 MB. Old build archived locally. Not tested in game.

## 2026-11-25 mp_mw3_weapons_lite v2 (all 49 MW3 ports) + one-click installer for another PC
- build_lite.py: WEAPON_MODS 40 -> 49 (+6 pistols w/ dual wield, +Javelin/Stinger/XM25); LIMIT_AU 1024 -> 2048. Verify passed: weapon 245/256 assets, au 1019/2048, statstable keys no dupes, only mp/statstable.csv, 25 own camos. Installed (mod.ff 12.6 MB, iwd 129 MB, sabl 61 MB); v1 archived locally. Not tested in game.
- Diffed clean pack <clean_BO2_install> vs this install. Needed besides the mod: <BO2_GAME>/bin4047/faultrep.dll + poolexpand.ini (clip table > 256 with 49 guns), ui_mp/t6/menus/checkclasses.lua (keeps statstable slot >= 60 weapons), hud\class.lua (nil-image guard; clean original = our class.lua.bak17). Not needed: charforge/scav_tweak/weaponforge_sprint.gsc (only act for mp_weaponforge). Optional: bots17 set (bots.gsc, bots_17, bots_melee, privategamelobby_project.lua). Unrelated extras in this install: omnimovement.dll (Plugins/t6r/bin4047), data\maps\mp\mp_la / mp_village .mapents.
- tools/Release\make_mw3lite_installer.py -> tools/Release/MW3Lite_20261125\: 7z SFX "MW3武器合集_一键安装.exe" (173 MB, mirrors game root; check/uninstall .bat with md5 manifest; class.lua original in _mw3lite_backup) + "附加_17人机_一键安装.exe". Mock-root test: install -> check all OK -> uninstall restores clean md5s.

## 2026-11-25 MW3 launchers: Javelin / Stinger / XM25, RPG-7 anim redo, ballistics + sound research
- Sub-agent: RE (`BALLISTICS.md`), sound investigation, base + drafts for Javelin / Stinger / XM25, ADS overlays. Coordinator: RPG anim fix, Blender scenes / export / pack / verify, field decisions, builds, checks. Case: skills/bo2-mw3-weapon-port\cases\launchers_1125.md.
- RPG-7: MW3 ADS on tag_torso carries rotation (hip pitch 11.1 / yaw 5.0 deg); 11-19 port dropped it -> make_scene ads_torso now full-transform (scene torso == MW3 per frame).
- Ballistics: MW3 rockets ignore projectileSpeedUp and have no gravity; RPG drift = Missile_Destabilize (500 u, 7 deg/s, 0.4 s). BO2 adds speedUp to Z (the "30 deg" bug) and destabilizes Sidewinder too. M320 base was rocketlauncher -> now grenade. Fields set per gun.
- Sound: Javelin / Stinger / AT4 fire aliases + wavs exist only in localized_common_mp.ff (our library came from common.ff) -> extracted to local IW5 launcher sound cache. RPG fire wavs confirmed (pitch updated).
- INCIDENT: adding mp_mw3_launchers to collections.json made build_mod --install rmtree <BO2_GAME>/storage/t6/mods/mp_m320_mw3 / mp_smaw_mw3 / mp_rpg_mw3 -> their player data (mpStats, mpClassSets, games_mp.log) is lost, no backup. build_mod now only moves mod.* / .sabl to local archive and keeps the folder.
- Built + installed: mp_mw3_launchers (6 weapons) to storage; single mods in tools/WeaponForge/weapon_mods.
- User test 1: overall good. M320 grenade invisible / no trail with weaponClass grenade -> rocketlauncher + guidedMissileType Ballistic (like BO2 crossbow), reinstalled, not retested. XM25 ammo 'looks wrong': AMMO.md shows ours = MW3 (spawn 4+2, max 4+6); user: keep MW3 4+2 (4/6/6 unchanged). Javelin speed stays 600 (user).
- User test 2: M320 Ballistic OK (visible, trail, arc). XM25 -> Ballistic arc at 2500 (user). Sound audit: only fire / dryfire / notetrack foley are MW3; Stinger played BO2 strela lastShotSound (cleared). Stinger lens glare: Reflection/Specular 2.5 -> 0.2 / 1.0 (build_mod extra_materials 'constants'). Reinstalled, not retested.
- Remaining launcher sounds -> MW3 (raise / putaway / pickup / flight loop / ignition / Javelin+Stinger explosion and distant fire) via sounds._LAUNCHER_SND; kept BO2: ADS cloth, M320/XM25 grenade explosion, distant fire where MW3 has none. Completed directly after sub-agent timeout. Reinstalled, not tested.
- User test 3: all OK -> launchers final (guns_status / CLAUDE.md updated). Tool backups + temp caches archived locally / deleted.

## 2026-11-25 weapon / attachmentunique limits (WeaponLimit recon + PoolExpand weaptables, tested)
- Sub-agent RE (3 rounds), spot-checked. attachmentunique = pool[30] (2048); old '1024' was pool[48] scriptparsetree -> CLAUDE.md / DEV_NOTES corrected.
- Real limits: 8-bit weapon index (<=256 registered: statstable rows + alt weapons + script precache) and 3 unchecked [256] dedup tables; clip table 0x0324A958 overflow stomps weaponOption counts (camo bug). Widening index judged infeasible (net 26/8 bits, CS_WEAPONS 256). See tools/WeaponLimit/README.md.
- PoolExpand weaplimit read-only counter monitor (sub-agent impl, disasm-checked) deployed to <BO2_GAME>/bin4047 (md5 a708840c...); user ran 2 matches: monitor OK; weapons 221-222/256 but clip table 261-262/256 = already overflowing in the 'passing' lite config (sharedcap counter stomped). User: playercard shows hexed, emblem missing; camo / reticle OK.
- Round 3 (sub-agent, `REPORT_r3_relocate.md`): relocating the 3 dedup tables is feasible. Indices are int32 and not networked; playerState ammo/clip use [15] held-weapon slots (sub-agent, not re-checked). Rescanned the exe: 43 refs (27 table bases + 16 counters), all exact base, numbers match the report. Weapon 256 limit unchanged.
- weaptables relocation patch (sub-agent impl; verified all 27 VAs vs exe, added rollback on partial write, rebuilt): build\faultrep.dll md5 b6264e3b..., capacity 4096; deployed to <BO2_GAME>/bin4047 (stable copy in release\ is now the monitor build a708840c), not tested in game.
- weaptables tested by user (1 match): active, weapons 222/256, clip 262/4096, sharedcap 18 (no longer stomped); camo / reticle OK; playercard still hexed -> separate cause, not investigated. Budget for mp_mw3_pistols (<=18) + XM25/Javelin/Stinger (3) ~ 243/256, fits without stripping sf. CLAUDE.md section 3 updated.

## 2026-11-24 mp_weaponforge (8 merged mods incl. mp_mw3_weapons_lite) -> XASSET_ENTRY_POOL_SIZE

- Build 22:46 (`mod.ff` 71.7 MB): menus OK, crash `Could not allocate asset - increase XASSET_ENTRY_POOL_SIZE` while loading `mp_overflow` + `faction_isa_mp` + `faction_cd_mp`.
- Stock `t6mp.exe` global XAssetEntry pool: init loop at `0x7FD480` (16-byte entries, `0x14342E0`, end offset `0x95FF0`) = **38400 entries**; alloc error at `0x7FD4B0` (free list `0x12EAB34`). Shared by all asset types incl. every localize string; PoolExpand does not touch it; Plutonium apparently does not either.
- Unlinker `--list` counts in a match on overflow: code_post_gfx 2649, common_mp 9286, patch_mp 2611, en_code_post_gfx_mp 11429 (localize), mp_overflow 3516, factions 379, small en_* ~20 => ~29.9k stock; new mod 6635 => ~36.5k before Plutonium zones / override entries -> at the 38400 ceiling. Largest maps: overflow 3516, slums 3490, mirage 3373; nuketown 2973. Multiteam factions ~430 each.
- Merged zone 5428 lines: mp_mw3_weapons_lite ~2100 unique + ~970 shared with mp_mw3_lmgs (lmgs adds only 10 unique), WF core 1369 (804 image / 402 material / 82 xmodel, mostly the 30 chars), 4 camo mods ~430 shared + ~20 each, mp_cardtest 246.
- Chosen fix: extend PoolExpand (sub-agent RE + implementation; cross-checked all 33 sites independently, made a verify failure skip only the entry pool, rebuilt). Entry links are u16 indices -> new cap 65536. Built `plugins/PoolExpand/release\build\faultrep.dll`; deployed to <BO2_GAME>/bin4047 (md5 b77353ba...) after user confirmed the game was closed; not tested in game yet.
- First in-game test: same crash. poolexpand.log showed entrypool verified but never applied: pre-existing PoolExpand bug, `init_fn_t` declared `__stdcall` while the game initFns are cdecl -> 8 bytes left on the stack per call, esp-relative locals (incl. `entry_want`, the bogus `find_pool` values) shifted. Fixed to `__cdecl`, rebuilt; redeployed to <BO2_GAME>/bin4047 (md5 5120a9de...); **user verified in game: mp_weaponforge on mp_overflow loads and plays normally.** Promoted to `plugins/PoolExpand/release\faultrep.dll`; old release + .bak_1124 moved to `archived locally`. Details: `plugins/PoolExpand/release/STATUS.md` section 10.

## 2026-11-24 MW3Port Handguns (.44 Magnum / Desert Eagle / Five-Seven / MP412 / P99 / USP .45 -> `mp_mw3_pistols`)

- **Ported all 6 MW3 Handguns into BO2 `weapon_pistol` (`mp_mw3_pistols`)** (executed via parallel sub-agents under review):
  - `44magnum` (`mw3_44magnum_mp`, key `108` / dw `114`), `deserteagle` (`mw3_deserteagle_mp`, key `109` / dw `115`), `fnfiveseven` (`mw3_fnfiveseven_mp`, key `110` / dw `116`), `mp412` (`mw3_mp412_mp`, key `111` / dw `117`), `p99` (`mw3_p99_mp`, key `112` / dw `118`), `usp45` (`mw3_usp45_mp`, key `113` / dw `119`); `secondary` slot, `sort 10..15`, `fireType=Single Shot`.
  - **MW3 Akimbo stats (`dw_build.py`)**: Extended `copy_from_main` & `aki_times` with `hipSpreadDuckedDecay`/`hipSpreadProneDecay`, `hipGunKickReducedKick*`, `rechamberTime` (preferring `rechamberTimeAkimbo`), `rechamberWhileAds`, `tracerType`/`enemyTracerType`, `flourishTime`, forced `hipViewKickMinMagnitude=0`, and 6 shell-eject fields (preventing revolvers from ejecting casings in Dual Wield).
  - **Invisible Laser Sight (`attachments.py`)**: Hardened `no_laser_model=True` to clear `viewModelAdditional`/`worldModelAdditional`/`*ModelTag`/`*FlashEffect`/`*AddOffset*`.
  - **MW3 Tactical Knife (`tac_anims.py`, `build_mod.py`, `attachments.py`)**: Extracted MW3 Bolo knife (`t6_wpn_knife_mw3_view`, `mc/mtl_t6_wpn_knife_mw3`, `weapon_bolo_knife_mw3_{col,nml,spc}`) and packed 15 T6 v19 tactical knife anims per gun (90 total, including `tac_reflex_ads_up/down`, USP .45 `viewmodel_uspmgs_*` at native `30 fps`, and P99 custom `tac_ads_hip`).
- **In-game fixes verified by user (finalized)**:
  - **Knife stuck under barrel**: Confirmed via BO2 stock pistols & `t6mp.exe` `DObjCreate` that gun viewmodels must NOT contain `tag_knife` (otherwise the attachment's `tag_knife` root is skipped in DObj bone binding); changed all 6 pistols to `drop_bones=['tag_knife', 'tag_knife_fx']`.
  - **`tac_melee` snap back to idle**: MW3 `tac_melee` is a 15–16f one-way slash whereas BO2 `kard_tactical_melee` is a 22f round-trip; appended FK hand-locked smoothstep+SLERP return-to-`tac_idle[0]` tail (23f @ 30 fps, end error `<= 0.0003 in`), plus fixed MP412's `195 in` `tag_knife` fly-off on frames 1–16 and P99's `2.33 in` frame-0 pop.
  - **Optic alignment & moving mounts (`attachments.py` `optic_tags`)**: Fixed Desert Eagle centerline (`optic_shift` `Y=-0.1234`), mounted MP412 reflex on break-top `j_reload` and all 4 semi-auto pistols (`deserteagle`/`fnfiveseven`/`p99`/`usp45`) on reciprocating slide `j_bolt`, moved P99 reflex forward ahead of the ejection port (`optic_shift=(2.582, 0, -0.928)`), and added inverse rest-rotation (`viewModelOffsetPitch/Yaw/Roll`) compensation in `attachments.py` so P99's `-1.4129°` `j_bolt` rest pitch is cancelled (`Pitch=+1.4129°`, ADS pitch error `0.0035°`).
  - **FN57 reload mag flash**: Integrated FN57's magazine into the gun viewmodel (`mag=None`, `attachViewModel7=''`, matching BO2 stock pistols) and set `viewmodel_fnfivesevenmw3_idle` `looped=True`.
  - Installed `<BO2_GAME>/storage/t6/mods/mp_mw3_pistols` (`mod.ff` 2182.4 KB, 18 weapons, 60 attachmentuniques, 318 xanims, `mpl_merged.all.sabl` 63 aliases); user confirmed all in-game checks OK. Archived `.bak_1124*` pistol tool backups to `archived locally`.

## 2026-11-23 MW3Port Machine Pistols (FMG9 / G18 / MP9 / Skorpion -> Pistol Category + Dual Wield)

- **Ported all 4 MW3 Machine Pistols into BO2 `weapon_pistol` (`mp_mw3_mpistols`)**:
  - `fmg9` (`mw3_fmg9_mp`, key `100`, `dw` key `104`), `g18` (`mw3_g18_mp`, key `101`, `dw` key `105`), `mp9` (`mw3_mp9_mp`, key `102`, `dw` key `106`), `skorpion` (`mw3_skorpion_mp`, key `103`, `dw` key `107`) using BO2 `kard_mp` as stock pistol/attachment/crawl donor (`t6_wpn_pistol_kard_view` & `viewmodel_kard_*` extracted to `tools/AnimForge/stock\`), and `sort 6..9` in `statstable.csv` (`secondary` slot).
  - Attachments: `reflex_pistol` (with `tag_sights` hidden on `fmg9` via `scope_hide_tags=['tag_sights']` and `tag_rail` hidden without optic on `g18`/`skorpion`), `extclip`, `steadyaim` (stats-only via `no_laser_model=True` in `attachments.py`), `extbarrel`, `fmj`, `dualclip`, `silencer_shotgun`, and `dw` (skipping `tacknife`).
- **Dual Wield (`dw`) with MW3 Akimbo Stats (`dw_anims.py`, `dw_build.py`)**:
  - Packed 15 T6 v19 dual-wield xanims per gun directly from MW3 `*_akimbo_r_*` / `*_akimbo_l_*` (right-only, left-only with `tag_weapon1` + `<bone>1`, and both-hand pullout/putaway/sprint), plus unsplit `_view_dw`/`_view_lh`/`_world_dw`/`_world_lh` models.
  - Applied MW3 `*Akimbo` timings (`fireTimeAkimbo`, `reloadTimeAkimbo`, etc.) and MW3 single-hand damage/range/hitloc/spread/kick to both `_dw_mp` and `_lh_mp`.
- **In-game fixes verified by user**:
  - Fixed `statstable.csv` col 13 (`primary` -> `secondary`) so pistols appear in Secondary -> Pistols.
  - Added `tag_mag` to `fmg9` `extra_bones` so single-hand reload animates the magazine.
  - Kept stock `viewmodel_kard_dw_ads_up`/`ads_down` (`tag_torso` anchor) on `_dw_mp`/`_lh_mp` and `ads_hip = T()` in `dw_anims.py` to fix dual-wield camera/arm clipping.
  - Restored native MW3 sprint speed (removed `1.5x` `sprint_loop` slowdown on pistols).
  - Added `limit_count=12` in `sounds.py` (`LimitCount` / `EntityLimitCount` on `fire_plr`) so rapid dual-wield fire does not cut off gunshot tails (especially MP9).
  - Built & installed `mp_mw3_mpistols` (`mod.ff` 1504.6 KB, 12 weapons, `mpl_merged.all.sabl` 45 aliases); tested in-game and confirmed OK by user.
- **FMG9 White-Gold fine-partitioned camo (`camo_mw3_fmg9`, single + Dual Wield)**:
  - Prototyped & rendered 4-angle headless Blender preview (`tools/Camo\whitegold\tools\render_fmg9.py`, `whitegold_fmg9.blend`, `preview\fmg9_whitegold_{34,left,side,detail}.png`): A layer (white marble) = carry handle outer shell, front receiver, folding stock, cheek rest, magazine (`[0, 1, 2, 3, 17, 26]`); B layer (dark gold) = carry handle inner frame, flashlight, sights, top rail, muzzle, charging handle, grip, trigger/guard, foregrip, pins; X layer = ejection port (`[34]`).
  - Added `camo_partition` to `tools/MW3Port/smg_drafts\fmg9_build.py` (based on `camo_kard` + White Gold slot 9) and updated `tools/MW3Port/dw_build.py` (`view_ref` propagation + `camo` field copy to `_dw_mp`/`_lh_mp`; `.bak_1123` backups kept pending in-game test).
  - Rebuilt & installed `mp_fmg9_mw3` (`mod.ff` 450.6 KB) and `mp_mw3_mpistols` (`mod.ff` 1544.9 KB; previous `mp_mw3_mpistols` `mod.*` archived to `archived locally`). Offline Unlinker readback verified (`camo_mw3_fmg9` on `mw3_fmg9_mp` / `_dw_mp` / `_lh_mp`); pending in-game verification.
  - User confirmed FMG9 camo in-game ("效果很好"); removed bundled `whitegold_raw` from `fmg9_build.py` and rebuilt/reinstalled `mp_fmg9_mw3` + `mp_mw3_mpistols` (`mod.ff` 1530.9 KB, no bundled White Gold textures/CSVs).
- **AS50 / Barrett M82 / MSR fine-partitioned camo + scope camo (`mp_mw3_snipers`)**:
  - Extended `tools/MW3Port/build_mod.py` (`camo_partition`) to preserve non-camo `material_map` slots (AS50 `mg_bullet`, MSR `msr_bipod`, scope glass/lens), support triangle-level `b_tri_fn` overrides (Barrett ejection port cavity), and partition merged sniper scopes (`scope_mat_a` white tube / `scope_mat_b` gold rings & turrets + dual overrides in `_build_camo_asset`). Backups `.bak_1123` kept pending in-game test.
  - Configured `camo_mw3_as50` (base `camo_svu`), `camo_mw3_barrett` (base `camo_svu` + gold ejection port), and `camo_mw3_msr` (base `camo_ballista`) without bundled White Gold; rendered 3-angle headless Blender previews (`render_snipers.py`, `whitegold_{as50,barrett,msr}.blend`, 2 left + 1 right views each).
  - Rebuilt & installed `mp_as50_mw3`, `mp_barrett_mw3`, `mp_msr_mw3`, and `mp_mw3_snipers` (`mod.ff` 1505.1 KB; previous `mp_mw3_snipers` `mod.*` archived to `archived locally`). Verified in-game by user ("三把狙击枪局内效果挺棒的").
- **WeaponForge camo merge fixes & mod popup UI fix (`mp_weaponforge`)**:
  - `tools/WeaponForge/modpack.py`: added `propagate_custom_camos()` to sync merged custom camo slots (4 Black Gold / 9 White Gold / 13 Red White) into custom MW3 weapon `camo_mw3_*` / `camo_mp5mw3` JSONs (gun + scope), and filtered `refs` so later external `camo,,camo_*` refs no longer override owned stock `camo` assets (`camo_hk416`, `camo_mp7`, `camo_ballista`, `camo_svu`, 8 optics, etc. — restored from 35 to 53 owned camos).
  - `tools/WeaponForge/forge_core.py`: shortened `mod.json` `description` (was 1,700+ chars listing all 49 mods twice, overflowing BO2's mod confirmation popup layout and hiding the dialog UI). Verified fixed in-game by user.
  - `scripts/ui_mp/t6\hud\class.lua`: added silent nil-guard for `CoD.ClassPreview.UpdateClass` (`GetItemImage` / `GetWeaponOptionImage`). Isolated `GetWeaponOptionImage(45/47)==nil` + all-camo failure in `mp_weaponforge`: caused by merging all 49 mods (adding the 6 shotguns + 4 machine pistols pushed total weapon/attachmentunique count past an in-game engine limit); unchecking the 10 new mods restored all camos cleanly. Archived `.bak_1123` backups to `archived locally`.
- **Blue White moved to slot 6 (Bacon) + standalone pure weapons-only lightweight pack `mp_mw3_weapons_lite`**:
  - Moved `mp_bluewhite` (`tools/Camo\bluewhite\build.py`) from slot 9 to slot 6 (Bacon, `camoMaterials[5]`) + `useColorMap=False`, eliminating the slot 9 clash with `mp_whitegold` (now all 4 custom camos coexist: 4 Black Gold, 6 Blue White, 9 White Gold, 13 Red White).
  - Delegated `tools/WeaponForge/lite_strip.py` + `tools/WeaponForge/build_lite.py` to a sub-agent; audited & independently verified via Unlinker readback: merges all 42 pure weapon mods (keeping both `mp_p90_mw3` + `mp_BaiShaZouMing` included on key 12; excluding characters/cards/emblems/camos/stock stat edits/dualmag/grip_buff_10x/scopepack; resetting `camo_mp5mw3` slot 9 to `zmb_dlc2` so no bundled White Gold leaks). Strips `sf_*` from all `Full Auto` weapons (14 removed; burst/semi-auto `sf_mw3_{m16,type95,mk14}_mp` preserved) and strips `dualoptic_*` from all weapons (16 removed; 44 `attachmentunique`s removed), bringing totals to `weapon` 228/256 (28 free), `attachmentunique` 992/1024 (32 free), `camo` 5 own / 18 ref, `stringtable` only `mp/statstable.csv`.
  - Installed standalone `<BO2_GAME>/storage/t6/mods/mp_mw3_weapons_lite\` (`mod.ff` 11.14 MB, `mod.iwd` 116.43 MB, `mpl_merged.all.sabl` 40 banks / 425 aliases) for modular combination in WeaponForge with characters/camos; removed temporary `mp_weaponforge_lite` and unregistered it from `charforge.gsc` (`tools/gsc_check.py` passed).
  - **2026-11-24 user verified in-game ("纯武器轻量化合集实测没有问题")**; documented the `weapon` (256) / `attachmentunique` (1024) static-array overflow root cause (Plutonium expands XAsset pool without expanding companion static tables, silently corrupting `weaponOptions` -> checkerboard / `LUI_ERROR` / all camos broken) in `CLAUDE.md`, `tools/WeaponForge/DEV_NOTES.md`, and `plugins/PoolExpand/release\STATUS.md`.

## 2026-11-22 MW3Port Shotguns (1887 / AA-12 / KSG / SPAS-12 / Striker / USAS-12) + WeaponForge QoL / Scope & Sniper Grip

- **WeaponForge QoL (`grip_buff_10x`) & MW3 Scope Ring**:
  - Added `grip_buff_10x` checkbox (`forge_core.py`, `WeaponForge.pyw`, `profile.json`) modifying `attachment/grip` to 10x stock (`adsRecoilReductionRate=0.5`, `adsRecoilReductionLimit=0.5`, `adsViewKickCenterSpeedScale=1.2`). Verified offline via OAT Linker + Unlinker readback; `.bak_1122` kept pending in-game `mp_weaponforge` test.
  - Added `scopepack.patch_merged()` in `tools/WeaponForge/scopepack.py` + `forge_core.py` so scope/IR ring optimization (`1920x480` + `scope_ring_*`) also applies to merged MW3 snipers and LMGs (`11` weapons, `81` attachmentuniques verified offline).
- **MW3 Snipers Foregrip**: Added `add_grip` in `tools/MW3Port/attachments.py` (stats-only `au_mw3_<gun>_grip` cloned from `au_<sg>_none`, keeping identical pose/appearance) and enabled it on all 6 snipers (`as50`..`rsass`); rebuilt `mp_mw3_snipers`.
- **MW3Port Shotguns (`mp_mw3_shotguns`)**:
  - Ported all 6 MW3 shotguns (`1887` key 94, `aa12` key 95 at native `24 fps`, `ksg` key 96, `spas12` key 97, `striker` key 98, `usas12` key 99) in `tools/MW3Port/smg_drafts\` + `smg_guns.py` and `tools/WeaponForge/collections.json` (`mp_mw3_shotguns`, `mpl_merged.all.sabl` 61 aliases), with `attachments.py` updated for segmented `_fastmag_{in,loop,out}` and `mms_ads_fire`/`fire_ads` mapping.
  - In-game fixes verified: `statstable` sort order `5..10` (after stock BO2 shotguns `1..4`), `fireType=Full Auto` on `aa12`/`usas12`, `rechamberTime=0` on `striker` (removing pump delay), `usas12` `optic_shift` Z `-0.22 in` to sit flush on `tag_rail`, `1887`/`ksg` laser offsets tightened to barrel/handguard, and `1887` (`48 fps` fire, `rechamberTime=1.0`) + `spas12` (`36 fps` fire, `fireTime=0.34`, `rechamberTime=0.65`) calibrated so `fire` completes before `rechamber` starts (eliminating fire→rechamber snap).
  - Known issue (deferred): `1887`, `ksg`, and `spas12` (`870mcs` base) do not show the laser model or red beam in-game when `steadyaim` is equipped.

## 2026-11-22 MP5 White-Gold Fine Camo / WeaponForge Soundbank Merge / MW3 Recoil Calibration

- **MP5 fine-partitioned camo + White Gold ("白金")**: Prototyped shell-welded A/B/X partition in Blender (`tools/Camo\whitegold\whitegold_mp5.blend` + `preview\mp5_whitegold_{34,side,detail}.png`: white marble upper/lower receiver & fixed stock; dark gold selector, mag release, trigger, trigger guard, pistol grip, magazine, barrels/rails/sights). Added opt-in `camo_partition` pipeline in `tools/MW3Port/build_mod.py` (`_camo_shells`, centroid mapping onto world LODs, split `camo1`/`camo2`/base materials, `camo_mp5mw3` asset covering stock BO2 camos + White Gold v1.1 in DLC slot 9 with `weaponoptions.csv` / `attachmenttable.csv` / 8 White Gold IWI textures) and enabled it on `mp5` (`smg_drafts\mp5_build.py`). Built & verified in `mp_mp5_mw3` and `mp_mw3_smgs`.
- **WeaponForge `mp_mw3_lmgs` visibility fix**: Updated `tools/WeaponForge/WeaponForge.pyw` (`active_colls` tracking) so collections whose standalone child mods were deleted (such as `mp_mw3_lmgs`) still appear as normal `modmerge` rows instead of being skipped.
- **WeaponForge consolidated soundbank (`mpl_merged.all`)**: Merging 24 MW3 weapons triggered `Exceeded limit of 32 'sound' assets.` (BO2's 32 soundbank asset limit). Added `merge_soundbanks()` (`MERGED_BANK = "mpl_merged.all"`) in `tools/WeaponForge/modpack.py` to merge multiple single-file `.aliases.csv` soundbanks into one asset (`256` aliases across 24 MW3 weapons -> 1 `soundbank` slot; `.sabl` `29,948,544 B`). Verified in-game by user.
- **MW3 recoil calibration & MK46 iron-sight revert**: Isolated why ported MW3 weapons felt stronger per-shot than stock MW3 (`adsGunKick*` is largely muted in T6 while inherited BO2-only `adsViewKickMinMagnitude = 25..35` forces a high per-shot camera-kick floor). Validated with standalone A/B control mods `mp_mp5_mw3_minmag0` (`30 -> 0`) and `mp_mk46_mw3_minmag0` (`34 -> 0`)—confirmed improved by user. Reverted MK46 optic iron-sight hiding in `tools/MW3Port/smg_drafts\mk46_build.py` (restoring authentic MW3 fixed sights), added `adsViewKickMinMagnitude` to `STAT_CLEAR` in `tools/MW3Port/build_mod.py`, rebuilt/reinstalled all 21 `stats=True` MW3 weapons, all 3 collections (`mp_mw3_rifles`, `mp_mw3_smgs`, `mp_mw3_lmgs`, deleting the 5 temporary standalone LMG folders), and `mp_weaponforge` (`mod.ff` `66544.5 KB`, `Unlinker` readback confirmed `adsViewKickMinMagnitude = 0` across all ported guns and `soundbank = mpl_merged.all`).

## 2026-11-21 MW3Port LMGs (M60E4 / MG36 / MK46 / PKP Pecheneg / L86 LSW + mp_mw3_lmgs)

- Ported all 5 MW3 LMGs (`m60` key 79, `mg36` key 80, `mk46` key 83, `pecheneg` key 86, `sa80` key 87) to BO2 (`mw3_<g>_mp` + `dualoptic_mw3_<g>_mp`) via `tools/MW3Port/smg_drafts\<g>_{build,sounds}.py` + `smg_guns.py` using `lsat` as stock attachment/weapon reference and `hk416` as `BO2_ONLY` crawl donor (0.000 in over-reach across all 60 crawl anims vs `lsat` shoulder shift).
- Full foregrip (`grip_*`) support: native MW3 `grip_*` anims + BO2-only `grip_crawl_*` / `grip_pullout_quick` / `grip_putaway_quick` / `grip_first_time_pullout` + MW3 foregrip model (`t6_attach_grip_<g>_mw3_view/world` using `viewmodel_remington_foregrip` / `weapon_remington_foregrip`, with `grip_offset` raising M60 `tag_foregrip` to `z=0.95` and `world_tag_foregrip` to `z=0.85`).
- Pipeline updates in `MW3Port` (`.bak_1121` archived to `archived locally`): `make_scene` (`grip_ads_up/down` & `*_ads_fire` classification, `grip_*` inherits `grip_idle`), `bo2_only` (`grip_transfer`, `grip_hand_delta`, `grip_limit_reach`, `_quick`-only stock notes), `attach_anims` (`ir+vzoom` -> `vzoom`, missing stock ADS half skip, `tag_foregrip` / `grip_offset` preview, `cfg['model']` lookup), `attachments` (`grip_ads_*` preservation when native exists, empty `viewModel` grip AU support, `tag_sight_rear` hideTag propagation, `viewModelAddOffset*`/`worldModelAddOffset*` sync for `viewModelAdditional`/`worldModelAdditional`), `build_mod` (`extra_materials` multi-material support, per-LOD `_matnames`, `rear_sight_lift`, `world_tag_foregrip`), `blender_panel` (`ir`/`vzoom`/`acog_` UI entries + `att_grip` auto-visibility), `blender_build` (reload-empty fallback), and `mag=None` on LMGs matching stock `lsat_mp` (keeps `tag_clip` and child belt/lid bones inside gun models). Unified preview saved to `tools/MW3Port/work\lmgs_preview.blend`.
- In-game fixes verified & finalized (2026-11-21 user-confirmed): MK46 world LOD per-slot material mapping (body `mc/mtl_t6_wpn_lmg_mk46_mw3` vs bullet `mg_bullet`), MK46 `optic_shift` Z `-0.08` & `world_shift` Z `-0.20`, MK46 `sight_lift`/`rear_sight_lift` (`tag_sight_rear` on `j_ammo_cover`), cleared stock `altRaiseAnim`/`altDropAnim` on `mw3_<g>_mp` across all 5 LMGs to fix PKP dualoptic high-to-low LSAT putaway twist, centered SA80 `ir` (`optic_extra={'ir': (-1.0, 0.0, 0.0)}`), and shifted `dualband_mount` (`viewModelAddOffset*`/`worldModelAddOffset*`) cleanly in `attachments.py`.
- Installed combined 5-LMG mod `mp_mw3_lmgs` (`collections.json`, `mod.ff` 2371264 B + `mod.iwd` 13221282 B + 5 `.sabl`); removed the 5 standalone LMG mod directories from `<BO2_GAME>/storage/t6/mods/` per user request.

## 2026-11-21 MW3Port SMGs wrap-up (PM-9 / P90 / PP90M1 + mp_mw3_smgs)

- Marked 9 rifles (M4A1 / AK-47 / G36C / CM901 / FAD / M16A4 / SCAR-L / Type 95 / MK14) as finalized in `CLAUDE.md` and `guns_status.md`.
- Ported remaining 3 MW3 SMGs (`pm9` key 1, `p90` key 12, `pp90m1` key 85) in `tools/MW3Port/smg_drafts\` + `smg_guns.py`, and built 6-SMG collection `mp_mw3_smgs` in `tools/WeaponForge/collections.json`.
- Fixes applied & verified in-game: colored `_big` menu icons decoded from IWI v8 `fmt=1` (300x152 BGRA8888), added missing `adsUpAnim`/`adsDownAnim` in `anims`, cleared `class_custom_smg` (col 11) across all 6 SMGs so Class 2 default MP7 stays intact, cleared `attachWorldModel7`/`worldClipModel` on P90 (no world mag), added `hide_rail_without_optic` for PP90M1 `tag_rail`, and tuned all 6 SMGs' `sprint_loop` to 9/10 speed (27 fps). Key `>= 79` loadout reset resolved via Lua override in another session. Case: `cases\pm9_p90_pp90m1.md`.

## 2026-11-21 Project cleanup (stage 0)

- User decisions:
  - Cordis Die 5-char mod: KEEP (documented in inventory).
  - Early runtime-physics test mod and PhysForge ("real runtime physics", DLL hook) = failed research, archived locally
    (experimental sources kept outside the repo).
  - `<BO2_GAME>/bin4047/faultrep.dll` swapped from the PhysForge build back to pure PoolExpand
    (`plugins/PoolExpand\release\faultrep.dll`, md5 ddd2ff44...). Not yet re-tested in game.
  - Caches and crashdumps: delete.
- Deleted: `crashdumps\*` (11 files, ~970 MB); `<BO2_GAME>/bin4047/faultrep.dll.bak17` (identical to the PhysForge DLL).
- Deleted regenerable caches, 5.79 GB (list: survey `cache_plan.md` section 2a, plus the items below):
  - `tools/CharForge/work\_merged_*` (16), `_hitbox_stock_cache.json`, `_phys_bake`, `_phys_cache\*`, `_stock_xanim`
  - `tools/WeaponForge/build\{raw,zone_out,zone_source,_merge_src}`, `tools/WeaponForge/preview`
  - `tools/MW3Port/build\*` (16 guns), `tools/MW3Port/work\*\attach_preview.json`, `world_preview.json`, `_mw3_common_dec.bin`
  - `tools/BaishaM27/build`, `tools/BaiShaZouMing/build`, `tools/QxsqDM/build`, `tools/AnimForge/build_standalone`
  - `tools/CardTest/work*`, every `Camo*\build*`
  - local card/preview render caches, all `__pycache__`
- KEPT on purpose (not caches): `tools/CharForge/work\<character>` packages (WeaponForge merge reads them),
  `tools/MW3Port/work\<gun>\` (Blender exports, base\), `tools/BaishaM27/work`, `tools/QxsqDM/work` (geom json),
  `tools/AnimForge/work\packs*`, local point cache (used by `qxsq_deathmachine.blend`),
  `tools/WeaponForge/build\*.json`, `tools/WeaponForge/vanilla`, `ref_cache.txt`, `Camo*\preview\classes*`.
- Side effects: `tools/BaiShaZouMing/demo_export.py` needs `build\raw` -> run its build.py before the next Blender demo.
  `girl_preview.py` will re-render everything (~10 min) on its next run.

## 2026-11-21 Stage 1 docs restructure

- CLAUDE.md 207 KB -> ~15 KB index; content moved into skills / READMEs. Old full text + migration maps: `archived locally`.
- Wrap-up: `migration/verify.py` now skips local archive dirs; 0 control-char files, 11 "missing" facts all false positives
  (documented under other wording); added `transfer(hand_delta=True)` to the MW3Port skill. Thermal memory updated
  (stock `mtl_c_usa_secserv_sam_head_thermal`, `CHARFORGE_THERMAL`); sub-agent delegation notes consolidated in `CLAUDE.md`. `tools/WeaponForge/使用说明.txt`: two `\a` in `packs\<名字>\anim.json` had become BEL (0x07), fixed.

## 2026-11-21 Stage 2 tool paths

- New `tools/paths.py` (GAME / TOOLS / OAT / MODS / MATERIAL / CAMO_SHARED / MW3_REF / BLENDER ...; externals
  overridable by `BO2_*` env vars).
- Moved build inputs into the repo from local reference storage: `tools/Camo/shared/` (dxt.py, 48 camo json,
  gold material, 2 normals, shared dds, mp tables) and `tools/MW3Port/ref\` (hk416 ref materials / xmodel json / 10 glTF,
  2 ACR iwi, mw3_weapons_full.json). Only files the builds open (audit-hook trace of a baseline build) + whole small
  dirs: ~1980 files, 22 MB instead of ~650 MB.
- Repointed (delegated to a sub-agent, snapshot-checked): 4 Camo build.py, MW3Port build_mod /
  hud_icons / bo2_only / attach_preview + 11 smg_drafts, Blender path in charforge / faction_sheet / girl_preview,
  `skin_extract.py` OUT -> local extracted skins dir. Project-root literals (~60) and duplicated helpers: not touched (stage 5).
- Acceptance: blackgold, M4A1 (`build_mod --gun m4`), BaishaM27 std built twice before and once after, no --install:
  mod.ff / .sabl byte-identical, mod.iwd identical per entry (zip timestamps differ even between two baseline runs);
  0 external legacy-dir reads after the change. Smoke builds OK: bluewhite, redwhite, whitegold, acr, mk14, rpg.
- `tools/MW3Port/install_all.py` GUNS was missing scar / type95 / mk14 -> added (needed to install their select-fire build).

## 2026-11-21 Stage 3 archives out of <BO2_GAME>/storage/t6/mods

- Moved (not deleted, same drive, sizes checked) to `archived locally` (README inside):
  `mp_mw3_rifles.zip` (= installed, duplicate), `mp_blackgold.rar` and an early char-mod `.rar` (mod files = installed, old
  player data), `mp_weaponforge.rar` (only copy of the 2026-11-08 build). <BO2_GAME>/storage/t6/mods now holds mod folders only.

## 2026-11-21 Stage 4 backups

- Scan: 70 backup files (not counting local archives / zone / local source assets), 216 MB, 10 different suffixes; most `.bak17` were old
  versions of our own files, not stock originals.
- Moved (game closed, sizes checked, 0 failures): 14 old mod builds (205.7 MB) -> `archived locally`
  (mp_weaponforge 11-15 build, cardtest, acr nosnd, m320 v1, BaiShaZouMing single-mag = fallback for the untested
  dual-mag, dg56 pre-GL); 52 tool / script / state backups (9.9 MB) -> `archived locally` (mirrors
  project paths), incl. `<BO2_GAME>/bin4047/poolexpand.ini.bak17` (identical to live). READMEs in both.
- Kept in place: `bots.gsc.bak17` (Bot Warfare original), `privategamelobby_project.lua.bak17` (pack original);
  legacy delegation dir left for stage 5.
- New backup rule in CLAUDE.md §5 (`.bak17` = non-own originals only; own tools `.bak_<MMDD>` then archive;
  old mod builds go to `archived locally`).

## 2026-11-21 Stage 5 tools structure (delegated to a sub-agent, verified)

- Retired -> `archived locally`: ScopeRing (DDS = tools/WeaponForge/scope\images), weaponmod_lab,
  gatling_blender (superseded by QxsqDM), legacy delegation scripts (superseded by sub-agent workflow). Top-level __pycache__ deleted.
- Camo layout: CamoShared / CamoBlackGold / CamoBlueWhite / CamoRedWhite / CamoWhiteGold -> `tools/Camo\{shared,
  blackgold,bluewhite,redwhite,whitegold}`; CamoRedWhite\dump_xmodel + dump_models -> `tools/Camo/shared\gun_models\`.
  paths.py: CAMO, CAMO_SHARED (= tools/Camo/shared), CAMO_GUN_MODELS. Build logic untouched (merging the 4 build.py /
  the 3-4 copies of the Blender tools is deferred: do it when the next camo is made).
- Project-root literals replaced (~70 files): normal tools use `paths.GAME/TOOLS/...`; scripts run inside Blender
  derive GAME from `__file__`, env `BO2_GAME`, else the old literal as last fallback (26 such fallbacks kept on
  purpose; 11 more literals are comments / generated-report text).
- 5 .blend files: image paths are relative (`//..`) and broke with the extra folder level -> remapped and saved;
  originals `<name>.blend.bak_1121` next to them (archive after the user has opened them once). All images resolve
  except 2 bullet textures in redwhite_ars and 2 knife textures (never existed in the dump).
- Acceptance: file manifest before/after (2580 files / 326.1 MB, 4 retired dirs identical); 6 builds (4 camos, M4A1,
  BaishaM27) byte-identical to the pre-move baseline with PYTHONHASHSEED=0 -- bluewhite / redwhite mod.ff otherwise
  differ run to run (set ordering), unrelated to this change; headless class_row.py render OK; 170 tool scripts
  compile; smg_guns imports.

# Pre-cleanup history (moved out of CLAUDE.md, grouped by domain)

---

# [core]

## 2026-11-21
- Zoom (variable zoom) scope extension in `scopepack.py`: HAMR/LSAT/MK48/QBB95 use `scope_overlay_specter`, crossbow `vzoom`; `ZOOM_HOSTS`, new `specter` material, width/height 1920x480, 55 au / 7 material sets (IR au included or the square image stretches 4x). Build passed, not installed (game was open), untested.
- `bots_dummy.gsc` and `dummy_weapon` notes consolidated into `tools/BOTS.md`.
- `<BO2_GAME>/bin4047/faultrep.dll` swapped back from PhysForge to pure PoolExpand (md5 ddd2ff44...); not re-tested in game. PoolExpand STATUS.md corrected (no `<BO2_GAME>/games/faultrep.dll`).

## 2026-11-19
- Dummy bots: `dummy_weapon mp_acr_mw3` etc. gave empty hands (invalid asset name; merged zone was fine). `bots_dummy_resolve_weapon` now accepts asset name, name without `_mp`, and WeaponForge mod name; verifies with `getcurrentweapon()` (3 s). `dummy_weapon` became "spawn one dummy now"; placing logic in `bots_dummy_place_row()`.
- First version used `getsubstr` for the `_mp` suffix -> `acr_mp_mp` (third param is end index). Switched to `strtok`. Untested after the fix.

## 2026-11-18
- `modpreview.py`: mod page classifies mods by menu icons in `mod.iwd` (weapon mod / camo mod / external), preview in side panel; cold scan 0.60 s, 19 candidates, 14 with preview.
- Weapon-mod merge completion in `modpack.py`: statstable 3-way merge (ACR in vanilla empty row 33), `mod.str` merge by REFERENCE, `.sabl` copy to mod root + `sound\`. ACR+blackgold 4.8 s, ACR+MP7 two banks.

## 2026-11-14
- Scavenger tweaks (GL ammo, explosive-kill drop): user tested both OK; `startAmmo` 2->3 needed (maxAmmo alone gave 1+1). Pitfall `getdvarfloatdefault` is GSC not builtin (Unresolved external) -> `wf_scav_clip_multiplier()`.
- External mod asset merge (`modpack.py`, `merge_mods`): offline verified (qxsq_dm roundtrip zero diff, 16 textures byte-identical).
- PoolExpand: user tested vertigo / frostbite / takeoff / nightclub / slums / raid, full match + map change, multiteam TDM - all OK, x2 enough. Material guard now Com_Errors cleanly above 9984.
- Cleanup: deleted `crashdumps\`, `__pycache__`, `GPUCache`, extracted installers in `_downloads`, mod files of `mp_thermaltest` / `phystest` / `alphatest` / `shouldertest` / `dualmagtest` / early char test mod (folders + player data kept), all `*.bak_*` (only `*.bak17` kept).

## 2026-11-13
- PoolExpand real cause found (material pool 4992 AND static `g_materialTable[4992]` at 0x35A9380 overrun, count 5080 at crash); P0-P6 patch set via DLL proxy `<BO2_GAME>/bin4047/faultrep.dll`. `mp_weaponforge` (30 chars) enters `mp_village`. 4 failed attempts with pool-only expansion.
- Writing path: r4047 has no usable plugin system; proxy only works in `<BO2_GAME>/bin4047/` (tested `<BO2_GAME>/games/`, `Plugins\`, `storage\t6\plugins\`, `%LOCALAPPDATA%\Plutonium\plugins` - all inert). Stray DLL copies removed from non-active folders.
- User agreed to outbound firewall block rules for `<BO2_GAME>/bin4047` exes and `<BO2_GAME>/games/t6mp.exe` (execution unconfirmed).

## 2026-11-12
- Module page rewritten as one unified list + side panel (spacebar/single click toggle, character collections, partial `k/n` state). Untested.
- mp_cardtest: WeaponForge card/emblem merge (`cardpack.py`); emblem moved to GEAR icons (`em_weapon_*`, 38 slots, max 32 layers); mp_cardtest parent row with `cardtest_cfg()`. All offline-verified only. User rule: emblem editor has 32 layers, prefer GEAR icons.
- Scope thin ring (`scopepack.py`): 4 sniper materials + vzoom + envg_ir, 3840x960 DXT5, 0.98 screen height ring. Offline build passed, untested.
- Android T6Requiem: image pool 5376 hit with mp_weaponforge on mp_la (338 images). Patch v1 (`s_grow` only) broke UI (2741 "image missing"); v2 (22 GOT reads -> `DB_XAssetPool[8]`, loops doubled, 92 bytes) user-tested OK. `localization_mp.txt` pitfall. Mod switching needs manual app restart. Lobby 17-bot menu + Requiem MODS button coexist.

## 2026-11-11
- mp_cardtest: calling card (Hexed = `emblem_bg_default`) 512x128 tested OK, later mirrored version OK. Emblem 3-layer mask puzzle OK; full-colour `em_circle02_full` experiment: alpha works, colour does not -> one layer one colour.

## 2026-11-10
- Dummy bots: appearance follows weapon class via `_teams::set_player_model`; `dummy_units`; class-change watcher in `bots_dummy_life`. User tested OK.

## 2026-11-07
- WeaponForge two-page UI + module management tested OK. Dummy `dummy_lineup` added (untested). `bots_17` clears `bots_manage_add` each map start (untested). Tool install (gsc-tool 1.6.2, OAT 0.34.0). Original header of CLAUDE.md "facts as of 2026-11-07".

---

# [player]

# player_history.md  (CharForge / character mods; newest first)

## 2026-11-21
- Docs migration: tools/CharForge/character sections moved to `skills/bo2-player-model/` (`reference/`, `cases/`). Early physics test mod + PhysForge archived locally. Cordis Die 5-char pack documented (no recorded test result).

## 2026-11-20
- Swimsuit-themed 5-char pack B user-tested OK. Blender fixes before game: char B `drop` of two arm ribbons (246 faces), char A/E `wrap`; char E back white plate left rigid (user: leave).
- CharPose Blender demo panel added (`research\charpanel\`: `prep.py`, `charpanel.py`); user rule: demo every new character in Blender before game tests.

## 2026-11-14
- Cleanup: deleted mod files of `mp_thermaltest` / `phystest` / `alphatest` / `shouldertest` / `dualmagtest` / early char test mod (folders + player data kept).

## 2026-11-13
- Thermal settled (user tested 3 diagnostics): stock `mtl_c_usa_secserv_sam_head_thermal` reference; white = glaring, own = works, char techset = hair/clothes cool but glasses not lit.
- Onsen 5-char pack user-tested OK (`suit60` towels, `wrap` + `push`, `--uv1`, `lod_keep` for char D, `thumb_slim`/`thumb_in`/`vh_arm_thick`).
- SEALS 5-char pack (chars A–E incl. lv2 forms) + wedding 5-char pack (FBI only, rings added) user-tested OK. New keys `drop`, `hand_scale`. Char E: self-extracted game mesh abandoned (claw gloves 30% thicker, tail crystal texture, puffy sleeves) -> community PMX + game `body00_d`/`face01_d`.
- Blender MCP installed by user; preview-in-Blender-first workflow.

## 2026-11-12
- Char lv2 FX v1->v4 (baked unlit VFX): v1 too dim/translucent (alpha x noise, mean 0.26); v2 `--alpha curve`, `--white 0.05`, glow A/B 2/4 (user: 4 still dim, skirt like striped towel); v3 UV distortion + `--alpha soft`, glow 6/8 (user: good but skirt top too white); white-mix/exposure added; v4 all parts `--white 0.05 --white-mix 0.45 --exposure 0.4`, glow 8: user "very good". Cat ears = Niagara mesh particles (inner-layer transform reused for outer). Dynamic (flowing) version researched, user: not now.
- Swimsuit-themed pack A round 1 (char A skirt clipping, char B hair LOD1/LOD3 gaps & thigh distortion) -> `body_explicit_map` `ThighTwist`, `lod_keep`, `wrap`; user: fine. Swimsuit-themed pack A final 9.8 MB + 21.3 MB.
- Face-matrix borrow bug (skin variant forehead through bangs): matrix `0.95371` -> `0.95967`; later ICP-derived `0.96029` for that 3-variant group; preview cache pitfall found (old renders kept).
- Burst/mesh-replace mechanism discovered (DT_MeshReplaceConfig); census of 41 rows (25 meshes: 12 lv2, 13 burst); burst prop meshes live under `Props/Girl/..._prop02`.
- User: default no physics, more bones for the character (`feedback-physics-default-hair-only`); default skeleton compromise 0.6/0.5/1/1 + 1.2/1.15 (exception: small-body character).
- Cordis Die 5-char configs built 11-12 23:20~23:38 (`mod.ff` later 11-13 20:28).
- `mp_cardtest` / 5-PMX test pack etc. unaffected.

## 2026-11-11
- `joint_fix` implemented + tested (`mp_jointtest` v2: "very good"). v1 (h 1.5/1.25, edge fade) user-tested: knee ok, thigh lower/middle bump, elbow concave; v2 h 2.0 no edge fade fixed it. Test rule: two-version A/B joint comparison.
- Qipao 5-char pack rounds 1-4 (back skirt on `back_low`; stole `move`; char A thigh/skirt `wrap`; two-step list `wrap`; `two_sided` for `TwoSided` materials) -> all normal. No-physics decision (physics version crashed: animation track overflow).
- AppearID rule fixed names (7 + 6 rows swapped, verified from local extraction data).
- t6ff.py 0x80000 buffer boundary fix (counts from file start; 191 stock zones parse; 50 mod.ff round-trip identical).
- Card mod test `mp_cardtest` unrelated (not mine).

## 2026-11-10
- Shoulder plan B offline test + `skeleton.shoulder_bone`/`arm_bone` + `mp_shouldertest`: C acceptable, A rejected. Found noodle arms/knees, thin first-person wrists: ForeTwist map fix (wrist verified OK by user), knee bulge rule insufficient; user paused.
- lv3 outfits extracted (4).

## 2026-11-09
- Build speed-up: parallel Salsa20 (~20 MB/s), `hitbox.patch_many`, stock hitbox cache, phys cache (10-char merged build 15 min -> 33 s; single ~20 s; long-skirt physics char 110 -> 17 s).
- Long-skirt physics char (chains A/D/G + `prune_face`); floor constraint after skirt-through-floor; final user-tested OK.
- Cards (58) and skins (132) extracted locally and verified; per-girl previews (22 images); skeleton comparison report. Face file name exception (`*_face01_skin`).
- User: lv2 fx parts excluded for now (later superseded by fxbake); default physics = long hair only (superseded 11-12).

## 2026-11-08
- Wedding five (FBI), single-char test mod, `skeleton.legs`, `bone_rules` `match`, `wrap` `keep`, back-skirt physics; alternate `body00_d` skin mapping; alpha blend/test (`mp_alphatest` tests); lv2 veil/ornament game extraction; dorm outfits (22 characters); `SnowExtract` `raw` command; physics first user-tested formal version (braid + side lock).
- Physics research rounds: phystest rounds 1-3 (same-name pb_* override works; animation-track blending; cached bake tests).

## 2026-11-07
- First builds: baseline PMX char A (SEALS), physics char B (PMC), skeleton tweak (shoulder mesh-only after left hand 4 in off), classes + `install-merged`, 5-PMX test pack, community PMX re-do.
- Skill first written; community PMX versions for 3 alternate skins (differing from official skin versions).

---

# [camo]

## 2026-11-16
- 白金 mp_whitegold: v1.0 (col 237 + spc 96/250) 用户实测过亮像自发光 -> v1.1 (col均值213, spc 52/236) 通过; sand v1.2 通过; pearl v1.2 过于明显 -> v1.3 (均值200,幅度13.5,±30) 未实测; calacatta 放弃。
- 黑金 mp_blackgold + 3 变种 v1.1 全部实测通过; FN57 错乱真因 = 黄金槽第2层 useColorMap=true; 推翻红白"只吃层0"。红白 mp_redwhite 重做 v1.3 (未实测)。
- 定稿分区表 partitions.json 建立 (黑金 v1.1); 白金首个直读。
## 2026-11-15
- 蓝白 mp_bluewhite 一次过, 用户「完美」(槽9, Elite Member)。红白 v1.0 -> v1.1 (亮绯红"像红宝石" -> 烤红) -> v1.2 (FN57/SCAR-H/Ballista 手工分区; FN57 结论后被推翻)。
- 交付规范: 每个迷彩按枪种出9张效果图 (class_row.py)。
- 缩略图色块取舍: 用户选保留第一版 (蓝白)。
## 2026-11-14
- mp_gold115 (115 B层黄金) 用户「挺棒」; mp_ivoryPap A层过验收, B层纯黑保持。
- 迷彩选单新增选项研究: 只能加1个 (18格/47项上限); 成品 mp_camokcs_u0 验收; 随后 mp_camokcs* 测试 mod 文件被清理 (2026-11-21 核对已不在)。
- Weaponized 115 流程跑通, 材质型 15 槽中 4/9/13 空槽发现。

---

# [wskin]

## 2026-11-21
- BaiShaZouMing_mp (mp_BaiShaZouMing): built, read back OK; display name changed to "Sonata in Veil" (statstable key 12); dual magazine (tag_clip_full, retarget opt dual_mag, make_dual.py); optics check in Blender: 7 aim points centred, Hybrid clamp clips handguard 0.24 in / side clamps ~0.1 in, user decided to keep as is; Blender demo panel. Not tested in game.
- Docs migration: new skill bo2-weapon-model-swap (+cases), bo2-weapon-anim cases m16_hk416 / dg56_type25.

## 2026-11-16
- mp_bszm_m27 (self-sight) tested "no problems"; added icons + red-dot variant mp_bszm_m27_rds, tested "very good" -> final. ADS reworked (make_ads.py, tag_torso end pose) instead of lowering the sight 0.11 in.

## 2026-11-14
- Death machine skin mp_qxsq_dm built+installed, tested "extremely good". Round 1 feedback: muzzle segment looked transparent/face-flipped (riot-shield glass template) -> opaque double-sided body material, fixed.
- Side handle found to be a hinged swing arm (j_handle1 rotates about Z: 0/15/67 deg); v1 lengthened bracket separated from the gun at 67 deg -> fixed hinge mount dm_hinge_mount. Rear grip flipped 180 deg (user suggestion). Handle rig mapping, barrel to j_barrel, tag_flash moved.
- Kill-streak icons (4 images) replaced, tested OK.
- dg56_type95 pack (Type 25): built, Blender preview fixes (palm_on_base, carry_push), installed as stand-alone mp_dg56_type25; user test "mostly OK, first raise too fast" -> firstRaiseTime 1.0 -> 1.667, grip combos back to 1; added GL sprint (3) + GL reload (4) anims (mp_dg56_type25 now 23 anims); mp_weaponforge still v1 without GL. User declared this mod round finished.

## 2026-11-08
- m16_hk416: sprint_out `times` removed (sprintOutTime back to stock 0.2 s), mp_weaponforge reinstalled, untested.

## 2026-11-07
- m16_hk416 pack tested in three rounds, final all OK.

---

# [mw3]

# mw3 history (newest first)

## 2026-11-21
- SCAR-L / Type 95 / MK14 ported (keys 51/52/69), merged into mp_mw3_rifles (10 rifles); sf (select-fire) attachment added for Type 95 / MK14 via attachments.py cfg['sf_override'] (built, not installed, game was running).

## 2026-11-20
- Rename to mw3_<name>_mp (rename_to_mw3.py); mp_mw3_rifles collection (7 then 10); WeaponForge collection row; hud_icons.py (MW3 gray HUD icons, 13 guns); sprint_loop slow 1.5 / sprintLoopTime 0.869 for all rifles+SMG.
- M4A1, AK-47, G36C, CM901, FAD, M16A4 ported. M4A1 optic ADS too high: cause = stale edited.json after optic_shift change -> rule. AK select-fire anim played putaway: root cause = stock au altDropAnim putaway overriding sf au; fixed in attachments.py, user confirmed (AK). ACR/M4 rebuilt.
- CM901 sight_lift tried, rolled back (user: stock bases are fine).
- MW3 value cross-check vs two Chinese guides: data OK.
- MW3 weapon list (156 weapondefs; 50 slots) compiled via sub-agent.

## 2026-11-19
- MP5 / UMP45 ported, tested OK; Blender demo panel tested OK.
- M320 ported, tested OK; then damage 135 / ammo 1+3 / sprint-loop change (untested).
- SMAW + RPG-7 ported; launchers tested: sprint loop doubled speed -> loop-only slowdown; RPG fps 24 discovered.

## 2026-11-18
- ACR ported (all tested OK), MP7 ported (tested OK; naming collision with stock MP7 found and fixed); sound bank + numSamples extractor bug; fx via GrayWolf; BO2-only crawl anims; assets moved to local IW5 assets; silencer au sound/flash not effective on mod weapons.

## 2026-11-28
- 铁瞄对齐：MP7 / PP90M1 / 沙鹰开镜把前准星尖与照门翼顶同时放到屏幕中心线（apply_ads_fix.py，见 skill cases\ads_alignment.md），已重建 mp_mw3_smgs / mp_mw3_pistols / mp_mw3_weapons_lite / mp_weaponforge，用户实测正常。
- 透明 Prestige Master 图标（PrestigeClear）合并进 mp_weaponforge；Qipao 5-char pack 角色 A（突击）与角色 B（狙击）职业对调。
- 2026-11-29 19:14 tvjavelin.gsc: scr_tvjavelin_debug default 1 -> 0 (println debug lines showed bottom-left in game). Installed (md5 ed0882f4...), installer MW3Lite_20261129 rebuilt with it. Untested in game.
- 2026-11-29 tvjavelin.gsc: scr_tvjavelin_speed default 1400 -> 600 (MW3 projectileSpeed, user choice). Installed (md5 b919d4e8...), readme + installer rebuilt. Untested in game.
- 2026-11-29 tvjavelin.gsc: flying model now Hellstorm missile projectile_sa6_missile_desert_mp (common_mp, always loaded); dvar scr_tvjavelin_model switches back. Impact is still a bullettrace ray, model has no collision role. Installed (md5 4af77ec9...), readme + installer rebuilt. Untested in game.
- 2026-11-29 tvjavelin.gsc: correction - user wanted Lodestar (北极星 = remote_mortar), not Hellstorm. Default model now projectile_sidewinder_missile (remote_mortar_missile_mp projectileModel, common_mp). Installer rebuilt. Untested in game.
- 2026-11-29 tvjavelin.gsc: Lodestar trail fx (weapon/remote_mortar/fx_rmt_mortar_trail via loadfx, playfxontag on a linked tag_origin carrier; dvar scr_tvjavelin_trail, none = off). Bug fix: detonate click also fired the player's weapon (hold 2 has no freezecontrols) -> allowattack(0) during flight, restored after the fire button is released (<=2 s). Installed, installer rebuilt. Untested in game.
- 2026-11-29 tvjavelin.gsc: allowattack(0) had no effect in game (empty javelin auto-switched to the primary, which fired on the detonate click). Now disableweaponfire + per-tick switchtoweaponimmediate back to javelinmw3_mp during flight; after release enableweaponfire and switch to a primary with ammo if the javelin is empty. Trail: carrier 60 units behind (scr_tvjavelin_trailback), setinvisibletoplayer(owner) in nose view (trail was in the camera). Installed, installer rebuilt. Untested in game.
- 2026-11-29 tvjavelin.gsc: disableweaponfire/enableweaponfire are ZM-only -> MP map load error 'Unresolved external'. Replaced: park the javelin reserve (setweaponammostock 0) during flight so a click is a dry fire, restore after; hold loop uses switchtoweapon (switchtoweaponimmediate has no MP stock use). Installed (md5 3d5acac4...), installer rebuilt. Untested in game.
- 2026-11-29 tvjavelin.gsc final (md5 3d5acac4...): user tested in game, all OK - speed 600, Lodestar model + trail (hidden from owner), no debug lines, no body fire on detonate, javelin held during flight, reserve restored. Proto backups -> archived locally

## 2026-12-01 Lingerie-themed 5-character pack (Cordis Die)
- Configs for lingerie 5-char pack drafted by sub-agent (build check verified under Python 3.10 with PIL); Blender CharPose 8-pose check, `foot_lift`, short-body char A height (original proportions + `scale` 3.0), tail -> `j_hip_le`, char B ribbons split `pelvis` / `j_hip`.
- `install-merged` for lingerie pack (`mod.ff` 8.9 MB + iwd 21.4 MB), `gsc_check` OK. Experiments archived locally. Untested in game.
- 2026-12-01 user: keep char A tail rigid on `pelvis` (sticks up when prone), not following the leg -> `bone_rules` `Bone_pd_b_(0[6-9]|01[0-3]|14)` -> `pelvis`, reinstalled; v1 build archived locally. Untested in game.
- 2026-12-01 Lingerie 5-char pack: user tested in game, all OK (tail-on-pelvis build) -> finalized.
- 2026-12-01 Blender previews were missing for the gown and lingerie 5-char packs: `blender_preview.py --force` rendered all 10, checked. SKILL.md bo2-player-model step 6b: blender_preview.py is now a required step for every new / rebuilt character (user rule).

## 2026-12-03
- BaiShaZouMing statstable key 12 -> 130 (12 is mw3 P90 in MW3Port p90_build; the WeaponForge three-way merge by key would overwrite one of them). Rebuilt + installed mp_BaiShaZouMing (player data kept, old mod.* archived locally). Not tested in game; mp_weaponforge needs a WF rebuild to pick it up.

## 2026-12-03 mp_weaponforge one-click installer
- tools/Release/make_weaponforge_installer.py -> tools/Release/WeaponForge_20261203/WeaponForge_一键安装.exe (401 MB SFX, only current mp_weaponforge). Contains mod files, PoolExpand, checkclasses/class.lua/privategamelobby lua, scripts: charforge, weaponforge_sprint, scav_tweak, weaponforge_dwvariant, give_weapon, tvjavelin, charface (faces), bots/bots_17/bots_melee (17 bots). Excludes hud_toggle, bots_dummy, omnimovement.dll and all player data. Templates in tools/Release/wf_templates. Not tested on a clean machine.

## 2026-12-03 MW3Lite repack (v2.2)
- tools/Release/MW3Lite_20261203: rebuilt from installed mp_mw3_weapons_lite (12-02 23:31 build with silencer fix via OAT 0.34.1) + give_weapon.gsc (silencer default). Readme gets v2.2 notes. Not tested on a clean machine.
## 2026-12-05 r5369 migration phase 0/1 DONE (not game-tested):
- backup: archived locally (README inside)
- r5369 `%LOCALAPPDATA%\Plutonium\<BO2_GAME>/storage/t6/mods` is now a junction -> `<BO2_GAME>/storage/t6/mods` (old folder kept as `mods_pre_junction`; `mp_mapport_box`/`mp_maptest`/`mp_shipment*` copied into `<BO2_GAME>/storage/t6/mods`; ShepsNacht identical)
- raw\ui_mp: privategamelobby_project.lua, checkclasses.lua, class.lua (r5369 originals saved as .bak17)
- raw\scripts\mp: 9 scripts (bots_melee, charforge, charface, give_weapon, hud_toggle, scav_tweak, tvjavelin, weaponforge_dwvariant, weaponforge_sprint); ranked.gsc left as r5369 official
- Bot group staged in tools/r5369_staging\bots (new adapter draft); switch with bots_switch.ps1 on|off
## 2026-12-05 r5369: mp_weaponforge crashed at 0x00624D5F (weapon dedup tables [256] not relocated on r5369; image/material already 10752/9984 natively). Built plugins/PoolExpand/r5369_plugin (weaptables-only, 43 sites, md5 b87364a0...) and deployed to %LOCALAPPDATA%\Plutonium\plugins (old poolexpand.dll/ini archived locally). Not game-tested yet.
## 2026-12-05 r5369 TEST PASS: mp_weaponforge + poolexpand_wt plugin (43 sites patched, status active) enters mp_nuketown_2020, no checkerboard. weaplimit at map load: weapons=243/256 clip=317/4096 ammo=211/4096 sharedcap=18/4096 (WARN = weapons near 256; 13 slots left). listassetpool: image 10752 material 9984 xanim 10400 xmodel 2800 weapon 512.
## 2026-12-05 r5369: bot group (bots, new adapter draft, bots_17, bots_dummy) ENABLED in raw\scripts\mp via bots_switch.ps1 on; untested.
## 2026-12-05 r5369 TEST (user): bot group enabled -> 17 bots present, bots run and jump (new bots_adapter_pt6 draft works at basic level). Not yet tested: dummy_*, melee/prone/aim details, bots17_mix, lite.

## 2026-12-05 r5369 regression batch 2 (user-tested)
- Tested OK: dummy_lineup / dummy_kick, bot melee + prone/aim, bots17_mix, bots17_fill 0, weapons_lite enter map (no checkerboard), no script errors reported.
- poolexpand_wt.log: several map loads in one session, weapons peak 243/256, clip 317/4096, ammo 211, sharedcap 18; counters stable across reloads, no WARN beyond the 243 level notice.
- Still untested: save-file compatibility, face CSC override, give_weapon/tvjavelin/hud_toggle, class retention, char/camo spot checks.


## 2026-12-05 r5369 regression batch 3 (user-tested)
- Face expressions (_load.csc override) work on r5369.
- Save compat: copying r4047 mpStats + mpClassSets (<BO2_GAME>/storage/t6/mods/mp_<mod>\) into %LOCALAPPDATA%\Plutonium\storage\t6\players\mods\mp_<mod>\ works (level/unlocks/classes kept). Done for mp_weaponforge; helper tools/r5369_staging\save_compat.ps1 (apply/restore, r5369 originals archived locally). Game must be closed.
- give_weapon, tvjavelin, hud_toggle OK.
- Remaining: class retention screen spot check, char/camo/single-gun spot checks, then update paths.py / Release installers / CLAUDE.md / skills.


## 2026-12-05 path migration
- paths.py: added R5369 / R5369_RAW / R5369_PLAYERS_MODS / R5369_LOG. New r5369_sync.py pushes project scripts/mp + ui_mp to r5369 raw (skips bots*.gsc, ranked.gsc, .bak*, mainmenu.lua, and files where r5369 copy is newer, e.g. official scoreboard.lua). Dry run: 0 files differ.
- Mod build tools need no change (mods dir is a junction). Release installers left on r4047 layout (for other machines). CLAUDE.md section 1 updated.
- Not done: skills still mention r4047 in descriptions; r4047 retirement decision pending.
- Skills: 6 SKILL.md descriptions now say r5369 LAN (r4047 fallback); limits.md notes image/material pools native on r5369; face_research.md notes CSC override works on r5369. Dated research notes (silencer-research, acr.md, physics.md) left as history.

## 2026-12-06 omnimovement.dll 侧向冲刺修复（r5369，用户实测通过）
- 症状：全向冲刺插件（j@leetinservers）左右冲刺只有走路速度。
- 原因（t6mp.exe 反汇编）：①PM_GroundMove 0x9475a0 冲刺时 rightmove *= 写死常量 0xc22528（0.667f，dvar player_sprintStrafeSpeedScale 没被读）；②速度函数 0x943fb0 的后退 / 横移项乘 player_backSpeedScale / player_strafeSpeedScale（0x944002 / 0x94403b），插件改 dvar 的写入实际没生效。
- 修法：插件 dvar 回调末尾加代码洞（RVA 0x3880）：把 0xc22528 写成 1.0f，并把两处读 dvar 的 11 字节改成 `fld1; push eax; nop*8`。补丁脚本、原版、成品：`plugins/OmniMovementFix/`。原版备份 `%LOCALAPPDATA%\Plutonium\plugins\omnimovement.dll.bak17`。r5369 更新若改了 t6mp.exe 地址需重查。

## 2026-12-07 bot engine dvars (static RE, not in-game)
- Static RE (sub-agent + review): of 23 `bot_*` dvars set by bot_set_difficulty, 17 are never read by t6mp.exe (pointer scan: only the registration store). Live engine reads: bot_YawSpeed 0x0081F538, bot_MinFireTime 0x0056F157, bot_MaxFireTime 0x0056F147, bot_SprintDistance 0x0066975D, bot_AllowGrenades 0x0054D1CE (only via GSC throwgrenade). Read live, all bots in one SV_BotFrame loop -> GSC-only per-bot impossible; r5369 plugin hooking 4 call sites is feasible. Report: tools/BotEngineDiff/REPORT.md. Plugin not written.
- BotSkill plugin written + installed (plugins/botskill.dll + .ini; bots_17.gsc publishes bots17_diff_<slot>, synced to staging + r5369 raw, old copy bots_17.gsc.bak_1207). Redirects rel32 of 3 calls (0x0081F538 YawSpeed, 0x0056F147/0x0056F157 Max/MinFireTime). Build OK /W4, gsc_check OK, verify_static.py PASS (10 byte windows). NOT tested in game.
- 2026-12-07 BotSkill TEST PASS (user): per-bot turn speed / fire cadence difference clearly visible in game.

## 2026-12-07 calling card Hexed: research restarted (static recon, not in-game)
- Re-audited prior calling-card findings (r4047). Kept: trigger (2 bots OK, fill to 18 -> own card Hexed, no recovery). Rejected: timeout theory, setupPlayerEmblemServer path, "no Lua decompiler", t6_bot_card_probe.js (targets t6mpv43 + wrong address).
- Chain: nameplate.lua -> UIExpression.EmblemPlayerBackgroundMaterial (sub_8BECE0) -> sub_5DEE50(self ? -1 : controller, xuid) -> DW public-profile cache, card row at +0x5B0, flags&2 required else -1 -> emblem_bg_default.
- Cache type table 0x1020AE0: type 1 (public profile) = 18 slots x 0x5B8, LRU eviction, key (xuid, controller). Hypothesis: 18 slots = max players, self takes 2 keys -> eviction -> empty slot never refetched. Unverified. Plan + scripts: plugins/CallingCard/README.md.
- Stage A (sub-agent static RE + re-decompilation verification): flag 2 on a type-1 entry is set only if sub_523590 gets one of 4 emblem-render queue slots; renders need one of 18 emblem_slug targets (sub_7E9070), pending requests have no timeout, holders re-render before releasing. Model: cache churn (19-36 keys / 18 slots) + render-target exhaustion deadlock -> permanent Hexed. Enlarging the cache would make it worse. Next: read-only r5369 monitor plugin, then fix candidates C1-C3 (README section 7). Not tested in game.
- Stage B tool: read-only r5369 plugin plugins/CallingCard/r5369_cardmon (cardmon.dll + ini, logs type-1/2 cache slots, 4 render-queue entries, 18 emblem_slug in-use, updater frame to plugins/cardmon.log on change; precheck of 14 code operands + type table vs t6mp.exe). Built, verify_static.py PASS. Not installed, not tested in game.
- cardmon.dll + cardmon.ini installed to %LOCALAPPDATA%/Plutonium/plugins (md5 e7c3f997...). Awaiting in-game test.
- Stage B in-game test (r5369, fill to 18 bots): bug reproduced. cardmon log shows 19 keys (self c=-1, self c=0, 17 bots c=-1) for 18 type-1 slots; self entries live in low slots and get evicted repeatedly; a lookup on a missing key allocates an empty slot and returns -1 -> Hexed. Render queue never full (free=3), so the render deadlock model is NOT the cause. Lua streamed_image_timed_out is never fired (dead branch). Next: fix plugin C3 (normalize type-1 controller to -1) + C1. Log saved in plugins/CallingCard/test_logs/.
- Stage C fix plugin plugins/CallingCard/r5369_cardfix (cardfix.dll): redirects the 4 type-1 call sites of sub_6EB060 (0x425EC9/0x4B6A24/0x5DEEB8/0x6961D7) to a wrapper that reuses the controller -1 entry for the same xuid (one key per player, grace fallback 5 s), plus C1 (NOP jz at 0x5BF907). Byte-verified with rollback, module pinned. Built, verify_static.py PASS. Not installed, not tested in game.
- cardfix.dll + cardfix.ini installed to %LOCALAPPDATA%/Plutonium/plugins (md5 4b3a572a...), alongside cardmon. Awaiting in-game test.
- cardfix tested in game 2026-12-07: player cards correct (user confirmed). Log: 18 valid keys, no churn, redirect=7. Side finding: sub_5E05B0 memsets caches without dtor -> emblem_slug in-use flags leak after a match (vanilla bug, cards unaffected thanks to C1).
- New task 2026-12-07: bot calling cards -> random over all 117 weapons-page rows (user replaced them all via CardTest). Bot row today = clientNum % sub_5C08B0() in sub_5BF5C0 (deterministic). Stage BOT-A static RE delegated to a sub-agent (`check.py BOT` verifies patch bytes against exe). Plan in plugins/CallingCard/README.md section 10.
- BOT-A static RE passed (`check.py BOT`; re-verified window `0x5BF70C`, `sub_5C08B0` = background count, seeds `0x28E5FA4/0x28E5F48/0x28E5FA0`). cardfix gains bot_cards: 19-byte window -> call bot_row (per-match xorshift shuffle of ini rows, default 117 weapons + DLC flags 542-547 = 123). Built, verify_static PASS (verify_static.py was accidentally truncated by a failed edit and rewritten). Not installed, not tested.
- cardfix gains fix_slug_leak: sub_5E05B0 (called from Live init sub_4F35F0, also when returning to menu) memsets the profile caches without the slot dtor -> 18 emblem_slug targets leak, emblems never render again (vanilla bug). call _memset @0x5E05ED -> clear_pool (runs dtor sub_91A950 on every slot of pools that have one, then memset). Built, verify_static PASS.
- cardfix v2 (bot_cards + fix_slug_leak, md5 69e7b3a6...) installed; v1 archived archived locally. Not tested in game.
- cardfix v2 tested in game 2026-12-07: user confirms player cards, emblems and random bot cards all OK. Log: pool clear destructed 18 (t1) + 12 (t2) slots on return to menu, cardmon slugs back to 0 then 18 next match; two matches got different bot seeds (row 543 = dlc). Logs saved to plugins/CallingCard/test_logs/2026-12-07_cardfix_v2*.log. Full slugs (18/18 held) with 4 queued re-renders in an 18-player match is capacity, not a leak.
