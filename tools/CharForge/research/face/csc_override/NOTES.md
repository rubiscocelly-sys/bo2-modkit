# Client Script Override Research: Enabling Stock Face Animations in BO2 MP

Scope: `tools/CharForge/research/face/csc_override/` (offline Plutonium T6 on `games\t6mp.exe`).

---

## 1a. Fastfile Placement and Stock vs. Recompiled `_load.csc`

### Which fastfiles ship the scripts and xanims
- **`zone\all\patch_mp.ff`** (verify via `Unlinker.exe --list <BO2_GAME>\zone\all\patch_mp.ff`):
  - `script,clientscripts/mp/_callbacks.csc` (`patch_mp.zone:1731`)
  - `script,clientscripts/mp/_load.csc` (`patch_mp.zone:1750`)
  - `script,maps/mp/_load.gsc` (`patch_mp.zone:1590`)
  - `script,maps/mp/gametypes/_callbacksetup.gsc` (`patch_mp.zone:1616`)
- **`zone\all\common_mp.ff`** (verify via `Unlinker.exe --list <BO2_GAME>\zone\all\common_mp.ff`):
  - `script,maps/mp/_serverfaceanim_mp.gsc` (`common_mp.zone:8870`)
  - `script,clientscripts/mp/_clientfaceanim_mp.csc` (`common_mp.zone:8871`)
  - `script,clientscripts/mp/_face_utility_mp.csc` (`common_mp.zone:8872`)
  - `xanim,pf_casual_idle` .. `xanim,pf_death` (`common_mp.zone:8873-8878`)
  - `rawfile,animtrees/multiplayer.atr` (`common_mp.zone:1227`)
- **`zone\all\common_patch_mp.ff`** (`Unlinker.exe --list` + `rawfile` dump):
  - `rawfile,animtrees/multiplayer.atr` (`head : client separate { pf_casual_idle pf_alert_idle pf_firing pf_melee pf_pain pf_death }`, lines 9-17)
  - `rawfile,mp/playeranim.script` (`forceload { head pf_casual_idle ... pf_death }`, lines 5396-5404)
- Decompiles generated locally under `tools/CharForge/research/face/stock_scripts/` match fresh `gsc-tool.exe -m decomp -g t6 -s pc` output from `patch_mp` / `common_mp.ff` unlinked binaries.

### Recompiling stock `_load.csc` with `gsc-tool` and comparing bytes
Compiling locally decompiled `stock_scripts/_load.csc` with:
```powershell
& "<GSC_TOOL>" -m comp -g t6 -s pc -i client _load.csc
```
compared against stock `patch_mp` `clientscripts/mp/_load.csc`:

| Field / Metric | Stock `patch_mp` `_load.csc` | Recompiled `gsc-tool` `_load.csc` |
|---|---|---|
| Total size | 5945 bytes (`0x1739`) | 5929 bytes (`0x1729`) |
| Magic (`+0x00`) | `\x80GSC\r\n\x00\x06` | `\x80GSC\r\n\x00\x06` |
| Checksum / CRC (`+0x08`) | `0xd901a072` | `0x00000000` |
| Bytecode size (`+0x2c`) | `0x0645` (1605 bytes) | `0x0646` (1606 bytes) |
| Embedded name (`+0x40`) | `clientscripts/mp/_load.csc\0` (27 B) | `_load.csc\0` (10 B) |
| Normalized disassembly diff | — | **0 instruction differences** (16 B total diff is embedded name length + alignment; 1 B bytecode size diff is alignment padding) |

**Does the header CRC/checksum matter?**
- In `games\t6mp.exe`, `Scr_LoadScript` (file `0x34b07` / VA `0x435707`, callee at file `0x263930`) checks the 8-byte magic `\x80GSC\r\n\x00\x06` (file `0x817dc4` / VA `0xc19fc4`), walks includes (`+0x0c`/`+0x3c`), exports (`+0x1c`/`+0x34`), strings (`+0x18`/`+0x32`), animtrees (`+0x24`/`+0x38`), and debug name (`+0x30` -> `0x40`). **It never reads header `+0x08` (the CRC32 field).**

---

## 1b. Packing a Compiled `.csc` into `mod.ff` with OAT Linker

