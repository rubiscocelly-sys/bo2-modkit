# T6MP (`games\t6mp.exe`) Engine `bot_*` Dvar Reverse-Engineering Report

Target binary: `games\t6mp.exe` (32-bit x86, MSVC LTCG, PE image base `0x00400000`).  
Analysis database: read-only copy of `t6mp.exe.i64` (local IDA database generated from `<BO2_GAME>/games/t6mp.exe`) analyzed via IDA Pro 9.3 (`idalib` + Hex-Rays) and raw binary u32 scan of `games\t6mp.exe` (13,263,640 bytes).  
Scope: **Static analysis only** (no game or Plutonium runtime launched).

---

## Executive Summary

1. **17 of the 23 dvars set in `_bot.gsc::bot_set_difficulty()` are dead/vestigial in `t6mp.exe`**: they are registered once in `sub_6943D0` and never read anywhere in `t6mp.exe` (nor via `getdvar*` in decompiled GSC). Most bot combat logic (reaction time, ADS/crouch/strafe timing, pitch clamp, melee distance, lead bias, FOV checks) was moved into GSC (`_bot.gsc`, `_bot_combat.gsc`), where `bots_17.gsc` already differentiates per bot via `bot_get_difficulty()`.
2. **Only 6 of the 23 dvars have code references outside registration, and only 5 actually drive engine behavior**:
   - **`bot_YawSpeed`** (`0x021C468C`) — **Active**: read live every bot frame in `sub_81F4A0` (`0x0081F530`), scaling **both yaw and pitch** turn speeds (`aim_turnrate_yaw*` & `aim_turnrate_pitch*`).
   - **`bot_MinFireTime`** (`0x021C4688`) & **`bot_MaxFireTime`** (`0x021C4690`) — **Active**: read live in `sub_56EF00` (`0x0056F141`, `0x0056F14C`) whenever a bot fires to schedule `nextFireTime` (`bot_t + 0x4E8`).
   - **`bot_SprintDistance`** (`0x021C46F8`) — **Active**: read live every bot frame in `sub_669430` (`0x00669757`) to decide whether to set the sprint button bit (`cmd->buttons |= 0x40000000`).
   - **`bot_AllowGrenades`** (`0x021C46BC`) — **Active (GSC-triggered only)**: read live in `sub_54D190` (`0x0054D1C8`), whose sole caller is GSC `PlayerCmd_ThrowGrenade` (`0x00824F60`).
   - **`bot_Fov`** (`0x021C469C`) — **Dead cache**: read in `sub_56EF00` (`0x0056EF19`, `0x0056EF48`) to compute global `unk_21C46E4 = cos(bot_Fov * 0.5 * pi/180)` (cached against `flt_D4CCFC`), but `unk_21C46E4` has **zero readers** anywhere else in `t6mp.exe`.
3. **No per-bot caching**: None of the active dvars are copied into per-bot structs at spawn/connect. Every bot is processed synchronously in one loop inside `SV_BotFrame` (`0x005CCB40`) after `G_RunFrame` (`0x006D10A0`).
4. **Feasibility verdict**:
   - **GSC-only**: **IMPOSSIBLE** for `bot_YawSpeed`, `bot_MinFireTime`, `bot_MaxFireTime`, `bot_SprintDistance` (no caching, no inter-bot GSC yield inside `SV_BotFrame`, and no per-bot builtin/field exists in the exe). Only `bot_AllowGrenades` can be gated in GSC by skipping `self throwgrenade()`.
   - **r5369 plugin**: **FEASIBLE AND COMPACT** — hooking just **4 `E8` call sites** (`0x0081F538`, `0x0056F147`, `0x0056F157`, `0x0066975D`; optionally `0x0054D1CE` as a 5th) gives full per-bot control of all active engine bot AI dvars, with `bot_t*` directly in `esi - 0x98` or `edi` at every site.

---

## 1. Dvar Registration & Read-Site Inventory

