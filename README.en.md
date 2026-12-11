# BO2 (Plutonium T6) Offline Modding Toolchain & Claude Code Skills

[中文完整文档 (Chinese README)](README.md)

An open-source offline modding toolchain, GSC/Lua script collection, engine-limit research archive, memory-patch plugin source suite, and **Claude Code skills** repository for *Call of Duty: Black Ops II* (T6) Multiplayer on **Plutonium (r5369 LAN mode)**.

> Most detailed guides and tool docs in this repository are written in Simplified Chinese, with technical identifiers, engine limits, and CLI commands ready to copy and run on Windows PowerShell.

---

## What Is Included

### Mod Builders & Utilities (`tools/`)
- **WeaponForge** ([user guide](tools/WeaponForge/使用说明.txt) / [dev notes](tools/WeaponForge/DEV_NOTES.md)): GUI weapon stat editor and **master mod packer** that merges custom characters, animation packs, ported MW3 guns, camos, calling cards/emblems, menu backgrounds, and custom maps into a single `mp_weaponforge` mod (BO2 loads only one mod at a time).
- **CharForge** ([README](tools/CharForge/README.txt)): Converts PMX / UE4 character exports into BO2 6-faction player models (viewhands, hitboxes, joint fixes, thermal materials, physics chains, facial rigs).
- **MW3Port** ([README](tools/MW3Port/README.txt)): Ports MW3 (IW5) multiplayer weapons into BO2 as standalone weapons (animations, sounds, attachments, 3rd-person models, ADS alignment, Blender preview panel).
- **AnimForge** ([README](tools/AnimForge/README.txt)): First-person weapon animation retargeting and pack builder.
- **Camo** ([shared README](tools/Camo/shared/README.txt)): Four conflict-free dual-layer custom DLC camo builders (`blackgold`, `whitegold`, `bluewhite`, `redwhite`) plus shared texture/Blender preview helpers.
- **MapPort** ([step-by-step guide, Chinese](docs/MAP_PORTING.md) / [README](tools/MapPort/README.md) / [handoff](tools/MapPort/HANDOFF.md)): IW5-to-T6 multiplayer map porting scripts and research for Plutonium r5369 custom BSPs.
- **SnowExtract** ([README](tools/SnowExtract/README.txt)): Local UE4 (Snowbreak) CUE4Parse (.NET 10) extraction, PMX conversion, and Blender EEVEE preview scripts.
- **Weapon Swap / UI / Misc Tools**: [`BaishaM27`](tools/BaishaM27/README.txt), [`BaiShaZouMing`](tools/BaiShaZouMing/README.txt), [`QxsqDM`](tools/QxsqDM/README.txt), [`CardTest`](tools/CardTest/README.txt), [`MainMenuBG`](tools/MainMenuBG/README.txt), [`PrestigeClear`](tools/PrestigeClear/README.txt), [`MenuMusic`](tools/MenuMusic/README.txt), [`RequiemExport`](tools/RequiemExport/README.txt) (Android T6Requiem exporter), [`Release`](tools/Release/) (offline installer packagers).
- **Reverse-Engineering Research**: [`WeaponLimit`](tools/WeaponLimit/README.md) (256 weapon index & clip dedup table limits), [`CallingCard`](tools/CallingCard/README.md) (18-player Hexed card cache eviction), [`BotEngineDiff`](tools/BotEngineDiff/REPORT.md) (engine `bot_*` dvar usage).
- **Core Helpers**: [`tools/paths.py`](tools/paths.py) (centralized path config & self-check), [`tools/gsc_check.py`](tools/gsc_check.py) (GSC syntax + local reference checker), [`tools/r5369_sync.py`](tools/r5369_sync.py) (syncs `scripts/mp` and `ui_mp` to Plutonium r5369 `raw/`).

### Global Scripts (`scripts/`), Plugins (`plugins/`), Docs (`docs/`) & Skills (`skills/`)
- **Scripts** ([`scripts/mp/`](scripts/mp/), [`scripts/ui_mp/`](scripts/ui_mp/)): 17-bot lobby + mixed difficulties, AI-free dummy targets, weapon giver, TV-guided Javelin, facial animations, and Lua lobby/class fixes (see [`docs/BOTS.md`](docs/BOTS.md)).
- **Plugins (source only, no DLLs)**: [`PoolExpand`](plugins/PoolExpand/r5369_plugin/README.md) (`weaptables` relocation for r5369), [`CallingCard/r5369_cardfix`](plugins/CallingCard/r5369_cardfix/README.md), [`BotSkill`](plugins/BotSkill/README.md) (per-bot engine yaw/firetime), and [`OmniMovementFix`](plugins/OmniMovementFix/patch_omnimovement.py).
- **Core Knowledge Base**: [`docs/loading_rules.md`](docs/loading_rules.md), [`docs/limits.md`](docs/limits.md), [`docs/pitfalls.md`](docs/pitfalls.md), [`docs/WORKFLOW.md`](docs/WORKFLOW.md), and [`CLAUDE.md`](CLAUDE.md).
- **Claude Code Skills** ([`skills/`](skills/)): 6 domain skills covering player models, MW3 weapon porting, weapon animations, weapon camos, and model swaps.

> **Plugin Disclaimer**: All memory-patch plugins under `plugins/` are strictly for **offline / LAN play only** — never load them on public servers or non-LAN modes. Plutonium updates may change offsets (each plugin verifies original bytes before patching and aborts safely on mismatch). Compiled DLLs are not distributed; build from source at your own risk.

---

## What Is NOT Included

- **No game files or extracted assets**: No `.ff`, `.iwd`, models, textures, sounds, or vanilla dumps from BO2, MW3, Snowbreak, or any other game. You must own the games and extract locally.
- **No prebuilt mods or DLLs**: Build `mod.ff` / `mod.iwd` and any plugin DLLs yourself from source.
- **No third-party binaries**: OpenAssetTools, `gsc-tool`, GrayWolf, Bot Warfare, Plutonium, Blender, and Python packages are obtained separately (see [`THIRD_PARTY.md`](THIRD_PARTY.md)).
- **No local configs or decryption keys**: Copy [`tools/config.local.json.example`](tools/config.local.json.example) to `tools/config.local.json` locally.

---

## Quick Start

1. Follow [`SETUP.md`](SETUP.md) to install Python 3.10+, Pillow/NumPy, OpenAssetTools (**both 0.34.1+ for weapons and 0.34.0 for other builders** — see [`docs/pitfalls.md`](docs/pitfalls.md)), `gsc-tool`, Blender (for previews), and Plutonium r5369 in LAN mode.
2. Copy [`tools/config.local.json.example`](tools/config.local.json.example) to `tools/config.local.json` and fill in your local paths (or set `BO2_*` environment variables).
3. Run the path self-check:
   ```powershell
   python tools/paths.py
   ```
4. Read [`docs/loading_rules.md`](docs/loading_rules.md) and [`docs/limits.md`](docs/limits.md), then try a first build with `WeaponForge` or one of the smaller tools (`PrestigeClear`, `Camo`).

---

## Legal Notice & License

- This is an **unofficial fan-made open-source project** and is not affiliated with or endorsed by Activision, Treyarch, Infinity Ward, Plutonium, or the developers/publishers of Snowbreak.
- Users must own legitimate copies of any games they mod or extract from; any extracted assets must stay private and never be redistributed.
- Licensed under **GPL-3.0** — see [`LICENSE`](LICENSE) and [`THIRD_PARTY.md`](THIRD_PARTY.md).
