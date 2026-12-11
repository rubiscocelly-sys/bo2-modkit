# QxsqDM — 外部加特林替换 BO2 死亡机器（Death Machine）参考工程

本目录是 [`skills/bo2-weapon-model-swap/SKILL.md`](../../skills/bo2-weapon-model-swap/SKILL.md) 的连杀武器换皮参考实现：将一套外部加特林 3D 模型、贴图与自渲染图标制作成 BO2 死亡机器（`minigun_mp`）的外观替换 Mod（`mp_qxsq_dm`）。

> **版权与素材说明**：本仓库**不包含**任何第三方模型、`.blend` 场景、贴图或原版 BO2 资产，需用户自行准备本地素材。

## 前置依赖与输入

- Python 3.10+、`Pillow`、Blender 4.x / 5.x、OpenAssetTools（通过 [`tools/paths.py`](../paths.py) 配置 `BO2_GAME` / `BO2_OAT` / `BO2_MATERIAL`）
- 本地输入：
  1. 对齐到 BO2 死亡机器骨骼（第一人称 `j_gun`/`j_barrel`/`j_handle1`/`j_handle2`，第三人称 `tag_weapon`/`j_barrel`）的 `.blend` 场景；
  2. 对应贴图及原版死亡机器材质模板（可用 OAT `Unlinker` 从 `common_mp.ff` 导出）；
  3. 可选：Blender 渲染的 1024×1024 连杀图标原图 `icons/render_1024.png`。

## 构建与安装命令

```powershell
# 1. 在 Blender 中导出几何 JSON -> work/geom_view.json, work/geom_world.json
blender -b <your_gatling.blend> --python tools/QxsqDM/export_geom.py

# 2. （可选）裁切 4 张连杀奖励 2D 图标
python -I tools/QxsqDM/icons/make_icons.py

# 3. 构建并安装（须先关闭游戏）
cd tools/QxsqDM
python -I build.py [--install]
```

## 输出、合并与关键坑点

- **替换资产**：同名覆盖 `t6_wpn_minigun_view` / `t6_wpn_minigun_world` 及 4 张连杀图标（`ks_menu_minigun_256`、`_menu`、`_64`、`dmachine_drop`）；不改动 `minigun_mp` 武器定义。
- **合并到 WeaponForge**：在 WeaponForge 的 `merge_mods` 中勾选 `mp_qxsq_dm`，即可将 `xmodel`、材质和贴图原样并入 `mp_weaponforge`。
- **Linker 关键坑**：`--base-folder` 必须指到含 `raw/` 与 `zone_source/` 的 `build/`（不可指到 `build/raw`）；原版材质带入的公共 image 必须写双逗号引用 `image,,名`，否则会用空贴图覆盖全局贴图。
- **状态**：已定稿并经用户进游戏实测。详细案例记录见 [`README.txt`](README.txt) 与 [`skills/bo2-weapon-model-swap/cases/qxsq_deathmachine.md`](../../skills/bo2-weapon-model-swap/cases/qxsq_deathmachine.md)。