All `bot_*` dvars are registered in **`sub_6943D0`** (`0x006943D0`, called once from `sub_65C2A0` at `0x0065C2AA`) via:
- `sub_5F24E0`: `Dvar_RegisterInt(name, default, min, max, flags, desc)` (type `6`)
- `sub_4445C0`: `Dvar_RegisterFloat(name, default, min, max, flags, desc)` (type `2`)
- `sub_4E0170`: `Dvar_RegisterBool(name, default, flags, desc)` (type `1`)

Dvar value readers (`__cdecl`, `dvar_t*` on `[esp+4]`, `dvar->type` at `+0x10`, `dvar->current` at `+0x18`):
- `sub_44DFC0` (`0x0044DFC0`): `Dvar_GetInt(const dvar_t *dvar)` -> returns `int` in `eax`
- `sub_4645D0` (`0x004645D0`): `Dvar_GetFloat(const dvar_t *dvar)` -> returns `float` in `st(0)`
- `sub_6226F0` (`0x006226F0`): `Dvar_GetBool(const dvar_t *dvar)` -> returns `bool` in `al`

Exhaustive verification: both IDA string/global xrefs and a raw 4-byte scan of `games\t6mp.exe` for every 32-bit address in `[0x021C4670, 0x021C4720]` (and `0x00D4CCFC`) were performed.

### 1.1 The 23 Dvars from `bot_set_difficulty()`

| Dvar | Type | Default (Min..Max) | Reg Site (`sub_6943D0`) | `dvar_t*` Global | Read Site(s) & Role |
|---|---|---|---|---|---|
| `bot_MinDeathTime` | int | 500 (0..10000) | `0x00694756` | `0x021C46A4` | **Not found** (no reads outside registration) |
| `bot_MaxDeathTime` | int | 1000 (0..10000) | `0x0069477B` | `0x021C46A8` | **Not found** (no reads outside registration) |
| `bot_MinFireTime` | int | 400 (0..2000) | `0x006947A0` | `0x021C4688` | **`0x0056F14C`** (`sub_56EF00` / `Bot_Think`) -> `call Dvar_GetInt` at `0x0056F157`. Picks random next-fire delay `[MinFireTime, MaxFireTime]` via `sub_6C6C40` and stores `level.time + delay` in `bot_t+0x4E8`. |
| `bot_MaxFireTime` | int | 600 (0..2000) | `0x006947C8` | `0x021C4690` | **`0x0056F141`** (`sub_56EF00` / `Bot_Think`) -> `call Dvar_GetInt` at `0x0056F147`. Upper bound of next-fire delay in `sub_56EF00`. |
| `bot_PitchUp` | float | -10.0 (-90..0) | `0x006948DB` | `0x021C46E0` | **Not found** (no reads outside registration) |
| `bot_PitchDown` | float | 20.0 (0..90) | `0x0069491E` | `0x021C46C8` | **Not found** (no reads outside registration) |
| `bot_Fov` | float | 65.0 (1..160) | `0x00694458` | `0x021C469C` | **`0x0056EF19`**, **`0x0056EF48`** (`sub_56EF00` / `Bot_Think`) -> `call Dvar_GetFloat` at `0x0056EF2A` & `0x0056EF4F`. Updates global `flt_D4CCFC` and `unk_21C46E4 = cos(bot_Fov * 0.5 * pi/180)` — **however, `unk_21C46E4` is never read anywhere else in `t6mp.exe`**. |
| `bot_MinAdsTime` | int | 1000 (0..10000) | `0x00694672` | `0x021C46C4` | **Not found** (no reads outside registration) |
| `bot_MaxAdsTime` | int | 1500 (0..10000) | `0x00694697` | `0x021C46A0` | **Not found** (no reads outside registration) |
| `bot_MinCrouchTime` | int | 2000 (0..10000) | `0x00694709` | `0x021C46EC` | **Not found** (no reads outside registration) |
| `bot_MaxCrouchTime` | int | 4000 (0..10000) | `0x0069472E` | `0x021C4708` | **Not found** (no reads outside registration) |
| `bot_TargetLeadBias` | int | 1 (0..25) | `0x0069458D` | `0x021C467C` | **Not found** (no reads outside registration) |
| `bot_MinReactionTime` | int | 500 (0..5000) | `0x006947ED` | `0x021C46CC` | **Not found** (no reads outside registration) |
| `bot_MaxReactionTime` | int | 1000 (0..5000) | `0x00694812` | `0x021C4704` | **Not found** (no reads outside registration) |
| `bot_StrafeChance` | float | 0.1 (0..1) | `0x006949EC` | `0x021C4700` | **Not found** (no reads outside registration) |
| `bot_MinStrafeTime` | int | 3000 (0..10000) | `0x00694A0C` | `0x021C46B4` | **Not found** (no reads outside registration) |
| `bot_MaxStrafeTime` | int | 6000 (0..10000) | `0x00694A31` | `0x021C46D0` | **Not found** (no reads outside registration) |
| `bot_AllowGrenades` | bool | 1 | `0x006945C0` | `0x021C46BC` | **`0x0054D1C8`** (`sub_54D190` / `Bot_ThrowGrenade`) -> `call Dvar_GetBool` at `0x0054D1CE`. Only called from GSC `PlayerCmd_ThrowGrenade` (`0x00824F60`). |
| `bot_MinGrenadeTime` | int | 500 (0..10000) | `0x00694625` | `0x021C46F4` | **Not found** (no reads outside registration) |
| `bot_MaxGrenadeTime` | int | 1000 (0..10000) | `0x0069464A` | `0x021C46F0` | **Not found** (no reads outside registration) |
| `bot_MeleeDist` | float | 80.0 (0..256) | `0x00694600` | `0x021C46D4` | **Not found** (no reads outside registration) |
| `bot_YawSpeed` | float | 1.0 (0..10) | `0x0069485A` | `0x021C468C` | **`0x0081F530`** (`sub_81F4A0` / `Bot_UpdateAimSpeed`) -> `call Dvar_GetFloat` at `0x0081F538`. Multiplies **both** pitch and yaw aim turn speeds (`aim_turnrate_pitch*` and `aim_turnrate_yaw*`). |
| `bot_SprintDistance` | float | 256.0 (1..4096) | `0x00694526` | `0x021C46F8` | **`0x00669757`** (`sub_669430` / `Bot_UpdateMove`) -> `call Dvar_GetFloat` at `0x0066975D`. Compares `*(float*)(bot_t + 0x478)` (goal distance) >= `bot_SprintDistance` to set `cmd->buttons |= 0x40000000` (sprint). |

