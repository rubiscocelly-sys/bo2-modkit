# mp_shipment Handoff (v0.7 installed -> v0.8 ready in dist/)

Date: 2026-12-04

## 1. Current State
- **Installed in Plutonium** (`%LOCALAPPDATA%\Plutonium\storage\t6\mods\mp_shipment\`): **v0.7** (with generated 575-node `mp_shipment.d3dbsp.paths` in `%LOCALAPPDATA%\Plutonium\storage\t6\raw\maps\mp\`).
- **Built & offline-verified in `work\shipment\dist\` (NOT installed, NOT tested)**: **v0.8**
  - `mp_shipment.ff` (26,552,384 B), `mod.ff` (2,816 B), `mod.iwd` (36,998,608 B), `mod.json` (140 B).
  - `pathnodes=575` is identical to v0.7 — **installing v0.8 does NOT require re-running `g_connectpaths 1`** (keep the existing v0.7 `.paths` file).
- **Reusable baked graphics** (no need for 4–5 min GPU Blender re-bake when iterating collision/entities):
  - Load `geo\mp_shipment_v06_baked.blend` (or `geo\mp_shipment_v08_col.blend`) in headless Blender (`blender`), call `build(do_gfx=False)` then `export_col_glb()`, and link via `py -3.12 -I tools\link_map.py`. `geo\map_gfx.glb` (89,674,908 B) stays untouched.

## 2. What Changed (v0.6 -> v0.8)
- **v0.6 (tested ALL PASS)**: Merged `split_terrain_sharp_edges()` in `link_map.py` (fixed all 644 phantom tetrahedra), open-ended red tunnel brush fix, yellow/green car height clamp + `mantle_on`, ground densify/weld/normal-smooth + zero-light chroma fix + horizon attenuation.
- **v0.7 (installed, tested mostly PASS)**:
  - Added `tools\killstreak_ents.py`:
    - Perimeter out-of-bounds walls (`clip_player_ai`: `playerclip | monsterclip | detail`, NO `vehicleclip`) around `X∈[-760,736], Y∈[-632,768], Z∈[180,900]` (4 pairs of standalone `terrain` quads). Automatically pruned out-of-bounds pathnodes (`1148 -> 575`).
    - Full BO2 scorestreak entities (`air_support_height`, `qrdrone_height`, `remote_mortar_height`, `heli_height_lock`, `remoteMissileSpawn`×5, `heli_start`×4 / `heli_dest`×2 / `heli_loop_start` / `heli_gunner_loop_start` / `heli_attack_area`×4 / `heli_leave`×4 / `heli_crash_start`, `warthog_start` loop, K9 `dog_spawner` + 8 `spawn` / 8 `exit` nodes + `mp_studio.ff` dog assets in `.zone`).
  - Added `shp_giveks` test watcher to `scripts\maps\mp\mp_shipment.gsc` (`gsc_check.py` OK).
  - Fixed `build_shipment_scene.py` `src_scene()` missing `sc.view_layers[0].update()` when reopening `.blend` with inactive `mw3_shipment_src` scene (prevented 39.37× scale bug).
  - **User v0.7 test feedback**: Everything (collision, perimeter clip, bots, Dragonfire, Hellstorm, VTOL, Dogs, etc.) worked except:
    1. Warthog pass interval was too short;
    2. Escort Drone flew at ~1 container height;
    3. Dynamic models / characters completely ignore map shadows (noted as backlog).
- **v0.8 (built to `dist\`, awaiting install & test)**:
  - `tools\killstreak_ents.py`:
    - **Escort Drone height**: Matched `mp_studio.ff` `cmodel[73]` pattern — changed `heli_height_lock` (`*1`) from a floor-to-ceiling box into a high-altitude slab above players (`origin=(0,68,920)`, local `[-1600,1600]×[-1600,1600]×[-40,40]` -> world `Z∈[880,960]`).
    - **Warthog interval**: Expanded `_warthog_nodes()` to a 23-node `±22,800` closed loop (`~47,151` u East / `~47,887` u West turnaround, ~11.5–11.7s between strafes at `speed=240`, >2× v0.7).
  - Offline verify: `brushes=1508 verts=58036 tris=42796 parts=23123 submodels=2 max_vol=240.56 max_thick=0.04784 in pathnodes=575`, `cmodel[1]=(-1600,-1600,-40)..(1600,1600,40)`, `mapents=925` (0 broken targets / duplicate keys).

## 3. Remaining Tasks
1. **Install & verify v0.8**:
   - Confirm no `plutonium-bootstrapper*`/`t6*` running -> archive v0.7 4 mod files (`_archive\2026-12-04_old_mod_builds\mp_shipment_v0.7\`), keep `.paths`, install v0.8 `dist\*`, update `CHANGELOG.md` (binary `rb`/`wb` LF insert) & `MapPort\README.md` §5.
   - Have user verify in-game with `shp_giveks`:
     - `helicopter_guard_mp` (Escort Drone flies high now);
     - `qrdrone_mp` (**important**: verify Dragonfire `ismissileinsideheightlock()` still allows placement now that `heli_height_lock` bottom moved up to `Z=880` — if blocked while standing at `z=194`, either restore vertical height inside `_qrdrone` or test how `ismissileinsideheightlock()` treats Z bounds vs 2D);
     - `straferun_mp` (Warthog pass interval ~11–12s);
     - `helicopter_comlink_mp` (Stealth Chopper — wasn't tested in v0.7).
2. **Backlog — Character / dynamic model shadows**:
   - Currently characters/viewmodels/dynamic ents ignore map shadows (likely missing/uniform `GfxWorld` lightgrid + dynamic shadow receiver setup from OAT BSP 2.0). Investigate `mp_studio.ff` `GfxWorld` lightgrid / primary light / `worldspawn` / sun flags vs Linker output.
3. **Optional polish before final release**:
   - Gametype objective entities (Domination flags, CTF flags, S&D bombsites, Hardpoint zones) if targeting modes beyond FFA/TDM.
   - Gate or strip `shp_giveks` dev helper in `mp_shipment.gsc` when done testing.

## 4. Modified / Added Files (with Backups)
- New: `tools\killstreak_ents.py` (backup `*.bak_1204v7`)
- Updated: `tools\build_shipment_scene.py` (`*.bak_1204v6`), `tools\link_map.py` (`*.bak_1204v6`, `*.bak_1204v7`), `scripts\maps\mp\mp_shipment.gsc` (`*.bak_1204v6`)
- Docs updated: `tools/MapPort\README.md` §5, `docs/CHANGELOG.md` (v0.7 installed entry; add v0.8 on install)
