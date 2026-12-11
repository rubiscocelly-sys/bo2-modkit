# PrestigeClear — 最高转生（Prestige 11）图标透明化工具（`mp_prestigeclear`）

将 BO2 多人模式最高转生（Prestige Master / Prestige 11）等级图标替换为全透明贴图（使资料页和名片弹窗不再显示该图标）。

## 原理

覆盖 `code_post_gfx_mp.ff` 中的两对同名资产：
- `rank_prestige_11_128`（128×128 DXT5，材质 `rank_prestige11_128`）
- `rank_prestige_11`（32×32 DXT3 + mipmap，材质 `rank_prestige11`）

两者材质均启用 `srcalpha/invsrcalpha` 混合，将 DXT 块全置零（alpha = 0）即可完全透明。

## 前置依赖与输入

- Python 3.10+（标准库即可）
- OpenAssetTools（`Unlinker.exe`、`ImageConverter.exe`、`Linker.exe`），通过 [`tools/paths.py`](../paths.py) 配置 `BO2_GAME` / `BO2_OAT`
- **输入自动生成**：首次运行 `build.py` 时会自动调用 `Unlinker.exe` 从 `<BO2_GAME>\zone\all\code_post_gfx_mp.ff` 导出所需原版 DDS 与材质 JSON 到 `work/dump/code_post_gfx_mp/`，无需手动准备素材。

## 命令

```powershell
cd tools/PrestigeClear

# 构建并安装到 <BO2_GAME>\storage\t6\mods\mp_prestigeclear（加 --no-install 只构建不安装）
python -I build.py [--no-install]

# （可选）自动将 mp_prestigeclear 加入 WeaponForge 并重新构建安装 mp_weaponforge
# 注意：该脚本会直接修改 tools/WeaponForge/profile.json 的 merge_mods，请先关闭游戏
python -I merge_into_wf.py
```

## 状态与限制

- **状态**：已定稿，独立 Mod 与合并进 `mp_weaponforge` 均已进游戏实测通过（2026-11-28）。
- 安装前必须完全关闭游戏进程；不要整目录删除已有 mod 文件夹以防丢失存档。
