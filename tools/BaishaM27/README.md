# BaishaM27 — 外部枪模替换 BO2 M27（`hk416_mp`）参考工程

本目录是 [`skills/bo2-weapon-model-swap/SKILL.md`](../../skills/bo2-weapon-model-swap/SKILL.md) 工作流的一个完整参考实现：将一套外部步枪 3D 模型与贴图制作成 BO2 原版 M27（`hk416_mp`）的外观替换 Mod（`mp_bszm_m27` 与内置红点版 `mp_bszm_m27_rds`）。

> **版权与素材说明**：本仓库**不包含**任何第三方游戏模型、`.blend` 场景、贴图或原版 BO2 解包文件（`stock/`、`work/`、`icons/source.png` 均需用户自行准备）。

## 前置依赖

- Python 3.10+、`Pillow`（通过 [`tools/paths.py`](../paths.py) 读取 `BO2_GAME`、`BO2_OAT` 等路径）
- Blender 4.x / 5.x（用于从 `.blend` 导出网格与骨骼绑定 JSON）
- OpenAssetTools（`Unlinker.exe`、`Linker.exe`、`ImageConverter.exe`），见 [`SETUP.md`](../../SETUP.md)

## 本地输入准备（不随仓库提供）

1. **原版 M27 资产转储（`stock/`）**：使用 OAT `Unlinker.exe` 从 `<BO2_GAME>\zone\all\common_mp.ff` 与 `patch_mp.ff` 导出原版 M27 的 `xmodel`（`t6_wpn_ar_hk416_view`/`_world`、`t6_attach_mag_hk416_*`、`t6_attach_fastmag_hk416_*`）、材质 JSON 及 `au_hk416_*`（或先运行 WeaponForge 生成 `tools/WeaponForge/vanilla/`）。
2. **自备枪模与贴图**：准备对齐到 BO2 第一人称 `j_gun` 空间（单位：COD 英寸）的 `.blend` 场景及对应颜色/法线/高光贴图（可在 `build.py` 中指向自己的贴图目录或通过 `BO2_MATERIAL` 配置）。
3. **UI 图标（可选）**：放置源图并用 `tools/make_icons.py` 镜像裁切生成 `menu_mp_weapons_hk416` 及 `_big`。

## 构建与安装命令

```powershell
# 1. 在 Blender 中导出几何数据 -> work/geom_view.json, geom_world.json, geom_mag.json
blender -b <your_weapon.blend> --python tools/BaishaM27/export_geom.py

# 2. （可选）重做开镜/收镜动画（若自定义机瞄线与原版不同）
python -I tools/BaishaM27/tools/make_ads.py

# 3. 构建标准版（或加 --variant rds 构建内置红点版），加 --install 安装到游戏（须先关闭游戏）
cd tools/BaishaM27
python -I build.py [--variant rds] [--install]
```

## 输出与限制

- **输出**：`build/std` 或 `build/rds` 下生成 `mod.ff` + `mod.iwd` + `mod.json`；`--install` 复制到 `<BO2_GAME>\storage\t6\mods\mp_bszm_m27`（或 `_rds`）。
- **内置回读自检**：`build.py` 会校验非自建资产全部写成外部引用（双逗号）、所有贴图均打入 `mod.iwd`，并用 `Unlinker` 回读 8 个 `xmodel` 与 8 个 `attachmentunique`。
- **单 Mod 限制**：Plutonium 每次只能加载一个 mod；如需与其他改动同用，在 WeaponForge 的 `merge_mods` 中合并。
- **状态**：标准版与红点版均已实测定稿。更多对位数值与技术细节见 [`README.txt`](README.txt) 与 [`skills/bo2-weapon-model-swap/cases/baisha_m27.md`](../../skills/bo2-weapon-model-swap/cases/baisha_m27.md)。
