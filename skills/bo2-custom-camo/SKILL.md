---
name: bo2-custom-camo
description: 从零制作《黑色行动2》（T6，Plutonium）多人模式自定义迷彩 mod 的完整生产流程：定义量化美术目标、定位目标迷彩与 A/B 层、确定覆盖或改指策略、生成贴图、编码 DDS（DXT1/DXT5/BC5）、转换 IWI、Linker 打包、回读校验、安装与实机验收。用于制作新迷彩 mod、替换迷彩选项、将图案型迷彩改造为双层材质/金属质感迷彩、输出多色候选预览与按枪种验收图；若只需查询迷彩资产结构或排查纯黑/引用失败等底层问题，配合同目录的 bo2-weapon-camo 使用。
---

# BO2 自定义迷彩 mod：生产流水线

本 skill 记录**制作流程与验收判据**；底层机制、资产结构与坑表在 `skills/bo2-weapon-camo/`，两个 skill 配合使用。

已完成的参考案例（都在 `cases/` 目录，按演进顺序）：
- **`mp_gold115` / `mp_ivoryPap`**（`cases/gold115_ivorypap.md`）：最早两个同名贴图覆盖案例（Weaponized 115 B 层改黄金；Pack-a-Punch A 层改象牙白 + 金浮雕）。
- **`mp_bluewhite`**（`cases/bluewhite.md`，一次过、实机通过）：将**图案型**选项 Elite Member 改造成**双层材质型**迷彩（A 白漆 + B 深海军蓝金属），全 48 把枪/瞄具生效。**做新迷彩前先读它**；工具在 `tools/Camo/bluewhite/`（`build.py` 是完整的一条龙模板：贴图 → 改 camo 资产和表 → 链接 → 回读 → 安装）。
- **`mp_blackgold` + 三个变种**（`cases/blackgold.md`，实机全部通过）：第一个 **A 层带花纹** 的双层迷彩（512² 程序石纹 + 抛光高光，B 层暗金），并一次产出四个只换 A 层的互斥变种。工具在 `tools/Camo/blackgold/`（`build.py --variant=` 是带变种参数的模板，`tools/marble.py` 生成四方连续石纹）。
- **`mp_redwhite`**（`cases/redwhite.md`，含「只吃层 0」误判的纠正）、**`mp_whitegold` + 变种**（`cases/whitegold.md`，第一个直接读 `partitions.json` 的迷彩，含浅色石材可用口径）。

**本地素材与构建依赖**：
- 共用 DDS 编码器在 `tools/Camo/shared/dxt.py`，路径配置由 `tools/paths.py`（通过环境变量 `BO2_*` 或 `tools/config.local.json`）管理；具体目录说明见 `tools/Camo/shared/README.txt`。
- 原版 camo JSON、黄金材质模板、共用贴图、原版 `mp/*.csv` 表格与英文显示名字符串需由用户在本地使用 `Unlinker` 从 `<BO2_GAME>/zone/all/`（`common_patch_mp.ff`、`patch_mp.ff`、`common_mp.ff`、`en_patch_mp.ff`）解包生成。
- 回归对比坑：`bluewhite` / `redwhite` 的 `build.py` 连跑两次 `mod.ff` 字节会不同（`set` 遍历顺序随 Python 哈希种子变化），需逐字节比较时设置 `PYTHONHASHSEED=0` 且**不要带 `-I`**（`-I` 会忽略该环境变量，改用 `-s`）；`mod.iwd` 按 zip 内逐文件比对（时间戳每次都会变）。

## 参考迷彩案例清单（Plutonium mods 一次只能加载一个）

| mod 案例 | 替换的选项 | 材质型槽 | 状态 |
|---|---|---|---|
| `mp_gold115` | Weaponized 115 的 B 层（同名贴图覆盖） | 14（原有） | 已定稿（实测通过） |
| `mp_ivoryPap` | Pack-a-Punch（etching）A 层 | 原有 | 实测：A 层通过，B 层缺材质纯黑保持现状 |
| `mp_bluewhite` | Elite Member（`camo_elite1,1,9`） | 9 | 已定稿（实测通过） |
| `mp_redwhite` | CE Digital（`camo_collectors,1,13`） | 13 | v1.3 未实测 |
| `mp_blackgold`（+`_jade` `_granite` `_portoro`） | Jungle Warfare（`camo_mango,1,4`） | 4 | 四个均已定稿（实测通过） |
| `mp_whitegold` / `_sand` | Benjamins（`camo_benjamins,1,9`） | 9 | 已定稿（实测通过） |
| `mp_whitegold_pearl` | Benjamins 贝母虹彩 v1.3 | 9 | 未实测 |

