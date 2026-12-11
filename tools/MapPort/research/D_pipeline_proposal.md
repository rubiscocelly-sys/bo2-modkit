# MW3 (IW5) to Black Ops 2 (T6) Multiplayer Map Porting Pipeline Proposal

This proposal synthesizes findings from Reports A, B, C, and E and the project constraints in `CLAUDE.md` (§1–5) into an actionable pipeline for porting a Call of Duty: Modern Warfare 3 (`IW5`) multiplayer map into Call of Duty: Black Ops 2 (`T6`) multiplayer on portable `Plutonium r4047` (`bin4047/`), with a minimal in-game Milestone 1 and a staged path to 17-bot MP support.

---

## Recommended pipeline

### Architectural Choice
1. **Override a stock BO2 MP map `.ff` inside `storage/t6/mods/mp_<name>/`** (the `zm_ShepsNacht v1.4` pattern: `mod.ff` + `<stock_map>.ff` + `<stock_map>_patch.ff`, plus `mod.iwd` if needed), rather than creating a standalone `usermaps/` + `mapstable.csv` + LUI menu entry (`tools/MapPort/README.md` §1 & §路线; `A_t6_mp_map_anatomy.md` §Nacht comparison; `C_toolchain_survey.md` §Plutonium map loading; `CLAUDE.md` §2).
2. **Offline geometry/glTF rebuild (`GrayWolf 0.13.0` → Python/Blender → `LJW-Dev/OpenAssetTools` BSP v2.0)** rather than direct `IW5 → T6` struct translation (`B_iw5_map_anatomy.md` §Struct differences verdict rejects direct struct conversion due to DX9→DX11 `GfxWorld` vertex/volume/SH divergence and `clipMap_t` PVS/`cbrush_t` changes) and rather than live-memory `Husky`/`C2M` (`C_toolchain_survey.md` §Geometry export & §Candidate pipelines Pipeline 3).
3. **Target & slot**: Start with **`mp_dome`** (`57.59 MB`, `1,112` images, `580` materials, `317` xmodels, `0` custom `weapon`/`tracer`/`menu`, `511` native `node_*` entities; `B_iw5_map_anatomy.md` §Map candidates, `E_bot_navigation.md` §Waypoint format) overriding a small BO2 MP slot such as **`mp_nuketown_2020.ff`** (`38,472,064` B) or **`mp_hijacked.ff`** (`28.89 MB`), explicitly avoiding `mp_village.ff` (BO2 Standoff name collision; `README.md` §4, `B_iw5_map_anatomy.md` §Map candidates).

### Step-by-Step Pipeline (MW3 `.ff` → BO2 Mod Folder)