### 1.2 Other `bot_*` Dvars Registered in `sub_6943D0` (Bonus Check)

- Also registered in `sub_6943D0` but **never read anywhere in `t6mp.exe`**:
  `bot_YawSpeedAds` (`0x021C46AC`), `bot_PitchSpeed` (`0x021C4694`), `bot_PitchSpeedAds` (`0x021C4678`), `bot_MinPitchTime` (`0x021C46B8`), `bot_MaxPitchTime` (`0x021C4680`), `bot_GoalRadius` (`0x021C46E8`), `bot_CloseDistance` (`0x021C46FC`), `bot_CrouchDistance` (`0x021C46C0`), `bot_UseFriendNames` (`0x021C46DC`), `bot_difficulty` (`0x021C46D8` — read only in GSC via `getdvarintdefault("bot_difficulty", 1)`).
- Note on `bot_AllowMovement` (used in `_bot.gsc:2217,2308`): not registered or read in `t6mp.exe` at all.
- Note on `bot_friends` (`0x021C46B0`), `bot_enemies` (`0x021C4698`), `tu7_botsCountAsPartyMembers` (`0x021C4684`): lobby/party/fill management (`0x00418440`, `0x006AE210`, `0x007F5EE0`), unrelated to AI skill.

---

## 2. Engine Bot AI Call Structure & Data Layouts

### 2.1 Server Frame & Bot Iteration