- 已放弃：`calacatta` 变种；新增选单选项路线已验证仅能加 1 个，详见 `skills/bo2-weapon-camo/reference/menu_add_option.md`。
- 材质型 15 个槽里 **4 / 9 / 13** 是无选项引用的空槽；制作新双层迷彩时可从中任选（互斥加载不冲突，若将来合并进同一个 mod 则需错开槽位）。

## 0. 流水线与门（每步都有可验证产出）

| 步 | 做什么 | 产出 | 出门条件 |
|---|---|---|---|
| S0 | 把美术需求翻成**可量化验收表** | 目标数值（占比/均值/光泽/金属度） | 每个形容词都有数字口径 |
| S1 | 定位目标迷彩，**先判图案型/材质型**，再判 A/B 面 | 类型 + 面积表（每槽占比） | 知道要改的槽位和占比 |
| S2 | 决定改哪层、覆盖策略（图案型要不要改指材质型） | 决策记录（A/B/双层 + 副作用） | 明确「哪些槽会变、哪些不变」 |
| S2.5 | 需要挑颜色/材质时：**在目标枪上渲染候选** | 一张对比图 + 一个问题 | 选定方案（只问一件事，带推荐） |
| S3 | 出贴图（自绘、脚本直出或委托子 agent/外部制作） | 3 张/层，尺寸照抄参照迷彩 | 过了验收表 |
| S4 | 编码 DDS | 3 个同名 DDS | 格式/尺寸/mip/字节数与原版对齐 |
| S5 | 转 IWI | 3 个 `.iwi` | `ImageConverter` 无报错 |
| S6 | Linker 打包 | `mod.ff` + `mod.iwd` | `0 warnings, 0 errors` |
| S7 | 回读校验 | `Unlinker` 清单 + iwd 条目 | 资产数与预期完全一致 |
| S8 | 安装 | `<Plutonium>/storage/t6/mods/mp_<名>/` | MD5 记录、回滚方式写明 |
| S9 | 实机验收 + 落文档 | 验收结论 + mod README | 数值与现象都写进记录 |

## S0 需求 → 验收表（先做这步，别急着动贴图）

把「要更好看」翻译成能算的数。已实测过的量化口径：

| 需求语句 | 量化口径（实测用过） |
|---|---|
| 金色浮雕占多少 | `spc` 中 `R−B > 30` 的像素占比；原版 etching 是 **14.47%** |
| 金色亮度 +20% | 金基准 `(192,136,40) × 1.20 = (230,163,48)`；成品均值允许 ±5% |
| 底色象牙白 | 均值 R 235~250 / G 230~245 / B 218~236，且 R > G > B |
| 玉的温润反光 | `spc` 玉面 RGB ≈ (188,182,170)、A（光泽）90~110；金面 A ≈ 245 |
| 去掉灰色浮雕 | 非金区法线必须 = (128,128,255)，允许 ±3 |
| 金属度 | 玉 0、金 0.7~0.8（只用于预览，不进游戏） |
| 抛光黑石材（黑金 A 层，实测通过） | col 均值 18~31；spc RGB 84~102、A（光泽）238~252；512² 花纹图平铺 3 |
| 抛光白石材（白金 A 层，第二版实测通过） | col 均值约 213（**不要 237**）；spc RGB 52、光泽 236。第一版 col 237 + spc 96 / 250 在游戏里亮得像自发光、浅纹路看不见，而 Blender 里正常 —— **浅色底不能照搬深色底的高光，Blender 也验不出这一点** |
| 浅色石材靠颜色区分时（白金变种，实测） | 太阳直射会把浅色冲白、盖住纹路，游戏的黄色调还会吃掉淡暖色 → 「更暗的底 + 更强的颜色」：暖沙白均值 RGB (205,193,171) 通过；贝母虹彩底色幅度 6.5 太弱、21 太艳，取 13.5（均值 200）。彩色高光贴图实机有效（反光带色） |
| 暗金（黑金 / 白金 B 层，实测通过） | col (46,32,10)、spc (146,108,40)、光泽 222，±5% 拉丝 |
| 喷漆纯白（蓝白 A 层，一次过） | col (238,239,242)；spc RGB (58,58,60)、A（光泽）120；法线平 |
| 「正蓝、稍暗、明显金属质感」（蓝白 B 层，一次过） | 选定色 (18,52,140)，色相 216°~223°；spc RGB = 选定色 ×1.27 → (24,66,170)、A 235；col = 同色相深蓝 (9,24,68)；col/spc 加 ±7% 横向拉丝；法线平 |

