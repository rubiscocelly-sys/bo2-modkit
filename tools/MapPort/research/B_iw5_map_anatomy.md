# Modern Warfare 3 (IW5) Multiplayer Map Anatomy & Comparison with Black Ops 2 (T6)

This report dissects all 36 Call of Duty: Modern Warfare 3 (IW5) multiplayer map fastfiles present in the local read-only installation (`16` base maps under `zone/chinese/` and `20` DLC/Face Off maps under `zone/dlc/`), evaluates what OpenAssetTools (OAT) `0.34.1` (`Unlinker.exe`) exports from `mp_dome.ff`, compares IW5 vs T6 BSP-related asset struct layouts in the upstream OAT headers, and ranks MW3 maps as initial port candidates to override an existing Black Ops 2 (T6) multiplayer map.

---

## Asset inventory

`Unlinker.exe --list --skip-obj --no-color` succeeded (`exit 0`) on all **36** non-loadscreen MW3 MP fastfiles (`mp_*.ff`, excluding `*_load.ff` which are 24,597-byte loadscreen zones). Raw listings are saved under `tools/MapPort/work/iw5_lists/<map>.txt` and aggregated into `tools/MapPort/research/B_iw5_inventory.json`.

Every single one of the 36 MW3 MP fastfiles contains exactly `1` each of `gfxworld`, `clipmap`, `comworld`, `mapents`, `fxworld`, `glassworld`, `impactfx`, and `0` of `pathdata`, `addonmapents`, or `vehicletrack`. Every map except `mp_interchange` (`lightdef: 0`) contains `lightdef: 1`.

### All 36 MW3 MP Fastfiles

| Map | Zone | Size (MB) | `image` | `material` | `xmodel` | `xmodelsurfs` | `fx` | `physcollmap` | `sound` | `scriptfile` | `rawfile` | `lightdef` | Extra (`weapon`/`tracer`/`menu`) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `mp_courtyard_ss` | `dlc` | 42.92 | 816 | 403 | 170 | 334 | 170 | 2 | 180 | 7 | 5 | 1 | — |
| `mp_hillside_ss` | `dlc` | 42.54 | 1361 | 702 | 450 | 871 | 274 | 80 | 184 | 11 | 5 | 1 | `menu`: 4, `menulist`: 1 |
| `mp_six_ss` | `dlc` | 51.35 | 956 | 459 | 300 | 619 | 179 | 26 | 201 | 29 | 5 | 1 | — |
| `mp_aground_ss` | `dlc` | 51.50 | 1031 | 498 | 263 | 525 | 193 | 21 | 189 | 7 | 5 | 1 | — |
| `mp_burn_ss` | `dlc` | 52.88 | 846 | 406 | 202 | 412 | 182 | 19 | 185 | 8 | 5 | 1 | — |
| `mp_restrepo_ss` | `dlc` | 53.12 | 1174 | 591 | 426 | 857 | 217 | 34 | 220 | 11 | 5 | 1 | `weapon`: 1, `tracer`: 1 |
| `mp_dome` | `chinese` | 57.59 | 1112 | 580 | 317 | 649 | 232 | 36 | 213 | 23 | 6 | 1 | — |
| `mp_moab` | `dlc` | 58.74 | 1251 | 636 | 358 | 741 | 207 | 22 | 213 | 9 | 5 | 1 | — |
| `mp_alpha` | `chinese` | 59.10 | 1509 | 726 | 419 | 875 | 229 | 41 | 195 | 7 | 6 | 1 | — |
| `mp_nola` | `dlc` | 59.45 | 1744 | 939 | 562 | 1136 | 240 | 45 | 209 | 8 | 5 | 1 | — |
| `mp_lambeth` | `chinese` | 59.97 | 1532 | 732 | 462 | 946 | 253 | 45 | 208 | 10 | 6 | 1 | — |
| `mp_hardhat` | `chinese` | 60.85 | 1231 | 609 | 309 | 629 | 266 | 34 | 222 | 29 | 5 | 1 | — |
| `mp_paris` | `chinese` | 64.41 | 1853 | 949 | 692 | 1398 | 300 | 71 | 192 | 7 | 6 | 1 | — |
| `mp_terminal_cls` | `dlc` | 64.49 | 1792 | 929 | 623 | 1296 | 283 | 97 | 226 | 15 | 5 | 1 | — |
| `mp_bootleg` | `chinese` | 66.48 | 1575 | 760 | 397 | 797 | 304 | 64 | 233 | 10 | 6 | 1 | — |
| `mp_qadeem` | `dlc` | 68.96 | 1561 | 883 | 524 | 1074 | 259 | 57 | 232 | 14 | 5 | 1 | — |
| `mp_seatown` | `chinese` | 69.06 | 1871 | 926 | 650 | 1317 | 265 | 94 | 215 | 22 | 6 | 1 | — |
| `mp_roughneck` | `dlc` | 69.21 | 1494 | 750 | 526 | 1076 | 215 | 29 | 252 | 8 | 5 | 1 | `menu`: 1, `menulist`: 1 |
| `mp_crosswalk_ss` | `dlc` | 70.79 | 1792 | 943 | 582 | 1152 | 232 | 82 | 231 | 9 | 5 | 1 | — |
| `mp_park` | `dlc` | 71.73 | 1498 | 807 | 381 | 817 | 282 | 19 | 212 | 8 | 5 | 1 | `weapon`: 1, `tracer`: 1, `menu`: 4, `menulist`: 1 |
| `mp_morningwood` | `dlc` | 72.58 | 1806 | 917 | 616 | 1222 | 288 | 88 | 210 | 6 | 5 | 1 | — |
| `mp_exchange` | `chinese` | 73.07 | 1866 | 954 | 526 | 1051 | 289 | 39 | 224 | 6 | 6 | 1 | — |
| `mp_italy` | `dlc` | 73.38 | 1628 | 794 | 491 | 977 | 254 | 62 | 230 | 8 | 5 | 1 | — |
| `mp_overwatch` | `dlc` | 73.74 | 1745 | 1006 | 542 | 1106 | 257 | 31 | 211 | 12 | 5 | 1 | `menu`: 4, `menulist`: 1 |
| `mp_underground` | `chinese` | 73.88 | 1913 | 937 | 561 | 1126 | 287 | 75 | 240 | 10 | 6 | 1 | — |
| `mp_carbon` | `chinese` | 76.07 | 1599 | 836 | 593 | 1223 | 332 | 88 | 253 | 29 | 6 | 1 | — |
| `mp_radar` | `chinese` | 76.17 | 1616 | 837 | 535 | 1110 | 287 | 66 | 242 | 14 | 5 | 1 | — |
| `mp_boardwalk` | `dlc` | 76.66 | 1598 | 919 | 624 | 1296 | 241 | 47 | 237 | 11 | 5 | 1 | — |
| `mp_shipbreaker` | `dlc` | 77.02 | 1618 | 839 | 401 | 791 | 260 | 34 | 247 | 13 | 5 | 1 | — |
| `mp_bravo` | `chinese` | 79.05 | 1638 | 787 | 408 | 823 | 259 | 40 | 207 | 14 | 5 | 1 | — |
| `mp_meteora` | `dlc` | 79.73 | 1070 | 519 | 311 | 624 | 241 | 51 | 246 | 10 | 5 | 1 | — |
| `mp_cement` | `dlc` | 90.16 | 1601 | 788 | 496 | 1030 | 213 | 32 | 251 | 19 | 5 | 1 | `menu`: 4, `menulist`: 1 |
| `mp_plaza2` | `chinese` | 91.48 | 1840 | 929 | 590 | 1207 | 278 | 52 | 220 | 8 | 6 | 1 | — |
| `mp_village` | `chinese` | 97.27 | 1525 | 787 | 510 | 1034 | 335 | 74 | 209 | 8 | 5 | 1 | — |
| `mp_interchange` | `chinese` | 97.82 | 1247 | 626 | 368 | 741 | 225 | 32 | 197 | 8 | 6 | 0 | — |
| `mp_mogadishu` | `chinese` | 83.15 | 1677 | 803 | 556 | 1110 | 249 | 68 | 240 | 7 | 6 | 1 | `weapon`: 1, `tracer`: 1 |