- **Engine XAsset type vs. OAT zone asset type**:
  - In `games\t6mp.exe`, the asset pool is `scriptparsetree` (file `0x814774`, pool index `0x30` = 48 at file `0x161b2`).
  - In OAT (`Linker.exe` / `Unlinker.exe` 0.34.1), the zone type keyword is **`script`** (`Unlinker.exe --include-assets "scriptparsetree"` errors with `Unknown asset type "scriptparsetree"`, listing `script` as the valid type).
- **Zone line syntax** (`zone_source\mod.zone`):
  ```text
  >game,T6
  >name,mod

  script,clientscripts/mp/_load.csc
  ```
- **Raw path**: `<base-folder>\raw\clientscripts\mp\_load.csc`.
- **Does Linker compile `.csc` or take the binary as-is?**
  - **Takes bytes verbatim as-is.** Linking a plain-text `.csc` succeeds with `0 warnings, 0 errors`, packing raw ASCII text into `mod.ff` (which would fail at runtime because `Scr_LoadScript` requires `\x80GSC\r\n\x00\x06`).
  - Therefore, `<base-folder>\raw\clientscripts\mp\_load.csc` MUST be the **compiled** binary produced by `gsc-tool.exe`, while `raw\clientscripts\mp\_load.csc` in this folder keeps the **source** `.csc` (for `gsc_check.py`).
- **Real link + Unlinker readback**:
  - `zone_source\mod.zone` includes both `script,clientscripts/mp/_load.csc` and `script,clientscripts/mp/_callbacks.csc`.
  - `mod.ff` output: `build\zone_out\mod\mod.ff` (7232 bytes, SHA-256 `f521f37ed780cc88d92a3d235717732f8fac2f8bdb1e2122531f54889f130fbd`).
  - `Unlinker.exe --list` reports: `script, clientscripts/mp/_load.csc` and `script, clientscripts/mp/_callbacks.csc`.
  - Unpacked `build\unlinked\clientscripts\mp\_load.csc` (**6021 bytes**) and `build\unlinked\clientscripts\mp\_callbacks.csc` (**10902 bytes**) are byte-for-byte identical (`True`) to `build\staging\raw\...`, with magic `\x80GSC\r\n\x00\x06`, `+0x08` = `0x0`, and embedded full paths at `+0x40`.
  - Round-trip `gsc-tool -m decomp` on both unlinked binaries matches stock except for `#include` stack ordering and minimal additions.

### Embedded script name fix (`fix_name.py`) and T6 header layout check
`gsc-tool.exe` 1.6.2 always writes only the basename (`_load.csc`) at `+0x40`. `fix_name.py` rewrites the embedded name string at `+0x30` (`0x40`) to `clientscripts/mp/_load.csc` and relocates all header offsets (`+0x0c`..`+0x28`), string pointers (`includes`, `exports`, `imports`, `animtrees`, `strfix`), and bytecode offsets (`exports.start`, `imports.refs`, `animtrees.tree_refs/anim_refs`, `strfix.refs`, `fixups.offset`), while adding `0..3` zero padding bytes before `include_offset` so `body_shift % 4 == 0` and `cseg_offset % 4` stays congruent (T6 bytecode aligns 2-byte/4-byte operands and export entry points relative to file offset `0`).