**数值类推法（蓝白用它一次命中）**：新颜色没有实测口径时，从已验收实例按比例推 —— 金属色放在 `spc` 的 RGB
（黄金的 `spc` 只有真金 F0 的约 0.6 倍）、深色金属要把 `spc` 提亮一些否则进游戏接近黑、底色取同色相的暗色；
非金属漆面底色放 `col`、`spc` 压到 60 左右。交付时写明「按哪个实例类推、未实测」。

**教训**：第一版曾把「去掉灰色浮雕」理解成「把浮雕染成金」，金色覆盖率从 14.5% 涨到 32.1%，一眼穿帮。
**「去掉 X」和「X 变成金色」是两个需求，先问清再动手。**
验收表里凡是「占比」类指标，都要写明**判据公式**（不是「看起来差不多」）。

## S1 定位目标迷彩 + 判 A/B 面

```powershell
# 显示名 -> 资产名（attachmenttable.csv 的第 4/5 列）；第 5 列为空 = 图案型/复用别的美术
Unlinker.exe --include-assets stringtable -o out "<BO2_GAME>\zone\all\patch_mp.ff"
# 每把枪的 A/B 绑定（49 个 camo_<枪>.json）
Unlinker.exe --include-assets camo -o out "<BO2_GAME>\zone\all\common_patch_mp.ff"
```

- **第一件事：看 `mp/weaponoptions.csv` 该选项的第 4 列** —— `0` = 图案型（`camoSets[槽]`，全枪共用
  pattern + solid 两张图，**没有 A/B 层、没有高光/光泽通道**），`1` = 材质型（`camoMaterials[槽]`）。
  需求要「A 层 X + B 层 Y」或「金属质感」而目标是图案型时，只换贴图做不出来 → 走 S2 的「改指材质型空槽」。
  （Elite Member = `camo_elite1,0,15`，就是这种情况。）
- 材质型迷彩：`camoMaterials[n].materials[0]` = A 层，`[1]` = B 层；两组槽位互不重叠、同时生效。
- **面积必须实算**：用本地脚本解析目标枪导出模型（`.glb` / `.xmodel`）按材质槽累加三角形面积。
  → 实测示例：Weaponized 115 在 hk416 上 A=`camo3`（43.3%）、B=本体+camo2+camo4+grip_camo2（56.5%）；
  → etching（PaP 用的那套）在 type95 上**只覆盖 `camo2` 一个槽（69.06%）**，`camo1`/本体保持原厂材质。
- 覆盖策略不唯一的迷彩（可能只改 1~3 个槽）→ 在 S2 明确说明「这不是全覆盖」，或另开补槽方案。

## S2 决定改哪层 / 覆盖策略

