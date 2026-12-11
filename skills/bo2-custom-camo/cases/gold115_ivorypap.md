# 案例：`mp_gold115`（Weaponized 115 的 B 层改黄金）与 `mp_ivoryPap`（Pack-a-Punch 的 A 层改象牙白 + 金浮雕）

最早跑通的两个迷彩 mod，**都是「替换已有材质的贴图」**（同名覆盖，不碰 camo 资产和表）。
机制总述见 `skills/bo2-weapon-camo/SKILL.md`；通用 DDS 编码器与共享模板说明见 `tools/Camo/shared/`。

## `mp_gold115`（实机验收通过，已定稿）

- 目标：Weaponized 115（= `camo_toxic`）的 **B 层**（深色铆钉金属）换成干净黄金：去铆钉/孔洞、法线压平、
  `spc` 铺满金色 (169,140,84) + glow 0.12。A 层绿色毒性不动。
- 定位：显示名 → 资产**必须查表**，贴图名里没有线索：`attachmenttable.csv` 第 94 行 `MPUI_W115` → `camo_toxic`、
  `mtxitems.csv`（`mtx_weapon23` = Weaponized 115 Pack）、`weaponoptions.csv`（`camo_toxic,1,14`）。
- A/B 是哪块按面积实算（解析目标枪导出模型按材质槽累加三角形面积）：hk416 上 A = `camo3`（43.3%，`mtl_weapon_camo_toxic`）；
  B = 本体 24.5% + camo2 21.4% + camo4 5.8% + grip_camo2 4.7% = 56.5%。`_N` 后缀跨枪重排。
  反常规：别的材质型迷彩 A 组都含本体，唯独 115 把本体放 B 组。
- 金属色在 `spc` 的 RGB 不在底色：`~-gcamo_gold_col` 均值 (21,20,13)，
  `~~-gcamo_gold_spc-rgb&~-rcamo~051392e5` 均值 (158,136,83)、alpha 247。
- B 层材质与黄金 B 层同 techset（`mc_sw4_3d_weapon_camo_7q56e02q`，5 槽、常量全同）→ 只重画 col/spc/nml 三张图，材质 JSON 不动。
- **共享副作用**：`mtl_weapon_camo_zmb_dlc4_alt*` 同时被僵尸迷彩（序号 13）的 B 层引用，换 B 层那条迷彩也跟着变。
- 产物参考尺寸：`mod.ff` 73,920 B / `mod.iwd` 268,142 B。安装到 `%LOCALAPPDATA%\Plutonium\storage\t6\mods\mp_gold115\`；卸载只删 `mod.ff` / `mod.iwd` / `mod.json`。

## `mp_ivoryPap`（A 层过验收；B 层纯黑保持现状）

- 目标：Pack-a-Punch（MP 里复用 **etching** 那套美术，见 `skills/bo2-weapon-camo/SKILL.md` §2.7）的 A 层改象牙白底 + 金浮雕：
  去掉银灰卷草浮雕（法线按遮罩压平，非金区 = (128,128)）、金色 +20% (230,163,48)、玉面 spc RGB 188/182/170、
  金区占 14.7%（原版 14.47%）。贴图按量化任务书委托生成，编码成 DDS 后回读复核数值再打包（验收口径见 `SKILL.md` S0 / S3）。
- **B 层为缺材质纯黑，保持现状**：MP 的 49 个 `camo_<枪>` 引用 110 个迷彩材质，其中 12 个在 MP zone 里不存在
  （`mtl_weapon_camo_3layer{,_1.._3}`、`mtl_weapon_camo_zmb_dlc2{,_1.._3,_alt,_alt_1.._3}`，僵尸侧）→ T6 缺材质渲染成纯黑。
- etching 条目在 type95 上只覆盖 `camo2` 一个槽（69.06%），`camo1` / 本体保持原厂材质 → 改造不是全覆盖。
- 第一版教训：把「去掉灰色浮雕」理解成「把浮雕染成金」，金色覆盖率 14.5% → 32.1%，一眼穿帮。
- 产物参考尺寸：`mod.ff` 73,856 B / `mod.iwd` 264,323 B（法线压平后 iwd 从约 647 KB 降至 264 KB，可作改动生效的尺寸旁证）。

## 两者共用的构建三坑（详细在 `skills/bo2-weapon-camo/SKILL.md` §4 坑表）

1. 文件名必须逐字符等于资产名（`~-g`、`~~-g`、`-rgb~hash` 都是名字的一部分）。
2. zone 名必须 `>name,mod`，否则产物叫 `<zone>.ff`，游戏只认 `mod.ff`。
3. Linker 会把材质引用到的**所有** image 塞进 `mod.iwd`，连 `--load` 的共用图（`camo_code_nml`、`~-gcamo_code_spc`）也要，
   否则 `Failed to open file for iwd` 且 `mod.ff` 不写盘 → 这两张的 `.iwi` 也放 `raw/images/`。
- Pillow 不能写 DXT → 用 `tools/Camo/shared/dxt.py`（DXT1/DXT5/BC5 + 带 mip 的 DDS）；平坦法线用常数 BC5 块；尺寸/格式/mip 照抄原版。
- 两个 mod 互斥（一次只加载一个），MODS 菜单切换。

## 本地解包依赖说明

`tools/Camo/shared/dxt.py` 已随仓库提供；原版 camo JSON、黄金材质模板、共用贴图、原版 `mp/*.csv` 表格与英文显示名字符串需由用户在本地使用 `Unlinker` 从 `<BO2_GAME>/zone/all/` 解包，路径在 `tools/paths.py` 或 `tools/config.local.json` 中配置（详见 `tools/Camo/shared/README.txt`）。