Cross-checking stock `patch_mp\clientscripts\mp\` binaries (`_load.csc`, `_callbacks.csc`, `mp_nuketown_2020.csc`, `_dogs.csc`, `_ai_tank.csc`, `_destructible.csc`) confirms:
- `name` (`+0x30`, u16) is always `0x40`; `cseg_offset == include_offset + 4 * include_count` (0 gap); `fixup_count == 0` and `profile_count == 0`; `exports[i].start % 4 == 0`; `strfix` refs `% 2 == 0`.
- `cseg_offset % 4` in stock binaries can be `0`, `1`, `2`, or `3` (e.g. `_load.csc` `0`, `mp_nuketown_2020.csc` `2`, `_ai_tank.csc` `1`, `_riotshield.csc` `3`), because the compiler aligns each export/operand relative to file offset `0`.
- Animtree entries (`animtree_count` at `+0x3d`, u8) have `<HHI` header (`u16 name, u16 num_tree_refs, u32 num_anim_refs`), followed by `num_tree_refs` x `u32 cseg_ref` and `num_anim_refs` x `(u32 anim_name_str, u32 cseg_ref)` (verified on `mp_nuketown_2020.csc` 20 B, `_fxanim.csc` 12 B, `_ai_tank.csc` 44 B, `_destructible.csc` 20 B).

| Offset | Field | Stock `patch_mp` `_load.csc` | Unpatched `gsc-tool` | Patched (`fix_name.py`) |
|---|---|---|---|---|
| `0x00` | `magic` (8 B) | `\x80GSC\r\n\x00\x06` | `\x80GSC\r\n\x00\x06` | `\x80GSC\r\n\x00\x06` |
| `0x08` | `source_crc` (u32) | `0xd901a072` (`3640762482`) | `0x00000000` (`0`) | `0x00000000` (`0`) |
| `0x0c` | `include_offset` (u32) | `0x0a2c` (`2604`) | `0x0a32` (`2610`) | `0x0a46` (`2630`, `+20`) |
| `0x10` | `animtree_offset` (u32) | `0x1449` (`5193`) | `0x1479` (`5241`) | `0x148d` (`5261`, `+20`) |
| `0x14` | `cseg_offset` (u32) | `0x0ab4` (`2740`) | `0x0aba` (`2746`) | `0x0ace` (`2766`, `+20`) |
| `0x18` | `strfix_offset` (u32) | `0x1449` (`5193`) | `0x1479` (`5241`) | `0x148d` (`5261`, `+20`) |
| `0x1c` | `exports_offset` (u32) | `0x10f9` (`4345`) | `0x1119` (`4377`) | `0x112d` (`4397`, `+20`) |
| `0x20` | `imports_offset` (u32) | `0x1159` (`4441`) | `0x1179` (`4473`) | `0x118d` (`4493`, `+20`) |
| `0x24` | `fixup_offset` (u32) | `0x1739` (`5945`) | `0x1771` (`6001`) | `0x1785` (`6021`, `+20`) |
| `0x28` | `profile_offset` (u32) | `0x1739` (`5945`) | `0x1771` (`6001`) | `0x1785` (`6021`, `+20`) |
| `0x2c` | `cseg_size` (u32) | `0x0645` (`1605`) | `0x065f` (`1631`) | `0x065f` (`1631`) |
| `0x30` | `name` (u16) | `0x0040` (`64`) | `0x0040` (`64`) | `0x0040` (`64`) |
| `0x32` | `strfix_count` (u16) | `69` | `70` | `70` |
| `0x34` | `exports_count` (u16) | `8` | `8` | `8` |
| `0x36` | `imports_count` (u16) | `53` | `54` | `54` |
| `0x38` | `fixup_count` (u16) | `0` | `0` | `0` |
| `0x3a` | `profile_count` (u16) | `0` | `0` | `0` |
| `0x3c` | `include_count` (u8) | `34` | `34` | `34` |
| `0x3d` | `animtree_count` (u8) | `0` | `0` | `0` |
| `0x3e` | `flags` (u16) | `0` | `0` | `0` |
| `0x40` | embedded name string | `clientscripts/mp/_load.csc\0` | `_load.csc\0` | `clientscripts/mp/_load.csc\0` |
| — | total file size | `5945` B | `6001` B | `6021` B |

---

## 1c. Client & Server Dependencies

### Client side (`_load.csc`, `_clientfaceanim_mp.csc`, `_face_utility_mp.csc`, `_callbacks.csc`, `_utility.csc`)
1. **Calling `init_clientfaceanim()` alone is NOT enough!**
   In `_clientfaceanim_mp.csc:24-32`:
   ```gsc
   init_clientfaceanim()
   {
       level._client_flag_callbacks["actor"] = clientscripts\mp\_clientfaceanim_mp::actor_flag_change_handler;

       if ( level.isdemoplaying || sessionmodeiszombiesgame() )
           level._faceanimcbfunc = clientscripts\mp\_clientfaceanim_mp::doface;

       buildface_player();
   }
   ```
   In live MP, both `level.isdemoplaying` (set at `_utility.csc:752`) and `sessionmodeiszombiesgame()` are `0`. Without setting `level._faceanimcbfunc` unconditionally in MP, `_callbacks.csc:119-120` (`if ( isdefined( level._faceanimcbfunc ) ) self thread [[ level._faceanimcbfunc ]]( localclientnum );`) never runs `doface`.
   Therefore `raw\clientscripts\mp\_load.csc` adds **both** lines in the `!sessionmodeiszombiesgame()` branch (lines 152-153):
   ```gsc
   level thread clientscripts\mp\_clientfaceanim_mp::init_clientfaceanim();
   level._faceanimcbfunc = clientscripts\mp\_clientfaceanim_mp::doface;
   ```
2. **All client dependencies checked**:
   - `#include clientscripts\mp\_clientfaceanim_mp;` — already present at `_load.csc:5`.
   - `#using_animtree("multiplayer");` — lives inside stock `_clientfaceanim_mp.csc:57` (`common_mp.ff`), NOT needed in `_load.csc`. `animtrees/multiplayer.atr:9-17` defines `head : client separate { pf_casual_idle ... pf_death }`, and `mp/playeranim.script:5396-5404` `forceload`s all 6 `pf_*` xanims.
   - `buildface_player()` (`_clientfaceanim_mp.csc:59-71`) populates `level.face_anim_tree = "multiplayer"` and `level.facestates` (`face_root = %head`, `face_casual`, `face_alert`, `face_shoot`, `face_shoot_single`, `face_melee`, `face_pain`, `face_death`, `face_advance`) using `_face_utility_mp.csc:5-30`.
   - `level.isdemoplaying` — set in `_utility.csc:752` (`initutility()`, threaded at `_load.csc:101` before `waitforclient(0)`), so it is already defined when `init_clientfaceanim()` runs.
   - `level._client_flag_callbacks["actor"]` — set to `[]` at `_load.csc:59`, overwritten by `init_clientfaceanim()` (`_clientfaceanim_mp.csc:26`). `_callbacks.csc:447-453` supports both array and function pointers; scanning all `.csc` in `patch_mp` confirms no MP script (not even `_dogs.csc`) registers any `"actor"` flag callback.
   - `playerspawned(localclientnum)` (`_callbacks.csc:98-121`) — fires when a player spawns and calls `doface(localclientnum)` (`_clientfaceanim_mp.csc:34-55`), which runs `processfaceevents(localclientnum)` (`_face_utility_mp.csc:125-317`) and loops on `self waittill("respawn")` (`_explode.csc:41` uses the same respawn pattern).
   - `processfaceevents()` immediately starts `face_alert` (`%pf_alert_idle`), so **idle blinking/mouth movement works even without server events**, and reacts to `self waittill("face", newstate)` driven by `EV_FACE_EVENT` (`0xe2`).