| 目标 | 做法 | 代价 |
|---|---|---|
| 只换观感、最小风险 | 替换该层已有的材质（贴图同名覆盖） | 该材质是共享资产 → 同源迷彩一起变 |
| 只影响一个迷彩 | 新建材质 + 图片，改相应 `camo_<枪>` 的引用 | 要动 49 个 camo 资产（或只挑目标枪） |
| 让未覆盖的槽也变 | 在目标枪的 camo 条目里**补 override**（指向新材质） | 需要重新 Link 该 camo 资产 |
| 某层是「缺材质纯黑」 | 想保留就什么都不做；想改就把缺失材质补进 mod | 见 `bo2-weapon-camo` 的悬空材质名单（12 个） |
| **图案型选项要做成 A/B 双层 / 金属**（实测有效） | `weaponoptions.csv` 把该选项改成 `1,<空槽>`，重写**全部 48 个** `camo_<枪>` 的 `camoMaterials[空槽]`，新建材质 + 贴图 | 原花纹消失；要带 48 个 camo 资产 + 2 张表（`mod.ff` 约 130 KB） |

### 定稿分区表：`partitions.json`（做 A/B 双层迷彩时直接复用）

同目录 `partitions.json` = 黑金迷彩 v1.1 实机验收过的全部 48 个资产的 A/B 分区
（每个资产 `{"A": [基础材质全名...], "B": [...], "source": 手工/自动}`；4 个手工：fiveseven、ballista、
pdw57、scarh；6 个瞄具只有 A 层）。新迷彩的构建脚本**不要再跑 `pick_source` 重新选**，直接读这张表：
A → 层 0，B → 层 1，迷彩材质后缀 = 层内位置，`useColorMap` 强制 `false`，其余层参数取该枪黄金槽。
模板：`tools/Camo/whitegold/build.py :: patch_camos`。再点名调整某把枪时，直接改表并在 `source` 里记日期和原因。

### 改指材质型空槽的做法（`mp_bluewhite`，细节见 `cases/bluewhite.md`）

- **空槽**：材质型 15 个槽里 **4、9、13 没有任何选项引用**（9 = 悬空的 `zmb_dlc2`，13 = 悬空的 `3layer`，
  4 = `zombies` 材质但选项走图案型）。蓝白用了 9；再做下一个用 13 或 4。选项名、选单行、解锁行都不动。
- **A/B 分区照抄，不自己发明**：每把枪从它自己的 15 个槽里挑一个**两层都非空**的原版迷彩当分区来源
  （评分 = 覆盖槽数×10 + 本体材质在 A 层 +2 + 是黄金 +1）；8 个瞄具固定用黄金槽（6 个只有 A 层）。
  黄金在 14 把枪/装备上没有 B 层，所以不能无脑全抄黄金（蓝白最终 19 把抄黄金、21 把抄别的槽）。
- **迷彩材质名保留源后缀**（`_1`/`_2`/`_3`、`_attach`/`_attach_1`）接到自己的族名后：同一把枪每个基础材质
  要一个独立的迷彩材质实例，瞄具用 `_attach` 那套。全部资产共需 12 个材质，全是黄金材质 JSON 的克隆
  （只换 `Camo_Detail_Map` / `SpecularAndGloss` / `colorMap` 三张图）。
- 每层的 `shaderConsts`、`useColorMap/NormalMap/SpecularMap` 取该枪黄金槽对应层的值（`useColorMap` 一律强制 `false`）。
- 脚本：`tools/Camo/bluewhite/build.py` 的 `pick_source` / `patch_camos`（新迷彩推荐直接用 `tools/Camo/whitegold/build.py` 读 `partitions.json`）。

交付说明必须写清的三件事：**改的是哪层**、**哪些槽会变/不变**、**哪些别的迷彩会被连带改变**。

## S2.5 候选 look-dev（需要多方案挑颜色/材质时）

- **画在目标枪上，用成品的 A/B 分区**，不要只给色块：`tools/Camo/bluewhite/tools/render_candidates.py`
  （无头 Blender，EEVEE，每个候选 3/4 + 正侧，8 张约 5 秒）+ `candidate_sheet.py`（拼带色块和标签的对比图）。
- 候选只在**一个维度**上拉开（蓝白案例：色相都在 216°~223°，只变明度/饱和度/光泽），3~4 个就够；
  表里给出 sRGB、表面、**一句观感**，并明确推荐一个、说理由。
- 对比图输出后直接展示给用户；这一轮**只问「选哪个」**，机制上的改动（如改指、原花纹消失、
  分区来源）在同一条消息里说明，不要另开问题。