*(Note: `mp_interchange` is the sole map with `lightdef: 0`. Full per-asset counts for all 36 maps are in `B_iw5_inventory.json`.)*

Every inspected map (`mp_dome`, `mp_alpha`, `mp_hardhat`, `mp_village`, `mp_courtyard_ss`, `mp_terminal_cls`, `mp_seatown`) includes `16` configstring CSVs (`stringtable, mp/configstrings/cs_pc_<map>_<gametype>.csv`) covering all 16 IW5 MP gametypes: `conf`, `ctf`, `dd`, `dm`, `dom`, `grnd`, `gun`, `infect`, `jugg`, `koth`, `oic`, `sab`, `sd`, `tdef`, `tjugg`, `war`.

---

## Dump formats

Running `Unlinker.exe --no-color -o tools/MapPort/work/iw5_dome "<MW3_GAME>/zone/chinese/mp_dome.ff"` exited `0` (with `0` warnings and `1147` stderr shader-data errors `Cannot dump shader ... as its data is not loaded`). What OAT `0.34.1` actually wrote for `mp_dome.ff`:

- **Readable / structured non-BSP assets**:
  - `images/`: `1083` `.dds` files (note: `mp_dome` lists `1112` `image` assets; remaining entries are missing/shared/lightmap or IWD-backed references).
  - `materials/`: `527` `.json` files; `xmodel/`: `307` `.json` files; `model_export/`: `730` `.glb` files (per-LOD meshes of individual `xmodel`s, **not** map placement); `xanim/`: `16` raw binary files; `physic/`: `14` files; `sound/`: `56` `.wav` files; `mp/`: `16` `.csv` files; `sun/mp_dome.sun` (574 B text); `vision/mp_dome.vision` (text); `maps/mp/mp_dome_fx.gsc` (2,674 B text); `maps/createfx/mp_dome_fx.gsc` (27,994 B text); `maps/createart/mp_dome_fog.gsc` (309 B text); `*.gscbin` (`23` compiled IW5 GSC binaries); `zone_source/mp_dome.zone` (287,316 B zone manifest).
