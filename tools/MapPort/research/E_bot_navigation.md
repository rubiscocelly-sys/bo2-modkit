# Bot Navigation Research for Porting MW3 (IW5) Maps to Black Ops 2 (T6) MP

This report examines how Bot Warfare (`z_svr_bots.iwd`, v2.3.0) navigates bots in MW3 (`IW5`), documents the exact `wps_*.gsc` / CSV waypoint format using `mp_dome` as a parsed reference ([E_dome_waypoints.json](E_dome_waypoints.json)), compares Bot Warfare waypoints against `mp_dome`'s native `MapEnts` `node_*` entities, dissects Black Ops 2 (`T6`) stock bot navigation (`_bot*.gsc`) and Plutonium T6 Bot Warfare (`v1.1.1`), evaluates conversion options for 17-bot MP support, and inspects the Plutonium MW2-in-IW5 maps under MW3's `storage/iw5/`.

---

## Bot Warfare IW5

Extracted from `<MW3_GAME>/storage/iw5/z_svr_bots.iwd` (`103` entries) into `tools/MapPort/work/botwarfare_iw5/`.

### Script-Driven Movement & Engine Builtins (`piw5` Adapter)
IW5 has no native multiplayer bot pathfinding engine; Bot Warfare drives bots **entirely from GSC**, translating script steering and actions into controller/input primitives registered by the Plutonium IW5 adapter (`scripts/mp/bots_adapter_piw5.gsc`):

| `level.bot_builtins` key | `bots_adapter_piw5.gsc` implementation | Role in `_bot_internal.gsc` / `_bot_utility.gsc` |
|---|---|---|
| `"botmovement"` | `self botmovement( forward, right );` (L47-50) | Per-frame (`0.05s`) movement stick input in `[-127..127]` (`doBotMovement_loop`, `_bot_internal.gsc`). |
| `"botaction"` | `self botaction( action );` (L37-40) | Press/release actions (`+fire`/`-fire`, `+ads`/`-ads`, `+gostand`/`-gostand`, `+gocrouch`/`-gocrouch`, `+goprone`/`-goprone`, `+sprint`/`-sprint`, `+melee`/`-melee`, `+reload`/`-reload`, `+frag`/`-frag`, `+smoke`/`-smoke`, `+activate`/`-activate`, `+holdbreath`/`-holdbreath`, `+remote`/`-remote`). |
| `"botangles"` | `self botangles( angles[0], angles[1], angles[2] );` (L62-65) | Smoothly interpolates view angles toward aim/lookahead targets in `bot_lookat()` (`_bot_internal.gsc:3496-3569`). |
| `"botstop"` | `self botstop();` (L42-45) | Clears movement and actions on spawn/reset (`_bot_internal.gsc:149`). |
| `"botmeleeparams"` | `self botmeleeparams( entNum, dist );` (L52-55) | Sets melee lunge target (`do_knife_target`, `_bot_internal.gsc:3159`). |
| `"botremoteangles"` | `self botremoteangles( pitch, yaw );` (L57-60) | Steers remote killstreaks (Predator/AC130/gunner, `_bot_internal.gsc:488,564`). |
| `"printconsole"` | `println( s );` (L15-18) | Console logging without `developer_script`. |
| `"filewrite"`, `"fileread"`, `"fileexists"` | Stubbed (`"scriptdata/" + file`; `fileread` returns `undefined`, `fileexists` returns `false`, L20-35) | Disabled on Plutonium IW5 because IW5 GSC lacks file I/O; forces fallback to GSC waypoint scripts. |

Stance control is **not** a separate engine builtin (`BotSetStance(stance)` in `_bot_utility.gsc` calls `stand()`/`crouch()`/`prone()` in `_bot_internal.gsc:3408-3445`, which toggle `botaction("+gocrouch" / "+goprone")`).

In `doBotMovement_loop()` (`_bot_internal.gsc:968-1044`), each `0.05s` tick computes `dir = move_To - self.bot.moveorigin`, rotates it by `-angles[1]` (player yaw), normalizes to length `127`, negates the right axis `(dir[0], -dir[1], 0)`, and feeds `botmovement(int(dir[0]), int(dir[1]))`. Obstacles along the path are handled dynamically with `bullettrace`:
- If `self ismantling()`: crouches during mantle, stands afterward (L993-1002).
- Forward trace (`+50u` height, `25u` forward): if clear in front and ground trace `40u` down hits flat surface (`normal[2] > 0.9`), jumps (`L1008-1017`); if `surfacetype == "glass"`, knifes (`L1020-1027`); if blocked high (`+50u`) but clear low (`+25u`), crouches (`L1031-1034`).
- `movetowards()` (`_bot_internal.gsc:2910-3014`) detects stalled velocity (`lengthsquared(getvelocity()) < 1000`), calls `doMantle()` (double `jump()` `0.35s` apart, L3019-3030), crouches, knifes, or strafes toward the most open of 8 radial `bullettrace`s (`getRandomLargestStafe`, L3035-3063), firing `"bad_path_internal"` after 2 stuck cycles.

