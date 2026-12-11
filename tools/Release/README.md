# Release — 7-Zip SFX 一键安装包制作脚本（仅面向旧版 Plutonium r4047 布局）

本目录包含将本地已构建好的 Mod（`mp_mw3_weapons_lite` 或 `mp_weaponforge`）连同配套脚本、Lua 覆盖、旧版 `bin4047\faultrep.dll` 以及卸载/校验批处理打包成 **7-Zip 自解压一键安装包（`.exe`）** 的脚本与模板。

> **重要声明**：
> 1. **本仓库不随附任何构建好的安装包成品（`.exe` / `.7z`）或 Mod 文件**，只提供打包脚本与模板。
> 2. **仅面向旧版 Plutonium r4047 目录布局**（`<BO2_GAME>\bin4047\` 与 `<BO2_GAME>\storage\t6\`），**不适用于官方 Plutonium r5369**（r5369 的目录结构位于 `%LOCALAPPDATA%\Plutonium\storage\t6\raw\` 且使用 `plugins\` DLL 插件而非 `bin4047\faultrep.dll`）。
> 3. 打包产物包含内存补丁（`faultrep.dll`），**仅供个人离线游玩使用，严禁用于联网对战**。

## 前置依赖与路径配置

通过环境变量或 `tools/config.local.json`（见 [`tools/paths.py`](../paths.py) 与 [`tools/config.local.json.example`](../config.local.json.example)）配置以下路径：

| 变量 / 配置键 | 必需 | 说明 |
|---|---|---|
| `BO2_GAME` (`game`) | 是 | 已安装好待打包 Mod、全局脚本、Lua 与 `bin4047\faultrep.dll` 的本地 BO2 工作目录 |
| `BO2_CLEAN_PACK` (`clean_pack`) | 是 | **未改动过的干净 BO2（r4047 布局）参照目录**；打包脚本会从中抽取会被覆盖的原版文件（如 `class.lua`、`bots.gsc`、`privategamelobby_project.lua`）放入备份目录，供卸载批处理精确还原 |
| `BO2_SEVENZ` (`sevenz`) | 是 | 7-Zip 安装目录，需同时包含 `7z.exe` 与 `7z.sfx`（默认自动查找 `%ProgramFiles%\7-Zip`） |

运行 `python -I tools/paths.py` 可确认 `GAME`、`CLEAN_PACK`、`SEVENZ` 均为 `ok`。

## 打包脚本

| 脚本 | 作用 | 模板目录 | 本地输出目录（不入库） |
|---|---|---|---|
| `make_mw3lite_installer.py` | 打包 `mp_mw3_weapons_lite`（49 把 MW3 武器合集 + `give_weapon` + `tvjavelin`）主安装包，以及可选的「附加 17 人机」安装包 | `mw3lite_templates/` | `tools/Release/MW3Lite_<YYYYMMDD>/` |
| `make_weaponforge_installer.py` | 打包当前 `mp_weaponforge` 总合并包 + 全套全局脚本 + 17 人机为单个自解压安装包 | `wf_templates/` | `tools/Release/WeaponForge_<YYYYMMDD>/` |

## 运行命令

```powershell
cd tools/Release

# 1. 打包 MW3 武器合集（r4047 一键安装包）
python -I -X utf8 make_mw3lite_installer.py

# 2. 打包 WeaponForge 合并包（r4047 一键安装包）
python -I -X utf8 make_weaponforge_installer.py
```

## 打包机制说明

- **绝不打包玩家存档**：脚本只显式收集 `mod.ff`、`mod.iwd`、`mod.json`、`.sabl` 等资产文件，从不打包 `mpStats`、`mpClassSets` 或 `games_mp.log`。
- **自动生成校验清单**：收集完成后计算每个文件的 MD5 写入 `_mw3lite_backup/manifest.md5` 或 `_weaponforge_backup/manifest.md5`，供模板中的 `check.bat` 核验覆盖是否完整。
- **自解压封装**：调用 `7z.exe` 压缩后，将 `7z.sfx` 与 `.7z` 二进制拼接为单文件 `.exe`。
- 玩家端使用说明模板见 [`mw3lite_templates/readme.txt`](mw3lite_templates/readme.txt) 与 [`wf_templates/readme.txt`](wf_templates/readme.txt)。
