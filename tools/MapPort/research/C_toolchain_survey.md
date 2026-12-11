# BO2 (T6 / Plutonium) Custom & Ported Multiplayer Map Toolchain Survey

This survey evaluates the toolchains, engine loading rules, bot navigation mechanics, and community precedents for porting a Call of Duty: Modern Warfare 3 (`IW5`) multiplayer map (and potentially `IW4`) into Call of Duty: Black Ops 2 (`T6`) multiplayer on Plutonium (with special attention to our local portable `Plutonium r4047` environment in `bin4047/` and 17-bot support).

Throughout this document, **verified facts** (directly inspected in source code, official docs/changelogs, or local files) are separated from **forum claims / unverified items** (summarized from Plutonium forum search snippets where direct thread scraping was blocked by Cloudflare `HTTP 403`, or extrapolated from ZM ports to MP).

---

## OAT BSP

### Mainline `Laupetin/OpenAssetTools` vs `LJW-Dev/OpenAssetTools`
- **Mainline `Laupetin/OpenAssetTools`** ([GitHub](https://github.com/Laupetin/OpenAssetTools), latest release [`v0.34.1`](https://github.com/Laupetin/OpenAssetTools/releases/tag/v0.34.1) on 2026-11-18; repo pushed 2026-12-02; installed locally at `<OAT_341>/`):
  - **Cannot compile or dump T6 BSPs.** According to [`docs/SupportedAssetTypes.md`](https://github.com/Laupetin/OpenAssetTools/blob/main/docs/SupportedAssetTypes.md), for `T6` (and `IW4`/`IW5`), `clipMap_t`, `ComWorld`, `GameWorldSp`, `GameWorldMp`, `GfxWorld`, and `SkinnedVertsDef` are all ❌ (unsupported) for both dumping (`Unlinker`) and loading (`Linker`). Only `MapEnts` / `AddonMapEnts` have ⁉️ partial dumping (entity string `.ents` text only, no binary trigger data and no loading).
- **BSP Fork `LJW-Dev/OpenAssetTools`** ([GitHub](https://github.com/LJW-Dev/OpenAssetTools), forked from `Laupetin/OpenAssetTools`, pushed 2026-09-28):
  - **Latest Release:** [`2.0`](https://github.com/LJW-Dev/OpenAssetTools/releases/tag/2.0) ("BSP util folder... Improved graphics and collision compiler which now uses `.glb` instead of `.fbx`").
  - **Branches:** Active BSP branches include `t6-lighting-calculation`, `t6-decompile-and-compile-bsp`, `compile-and-convert-bsp` (older prototype that hardcoded a T5 `.ff` path in [`BSPCompiler.cpp`](https://raw.githubusercontent.com/LJW-Dev/OpenAssetTools/compile-and-convert-bsp/src/ObjLoading/Game/T6/BSP/Compiler/BSPCompiler.cpp)), `t6-extend-techsets`, `rebased-bsp-compilation`, `bsp-compilation`, `decompile-bsp`, and `bsp-converter`. Note that `main` and `rebased-bsp-compilation` do **not** currently contain `src/ObjLoading/Game/T6/BSP/`, whereas `t6-decompile-and-compile-bsp` and `t6-lighting-calculation` contain the full C++ T6 BSP loader/linker (`src/ObjLoading/Game/T6/BSP/`) and dumper (`src/ObjWriting/Game/T6/BSP/`).

### Input Formats & glTF/GLB Conventions
Verified from [`BSPCreator.cpp`](https://raw.githubusercontent.com/LJW-Dev/OpenAssetTools/t6-lighting-calculation/src/ObjLoading/Game/T6/BSP/BSPCreator.cpp), [`BSPUtil.cpp`](https://raw.githubusercontent.com/LJW-Dev/OpenAssetTools/t6-lighting-calculation/src/ObjCommon/BSP/BSPUtil.cpp), and [`ShepFX/BO1-to-BO2-Porter/tools/glb.py`](https://raw.githubusercontent.com/ShepFX/BO1-to-BO2-Porter/main/tools/glb.py):
- **Not `.obj`/`.map`/`.json` directly:** The v2.0 compiler reads **glTF 2.0** (`BSP/map_gfx.gltf` or `BSP/map_gfx.glb`, plus optional `BSP/map_col.gltf` or `BSP/map_col.glb`) relative to the zone's `zone_raw/<zonename>/` search path (`BSPUtil::getFileNameForBSPAsset` prepends `BSP/`).
- If `map_col.gltf`/`.glb` is omitted, `BSPCreator.cpp` falls back to generating collision from `map_gfx.*`.
- **Coordinate conversion:** glTF Y-up right-handed coordinates are converted to CoD Z-up left-handed coordinates (`RhcToLhcCoordinates`: `(x, -z, y)` and reversed triangle winding).
- **Mesh/Vertex attributes:** Requires `POSITION` (`VEC3`), `NORMAL` (`VEC3`), triangulated indices (`<= UINT16_MAX` verts and faces per mesh node), optional `TEXCOORD_0` (`UV1`), and optional `COLOR_0` (`VEC3`/`VEC4` RGBA). Does **not** read `TEXCOORD_1` (lightmap UVs).
- **Materials & Flags:** glTF material `extras` specify CoD material `name`, `surfaceflags`, and `contentflags`.
- **Entities, Lights, Props, Skybox (via glTF node `extras` & extensions):**
  - Required entities in `map_col.glb` (or `map_gfx.glb` if single-file): `worldspawn` (`extras.classname = "worldspawn"`, optional `extras.skyboxmodel`) and `mp_global_intermission` (`extras.classname = "mp_global_intermission"`).
  - Static xmodels: nodes with `extras.xmodel = "<xmodel_name>"` and transform matrix.
  - Lights: `KHR_lights_punctual` (`directional`, `point`, `spot`), with `extras.sunlight = true` on a directional light for the map sun.
  - MP spawnpoints: `extras.spawnpoint = "defender"` / `"attacker"` / other (see MP vs ZM below).
  - Arbitrary entities (`node_pathnode`, `script_model`, `script_struct`, `trigger_*`, brush entities with `extras.model = "brush"`/`"*"`) via `extras.classname` and additional key-value `extras`.

### T6 BSP Assets Generated
Verified from [`BSPLinker.cpp`](https://raw.githubusercontent.com/LJW-Dev/OpenAssetTools/t6-lighting-calculation/src/ObjLoading/Game/T6/BSP/Linker/BSPLinker.cpp):
When the `.zone` file contains `>map,mp` or `>map,zm` ([`SequenceZoneDefinitionMetaData.cpp`](https://raw.githubusercontent.com/LJW-Dev/OpenAssetTools/t6-lighting-calculation/src/ZoneCommon/Zone/Definition/Parsing/Sequence/SequenceZoneDefinitionMetaData.cpp)), `BSPLoader::FinalizeZone` builds and injects (or overwrites in-place if already loaded from a base zone) six core BSP assets all named `maps/mp/<zonename>.d3dbsp` (plus `skinnedverts`):
1. `ComWorld` ([`ComWorldLinker.cpp`](https://raw.githubusercontent.com/LJW-Dev/OpenAssetTools/t6-lighting-calculation/src/ObjLoading/Game/T6/BSP/Linker/BSPLinker.cpp)) — primary lights + sun.
2. `MapEnts` ([`MapEntsLinker.cpp`](https://raw.githubusercontent.com/LJW-Dev/OpenAssetTools/t6-lighting-calculation/src/ObjLoading/Game/T6/BSP/Linker/MapEntsLinker.cpp)) — entity string (`worldspawn`, spawns, script entities, `node_pathnode`, brush models).
3. `GameWorldMp` ([`GameWorldMpLinker.cpp`](https://raw.githubusercontent.com/LJW-Dev/OpenAssetTools/t6-lighting-calculation/src/ObjLoading/Game/T6/BSP/Linker/GameWorldMpLinker.cpp)) — AI/pathing header (`nodeCount = 0`, `extraNodeCount = 128` empty `pathnode_t`/`pathbasenode_t` slots, `pathVis = nullptr`, `smoothCache = nullptr`, `nodeTree = nullptr`).
4. `SkinnedVertsDef` ([`SkinnedVertsLinker.cpp`](https://raw.githubusercontent.com/LJW-Dev/OpenAssetTools/t6-lighting-calculation/src/ObjLoading/Game/T6/BSP/Linker/SkinnedVertsLinker.cpp)) — named `skinnedverts`, `maxSkinnedVerts = 0x30000`.
5. `GfxWorld` ([`GfxWorldLinker.cpp`](https://raw.githubusercontent.com/LJW-Dev/OpenAssetTools/t6-lighting-calculation/src/ObjLoading/Game/T6/BSP/Linker/GfxWorldLinker.cpp)) — packed vertices (`GfxPackedWorldVertex`), indices, surfaces, static `xmodel` instances, cells, lightgrid, sun/fog, dynEnt arrays.
6. `clipMap_t` ([`ClipMapLinker.cpp`](https://raw.githubusercontent.com/LJW-Dev/OpenAssetTools/t6-lighting-calculation/src/ObjLoading/Game/T6/BSP/Linker/ClipMapLinker.cpp)) — brushes, collision triangles, AABB trees, cmodels, visibility, 256 empty dynEnt slots.

`BSPLinker.cpp` also auto-creates empty `FootstepTableDef` placeholders (`default_1st_person`, `default_3rd_person`, etc.) and empty `RawFile` placeholders (`animtrees/fxanim_props.atr`, `<mapname>`), and checks dependencies for `maps/mp/<map>.gsc`, `_amb.gsc`, `_fx.gsc` and `clientscripts/mp/<map>.csc`, `_amb.csc`, `_fx.csc` (note: in `ShepFX/BO1-to-BO2-Porter/tools/link.sh`, the main map zone logs 3 expected errors when those scripts reside in the `_patch` or stock zones).

### Collision Construction
Verified from [`ClipMapLinker.cpp`](https://raw.githubusercontent.com/LJW-Dev/OpenAssetTools/t6-lighting-calculation/src/ObjLoading/Game/T6/BSP/Linker/ClipMapLinker.cpp):
- **Brushes (`extras.model = "brush"`):** Uses [`LJW-Dev/quickhull`](https://github.com/LJW-Dev/quickhull) to compute a convex hull around each brush mesh's unique vertices, extracting normalized plane normals/distances into `ColBrush`/`ColSide` records. Non-convex shapes marked as `brush` are wrapped in their convex hull.
- **Terrain / Triangle Collision (`extras.model = "terrain"`):** Kept as triangle soups (`CollisionPartition` capped at `MAX_PARTITION_TRIS = 2` vs stock `0x10`, arranged into `CollisionAabbTree`s capped at `MAX_AABB_TREE_CHILDREN = 128`).
- **Visibility:** Single visibility cluster covering the entire map (`numClusters = 1`, `vised = 0`, `visibility` filled with `0xFF`).

### Lighting & Lightmap Support
Verified from [`GfxWorldLinker.cpp`](https://raw.githubusercontent.com/LJW-Dev/OpenAssetTools/t6-lighting-calculation/src/ObjLoading/Game/T6/BSP/Linker/GfxWorldLinker.cpp) and [`ShepFX/BO1-to-BO2-Porter/tools/bake_lighting.py`](https://raw.githubusercontent.com/ShepFX/BO1-to-BO2-Porter/main/tools/bake_lighting.py):
- **What `LJW-Dev/OpenAssetTools` (`t6-lighting-calculation`) does:**
  - Parses `KHR_lights_punctual` lights into `ComWorld`/`GfxWorld` primary lights and `sunParse.initWorldSun`.
  - Computes a 32×32×64 `GfxLightGrid` (`loadLightGrid`) for dynamic models/characters/weapons.
  - Preserves vertex colors (`COLOR_0` -> `GfxPackedWorldVertex.color`).
  - **Does NOT compile real lightmap atlases or `lmapCoord`:** `loadDrawData` hardcodes `gfxVertex->lmapCoord.packed = packLmapCoord(0.0f, 0.0f)`, `loadLightmapData` sets `lightmapCount = 1` with `primary = nullptr` and `secondary = ",$gray"`, and `loadReflectionProbeData` sets `reflectionProbeCount = 1` with `,$black`. Source comments explicitly note lightmap post-processing and reflection probe generation are unfinished TODOs.
- **How `zm_ShepsNacht` / `BO1-to-BO2-Porter` achieves baked lighting:**
  - In `ShepFX/BO1-to-BO2-Porter` (`bake_lighting.py` + `build_kino.py`), ShepFX extracts BO1's `lightmap*_secondary.npy` and each vertex's `lmapCoord` (bytes `28..35` of the 44-byte `GfxWorldVertex`), samples the lightmap brightness (dilated 6 passes to prevent gutter seams), optionally tints/adds point glows (`sth_lighting.py`), and writes it into **per-vertex `COLOR_0`** inside `map_gfx.glb`.
  - **Unconfirmed difference in `zm_ShepsNacht v1.4`:** Local inspection (`tools/MapPort/research/A_t6_mp_map_anatomy.md`) shows `zm_ShepsNacht/zm_transit.ff` contains `3` `*lightmap*` DDS images and `32` `*reflection_probe*` DDS images (inherited from `zm_transit.ff` or custom-injected), and its credits state *"Lighting v1.3 uses real lightmaps rebuilt from Black Ops lighting data."* Whether `zm_ShepsNacht` used an unpublished lightmap patcher on top of OAT or inherited TranZit's probes while patching lightmaps separately cannot be verified from public `LJW-Dev/OpenAssetTools` or `BO1-to-BO2-Porter` sources.

### MP vs ZM Support & Known Limits
- **MP vs ZM:** `BSPLoaderT6.cpp` explicitly accepts both `ZoneDefinitionMapType::MP` (`>map,mp`) and `ZoneDefinitionMapType::ZM` (`>map,zm`), rejecting only `SP`. In [`MapEntsLinker.cpp`](https://raw.githubusercontent.com/LJW-Dev/OpenAssetTools/t6-lighting-calculation/src/ObjLoading/Game/T6/BSP/Linker/MapEntsLinker.cpp), when `!bsp->isZombiesMap`, `addSpawnsToEntString` automatically expands `defender` / `attacker` / FFA `spawnpoint` glTF nodes into all T6 MP gametype spawn classnames (`mp_tdm_spawn_*`, `mp_dom_spawn_*`, `mp_sd_spawn_*`, `mp_ctf_spawn_*`, `mp_dem_spawn_*`, `mp_dm_spawn`, `mp_multi_team_spawn`). `v2.0` release notes also mention example map files for **both multiplayer and zombies** in the BSP util package.
- **Known limits:**
  - Per-node `UINT16_MAX` (65,535) vertex/face cap in `BSPCreator.cpp`; `staticSurfaceCount <= 65,535`; `smodelCount <= 65,535`.
  - Single visibility cluster (`numClusters = 1`) → zero PVS occlusion culling; high-poly maps can bottleneck GPU/draw calls.
  - Fog is hardcoded to `mp_dig` values in `GfxWorldLinker.cpp` (`loadSunData`); `reflectionProbeCount = 1` (`$black`).
  - `GameWorldMp` is emitted with `0` compiled pathnodes (see `## Bots and pathnodes`).
  - T6 engine asset pool caps still apply (`CLAUDE.md` §3: stock `image` 5,376 / `material` 4,992 / global `XASSET_ENTRY_POOL_SIZE` 38,400 — expanded in our local `bin4047/` via `PoolExpand` to 10,752 / 9,984 / 65,536).

### Minimal Project Layout (`LJW-Dev/OpenAssetTools` v2.0)
Verified from `BSPUtil.cpp`, `SequenceZoneDefinitionMetaData.cpp`, `BSPLinker.cpp`, and `ShepFX/BO1-to-BO2-Porter`:
```text
<project_root>/
├── zone_source/
│   ├── mp_<target>.zone          # >game,T6 | >map,mp | >name,mp_<target> + material,/xmodel,/rawfile,/scriptparsetree
│   ├── mp_<target>_patch.zone    # Optional GSC/CSC overrides
│   └── mod.zone                  # >game,T6 | >name,mod | >iwd,mod (loadscreen, gamesettings, UI)
└── zone_raw/
    └── mp_<target>/
        ├── BSP/
        │   ├── map_gfx.glb       # World meshes (UV1, COLOR_0), KHR_lights_punctual (sunlight), static xmodels
        │   └── map_col.glb       # Collision brushes/terrain, worldspawn, mp_global_intermission, spawns, node_pathnode
        ├── materials/            # *.json (T6 compiled/template materials)
        ├── images/               # *.dds / *.iwi
        ├── xmodel/               # *.json + meshes
        ├── maps/mp/              # mp_<target>.gsc, _amb.gsc, _fx.gsc
        └── clientscripts/mp/     # mp_<target>.csc, _amb.csc, _fx.csc
```
Invoke with:
`Linker.exe --base-folder <project_root> --load <BO2>/zone/all/mp_<target>.ff mp_<target>`

---

## Geometry export

Summary of tools for extracting world geometry, materials, static model placements, and entities from `IW5` (MW3) and `IW4` (MW2):

| Tool | Source / Local Path | Offline or Live? | Supports IW5 / IW4 / T6? | Output Formats | Keeps UV1? | Keeps UV2 (Lightmap UVs)? | Keeps Vertex Colors? | Keeps Collision? | Keeps Static Models & MapEnts? |
|---|---|---|---|---|---|---|---|---|---|
| **GrayWolf** (`0.13.0`) | [Kenshin9977/GrayWolf](https://github.com/Kenshin9977/GrayWolf), local `<GRAYWOLF>/` | **Offline** (reads `.ff` + `main/*.iwd` directly) | `mw3` (`iw5`/`iw5x86`), `mw2` (`iw4`/`iw4x86`), `bo2` (`t6`, needs Steam key or `bo2-oat`) | `.glb` + `<map>_import.py`, Cast (`--map-cast`), Radiant `.map` (`--map-radiant`), model `.materials.json` | **Yes** (`Uv` offset 20) | **No** (skips `lmapCoord` offset 28 in `IwMap.cpp`) | **Yes** (`Color[4]` offset 16; distinguishes `Tint` vs `LayerWeights` in `MapScene.h`) | **Yes** (`--map-collision` reads `col_map_mp`/`col_map_sp` brushes & tris) | **Yes** (Static + Dynamic instances, `ComPrimaryLight`, Sky, decoded `MapEnts`) |
| **Husky** (stock) | [Scobalula/Husky](https://github.com/Scobalula/Husky) | **Live memory** (English Steam EXE only) | IW3–IW5, T4–T7, Ghosts–Vanguard | `.obj` + `.mtl` + `_search_string.txt` + `.map` | **Yes** (`U, 1-V`) | **No** | **No** | **No** | Static `misc_model`s in `.map` only; **no** `MapEnts` |
| **C2M** (Husky fork) | [sheilan102/C2M](https://github.com/sheilan102/C2M) | **Live memory** | IW3–IW5, T4, T6, Ghosts–WW2, MWR | `.obj`, `.mtl`, `.map`, `_xmodels.json`, `_matdata.json`, `_mapEnts.txt` | **Yes** | **No** (OBJ limitation; `GrayWolf` reused C2M's scene model) | **Unconfirmed** (stock OBJ lacks vertex colors) | **No** | Yes (`_xmodels.json`, `_mapEnts.txt`) |
| **Greyhound** | [Scobalula/Greyhound](https://github.com/Scobalula/Greyhound) | **Live memory** | IW3–BO4/etc. | XModels, XAnims, Images (PNG/DDS), Sounds | N/A (not a BSP tool) | N/A | N/A | N/A | Extracts XModels/images listed by Husky's `_search_string.txt` |
| **OAT `Unlinker.exe`** | [Laupetin/OpenAssetTools](https://github.com/Laupetin/OpenAssetTools), local `<OAT_341>/` | **Offline** | IW3, IW4, IW5, T4, T5, T6 | Individual XModels (`.glb`/`.obj`/`xmodel_export`), Materials (`.json`), Images (`.dds`), `MapEnts` (`.ents` text) | N/A for BSP | **No** (`GfxWorld` ❌) | **No** (`GfxWorld` ❌) | **No** (`clipMap_t` ❌) | `MapEnts` `.ents` text only; **no** `GfxStaticModelDrawInst` |
| **Custom Memory / Zone Reader** (cf. ShepFX) | [`ShepFX/BO1-to-BO2-Porter/tools/read_t5_*.py`](https://github.com/ShepFX/BO1-to-BO2-Porter/tree/main/tools) | Live (or offline Python zone parser) | Template for T5; adaptable to IW5 | Raw binary dumps (`GfxWorldVertex` 44 B, `clipMap_t`, lightmap `.npy`) | **Yes** | **Yes** (`lmapCoord` bytes 28..35 + lightmap `GfxImage`s) | **Yes** | **Yes** | Full raw struct fidelity |

### Local Tool Inspection: `<GRAYWOLF>/`
Inspected `<GRAYWOLF>/graywolf.json` and `<GRAYWOLF>/GrayWolfLog.txt` (without executing `GrayWolf.exe`):
- **Identity:** `Kenshin9977/GrayWolf` v0.13.0 (`"update_repo": "Kenshin9977/GrayWolf"` in `graywolf.json`).
- **Confirmed MW3 (`mw3`) capability locally:** `GrayWolfLog.txt` (2026-11-18) shows `GrayWolf.exe disk-export "<MW3_GAME>\zone\chinese\common_mp.ff" --game mw3 --install "..." --type fx` opened the MW3 fastfile offline in 456 ms and exported `498/498` FX assets with `0` failures.
- **Confirmed BO2 (`bo2`) local caveat:** Attempts on 2026-11-18 with `--game bo2` failed with `the Black Ops II key 't6_salsa20' is not available: old game build (t6sp.exe / t6mp.exe / t6zm.exe), update it through Steam` (because `bin4047` is an older/portable build). Using `--game bo2-oat` delegates BO2 reading to OAT.
- **Map export details from upstream source ([`IwMap.cpp`](https://raw.githubusercontent.com/Kenshin9977/GrayWolf/master/src/GrayWolf/GrayWolf/Games/IW4/IwMap.cpp), [`MapScene.h`](https://raw.githubusercontent.com/Kenshin9977/GrayWolf/master/src/GrayWolf/GrayWolf/MapScene.h)):**
  - `IwDiskZone::ReadMap` reads **both** `iw5` (64-bit MW3) and `iw5x86` (32-bit MW3, which matches our local `<IW5_DIR>\` Steam/retail zones!), plus `iw4`/`iw4x86`.
  - It extracts world geometry (skipping sky surfaces), `GfxWorldVertex` `Pos`, `Normal`, `Uv` (UV1), and `Color` (RGBA), `GfxStaticModelDrawInst` placements, `DynEntityDef` placements, `ComPrimaryLight`s, sky image, `col_map_mp`/`col_map_sp` collision brushes & triangles (`--map-collision`), and `MapEnts` (decoding MW3's numeric constant script string keys `1668`=`classname`, `1669`=`origin`, `1670`=`model`, `1677`=`angles`).
  - **Gap for lightmaps:** Although `IwMap.cpp` comments explicitly document `lmapCoord` at byte offset `28` of the 44-byte `GfxWorldVertex`, its `Fetch` lambda only reads `Pos`, `Color`, `Uv`, and `Normal`—it does **not** export `lmapCoord` (UV2). However, `GrayWolf` is GPL-3.0 C++ and cleanly exports `MapScene` to `.glb`, Cast, or Radiant `.map`, and `OAT 0.34.1` `Unlinker.exe` already dumps IW5's raw lightmap `GfxImage` `.dds` files (`B_iw5_map_anatomy.md`).

---

## Plutonium map loading

### Overriding Stock Maps vs Adding New Map Names
- **Same-name map `.ff` override in `storage/t6/mods/<mod>/`:**
  - **Verified for ZM (`zm_ShepsNacht`, `zm_ShepsKino`, `zm_StairwayToHell`):** In `ShepFX/BO1-to-BO2-Porter/tools/deploy.sh` and local `zm_ShepsNacht_v1.4.zip` (`A_t6_mp_map_anatomy.md`), placing `mod.ff`, `<stock_map>.ff` (e.g. `zm_transit.ff`), and `<stock_map>_patch.ff` inside `storage/t6/mods/<mod_name>/` overrides the stock map when that mod is loaded.
  - **For MP (`mp_<stock>.ff`) — Client Version Caveat (`r4047` vs `r5124+`) [CRITICAL]:**
    - According to the official [Plutonium Changelog](https://plutonium.pw/docs/changelog/):
      - **`r4822`**: Added loading of stringtables, mapents, and rawfiles through raw/IWD; *"game_mod mods/custom maps are now fully supported in Zombies/SP!"*
      - **`r4837`**: *"T6: Add 'usermaps' map downloading. This is for future-proofing if/when a tool is capable of creating custom maps."*
      - **`r5124`**: *"T6: Custom maps will now correctly load, unsigned FastFiles can now be loaded when a mod is loaded (`fs_game` dvar needs to be populated)."*
      - **`r5304`**: *"T6: Only allow raw LUI in `fs_game` (modded)... Moved all localizedstrings and LUI menus into FF (thanks Laupetin's OpenAssetTools)."*
      - **`r5367`**: *"T4 + T5 + T6: Fixed usermap mod downloading when the server changes maps and a client doesn't have the map."*
    - **Implication for local `bin4047/` (`Plutonium r4047`):** `r4047` is **older than `r4837` and `r5124`**. We have **no verified evidence** that `r4047` allows unsigned replacement map `.ff` files (`mp_<name>.ff` or `zm_transit.ff`) in `mods/<mod>/`—in fact, the `r5124` changelog note strongly suggests unsigned custom map fastfiles required `r5124+` (while pre-`r5124` mods only loaded unsigned `mod.ff`!). Testing `zm_ShepsNacht` (or a minimal `mp_nuketown_2020.ff` override) on `bin4047/` vs `%LOCALAPPDATA%\Plutonium` (`r4855` or updating to `r5124+`) must be Milestone 0 before building an entire map.
- **Adding new standalone map names (`usermaps/` + `mapstable.csv` + UI):**
  - **Forum / community evidence (`r5124+`):** CraftyCritter's `T6 Custom Map Tool` ([topic 42769](https://forum.plutonium.pw/topic/42769/release-t6-custom-map-tool)) and ShepFX's standalone BO1-to-BO2 MP ports (`Firing Range` / `Summit`) indicate that on current Plutonium T6 (`r5124+`), new map names (e.g. `mp_summit`, `mp_firingrange`, `mp_dust2`) can be placed in `storage/t6/usermaps/<mapname>/` or `storage/t6/mods/<mod>/` with `fs_game` set (`mods/<mod>`), and launched via `/map mp_<name>`.
  - **Menu / `mapstable.csv` integration:** Verified locally in `tools/MapPort/work/t6_nuketown/patch_tables/mp/mapstable.csv` and `storage/t6/ui_mp/t6/menus/privategamelobby_project.lua` / `hud/loading.lua`: T6's UI looks up map lists, localized names (`MPUI_*`), preview images (`menu_mp_*_map_select_final`), and minimap/compass images (`compass_overlay_map_*`) from `mp/mapstable.csv` (`maxnum_map,31` in stock `patch_mp.ff`), and loading screens (`loadscreen_mp_<map>`) live in `code_post_gfx_mp.ff` (`_modtools/PrestigeClear/work/dump/code_post_gfx_mp/`).
  - **Local workspace constraint (`CLAUDE.md` §2):** In `bin4047/`, `storage/t6/mods/<mod>/` only loads **one mod at a time** (`fs_game`), folder names must be `mp_` + ASCII, and save data (`mpStats`, `mpClassSets`) lives inside the mod folder. Overriding an existing BO2 map (e.g. `mp_nuketown_2020` or `mp_village` or `mp_studio`) inside `mp_weaponforge` or a dedicated `mp_<map>` mod avoids modifying `mapstable.csv` or LUI menus, **provided** the client version accepts unsigned map `.ff` files.

### `_patch`, `mod.ff`, Loadscreen & Minimap Overrides
- **Zone trio (`BO1-to-BO2-Porter`):** `mod.ff` (loadscreen, gamesettings, menu assets), `<map>.ff` (BSP + world/model/material/image assets), and `<map>_patch.ff` (GSC/CSC map scripts).
- **Loadscreen & Minimap:** Stock loadscreens (`loadscreen_mp_<map>`) are `GfxImage` + `Material` assets in `code_post_gfx_mp.ff` (`_modtools/PrestigeClear/work/dump/code_post_gfx_mp/materials/loadscreen_mp_*.json`), and minimap images (`compass_map_mp_<map>`) + `minimap_corner` `script_origin` entities in `MapEnts` (`A_t6_mp_map_anatomy.md`) drive the overhead compass/pause map. Both can be overridden by matching asset names in `mod.ff` or `<map>.ff`.
- **Soundbanks:** Custom `.sabl`/`.sabs` files (if any) must be placed in both `<mod>/` and `<mod>/sound/` (`deploy.sh`), and total loaded `soundbank` assets must stay `<= 32` (`CLAUDE.md` §3).

---

## Bots and pathnodes

### How BO2 (T6) MP Bots Navigate
Verified locally in `<LOCAL_DUMPS>/decompiled/t6/_bot.gsc`, `storage/t6/scripts/mp/bots.gsc`, `storage/t6/scripts/mp/bots_adapter_pt6.gsc`, and `docs/BOTS.md`:
- **BO2 MP uses compiled `GameWorldMp` / `MapEnts` pathnodes — NOT a navmesh and NOT Bot Warfare waypoint files:**
  - Unlike IW4/IW5/T5 (which had no native MP bots, forcing `Bot Warfare` to ship per-map GSC waypoint tables + an in-game waypoint editor + GSC A* pathfinding), BO2 (`T6`) has **built-in Treyarch engine bot navigation** in `t6mp.exe` and `_bot.gsc`.
  - `_bot.gsc` calls native engine pathnode functions: `getnodesinradius`, `getnodesinradiussorted` (in `bots.gsc` too), `getvisiblenode`, `nodesvisible`, `findpath`, `addgoal`, `getgoal`, `cancelgoal`, `getlookaheaddist`, `getlookaheaddir`.
  - `ineedbots/t6_bot_warfare` (`storage/t6/scripts/mp/bots.gsc`, [GitHub](https://github.com/ineedbots/t6_bot_warfare)) does **not** use custom waypoint files (`waypoint` does not appear in `bots.gsc`); it wraps BO2's native `addtestclient()` / `addgoal()` system for auto-fill, team balance, difficulty, class loadouts, and jump/dropshot via `botmovementoverride`.
  - Therefore, for **17 bots** (`docs/BOTS.md`), a custom/ported BO2 MP map **must** either provide valid engine pathnodes or replace bot movement in GSC.

### How Custom Map Authors Provide Nodes
1. **`node_pathnode` entities in `MapEnts` (used by `ShepFX/BO1-to-BO2-Porter`):**
   - `LJW-Dev/OpenAssetTools` (`GameWorldMpLinker.cpp`) emits an empty `GameWorldMp` (`nodeCount = 0`, `extraNodeCount = 128`, `pathVis = nullptr`).
   - However, `ShepFX/BO1-to-BO2-Porter` (`build_kino.py`, `gameplay.py`) emits `{"classname": "node_pathnode"}` entities in `map_col.glb` → `MapEnts`. BO2's engine parses those entities from `MapEnts` and dynamically links node pairs at map load!
   - **Critical density/count limit observed by ShepFX (`gameplay.py`):** In `Stairway to Hell`, BO2 froze at `"awaiting challenge"` when ~3,300 `node_pathnode`s were placed; keeping nodes sparse (~96-unit step, ~72-unit merge, ~1,200 nodes total) loaded cleanly and allowed AI pathing. (Note also Plutonium `r4035`: *"Fix game bug that caused the game to freeze when wrong 'path' nodes were defined for the actors"*).
   - **Advantage for IW5 → BO2:** IW5 MP maps **already contain `node_pathnode` + `node_cover_*` + `node_negotiation_begin/end` entities inside `MapEnts`** (`505` nodes in `mp_dome.d3dbsp.ents`, already dumped by `OAT 0.34.1` `Unlinker.exe` per `B_iw5_map_anatomy.md`!). Translating MW3's numeric keys (`1668`/`1669`/`1677`) gives immediate candidate coordinates!
2. **Pre-baked `GameWorldMp` pathdata:** No public tool currently compiles T6 `GameWorldMp` (`pathnode_t`, `pathVis`, `smoothCache`, `nodeTree`) from scratch.
3. **Forum claim / unconfirmed for MP 17 bots:** Search results report ShepFX's BO1-to-BO2 MP ports (`Firing Range`, `Summit`) include *"full bot pathing"*, likely via `node_pathnode` in `MapEnts` (or custom `GameWorldMp`), **but** `BO1-to-BO2-Porter` only covers ZM zombies, and whether `node_pathnode`-only `MapEnts` (without pre-baked `GameWorldMp`) supports **17 MP bots** across TDM/DOM/S&D/FFA without lag or `node_negotiation` mantle errors is **not yet verified**.
4. **Script fallback (if native `node_pathnode` hits limits):** Because `t6_bot_warfare` already exposes `botmovementoverride` / `botaimoverride` (`bots_adapter_pt6.gsc`), a custom GSC A* navigator over an exported waypoint array could drive bots in `scripts/mp/` without `GameWorldMp`—though at significant scripting cost and without native engine obstacle avoidance.

---

## Precedents

### Ports into BO2 (T6)
- **`zm_ShepsNacht v1.4`** (ShepFX, Plutonium T6 ZM): Ports BO1 *Nacht der Untoten* over `zm_transit.ff` (187 MB) + `zm_transit_patch.ff` + `mod.ff` in `storage/t6/mods/zm_ShepsNacht/`. Built with `LJW-Dev/OpenAssetTools` BSP fork + customized `Husky` exporter; verified locally (`tools/MapPort/research/A_t6_mp_map_anatomy.md`).
- **`zm_ShepsKino` (*Kino der Toten*) & `zm_StairwayToHell` (*Stairway to Hell*)** (ShepFX, Plutonium T6 ZM): Full open-source pipeline published at [`ShepFX/BO1-to-BO2-Porter`](https://github.com/ShepFX/BO1-to-BO2-Porter), using `LJW-Dev/OpenAssetTools` v2.0 + patched `HuskyCli` + `read_t5_*.py` memory readers + `bake_lighting.py` (lightmap → vertex color) + `gameplay.py` (`node_pathnode` + zbarriers/doors/perks). Deploys as `mod.ff` + `zm_transit.ff` + `zm_transit_patch.ff`.
- **CraftyCritter's `T6 Custom Map Tool` & *Dust 2* PoC** ([Plutonium forum topic 42769](https://forum.plutonium.pw/topic/42769/release-t6-custom-map-tool)): Community tool/workflow integrated with OAT BSP for building standalone T6 custom maps (`Dust 2` proof of concept). *(Details beyond forum summary unverified due to Cloudflare 403).*
- **ShepFX's BO1 → BO2 MP ports (*Firing Range*, *Summit*)** ([Plutonium forum](https://forum.plutonium.pw/category/23/bo2-modding-releases-resources)): Reported in search results as standalone custom MP maps (`mp_ShepsFiringRange`, `Summit`) with minimaps, loadscreens, moving targets, and bot pathing on Plutonium T6. *(Exact `.ff` / `usermaps` / `GameWorldMp` layout unverified due to forum 403).*
- **Stock BO2 MP → ZM ports (31 maps)** (Plutonium forum): Community project porting BO2's own MP maps into ZM survival via `usermaps` (`zstandard`).

### IW4 / IW5 Ports to Other Engines (Transferable Methods)
- **`iw4x-community/iw5x-port`** ([GitHub](https://github.com/iw4x-community/iw5x-port)) & **`iw4x-community/iw3-port`** ([GitHub](https://github.com/iw4x-community/iw3-port)): Convert IW5/IW3 map assets into `iw4-open-formats` JSON/binary intermediates for IW4x ZoneBuilder. Because IW4/IW5 share the IW engine lineage, `iw5x-port`'s handling of IW5 `GfxWorld`, `clipMap_t`, material semantics, and numbered `MapEnts` script-string keys is a useful reference for material/entity translation—though it targets IW4x structs, not T6 glTF/BSP.
- **`GrayWolf` + `C2M` → Blender / T7 (BO3 Mod Tools):** GrayWolf's `--type map --map-radiant` and `--material-gdt` workflow extracts IW5 maps offline into Radiant `.map` + materials + XModels, which T7/BO3 mappers recompile with `linker`. For BO2 (`T6`), there is no Treyarch Radiant compiler, so `LJW-Dev/OpenAssetTools` v2.0's `.glb` pipeline plays the role of `cod2map`/`linker`.

---

## Candidate pipelines

Assuming an **IW5 (MW3) MP map** (e.g., `mp_dome`, `mp_hardhat`, or `mp_courtyard_ss` from `B_iw5_map_anatomy.md`) replacing a stock BO2 MP map (e.g., `mp_nuketown_2020.ff`, avoiding `mp_village` name collision) inside `storage/t6/mods/<mod>/`:

### Pipeline 1 (Recommended): Offline `GrayWolf` + `OAT 0.34.1` + Python Builder → `LJW-Dev OAT BSP 2.0`
1. **Offline Extraction (Automated):**
   - Run `GrayWolf.exe disk-export <map>.ff --game mw3 --install <IW5_DIR> --type map --map-collision` (or `--map-cast` / `.glb`) to extract world meshes (with UV1 + `COLOR_0`), `clipMap_t` brushes/terrain collision, static & dynamic model placements, `ComPrimaryLight`s, skybox, and decoded `MapEnts`.
   - Run `GrayWolf.exe` / `OAT 0.34.1 Unlinker.exe` to extract referenced IW5 `xmodel`s (`.glb`/`.obj`), `GfxImage`s (`.dds`), `material` `.json`s, `sun`/`vision` files, and `mp_<map>.d3dbsp.ents`.
2. **Offline Lightmap Baking (Optional / Semi-Automated Script):**
   - GrayWolf `0.13.0` skips `lmapCoord` (offset 28 of `GfxWorldVertex`). Either:
     - *(1a)* Start with GrayWolf's vertex `Color` + `KHR_lights_punctual` lights in `LJW-Dev OAT` (`t6-lighting-calculation`), **or**
     - *(1b)* Read IW5 `GfxWorld` vertices/lightmaps offline (via a ~100-line Python/Zonekit reader or minor GPL patch to GrayWolf's `IwMap.cpp` to emit `TEXCOORD_1`) and run `BO1-to-BO2-Porter`'s `bake_lighting.py` algorithm to bake IW5 lightmap brightness into `COLOR_0`.
3. **Conversion & Entity Mapping (Python Script + Manual Tuning):**
   - Translate IW5 materials → T6 template materials (`lit`/`lit_alphatest`/`unlit` techniquesets, DDS/IWI format checks; `BO1-to-BO2-Porter/tools/build_materials.py` as reference).
   - Convert IW5 `xmodel`s → T6 `xmodel`s (`OAT Unlinker` `.glb` → T6 `Linker`).
   - Map `MapEnts`: extract IW5 `node_pathnode` / `node_cover_*` (already `505` in `mp_dome.ents`!) into `map_col.glb` (keeping count ~`<= 1,200` and spacing ~`64–96` units), convert IW5 spawns (`mp_tdm_spawn*`, `mp_dom_spawn*`, etc.) into `LJW-Dev` `spawnpoint` nodes (`defender`/`attacker`/FFA), add `worldspawn`, `mp_global_intermission`, `minimap_corner`s, and objective structs (`hq_hardpoint`, `bombzone`, `ctf_flag_*`, etc.).
   - Write minimal `maps/mp/<target>.gsc` / `_amb.gsc` / `_fx.gsc` and `clientscripts/mp/<target>.csc` / `_amb.csc` / `_fx.csc`.
4. **BSP Compilation & Packaging:**
   - Run `LJW-Dev/OpenAssetTools` v2.0 `Linker.exe` on `mp_<target>.zone` (`>map,mp`), `mp_<target>_patch.zone`, and `mod.zone` (loadscreen + compass minimap).
   - Deploy `mod.ff`, `mp_<target>.ff`, `mp_<target>_patch.ff` to `storage/t6/mods/<mod>/`.
- **Pros:** 100% offline (no running MW3 needed, handles our Chinese/32-bit MW3 install directly), preserves `clipMap_t` brushes + terrain + `COLOR_0` + static models + decoded entities.
- **Difficulty:** High (material/shader mapping, objective entities, and bot pathing need iterative testing; requires confirming `bin4047` vs `r5124+` fastfile loading first).

### Pipeline 2: `GrayWolf --map-radiant` → Blender Cleanup / Re-authoring → `LJW-Dev OAT BSP 2.0`
1. Export IW5 map with `GrayWolf.exe ... --type map --map-radiant` or `.glb` + `<map>_import.py` into Blender (`blender`).
2. Manually clean/decimate meshes (keeping `< 65,535` verts/node), author simplified convex collision brushes (`extras.model = "brush"`), bake ambient occlusion / lightmaps to vertex colors in Blender, and place entities/spawns/pathnodes using LJW-Dev's `util.glb` helper.
3. Export `map_gfx.glb` and `map_col.glb` from Blender and link with `LJW-Dev/OpenAssetTools` v2.0.
- **Pros:** Easy visual inspection in Blender; clean collision brushes; custom lighting bake without reverse-engineering IW5 `lmapCoord`.
- **Cons:** Much more manual work per map than Pipeline 1; still needs Pipeline 1's material/xmodel/GSC scripts.
- **Difficulty:** Medium-High (higher manual labor, lower binary reverse-engineering).

### Pipeline 3: Live-Memory `Husky`/`C2M` + `Greyhound` → `LJW-Dev OAT BSP 2.0`
1. Run MW3 (`iw5mp.exe`) and load the target map; dump `.obj`/`.mtl`/`.map` with `Husky` or `C2M`, and extract images/models with `Greyhound`.
2. Manually rebuild collision (since Husky/C2M omit `clipMap_t`), manually extract/convert entities (`MapEnts` from `OAT Unlinker`), and bake lighting in Blender (since Husky drops `lmapCoord` and vertex colors).
- **Pros:** Battle-tested for BO1/BO3 mappers when offline zone readers didn't exist.
- **Cons:** **Strictly inferior to Pipeline 1 for IW5** because Husky requires a running English Steam `iw5mp.exe`, drops vertex colors, drops collision, and drops entities—all of which `GrayWolf 0.13.0` already extracts offline from disk.
- **Difficulty:** High (strictly more manual reconstruction than Pipeline 1).

---

## Sources

### Local Files & Tools Inspected
- `tools/MapPort/README.md`
- `tools/MapPort/research/A_t6_mp_map_anatomy.md`
- `tools/MapPort/research/B_iw5_map_anatomy.md`
- `tools/MapPort/work/t6_nuketown/patch_tables/mp/mapstable.csv`
- `<OAT_341>/`
- `<GRAYWOLF>/graywolf.json`
- `<GRAYWOLF>/GrayWolfLog.txt`
- `docs/BOTS.md`
- `<LOCAL_DUMPS>/decompiled/t6/_bot.gsc`
- `storage/t6/scripts/mp/bots.gsc`
- `storage/t6/scripts/mp/bots_adapter_pt6.gsc`
- `CLAUDE.md`

### Public Repositories, Documentation & Forums
- Mainline OpenAssetTools: https://github.com/Laupetin/OpenAssetTools | Docs: https://openassettools.dev/ | Release `v0.34.1`: https://github.com/Laupetin/OpenAssetTools/releases/tag/v0.34.1 | Supported Asset Types: https://github.com/Laupetin/OpenAssetTools/blob/main/docs/SupportedAssetTypes.md
- LJW-Dev OpenAssetTools BSP Fork: https://github.com/LJW-Dev/OpenAssetTools | Release `2.0`: https://github.com/LJW-Dev/OpenAssetTools/releases/tag/2.0 | Quickhull fork: https://github.com/LJW-Dev/quickhull
  - Inspected source files (`t6-lighting-calculation` / `t6-decompile-and-compile-bsp` / `compile-and-convert-bsp` branches):
    - https://raw.githubusercontent.com/LJW-Dev/OpenAssetTools/t6-lighting-calculation/src/ObjLoading/Game/T6/BSP/BSPLoaderT6.cpp
    - https://raw.githubusercontent.com/LJW-Dev/OpenAssetTools/t6-lighting-calculation/src/ObjLoading/Game/T6/BSP/BSPCreator.cpp
    - https://raw.githubusercontent.com/LJW-Dev/OpenAssetTools/t6-lighting-calculation/src/ObjLoading/Game/T6/BSP/Linker/BSPLinker.cpp
    - https://raw.githubusercontent.com/LJW-Dev/OpenAssetTools/t6-lighting-calculation/src/ObjLoading/Game/T6/BSP/Linker/ClipMapLinker.cpp
    - https://raw.githubusercontent.com/LJW-Dev/OpenAssetTools/t6-lighting-calculation/src/ObjLoading/Game/T6/BSP/Linker/GfxWorldLinker.cpp
    - https://raw.githubusercontent.com/LJW-Dev/OpenAssetTools/t6-lighting-calculation/src/ObjLoading/Game/T6/BSP/Linker/GameWorldMpLinker.cpp
    - https://raw.githubusercontent.com/LJW-Dev/OpenAssetTools/t6-lighting-calculation/src/ObjLoading/Game/T6/BSP/Linker/MapEntsLinker.cpp
    - https://raw.githubusercontent.com/LJW-Dev/OpenAssetTools/t6-lighting-calculation/src/ObjLoading/Game/T6/BSP/Linker/SkinnedVertsLinker.cpp
    - https://raw.githubusercontent.com/LJW-Dev/OpenAssetTools/t6-lighting-calculation/src/ObjCommon/BSP/BSPUtil.cpp
    - https://raw.githubusercontent.com/LJW-Dev/OpenAssetTools/t6-lighting-calculation/src/ZoneCommon/Zone/Definition/Parsing/Sequence/SequenceZoneDefinitionMetaData.cpp
    - https://raw.githubusercontent.com/LJW-Dev/OpenAssetTools/t6-decompile-and-compile-bsp/src/ObjWriting/Game/T6/BSP/BSPDumperT6.cpp
    - https://raw.githubusercontent.com/LJW-Dev/OpenAssetTools/compile-and-convert-bsp/src/ObjLoading/Game/T6/BSP/Compiler/BSPCompiler.cpp
- GrayWolf: https://github.com/Kenshin9977/GrayWolf | Releases: https://github.com/Kenshin9977/GrayWolf/releases | README: https://raw.githubusercontent.com/Kenshin9977/GrayWolf/master/README.md
  - Inspected source files:
    - https://raw.githubusercontent.com/Kenshin9977/GrayWolf/master/src/GrayWolf/GrayWolf/Games/IW5/DiskGame.cpp
    - https://raw.githubusercontent.com/Kenshin9977/GrayWolf/master/src/GrayWolf/GrayWolf/Games/IW4/IwDiskZone.h
    - https://raw.githubusercontent.com/Kenshin9977/GrayWolf/master/src/GrayWolf/GrayWolf/Games/IW4/IwMap.cpp
    - https://raw.githubusercontent.com/Kenshin9977/GrayWolf/master/src/GrayWolf/GrayWolf/MapScene.h
- Husky, Greyhound & C2M:
  - https://github.com/Scobalula/Husky | https://raw.githubusercontent.com/Scobalula/Husky/master/src/Husky/Husky/Games/ModernWarfare3.cs | https://raw.githubusercontent.com/Scobalula/Husky/master/src/Husky/Husky/FileFormats/WavefrontOBJ.cs
  - https://github.com/Scobalula/Greyhound
  - https://github.com/sheilan102/C2M
- ShepFX BO1-to-BO2 Porter: https://github.com/ShepFX/BO1-to-BO2-Porter
  - https://raw.githubusercontent.com/ShepFX/BO1-to-BO2-Porter/main/README.md
  - https://raw.githubusercontent.com/ShepFX/BO1-to-BO2-Porter/main/tools/bake_lighting.py
  - https://raw.githubusercontent.com/ShepFX/BO1-to-BO2-Porter/main/tools/build_kino.py
  - https://raw.githubusercontent.com/ShepFX/BO1-to-BO2-Porter/main/tools/gameplay.py
  - https://raw.githubusercontent.com/ShepFX/BO1-to-BO2-Porter/main/tools/glb.py
  - https://raw.githubusercontent.com/ShepFX/BO1-to-BO2-Porter/main/tools/link.sh
  - https://raw.githubusercontent.com/ShepFX/BO1-to-BO2-Porter/main/tools/deploy.sh
  - https://raw.githubusercontent.com/ShepFX/BO1-to-BO2-Porter/main/tools/mapcfg.py
- Bot Warfare & Precedents:
  - https://github.com/ineedbots/t6_bot_warfare | PR #45: https://github.com/ineedbots/t6_bot_warfare/pull/45
  - https://github.com/iw4x-community/iw5x-port | https://github.com/iw4x-community/iw3-port
  - https://github.com/JezuzLizard/t6-fastfile-mods
- Plutonium Docs & Forum:
  - https://plutonium.pw/docs/modding/loading-mods/
  - https://plutonium.pw/docs/changelog/
  - https://forum.plutonium.pw/topic/42769/release-t6-custom-map-tool
  - https://forum.plutonium.pw/category/23/bo2-modding-releases-resources

---

## Unconfirmed

The following items come from search summaries, forum snippets (blocked for direct scraping by Cloudflare `HTTP 403`), or cross-mode extrapolations and **must be verified locally before committing to full map conversion**:

1. **Plutonium `r4047` (`bin4047/`) unsigned custom/replacement map `.ff` loading:** The Plutonium changelog explicitly notes under **`r5124`** that *"T6: Custom maps will now correctly load, unsigned FastFiles can now be loaded when a mod is loaded (`fs_game` dvar needs to be populated)"* and under **`r4837`** that `usermaps` downloading was added. Whether our older portable `r4047` client (`bin4047/`) can load a replacement `mp_<stock>.ff` (or even `zm_ShepsNacht`'s `zm_transit.ff`) in `storage/t6/mods/<mod>/` has **not** been tested locally.
2. **Real lightmaps in `zm_ShepsNacht v1.4` vs vertex-baked lighting:** `zm_ShepsNacht` credits state *"Lighting v1.3 uses real lightmaps rebuilt from Black Ops lighting data"* and its `zm_transit.ff` ships `3` `*lightmap*` and `32` `*reflection_probe*` images, whereas `LJW-Dev/OpenAssetTools` (`t6-lighting-calculation`) hardcodes `lmapCoord = (0,0)` and `ShepFX/BO1-to-BO2-Porter` bakes lightmap brightness into `COLOR_0`. We could not inspect the exact mechanism used by `zm_ShepsNacht v1.3+`.
3. **17 MP bots on `node_pathnode`-only `MapEnts` (`GameWorldMp.nodeCount = 0`):** ShepFX's ZM ports prove `node_pathnode` entities in `MapEnts` work up to ~1,200 nodes in `oat-bsp-2.0` (freezing at ~3,300). Forum search results claim ShepFX's BO1-to-BO2 MP ports (*Firing Range*, *Summit*) include *"full bot pathing"*, and `t6_bot_warfare` relies on native engine pathnodes, **but** we could not directly inspect those MP forum posts or test whether 17 MP bots navigate `node_pathnode`-only `MapEnts` reliably across TDM/DOM/S&D/FFA without a pre-baked `GameWorldMp` `pathVis`/`nodeTree`.
4. **Standalone `usermaps/` + `mapstable.csv` UI listing on MP:** Forum summaries state CraftyCritter's `T6 Custom Map Tool` (`topic/42769`) and ShepFX's *Firing Range* / *Summit* load as standalone MP maps via `usermaps/` + `mods/` (`r5124+`), rather than overwriting stock maps. Exact `mod.ff` / `mapstable.csv` / LUI menu changes could not be inspected directly due to forum `HTTP 403`.
5. **`LJW-Dev/OpenAssetTools` v2.0 binary internals:** Release `2.0` (`github.com/LJW-Dev/OpenAssetTools/releases/tag/2.0`) has no downloadable asset list exposed in the scraped release HTML (assets may be linked externally or on an attached branch/commit), so exact differences between the compiled `v2.0` binary used by `BO1-to-BO2-Porter` and the `t6-lighting-calculation` source branch are unverified until inspected locally.
6. **IW5 `GrayWolf` `MapScene` fidelity on all 36 MW3 maps:** `GrayWolf 0.13.0` has not yet been tested locally on `mp_dome.ff` (`--type map`); whether any MW3 `.ff` triggers missing shared assets (`common_mp.ff` XModels/images), `LayerWeights` shader mismatches, or malformed collision brushes is unverified until run.
