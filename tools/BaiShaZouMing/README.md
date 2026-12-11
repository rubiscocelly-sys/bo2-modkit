# BaiShaZouMing — 独立自定义突击步枪（含双弹匣换弹）参考工程

本目录是 [`skills/bo2-weapon-model-swap/SKILL.md`](../../skills/bo2-weapon-model-swap/SKILL.md) 的进阶参考实现：在不替换原版 M27 的前提下，构建一把全新独立突击步枪 `BaiShaZouMing_mp`（复用 `BaishaM27` 的内置红点枪模、`AnimForge` 重定向的 M16 动画包、M27 武器数值，以及仿照原版 SWAT-556 机制的双弹匣战术换弹）。

> **版权与状态说明**：本仓库不包含第三方模型、贴图或原版 BO2/MWII 资产。本工程已完成离线构建与 `Unlinker` 回读校验，**尚未进游戏实测**。

## 前置依赖与输入

- Python 3.10+、OpenAssetTools（建议 0.34.1+，通过 [`tools/paths.py`](../paths.py) 配置 `BO2_GAME` / `BO2_OAT`）
- 需先完成以下本地生成步骤：
  1. [`tools/BaishaM27/`](../BaishaM27/README.md)：已生成 `work/geom_*.json` 与 `stock/` 原版 M27 转储；
  2. [`tools/AnimForge/`](../AnimForge/README.md)：已生成 `work/packs/m16_hk416` 第一人称动画包。
- 可选：Blender 4.x / 5.x（用于运行 `demo_export.py` + `blender_demo.py` 交互预览动画与第二弹匣轨迹）。

## 构建与预览命令

```powershell
cd tools/BaiShaZouMing

# 1. （可选）生成双弹匣战术换弹动画并做逐字节自检
python -I make_dual.py --check

# 2. 构建 Mod（加 --install 安装到游戏；安装前须关闭游戏）
python -I build.py [--install]

# 3. （可选）导出 Blender 预览数据
python -I demo_export.py
```

在 Blender 脚本控制台加载预览面板（将 `<REPO>` 替换为本仓库路径）：
```python
exec(open(r"<REPO>/tools/BaiShaZouMing/blender_demo.py", encoding="utf-8").read()); bszm_build()
```
然后在 N 面板的 `BaiShaZouMing` 标签页中切换动画、倍速、机位及「Highlight 2nd magazine」。

## 关键机制与限制

- **资产命名**：武器 `BaiShaZouMing_mp` / `sf_BaiShaZouMing_mp` / `dualoptic_BaiShaZouMing_mp`，`statstable` 键位 `130`（原版空行，避免与 MW3 P90 冲突）。
- **双弹匣机制**：第一人称模型新增骨骼 `tag_clip_full`（静息位置 `(-20.911, 0, -0.383)` 藏于镜头后）并挂载一份弹匣副本；扩容弹匣 `au_*_extclip` 退回单弹匣动画并 `hideTags tag_clip_full`。
- **详细参数**：见 [`README.txt`](README.txt) 与 [`skills/bo2-weapon-model-swap/cases/baisha_m27.md`](../../skills/bo2-weapon-model-swap/cases/baisha_m27.md)。