### Server side (`maps/mp/_serverfaceanim_mp.gsc`, `_callbacksetup.gsc`, `charface.gsc`)
- **`maps/mp/_serverfaceanim_mp.gsc` IS present in MP** (`zone\all\common_mp.ff`, `common_mp.zone:8870`). A plain-source `storage\t6\scripts\mp\*.gsc` **can** call `thread maps\mp\_serverfaceanim_mp::init();` directly (must use `thread`, because `init()` has an infinite `for(;;)` loop on `level waittill("connecting", player)`).
- **Important MP gap**:
  - `maps/mp/_load.gsc:138` only calls `thread maps\mp\_serverfaceanim_mp::init();` in the `else` (Zombies) branch.
  - `_callbacksetup.gsc:108-115` defines `codecallback_faceeventnotify(notify_msg, ent)`, **but `CodeCallback_FaceEventNotify` does not exist in `games\t6mp.exe`** (0 occurrences), and no `.gsc` in `patch_mp` emits `level notify("face", ...)`.
  - Thus calling `maps\mp\_serverfaceanim_mp::init()` alone only sets `player.do_face_anims = 1` and initializes `level.face_event_handler` + `wait_for_face_event()` without any MP triggers firing.
- **`charface.gsc`** (published at [`scripts/mp/charface.gsc`](../../../../../scripts/mp/charface.gsc)) threads `maps\mp\_serverfaceanim_mp::init()`, guarantees `init_serverfaceanim()` on spawn, and bridges MP player `weapon_fired` -> `"shoot"`, `ismeleeing()` edge -> `"melee"`, health drop -> `"damage"`, and `killed_player` -> `"death"` via `level notify("face", ..., self)`, which `wait_for_face_event()` forwards to `ent sendfaceevent(...)` (verified in `t6mp.exe` entity method table at file `0x94e020` -> VA `0x853ea0`, emitting `EV_FACE_EVENT = 0xe2`, received on client by `CG_EntityEvent` at VA `0x52cd80`).