```text
0x00893A90 (SV_ServerThread / SV_RunFrame loop, 50 ms tick = 20 Hz, `add dword_291C0B0, 32h`)
  ├── 0x00893D9A: call sub_6D10A0   ; G_RunFrame() -> runs GSC VM threads, entity thinks
  └── 0x00893D9F: call sub_5CCB40   ; SV_BotFrame()
        ├── sub_573260()
        ├── maxclients = Dvar_GetInt(dword_25E456C)   ; sv_maxclients
        └── loop i = 0 .. maxclients-1 over client_t* (base dword_291C0C0, stride 0x4E180 = 319872 bytes):
              if (client->state >= 3 && *(int*)(client + 0x4028C) != 0):  // isBot flag
                ├── sub_56EF00(client_t* cl, usercmd_s* cmd)  ; Bot_Think (builds usercmd)
                └── sub_55E7A0(client_t* cl, usercmd_s* cmd)  ; SV_ClientThink (applies usercmd)
```

- **Tick cadence**: **All active bots run synchronously in the same server frame** (every 50 ms / 20 Hz), sequentially `i = 0 .. maxclients-1`. There is no staggering across frames and no GSC execution between bots inside `SV_BotFrame`.

### 2.2 Per-Bot & Per-Client Structs

- **`client_t*`** (`dword_291C0C0`, stride `0x4E180` = `319872` bytes):
  - `+0x00`: `state` (`>= 3` active; `5` = CS_ACTIVE)
  - `+0x514C`: last `usercmd_s` (`0x3C` bytes)
  - `+0x558C`: `gentity_s*`
  - `+0x4028C`: `int isBot`
- **`gentity_s*`** (`&unk_21EF7C0`, stride `796` bytes):
  - `+0x00`: `s.number` (`clientNum`, `0..17`)
  - `+0x154`: `gclient_s*` (`sub_50F460(clientNum)` = `dword_2366B80 + 22520 * clientNum`)
  - `+0x1A8`: `health`
- **`bot_t*`** (`dword_2366BB4`, stride `0x510` = `1296` bytes, indexed by `clientNum`):
  - `+0x00`: `gentity_s*` (`**(int**)bot_t` == `clientNum`)
  - `+0x98`: target pitch (`float`), `+0x9C`: target yaw (`float`), `+0xA0..+0xA4`: smoothed pitch/yaw, `+0xA8..+0xAC`: current pitch/yaw, `+0xB0..+0xB4`: angular pitch/yaw velocity (`sub_81F4A0` writes `esi+0x18` and `esi+0x1C` where `esi = bot_t + 0x98`)
  - `+0x478`: distance to current goal (`float`, compared to `bot_SprintDistance`)
  - `+0x4E0`: stance (`1`=crouch, `2`=prone)
  - `+0x4E4`: `stunEndTime` / freeze timer
  - `+0x4E8`: `nextFireTime` (`level.time + irand(bot_MinFireTime, bot_MaxFireTime)`)
  - `+0x50C`: `uint16_t actionFlags` (`bit 1 (0x02)` = sustained fire, `bit 12 (0x1000)` = one-shot fire, etc.)

### 2.3 Aim / Movement / Fire Call Tree

```text
sub_56EF00 (Bot_Think: cl, cmd)
  ├── [0x0056EF19 / 0x0056EF48] reads bot_Fov -> updates global flt_D4CCFC & unk_21C46E4 (cos, UNREAD)
  ├── sub_65B0E0(bot_t*)                      ; view kick / recoil spring decay
  ├── sub_81E3F0(bot_t*, cmd, ...)            ; Bot_UpdateAimAndMove (eax=bot_t*, esi=cmd)
  │     ├── if (bot_t+0x84): sub_5243C0       ; scripted lookAt -> sub_4775E0
  │     ├── else:
  │     │     ├── sub_4DFCE0                  ; copy move speed
  │     │     ├── sub_4D5D30(bot_t*, goal, cmd, ...)
  │     │     │     ├── sub_4775E0(bot_t*, cmd)
  │     │     │     └── sub_669430(bot_t*, cmd)  ; [0x00669757] reads bot_SprintDistance
  │     │     └── sub_4775E0(bot_t*, cmd)
  │     └── sub_4775E0(bot_t*, cmd)           ; Bot_TurnTowardGoal
  │           └── sub_81F7A0                  ; computes normalized pitch/yaw rate using:
  │                 │                           aim_turnrate_pitch (0x01065DE8), aim_turnrate_pitch_ads (0x01065894),
  │                 │                           aim_turnrate_yaw   (0x01065864), aim_turnrate_yaw_ads   (0x01065E08)
  │                 └── sub_81F4A0            ; esi = bot_t + 0x98
  │                       └── [0x0081F530] reads bot_YawSpeed -> scales BOTH pitch & yaw speeds!
  └── [0x0056F141 / 0x0056F14C] reads bot_MaxFireTime & bot_MinFireTime -> schedules bot_t+0x4E8

GSC VM (G_RunFrame -> PlayerCmd_ThrowGrenade @ 0x00824F60)
  └── sub_54D190(client_t*, origin, weapon)   ; [0x0054D1C8] reads bot_AllowGrenades
```

