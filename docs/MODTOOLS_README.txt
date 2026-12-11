BO2 (T6) mod tools - map of tools/
==================================
For a full table of all tools/ and plugins/ folders, see docs/TOOLS_OVERVIEW.md.
Project setup and third-party prerequisites: SETUP.md and THIRD_PARTY.md.
Dated project history: docs/CHANGELOG.md.
Python tools: run with "python -I" (isolated). The game must be fully closed before reinstalling a loaded mod.

1. External third-party tools (NOT shipped with this repo; see THIRD_PARTY.md)
------------------------------------------------------------------------------
gsc-tool             xensik/gsc-tool 1.6.2 (GPL-3.0). Syntax check only (does NOT check external function names):
                       gsc-tool.exe -m comp -g t6 -s pc -y <path-to-script.gsc>
                       gsc-tool.exe -m decomp -g t6 -s pc <compiled .gsc>
OpenAssetTools       Laupetin/OpenAssetTools v0.34.1+ (GPL-3.0, required for weapon silencer overrides; v0.34.0 also
                     used by some older scripts): Unlinker.exe (list / dump a fastfile), Linker.exe (build mod.ff),
                     ImageConverter.exe (--t6, DDS -> IWI).
                       Unlinker.exe --list <BO2_GAME>\zone\all\patch_mp.ff
                       Unlinker.exe --include-assets rawfile,script -o <outdir>\?zone? <BO2_GAME>\zone\all\patch_mp.ff
                     Other useful --include-assets: weapon, attachment, attachmentunique, stringtable, xmodel, ...
                     MapPort also requires LJW-Dev OAT_BSP_2.0 (separate build for custom BSP linking).
GrayWolf-0.13.0      GrayWolf (GPL-3.0): offline reader for IW5/MW3 fastfiles, used to export MW3 fx (tools/MW3Port/extract_fx.py).
.NET 10 SDK          Required to build and run tools/SnowExtract (CUE4Parse).
7-Zip                Required by tools/Release installer builders (7z.exe + 7z.sfx).
Visual Studio 2022   x86 Desktop C++ toolset + Plutonium V1 Plugin SDK headers, required to build plugins/ DLLs from source.

Notes on stock game dumps (generated locally by Unlinker / gsc-tool from your own BO2 install, never shipped):
- Lua dumped from fastfiles is compiled HavokScript bytecode (header 1B 4C 75 61 51): only strings are readable.
- Stock bot menu: ui_mp/t6/gameoptions.lua (MPUI_0_BOTS..MPUI_11_BOTS). Stock _bot.gsc: bots spawn while
  players.size < (islocalgame() ? 10 : 18).
- Plutonium loads plain-text .gsc from storage\t6\raw\scripts (r5369) or storage\t6\scripts (r4047), so compiling
  is only a syntax check (except Android T6Requiem, which requires compiled .gsc).

2. Top-level utility scripts and docs
-------------------------------------
tools/paths.py           Single source of project paths (GAME, TOOLS, OAT, OAT_341, GSC_TOOL, GRAYWOLF, BLENDER,
                         SEVENZ, DOTNET, R5369, R5369_RAW, CAMO_SHARED, MW3_REF, MATERIAL, IW5, CLEAN_PACK, ...).
                         Configured via BO2_* environment variables or tools/config.local.json (copy from
                         tools/config.local.json.example). Run "python -I tools/paths.py" to check every path.
tools/gsc_check.py       Run "python tools/gsc_check.py": gsc-tool syntax check of non-third-party scripts + finds
                         undefined ::functions and prefix-calls. RUN AFTER EVERY GSC EDIT.
tools/r5369_sync.py      Syncs scripts/mp and ui_mp to Plutonium r5369 storage/t6/raw/ (skips third-party bots*.gsc,
                         ranked.gsc, .bak*, mainmenu.lua, and newer official files).
