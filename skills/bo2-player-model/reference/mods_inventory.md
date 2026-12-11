# 本地人物 mod 清单维护指南

本仓库不收录任何个人私有的 mod 列表或第三方角色资源包。本地使用 CharForge 制作多个角色或阵营合包时，建议维护一份自己的清单，并与实际安装状态保持一致。

## 数据来源（以实际文件为准）

1. **安装登记表**：`tools/CharForge/installed.json`（本地生成，不提交版本库），记录每个已安装 mod 包含哪些人物及对应槽位；若某个 mod 目录下的 `mod.ff` 已删除，对应条目会在下次 `install` / `uninstall` 时自动清理。
2. **游戏 mod 目录**：`<BO2_GAME>/storage/t6/mods/mp_*/`（Plutonium r5369 如通过目录联接共享同一目录则自动同步）。同一时间游戏只能加载一个 mod；合并进 WeaponForge（`mp_weaponforge`）的人物在修改单人配置后，需在 WeaponForge 中重新安装才会更新。
3. **预览图核对**：每个角色构建目录 `tools/CharForge/work/<name>/preview_blender.png` 可直接用于目视核对贴图、排除部件和皮肤版本。

## 推荐记录字段

建议用 Markdown 表格按 mod 维度记录，便于排查槽位冲突与测试进度：

| 字段 | 说明 |
|---|---|
| `mod` | mod 文件夹名（必须 `mp_` + 纯 ASCII，如 `mp_pack_seals`） |
| 内容摘要 | 包含哪些角色配置名（`characters/*.json`）与主要特性（无物理 / 带物理 / `face_anims` / `lv2` 特效） |
| 替换槽位 | 阵营（`seals`/`fbi`/`isa`/`pmc`/`pla`/`cd`）及兵种（全兵种或 `assault`/`smg`/`sniper`/`shotgun`/`lmg`） |
| 状态与日期 | `已定稿（实测通过）` / `部分正常` / `未实测` / `已归档` |
| 备注 / 遗留项 | 已知的趴姿挂件取舍、高跟 `foot_lift` 数值或待复查点 |

## 常用维护命令

- 检查当前所有本地配置路径：`python tools/paths.py`
- 批量补齐缺失的 Blender 预览图：`python -I tools/CharForge/blender_preview.py --jobs 3 <name1> <name2> ...`
- 安装或更新合并包后校验全局脚本：`python tools/gsc_check.py`
- 清理旧测试 mod 时：不要直接删整个 `mods/mp_xxx/` 文件夹（里面包含本地玩家进度 `mpStats`/`mpClassSets`），只需移除或归档 `mod.ff` / `mod.iwd` / `mod.json`。