---

## 3. Caching Findings

- **Per-bot caching**: **None.** None of `bot_YawSpeed`, `bot_MinFireTime`, `bot_MaxFireTime`, `bot_SprintDistance`, or `bot_AllowGrenades` are copied into `bot_t` or `gclient_s` at spawn/connect/think time. All 5 are read live via `Dvar_GetFloat` / `Dvar_GetInt` / `Dvar_GetBool` at the moment of use.
- **Transient timer state**: `bot_MinFireTime` / `bot_MaxFireTime` only produce a `nextFireTime` timestamp (`bot_t + 0x4E8 = level.time + irand(min, max)`) when a bot actually fires.
- **Global cache (`bot_Fov`)**: `sub_56EF00` caches `bot_Fov` globally in `flt_D4CCFC` and `unk_21C46E4` (`cos`), not per-bot, and `unk_21C46E4` is never read elsewhere.

---

## 4. Feasibility Verdict

### Option (a): GSC-Only — **IMPOSSIBLE** (except `bot_AllowGrenades`)

- **Why dvar timing tricks fail**:
  1. Nothing is cached per-bot at spawn/connect, so changing a dvar at spawn and restoring it has zero effect.
  2. `SV_BotFrame` (`0x005CCB40`) iterates all bots in a single synchronous C++ loop after `G_RunFrame` (`0x006D10A0`), so GSC cannot swap dvars between bot `i` and bot `i+1`.
- **Builtin / player field check** (all three `.rdata`/`.data` tables inspected exhaustively):
  - **Player Methods** (`0x00C726A8..0x00C740B8`, 278 entries): bot methods are `addgoal`, `cancelgoal`, `atgoal`, `hasgoal`, `getgoal`, `pressattackbutton`, `throwgrenade`, `getlookaheaddist`, `getlookaheaddir`, `lookat`, `clearlookat`, `allowattack`, `pressads`, `pressmelee`, `getthreats`, `botsighttracepassed`, `botsetfailsafenode`, `botsetdefaultclass`, `botclassadditem`, `botclasssetweaponoption`, `botclassaddattachment`, `botleavegame`, `ishostforbots`. None set bot difficulty, yaw speed, fire time, or sprint distance. (Note: `setyawspeed` at `0x005F5BA0` belongs to the vehicle/turret/script_mover method table at `0x00C74F10`/`0x00C777C0`, not players.)
  - **Client Fields** (`0x00C71FE8..0x00C72668`, 52 entries): standard fields (`sessionteam`, `maxhealth`, `pers`, `sprinting`, etc.); no bot AI tuning fields.
  - **Global Functions** (`0x00D4DC38..0x00D51748`, 630 entries): only `allowbottargetting` (`0x0084A150`).
  - `setperk` / `allowsprint` / `allowattack` / `setclientaimlockonpitchstrength` affect weapon/movement permissions or player mechanics, not the `bot_*` dvar multipliers.
- **Exception (`bot_AllowGrenades`)**: Since `sub_54D190` is only ever called from GSC `self throwgrenade()`, GSC already has full per-bot control by skipping `self throwgrenade()` when `bot_get_difficulty() == "easy"`.

### Option (b): Plutonium r5369 Plugin — **FEASIBLE (HIGH CONFIDENCE)**