- 预览坑：glb 单位是**英寸**（灯光瓦数别按米估，第一张会全白）；取景和包围盒要用
  `evaluated_get(depsgraph).to_mesh()` 的蒙皮后顶点（原始顶点会把枪托切掉）。

## S3 出贴图：自绘、脚本直出或委托子 agent

- **自绘**：直接改 PNG（Pillow / Blender 均可），**尺寸与被替换/被参照的原图一致、逐像素对齐**，不要位移/缩放图案
  （etching、zmb_dlc4_alt 是 512²；黄金系是 128²）。
- **纯色/程序纹理**（蓝白、黑金、白金）：不用 PNG 中间稿，构建脚本里直接生成再编码
  （`tools/Camo/bluewhite/build.py :: make_textures`，拉丝 = 每行一个增益、相邻行平滑、同时乘到 col 和 spc）。
- **复杂花纹/浮雕委托制作**（可交给子 agent 或外部贴图师）：把参考素材与下面这份量化任务书一起交出。

### 贴图任务书模板（可复制）

```text
# 任务：<迷彩名> 贴图改版
目标（全部要量化）：
- <底色>：<色值范围>
- <浮雕层>：只保留 <X>，去掉 <Y>（写法线/贴图的具体处理）
- <金色/主色>：面积 xx%±2（判据 R-B>30 的像素占比），亮度 = 原色 ×1.2
参考素材目录：<本地路径>（原始 col / nml / spc、gold_mask、实机截图、上一版渲染）
交付（512×512、8-bit PNG、UV 逐像素对齐、用新文件名不要覆盖原图）：
- <name>_col.png RGBA（alpha 全 255）
- <name>_spc.png RGBA（A = 光泽）
- <name>_nml.png RGB（非目标区严格 (128,128,255)）
- <name>_metal.png 灰度（非金属 0 / 金属 0.75，仅预览用）
硬约束：不位移/缩放/旋转；遮罩以 gold_mask 为准不扩面积；不要 JPEG/16 位；法线不做 sRGB 变换。
验收（自交付时逐条给数）：面积占比 / 底色均值 / 非金区法线偏差 / 主色均值 / 光泽区间。
交付后由构建链负责：DDS 编码、IWI、Linker、安装、实机验收。
```

拿到贴图后**必须自己复算一遍**（实测案例：交付方报 14.76%，复算 14.76%，一致才继续）。
复算原则：**编码成 DDS 后再解码回读计算**（round-trip），不是直接算源 PNG。

## S4 编码 DDS（仓库自备编码器）

Pillow **不能**写 DXT（`compression=` 会静默失效 → 未压缩 32bpp），使用 `tools/Camo/shared/dxt.py`：

```python
import dxt
dxt.save_mipped(out_dds, img_rgba, "DXT1", 10)          # 底色
dxt.save_mipped(out_dds, img_rgba, "DXT5", 10)          # 高光（A = 光泽）
dxt.save_mipped_bc5(STOCK_NML, out_dds, img_rg, 10)     # 法线（复用原版 DX10 头）
```

| 贴图 | 格式 | 512²/10 mip 的字节数（= 原版，可用来判断对不对） |
|---|---|---|
| 底色 col | DXT1 | **174,904** |
| 高光 spc | DXT5 | **349,680** |
| 法线 nml | BC5 | **349,700** |

黄金系规格（128²、8 mip，蓝白沿用）：col DXT1 **11,064**、spc DXT5 **22,000**、nml BC5 **22,020**；
选单缩略图 `menu_camo_*`（256×128 DXT1、1 mip）**16,512**。mip 数传给 `save_mipped` 的最后一个参数。

**文件名必须逐字符等于资产名**（`~-g`、`~~-g`、`&~-rc~hash` 都在名字里）。
全新资产的名字可以自拟（如蓝白：`~-gcamo_bluewhite_a_col`、`~~-gcamo_bluewhite_a_spc`、`camo_bluewhite_a_nml`），
保留 `~-g` / `~~-g` 前缀惯例即可，不需要哈希后缀。

## S5–S6 转 IWI + Linker

