# MainMenuBG — 多人模式主菜单背景替换工具（`mp_mainmenubg`）

将任意自定义图片自动裁切为 16:9、预压缩为 1:1 方形贴图，并打包为 BO2 多人模式主菜单背景覆盖 Mod（`mp_mainmenubg`，同名覆盖 `menu_mp_soldiers`）。
底层引用链、安全区坐标与两种实现路线的完整调研见 [`RESEARCH.md`](RESEARCH.md)。

## 前置依赖

- Python 3.10+、`Pillow`
- OpenAssetTools（`Unlinker.exe`、`Linker.exe`、`ImageConverter.exe`），通过 [`tools/paths.py`](../paths.py) 配置 `BO2_GAME` / `BO2_OAT`

## 本地输入准备

1. **导出原版材质模板（`orig/`，不随仓库提供）**：使用 OAT `Unlinker` 从 `<BO2_GAME>\zone\all\ui_mp.ff` 导出 `menu_mp_soldiers` 材质 JSON（放至 `orig/materials/menu_mp_soldiers.json`）：
   ```powershell
   <OAT>\Unlinker.exe --include-assets image,material -o tools/MainMenuBG/orig/?zone? "<BO2_GAME>\zone\all\ui_mp.ff"
   ```
   （将导出的 `ui_mp/materials/menu_mp_soldiers.json` 复制到 `tools/MainMenuBG/orig/materials/`。）
2. **自定义背景图**：准备任意 16:9（或更宽/更高，脚本会按 `--valign` 居中裁切为 16:9）的 PNG/WEBP/JPG 图片。

## 构建、安装与合并

```powershell
cd tools/MainMenuBG

# 默认输出 2048x2048 无压缩 RGBA（避免 DXT 渐变色带，mod.iwd 约 16 MB）
python -I build.py <path-to-art.png> [--size 2048] [--format rgba|dxt1] [--valign 0.5] [--install]
```

- `--install` 将 `mod.ff` + `mod.iwd` + `mod.json` 安装到 `<BO2_GAME>\storage\t6\mods\mp_mainmenubg`（安装前必须完全关闭游戏）。
- **合并进 `mp_weaponforge`**：由于 Plutonium 一次只能加载一个 mod，独立测试通过后在 `tools/WeaponForge/profile.json` 的 `"merge_mods"` 列表中添加 `"mp_mainmenubg"`（可参考 [`tools/PrestigeClear/merge_into_wf.py`](../PrestigeClear/merge_into_wf.py)），再重新打包安装 `mp_weaponforge` 即可。

## 限制与副作用

- 路线 A（不改 Lua，默认方案）会连带替换 Combat Record 生涯页面无截图时的默认底图（`crcareer.lua` 复用 `menu_mp_soldiers`），且保留底部 `ui_smoke` 烟雾与左上角标题 Logo。
- 若需隐藏 Logo/烟雾或适配 21:9 超宽屏，见 [`RESEARCH.md`](RESEARCH.md) 第 5 节的路线 B。
- **状态**：已定稿，独立 Mod 与合并进 `mp_weaponforge` 均已进游戏实测通过。