Only **4 hook sites** (or 5 if also hooking `bot_AllowGrenades`) are needed. Every site is a clean 5-byte `E8 rel32` `call` to a `__cdecl` `Dvar_Get*` helper, with `bot_t*` already in a callee-saved register:

| Dvar | Patch VA | Function | Exact Original Bytes (16B window from patch VA) | Target Callee & Calling Conv | Per-Bot `bot_t*` / `clientNum` Location |
|---|---|---|---|---|---|
| `bot_YawSpeed` | `0x0081F538` | `sub_81F4A0` | `e8 93 50 c4 ff d9 5c 24 10 8b 15 e8 5d 06 01 8b` | `call sub_4645D0` (`__cdecl float(dvar_t*)`, ret `st(0)`) | **`esi`** = `bot_t* + 0x98` -> `bot_t* = esi - 0x98`; `clientNum = **(int**)(esi - 0x98)` (or `(bot - *0x02366BB4) / 1296`). Untouched from `0x0081F4A0` entry. |
| `bot_MaxFireTime` | `0x0056F147` | `sub_56EF00` | `e8 74 ee ed ff 8b 0d 88 46 1c 02 83 c4 04 50 51` | `call sub_44DFC0` (`__cdecl int(dvar_t*)`, ret `eax`) | **`edi`** = `bot_t*` -> `clientNum = **(int**)edi` (or `(edi - *0x02366BB4) / 1296`). |
| `bot_MinFireTime` | `0x0056F157` | `sub_56EF00` | `e8 64 ee ed ff 83 c4 04 50 e8 db 7a 15 00 83 c4` | `call sub_44DFC0` (`__cdecl int(dvar_t*)`, ret `eax`) | **`edi`** = `bot_t*` -> `clientNum = **(int**)edi`. |
| `bot_SprintDistance` | `0x0066975D` | `sub_669430` | `e8 6e ae df ff d9 87 78 04 00 00 83 c4 04 df f1` | `call sub_4645D0` (`__cdecl float(dvar_t*)`, ret `st(0)`) | **`edi`** = `bot_t*` -> `clientNum = **(int**)edi`. |
| *(Optional)* `bot_AllowGrenades` | `0x0054D1CE` | `sub_54D190` | `e8 1d 55 0d 00 83 c4 08 84 c0 75 08 5f 32 c0 5e` | `call sub_6226F0` (`__cdecl bool(dvar_t*)`, ret `al`) | **`edi`** = `bot_t*` -> `clientNum = **(int**)edi`. |

*(Note: preceding `mov` instructions at `0x0081F530`, `0x0056F141`, `0x0056F14C`, `0x00669757`, `0x0054D1C8` can also be included in the byte-verification window for safety; patching only the 5-byte `E8 rel32` `call` via `naked` stubs that read `esi`/`edi` and either return the per-bot override in `st(0)`/`eax`/`al` or tail-jump to the original `Dvar_Get*` avoids touching any prologue or clobbering registers.)*

**How GSC feeds the per-bot table to the plugin**:
1. **Dvar-table approach (zero GSC coupling — safe if plugin is absent)**:
   - `bots_17.gsc` assigns each bot's difficulty to a per-slot dvar: e.g. `setdvar("bots17_diff_" + self getentitynumber(), diffIdx)` (`0=easy`, `1=normal`, `2=hard`, `3=fu`, `-1=use global`).
   - Plugin caches a `int g_bot_diff[18]` table (populated on `callbacks()->on_game_init` or lazily/periodically from the 18 dvars, or updated via `setdvar` callback / `scheduler()->every` / reading `dvar->current.integer` directly from cached `dvar_t*` pointers) and maps `0..3` to the exact stock difficulty values for `bot_YawSpeed`, `bot_MinFireTime`, `bot_MaxFireTime`, `bot_SprintDistance` (plus `bot_AllowGrenades`).
2. **Plutonium V1 SDK GSC method approach (`interface_ptr->gsc()->register_method`)**:
   - `plutonium::sdk::v1::interfaces::gsc::register_method` passes `types::entref` (`uint16_t entnum`, `uint16_t classnum`), so GSC could call `self bots17setdiff(diff)` directly. Downside: GSC scripts would fail with `Unresolved external` if the DLL isn't loaded. Thus **per-slot dvars** (or dvars + optional ini overrides) are safer.