```powershell
ImageConverter.exe --t6 "<资产名>.dds"        # 同目录生成 <资产名>.iwi
Linker.exe --base-folder <build> --load "<BO2_GAME>\zone\all\patch_mp.ff" --load "<BO2_GAME>\zone\all\common_mp.ff" mod
```

zone 文件（`<build>/zone_source/mod.zone`）：

```
>game,T6
>name,mod
>iwd,mod

image,<资产名>
material,mc/<材质名>
```

- zone 名必须是 **`mod`**，否则产物叫 `<zone>.ff` 而游戏只认 `mod.ff`。
- Linker 会把材质引用到的**所有** image 塞进 `mod.iwd`，连 `--load` 进来的共用图
  （`camo_code_nml`、`~-gcamo_code_spc`）也要在 `raw/images/` 有副本，否则
  `Failed to open file for iwd` 且 **`mod.ff` 不写盘**。
- 目录布局沿用 CharForge/WeaponForge：`<build>/raw/images/*.iwi` + `raw/materials/<路径>.json`。

**要改 camo 资产 / 表的版本**（改指空槽、新增选项）：再加 `raw/camo/camo_<枪>.json`、`raw/mp/*.csv`，
Linker 多一个 `--load "<BO2_GAME>\zone\all\common_patch_mp.ff"`，zone 里：

```
material,,<camo 资产引用到的每个非自建材质>     ← 外部引用，蓝白 376 条（含 12 个悬空的僵尸侧材质）
image,,<camoSets 的 pattern/solid、patternBaseImage、solidBaseImage>
image,<自建图>   material,mc/<自建材质>   camo,camo_<枪>（48 个）
stringtable,mp/weaponoptions.csv   stringtable,mp/attachmenttable.csv
```

- 引用不写全，Linker 会把武器基材质当成自建资产、要求它们的每张贴图都在磁盘上 → iwd 失败、`mod.ff` 不写盘。
- 表格从本地解包出的原版 `mp/*.csv` 按 `latin-1` 整表读写，只改目标行，其余字节（含 `\r`）不动；
  脚本里断言「恰好改到 1 行、旧值相符」。`attachmenttable` 第 3 列可以直接写字面量标签。
- 选单缩略图用**同名 image 覆盖**（如 `menu_camo_elite_pattern`），不用新建 UI 材质。

## S7 回读校验（一起看）

```powershell
Unlinker.exe --list --load "<BO2_GAME>\zone\all\patch_mp.ff" --load "<BO2_GAME>\zone\all\common_mp.ff" <build>\zone_out\mod\mod.ff
```

1. 资产清单 = 预期（新图 + techset + 2 共用图 + N 个材质），不多不少；
2. `mod.iwd` 条目数与字节数正确（用 `ZipFile` 列出）；
3. **尺寸旁证**：法线压平后 `mod.iwd` 会明显变小（实例中 647 KB → 264 KB），
   如果改完尺寸几乎没变，多半改动没真正生效。（纯色贴图的 iwd 只有几 KB，如蓝白 2,993 B，正常。）
4. **改了 camo 资产 / 表时，回读内容而不只是清单**：`Unlinker --include-assets camo,stringtable,material -o <临时目录>`，
   打开导出的 `camo_<目标枪>.json` 看目标槽两层的「基础材质 → 迷彩材质」和 `shaderConsts`，
   打开 csv 看被改的那一行，打开一个自建材质 json 看三张图的指向。

## S8 安装与回滚