---

## 1d. Risks, Frontend Check, and `t6mp.exe` Findings

- **Zombies-only assumptions**: None found in `_clientfaceanim_mp.csc` or `_face_utility_mp.csc`. All builtins (`isdemoplaying`, `sessionmodeiszombiesgame`, `setanimknob`, `setflaggedanimknob`, `clearanim`, `hasdobj`, `OP_RealWait` for `waitrealtime`, `sendfaceevent`) are present in `t6mp.exe`. Only `cg_debugFace` is absent (inside `/# ... #/` dev blocks, stripped unless `-d`).
- **Global MP side effects**: Every MP map calls `clientscripts\mp\_load::main()` (e.g., `mp_nuketown_2020.csc:16`). With this override active, **all face-skinned stock MP models** (PMC assault/LMG, ISA, PLA assault/shotgun, SEAL LMG/SMG/shotgun, and CD eyeballs) will animate with stock `pf_*` (tuned for large male faces), while CharForge `prune_face` models ignore missing bones safely. Body anims with bad eyeball tracks (15 anims) may still interact with `%head` depending on animtree blending. Also `doface()` lacks `self endon("entityshutdown")` in stock `_clientfaceanim_mp.csc:34` (same as Theater/Demo mode).
- **Mainmenu / frontend**: `_load.csc` is **not** loaded for the MP mainmenu. `frontend.ff` is Campaign (`clientscripts/frontend.csc`), `patch_ui_mp.ff` has 0 `script` assets, and `mp_frontend` does not exist in `games\t6mp.exe`. MP client scripts load per-map (`clientscripts/mp/` at file `0x82d3bc`).
- **`t6mp.exe` script override / checksum checks**:
  - `ScriptParseTree` (`0x30`) lookup uses `DB_FindXAssetHeader` (`0x161b2`); `mod.ff` asset override works by fastfile load order (`mod.ff` loaded before/over stock zones).
  - `Scr_LoadScript` (`0x34b07`) validates only the 8-byte `\x80GSC\r\n\x00\x06` magic, **not** header `+0x08` CRC32.
  - **Proven in-game (test mod `mp_example_face`)**: `mod.ff` override of `clientscripts/mp/_load.csc` (`ScriptParseTree` with `+0x08` = `0x0`) **loads and runs** in MP — idle face anims and the death event play.

---

## Corpse Face Fix (`_callbacks.csc`)

### Why corpses kept blinking after death
- In-game testing with `_load.csc` alone showed idle and death face anims working on living players, but corpses continued blinking/idling after death.
- **Root cause (`games\t6mp.exe` + `_callbacks.csc`)**:
  - `CodeCallback_CreatingCorpse` (`t6mp.exe` string `0x7ff978` -> handle `[0x0114a208]` stored at `0x27ea48` and called at file `0x3d1bab`) is invoked via `CScr_ExecEntThread(corpse_cent, handle, 2)` with arguments `(localclientnum, player)`.
  - **`self` in `codecallback_creatingcorpse( localclientnum, player )` is the newly created corpse `centity_t*`**, NOT the player (`clientscripts\mp\_burnplayer::corpseflamefx( localclientnum )` also operates on `self`, waiting for `self waittill_dobj( localclientnum )` and attaching FX to `self`).
  - The engine copies the player's `DObj` / animtree state (including the looping `%pf_alert_idle` on `%head`) onto the corpse, while stock `clientscripts\mp\_callbacks.csc:462-466` only calls `corpseflamefx` and never calls `do_corpse_face_hack`.