### Option (c): Other Notable Findings

- **Why the user's "veteran bots turn/react faster" goal is still achievable**:
  - **Reaction time** (`bot_MinReactionTime` / `bot_MaxReactionTime`) in the engine is **unused**; bot reaction / target acquisition / aim convergence is already in GSC (`_bot.gsc` / `_bot_combat.gsc`) and already per-bot via `bots_17.gsc`.
  - **Turn speed** IS in the engine (`bot_YawSpeed` at `0x0081F538`) and scales **both** yaw and pitch turning! Notably, stock `_bot.gsc:1489-1510` omits `bot_YawSpeed` in the `"easy"` branch (leaving recruits at whatever `bot_YawSpeed` was last set to, or default `1.0`), whereas `"fu"` sets `2.0`, `"hard"` sets `1.4`, `"normal"` sets `1.2`. Making `bot_YawSpeed` per-bot (e.g., `easy=0.8..1.0`, `normal=1.2`, `hard=1.4`, `fu=2.0`) will create an immediate, noticeable turn-speed gap between recruits and veterans.
  - **Fire burst cadence** (`bot_MinFireTime` / `bot_MaxFireTime`) is also active (`fu` 100-250 ms vs `easy` 900-1000 ms), so hooking those 2 sites (`0x0056F147`, `0x0056F157`) will likewise differentiate sustained fire cadence per bot.
  - **Pitch/Yaw acceleration (`aim_turnrate_*`)**: `sub_81F4A0` and `sub_81F7A0` read `aim_turnrate_pitch` (`0x01065DE8`), `aim_turnrate_pitch_ads` (`0x01065894`), `aim_turnrate_yaw` (`0x01065864`), `aim_turnrate_yaw_ads` (`0x01065E08`), `aim_accel_turnrate_enabled` (`0x01065858`), `aim_accel_turnrate_lerp` (`0x01065DDC`), `aim_slowdown_enabled` (`0x01065E38`), etc. All of these are multiplied by `bot_YawSpeed` inside `sub_81F4A0`.

---

## 5. Plutonium r5369 Caveat & Static-Only Unknowns

Because Plutonium r5369 applies its own runtime detours/patches before `plugins\*.dll` runs `on_initialize` / `on_startup`, and **no game process was launched**, the following are **UNVERIFIED (static analysis only)** and must be validated at runtime / in-game:

1. **Runtime byte integrity at patch sites**: Plutonium r5369 commonly hooks top-level functions (`SV_Frame`, `G_RunFrame`, `SV_BotFrame` `0x005CCB40`, `Dvar_Register*`, `Dvar_Get*` prologues, or `Scr_GetMethod`), and could theoretically patch `sub_56EF00` (`Bot_Think`) prologue. The 5 deep mid-function `E8 rel32` call sites (`0x0081F538`, `0x0056F147`, `0x0056F157`, `0x0066975D`, `0x0054D1CE`) are unlikely to be modified by Plutonium, **but cannot be proven untouched statically**. The plugin must verify the exact 16-byte context (matching `poolexpand_wt.cpp`'s self-check discipline) and abort cleanly if any byte differs.
2. **Thread/calling-site assumptions**: Static xrefs show `sub_81F4A0` is only called from `sub_81F7A0` <- `sub_4775E0` <- bot AI (`sub_81E3F0` / `sub_4D5D30` / `sub_5243C0`). A bounds check on `bot_t*` (`bot >= g_botBase && bot < g_botBase + 18 * 1296` and `(bot - g_botBase) % 1296 == 0`) should still be performed in the hook before dereferencing `clientNum`, in case any unanalyzed/runtime caller invokes `sub_81F4A0` with non-`bot_t` `esi`.
3. **Gameplay impact**: Whether `bot_YawSpeed` per-bot scaling feels balanced with `bots_17.gsc`'s script-layer aim convergence, and whether `bot_SprintDistance` in `sub_669430` is visibly overridden by GSC `allowsprint()` calls in `_bot_combat.gsc`, can only be confirmed in-game.
