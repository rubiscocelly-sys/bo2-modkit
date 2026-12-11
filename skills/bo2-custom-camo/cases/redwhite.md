# 案例：红白迷彩 `mp_redwhite`（v1.3 未实机验收）

替换 DLC 页「CE Digital」（`camo_collectors`）：A 层喷漆纯白 + B 层烤红金属。工具在 `tools/Camo/redwhite/`
（`build.py [--install]`、`README.txt`、`tools/`）。流程同蓝白（`cases/bluewhite.md`）。

## 做法与数值

- CE Digital 是**图案型**（`camo_collectors,0,14` → `camoSets[14]`，图案引用 `t6_camo_elite_pattern`）→ 改 `camo_collectors,1,13`，
  重写 48 个 `camo_<枪>` 的 **`camoMaterials[13]`**（蓝白用 9，这里用另一个空槽 13：原版是悬空的 `3layer` / `zmb_dlc4_alt`）。
- `pick_source` 增加「**不借用自己覆盖的槽**」保护（蓝白脚本没有：若某枪评分选到 9/13 就是自我覆盖）。
- 数值：B `col` (83,11,20)、`spc` (234,31,57)、光泽 232、±7% 横向拉丝（第一版亮绯红 (222,38,62)/242 实测像红宝石/红水晶、有通透感 → 换烤红，降光泽压掉玻璃感）；
  A 沿用蓝白白漆 (238,239,242) / spc (58,58,60) / 光泽 120。
  贴图 128²、DXT1 11,064 / DXT5 22,000 / BC5 22,020，8 mip。
- 缩略图同名覆盖 `menu_camo_bo2_collectors_pattern`（256×128 DXT1）；`attachmenttable` 第 3 列改字面量 `RED WHITE`
  （第 7 列保留原描述宏，与蓝白不同）。

## 手工分区与粒度限制

- 手工（`build.py` 的 `PARTITION`）：`camo_fiveseven` A=camo1 / B=camo2+camo3；`camo_ballista` A=camo1+scope_camo1 /
  B=camo2+camo3+scope_camo2（= 原版金色槽 1 的分法）；`camo_scarh` 用金色原序（`{"gold": True}`：层 0 白 / 层 1 红）。
  其余 42 把照抄本枪另一个双层迷彩。**定稿分区表 `partitions.json`（黑金 v1.1）之后取代了这套挑选**。
- 材质按位置编号（camo1/2/3，全枪 3~6 个），零件级要求只能做到材质级：FN57 弹匣/弹匣释放钮与枪身框架同材质；
  Ballista 两脚架与枪身同材质、瞄准镜架与镜体同材质（`scope_camo1`）；机瞄未进迷彩（原版金色也不含）。
- 之前 Ballista 照抄第 5 槽把整个枪身塞进 A 层 → 实机只剩瞄准镜是红的（已修）。

## 修正过的错误结论（保留作教训）

- **v1.2 曾认为「有些武器只吃 camo 层 0」（FN57 滑块写层 1 显示原厂黑）并把分区压进层 0 再复制到层 1 —— 这是误判。**
  真因：FN57 原版黄金槽第 2 层 **`useColorMap = true`**（画武器自己的颜色贴图），被照抄；48 个资产里只有它。
  黑金实测推翻（见 `cases/blackgold.md` §4）。v1.3 = 所有层 `useColorMap` 强制 `false` + 手工分区写真正的两层
  （A → 层 0，B → 层 1，迷彩材质后缀 = 层内位置）。
- **照抄分区要核对层序**：SCAR-H 抄到第 3 槽后 A/B 反了（该槽层序与金色相反）→ 改用金色原序。`pick_source` 只看覆盖槽数/是否含本体，不看层序。

## 状态与工具

- **v1.3：未单独实机验收**（与黑金用同一套 `useColorMap = false` 修复）。参考产物尺寸：`mod.ff` 131,136 B、`mod.iwd` 3,007 B。
- 进游戏重点检查：亮度/反光强度、Ballista 红白比例、FN57 是否正常。
- **交付规范**：按枪械种类各出一张效果图，工具 `tools/Camo/redwhite/tools/class_row.py`（细节见 `SKILL.md` S9.5）。
  同目录其它辅助工具：`ar_row.py`（突击步枪横排）、`scope_row.py`（狙击+原厂镜试验）、
  `matiso.py`（逐材质高亮）、`matsheet.py`（伪色）、`preview_gun.py`（按 build 出的 JSON 还原某枪长相）、`showcase.py`（多枪场景）。
- 自动装配件那条路已验证失败（按簇剔件会删掉枪托/弹匣；狙击镜是独立 xmodel；挂点偏前），`WITH_ATTACH` / `DROP_EXTRAS` 默认关闭。
