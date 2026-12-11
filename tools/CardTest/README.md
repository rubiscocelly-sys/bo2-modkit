# CardTest — 自定义名片（Calling Card）与徽章（Emblem）构建工具（`mp_cardtest`）

用于构建自定义 BO2 多人名片（覆盖默认 Hexed 名片 `emblem_bg_default` 或批量覆盖武器类名片）与多层单色遮罩徽章（`em_*`）。
WeaponForge 合并机制见 [`tools/WeaponForge/DEV_NOTES.md`](../WeaponForge/DEV_NOTES.md)。

## 前置依赖与本地输入（示例图片不随仓库提供）

- Python 3.10+、`Pillow`、`numpy`
- OpenAssetTools（`Unlinker.exe`、`Linker.exe`、`ImageConverter.exe`），通过 [`tools/paths.py`](../paths.py) 配置 `BO2_GAME` / `BO2_OAT`
- **自备本地输入**（仓库只提供模板 JSON `emblem_bg_default.json` 与 `emblem_colors.json`，不含图片与原版 DDS）：
  1. **名片源图**（`card_512.png` 或通过 `cardtest_res.py --src` 指定）：推荐 4:1 横图（如 512×128 / 1024×256 / 1920×480）；如需与游戏内右侧徽章布局对称，可提前水平镜像。
  2. **徽章源图**（`emblem_source.webp`）与原版图标 DDS 头（`stock_icon_header.dds`，用 OAT `Unlinker` 从 `<BO2_GAME>\zone\all\patch_mp.ff` 导出任意一张 `em_*` 128×128 无压缩 RGBA 图标取得）。
  3. **批量武器名片**（仅 `build_weapon_cards.py` 需要）：从 `patch_mp.ff` 导出 `mp/emblemsorbackings.csv` 并在本地准备 3:1 图片目录（脚本默认读取 `<BO2_GAME>\素材\Snowbreak_2D\Card_Temp`，请按需修改脚本中的 `CARD_TEMP` 路径）。

## 核心机制

- **名片（Calling Card）**：来自 `patch_mp.ff` 的 `mp/emblemsorbackings.csv`（575 个 `background` 行）→ 材质 `em_bg_*` / `emblem_bg_*`。默认名片 Hexed 对应 `emblem_bg_default`（在 `code_post_gfx_mp.ff`，DXT1）；同名 `image` + `material` 写入 `mod.ff` + `mod.iwd` 即可覆盖。
- **徽章（Emblem）**：来自 csv 的 `icon` 行（261 个），无材质，引擎按名直接渲染 `em_*`（128×128 无压缩 RGBA，形状遮罩在 `R=G=B`，alpha 全 0，颜色由图层颜色决定）。单图层只能单色，多色图案需拆成多个遮罩图层（例如覆盖 `em_square_full`、`em_circle_full`、`em_heart_full` 后在编辑器中用「复制图层」对齐再换图标与颜色）。优先建议替换 GEAR 分类（`em_weapon_*`）图标。

## 命令

```powershell
cd tools/CardTest

# 1. 名片 + 徽章一起构建 -> work/zone_out/cardtest
python -I build.py

# 2. 仅重建名片（支持任意 4:1 分辨率、源图、垂直对齐与 mip 开关）
python -I cardtest_res.py --size 1024x256 --mip disabled --src <your_card.png>

# 3. 批量替换 117 张 WEAPONS 分类名片（1920x480，需先准备好 CSV 与源图目录）
python -I build_weapon_cards.py [--no-install] [--limit 6]
```

## 安装与状态

- 安装位置：`<BO2_GAME>\storage\t6\mods\mp_cardtest\`（仅覆盖 `mod.ff` / `mod.iwd` / `mod.json`，切勿删除同目录的 `mpStats` 等玩家数据）；也可在 WeaponForge「模组管理」中分别勾选名片/徽章子开关合并进 `mp_weaponforge`。
- **状态**：`mp_cardtest`（Hexed 名片替换 + 三层徽章）已进游戏实测通过；`build_weapon_cards.py` 与 1920×480 批量名片为后期新增，**游戏内状态未完整记录**。详见 [`README.txt`](README.txt)。