| Step | Tool | Input | Output | Auto / Manual | Supporting Report Sections |
|---|---|---|---|---|---|
| **0. Client Fastfile Gate** | `bin4047/` (`Plutonium r4047`) launched by user | Existing `zm_ShepsNacht v1.4` or minimal `mp_nuketown_2020.ff` test mod in `storage/t6/mods/` | Confirmation of whether `r4047` loads unsigned replacement `.ff` files | **Manual** (user in-game launch) | `C_toolchain_survey.md` §Plutonium map loading & §Unconfirmed #1; `CLAUDE.md` §1, §5 |
| **1. Offline IW5 Map & Asset Extraction** | `<GRAYWOLF>/GrayWolf.exe` (`disk-export --game mw3 --type map --map-collision`) + `<OAT_341>/Unlinker.exe` | `<MW3_GAME>/zone/chinese/mp_<map>.ff` + `main/*.iwd` + `common_mp.ff` | World mesh `.glb` (UV1, `COLOR_0`, normals, sky skipped), `clipMap_t` brushes & terrain tris, static/dynamic model placements, `ComPrimaryLight`s, skybox image, decoded `MapEnts`; plus `Unlinker` dumps (`images/*.dds`, `materials/*.json`, `xmodel/*.json`, `model_export/*.glb`, `sun/*.sun`, `vision/*.vision`, `*.d3dbsp.ents`, `zone_source/*.zone`) | **Automatic** (CLI batch) | `B_iw5_map_anatomy.md` §Dump formats; `C_toolchain_survey.md` §Geometry export & §Candidate pipelines (Pipeline 1 Step 1) |
| **2. Geometry Split, Collision Prep & Blender Preview** | Python glTF processor + Blender (`blender`) | `GrayWolf` world `.glb`, collision brushes/tris, static `xmodel` transforms | `zone_raw/mp_<target>/BSP/map_gfx.glb` (nodes split `<= 65,535` verts/faces, triangulated `POSITION`/`NORMAL`/`TEXCOORD_0`/`COLOR_0`, material `extras`, `KHR_lights_punctual` with `extras.sunlight = true`, `extras.xmodel` nodes) + `BSP/map_col.glb` (`extras.model = "brush"` convex hulls / `"terrain"` tris) + Blender EEVEE render preview | **Semi-automatic** (Python split/transform; manual Blender inspection of scale, orientation, hulls) | `C_toolchain_survey.md` §OAT BSP (Input Formats, Collision Construction, Known Limits); `CLAUDE.md` §5 (Blender preview rule) |
| **3. Material, Image & XModel Porting** | Python converter (cf. `ShepFX/BO1-to-BO2-Porter` `build_materials.py`) + OAT `Linker.exe` | IW5 `materials/*.json`, `images/*.dds`, `xmodel/*.json` + `model_export/*.glb` | T6 `materials/*.json` (`lit`/`lit_alphatest`/`unlit` techniquesets), `images/*.dds`/`.iwi`, `xmodel/*.json` + meshes (`<= 32,767` verts/LOD), and external refs (`image,,`, `material,,`, `xmodel,,`) for stock T6 assets | **Semi-automatic** (batch conversion + manual shader/`LayerWeights` edge fixes) | `A_t6_mp_map_anatomy.md` §Asset inventory & §Nacht comparison; `B_iw5_map_anatomy.md` §Dump formats; `C_toolchain_survey.md` §Candidate pipelines; `CLAUDE.md` §3–4 |
| **4. Lighting Bake (`COLOR_0` / Lightgrid)** | Python baker (`bake_lighting.py` pattern or Blender bake) + optional IW5 `lmapCoord` reader / `GrayWolf` `IwMap.cpp` patch | IW5 lightmap DDS + `GfxWorldVertex.lmapCoord` (bytes `28..35`), or `GrayWolf` `COLOR_0` + `KHR_lights_punctual` lights | Baked vertex `COLOR_0` in `map_gfx.glb` + `ComWorld` primary lights + 32×32×64 `GfxLightGrid` via `LJW-Dev/OpenAssetTools` (`t6-lighting-calculation`); Milestone 2+ target adds real `*lightmap*`/`*reflection_probe*` DDS | **Semi-automatic** (scripted bake; manual sun/vision tuning) | `A_t6_mp_map_anatomy.md` §Nacht comparison; `B_iw5_map_anatomy.md` §Struct differences (`GfxWorld`); `C_toolchain_survey.md` §OAT BSP (Lighting & Lightmap Support) & §Geometry export |
| **5. `MapEnts`, Spawns, Objectives & Bot Nodes** | Python glTF entity injector | `mp_<map>.d3dbsp.ents` (decoded via `GrayWolf` / key map `1668`,`1669`,`1677`) + T6 gametype schemas | Entities inside `BSP/map_col.glb`: `worldspawn`, `mp_global_intermission`, `info_player_start`, 2× `minimap_corner`, T6 spawns (`mp_tdm_spawn*`, `mp_dm_spawn`, `mp_dom_spawn*`, etc.), objective triggers/brushmodels, and `node_pathnode` + `node_negotiation_begin`/`end` (`spawnflags "8388608"`, kept `<= ~1,200` nodes) | **Semi-automatic** (automated entity/node translation; manual check of objective brushmodel `*N` links & bounds) | `A_t6_mp_map_anatomy.md` §mapents; `B_iw5_map_anatomy.md` §Dump formats; `C_toolchain_survey.md` §OAT BSP (MP vs ZM Support) & §Bots and pathnodes; `E_bot_navigation.md` §Conversion options |
| **6. Scripts, Vision, Minimap & Loadscreen** | Python template generator + `_modtools/gsc_check.py` | T6 map script template (`mp_nuketown_2020.gsc`/`.csc` pattern), IW5 `vision`/`sun`, minimap/loadscreen DDS | `maps/mp/mp_<target>.gsc`, `_fx.gsc`, `_amb.gsc`, `clientscripts/mp/mp_<target>.csc`, `_fx.csc`, `_amb.csc` (ASCII comments, calling `maps\mp\_load::main()` & `setupminimap()`), `vision/mp_<target>.vision`, `compass_map_mp_<target>`, `loadscreen_mp_<target>` | **Semi-automatic** (`gsc_check.py` automated; scripting & compass calibration manual) | `A_t6_mp_map_anatomy.md` §Scripts & §Support assets; `C_toolchain_survey.md` §Plutonium map loading; `CLAUDE.md` §2 |
| **7. Link, Static Checks & Mod Staging** | `LJW-Dev/OpenAssetTools` v2.0 `Linker.exe` + `OAT 0.34.1 Unlinker.exe --list` + Python pool checker | `zone_source/mp_<target>.zone` (`>game,T6`, `>map,mp`, `>name,mp_<target>`), `_patch.zone`, `mod.zone` (`>name,mod`, `>iwd,mod`), `zone_raw/mp_<target>/` | `mp_<target>.ff`, `mp_<target>_patch.ff`, `mod.ff`, `mod.iwd`, `mod.json` (`description` < 120 chars) staged in `storage/t6/mods/mp_<target>/` (with game closed; prior `mod.*` archived to `_archive/`) | **Automatic** build/verify; **Manual** in-game test by user | `A_t6_mp_map_anatomy.md` §Asset inventory; `C_toolchain_survey.md` §OAT BSP (Minimal Project Layout); `CLAUDE.md` §2–5 |

---

## Milestone 1

### Goal
Prove end-to-end **custom BSP loading, rendering, collision, and player spawning** in BO2 MP on `bin4047/` (`Plutonium r4047`) with the smallest possible fastfile surface area, before porting 580 MW3 materials or 317 XModels.

