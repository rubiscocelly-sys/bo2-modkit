# RequiemExport — 安卓 T6Requiem 脚本/Mod 导出与资源池补丁工具

将 PC 端的 GSC 脚本（自动用 `gsc-tool` 编译）、自定义 Mod（`mod.ff`/`mod.iwd`/`mod.json`）及可选 Lua 覆盖增量导出为安卓端 [T6Requiem](https://github.com/SoldadoGhost/T6Requiem-APK) 可直接使用的目录结构；同时提供针对 T6Requiem `t6mp_guest.elf` 的 ARM64 资源池扩容离线补丁脚本 `patch_guest.py`。

## 前置依赖

- Python 3.10+（标准库即可）
- **`gsc-tool` 1.6.2**（[xensik/gsc-tool](https://github.com/xensik/gsc-tool)，GPL-3.0）：T6Requiem 仅加载**编译后**的 `.gsc`，通过 [`tools/paths.py`](../paths.py) 的 `BO2_GSC_TOOL` 或 `tools/config.local.json` 中的 `"gsc_tool"` 配置路径。
- 自备正版 PC 端 BO2 游戏目录（`BO2_GAME`）。

## 导出脚本用法（`requiem_export.py`）

```powershell
cd tools/RequiemExport

# 列出可导出的脚本和 Mod
python -I requiem_export.py --list

# 导出脚本 + 单个 Mod 到指定目录（导出目录不可放在游戏目录内）
python -I requiem_export.py --mods mp_cardtest --out <EXPORT_DIR>

# 导出多个 Mod / 全部 Mod
python -I requiem_export.py --mods mp_weaponforge mp_mw3_weapons_lite --out <EXPORT_DIR>
python -I requiem_export.py --all-mods --out <EXPORT_DIR>

# 常用可选参数
python -I requiem_export.py --mods mp_cardtest --lobby-lua --out <EXPORT_DIR>        # 附带 17 人机大厅 Lua
python -I requiem_export.py --mods mp_cardtest --skip-scripts bots_dummy.gsc         # 跳过指定脚本
python -I requiem_export.py --mods mp_cardtest --no-scripts                          # 仅导出 Mod
python -I requiem_export.py --mods mp_cardtest --with-game --out <EXPORT_DIR>        # 连游戏本体文件一起复制（约 22 GB）
python -I requiem_export.py --mods mp_cardtest --dry-run                             # 预演，不写入文件
```

- **增量同步**：重复运行时仅重写变动文件，并清理上次导出清单（`requiem_manifest.txt`）中不再选中的文件，不会触碰其他文件。
- **手机端放置与排查**：详见 [`README.txt`](README.txt)（需确保根目录存在 `localization.txt` / `localization_mp.txt` / `localization_zm.txt`，日志在根目录 `t6requiem_log.txt`）。

## 引擎资源池离线补丁（`patch_guest.py`）

> **离线专用免责声明**：`patch_guest.py` 为针对 T6Requiem ARM64 引擎二进制（`t6mp_guest.elf`）的离线补丁脚本，**仅供个人离线 / 私人比赛使用**。脚本内置 SHA-256 校验，仅匹配 T6Requiem APK `v2.3.0-beta` 的原版 guest ELF，版本不符会自动拒绝写入，使用风险自负。

当在 T6Requiem 加载包含大量贴图/材质的合并 Mod（如 `mp_weaponforge`）遇到 `Exceeded limit of 5376 'image' assets`（或 `material` 4992 上限）时，可将 `image` 池翻倍至 10752、`material` 池翻倍至 9984：

```powershell
python -I tools/RequiemExport/patch_guest.py <T6Requiem.apk 或 t6mp_guest.elf> <output_patched.elf>
```

无需重签 APK：将生成的 `.elf` 拷入手机游戏目录，在 T6Requiem 启动器「设置 → 环境变量」中添加：
```
T6_GUEST_ELF_MP=/storage/emulated/0/<你的游戏目录>/<output_patched.elf>
```

## 状态与完整技术笔记

- `requiem_export.py` 基于 APK `v2.3.0-beta` 静态分析编写，尚未在手机端全量测试；`patch_guest.py` 的 image 池扩容补丁已实测通过并可加载 `mp_weaponforge` 进图。
- 完整的目录加载规则、换 mod 需重启 App 的限制与 ARM64 补丁细节见 [`README.txt`](README.txt)。