### How Waypoints Are Loaded
1. `scripts/mp/bots.gsc:1-4` starts `maps\mp\bots\_bot::init()`, which spawns `thread load_waypoints()` (`_bot.gsc`).
2. **Per-map Plutonium scripts (`scripts/mp/<map>/wps_<map>.gsc`)**: `z_svr_bots.iwd` ships `55` per-map scripts under `scripts/mp/<mapname>/wps_*.gsc` (`36` stock/DLC MW3 maps + `6` Plutonium custom maps + `13` additional/duplicate map names — let's note exact count is `55` files in `scripts/mp/*/`). Plutonium auto-executes scripts inside `scripts/mp/<mapname>/`, so e.g. `wps_dome.gsc` runs `main()` and assigns `level.waypoints = Dome();`.
3. **CSV / `_custom_map.gsc` fallback (`load_waypoints()`, `_bot_utility.gsc:1285-1342`)**:
   - Initializes `level.waypoints = []` **only if undefined** (`if (!isdefined(level.waypoints))` at L1291, preserving waypoints already set by `wps_<map>.gsc`).
   - Calls `readWpsFromFile(mapname)` (`L1247-1280`), which checks `waypoints/<mapname>_wp.csv` via `BotBuiltinFileExists` / `BotBuiltinFileRead` (65,535-char GSC string cap noted at L1199). Because `bots_adapter_piw5.gsc` stubs out file builtins, `wps.size` is `0` on `piw5`.
   - Falls back to `maps\mp\bots\waypoints\_custom_map::main(mapname)` (`L1310`; in this IWD, `_custom_map.gsc` has an empty `main(mapname)` because per-map `scripts/mp/<map>/wps_*.gsc` populate `level.waypoints` directly).
   - **No dvar-based waypoint loading exists** in `botwarfare_iw5`; map lookup uses `getdvar("mapname")` (`_bot_utility.gsc:1296`). (The in-game editor `_wp_editor.gsc` uses `bots_main_debug*` dvars to draw/edit and dumps GSC code to game log via `logprint` plus CSV to `println` / `BotBuiltinFileWrite`, `_wp_editor.gsc:575-655`.)

### Script A* Pathfinding
`AStarSearch(start, goal, team, greedy_path)` in `_bot_utility.gsc` runs on `level.waypoints`:
- **Start/Goal snapping (`L2219-2256`)**: Picks `getNearestWaypoint(pos)` (linear scan over `level.waypoints`). If `bullettracepassed(pos + (0,0,15), wp.origin + (0,0,15), false, undefined)` fails, falls back to `GetNearestWaypointWithSight(pos)` (`L2157-2181`).
- **Priority Queue & Heuristic (`L2259-2393`)**: Uses a binary min-heap (`NewHeap(::ReverseHeapAStar)`, `f = g + h`) with `openset` and `closed` associative arrays keyed by waypoint index string. Heuristic `h` is squared 3D Euclidean distance `distancesquared(childWp.origin, goalWp.origin)`.
- **Edge cost & anti-crowding (`L2315-2339`)**: `newg = bestNode.g + distancesquared(wp.origin, childWp.origin) * penalty`, where:
  - If `!greedy_path` and `team` is defined, `penalty` multiplies by `level.waypointusage[team][childStr]` (number of friendly bots currently traversing that node, spreading bots across alternate lanes; decremented on completion/cancellation in `cleanUpAStar` / `removeAStar`, `_bot_internal.gsc:2749-2796`).
  - If `childWp.type == "climb" || childWp.type == "prone"`, `penalty += 4` (`_bot_utility.gsc:2333-2336`).
- **Walk loop (`walk_loop` / `doWalk`, `_bot_internal.gsc:2557-2905`)**: When idle, bots pick a random waypoint (`level.waypoints[randomint(level.waypoints.size)].origin`, L2590) or pursue an objective `script_goal` / `target.last_seen_pos`, then step through the reversed A* array via `movetowards(level.waypoints[next_wp].origin)` (`L2877`). `stance_loop()` (`L1187-1276`) listens for `"new_static_waypoint"` and applies the waypoint's `type` stance/climb flag and decides whether to sprint.

---

## Waypoint format

### Schema Across All 55 `wps_*.gsc` Scripts (`9,609` Waypoints)
Parsed via `tools/MapPort/work/scripts_E/parse_waypoints.py` across every `wps_*.gsc` in `botwarfare_iw5/scripts/mp/` and cross-checked with `_wp_editor.gsc:581-648,886-943` and `_bot_utility.gsc:1142-1187`:

| Field | Type | Presence | Description & Usage |
|---|---|---|---|
| `origin` | `float[3]` `(x, y, z)` | Required (9,609 / 9,609) | World coordinates (`self getorigin()` when recorded, i.e., player feet/ground height). Defaults to `(0,0,0)` in `load_waypoints` if missing. |
| `type` | `string` | Required (9,609 / 9,609) | Behavior/stance tag. Observed values across all 55 files: `"stand"` (`7,406`), `"crouch"` (`855`), `"claymore"` (`584`), `"climb"` (`354`), `"grenade"` (`270`), `"javelin"` (`74`), `"tube"` (`54`), `"prone"` (`12`). Note: `"camp"` is a virtual query in `getWaypointsOfType("camp")` (`_bot_utility.gsc:1426-1437`) matching `type == "crouch" && children.size == 1`. |
| `children` | `int[]` | Required (9,609 / 9,609) | Zero-based indices into `level.waypoints` representing traversable neighbor links (`29,020` links across all 55 files). Editor `LinkWaypoint()` (`_wp_editor.gsc:781-836`) always creates bidirectional links. |
| `angles` | `float[3]` `(pitch, yaw, roll)` | Optional (`2,096` / `9,609`) | Player look angles (`self getplayerangles()`). Saved by `_wp_editor.gsc:592-595` when `type` is `"claymore"`, `"tube"`, `"climb"`, `"grenade"`, or `"crouch"` with `children.size == 1` (camp). Used by `_bot_script.gsc` to aim when camping (`L2477`), firing tubes (`L2863`), placing claymores (`L3045`), or throwing grenades. |
| `jav_point` | `float[3]` `(x, y, z)` | Optional (`74` / `9,609`) | Target world coordinate for Javelin lock-on (`self.javelintargetpoint`), saved only when `type == "javelin"` (`_wp_editor.gsc:597-600`). |
| `childCount` | `int` | Legacy/extra (`824` / `9,609`, `0` in `mp_dome`) | Present in older/converted scripts (e.g. `wps_highrise.gsc`, `wps_nuked.gsc`, `wps_favela.gsc`); **not** emitted by `_wp_editor.gsc` v2.3.0 and **never read** by `_bot_utility.gsc` or `_bot_internal.gsc` (which use `.children.size`). |
| Jump flags | — | **Not present** | No jump field exists in either GSC or CSV formats. Jumping/mantling is triggered procedurally in `doBotMovement_loop()` (`_bot_internal.gsc:1010-1017`) and `movetowards()` (`L2962-2965`) or via `"climb"` nodes (`stance_loop`, `L1211-1215`, sets `self.bot.climbing = true`). |

CSV format (`waypoints/<mapname>_wp.csv`, parsed by `parseTokensIntoWaypoint` at `_bot_utility.gsc:1142-1187`): line 0 is integer `waypointCount`, followed by one CSV row per waypoint:
`x y z,child0 child1 ...,type,pitch yaw roll,javX javY javZ,` (with optional empty fields for `angles` and `jav_point`).

### Real Excerpts from `wps_dome.gsc`
From `tools/MapPort/work/botwarfare_iw5/scripts/mp/mp_dome/wps_dome.gsc`:

- **`stand` (lines 8-19):**
```gsc
	/* 19:29 */waypoints = [];
	/* 19:29 */waypoints[0] = spawnstruct();
	/* 19:29 */waypoints[0].origin = (-140.626, 2103.48, -290.875);
	/* 19:29 */waypoints[0].type = "stand";
	/* 19:29 */waypoints[0].children[0] = 1;
	/* 19:29 */waypoints[0].children[1] = 42;
```
- **`climb` with `angles` (lines 380-391, ladder/mantle path):**
```gsc
	/* 19:29 */waypoints[56] = spawnstruct();
	/* 19:29 */waypoints[56].origin = (1366.64, 1045.85, -311.667);
	/* 19:29 */waypoints[56].type = "climb";
	/* 19:29 */waypoints[56].children[0] = 55;
	/* 19:29 */waypoints[56].children[1] = 57;
	/* 19:29 */waypoints[56].angles = (0.284424, 82.8207, 0);
```
- **`claymore`, `javelin` (`jav_point`), `grenade`, and `crouch` camp leaf (`children.size == 1`) (lines 862-886, 902-921):**
```gsc
	/* 19:29 */waypoints[128] = spawnstruct();
	/* 19:29 */waypoints[128].origin = (345.077, -39.7041, -390.375);
	/* 19:29 */waypoints[128].type = "claymore";
	/* 19:29 */waypoints[128].children[0] = 19;
	/* 19:29 */waypoints[128].angles = (17.5452, -61.4241, 0);
...
	/* 19:29 */waypoints[132] = spawnstruct();
	/* 19:29 */waypoints[132].origin = (-721.256, -29.894, -410.604);
	/* 19:29 */waypoints[132].type = "javelin";
	/* 19:29 */waypoints[132].children[0] = 108;
	/* 19:29 */waypoints[132].jav_point = (493.042, 1224.85, -228.721);
...
	/* 19:29 */waypoints[136] = spawnstruct();
	/* 19:29 */waypoints[136].origin = (-432.97, 1212.64, -288.188);
	/* 19:29 */waypoints[136].type = "grenade";
	/* 19:29 */waypoints[136].children[0] = 112;
	/* 19:29 */waypoints[136].angles = (-20.7532, -7.61303, 0);
...
	/* 19:29 */waypoints[139] = spawnstruct();
	/* 19:29 */waypoints[139].origin = (-243.012, -149.104, -194.375);
	/* 19:29 */waypoints[139].type = "crouch";
	/* 19:29 */waypoints[139].children[0] = 91;
	/* 19:29 */waypoints[139].angles = (5.98755, 151.348, 0);
```

### `mp_dome` Totals & Comparison with Native `MapEnts` `node_*` Entities
Parsed JSON saved to [E_dome_waypoints.json](E_dome_waypoints.json) (`count = 209`):
- **Counts by `type`**: `stand`: `148`, `claymore`: `24`, `crouch`: `17`, `grenade`: `9`, `climb`: `6`, `javelin`: `5`.
- **Fields present**: `origin` (`209`), `type` (`209`), `children` (`209`), `angles` (`56`), `jav_point` (`5`).
- **Graph topology**: `626` directed edges (`313` bidirectional pairs, `0` one-way edges); edge lengths `33.3`–`502.5` units (median `190.2` units).

**Comparison with `mp_dome.d3dbsp.ents` native `node_*` entities** (`tools/MapPort/work/scripts_E/compare_dome_graphs.py`):
- **Note on Report B's count**: Report B listed the breakdown `node_pathnode: 327`, `node_cover_left: 70`, `node_cover_right: 64`, `node_cover_stand: 16`, `node_cover_crouch: 16`, `node_concealment_stand: 6`, `node_negotiation_begin: 6`, `node_negotiation_end: 6`. Those 8 numbers actually sum to **`511`** (`505` excluding the `6` `node_negotiation_end` or `begin` entities), confirmed by direct parse of `tools/MapPort/work/iw5_dome/maps/mp/mp_dome.d3dbsp.ents`.
- **Are they the same graph? No — they are completely independent graphs:**
  1. **Zero coordinate overlap**: Comparing the `209` Bot Warfare waypoints against the `511` native `node_*` entities yields **`0` matches within `1.0` unit** (`15` within `32u`, `125` within `64u`). Nearest-neighbor distance from Bot Warfare → native `node_*` is `22.45u` min / `58.64u` median / `86.43u` p90 / `152.90u` max; from native `node_*` → Bot Warfare is `22.45u` min / `78.80u` median / `127.45u` p90 / `215.82u` max.
  2. **Different Z convention**: Native IW5 `node_*` bounding box spans `z = [-428.0, -156.0]` (~`24u` above floor), while Bot Warfare spans `z = [-451.875, -179.875]` (player feet `origin`).
  3. **Different semantics & linkage**: Native IW5 `node_*` entities in `.ents` contain **no neighbor/edge links** (only `6` `node_negotiation_begin` entities have key `1672` `target` pointing to their `node_negotiation_end` partner, e.g. `jumpdown_40`, `ladder_up`, `jumpdown_96`), and include `172` cover/concealment nodes. Bot Warfare `wps_dome.gsc` is a sparser, hand-authored `209`-node explicit adjacency graph (`children[]`) augmented with Bot Warfare tactical leaf nodes (`claymore`, `grenade`, `javelin`, `crouch` camp spots).

---

## T6 bot navigation

### Stock BO2 Engine & GSC Navigation API
Inspected in `<LOCAL_DUMPS>/decompiled/t6/_bot.gsc`, `_bot_combat.gsc`, `_bot_dom.gsc`, `_bot_ctf.gsc`, `_bot_dem.gsc`, `_bot_conf.gsc`, and `tools/MapPort/work/scripts_A/out_patch_mp/decompiled/t6/_load.gsc`:

- **T6 MP does NOT use `botsetgoal` or `setgoal`**: Neither function exists in the decompiled T6 MP bot scripts. Instead, BO2 uses a **prioritized named-goal stack** (`addgoal`, `getgoal`, `hasgoal`, `atgoal`, `cancelgoal`) plus engine pathnode queries:
  - **Pathnode graph queries**:
    - `getallnodes()` — `_load.gsc:463` (iterates all nodes in `setup_traversals()` to initialize `node.type == "Begin"`).
    - `getnearestnode( origin )` — `_bot_combat.gsc:1256` (inside `bot_nearest_node()`, `L1254-1267`).
    - `getnodesinradius( origin, maxradius, minradius [, maxheight, type, maxcount] )` — `_bot.gsc:886` (`"Begin"` mantle nodes), `_bot.gsc:938` (`512` failsafe), `_bot.gsc:2102`, `_bot_combat.gsc:1660,1693`, `_bot_dom.gsc:59,61`, `_bot_ctf.gsc:25,132,342`, `_bot_dem.gsc:16`.
    - `getnodesinradiussorted( origin, maxradius, minradius [, maxheight, type, maxcount] )` — `_bot_combat.gsc:861,883,886,1239,1261,1600`, `_bot_ctf.gsc:335`.
    - `getnode( value, key )` — `_bot.gsc:918` (resolves `node.target` to `node_negotiation_end`).
    - `getvisiblenode( start, end )` & `getvisiblenodes( node )` — `_bot.gsc:1193,1206,1215,1288,1322,1964`, `_bot_dom.gsc:141,148`, `_bot_ctf.gsc:318`.
    - `nodesvisible( node1, node2 )` & `nodescanpath( node1, node2 )` — `_bot.gsc:847`, `_bot_combat.gsc:868,900,1673`, `_bot_ctf.gsc:274,306,353`.
    - `canclaimnode( node, team )` & `setdangerous( team, bool )` / `isdangerous( team )` — `_bot_combat.gsc:894,1701,1707`, `_bot.gsc:2106,2111,2116`.
  - **Goal & pathing builtins**:
    - `findpath( start, end [, entity, ignore, allow_partial] )` — `_bot.gsc:867`, `_bot_combat.gsc:409`, `_bot_conf.gsc:66`, `_bot_ctf.gsc:173,181`, `_bot_dem.gsc:324` (queries engine pathability between points).
    - `addgoal( pos_or_node, radius, priority, name )` — `_bot.gsc:1184` (`"wander"`), `_bot.gsc:1708,1737` (`"care package"`), `_bot.gsc:2014` (`"killstreak"`), `_bot_combat.gsc:50,57,66,328,426` (`"enemy_patrol"`), `_bot_combat.gsc:98,836,917,924` (`"cover"`), `_bot_combat.gsc:872` (`"flee"`), `_bot_dom.gsc:65` (`"dom_flag"`), `_bot_ctf.gsc:121,135,140,164,191` (`"ctf_flag"`), `_bot_dem.gsc:119,135` (`"bomb"`).
    - `getgoal( name )`, `hasgoal( name )`, `atgoal( [name] )`, `cancelgoal( name )` — `_bot.gsc:936,954,988,1121,1157,1212,1250,1254`, `_bot_combat.gsc:15,16,97,191,192,405,864,880`, `_bot_dom.gsc:70,75,88,98`.
    - `getlookaheaddist()` & `getlookaheaddir()` — `_bot.gsc:875-876,994-998,1225` (reads the engine's current path lookahead vector for mantle checks, crouch-under-obstacle `worldtrace`, and idle look-direction).
    - `botsetfailsafenode( [node] )` — `_bot.gsc:920,922,950,956,966,972` (overrides pathing target when stuck or finishing a mantle traversal).
    - `lookat( pos )` / `clearlookat()` — `_bot.gsc:919,1037,1043,1234,1239`, `_bot_combat.gsc:49,384,555,648` (GSC sets aim target; engine interpolates yaw/pitch at `bot_YawSpeed`, `_bot.gsc:1460`).
    - `setstance()`, `allowsprint()`, `allowattack()`, `pressads()`, `pressattackbutton()`, `pressusebutton()`, `pressmelee()`, `pressdtpbutton()` — `_bot.gsc:1013,1022,1041,1294,1654,2130`, `_bot_combat.gsc:10,11,168,252`.

- **Is movement engine-driven over pathnodes? Yes.** Stock `_bot.gsc` and `_bot_combat.gsc` contain **zero** stick/velocity movement calls. GSC only spawns bots (`addtestclient()`, `_bot.gsc:57`), submits goal positions/nodes (`addgoal`), and sets `lookat`/`setstance`/action buttons; `t6mp.exe` natively computes routes over pathnodes (`GameWorldMp` / `MapEnts` `node_pathnode` + `node_negotiation_begin/end` with `spawnflags & 8388608`, `_bot.gsc:886-925`), steers along `getlookaheaddir()`, avoids teammates/obstacles, and executes mantles/ladders.

- **Can a script steer T6 bots along custom waypoints without pathnodes? Yes (on Plutonium T6).**
  While stock T6 GSC has no movement-stick builtin, **Plutonium T6 exposes custom override builtins** wrapped in `scripts/mp/bots_adapter_pt6.gsc`:
  - `self botmovementoverride( forward, right )` / `self botclearmovementoverride()` (`bots_adapter_pt6.gsc:26-34`)
  - `self botbuttonoverride( btn, state )` / `self botclearbuttonoverride( btn )` / `self botclearbuttonoverrides()` (`L36-44,61-64`)
  - `self botaimoverride()` / `self botclearaimoverride()` (`L66-74`) — allows `self setplayerangles(...)` (`bots.gsc:960`)
  - `self botweaponoverride( weap )` / `self botclearweaponoverride()` (`L51-59`)
  - `self botmeleeparams( entNum, dist )` / `self botclearmeleeparams()` (`L91-99`)
  - `getfunction( file, name )`, `replacefunc( orig, new )`, `disabledetouronce( orig )` (`L76-89`)
  As demonstrated locally in [bots_dummy.gsc](../../../scripts/mp/bots_dummy.gsc#L78-L83) (`replacefunc` on `maps/mp/bots/_bot::bot_main`), a custom GSC can replace stock goal/combat loops and steer T6 bots along `wps_dome.gsc` waypoints using `botmovementoverride(forward, right)` + `botbuttonoverride(...)` + `botaimoverride()` without any map pathnodes.

### Bot Warfare for Plutonium T6 (`ineedbots/t6_bot_warfare`)
- **Exists & already installed locally**: `scripts/mp/bots.gsc` (`level.bw_version = "1.1.1"`, L17) + `bots_adapter_pt6.gsc`.
- **How it navigates**: Unlike `botwarfare_iw5`, `t6_bot_warfare` has **no custom waypoint files** and **no script A\*** (`wps_` and `AStarSearch` do not exist in `t6_bot_warfare`). It spawns bots via `addtestclient()` and lets BO2's native pathnode AI drive navigation (calling `getnodesinradiussorted`, `getvisiblenodes`, `getvisiblenode`, `addgoal`, `getgoal`, `findpath` for S&D bomb logic in `bots.gsc:2000-2402`, while stock `_bot*.gsc` handles TDM/FFA/DOM/CTF/DEM/HQ/KOTH/KC). It only invokes `botmovementoverride` / `botbuttonoverride` / `botaimoverride` to add melee lunges (`bots.gsc:931-985`) and jumpshotting/dropshotting (`bots.gsc:990-1075`).

---

## Conversion options

| Option | How It Works | Pros | Cons / Risks | Effort |
|---|---|---|---|---|
| **(a) Convert IW5 `node_*` entities (or Bot Warfare waypoints) → T6 `node_pathnode` in `MapEnts` + `GameWorldMp`** | Emit `node_pathnode` (+ `node_negotiation_begin`/`end`) into `map_col.glb` → `MapEnts` via `LJW-Dev/OpenAssetTools` v2.0 (`MapEntsLinker.cpp`). Note `GameWorldMpLinker.cpp` currently writes an **empty** `GameWorldMp` (`nodeCount = 0`, `extraNodeCount = 128`, `pathVis = nullptr`, `smoothCache = nullptr`, `nodeTree = nullptr`); no public tool builds pre-baked T6 `GameWorldMp` pathdata. `ShepFX/BO1-to-BO2-Porter` (`C_toolchain_survey.md`) showed T6 dynamically links `node_pathnode` entities from `MapEnts` at load up to ~`1,200` nodes (froze at ~`3,300` nodes). Using IW5's `511` native `node_*` entities (which include `node_cover_*` angles and `6` `node_negotiation_*` pairs, well under `1,200`) is preferable to Bot Warfare's `209` waypoints (which lack cover types and are `2.4x` sparser). | Stock `_bot.gsc`, `t6_bot_warfare`, `bots_17.gsc`, and all gamemode AIs (`_bot_dom`, `_bot_ctf`, `_bot_sd`, `_bot_koth`, etc.) work unmodified; native engine obstacle avoidance, `nodesvisible` cover, and mantle animations. | **Unverified for MP 17 bots**: `BO1-to-BO2-Porter` tested ZM zombies (`actor`), not 18-player MP `testclient` bots; MP `findpath` / `getvisiblenode` / `nodescanpath` / `bot_nearest_node` may require baked `GameWorldMp` `pathVis`/`nodeTree` or may drop performance/fail on `node_pathnode`-only `MapEnts`. No public `GameWorldMp` compiler exists. | **Low** to emit `MapEnts` nodes from `mp_dome.d3dbsp.ents` (~100 lines Python); **High** if a custom `GameWorldMp` binary compiler must be written. |
| **(b) Script-driven navigation in T6 using Bot Warfare waypoints (`wps_dome.gsc`)** | Port `botwarfare_iw5`'s `AStarSearch`, `walk_loop`, `movetowards`, and `doBotMovement_loop` to T6 GSC (`storage/t6/scripts/mp/`), hooking `_bot::bot_main` / `_bot_combat` with `replacefunc`, and driving movement/actions/aim via `botmovementoverride`, `botbuttonoverride`, and `botaimoverride` (`bots_adapter_pt6.gsc`). | Guaranteed independent of `GameWorldMp` / `node_pathnode`; immediately reuses pre-made `wps_*.gsc` graphs for all `36` MW3 maps (+ `6` MW2 maps) in `z_svr_bots.iwd`. | Loses native T6 obstacle avoidance, mantle animations (`node_negotiation`), cover claiming, and stock objective AI (`_bot_dom`/`_bot_sd`/etc. must be rewritten or ported); running `17` concurrent GSC `AStarSearch` + `0.05s` `bullettrace` loops could hit T6 script/server frame budgets; `bot_combat` aiming vs `botaimoverride` conflicts need care. | **Medium-High** (straightforward port of `_bot_internal.gsc` movement, moderate work to integrate combat + MP objectives, requires live 17-bot stress test). |
| **(c) Hybrid: `MapEnts` `node_pathnode` primary + script waypoint fallback** | Start Milestone 1 by emitting the `511` IW5 `node_*` entities (`node_pathnode` + `node_cover_*` + `node_negotiation_*` with `spawnflags "8388608"`) into `map_col.glb` → `MapEnts` alongside `GameWorldMpLinker`'s empty `GameWorldMp` and testing 17 stock/Bot Warfare bots in-game. Keep `wps_dome.gsc` + `botmovementoverride` as the fallback if `node_pathnode`-only `MapEnts` fails `findpath()`/`getnodesinradius()` or hangs in MP. | Minimal upfront work; preserves full stock/Bot Warfare 17-bot compatibility if T6 engine auto-links `MapEnts` pathnodes for MP bots too; cleanly falls back to proven `wps_*.gsc` data if `GameWorldMp` `pathVis` is mandatory. | If option (a) fails in-game, still requires implementing option (b) or reverse-engineering `GameWorldMp` (`PathData` in `T6_Assets.h:L1136`). | **Low** initially; escalates only if runtime test fails. |

---

## IW4 maps in IW5

Inspected `<MW3_GAME>/storage/iw5/` (read-only):

### Files Observed
1. **Top-level MW2-port / custom IWDs (`storage/iw5/mp_*.iwd`)** — all contain **only** `images/*.iwi` texture files (no `.ff`, `.gsc`, or `.arena`):
   - `mp_favela.iwd` (`22,154,090` B, `152` `.iwi`)
   - `mp_highrise.iwd` (`4,322,375` B, `21` `.iwi` + `images/`)
   - `mp_nightshift.iwd` (`10,865,065` B, `122` `.iwi` — MW2 Skidrow)
   - `mp_nuked.iwd` (`98,014,424` B, `707` `.iwi` + `images/` — BO1 Nuketown)
   - `mp_rust.iwd` (`13,988,877` B, `38` `.iwi` + `images/`)
   - `mp_test.iwd` (`341,882` B, `2` `.iwi` + `images/`)
2. **`storage/iw5/zone/` (`23` `.ff` files)**:
   - Custom/ported map zones matching the 6 IWDs above: `mp_favela.ff` (`36,050,474` B) + `mp_favela_load.ff` (`815` B), `mp_highrise.ff` (`48,960,248` B) + `mp_highrise_load.ff` (`740` B), `mp_nightshift.ff` (`45,419,615` B) + `mp_nightshift_load.ff` (`794` B), `mp_nuked.ff` (`18,861,756` B) + `mp_nuked_load.ff` (`737` B), `mp_rust.ff` (`25,014,836` B) + `mp_rust_load.ff` (`698` B), `mp_test.ff` (`366,321` B). *(Note: `z_svr_bots.iwd` already includes `wps_*.gsc` waypoint scripts for all 6 of these maps!)*
   - Plutonium core/team zones: `plutonium_code_post_gfx_mp.ff`, `plutonium_common_map.ff`, `plutonium_common_mp.ff`, `plutonium_controller_mp.ff`, `plutonium_dlc01_ui_mp.ff`, `plutonium_patch_mp.ff`, `plutonium_ui_mp.ff`, `team_delta_multicam.ff`, `team_opforce_air.ff`, `team_opforce_henchmen.ff`, `team_opforce_snow.ff`, `team_sas_urban.ff`.
3. **`storage/iw5/usermaps/` (`59` directories; `57` `.arena`, `116` `.ff`, `60` `.iwd`)**:
   - Includes numerous MW2 (`mp_afghan`, `mp_boneyard`, `mp_checkpoint`, `mp_compact`, `mp_complex`, `mp_derail`, `mp_estate`, `mp_fuel2`, `mp_invasion`, `mp_storm`, `mp_subbase`, `mp_trailerpark`, `mp_underpass`, `mp_vacant`, etc.), CoD4 (`mp_backlot_sh`, `mp_bog_sh`, `mp_cargoship`, `mp_citystreets`, `mp_countdown`, `mp_crash`, `mp_creek`, `mp_crossfire`, `mp_farm`, `mp_killhouse`, `mp_overgrown`, `mp_shipment`, etc.), and BO2 (`mp_raid`) ports.

### `Unlinker.exe --list` Results & Format Diagnosis
Running `<OAT_341>/Unlinker.exe --no-color --list` failed on every tested `storage/iw5/zone/*.ff` and `storage/iw5/usermaps/*/*.ff` file:
```text
ERROR: Failed to load zone "<MW3_GAME>/storage/iw5/zone/mp_favela.ff": Could not create factory for zone 'mp_favela'.
Failed with 0 warnings, 1 errors
```
(Identical `Could not create factory for zone '<name>'` error for `mp_highrise.ff`, `mp_nightshift.ff`, `mp_rust.ff`, `mp_nuked.ff`, `mp_test.ff`, `mp_favela_load.ff`, `plutonium_common_map.ff`, `usermaps/mp_crash/mp_crash.ff`, and `usermaps/mp_raid/mp_raid.ff`.)

Inspecting the first 32 bytes of those fastfiles explains why:
- Stock MW3 `zone/chinese/mp_dome.ff` starts with `IWff0100`, version `1` (`\x01\x00\x00\x00`), signed chunk `IWffs100`.
- **All** 12 checked `storage/iw5/zone/*.ff` files and **all** `57` `<map>.ff` files in `storage/iw5/usermaps/` start with **`IWffu100`**, version **`2000`** (`\xd0\x07\x00\x00`), followed by Zstandard frame magic `\x28\xb5\x2f\xfd` (`ZoneTool` / Plutonium custom unsigned Zstd-compressed IW5 zone format).

### Are They an IW4 Route Reusing the IW5 Pipeline?
**Conceptually yes, but practically blocked with OAT `0.34.1`.** Because Plutonium/ZoneTool already ported these MW2 (IW4) maps into IW5 zone + `.iwi` format (and Bot Warfare already has `wps_*.gsc` for the 6 `zone/` maps), they do not require an IW4 parser. However, mainline OAT `0.34.1` `Unlinker.exe` only supports stock `IWff0100` (`ver=1`) IW5 zones and rejects `IWffu100` (`ver=2000`, Zstd). Until a Zstd/ZoneTool-capable unpacker is used (and `GrayWolf 0.13.0` compatibility with `IWffu100 ver=2000` is unconfirmed), stock MW3 maps in `zone/chinese/` (`IWff0100 ver=1`, such as `mp_dome.ff`) remain the directly accessible pipeline inputs.

---

## Sources

### Files & Directories Inspected
- Bot Warfare IW5 extracted into `tools/MapPort/work/botwarfare_iw5/` from `<MW3_GAME>/storage/iw5/z_svr_bots.iwd`:
  - `maps/mp/bots/_bot.gsc`, `_bot_internal.gsc`, `_bot_script.gsc`, `_bot_utility.gsc`, `_wp_editor.gsc`, `waypoints/_custom_map.gsc`
  - `scripts/mp/bots.gsc`, `bots_adapter_piw5.gsc`, `bots_wp_editor.gsc`, `mp_dome/wps_dome.gsc`, `mp_highrise/wps_highrise.gsc` (and all 55 `wps_*.gsc` files scanned)
- Decompiled T6 scripts:
  - `<LOCAL_DUMPS>/decompiled/t6/_bot.gsc`, `_bot_combat.gsc`, `_bot_dom.gsc`, `_bot_ctf.gsc`, `_bot_dem.gsc`, `_bot_conf.gsc`
  - `tools/MapPort/work/scripts_A/out_patch_mp/decompiled/t6/_load.gsc`
- Local T6 Bot Warfare & 17-bot scripts:
  - `storage/t6/scripts/mp/bots.gsc`, `storage/t6/scripts/mp/bots_adapter_pt6.gsc`, `storage/t6/scripts/mp/bots_dummy.gsc`, `docs/BOTS.md`
- MW3 `mp_dome` native entities & prior reports:
  - `tools/MapPort/work/iw5_dome/maps/mp/mp_dome.d3dbsp.ents`
  - `tools/MapPort/README.md`, `research/A_t6_mp_map_anatomy.md`, `research/B_iw5_map_anatomy.md`, `research/C_toolchain_survey.md`
- IW4-in-IW5 files (read-only): `<MW3_GAME>/storage/iw5/mp_*.iwd`, `storage/iw5/zone/*.ff`, `storage/iw5/usermaps/*/`
- Scripts & outputs written:
  - `tools/MapPort/work/scripts_E/parse_waypoints.py`
  - `tools/MapPort/work/scripts_E/compare_dome_graphs.py`
  - `tools/MapPort/research/E_dome_waypoints.json`

### Commands Run
- Python `zipfile` extraction of `z_svr_bots.iwd` → `Extracted 103 entries to tools/MapPort\work\botwarfare_iw5`
- `python tools/MapPort/work/scripts_E/parse_waypoints.py` → `9,609` waypoints scanned across 55 `wps_*.gsc` files; `mp_dome`: `209` waypoints (`45,001` B JSON)
- `python tools/MapPort/work/scripts_E/compare_dome_graphs.py` → `209` WPs vs `511` native `node_*` entities (`0` matches `<1u`, `626` directed edges)
- `<OAT_341>/Unlinker.exe --no-color --list` on `mp_favela.ff`, `mp_highrise.ff`, `mp_nightshift.ff`, `mp_rust.ff`, `mp_nuked.ff`, `mp_test.ff`, `mp_favela_load.ff`, `plutonium_common_map.ff`, `mp_crash.ff`, `mp_raid.ff` → `Could not create factory for zone` (`IWffu100 ver=2000`)

### Web References
- `ineedbots/t6_bot_warfare`: https://github.com/ineedbots/t6_bot_warfare (confirms native T6 engine navigation without custom waypoint files, matching local `storage/t6/scripts/mp/bots.gsc` v1.1.1)
- OpenAssetTools `ZoneWriting.cpp` / ZoneTool `IWffu100` Zstd custom fastfile format references

---

## Unconfirmed

1. **Whether T6 MP `testclient` bots navigate on `node_pathnode`-only `MapEnts` with an empty `GameWorldMp`**: `ShepFX/BO1-to-BO2-Porter` proved BO2 dynamically links `node_pathnode` entities from `MapEnts` for **Zombies (`actor`)** when `GameWorldMp` has `nodeCount = 0`, and forum reports claim ShepFX's BO1→BO2 MP ports have working bots, **but** we have not compiled or booted a custom MP `.ff` with `node_pathnode` + empty `GameWorldMp` (`LJW-Dev` `GameWorldMpLinker.cpp`) to verify whether MP `findpath()`, `getvisiblenode()`, `nodescanpath()`, and 17 `testclient` bots work without pre-baked `PathData` (`pathVis`, `smoothCache`, `nodeTree`).
2. **Performance & combat integration of 17 script-driven bots in T6 (`botmovementoverride`)**: `t6_bot_warfare` only uses `botmovementoverride` briefly for dropshotting; running `17` concurrent GSC `AStarSearch` + `0.05s` `bullettrace` loops in `t6mp.exe` has not been benchmarked.
3. **Asset types inside `IWffu100 ver=2000` custom IW5 fastfiles (`mp_favela.ff` etc.)**: OAT `0.34.1` `Unlinker.exe` rejected all `IWffu100 ver=2000` zones (`Could not create factory for zone`), and we did not test `GrayWolf.exe` on them, so exact per-type asset counts (`gfxworld`/`clipmap`/`mapents` and whether native `node_*` entities remain in MW2-port `.ents`) are unconfirmed.
