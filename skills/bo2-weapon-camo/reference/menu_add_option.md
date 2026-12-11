# 迷彩选单「新增」选项：数据链、两条硬上限与 Lua UI 接口

目标：在迷彩选择页**新增**一个可选迷彩（而非替换已有选项）。
**结论：只能再加 1 个；多于 1 个做不到**（存在两条独立硬上限，见 §2）。要增加多个只能复用/替换原版条目（常规做法是替换 DLC 页某个图案型选项，见 `skills/bo2-custom-camo/SKILL.md` S2）。

验证原型 `mp_camokcs_u0`（在 CAC 普通迷彩页末尾多出 1 格 `KCS CAMO`，青绿蜂窝，无锁可选）已实机验收通过。

## 1. 数据链（全部实测）

1. **有哪些选项** = `patch_mp.ff :: mp/statsmilestones1.csv` 的类别迷彩挑战行：每个武器类别 15 行
   （9 条 `headshots` 档 + `longshot` / `noAtt` / `noPerk` / `multikill_2` / `killstreak_5` + `camo_gold`），
   加 `group` 的 8 条 `camo_diamond` → 每页 15 + 1 = 16 格（再加 None）。**奖励列（第 10 列）就是迷彩名**；
   阈值列（第 3 列）填 `0` = 直接解锁（实测有效）。`global` 下的 `digital_unlock` 行**不进**普通页。
2. **名字 → camo 资产槽位** = `mp/weaponoptions.csv`：`index, group=camo, 名字, 类型(0 图案 / 1 材质), 槽位(1-based)`，原版 45 行。
3. **标签 / 缩略图 / 排序 / mtx** = `mp/attachmenttable.csv`（0-based 列：3 名字键、4 选项名、6 缩略图 **material**、
   15 排序键、16 mtx 商品号 —— **留空才进普通页**）。
   注意两张表里同一个迷彩的**名字可以不同**（见 `SKILL.md` §2.2）。
4. **槽位本体** = `common_patch_mp.ff :: camo,<枪>`：`camoSets[1..40]`（图案型，pattern + solid 两张图，**全枪共享**）、
   `camoMaterials[1..15]`（材质型，逐枪 `baseMaterial` 映射）。**1-based**
   （`camo_toxic` `slot=14` → `camoMaterials[14]` 首材质正是 `mtl_weapon_camo_toxic`）。
5. **贴图规格**：pattern 256² DXT5 9 mip = 87,536 B；solid 32² DXT5 6 mip = 1,520 B；菜单缩略图 32² DXT1 1 mip = 640 B
   （在 `patch_ui_mp.ff`，image + material 一对，单 `colorMap`、techset `trivial_9z33feqw`）。
   图案是灰阶遮罩、solid 是染色，最终色 ≈ `solid × pattern`。
6. **武器用哪个 camo 资产要看武器资产的 `camo` 字段**：MTAR = `tar21_mp` → **`camo_x95l`**（与 Type 95 共用），
   另有 `scar_mp → camo_scarh`。按武器名猜必错。48 个 camo 资产在 `common_patch_mp`，`common_mp` 另有 47 个。

## 2. 两条硬上限（实测，互相独立）

- **普通迷彩页网格 = 18 格**（6 列 × 3 行，`CoD.CACCamo.CamoGridColumns=6`），不滚动、不翻页、超出不画。
  原版占 17 格（None + 16）→ **只剩 1 格**。加 2 个 / 4 个时只有第一个显示，不崩不越界。
- **引擎迷彩选项表 = 47 项**（序号 0–46）：`CoD.CamoGridButton.new(32, 46)` 成功、`new(32, 47)` 起报
  `attempt to index a nil value`。原版 46 项（0–45）占满 → **只剩 1 项**。
  已排除 CSV 解析问题（240 行 × 24 列、无空行、末尾有换行）。
- **DLC / DLC2 两页是引擎内置清单**（实测 22 格 / 9 格），给选项挂 `mtx_weapon0` 也不会出现 → 不能新增。
- 因此「任意多个全新迷彩」做不到；要做多个只能**复用/替换原版条目**（改挑战行奖励名 + `weaponoptions` 行 +
  `attachmenttable` 行，序号仍 `<= 46`，原版那条消失，格子数不变）。

## 3. 构建与坑

- Linker 必须 `--load patch_mp.ff` + `common_mp.ff` + `common_patch_mp.ff`；`camo_<枪>` 里引用的所有
  `baseMaterial` / `camoMaterial` / `pattern` / `solid` 图必须写成 `material,,名` / `image,,名` **外部引用**（实测 385 条），
  否则 Linker 会连带把武器基材质当自建资产、要求每张 iwi 都在磁盘上 → `Failed to open file for iwd` 且 `mod.ff` 不写盘。
- `t6_camo_dayofdead_*`、`mtl_weapon_camo_zmb_dlc2*`、`mtl_weapon_camo_3layer*` 属僵尸 / DLC 侧，MP 里没有，
  必须显式登记外部引用才能链接。
- zone 名必须 `mod`；贴图必须走 `mod.iwd`，否则全黑；DDS → IWI 用 `ImageConverter.exe --t6`；
  Pillow 不能写 DXT（使用 `tools/Camo/shared/dxt.py` 编码器）。
- **玩家数据按 mod 目录分开**（`mpStats` / `mpClassSets`），换新 mod 等于新存档，原版迷彩会显示回锁定。

## 4. Lua UI 接口（探针实测，供定制菜单参考）

- **日志通道**：T6 的 `print` 不落 `console.log`，调试探针只能用 `error("...")`（脚本错误会进日志，但会打断当前流程）。
- 菜单注册名是 **`LUI.createMenu.CACCamo`**（不是 `CAC_CamoMenu`）；
  `setmetatable(LUI.createMenu, {__newindex=...})` 可拦截「模块加载即注册」那一刻（此时模块已完整加载）。
- `CoD.CACCamo` 共 36 个成员：`AddCamos` / `SetupCamoTab` / `SetupCamoTabContainer` / `CamoEquip` /
  `UpdateCamoPreview` / `IsCamoHidden` / `CamoGridItemHeight=90` / `GridItemSpacing=8` / `GridTop=60` /
  `CamoGridItemWidth≈137.33` / `Tabs{CamoTab,TagAndEmblemTab,DlcTab,Dlc2Tab}` …
- 按钮：**`CoD.CamoGridButton.new(32, 选项序号)`**（仅有 `new` / `SetupButtonImages` / `UpdateClass` /
  `HandleDoubleXpGroups` 4 个成员）；网格 `menu.camoTabContainer.contentGrid` 有
  `addButton / buttons / numItemsWide / itemWidth / itemHeight / spacing`；`menu` / `grid` 都是 userdata
  （`pairs` 遍历不到，只能按方法名探），容器有 `getNumChildren / getHeight / setTopBottom / setPriority / close`。
- **手工 `addButton` 有效**：连加 6 个按钮后网格自动排出第 4 行并渲染（会压到右下角枪械预览上）。
- 面板右下那把枪是**固定渲染图，不随迷彩变化** —— 验收必须进局看枪身。

## 5. 原型探针参考

实测验证过的最小成功组合为 `mp_camokcs_u0`（表行 + `statsmilestones1` 阈值 `0` + 外部引用完整登记，`mod.ff` 75,456 B / `mod.iwd` 21,850 B）；卸载测试 mod 时只删 `mod.ff` / `mod.iwd` / `mod.json`，保留目录内存档文件。