- 目录 `%LOCALAPPDATA%\Plutonium\storage\t6\mods\mp_<名>\`：`mod.ff` + `mod.iwd` +（自写）`mod.json`；名必须 `mp_` 开头。
- 装完记 **MD5**（`Get-FileHash`），写进 mod 的 `README.md`，便于核对是否与最后一次构建一致。
  （Linker 每次构建的 MD5 都不同，即使输入没变；MD5 只用来核对「装的是不是最后一次构建」。）
- 每次安装/重装前用 `Get-Process | Where-Object Name -match 'plutonium|t6mp'` 确认游戏没开。
- 回滚：**只删 `mod.ff` / `mod.iwd` / `mod.json`**，不要删文件夹（游戏会在里面写 `mpStats`/`mpClassSets`）。
- 游戏（含 Plutonium 进程）在跑时**不要替换正在使用的 `mod.ff`**；只新建文件夹是安全的，
  但新 mod 要重启客户端才会出现在 MODS 列表。

## S9.5 交付规范：**按枪械种类出迷彩效果图**

交付双层自定义迷彩时，按枪械种类各出一张横排效果图便于逐枪核对 A/B 分区。
工具：`tools/Camo/redwhite/tools/class_row.py`（一条命令跑完 9 类，无头 Blender，约 22 s；各迷彩目录下也有同款脚本）。

- 分类：AR / SMG / LMG / SHOTGUN / PISTOL / SNIPER / LAUNCHER / SHIELD / SPECIAL；
  `CLASSES` 里是「显示名, camo 资产名, xmodel stem」三元组，瞄具（acog/holo/…）不算武器，别放进去。
- 布局：每类横排，**枪口统一世界 +X**；标签用 3D 文字放在枪**上方**（`hz + 0.075`，`align_y=BOTTOM`），
  短武器加大间距，否则标签会挤在一起/陷进地面。
- 分辨率按内容算（`WIDTH=2600`，高度 = 宽/aspect 并夹在 420~1500），否则上下大片空白。
- 上色：读 build 出来的 `camo_<资产>.json` 的目标槽，按 **camoMaterial 名**判定
  （`_alt*` → B 层，其余 → A 层），这样不管覆盖在层 0 还是层 1 都判得对。
  材质键要 `re.sub(r"\.\d{3}$","",key)` 去掉 Blender 的 `.001` 后缀，否则同类里共用材质的第二把枪会掉成未覆盖色。
- **不要做自动装配件**（实测翻车）：按 `tag_flash/tag_sights/tag_grip_on` 骨骼挂配件本身可行，
  但①为剔「备用弹匣」按簇删对象会连带删掉枪托/弹匣；②狙击镜是**独立 xmodel**
  （`t6_wpn_sniper_<gun>_scope_view_lod0`），不在枪身模型里，不导入就没有镜；
  ③按 `tag_sights` 挂镜位置偏前，视觉上不对。`WITH_ATTACH` / `DROP_EXTRAS` 两个开关默认 `False`，保持关闭。
- 相机在 `-Y` 侧时，世界 `+X` 落在画面**左侧**（这是手性，不是 bug）；换到 `+Y` 会让 3D 文字镜像，
  所以保持 `-Y` + 标签朝 `-Y`，并在交付说明里写一句「图里枪口在左侧，世界坐标是 +X」。
- 交付时把 9 张图和「哪类里有哪几把」列清楚，便于快速定位某把枪的 A/B 异常；实测踩过：
  图案型 → 材质型改指后，自动照抄分区可能**层序反向**（如 SCAR-H）。
- **照抄层标志时 `useColorMap` 一律强制 `false`**（黑金实测）：`true` = 画武器自己的颜色贴图。
  48 个资产里只有 FN57 黄金槽第 2 层是 `true`；早期红白曾误判成「FN57 只吃层 0」并把分区压进层 0，
  结果在黑金上显示成错乱的原厂贴图。手工分区一律写真正的两层：A → 层 0，B → 层 1，
  迷彩材质后缀 = 层内位置（见 `tools/Camo/blackgold/build.py :: explicit_entry`）。

## S9 实机验收与落文档

- 一次只能加载 1 个 mod；MODS 菜单切换，互斥要提前说明。
- 「是否加载过」可以从 mod 文件夹里出现 `mpStats` / `mpClassSets` / `games_mp.log` 的时间戳判断。
- 常见真实反馈：**某层是纯黑**（缺材质，见 `bo2-weapon-camo` 的 12 个悬空材质），
  有时纯黑效果本身符合审美，若确认保留则记为「有意保留」，不要擅自补材质。
- 文档记录：更新对应 mod 的 `README.md`（做法/参数/MD5/验收结论）以及 `skills/bo2-weapon-camo/SKILL.md` 的坑表（记录新踩的坑）。
- **在 Blender 里搭验收场景**（进游戏之前的一道门）：新建一个独立场景，加载目标枪 + 成品 A/B 分区 + 成品高光图当金属底色，
  4 盏面光 + 渐变世界 + 深色地面，按投影取景，EEVEE 渲染，把视口切到渲染模式 + 相机视角并保存 `.blend`。
  模板：`tools/Camo/bluewhite/tools/blender_scene.py`。**每张渲染自己先看**（蓝白第一张白漆整片过曝，调完再交付）。
  说明里写一句「Blender 是 PBR 近似，实机是假金属着色器」。
- 交付实测时列出**要看的具体现象**（格子是否可选/标签/缩略图、枪身是否出现两层、是否有纯黑层、亮度、换一把枪再看）。
- **选单缩略图有两个显示位置**：迷彩页的大卡片（整张 256×128）和配装界面枪械右下角的小色块
  （只取其中一小块方形区域）。蓝白第一版右侧整片蓝 → 色块纯蓝；改成斜条纹能让色块含两色，但大卡片变丑。
  做缩略图时把这个取舍提前说清楚，再决定采用哪版。
- 小的观感返工（缩略图之类）：先出预览图确认再安装，省一轮进游戏。

## 复用脚本清单

| 路径 | 用途 |
|---|---|
| `tools/Camo/shared/dxt.py` | DXT1/DXT5/BC5 编码 + 带 mip 的 DDS 写出 |
| `tools/Camo/shared/README.txt` | 共享迷彩模板、贴图与本地解包依赖说明 |
| `tools/Camo/bluewhite/build.py` | **完整一条龙模板**：程序贴图 → DDS/IWI → 改 48 个 camo 资产（选分区来源、保留后缀）→ 改两张表 → 外部引用 → Linker → 回读 → `--install` |
| `tools/Camo/bluewhite/tools/render_candidates.py` + `candidate_sheet.py` | 在目标枪上渲染候选材质并拼对比图（S2.5） |
| `tools/Camo/bluewhite/tools/blender_scene.py` | Blender 验收场景脚本（材质、灯光、取景、渲染） |
| `tools/Camo/blackgold/build.py --variant=<名>` | 带花纹 A 层（512²、平铺 3）+ 变种参数 + 两层手工分区 + 强制 `useColorMap=false` 的模板 |
| `tools/Camo/blackgold/tools/marble.py` | 四方连续的程序石纹（需 numpy，可用 Blender 自带 Python 运行） |
| `tools/Camo/redwhite/tools/class_row.py` | 按枪种出效果图（S9.5 交付规范），同目录另有 `ar_row.py` / `scope_row.py` / `matiso.py` / `preview_gun.py` |
| `tools/Camo/whitegold/build.py :: patch_camos` | 直读 `partitions.json` 的模板（新双层迷彩推荐从它复制） |
| `cases/blackgold.md` / `cases/bluewhite.md` | 黑金（花纹层、变种、FN57 真因）与蓝白（全流程）案例 |
| `cases/gold115_ivorypap.md` / `cases/redwhite.md` / `cases/whitegold.md` | 贴图覆盖案例、红白（含误判纠正）、白金（浅色石材口径、直读 `partitions.json`） |
| `skills/bo2-weapon-camo/reference/menu_add_option.md` | 新增迷彩选项的研究（只能加 1 个；18 格 / 47 项上限） |

## 三条最容易翻车的纪律

1. **先量化再动手**：没有数字口径的美术需求极易返工。
2. **外部贴图回来自己复算**：从 DDS 解码后算，不只信源 PNG 自查表。
3. **改动生效要有旁证**：字节数/mip 数/iwd 大小/资产清单，任一异常都先查构建链，再谈观感。

## 一次过的四条做法（蓝白案例总结）

1. **先判类型再动手**：图案型做不了 A/B 和金属，五分钟内就该发现，而不是画完贴图才发现。
2. **不发明，只照抄**：分区、材质实例后缀、`shaderConsts`、贴图规格、材质 JSON 都抄原版或已验收实例。
3. **按停点确认**（先挑颜色、Blender 验收、再实机），每个停点只问一件事并带推荐。
4. **没实测的都明说**，并列出进游戏具体要检查的现象。