- **Fix in `raw\clientscripts\mp\_callbacks.csc:462-469`**:
  - Added guarded call in `codecallback_creatingcorpse`:
    ```gsc
    if ( isdefined( level._faceanimcbfunc ) )
        self thread clientscripts\mp\_clientfaceanim_mp::do_corpse_face_hack( localclientnum );
    ```
  - `_callbacks.csc` does not `#include clientscripts\mp\_clientfaceanim_mp`, so the full qualified call `clientscripts\mp\_clientfaceanim_mp::do_corpse_face_hack` is used (`gsc-tool` emits an external import, verified by `gsc_check.py`).
  - `do_corpse_face_hack` (`_clientfaceanim_mp.csc:73-85`) checks `isdefined( self ) && isdefined( level.face_anim_tree ) && isdefined( level.facestates )` (both set by `buildface_player()` inside `init_clientfaceanim()`), waits via `self waittill_dobj( localclientnum )`, and calls `self setanimknob( level.facestates["face_death"]["animation"][randomint( numanims )], 1.0, 0.1, 1.0 )` (replacing the copied looping `pf_alert_idle` on `%head` with non-looping `%pf_death`).
- **Can anything else restart face anims on the corpse?**
  - `playerspawned()` (`_callbacks.csc:98-121`) -> `doface()` (`_clientfaceanim_mp.csc:36`) only runs on player entities (`self isplayer()`).
  - `entityspawned()` (`_callbacks.csc:144-232`) only handles `"missile"`, `"vehicle"`, `"helicopter"`, `"actor"`.
  - `processfaceevents()` (`_face_utility_mp.csc:125`) and `EV_FACE_EVENT` (`0xe2`, `CG_EntityEvent` at VA `0x52cd80`) target the player `entNum`, never the separate corpse `centity_t`.
  - `actor_flag_change_handler` only fires for `self.type == "actor"`.

### 2026-12-03 v2: re-apply loop (`charface_corpse`)
- In-game testing across 5 characters sharing the exact same rig layout (17/15 face joints in `_fb`, same `.csc`) showed 2 corpses froze while 3 kept animating; the cause is not per-character — most likely the engine overwrites the corpse anim state after the callback (animtree copy / ragdoll start) on some deaths.
- `codecallback_creatingcorpse` now threads a local `charface_corpse()` that, after `waittill_dobj`, calls `setanimknob( pf_death, 1, 0.1, 1 )` every 0.25 s for 6 s. Plain `setanimknob` does not restart a playing anim (`setanimknobrestart` exists separately in `t6mp.exe`), so re-applying holds the final pose.

---

## Exact Build Commands (from repo root)

```powershell
# 1. Static syntax / unresolved-ref check on source scripts
python tools\gsc_check.py tools\CharForge\research\face\csc_override\raw\clientscripts\mp\_load.csc tools\CharForge\research\face\csc_override\raw\clientscripts\mp\_callbacks.csc tools\CharForge\research\face\csc_override\charface.gsc

# 2. One-command build: compile all raw/**/*.csc -> fix_name.py -> build\staging\raw\ + verify magic/name/decomp
python tools\CharForge\research\face\csc_override\build_csc.py

# 3. Same + link build\zone_out\mod\mod.ff (both scripts) and verify Unlinker byte-for-byte readback
python tools\CharForge\research\face\csc_override\build_csc.py --link

# 4. Optional fix_name.py round-trip & disasm/decomp self-test
python tools\CharForge\research\face\csc_override\fix_name.py --self-test
```

---

## Test Install Plan

1. Ensure the game and Plutonium processes are completely closed.
2. Create a new test mod folder `<BO2_GAME>\storage\t6\mods\mp_face_test\` (ASCII, `mp_` prefix; never delete existing mod folders because they hold player save data).
3. Copy `build\zone_out\mod\mod.ff` -> `storage\t6\mods\mp_face_test\mod.ff` (or let `CharForge` merge `face_anims: true` directly into your character mod's `mod.ff` build, since only 1 mod can be loaded at once).
4. Add a minimal `storage\t6\mods\mp_face_test\mod.json` (with short ASCII `description`, < 120 chars).
5. Copy `charface.gsc` -> `storage\t6\scripts\mp\charface.gsc` (for r5369, run `python tools/r5369_sync.py`; set `scr_charface 1` in console or include your mod name in `scr_charface_mods`).
6. Launch Plutonium T6 MP (LAN mode), load `mp_face_test` (or `set fs_game mods/mp_face_test`), start a bot match on a map with face-exposed stock models (e.g., ISA/PMC) or a `face_rig` character mod, and inspect faces up close / in spectator.
7. Uninstall after test: remove `storage\t6\scripts\mp\charface.gsc` and remove `mod.ff` / `mod.json` from `storage\t6\mods\mp_face_test\` (keep the folder itself if save files were created).