### Scope (`mp_mapport_m1` overriding `mp_nuketown_2020.ff`)
1. **Prerequisite Gate (Milestone 0)**: Verify `bin4047/` loads an unsigned replacement `.ff` in `storage/t6/mods/` (e.g., booting `zm_ShepsNacht` or a minimal override) to confirm whether `r4047` permits unsigned map fastfiles or if `r5124+` is required (`C_toolchain_survey.md` §Plutonium map loading & §Unconfirmed #1).
2. **Smallest Test Map**:
   - **Stage 1a (Synthetic Box Room — recommended first build)**: A simple enclosed room (`~1024 × 1024 × 512` units) with 1–2 flat/grid materials (`lit` / `unlit`), **no baked lightmaps** (single `KHR_lights_punctual` directional sun with `extras.sunlight = true` + flat `COLOR_0`), **no custom XModels**, **no glass**, **no FX**, and **0 bots**.
   - **Stage 1b (First MW3 Shell — immediately after 1a passes)**: Unlit world-only geometry + `clipMap_t` collision from **`mp_courtyard_ss`** (`42.92 MB`, simplest MW3 map) or **`mp_dome`** (`57.59 MB`) with flat/placeholder vertex-colored materials, **no XModels/glass/FX/bots**, overriding **`mp_nuketown_2020.ff`**.
3. **Minimal Required Entities (`BSP/map_col.glb` → `MapEnts`)** (`A_t6_mp_map_anatomy.md` §mapents):
   - `worldspawn` (`1`), `mp_global_intermission` (`1`), `info_player_start` (`1`).
   - **2×** `script_origin` with `"targetname" "minimap_corner"` (required by `maps/mp/_compass.gsc::setupminimap()`).
   - **TDM + FFA spawn points only** (`mp_tdm_spawn`, `mp_tdm_spawn_allies_start`, `mp_tdm_spawn_axis_start`, `mp_dm_spawn`) — because `_spawnlogic.gsc` calls `abortlevel()` if 0 matching spawnpoints exist for the active gametype (`A_t6_mp_map_anatomy.md` §mapents).
   - **No** `node_pathnode` / **no** bots, **no** DOM/SD/CTF/KOTH objectives.
4. **Minimal Required Scripts & Packaging**:
   - `maps/mp/mp_nuketown_2020.gsc` (+ stub `_fx.gsc`, `_amb.gsc`) calling `maps\mp\_load::main()` and `maps\mp\_compass::setupminimap(...)`, and `clientscripts/mp/mp_nuketown_2020.csc` (+ stub `_fx.csc`, `_amb.csc`) calling `clientscripts\mp\_load::main()`.
   - Deploy `mod.ff`, `mod.iwd` (if any custom image is included), `mod.json`, `mp_nuketown_2020.ff`, and `mp_nuketown_2020_patch.ff` into `storage/t6/mods/mp_mapport_m1/` (separate from `mp_weaponforge` to preserve its save data; `CLAUDE.md` §2).

### Static Pre-Flight Checks (Before User Launches Game)
- `python _modtools/gsc_check.py` passes with 0 errors (`CLAUDE.md` §2, §5).
- `Unlinker.exe --list` on compiled `mp_nuketown_2020.ff` shows all 6 BSP core assets (`gfxworld`, `clipmap`, `comworld`, `gameworldmp`, `mapents`, `skinnedverts`) named `maps/mp/mp_nuketown_2020.d3dbsp` / `skinnedverts` (`A_t6_mp_map_anatomy.md` §Asset inventory; `C_toolchain_survey.md` §OAT BSP).
- Blender EEVEE preview confirms Z-up orientation, room/map scale, and spawn origins placed slightly above solid floor collision (`CLAUDE.md` §5).

### Exact In-Game Pass Criteria (User Verification)
1. **Mod loads cleanly**: Selecting `mp_mapport_m1` in Plutonium T6 MP Mods menu succeeds without unsigned-fastfile rejection or `LUI_ERROR`.
2. **Match loads without script/asset crash**: Starting Private Match on **Nuketown 2025** (`mp_nuketown_2020`) in **Team Deathmatch or Free-For-All with 0 bots** reaches team-select/spawn without `abortlevel()`, `Unresolved external`, `Exceeded limit`, or `Could not allocate asset` (verified via `console.log` / absence of `crashdumps/`).
3. **Custom world renders**: Intermission camera (`mp_global_intermission`) and first-person view show the custom box room / unlit MW3 shell rather than stock Nuketown geometry.
4. **Solid collision works**: Player spawns cleanly on the floor, can walk/jump/sprint across the play space without falling through the floor (`clipMap_t` triangle/brush collision), and is blocked by walls.
5. **Textures & clean exit**: Surfaces are textured (not pure black/checkerboard, verifying `.iwd`/`.ff` image packaging) and exiting the match returns cleanly to lobby.

---

## Milestone 2+

Once Milestone 1 passes in game, expand iteratively in isolated sub-milestones:

1. **Lighting (`A`, `B`, `C`)**:
   - **2a (Vertex-baked lightmaps)**: Patch `GrayWolf`'s `IwMap.cpp` (or write a Python IW5 `GfxWorld` reader) to read `GfxWorldVertex.lmapCoord` (bytes `28..35`) and pair it with `Unlinker`-dumped IW5 lightmap `.dds` files, running `ShepFX/BO1-to-BO2-Porter`'s `bake_lighting.py` dilation/sampling algorithm into `COLOR_0` alongside `KHR_lights_punctual` `ComPrimaryLight`s and OAT's 32×32×64 `GfxLightGrid` (`C_toolchain_survey.md` §OAT BSP & §Geometry export).
   - **2b (Real lightmaps & probes)**: Port IW5 `sun/*.sun` and `vision/*.vision` (`B_iw5_map_anatomy.md` §Dump formats), override `GfxWorldLinker.cpp`'s hardcoded `mp_dig` fog, and investigate `zm_ShepsNacht v1.4`'s real `*lightmap*` + `*reflection_probe*` DDS injection (`A_t6_mp_map_anatomy.md` §Nacht comparison; `C_toolchain_survey.md` §Unconfirmed #2).
2. **Materials & Static XModels (`A`, `B`, `C`, `CLAUDE.md`)**:
   - Batch-convert IW5 `materials/*.json` (`580` in `mp_dome`) to T6 template JSONs (`lit`, `lit_alphatest`, `unlit`, `decal`), addressing IW5 `LayerWeights` blend surfaces (`C_toolchain_survey.md` §Geometry export).
   - Convert MW3 static `xmodel`s (`317` in `mp_dome`), checking `<= 32,767` verts/LOD (`CLAUDE.md` §3), placing `.iwi` textures in `mod.iwd` (`>iwd,mod`, `CLAUDE.md` §3–4), and declaring all shared stock T6 assets as external references (`,,`).
3. **Collision Quality & PVS Performance (`B`, `C`)**:
   - Separate simplified `extras.model = "brush"` convex hulls from `"terrain"` triangle soups (`MAX_PARTITION_TRIS = 2` in `ClipMapLinker.cpp`) so players do not snag on complex architectural trim.
   - Monitor frame rate on medium maps (`mp_alpha`, `mp_hardhat`) because `LJW-Dev` OAT BSP 2.0 writes `numClusters = 1` (zero PVS culling) and caps nodes at `UINT16_MAX` verts/faces (`C_toolchain_survey.md` §OAT BSP).
4. **Breakable Glass (`A`, `B`)**:
   - Keep Milestone 1–2 glass-free (`mp_carrier.ff` and `mp_la.ff` in BO2 omit `glasses`; `A_t6_mp_map_anatomy.md` §Asset inventory). Later, either replace IW5 `GlassWorld`/`FxWorld` panes with static transparent panes or synthesize T6 `Glasses` (`T6_Assets.h` L1990) + `glass` entities in `MapEnts` (`B_iw5_map_anatomy.md` §Struct differences).
5. **FX, Ambient Audio & Destructibles (`A`, `B`, `C`, `CLAUDE.md`)**:
   - Translate `mp_<map>_fx.gsc` / `createfx/mp_<map>_fx.gsc` (`B_iw5_map_anatomy.md` §Dump formats) to stock T6 FX from `common_mp.ff` (`fx,,...`) and add `ambient_package` triggers + `_amb.csc` (`A_t6_mp_map_anatomy.md` §Scripts). Keep loaded `soundbank` assets `<= 32` (`CLAUDE.md` §3).
6. **Minimap & Loadscreen (`A`, `C`)**:
   - Capture an overhead orthographic shot in Blender/game to generate `compass_map_mp_<target>` (`512×512` DXT5, matching `mp_nuketown_2020`), calibrate the two `minimap_corner` entities and `compassmaxrange` (`A_t6_mp_map_anatomy.md` §Scripts & §Support assets).
   - Override `loadscreen_mp_<target>` (`A_t6_mp_map_anatomy.md` §Support assets vs `C_toolchain_survey.md` §Plutonium map loading — verify whether `mod.ff`, `dlc*_load_mp.ff`, `patch_mp.ff`, or `code_post_gfx_mp.ff` takes precedence).
7. **Full MP Gametypes (`A`, `B`)**:
   - Map MW3 spawns/objectives (`mp_dom_spawn*`, `flag_primary`, `sd_bomb`, `bombzone`, `mp_dd_spawn*` → `mp_dem_spawn*` + `bombzone_dem`, `mp_ctf_spawn*`, `koth_zone_center` + `visuals_1..4`, `hq_hardpoint` + `radiotrigger`; `A_t6_mp_map_anatomy.md` §mapents, `B_iw5_map_anatomy.md` §Dump formats).
8. **17-Bot MP Navigation — Hybrid Strategy (`E_bot_navigation.md` §Conversion options)**:
   - **Primary Path (Option c1 — Test First)**: Convert MW3's native `MapEnts` `node_*` entities (`511` total in `mp_dome.d3dbsp.ents`: `327` `node_pathnode`, `172` cover/concealment nodes, `6` `node_negotiation_begin`/`end` pairs; note `E_bot_navigation.md` §Waypoint format corrected `B_iw5_map_anatomy.md`'s sum from `505` to `511`) into T6 `node_pathnode` + `node_negotiation_begin/end` (`spawnflags "8388608"`) in `map_col.glb` → `MapEnts` alongside `GameWorldMpLinker.cpp`'s empty `GameWorldMp` (`nodeCount = 0`, `extraNodeCount = 128`). Staying well under ShepFX's ~3,300-node freeze limit (`<= ~1,200` nodes; `C_toolchain_survey.md` §Bots and pathnodes), test **17 bots** via existing `t6_bot_warfare` (`v1.1.1`) + stock `_bot*.gsc` (`findpath()`, `getnodesinradiussorted()`, `getvisiblenode()`, `nodescanpath()`, `addgoal()`; `E_bot_navigation.md` §T6 bot navigation).
   - **Fallback Path (Option c2 — If `GameWorldMp` `pathVis`/`nodeTree` is required in MP)**: Port `botwarfare_iw5`'s `AStarSearch`, `walk_loop`, `movetowards`, and `doBotMovement_loop` from `z_svr_bots.iwd` (`E_bot_navigation.md` §Bot Warfare IW5) into `storage/t6/scripts/mp/`, reusing the already-parsed `wps_*.gsc` adjacency graphs (`9,609` waypoints across `55` scripts; `209` waypoints / `626` directed edges in `E_dome_waypoints.json`) via Plutonium T6's `replacefunc` + `botmovementoverride` / `botbuttonoverride` / `botaimoverride` (`bots_adapter_pt6.gsc`; `E_bot_navigation.md` §T6 bot navigation). *(Note: `E_bot_navigation.md` proved `wps_dome.gsc` and native `node_*` are disjoint graphs with `0` matches `<1u` and a ~24u Z offset, so native `node_*` is better for Option c1 while `wps_*.gsc` is ready for Option c2.)*
9. **MW2 (IW4) Maps via the IW5 Route (`E_bot_navigation.md` §IW4 maps in IW5)**:
   - `<MW3_GAME>/storage/iw5/` already holds MW2/CoD4 ports in IW5 format (`6` maps in `zone/` + `mp_*.iwd`, e.g. `mp_favela`, `mp_highrise`, `mp_nightshift`, `mp_rust`, `mp_nuked`, `mp_test`, all with `wps_*.gsc` in `z_svr_bots.iwd`; plus `59` directories in `usermaps/`).
   - **Blocker to solve in Milestone 2+**: All inspected `storage/iw5/zone/*.ff` and `usermaps/*/*.ff` use **`IWffu100` version `2000` with Zstandard (`\x28\xb5\x2f\xfd`)** (`ZoneTool` format), rejected by `OAT 0.34.1 Unlinker.exe` (`Could not create factory for zone`) and untested with `GrayWolf 0.13.0`. Defer MW2-in-IW5 maps until MW3 `IWff0100 ver=1` maps work, then test `GrayWolf` or add a ZoneTool/Zstd unpacker.

---

## Risks

### Technical Blockers
1. **`Plutonium r4047` (`bin4047/`) Unsigned Custom Map `.ff` Rejection (CRITICAL)**: Official Plutonium changelog lists unsigned custom map fastfiles under **`r5124`** and `usermaps` downloading under **`r4837`** (`C_toolchain_survey.md` §Plutonium map loading). If `r4047` rejects unsigned replacement `.ff` files in `mods/`, the pipeline cannot run on `bin4047/` without switching to `r5124+` (`CLAUDE.md` §1 bans `r372`/`Redacted` and disallows exe patching except `PoolExpand`).
2. **17-Bot MP Navigation Without Pre-Baked `GameWorldMp`**: `LJW-Dev/OpenAssetTools` emits `GameWorldMp` with `nodeCount = 0` (`pathVis = nullptr`, `nodeTree = nullptr`). Dynamic `MapEnts` `node_pathnode` linking is proven only for ZM zombies (`actor`), not 17 MP `testclient` bots (`findpath`/`getvisiblenode`/`nodescanpath`; `E_bot_navigation.md` §Unconfirmed #1). Fallback `botmovementoverride` + GSC `AStarSearch` for 17 concurrent bots may strain frame budgets and lacks stock objective AI (`_bot_dom`/`_bot_sd`) (`E_bot_navigation.md` §Conversion options & §Unconfirmed #2).
3. **Missing Lightmap UVs & Reflection Probes**: `GrayWolf 0.13.0` skips `lmapCoord` (offset `28`), and `LJW-Dev/OpenAssetTools` (`t6-lighting-calculation`) hardcodes `lmapCoord = (0,0)` and `$black` reflection probes (`C_toolchain_survey.md` §OAT BSP & §Geometry export).
4. **No PVS Culling (`numClusters = 1`) & `UINT16_MAX` Node Cap**: Unculled maps with high triangle/static-model counts risk GPU draw-call/FPS drops (`C_toolchain_survey.md` §OAT BSP).
5. **Texture Blackout Without `mod.iwd` / External Refs**: OAT-linked images inside `.ff` lack pixel data unless paired with `mod.iwd` (`>iwd,mod`), and non-custom stock references missing `,,` blank out shared stock textures (`CLAUDE.md` §3–4).
6. **MW2-in-IW5 Format Gap (`IWffu100 ver=2000` Zstd)**: Blocks direct OAT `0.34.1` unlinking of `storage/iw5/zone/` and `usermaps/` (`E_bot_navigation.md` §IW4 maps in IW5).

### Pool & Workspace Limit Concerns (`CLAUDE.md` §2–3, `A`, `B`, `C`)
- **`XASSET_ENTRY_POOL_SIZE` (Hard Ceiling `65,536`)**: Stock `38,400` expanded via `PoolExpand` (`bin4047/faultrep.dll`) to **`65,536`** (`u16` max — cannot grow further). A stock MP match already uses ~30,000 entries, leaving **~33,000–35,000** slots for map + mod assets combined. Merging a heavy MW3 map (`mp_dome` = `1,112` images, `580` materials, `317` xmodels, `232` fx, etc.) with `mp_weaponforge` (`49` MW3 weapons + `30` characters) risks exhausting the global pool (`CLAUDE.md` §3; `B_iw5_inventory.json`).
- **`image` & `material` Pools**: Stock `5,376` / `4,992` → `PoolExpand` **`10,752` / `9,984`** (`CLAUDE.md` §3). Large MW3 maps (`1,500–1,913` images, `780–1,006` materials) consume substantial headroom (`B_iw5_map_anatomy.md` §Asset inventory).
- **`sound` (soundbank) Pool (`32` max)**, **`weapon` ID (`<= 256` 8-bit cap)**, **`attachmentunique` (`2,048`)**, **`scriptparsetree` (`1,024`)**: Avoid MW3 maps with custom `weapon`/`tracer`/`menu` assets initially (`mp_overwatch`, `mp_park`, `mp_mogadishu`, etc.; `B_iw5_map_anatomy.md` §Map candidates, `CLAUDE.md` §3).
- **One-Mod-at-a-Time & Save Isolation (`CLAUDE.md` §2)**: `storage/t6/mods/mp_<name>/` loads only one mod per session (`fs_game`), stores `mpStats`/`mpClassSets` inside the mod folder (never delete the whole folder), and crashes if `mod.ff` is overwritten while the game is open.

### Legal & Sharing Note
- **Personal offline use only**: All MW3 (`IW5`) extracted map geometry, textures, models, and sounds — alongside existing `CLAUDE.md` §4 project assets — are strictly for private local offline play and **must never be redistributed or shared**.

---

## Tools to fetch

*(Not downloaded — requires explicit user approval before fetching.)*

### New Tools / Repositories to Approve
1. **`LJW-Dev/OpenAssetTools` (OAT BSP Fork — Release `v2.0` / `t6-lighting-calculation` & `t6-decompile-and-compile-bsp` branches)**
   - **Role**: Provides T6 BSP `Linker.exe` and `Unlinker.exe` (missing from local `OAT 0.34.1`).
   - **URLs**:
     - Repo: `https://github.com/LJW-Dev/OpenAssetTools`
     - Release `2.0`: `https://github.com/LJW-Dev/OpenAssetTools/releases/tag/2.0`
     - Branches: `https://github.com/LJW-Dev/OpenAssetTools/tree/t6-lighting-calculation` and `https://github.com/LJW-Dev/OpenAssetTools/tree/t6-decompile-and-compile-bsp`
     - Dependency if building from source: `https://github.com/LJW-Dev/quickhull`
   - **Note**: `C_toolchain_survey.md` (§Unconfirmed #5) notes Release `2.0` had no binary attachment list visible in scraped release HTML; if prebuilt binaries are absent, building from `t6-lighting-calculation` (or grabbing the BSP util archive) is required.
2. **`ShepFX/BO1-to-BO2-Porter` (Reference Python Pipeline)**
   - **Role**: Working reference for `LJW-Dev` v2.0 `.glb` authoring (`glb.py`), lightmap-to-`COLOR_0` baking (`bake_lighting.py`), `node_pathnode` placement (`gameplay.py`), and `link.sh`/`deploy.sh`.
   - **URL**: `https://github.com/ShepFX/BO1-to-BO2-Porter` (`main` branch).
3. **`iw4x-community/iw5x-port` (Optional Reference, Milestone 2+)**
   - **Role**: Reference for IW5 `GfxWorld`/`clipMap_t`/material/entity key handling (`C_toolchain_survey.md` §Precedents).
   - **URL**: `https://github.com/iw4x-community/iw5x-port`.
4. **ZoneTool / `IWffu100 ver=2000` Zstd Unpacker (Optional, Milestone 2+ MW2-in-IW5 only)**
   - **Role**: Only needed later if `GrayWolf 0.13.0` cannot read `IWffu100 ver=2000` fastfiles in `storage/iw5/zone/` (`E_bot_navigation.md` §IW4 maps in IW5).
5. **Newer Plutonium T6 Client (`r5124+`, Conditional)**
   - **Role**: Required **only if** Milestone 0 shows `bin4047/` (`r4047`) rejects unsigned replacement map `.ff` files (`C_toolchain_survey.md` §Plutonium map loading).

### Already Available Locally (No Fetch Needed)
- `<OAT_341>/` (`Laupetin/OpenAssetTools` v0.34.1)
- `<GRAYWOLF>/` (`Kenshin9977/GrayWolf` v0.13.0)
- `blender`
- `_modtools/gsc_check.py`, `_modtools/gsc-tool/gsc-tool.exe`
- `storage/t6/scripts/mp/bots.gsc` (`ineedbots/t6_bot_warfare` v1.1.1) and `<MW3_GAME>/storage/iw5/z_svr_bots.iwd` (Bot Warfare IW5 v2.3.0)

---

## Open questions for Claude/user

1. **Client Gate (`r4047` vs `r5124+`)**: Before building any map, can `bin4047/` (`Plutonium r4047`) load an unsigned replacement map `.ff` (e.g., testing `zm_ShepsNacht` `zm_transit.ff` or a tiny `mp_nuketown_2020.ff`)? If `r4047` rejects it, would the user approve updating/testing a newer Plutonium build?
2. **Download / Source-Build Approval**: Does the user approve fetching `LJW-Dev/OpenAssetTools` (v2.0 / `t6-lighting-calculation`) and `ShepFX/BO1-to-BO2-Porter` (and building OAT BSP from source if Release 2.0 lacks a prebuilt Windows exe)?
3. **BO2 Override Slot Selection**: Which stock BO2 MP map is the user comfortable temporarily overriding in a test mod (`mp_nuketown_2020`, `mp_hijacked`, or another slot), and should Milestone 1 use a dedicated mod folder (`mp_mapport_m1`) before ever considering merging into `mp_weaponforge` (given `XASSET_ENTRY_POOL_SIZE` `65,536` limits)?
4. **Milestone 1 Entry Point**: Should Milestone 1 start with a 1-hour synthetic Blender box room (isolating BSP compilation/loading) or jump directly to an unlit `mp_courtyard_ss` / `mp_dome` shell?
5. **`zm_ShepsNacht` Lightmap & `.iwd` Investigation**: Should Claude/workers inspect `zm_ShepsNacht/mod.ff` and `zm_transit_patch.ff` (currently uninspected per `A_t6_mp_map_anatomy.md` §Unconfirmed #5) to verify how it embeds lightmaps and textures without a `.iwd`/`.ipak`?
6. **17-Bot Fallback Policy**: If dynamic `MapEnts` `node_pathnode` + empty `GameWorldMp` fails for 17 MP bots in Milestone 2, should we implement the `botmovementoverride` + `wps_*.gsc` script navigator (`E_bot_navigation.md` Option b) or pursue reverse-engineering T6 `GameWorldMp` (`PathData`)?

---

## Sources

### Project & Research Documents Read
- `tools/MapPort/README.md` (project goals, `zm_ShepsNacht v1.4` recon, OAT `0.34.1` findings, `mp_village` collision warning)
- `CLAUDE.md` (§1–5: `bin4047/` `r4047`, `VibeCheck.exe`, one-mod-at-a-time, never delete mod folders, Blender previews, static checks first, `PoolExpand` limits, `mod.iwd` rule, personal-use rules)
- `tools/MapPort/research/A_t6_mp_map_anatomy.md` & `A_t6_inventory.json` (T6 MP `mp_nuketown_2020.ff` vs `zm_ShepsNacht` asset counts, `mapents` spawn/objective schemas, GSC/CSC expectations, support assets, Nacht comparison)
- `tools/MapPort/research/B_iw5_map_anatomy.md` & `B_iw5_inventory.json` (36 MW3 MP fastfiles, OAT `0.34.1` dump behavior on `mp_dome.ff`, `IW5_Assets.h` vs `T6_Assets.h` struct comparison, candidate ranking)
- `tools/MapPort/research/C_toolchain_survey.md` (`LJW-Dev/OpenAssetTools` BSP v2.0 / `t6-lighting-calculation`, `GrayWolf 0.13.0`, `Husky`/`C2M`, Plutonium `r4047` vs `r5124+` changelog, `BO1-to-BO2-Porter`, candidate pipelines)
- `tools/MapPort/research/E_bot_navigation.md` & `E_dome_waypoints.json` (Bot Warfare IW5 `v2.3.0`, `55` `wps_*.gsc` / `9,609` waypoints, `mp_dome` `209`-WP vs `511`-node comparison, T6 `_bot*.gsc` + `t6_bot_warfare` `v1.1.1` + `bots_adapter_pt6.gsc`, conversion options a/b/c, `IWffu100 ver=2000` Zstd MW2-in-IW5 diagnosis)

### Upstream Tool URLs (from Reports B, C, E)
- `LJW-Dev/OpenAssetTools`: `https://github.com/LJW-Dev/OpenAssetTools` (`releases/tag/2.0`, `t6-lighting-calculation`, `t6-decompile-and-compile-bsp`) & `https://github.com/LJW-Dev/quickhull`
- `Laupetin/OpenAssetTools`: `https://github.com/Laupetin/OpenAssetTools` (`v0.34.1`, `IW5_Assets.h`, `T6_Assets.h`, `ObjWriterIW5.cpp`, `SupportedAssetTypes.md`)
- `Kenshin9977/GrayWolf`: `https://github.com/Kenshin9977/GrayWolf` (`v0.13.0`, `IwMap.cpp`, `MapScene.h`)
- `ShepFX/BO1-to-BO2-Porter`: `https://github.com/ShepFX/BO1-to-BO2-Porter`
- `ineedbots/t6_bot_warfare`: `https://github.com/ineedbots/t6_bot_warfare`
- `iw4x-community/iw5x-port`: `https://github.com/iw4x-community/iw5x-port`
- `Scobalula/Husky`, `Scobalula/Greyhound`, `sheilan102/C2M`
- Plutonium Docs & Changelog: `https://plutonium.pw/docs/changelog/`, `https://plutonium.pw/docs/modding/loading-mods/`

---

## Unconfirmed

### Unverified Runtime / Tool Behaviors
1. **`Plutonium r4047` (`bin4047/`) unsigned custom map `.ff` loading**: Changelog attributes unsigned custom map fastfiles to `r5124`; untested on `bin4047/` (`C_toolchain_survey.md` §Unconfirmed #1).
2. **17 MP `testclient` bots on `node_pathnode`-only `MapEnts` + empty `GameWorldMp` (`nodeCount = 0`)**: Proven for ZM actors up to ~1,200 nodes, unverified for 17 MP bots using `findpath()`, `getvisiblenode()`, and `nodescanpath()` (`E_bot_navigation.md` §Unconfirmed #1).
3. **17-bot GSC `AStarSearch` + `0.05s` `bullettrace` tick performance** under `botmovementoverride` (`E_bot_navigation.md` §Unconfirmed #2).
4. **`zm_ShepsNacht v1.4` real lightmap / texture packaging mechanism**: Unverified whether `zm_ShepsNacht` used an unpublished lightmap patcher on top of OAT BSP, and `mod.ff` / `zm_transit_patch.ff` were not unpacked (`A_t6_mp_map_anatomy.md` §Unconfirmed #2, #5; `C_toolchain_survey.md` §Unconfirmed #2).
5. **`LJW-Dev/OpenAssetTools` v2.0 binary parity**: Release `2.0` asset list could not be scraped from GitHub release HTML (`C_toolchain_survey.md` §Unconfirmed #5).
6. **`GrayWolf 0.13.0` `--type map --map-collision` execution on `mp_dome.ff`**: Only `--type fx` on `common_mp.ff` is logged locally (`GrayWolfLog.txt`); `--type map` fidelity, `LayerWeights` handling, and `IWffu100 ver=2000` (`storage/iw5/zone/`) compatibility are untested (`C_toolchain_survey.md` §Unconfirmed #6; `E_bot_navigation.md` §Unconfirmed #3).

### Discrepancies Noted Across Reports A / B / C / E and `CLAUDE.md`
1. **MW3 `lightdef` counts (`B_iw5_map_anatomy.md` vs `B_iw5_inventory.json`)**: Report B text states *"Every map except `mp_interchange` (`lightdef: 0`) contains `lightdef: 1`"*, whereas `B_iw5_inventory.json` records `mp_interchange` as `"lightdef": 1`, `mp_village` as having no `lightdef` entry (`0`), and multiple maps with `2`–`4` `lightdef`s (e.g., `mp_lambeth: 3`, `mp_exchange: 4`).
2. **`mp_dome` native node total (`B_iw5_map_anatomy.md` vs `E_bot_navigation.md`)**: Report B summarizes `505` pathnodes in `mp_dome`, whereas Report E (§Waypoint format) points out the 8 listed node classnames sum to **`511`** (`505` only if excluding 6 `node_negotiation_end`/`begin` entities).
3. **BO2 Loadscreen zone location (`A_t6_mp_map_anatomy.md` vs `C_toolchain_survey.md`)**: Report A (§Support assets) locates stock `loadscreen_mp_<map>` in `dlc0_load_mp.ff` / `patch_mp.ff` / `dlc1..4_load_mp.ff`, whereas Report C (§Plutonium map loading) cites `code_post_gfx_mp.ff` (`materials/loadscreen_mp_*.json`). Both may exist across base/DLC/override layers; verify before building loadscreens.
4. **Texture `.iwd` requirement (`CLAUDE.md` vs `A_t6_mp_map_anatomy.md`)**: `CLAUDE.md` §3–4 states OAT-built images in `.ff` lack pixel data and require `mod.iwd` (`>iwd,mod`), whereas `zm_ShepsNacht_v1.4.zip` contains only `mod.ff`, `zm_transit.ff`, and `zm_transit_patch.ff` with no `.iwd` or `.ipak` (`A_t6_mp_map_anatomy.md` §Asset inventory & §Unconfirmed #2). Milestone 1 must test whether custom images in `mp_<target>.ff` require `mod.iwd` with `LJW-Dev/OpenAssetTools` v2.0.