tools/r5369_staging/     Helper PowerShell scripts for r5369 migration (bots_switch.ps1, save_compat.ps1).
docs/TOOLS_OVERVIEW.md   Structured table of every tools/ and plugins/ directory (purpose, entry script, status).
docs/BOTS.md             17 bots + difficulty mix + no-AI dummy bots (mechanisms, dvars, pitfalls).
docs/dummy_commands.md   User-facing console commands for the dummy bots (keep in sync with bots_dummy.gsc).
docs/give_weapon_list.md Numbered list of 49 ported MW3 weapons for give_weapon.gsc.
docs/R5369_MIGRATION.md  r4047 -> r5369 LAN migration differences, steps, and regression notes.
docs/CHANGELOG.md        Dated history of the whole project.

3. Mod builders and toolkits (see docs/TOOLS_OVERVIEW.md for full table)
------------------------------------------------------------------------
[WeaponForge]   Weapon editor + master packer; merges characters, anim packs, external mods, MW3 guns, calling cards,
                emblems, main menu bg, prestige clear, and scripts into a single mp_weaponforge mod.
[CharForge]     PMX / UE4 character model -> BO2 6-faction player model mod (viewhands, hitbox, joint_fix, thermal,
                physics chains, facial expressions).
[AnimForge]     First-person weapon animation pack retargeting & builder (modern COD -> BO2 viewmodels).
[MW3Port]       MW3 (IW5) multiplayer gun -> BO2 standalone new weapon (anims, sounds, attachments, 3rd person, ADS).
[Camo]          4 DLC-slot custom camo builders (blackgold, whitegold, bluewhite, redwhite) + shared/ common library.
[MapPort]       MW3 (IW5) multiplayer map -> BO2 (Plutonium r5369 custom BSP) conversion scripts and research notes.
[SnowExtract]   UE4 (Snowbreak) local asset extraction toolchain (CUE4Parse + .NET 10), PMX conversion & Blender preview.
[BaishaM27]     Reference weapon model swap: external rifle skin replacing stock BO2 M27 (hk416_mp) look.
[BaiShaZouMing] Reference standalone custom weapon: external rifle model + M16 anims + dual-mag reload + M27 stats.
[QxsqDM]        Reference killstreak model swap: external Gatling skin replacing Death Machine (minigun_mp) + icons.
[CardTest]      Custom calling card (emblem_bg_default / weapons) and multi-layer monochrome emblem builder.
[MainMenuBG]    BO2 MP main menu background (menu_mp_soldiers) replacement builder + research notes.
[PrestigeClear] Makes the Prestige Master (prestige 11) rank icon fully transparent.
[MenuMusic]     BO2 soundbank (.sabs) 48 kHz FLAC stream extractor.
[RequiemExport] Exports compiled scripts and mods for the Android T6Requiem port (+ ARM64 guest ELF pool patcher).
[Release]       7-Zip SFX one-click installer builders and templates (targets legacy Plutonium r4047 layout).
[WeaponLimit]   Reverse-engineering reports & probes for T6 256 weapon ID / [256] clip table / attachmentunique limits.
[CallingCard]   Reverse-engineering reports & IDA scripts for the 18-player Hexed calling card / emblem leak bugs.
[BotEngineDiff] Static RE report on t6mp.exe's 23 engine-level bot_* dvars (17 dead, 5 active).

4. Memory-patch plugins (plugins/, source only, offline / LAN only)
-------------------------------------------------------------------
[PoolExpand]      r5369 LAN plugin (poolexpand_wt) relocating the 3 [256] weapon dedup tables to [4096].
[CallingCard]     r5369 LAN plugins (r5369_cardfix / r5369_cardmon) fixing 18-player Hexed card & emblem bugs.
[BotSkill]        r5369 LAN plugin (botskill) enabling per-bot engine YawSpeed and Min/MaxFireTime difficulty.
[OmniMovementFix] Offline binary patcher for third-party omnimovement.dll sideways sprint slowdown.

Notes
-----
- Rebuildable build caches (build/, work/build/, etc.) are excluded from the repo and can be deleted/rebuilt anytime.
- Never replace mod.ff / mod.iwd while BO2 or Plutonium is running; never delete a mod folder wholesale if it contains
  player save files (mpStats / mpClassSets).