- **BSP / World asset dump behavior in OAT `0.34.1`**:
  Verified both empirically on `tools/MapPort/work/iw5_dome/` and in upstream [`src/ObjWriting/Game/IW5/ObjWriterIW5.cpp`](https://github.com/Laupetin/OpenAssetTools/blob/master/src/ObjWriting/Game/IW5/ObjWriterIW5.cpp):

| Asset Type (`mp_dome`) | OAT `0.34.1` Output | Format / Path | Upstream Dumper Status (`ObjWriterIW5.cpp`) |
|---|---|---|---|
| `gfxworld` (`maps/mp/mp_dome.d3dbsp`) | **Nothing written** | — | `// REGISTER_DUMPER(AssetDumperGfxWorld)` (commented out) |
| `clipmap` (`maps/mp/mp_dome.d3dbsp`) | **Nothing written** | — | `// REGISTER_DUMPER(AssetDumperclipMap_t)` (commented out) |
| `comworld` (`maps/mp/mp_dome.d3dbsp`) | **Nothing written** | — | `// REGISTER_DUMPER(AssetDumperComWorld)` (commented out) |
| `fxworld` (`maps/mp/mp_dome.d3dbsp`) | **Nothing written** | — | `// REGISTER_DUMPER(AssetDumperFxWorld)` (commented out) |
| `glassworld` (`maps/mp/mp_dome.d3dbsp`) | **Nothing written** | — | `// REGISTER_DUMPER(AssetDumperGlassWorld)` (commented out) |
| `mapents` (`maps/mp/mp_dome.d3dbsp`) | **Readable text** | `maps/mp/mp_dome.d3dbsp.ents` (148,496 B) | `map_ents::DumperIW5` active (dumps `entityString` only; **not** `MapTriggers`/`ClientTriggers`) |
| `lightdef` (`light_point_linear`) | **Raw binary (18 B)** | `lights/light_point_linear` (`b'bfalloff_linear\x00b\x00'`) | `light_def::DumperIW5` writes `attenuation.samplerState`, `attenuation.image->name`, `cucoloris.samplerState`, `cucoloris.image->name` |

### Can OAT `0.34.1` export usable map geometry, collision, lightmaps, or static model placement?

**No — none of the four.**
1. **`GfxWorld` world geometry (`vd.vertices`, `indices`, `dpvs.surfaces`, `models` brushmodels)**: **Not exported.** OAT exports individual `xmodel` `.glb` meshes into `model_export/`, not the world BSP mesh.
2. **`clipMap_t` collision (`ClipInfo` brushes/planes/sides, `verts`/`triIndices` terrain triangles, `cmodels` submodels, `DynEntityDef`, `MapTriggers`)**: **Not exported.** Neither `clipmap` nor `physcollmap` nor the binary trigger hull/slab tables inside `MapEnts` (`trigger`, `clientTrigger`) are dumped.
3. **Lightmaps & lightgrid**: **Not exported as BSP mappings.** Even if lightmap `GfxImage`s exist in `images/*.dds`, `GfxWorldDraw.lightmaps`, `GfxWorldVertex.lmapCoord`, `GfxSurface.laf.lightmapIndex`, and `GfxLightGrid` are never written, so you cannot tell which surface or vertex maps to which lightmap texel or lightgrid entry.
4. **Static model instances (`GfxWorldDpvsStatic.smodelDrawInsts` / `clipMap_t.staticModelList`)**: **Not exported.** Only `script_model` entities (`275` in `mp_dome.d3dbsp.ents`) appear in `.ents`; the hundreds/thousands of static `GfxStaticModelDrawInst` placements baked into the BSP are inside `GfxWorld`/`clipMap_t` and are completely absent from OAT's output.

### `mp_dome.d3dbsp.ents` Analysis (`1,178` entities)

In IW5, `MapEnts.entityString` encodes entity keys as **numeric token IDs** rather than plaintext key strings (e.g. `1668` = `classname`, `1669` = `origin`, `1677` = `angles`, `1670` = `model`, `1672` = `target`, `1673` = `targetname`, `11848` = `script_gameobjectname`, `1782`/`1783` = trigger `radius`/`height`). Translating key `1668` across all `1,178` entities in `mp_dome.d3dbsp.ents`:

- **Pathnode / AI navigation entities (`505` total — stored in `MapEnts`, not a separate asset)**:
  - `node_pathnode`: `327`
  - `node_cover_left`: `70`
  - `node_cover_right`: `64`
  - `node_cover_stand`: `16`
  - `node_cover_crouch`: `16`
  - `node_concealment_stand`: `6`
  - `node_negotiation_begin`: `6`
  - `node_negotiation_end`: `6`
- **Spawn classnames by gametype (`206` spawn entities + `2` globals)**:
  - Global / SP fallback: `worldspawn` (`1`), `mp_global_intermission` (`1`), `info_player_start` (`1`)
  - FFA (`dm` / `gun` / `oic`): `mp_dm_spawn` (`16`)
  - TDM / Kill Confirmed / Infected / Juggernaut (`war` / `conf` / `infect` / `jugg` / `tjugg`): `mp_tdm_spawn` (`16`), `mp_tdm_spawn_allies_start` (`16`), `mp_tdm_spawn_axis_start` (`16`)
  - Domination (`dom`): `mp_dom_spawn` (`16`), `mp_dom_spawn_allies_start` (`12`), `mp_dom_spawn_axis_start` (`12`)
  - Capture the Flag (`ctf`): `mp_ctf_spawn_allies` (`7`), `mp_ctf_spawn_axis` (`7`), `mp_ctf_spawn_allies_start` (`9`), `mp_ctf_spawn_axis_start` (`9`)
  - Demolition (`dd`): `mp_dd_spawn_attacker` (`7`), `mp_dd_spawn_defender` (`8`), `mp_dd_spawn_attacker_start` (`9`), `mp_dd_spawn_defender_start` (`9`)
  - Sabotage (`sab`): `mp_sab_spawn_allies` (`7`), `mp_sab_spawn_axis` (`7`), `mp_sab_spawn_allies_start` (`9`), `mp_sab_spawn_axis_start` (`9`)
  - Search & Destroy (`sd`): `mp_sd_spawn_attacker` (`9`), `mp_sd_spawn_defender` (`9`)
- **Gameplay / Dynamic / Scripted entities (`464` total)**:
  - `script_model`: `275` (275 entities have `2814` / placement data; note `0` plaintext `"model"` keys — IW5 uses `1670`)
  - `script_origin`: `63`
  - `script_brushmodel`: `36` (`airdrop_pallet` ×3, `bombzone` ×2, `hq` ×10, `sab` ×2, `dd_bombzone_clip_*` ×3, `pf*_auto1` ×16 referencing `*1`..`*36`)
  - `script_struct_heli`: `30`
  - `trigger_use_touch`: `15` (S&D/Demolition/Sabotage bombzones)
  - `trigger_multiple`: `13` (`radiotrigger` ×5, `delete_on_load` ×4, `grnd_zone` ×1, `sd_bomb_pickup_trig` ×1, `sab_bomb_pickup_trig` ×1, `remote_uav_range` ×1)
  - `trigger_radius`: `7` (`flag_primary` Domination ×3, `ctf_trig_*`/`ctf_zone_*` ×4)
  - `script_struct`: `5`
  - `trigger_hurt`: `1`

---

## Struct differences

Comparison of asset layouts from OpenAssetTools headers:
- IW5: [`src/Common/Game/IW5/IW5_Assets.h`](https://github.com/Laupetin/OpenAssetTools/blob/master/src/Common/Game/IW5/IW5_Assets.h)
- T6: [`src/Common/Game/T6/T6_Assets.h`](https://github.com/Laupetin/OpenAssetTools/blob/master/src/Common/Game/T6/T6_Assets.h)

### 1. `clipMap_t` (IW5 `L1967-2005` vs T6 `L1064-1106`)

| Sub-component | IW5 (`IW5_Assets.h`) | T6 (`T6_Assets.h`) | Compatibility / Delta |
|---|---|---|---|
| `ClipInfo` (`IW5 L1741` vs `T6 L1021`) | Has `numBrushEdges`/`brushEdges` (`cbrushedge_t*`); `cbrush_t` (`L1727`) stores `numsides`, `glassPieceIndex`, `sides`, `baseAdjacentSide`, `axialMaterialNum[2][3]`, `firstAdjacentSideOffsets[2][3]`, `edgeCount[2][3]` | Drops `brushEdges`; adds `numBrushVerts`/`brushVerts` (`vec3_t*`) and `nuinds`/`uinds` (`uint16_t*`); `cbrush_t` (`L3240`) embeds `mins`, `contents`, `maxs`, `numsides`, `sides`, `axial_cflags[2][3]`, `axial_sflags[2][3]`, `numverts`, `verts` | **Incompatible layout.** IW5 stores adjacency edges + `glassPieceIndex` + separate `brushBounds`/`brushContents`; T6 embeds AABB/contents directly in `cbrush_t` and adds brush vertex/uind arrays. |
| `cStaticModel_s` (`IW5 L1761` vs `T6 L3264`) | `xmodel`, `origin`, `invScaledAxis[3][3]`, `Bounds absBounds` | Adds `cStaticModelWritable writable`, `int contents`, `absmin`/`absmax` instead of `Bounds` | **Breaking change** (new `contents` field & `writable` header). |
| `cLeaf_t` / `cLeaf_s` (`IW5 L1775` vs `T6 L1043`) | `Bounds bounds`, `leafBrushNode` | `vec3_t mins/maxs`, `leafBrushNode`, **adds `int16_t cluster`** | T6 re-introduces BSP PVS `cluster` on collision leaves. |
| Collision triangles & borders | `triIndices` (`unsigned short*`), `triEdgeIsWalkable`, **has `borderCount`/`borders` (`CollisionBorder*`)** | `triIndices` (`uint16_t (*)[3]`), `triEdgeIsWalkable`, **no `borders`** | `CollisionPartition` & `CollisionAabbTree` match conceptually, but `borders` are removed in T6. |
| PVS Visibility | **Absent** | **`numClusters`, `clusterBytes`, `char* visibility`, `int vised`** | T6 adds full Quake-style cluster PVS visibility in `clipMap_t`. |
| `MapEnts` pointer | `MapEnts* mapEnts` | `MapEnts* mapEnts` | Maps 1:1 as asset pointer. |
| `Stage` & `SModelAabbNode` | Has `stages`, `stageCount`, `stageTrigger`, `smodelNodeCount`, `smodelNodes` | **Removed from `clipMap_t`** | IW5-only fields. |
| Dynamic entities (`DynEntityDef` etc.) | `dynEntCount[2]` (`DYNENT_COLL_COUNT=2`), `DynEntityDef` (`L1916`) has `hinge` (`DynEntityHingeDef*`), `PhysMass mass`; no `dynEntServerList` | `originalDynEntCount`, `dynEntCount[4]`, adds `dynEntServerList[2]`, `num_constraints`/`constraints` (`PhysConstraint*`), `max_ropes`/`ropes` (`rope_t*`); `DynEntityDef` (`L3318`) drops `hinge`/`mass`, adds `destroyedxModel`, `destroySound`, `destroyPieces`, `physConstraints[4]`, `flags`, `targetname`, `target` | **Incompatible.** T6 adds server dynents, constraints, ropes, and destructible pieces/sounds. |
| Bounding box brush | **Absent** | `cbrush_t* box_brush`, `cmodel_t box_model` | T6-only. |

### 2. `GfxWorld` (IW5 `L2814-2859` vs T6 `L1344-1422`)

`GfxWorld` has the **largest divergence** between IW5 (DX9 SM3.0 forward/lightmapped renderer) and T6 (DX11 deferred/clustered/streaming renderer):

- **Top-level additions in T6 (`T6_Assets.h L1344-1422`)**:
  - `GfxWorldStreamInfo streamInfo` (`GfxStreamingAabbTree*`, `leafRefs`) for texture/geometry streaming.
  - `const char* skyBoxModel`, `SunLightParseParams sunParse`, `GfxLight* sunLight` embedded directly in `GfxWorld` (replacing IW5's separate `sun/*.sun` rawfile reliance and `skies` array).
  - Volumetric & post-processing systems absent in IW5: `coronas`, `shadowMapVolumes`, `exposureVolumes`, `worldFogVolumes`, `worldFogModifierVolumes`, `lutVolumes`, `GfxSkyDynamicIntensity`, `waterDirection` / `waterBuffers[2]` / `waterMaterial` / `coronaMaterial` / `ropeMaterial` / `lutMaterial`, `occluders` (`Occluder*`), `outdoorBounds`, `lightingFlags`, `lightingQuality`.
  - Siege skinning (`numSiegeSkinInsts`, `SSkinInstance*`) and `heroLights` + `heroLightTree` (IW5 only has flat `heroOnlyLights`).
- **World Vertex & Draw Buffers (`GfxWorldDraw`: IW5 `L2548` vs T6 `L1231`)**:
  - IW5 uses a single interleaved `GfxWorldVertex` stream (`vd.vertices` with `xyz`, `binormalSign`, `color`, `texCoord`, `lmapCoord`, `normal`, `tangent` = 44 bytes/vert) plus optional `vld.data` (`vertexLayerData`) for blend layers.
  - T6 splits vertex data into two DX11-aligned raw buffers (`vd0.data` / `vd1.data` with `ID3D11Buffer* vb`, plus `srfTriangles_t.vertexDataOffset0`/`1` in `T6 L3901`), and adds `void* indexBuffer` (`ID3D11Buffer*`).
- **Lightmaps (`GfxLightmapArray`: IW5 `L2519` vs T6 `L3754`)**:
  - Both store `GfxImage* primary` and `GfxImage* secondary`, and `GfxSurface` references `lightmapIndex`. However, T6 removes `lightmapOverridePrimary`/`Secondary`, uses different `GfxSurface` layout (`T6 L3914` embeds `bounds[2]` directly instead of a separate `surfacesBounds` array, and puts `srfTriangles_t` offsets into `vd0`/`vd1`), and encodes lightmap/radiosity data for T6's shader pipeline (`vertexDataOffset0`/`1` + `GfxStaticModelLmapVertexInfo` on static models).
- **Reflection Probes (`GfxReflectionProbe`: IW5 `L2504` vs T6 `L3744`)**:
  - IW5 stores `GfxImage** reflectionProbes` separately from `GfxReflectionProbe* reflectionProbeOrigins` (`float origin[3]`) plus `reflectionProbeReferenceOrigins`/`References`.
  - T6 embeds `GfxLightingSH lightingSH` (3× `vec4_t` spherical harmonics `V0`, `V1`, `V2`), `GfxImage* reflectionImage`, `GfxReflectionProbeVolumeData* probeVolumes` (oriented 6-plane box volumes), and `mipLodBias` directly into `GfxReflectionProbe` (`L3744`).
- **LightGrid (`GfxLightGrid`: IW5 `L2583` vs T6 `L1253`)**:
  - Core 2D-row-indexed 3D grid (`mins[3]`, `maxs[3]`, `rowAxis`, `colAxis`, `rowDataStart`, `rawRowData`, `entries`, `colors` 56×3 RGB) is structurally similar, **but** T6 adds `float offset`, replaces `hasLightRegions`/`useSkyForLowZ` with `GfxCompressedLightGridCoeffs* coeffs` (`uint16_t coeffs[9][3]` SH coefficients), and adds `skyGridVolumes` (`GfxSkyGridVolume*`). `GfxLightGridEntry` changes `needsTrace` (IW5) to `visibility` (T6).
- **Cells, Portals & AABB Trees (`GfxCell` / `GfxPortal` / `GfxAabbTree`)**:
  - IW5 separates `GfxWorld.aabbTrees` (`GfxCellTree128*`) from `cells`; `GfxPortal` (`IW5 L2483`) references `unsigned short cellIndex`; `GfxCell` (`IW5 L2493`) has `reflectionProbeReferences`.
  - T6 embeds `aabbTreeCount`/`aabbTree` directly inside `GfxCell` (`T6 L3725`); `GfxPortal` (`T6 L6474`) uses `GfxCell* cell` pointer, `DpvsPlane` with `char side[3]`, and `vec3_t bounds[2]`; `GfxAabbTree` (`T6 L6445`) drops `surfaceCountNoDecal`/`startSurfIndexNoDecal`.
- **Static Models (`GfxStaticModelDrawInst`: IW5 `L2749` vs T6 `L3946`, plus `GfxWorldDpvsStatic`)**:
  - Both share `GfxPackedPlacement` (`origin`, `axis[3][3]`, `scale`), `XModel* model`, `cullDist` (`uint16` in IW5 vs `float` in T6), `lightingHandle`, `reflectionProbeIndex`, `primaryLightIndex`, `flags`.
  - T6 removes `firstMtlSkinIndex`, `groundLighting`, `cacheId[4]`, and **adds** `invScaleSq`, `colorsIndex`, `GfxLightingSHQuantized lightingSH` (3× `uint16[4]`), `smid`, and `GfxStaticModelLmapVertexInfo lmapVertexInfo[4]` (per-LOD vertex lightmap color buffers!). T6 `GfxWorldDpvsStatic` (`L1300`) also drops `surfacesBounds`, merges `shadowCasterSurfs`, adds `smodelVisDataCameraSaved`/`surfaceVisDataCameraSaved`, `surfaceCastsShadow`, and `smodelCastsShadow`.

### 3. `ComWorld` & `GfxLightDef` (`IW5 L2026` vs `T6 L1108`)

- **`ComWorld`**: **1:1 layout!** Both IW5 (`L2026`) and T6 (`L1108`) contain identical fields: `const char* name`, `int isInUse`, `unsigned int primaryLightCount`, `ComPrimaryLight* primaryLights`.
- **`ComPrimaryLight`**: **Minor delta.** In T6 (`L3640-3657`, partially seen at `L3650`), T6 adds shadow/cookie/projection fields (`aAbB`, `cookieControl0..2`, `viewMatrix`, `projMatrix`, `GfxLightDef* def` pointer instead of IW5's `const char* defName`).
- **`GfxLightDef`**: IW5 (`L2867`) has `attenuation` + `cucoloris` (`GfxLightImage`); T6 (`L1430`) drops `cucoloris` (keeping only `name`, `attenuation`, `lmapLookupStart`).

### 4. `MapEnts` (`IW5 L2283-2290` vs `T6 L1152-1158`)

- Both share `name`, `entityString`, `numEntityChars`, and `MapTriggers trigger` (`TriggerModel`, `TriggerHull`, `TriggerSlab` are **1:1 identical** between `IW5 L1834-1864` and `T6 L1142-1150`!).
- **Delta**: IW5 `MapEnts` includes `ClientTriggers clientTrigger` (`L2269-2281`); T6 `MapEnts` removes `clientTrigger` from the struct (`L1152-1158`).
- **Entity string semantics**: IW5 `entityString` uses numeric token IDs (`1668` for `classname`, etc.) and embeds `node_*` pathnode entities inside `entityString`; T6 expects T6 entity key/classname conventions and loads pathnodes from `GameWorldMp`.

### 5. `GlassWorld` / `FxWorld` (IW5) vs `Glasses` (T6)

- IW5 splits shatterable glass across **two** BSP-named assets: `GlassWorld` (`IW5 L2062`, server/collision `G_GlassData*`) and `FxWorld` (`IW5 L2419`, client `FxGlassSystem` with `FxGlassDef`, `FxGlassPiecePlace`, etc.).
- T6 removes `GlassWorld` and `FxWorld` from `XAssetHeader` (`T6 L252-307`) and replaces them with `Glasses` (`T6 L1990`, `numGlasses`, `Glass* glasses`, `workMemory`, `maxGroups`, `maxShards`, etc.). (Note: `mp_carrier.ff` in BO2 even has `glasses: 0`, showing glass is optional in T6.)

### 6. T6-Only Map Assets (`GameWorldMp`, `XGlobals`, `SkinnedVertsDef`)

- **`GameWorldMp` (`T6 L1136-1140`)**: Wraps `PathData path` (`nodeCount`, `originalNodeCount`, `pathnode_t* nodes`, `pathbasenode_t* basenodes`, `visBytes`/`pathVis`, `smoothBytes`/`smoothCache`, `nodeTree`). IW5 *defines* `PathData` (`IW5 L2204`) for SP, **but zero (0/36) IW5 MP maps contain a `pathdata` asset** — IW5 MP maps store raw `node_*` entities in `MapEnts` instead (`505` nodes in `mp_dome`), meaning bots/AI in T6 require building a compiled `GameWorldMp` (`PathData`) with `pathVis`/`smoothCache`/`nodeTree` (or T6 navmesh/bot waypoints).
- **`XGlobals` (`T6 L1968-1982`)**: Per-map memory/streaming/cinematic budgets (`xanimStreamBufferSize`, `cinematicMaxWidth`/`Height`, `extracamResolution`, `screenClearColor`, `gumps[32]`, `overlays[32]`). Does not exist in IW5; can likely be cloned/adapted from the overridden T6 map.
- **`SkinnedVertsDef` (`T6 L2578-2582`)**: Simple two-field struct (`const char* name`, `unsigned int maxSkinnedVerts`). Does not exist in IW5; trivial to synthesize or reuse from the target T6 map.

### Verdict: Is a direct struct-level conversion (IW5 → T6) realistic?

**No — direct binary/struct-level conversion of `GfxWorld` and `clipMap_t` is unrealistic and brittle.**
While `ComWorld` and `MapTriggers` are near-1:1, `GfxWorld` (DX9 interleaved `GfxWorldVertex` → DX11 split `vd0`/`vd1`, volumetric fog/exposure/LUT/shadow volumes, SH reflection probes + probe box volumes, SH lightgrid coefficients, `GfxStaticModelDrawInst` quantized SH + per-LOD vertex lightmap info, streaming AABB trees) and `clipMap_t` (re-introduced cluster PVS visibility, completely different `cbrush_t` layout with embedded `verts`/AABB instead of `cbrushedge_t`, `DynEntityDef` changes) require synthesizing dozens of non-trivial spatial, visibility, and shader-coupled structures from scratch. Re-exporting map geometry/materials/models/lights to an intermediate format (`.map` / `.obj` / GDT / JSON) and compiling T6 BSP assets via a T6-capable linker (such as the OAT BSP branch noted in `tools/MapPort/README.md`) is vastly more realistic than field-by-field struct translation.

---

## Map candidates

Criteria for a first MW3 → BO2 MP port candidate (remembering BO2 requires **overriding an existing BO2 stock `.ff`** in a mod folder, and user plays with up to **17 bots**):
1. **Small/compact footprint & asset budget**: Fewer `image`/`material`/`xmodel` assets reduces material/shader porting work and stays comfortably within T6's fastfile limits.
2. **Few map gimmicks / scripted mechanics**: Fewer `scriptfile`s, no custom `weapon`/`tracer`/`menu` assets, minimal dynamic brushmodels/elevators/killstreak-specific doors.
3. **Minimal glass/destructibles & clean layout**: Simpler collision and navigation (`node_*` density).
4. **BO2 override target compatibility**: Similar size/pacing and full 16-gametype support (including TDM/DM/DOM/CTF/SD/DD/KOTH), without breaking a beloved map if avoidable. Note: **`mp_village` exists in both MW3 (Village) and BO2 (Standoff)** — using `mp_village` as an override target would replace BO2's iconic Standoff, and MW3's `mp_village` is also one of the largest MW3 maps (`97.27 MB`, `335` FX, `510` xmodels), making it a poor first candidate.

### Ranked Candidates

| Rank | MW3 Map | Size / Key Counts | Why Good / Caveats | Recommended BO2 Override Slot (observed BO2 `.ff`) |
|---|---|---|---|---|
| **1** | **`mp_dome`** (`chinese`) | `57.59 MB`, `1112` img, `580` mat, `317` xm, `36` phys, `232` fx, `23` scr (mostly killstreak/ambient helper IDs; main GSC is simple) | **Best overall standard 6v6 candidate.** Smallest non-DLC 6v6 map in MW3 (`57.59 MB`), flat desert/radar-station sightlines, minimal verticality, `36` `script_brushmodel`s are almost all gametype objectives/pallets (`hq`/`bombzone`/`dd`/`sab`/`airdrop`), zero custom `weapon`/`tracer`/`menu` assets, clean 16-gametype spawn coverage (`16` TDM/DM/DOM spawns), `505` pathnodes in `.ents`. | **`mp_nuketown_2020.ff`** (`36.69 MB`, `1231` img, `897` mat, `444` xm) or **`mp_hijacked.ff`** (`28.89 MB`, `1007` img, `796` mat, `463` xm) — both are small fast-paced maps supporting full 18-player (17-bot) chaos and all standard MP modes. |
| **2** | **`mp_courtyard_ss`** (`dlc`, *Erosion*) | `42.92 MB`, `816` img, `403` mat, `170` xm, `2` phys, `170` fx, `7` scr | **Smallest & technically simplest map in the entire MW3 install.** Only `170` xmodels, `2` `physcollmap`s, `7` scripts, zero `weapon`/`menu`/`tracer`. **Caveat:** Face Off (`_ss`) 2v2/3v3 arena — very tight for 17 bots, and DLC Face Off maps may have cramped spawn spacing. Ideal purely as a *technical Milestone-1 geometry/compile test*. | **`mp_nuketown_2020.ff`** (`36.69 MB`) — closest in chaotic close-quarters scale, though still tight for 18 players. |
| **3** | **`mp_alpha`** (`chinese`, *Lockdown*) | `59.10 MB`, `1509` img, `726` mat, `419` xm, `41` phys, `229` fx, `7` scr | **Cleanest mid-small 6v6 urban map.** Only `7` `scriptfile`s (no complex map gimmicks), `59.10 MB`, zero `weapon`/`tracer`/`menu`, full 16-gametype support, standard street-lane layout that plays well with 17 bots. Slightly more materials/xmodels than `mp_dome` (`726` vs `580` mat). | **`mp_express.ff`** (`33.10 MB`), **`mp_slums.ff`** (`39.22 MB`), or **`mp_dockside.ff`** (`32.17 MB`, Cargo) — similar medium-small urban 6v6 scale. |
| **4** | **`mp_hardhat`** (`chinese`) | `60.85 MB`, `1231` img, `609` mat, `309` xm, `34` phys, `266` fx, `29` scr | Very compact 6v6 map with low xmodel/material counts (`309` xm, `609` mat — nearly identical to `mp_dome`), strong 3-lane + center-pipe flow good for bots. **Caveat:** `29` `scriptfile`s and construction-site glass/colliders need checking before choosing over `mp_dome`/`mp_alpha`. | **`mp_hijacked.ff`** (`28.89 MB`) or **`mp_studio.ff`** (`32.63 MB`). |
| **5** | **`mp_burn_ss`** (`dlc`, *Getaway*) / **`mp_aground_ss`** (`dlc`) | `52.88 MB` / `51.50 MB`, `846`/`1031` img, `406`/`498` mat, `202`/`263` xm, `8`/`7` scr | Very low asset counts and clean scripts, zero extra `weapon`/`menu`. Same Face Off (`_ss`) caveat as `mp_courtyard_ss`: designed for 2v2/3v3 rather than 18-player bot lobbies. | **`mp_nuketown_2020.ff`** (`36.69 MB`) or **`mp_hijacked.ff`** (`28.89 MB`). |
| **Avoid initially** | `mp_overwatch`, `mp_cement`, `mp_park`, `mp_mogadishu`, `mp_roughneck`, `mp_restrepo_ss`, `mp_hillside_ss`, `mp_village` | `53–97 MB`; custom `menu`/`weapon`/`tracer` or `97.27 MB` | Maps with `menu`/`weapon`/`tracer` (e.g., `mp_overwatch` elevators/UI, `mp_park` / `mp_mogadishu` mounted weapons) add extra non-BSP asset porting. `mp_village` (`97.27 MB`) is huge and collides in name with BO2's `mp_village.ff` (Standoff). `mp_interchange` (`97.82 MB`) is massive and uniquely has `lightdef: 0`. | — |

---

## Sources

- Local MW3 fastfiles (read-only): `<MW3_GAME>/zone/chinese/mp_*.ff` (`16` maps) and `<MW3_GAME>/zone/dlc/mp_*.ff` (`20` maps).
- Local BO2 fastfiles (read-only): `<BO2_GAME>/zone/all/mp_*.ff`.
- Local tool & outputs: `<OAT_341>/Unlinker.exe`, `tools/MapPort/work/iw5_lists/*.txt`, `tools/MapPort/work/iw5_dome/`, `tools/MapPort/research/B_iw5_inventory.json`.
- OpenAssetTools upstream source (`Laupetin/OpenAssetTools`):
  - `src/Common/Game/IW5/IW5_Assets.h`: https://github.com/Laupetin/OpenAssetTools/blob/master/src/Common/Game/IW5/IW5_Assets.h
  - `src/Common/Game/T6/T6_Assets.h`: https://github.com/Laupetin/OpenAssetTools/blob/master/src/Common/Game/T6/T6_Assets.h
  - `src/ObjWriting/Game/IW5/ObjWriterIW5.cpp`: https://github.com/Laupetin/OpenAssetTools/blob/master/src/ObjWriting/Game/IW5/ObjWriterIW5.cpp
  - `src/ObjWriting/Game/IW5/LightDef/LightDefDumperIW5.cpp`: https://github.com/Laupetin/OpenAssetTools/blob/master/src/ObjWriting/Game/IW5/LightDef/LightDefDumperIW5.cpp

---

## Unconfirmed

- **Exact `GlassWorld` / `FxWorld` piece counts per MW3 map**: Since OAT `0.34.1` does not dump `glassworld` or `fxworld`, `Unlinker --list` only confirms their presence (`1` each on all 36 maps), not how many glass panes/windows each map actually contains.
- **Exact `mp_dome` `GfxWorld` triangle, surface, lightmap, and `smodelDrawInst` counts**: Not readable via OAT `0.34.1` CLI because `AssetDumperGfxWorld` and `AssetDumperclipMap_t` are disabled in `ObjWriterIW5.cpp`.
- **IW5 `MapEnts` numeric key table completeness**: In `mp_dome.d3dbsp.ents`, keys `1668` (`classname`), `1669` (`origin`), `1677` (`angles`), `1670` (`model`), `1672` (`target`), `1673` (`targetname`), `1782`/`1783` (`radius`/`height`), and `11848` (`script_gameobjectname`) were inferred from entity values; other numeric keys (`2814`, `2815`, `2817`, `2818`, `1671`, etc.) require IW5's string/key token table to decode completely.
- **Exact BO2 `mp_*.ff` gametype/override compatibility for DLC maps**: Only 10 stock BO2 `zone/all/mp_*.ff` files were listed; per-map `mapents` spawn entities inside BO2 maps (covered in Stage A) were not dumped here, and no in-game Plutonium boot test was run.
- **`mp_dome` shader dump errors (`1147` stderr errors)**: `Unlinker.exe` reported `Cannot dump shader ..., as its data is not loaded` on `mp_dome.ff` for techniques referencing shaders not loaded from `common_mp.ff`; loading `common_mp.ff` via `-l` was not tested.
