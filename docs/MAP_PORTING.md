# BO2（T6）多人地图移植指南（MapPort）

本指南面向首次接触本工具链的开发者，完整记录如何将《使命召唤8：现代战争3》（MW3 / IW5）多人地图离线移植到《使命召唤9：黑色行动2》（BO2 / T6）多人模式。全流程以已实测定稿的 **MW3 装卸货场（`mp_shipment`，v0.11，2026-12-05 实测通过）** 为蓝本，覆盖几何导出、场景与碰撞构建、顶点色光照烘焙、天空/小地图/加载图、连杀奖励与模式目标点、BSP 链接、光照网格与太阳阴影补丁、反射探针修补、与 WeaponForge 合并以及移植其他地图的改造方法。

> **合规与运行声明**
> - **素材自备**：本仓库仅提供开源转换脚本、文档与模板，**不分发**任何 MW3 / BO2 原版游戏资产、地图 `.ff`/`.iwd`、第三方工具二进制或已编译 Mod 包。你必须使用自己合法拥有的 BO2 与 MW3 安装文件。
> - **仅限 Plutonium r5369 LAN 模式**：自建 BSP 地图必须在官方 **Plutonium T6 r5369 的 LAN 模式**下运行。Plutonium r4047 加载自建 BSP 会在寻路连线阶段崩溃；如同时加载了任何离线内存插件（例如与大武器包配合的 `poolexpand_wt`），严禁在非 LAN / 联机模式启动。
> - **证据诚实原则**：本文“坑与结论”章节每条均给出“现象 / 原因 / 证据或验证方法 / 实测结果”；资料中缺少原始逆向证据或未做局内实测的项均显式标注 **`evidence missing`**，绝不臆造。

---

## 目录

1. [能力边界：能做到什么 / 不能做到什么](#1-能力边界能做到什么--不能做到什么)
2. [前置条件与路径配置](#2-前置条件与路径配置)
3. [端到端移植流水线（以 `mp_shipment` 为例）](#3-端到端移植流水线以-mp_shipment-为例)
4. [实测踩坑与技术结论](#4-实测踩坑与技术结论)
5. [与 WeaponForge 合并使用](#5-与-weaponforge-合并使用)
6. [移植另一张地图需要修改哪些地方](#6-移植另一张地图需要修改哪些地方)
7. [延伸参考资料](#7-延伸参考资料)

---

## 1. 能力边界：能做到什么 / 不能做到什么

### 1.1 能做到什么

| 能力项 | 说明与实测状态 |
|---|---|
| **独立新地图名运行** | 无需覆盖 BO2 原版地图 `.ff`，以新名称（如 `mp_shipment`）放进独立 Mod 目录，进游戏后通过控制台 `map mp_shipment` 直接载入（2026-12-04 里程碑 1a/1b 与 Shipment 均实测通过）。 |
| **兼容两类 MW3 源地图** | 支持原版 MW3 `zone/<lang>/mp_*.ff`（GrayWolf 直接离线读取），也支持 Plutonium IW5 ZoneTool `ver=2000` zstd usermap（经 [`convert_zone.py`](../tools/MapPort/work/shipment/tools/convert_zone.py) 转为标准未签名 IW5 `.ff` 后读取）。 |
| **世界几何、材质与贴图** | 离线提取世界网格与静态模型摆放，按材质合并拆分（单节点 `<= 60,000` 顶点），批量生成 T6 材质与 `IWi v27` 贴图并打包至 `mod.iwd`。 |
| **碰撞与攀爬翻越** | 支持 `terrain` 三角碰撞（自动尖边防凸包拆分消除幽灵空气墙）、轴对齐 `brush` 凸包（含可进入集装箱 5 块墙板重构）、`mantle_on` / `mantle_over` 攀爬翻越盒，以及不挡无人机/子弹的外围防出界 `clip_player_ai` 空气墙。 |
| **世界光照、实时太阳阴影与动态光照网格** | Cycles 顶点色烘焙 + `wpc_lit_sm_r0c0_73z9fq5w` 世界材质 + `GfxSurface.flags` 太阳阴影投射补丁 + 64×64×20 `GfxLightGrid` BVH 射线烘焙与原地二进制补丁，使世界与角色/武器/连杀同时拥有正常明暗与实时太阳阴影（2026-12-05 v0.9-shadow6/11 实测通过）。 |
| **黄金 / 钻石迷彩反射探针修补** | 通过 [`lightgrid_patch.py`](../tools/MapPort/work/shipment/tools/lightgrid_patch.py) 将世界反射探针从 `,$black` 替换为真实立方体贴图 `,cubem1` 并写入球谐系数，消除黄金/钻石迷彩在自建图变黑的问题（v1–v4 已实测，v5 调参版状态见第 4 节）。 |
| **天空、小地图、加载图与调色** | Blender 渲染 6 面天空盒（含太阳眩光软膝压暗）、正交小地图（支持 90° 旋转校正）、加载图与自定义 `.vision` 调色文件。 |
| **多人模式出生点与目标点** | **已做并实测目标点**：**据点争夺（Domination）**（A/B/C 三面 `flag_primary` + `flag_descriptor`）、**热点争夺（Hardpoint / KOTH）**（3 个 `koth_zone_trigger` + `koth_zone_center`），外加 **TDM / FFA（DM）/ 击杀确认（KC）** 全套出生点（2026-12-05 v0.11 实测通过）。 |
| **17 人机原生寻路** | 在 `MapEnts` 生成 `node_pathnode` 网格，进图前设置 `g_connectpaths 1` 由 Plutonium r5369 生成 `.paths` 文件，兼容原版人机与 Bot Warfare 17 人机（Shipment 收紧至 575 节点实测通过）。 |
| **全套 BO2 连杀奖励** | 护卫无人机、龙炎无人机、地狱风暴导弹、隐身直升机 / VTOL / 空投、疣猪攻击机（大回环双趟掠过）及 K9 军犬均已适配并实测通过（2026-12-05 v0.8）。 |
| **与 WeaponForge 合并** | 可将地图 `.ff`、壳 `mod.ff` 与世界贴图合并进 `mp_weaponforge`，与自定义武器、人物、迷彩共存（2026-12-06 实测进图通过）。 |

### 1.2 不能做到什么 / 当前未做项

- **不支持 Plutonium r4047**：r4047 加载自建 BSP 必崩（见 [§4.1](#41-plutonium-r4047-运行自建地图闪退)）；必须使用 **r5369 LAN 模式**。
- **未做目标点实体的游戏模式**：**夺旗（CTF）**、**搜索与摧毁（S&D）**、**爆破（DEM）**、**总部（HQ）** 仅映射了出生点，未放置旗帜 / 炸弹点 / 电台触发器与碰撞模型。
- **BSP 世界几何无弹孔**：OAT BSP 2.0 编译器产出的世界网格不显示弹孔（仅 `xmodel` 显示），官方示例图 `mp_test` 存在相同现象，暂未解决。
- **无 PVS 遮挡剔除**：OAT BSP 2.0 固定写出 `numClusters = 1`，全图面片统一提交渲染；小图如 Shipment 实测约 310 FPS，但超大规模复杂地图可能出现帧率瓶颈。
- **无原生烘焙 lightmap 图集**：OAT BSP 2.0 写死 `lmapCoord = (0, 0)` 与 `,$gray`，世界静态光照完全依赖顶点色 + 实时太阳阴影 + 光照网格。
- **无原版可破碎玻璃（`Glasses`）与自定义 T6 FX 编译器**：不编译可破碎玻璃资产，FX 仅可引用 BO2 原版资产。
- **ZoneTool 转换范围受限**：[`convert_zone.py`](../tools/MapPort/work/shipment/tools/convert_zone.py) 的 `com_map` 异或密钥目前仅在 `mp_shipment` 上验证过，遇到不同密钥或未收录的加密资产类型会显式报错退出。

---

## 2. 前置条件与路径配置

### 2.1 必需软件与游戏本体

所有第三方工具**均不随本仓库分发**，请按 [`THIRD_PARTY.md`](../THIRD_PARTY.md) 与 [`tools/MapPort/tools/README.md`](../tools/MapPort/tools/README.md) 的说明从官方渠道获取：

| 组件 | 用途 | `tools/paths.py` 常量 / 环境变量 | 要求与说明 |
|---|---|---|---|
| **BO2（T6）正版安装** | 编译时 `--load` 借用 `mp_studio.ff`、`mp_raid.ff`、`common_mp.ff`、`patch_mp.ff` 的技术集与公共资产，并提取原版反射探针 DDS | `paths.GAME` / `BO2_GAME` | 目录内须含 `zone/all/`。 |
| **MW3（IW5）正版安装** | 提供源地图 `.ff`、本体贴图包 `main/iw_*.iwd`（以及可选的 usermap `storage/iw5/usermaps/<map>/`） | `paths.MW3_GAME` / `BO2_MW3_GAME` | 仅只读访问，不修改源游戏文件。 |
| **Plutonium T6 客户端** | 运行自建 BSP 地图与生成 `.paths` 寻路文件 | `paths.R5369` / `BO2_R5369` | **必须 r5369**，默认 `%LOCALAPPDATA%\Plutonium`；仅用 **LAN 模式**。 |
| **主线 OpenAssetTools（OAT）** | `Unlinker.exe`（列表校验/解包原版探针）、`ImageConverter.exe`（DDS ↔ T6 IWI）、`Linker.exe`（打包 `mod.ff` 外壳） | `paths.OAT_341` / `BO2_OAT_341` | 要求 **0.34.1+**。 |
| **OAT BSP 2.0 分支（LJW-Dev）** | **专用**于编译 T6 BSP 6 个核心资产（主线 OAT 不支持编译 BSP） | 固定路径 `tools/MapPort/tools/OAT_BSP_2.0/` | **严禁与主线 OAT 混用**，仅地图链接阶段调用。 |
| **GrayWolf** | 离线读取 IW5 `.ff`，导出世界网格 `.glb`、`.map_ents`、`.materials.json` | `paths.GRAYWOLF` / `BO2_GRAYWOLF` | 实测版本 **0.13.0**。 |
| **Blender** | 场景合并、碰撞构建、Cycles GPU 顶点色烘焙、天空/小地图/加载图渲染、光照网格 BVH 射线烘焙 | `paths.BLENDER` / `BO2_BLENDER` | **4.x / 5.x**，命令行无头模式（`-b`）。 |
| **gsc-tool** | 供 [`tools/gsc_check.py`](../tools/gsc_check.py) 做 GSC 语法校验 | `paths.GSC_TOOL` / `BO2_GSC_TOOL` | 实测版本 **1.6.2**。 |
| **Python 3.10+** | 运行全部构建、转换、补丁与验证脚本 | 系统 `python` | 需安装 `Pillow`、`numpy`。 |
| **Node.js 24+**（仅 ZoneTool 图） | 用内置 `zlib.zstdDecompressSync` 解压 ZoneTool `ver=2000` zstd `.ff` | 系统 `node` | 移植原版 MW3 地图不需要。 |

### 2.2 配置与路径自检

在 `tools/config.local.json`（参考 [`SETUP.md`](../SETUP.md)）或系统环境变量中填好 `BO2_GAME`、`BO2_MW3_GAME`、`BO2_R5369`、`BO2_OAT_341`、`BO2_GRAYWOLF`、`BO2_BLENDER`、`BO2_GSC_TOOL`，然后运行：

```powershell
python -I tools/paths.py
```

**验证方法**：确认 `GAME`、`ZONE_ALL`、`R5369`、`OAT_341`、`GSC_TOOL`、`GRAYWOLF`、`BLENDER`、`MW3_GAME` 全部显示 `ok`，并确认 `tools/MapPort/tools/OAT_BSP_2.0/Linker.exe` 与 `ImageConverter.exe` 存在。

---

## 3. 端到端移植流水线（以 `mp_shipment` 为例）

以下所有命令默认在**仓库根目录**执行（Windows PowerShell 语法）。若你的工作区下尚未准备配套的 `.vision`、5 个最小桩脚本（`_amb.gsc` / `_fx.gsc` / `.csc` / `_amb.csc` / `_fx.csc`）或反射探针贴图 `cubem1.dds`，请先完成步骤 0。

### 步骤 0：准备最小桩脚本、调色文件与反射探针贴图

[`link_map.py`](../tools/MapPort/work/shipment/tools/link_map.py) 编译 `mp_shipment.ff` 与 `mod.ff` 时需要 3 类轻量文件：
1. 地图脚本桩：仓库已自带主脚本 [`mp_shipment.gsc`](../tools/MapPort/work/shipment/scripts/maps/mp/mp_shipment.gsc)；`link_map.py` 还会从 `tools/MapPort/work/shipment/scripts/`（若缺失则回退到 `tools/MapPort/work/m1b_box/zone_raw/mp_mapport_box/`）拷贝其余 5 个最小桩脚本（`maps/mp/mp_shipment_{amb,fx}.gsc` 与 `clientscripts/mp/mp_shipment{,_amb,_fx}.csc`）。
2. 调色文件：`tools/MapPort/work/shipment/scripts/vision/mp_shipment.vision`。
3. 反射探针立方体贴图：`tools/MapPort/work/shipment/build/art/cubem1.dds`（须在步骤 2 清空 `build/` 之后放入，详见步骤 4.4）。

**可运行命令**（如工作区尚未包含 5 个桩脚本与 `.vision`，创建最小可用版本）：

```powershell
New-Item -ItemType Directory -Force `
  tools/MapPort/work/shipment/scripts/maps/mp, `
  tools/MapPort/work/shipment/scripts/clientscripts/mp, `
  tools/MapPort/work/shipment/scripts/vision | Out-Null

# 最小 .gsc / .csc 桩（OAT BSP Linker 硬依赖这 5 个文件）
"main() {}`n" | Set-Content -Encoding ascii tools/MapPort/work/shipment/scripts/maps/mp/mp_shipment_amb.gsc
"#using_animtree(`"fxanim_props`");`nmain() {}`n" | Set-Content -Encoding ascii tools/MapPort/work/shipment/scripts/maps/mp/mp_shipment_fx.gsc
"main() { clientscripts\mp\_load::main(); thread clientscripts\mp\_audio::audio_init(0); clientscripts\mp\_utility::waitforclient(0); }`n" | Set-Content -Encoding ascii tools/MapPort/work/shipment/scripts/clientscripts/mp/mp_shipment.csc
"main() {}`n" | Set-Content -Encoding ascii tools/MapPort/work/shipment/scripts/clientscripts/mp/mp_shipment_amb.csc
"#using_animtree(`"fxanim_props`");`nmain() {}`n" | Set-Content -Encoding ascii tools/MapPort/work/shipment/scripts/clientscripts/mp/mp_shipment_fx.csc
```

调色文件 `tools/MapPort/work/shipment/scripts/vision/mp_shipment.vision` 可从你自己的 BO2 `zone/all/mp_nuketown_2020.ff` 用 `Unlinker.exe` 解出 `vision/mp_nuketown_2020.vision` 后复制改名并按需微调冷暖色调。

- **输入**：用户自有 BO2 `mp_nuketown_2020.ff`（用于提取参考 `.vision`）。
- **输出**：5 个最小 `.gsc`/`.csc` 桩与 `tools/MapPort/work/shipment/scripts/vision/mp_shipment.vision`。
- **验证方法**：确认 6 个地图脚本（含仓库自带 `mp_shipment.gsc`）与 `mp_shipment.vision` 均存在且非空，并运行 `python -I tools/gsc_check.py tools/MapPort/work/shipment/scripts/maps/mp/mp_shipment.gsc` 返回 `OK`。

---

### 步骤 1：导出 MW3 地图几何、材质与实体（ZoneTool 转换 + GrayWolf）

如果源地图是原版 MW3 `zone/<lang>/mp_<map>.ff`，跳过步骤 1a 直接执行步骤 1b。Shipment 来自 Plutonium IW5 usermap（ZoneTool `IWffu100` `ver=2000` + zstd 帧），须先解压并修复序列化差异（格式分析见 [`S_zonetool_iw5_format.md`](../tools/MapPort/research/S_zonetool_iw5_format.md)）。

**可运行命令**：

```powershell
New-Item -ItemType Directory -Force `
  tools/MapPort/work/shipment/src, `
  tools/MapPort/work/shipment/out, `
  tools/MapPort/work/shipment/gw | Out-Null

# 1a-1：用 Node 24+ 解压 ZoneTool zstd 帧 -> src/mp_shipment.zone
node -e "const fs=require('fs'),z=require('zlib');const b=fs.readFileSync(process.argv[1]);const off=b.indexOf(Buffer.from([0x28,0xb5,0x2f,0xfd]));fs.writeFileSync(process.argv[2],z.zstdDecompressSync(b.subarray(off)));" `
  "$env:BO2_MW3_GAME\storage\iw5\usermaps\mp_shipment\mp_shipment.ff" `
  "tools/MapPort/work/shipment/src/mp_shipment.zone"

# 1a-2：解密混淆头、修正 18 处堆指针、压缩 rawfile 并重包为标准未签名 IW5 ff
python -I tools/MapPort/work/shipment/tools/convert_zone.py `
  tools/MapPort/work/shipment/src/mp_shipment.zone `
  tools/MapPort/work/shipment/out/mp_shipment.ff -v

# 1b：GrayWolf 离线导出世界网格、静态模型摆放、材质表与解码后的 mapents
& "$env:BO2_GRAYWOLF\GrayWolf.exe" disk-export `
  "tools/MapPort/work/shipment/out/mp_shipment.ff" `
  --game mw3 --install "$env:BO2_MW3_GAME" `
  --output "tools/MapPort/work/shipment/gw" --type map
```

- **输入**：`<BO2_MW3_GAME>/storage/iw5/usermaps/mp_shipment/mp_shipment.ff`（原版图则直接用 `<BO2_MW3_GAME>/zone/<lang>/mp_<map>.ff`）。
- **输出**：
  - `tools/MapPort/work/shipment/src/mp_shipment.zone`（约 24.5 MB）
  - `tools/MapPort/work/shipment/out/mp_shipment.ff`（约 8.1 MB，标准未签名 IW5 fastfile）
  - `tools/MapPort/work/shipment/gw/mw3/maps/mp_shipment.glb`、`mp_shipment.map_ents`、`mp_shipment.materials.json`
- **验证方法**：
  1. 用主线 OAT 回读列表：
     ```powershell
     & "$env:BO2_OAT_341\Unlinker.exe" --no-color --list tools/MapPort/work/shipment/out/mp_shipment.ff
     ```
     退出码须为 `0`，输出 `Finished with 0 warnings, 0 errors`，列出 2,085 个资产（含 `clipmap`、`comworld`、`fxworld`、`gfxworld`、`glassworld`、`mapents` 各 1）。
  2. 检查 GrayWolf 控制台输出 `1/1 zones read to their end`，且 `gw/mw3/maps/` 下 3 个文件均存在（GrayWolf 提示 usermap 贴图无像素属正常，下一步会从 usermap `.iwd` 提取）。

---

### 步骤 2：批量生成 T6 材质/贴图与 Blender 预览 DDS

[`build_textures.py`](../tools/MapPort/work/shipment/tools/build_textures.py) 会按 [`templates/`](../tools/MapPort/work/shipment/templates/) 将 MW3 材质分类为 `opaque` / `alphatest` / `decal_blend` / `decal_multiply` / `decal_add`，并将漫反射贴图从 IW5 `.iwi` 转成 BO2 T6 `.iwi`（统一加 `shp_` 前缀避免与 BO2 原版重名）。**注意：`build_textures.py` 会先清空 `tools/MapPort/work/shipment/build/` 目录，务必在步骤 2b 与步骤 3 之前执行。**

**可运行命令**：

```powershell
# 2a：分类材质并批量转 T6 IWI（会清空 work/shipment/build/）
python -I tools/MapPort/work/shipment/tools/build_textures.py

# 2b：提取 GrayWolf GLB 引用的贴图转为 DDS，供 Blender 烘焙与渲染使用
python -I tools/MapPort/work/shipment/tools/extract_preview_textures.py
```

- **输入**：
  - `tools/MapPort/work/shipment/gw/mw3/maps/mp_shipment.materials.json`、`mp_shipment.glb`
  - `tools/MapPort/work/shipment/templates/{opaque,alphatest,decal_blend,decal_multiply,decal_add}.json`
  - `<BO2_MW3_GAME>/main/iw_*.iwd` 与 `<BO2_MW3_GAME>/storage/iw5/usermaps/mp_shipment/mp_shipment.iwd`
- **输出**：
  - `tools/MapPort/work/shipment/build/material_map.json`、`iwd_images.txt`
  - `tools/MapPort/work/shipment/build/zone_raw/mp_shipment/materials/shp/*.json`（199 个 T6 材质）
  - `tools/MapPort/work/shipment/build/zone_raw/mp_shipment/images/shp_*.iwi`（180 张 T6 `IWi v27` 贴图）
  - `tools/MapPort/work/shipment/build/tex_dds/*.dds`（183 张 Blender 预览/烘焙用 DDS）
- **验证方法**：
  - `build_textures.py` 退出码 `0`，终端汇总显示 `failures=0`（Shipment 预期：`total=202, kept=199, images=180`），且脚本内置校验每张输出图片头为 `IWi\x1b`（T6 v27）。
  - `extract_preview_textures.py` 终端打印 `missing 0`（或仅跳过无用的天空/占位图）且 `build/tex_dds/` 下有 `.dds` 文件。

---

### 步骤 3：场景构建、碰撞、实体、顶点色烘焙与天空/小地图/加载图渲染

[`run_v02.py`](../tools/MapPort/work/shipment/tools/run_v02.py) 依次加载 [`build_shipment_scene.py`](../tools/MapPort/work/shipment/tools/build_shipment_scene.py)（内部调用 [`killstreak_ents.py`](../tools/MapPort/work/shipment/tools/killstreak_ents.py) 与 [`gametype_ents.py`](../tools/MapPort/work/shipment/tools/gametype_ents.py)）和 [`light_shipment.py`](../tools/MapPort/work/shipment/tools/light_shipment.py)，在无头 Blender 中一次性完成：
1. **单位换算与几何合并**：将 GrayWolf 米制网格放大 `1 / 0.0254` 回到 CoD 英寸，世界网格与约 1,370 个静态模型按材质合并并拆分为 `<= 60,000` 顶点/节点。
2. **碰撞与攀爬**：世界不透明/镂空面生成 `terrain` 碰撞（上限 65,535 三角形）；静态模型生成外包盒 `brush`（超出面积 `> 600` 的旋转 brush 自动切 12 英寸轴对齐条）；可进入的集装箱改为 5 块墙板 brush（仅检测到 `interiordoor` 时才封端）；黄/绿废车高度钳制并补 `mantle_on`；添加 4 对外围防出界 `clip_player_ai` 墙。
3. **实体、寻路、连杀与模式目标点**：映射全模式出生点并射线贴地；以 48 间距洪泛生成场内 `node_pathnode`（575 个）；注入全套 BO2 连杀奖励实体（含 `heli_height_lock` 高空薄板、23 节点疣猪大回环、K9 军犬）以及据点 A/B/C 与热点 3 区触发器。
4. **顶点色光照烘焙（GPU 满载约 4–5 分钟）**：焊接 `0.02"` 顶点、细分长边（场内 `28"`、场外 `288"`）、Cycles 烘焙太阳+天空漫反射、法线感知平滑均值并写入 `Color` 属性。
5. **艺术渲染**：渲染 6 面天空盒（1024²）、俯视小地图（1024² → 512² DXT1）、加载图（1920×1080 → 2048×1024 DXT1）和 3 张烘焙预览图，导出 `geo/map_gfx.glb` 与 `geo/map_col.glb`。

**可运行命令**（首次构建先将源 GLB 存成基础 `.blend`，确保 `run_v02.py` 开头的贴图重链能匹配到 `build/tex_dds/`）：

```powershell
# 3a：首次导入 GrayWolf GLB 保存为基础源场景（后续迭代可复用此 .blend）
& "$env:BO2_BLENDER" -b --python-expr "import bpy,os; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath='tools/MapPort/work/shipment/gw/mw3/maps/mp_shipment.glb'); bpy.context.scene.name='mw3_shipment_src'; os.makedirs('tools/MapPort/work/shipment/geo', exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath='tools/MapPort/work/shipment/geo/mp_shipment_v01.blend')"

# 3b：完整构建 + Cycles GPU 烘焙 + 渲染 + 导出 GLB（加 -- --quick 可快速预览，-- --skip-bake 跳过烘焙）
& "$env:BO2_BLENDER" -b tools/MapPort/work/shipment/geo/mp_shipment_v01.blend `
  --python tools/MapPort/work/shipment/tools/run_v02.py
```

> **快速迭代命令（无需重跑 4–5 分钟 GPU 烘焙）**：
> - 仅改了碰撞、连杀或模式实体（保留已烘焙 `geo/map_gfx.glb`）：
>   ```powershell
>   & "$env:BO2_BLENDER" -b tools/MapPort/work/shipment/geo/mp_shipment.blend --python tools/MapPort/work/shipment/tools/run_col.py
>   ```
> - 仅重新导出 `map_gfx.glb` + `map_col.glb`：
>   ```powershell
>   & "$env:BO2_BLENDER" -b tools/MapPort/work/shipment/geo/mp_shipment.blend --python tools/MapPort/work/shipment/tools/reexport_glb.py
>   ```

- **输入**：`gw/mw3/maps/mp_shipment.glb`、`mp_shipment.map_ents`、`build/material_map.json`、`build/tex_dds/*.dds`。
- **输出**：
  - `tools/MapPort/work/shipment/geo/map_gfx.glb`、`map_col.glb`、`mp_shipment.blend`
  - `tools/MapPort/work/shipment/build/minimap.json`
  - `tools/MapPort/work/shipment/build/art/{sky_*.png,shp_sky_*.dds,minimap_raw.png,compass_map_mp_shipment.dds,loadscreen_raw.png,loadscreen_mp_shipment.dds,preview_baked_*.png}`
- **验证方法**：
  1. 检查终端 `shipment build` 字典：`terrain_tris_total <= 65535`（Shipment 约 42,796）、`pathnodes` 约 `575`、`gametype` 为 `{'dom_flags': 3, 'koth_zones': 3}`。
  2. 打开 `build/art/preview_baked_high.png`、`preview_baked_ground.png`、`preview_baked_container.png` 确认烘焙阴影平滑无碎块、草木无死黑。
  3. 确认 `geo/map_gfx.glb` 中 `COLOR_0` 非全白（`reexport_glb.py` 与 `export_glb()` 已设 `export_vertex_color="NAME", export_vertex_color_name="Color"`）。

---

### 步骤 4：天空压暗、小地图旋转、加载图微调与反射探针立方体贴图

这一步对渲染产物做后期修正，并放入反射探针立方体贴图 `cubem1.dds`（[`link_map.py`](../tools/MapPort/work/shipment/tools/link_map.py) 强制要求 `build/art/cubem1.dds` 存在）。

**可运行命令**：

```powershell
# 4a：天空太阳方向软膝压暗（防直视太阳过曝；可通过 SKY_KNEE/SKY_SLOPE/SKY_DIM/SKY_CONE_DEG 微调）
& "$env:BO2_BLENDER" -b --python tools/MapPort/work/shipment/tools/sky_tonemap.py

# 4b：小地图逆时针旋转 90° 以对齐实际方位（MINIMAP_ROT90 默认 1）
& "$env:BO2_BLENDER" -b --python tools/MapPort/work/shipment/tools/minimap_rotate.py

# 4c（可选）：仅重渲加载图
& "$env:BO2_BLENDER" -b tools/MapPort/work/shipment/geo/mp_shipment.blend `
  --python tools/MapPort/work/shipment/tools/redo_loadscreen.py

# 4d：从用户自有 BO2 mp_nuketown_2020.ff 提取原版室外反射探针 17 立方体 DDS 作为 cubem1.dds
& "$env:BO2_OAT_341\Unlinker.exe" --no-color --include-assets image `
  -o tools/MapPort/work/shipment/scratch/probe_dump `
  --search-path "$env:BO2_GAME\zone\all" `
  "$env:BO2_GAME\zone\all\mp_nuketown_2020.ff"
Copy-Item `
  tools/MapPort/work/shipment/scratch/probe_dump/images/_reflection_probe17.dds `
  tools/MapPort/work/shipment/build/art/cubem1.dds
```

- **输入**：`build/art/sky_*.png`、`build/art/minimap_raw.png`、`geo/mp_shipment.blend`、`<BO2_GAME>/zone/all/mp_nuketown_2020.ff`。
- **输出**：更新后的 `build/art/shp_sky_*.dds`、`build/art/compass_map_mp_shipment.dds`、`build/art/loadscreen_mp_shipment.dds`、`build/art/cubem1.dds`（128×128 DXT5 立方体贴图，8 mip）。
- **验证方法**：
  - `sky_tonemap.py` 终端打印 6 个面的 `max Y` 下降；
  - `minimap_rotate.py` 打印 `compass dds rewritten, rot90 k = 1`；
  - 确认 `tools/MapPort/work/shipment/build/art/cubem1.dds` 存在（约 131 KB）。

---

### 步骤 5：校验脚本并运行 `link_map.py` 编译地图 zone 与 Mod 外壳

[`link_map.py`](../tools/MapPort/work/shipment/tools/link_map.py) 负责：修正 GLB（`COLOR_0` 转 float VEC4、太阳强度设为 `1.0`、对集装箱外门做半径 `48` 的空间中值滤波）、对 `map_col.glb` 的 `terrain` 做非共面尖边微拆 `0.1"`（彻底消除幽灵四面体）、按 `SHADOW_RECV=1 SHADOW_MODE=wpc` 切到 `wpc_lit_sm_r0c0_73z9fq5w` 并保留地面混合层为 lit、调用 `OAT_BSP_2.0/Linker.exe` 编译 `mp_shipment.ff`（加载 `mp_studio.ff` + `mp_raid.ff` + `common_mp.ff` 并附带 K9 军犬 5 行资产）、执行 `Unlinker --list` 与二进制 `clipMap` / `MapEnts` 自动校验、最后调用主线 `BO2_OAT_341/Linker.exe` 编译外壳 `mod.ff` 并打包 `mod.iwd` 与 `mod.json`。

**可运行命令**：

```powershell
# 5a：GSC 静态语法校验（注释只用 ASCII）
python -I tools/gsc_check.py tools/MapPort/work/shipment/scripts/maps/mp/mp_shipment.gsc

# 5b：编译 mp_shipment.ff + mod.ff + mod.iwd + mod.json（v0.11 定稿参数）
$env:SHADOW_RECV = "1"
$env:SHADOW_MODE = "wpc"
$env:LINK_OUT = "tools/MapPort/work/shipment/dist_final"
python -I tools/MapPort/work/shipment/tools/link_map.py
```

- **输入**：
  - `geo/map_gfx.glb`、`geo/map_col.glb`
  - `build/zone_raw/mp_shipment/{materials,images}`、`build/art/*.dds`（含 `cubem1.dds`）
  - `templates/{unlit,unlit_alphatest,unlit_blend,compass,loadscreen}.json`
  - `scripts/maps/mp/mp_shipment*.gsc`、`scripts/clientscripts/mp/mp_shipment*.csc`、`scripts/vision/mp_shipment.vision`
  - `<BO2_GAME>/zone/all/{mp_studio,mp_raid,common_mp,patch_mp}.ff`
- **输出**（位于 `LINK_OUT`，此处为 `tools/MapPort/work/shipment/dist_final/`）：
  - `mp_shipment.ff`（约 26.6 MB，**注意：此时尚为占位光照网格，须经步骤 6 补丁后再安装**）
  - `mod.ff`（约 2.9 KB，含 `vision/mp_shipment.vision`、`compass_map_mp_shipment`、`loadscreen_mp_shipment`、`image,cubem1`）
  - `mod.iwd`（约 37.1 MB，ZIP_STORED，含 180 张世界贴图 + 6 张天空 + 小地图 + 加载图 + `cubem1.iwi` = 189 张）
  - `mod.json`
  - 日志：`tools/MapPort/work/shipment/link/{link.log,unlinker_list.txt,modshell.log,modshell_list.txt}`
- **验证方法**：
  1. 进程退出码为 `0`（`link.log` 中固定的 6–7 条 `Missing asset ... d3dbsp` 查找提示属正常现象，可忽略）。
  2. 核对终端自动断言输出：
     - `clipMap verify`: `verts < 65535`、`max_thick <= 0.1`、`max_vol <= 300`、`submodels=5`、`pathnodes=575`；
     - `mapents verify`: `937 ents, 0 broken targets, dog_nodes=(spawn=8, exit=8)`；
     - `mod.ff`: 含 `compass_map_mp_shipment`、`loadscreen_mp_shipment`、`vision/mp_shipment.vision`，且 `link/modshell_list.txt` 含 `image, cubem1`。

---

### 步骤 6：光照网格烘焙、太阳阴影/反射探针二进制补丁与独立校验

OAT BSP 2.0 写出的 `mp_shipment.ff` 存在三个渲染缺陷：① `GfxLightGrid` 是全白占位数据；② 全部 `GfxSurface.flags` 为 0（无任何世界面投入太阳阴影贴图）；③ 反射探针引用 `,$black`（导致黄金/钻石迷彩全黑）。本步骤调用 [`lightgrid_bake.py`](../tools/MapPort/work/shipment/tools/lightgrid_bake.py)、[`lightgrid_patch.py`](../tools/MapPort/work/shipment/tools/lightgrid_patch.py)（基于 [`t6ff.py`](../tools/CharForge/t6ff.py) 无损解包/重打包）和 [`lightgrid_verify.py`](../tools/MapPort/work/shipment/tools/lightgrid_verify.py) 一次性修补并校验。

> **重要**：每次重新运行 `link_map.py` 都会重新生成占位版 `mp_shipment.ff`，因此**每次重新链接后都必须重跑步骤 6b 与 6c**；只要碰撞未变，步骤 6a 产出的 `lg/cells.bin` 可直接复用。

**可运行命令**：

```powershell
New-Item -ItemType Directory -Force tools/MapPort/work/shipment/lg | Out-Null

# 6a：对 map_col.glb 做 BVH 射线烘焙 64x64x20 光照网格（碰撞不变时可复用 lg/cells.bin）
& "$env:BO2_BLENDER" -b --python tools/MapPort/work/shipment/tools/lightgrid_bake.py -- `
  tools/MapPort/work/shipment/geo/map_col.glb `
  tools/MapPort/work/shipment/lg/cells.bin

# 6b：原地重写 GfxLightGrid + GfxWorld.shadowGeom + GfxSurface.flags bit0 + 反射探针 ,cubem1 & SH
# 可选环境变量：LG_AMB_MIN (默认 0.08), LG_AMB_MAX (默认 0.50), REFL_SH_SCALE (默认 0.2), REFL_SRC (stock|synthetic)
python -I tools/MapPort/work/shipment/tools/lightgrid_patch.py `
  tools/MapPort/work/shipment/dist_final/mp_shipment.ff `
  tools/MapPort/work/shipment/lg/cells.bin `
  tools/MapPort/work/shipment/lg/mp_shipment_final.ff

# 6c：按 t6mp.exe 0x75b4b0 引擎查找算法独立回读校验
python -I tools/MapPort/work/shipment/tools/lightgrid_verify.py `
  tools/MapPort/work/shipment/lg/mp_shipment_final.ff `
  tools/MapPort/work/shipment/dist_final/mp_shipment.ff `
  tools/MapPort/work/shipment/lg/cells.bin
```

- **输入**：`geo/map_col.glb`、`dist_final/mp_shipment.ff`、[`tools/MapPort/work/shipment/tools/refl_probe_stock.json`](../tools/MapPort/work/shipment/tools/refl_probe_stock.json)（与 `lightgrid_patch.py` 同目录）。
- **输出**：`tools/MapPort/work/shipment/lg/cells.bin`（245,760 B）、`tools/MapPort/work/shipment/lg/mp_shipment_final.ff`（最终可安装的地图 `.ff`）。
- **验证方法**：核对 `lightgrid_verify.py` 输出必须同时满足：
  - `bytes changed outside the light grid arrays / counts: 0`
  - `mismatches vs cells.bin: 0 of 4000`
  - `GfxSurface.flags: lit range all 1: True, rest all 0: True`
  - `reflection probe name ok`
  - `outside lattice (expect None): [None, None, None, None]`

---

### 步骤 7：安装到 Plutonium r5369（LAN 模式）与局内实测

> **安装铁律**
> 1. 替换已加载过的 `.ff` 前，**必须先完全关闭游戏与 Plutonium 进程**。
> 2. **永远不要删除整个 `mods/mp_shipment/` 文件夹**（防止误删日志或遗留数据），只归档/替换 4 个构建文件。
> 3. 如果本次构建改变了 `node_pathnode` 数量，**必须移走旧的 `.paths` 文件**，否则进图报 `Path node count mismatch in bsp file`。

**可运行命令**：

```powershell
# 7a：确认游戏与 Plutonium 已完全关闭（输出必须为空）
Get-Process | Where-Object { $_.ProcessName -match 'plutonium|^t6' }

# 7b：安装 4 个最终文件（mp_shipment.ff 取步骤 6b 补丁后的版本）
$modDir = Join-Path $env:BO2_R5369 "storage\t6\mods\mp_shipment"
New-Item -ItemType Directory -Force $modDir | Out-Null
Copy-Item tools/MapPort/work/shipment/lg/mp_shipment_final.ff (Join-Path $modDir "mp_shipment.ff")
Copy-Item tools/MapPort/work/shipment/dist_final/mod.ff       (Join-Path $modDir "mod.ff")
Copy-Item tools/MapPort/work/shipment/dist_final/mod.iwd      (Join-Path $modDir "mod.iwd")
Copy-Item tools/MapPort/work/shipment/dist_final/mod.json     (Join-Path $modDir "mod.json")

# 7c（首次安装或寻路点数量变更时）：移除旧 .paths 缓存
$pathsFile = Join-Path $env:BO2_R5369 "storage\t6\raw\maps\mp\mp_shipment.d3dbsp.paths"
if (Test-Path $pathsFile) { Remove-Item $pathsFile }
```

- **输入**：`lg/mp_shipment_final.ff` 与 `dist_final/{mod.ff,mod.iwd,mod.json}`。
- **输出**：`<BO2_R5369>/storage/t6/mods/mp_shipment/{mp_shipment.ff,mod.ff,mod.iwd,mod.json}`。
- **验证方法（局内实测步骤）**：
  1. 以 **LAN 模式**启动 Plutonium r5369 → 进入多人模式 → Mods 菜单加载 `mp_shipment`。
  2. 打开控制台，首次进图或删除旧 `.paths` 后**在 `map` 之前**执行：
     ```text
     set g_connectpaths 1
     set bot_enemies 5
     set bot_friends 4
     set bot_difficulty 1
     map mp_shipment
     ```
  3. 局内逐项验收：
     - **基础加载**：加载图与小地图方向正常，无棋盘格贴图，出生视角水平不朝天；
     - **碰撞与翻越**：5 个可进集装箱与两座红通道均可穿行，东北场地上空无空气墙，黄/绿废车与矮箱可正常攀爬，无法翻出外围铁丝网；
     - **光照与阴影**：地板可见角色/武器实时太阳阴影，进入集装箱内部或背光侧人物正常变暗，集装箱门面无斜向条纹，黄金/钻石迷彩不再发黑；
     - **寻路与日志**：人机正常移动、交火；查看 `<BO2_R5369>/storage/t6/main/console_mp.log` 确认出现 `Connecting paths...`，且已生成 `<BO2_R5369>/storage/t6/raw/maps/mp/mp_shipment.d3dbsp.paths`；
     - **连杀与模式**：切换据点（`g_gametype dom`）与热点（`g_gametype koth`）验证目标点；测试护卫无人机、龙炎无人机、地狱风暴、疣猪与 K9 军犬。

---

## 4. 实测踩坑与技术结论

以下每条均为实际开发与逆向中遇到的真实问题。

### 4.1 Plutonium r4047 运行自建地图闪退
- **现象**：Plutonium r4047 加载自定义 BSP 地图（如 `zm_ShepsNacht`）时能识别未签名 `.ff` 并显示载入图，但进入关卡瞬间访问违例崩溃，无 crashdump。
- **原因**：OAT BSP 2.0 写出的 `GameWorldMp` 为 `nodeCount = 0`，路径节点全在 `MapEnts` 中；r4047 缺少 `r5140+` 的 `pathData`/`G_ConnectPaths` 补丁，初始化 `DYNAMICPATH` 实体时 `sub_5ffb30`（`t6zm.exe 0x005FFD13`）读到 ASCII 字符串 `"pathnode"`（`totalLinkCount = 0x6170 "pa"`、`Links = 0x65646F6E "node"`）解引用崩溃。r5369 的 `sub_12c04400` 接管 `.paths` 读写，无 `.paths` 时主动清零全部节点连线字段。
- **证据或验证方法**：崩溃寄存器日志 + 静态反编译 `t6zm.exe` 与对比 r4047/r5369 引导器（见 [`F_plutonium_r5369_vs_r4047.md`](../tools/MapPort/research/F_plutonium_r5369_vs_r4047.md) 与 [`REVERSE_ENGINEERING.md`](REVERSE_ENGINEERING.md) §4）。*注：r4047 为何未先触发 `sub_6c1ba0` 的 128 动态节点 `Com_Error` 缺少进程转储，标为 **`evidence missing`**。*
- **实测结果**：2026-12-04 实测 r4047 必崩；同日切换官方 r5369 LAN 模式后 `zm_ShepsNacht`、`mp_test`、`mp_mapport_box`、`mp_shipment` 全部正常加载运行。

### 4.2 ZoneTool IW5 `ver=2000` zstd 地图无法被 OAT / GrayWolf 直接读取
- **现象**：直接把 MW3 usermap 的 `mp_shipment.ff` 喂给 OAT `Unlinker.exe` 报 `Could not create factory for zone`；解压 zstd 重包为 `ver=1` 后，OAT 报 `Zone tried to reference invalid block 11`，GrayWolf 报 `(not walked to its end)`。
- **原因**：ZoneTool 存在 4 处非标准序列化差异：① 外壳为 `ver=2000` + zstd 帧；② `techset`（41 个）、`fx_map`（1 个）、`com_map`（1 个）结构头被 64 字节密钥异或混淆；③ `phys_collmap.geoms`、`col_map_mp.staticModelList`、`FxElemDef.visuals` 共 18 处留有 ZoneTool 进程堆地址 `0x5xxxxxxx` 而非 `-1`；④ 末尾 `rawfile` 未 zlib 压缩（`compressedLen=0`）。
- **证据或验证方法**：逐字节走查 `iw5x86` profile 并用 [`convert_zone.py`](../tools/MapPort/work/shipment/tools/convert_zone.py) 转换后执行 `Unlinker --list` 与 GrayWolf `disk-export`（详见 [`S_zonetool_iw5_format.md`](../tools/MapPort/research/S_zonetool_iw5_format.md)）。
- **实测结果**：2026-12-04 转换后 `Unlinker --list` 0 errors 完整列出 2,085/2,085 资产，GrayWolf `1/1 zones read to their end` 完整导出几何与实体。

### 4.3 Linker 拒收 ubyte `COLOR_0` 且 Blender 默认导出丢弃烘焙顶点色
- **现象**：① OAT BSP Linker 报 `Accessor for COLOR_0 has unsupported component type 5121`；② v0.2–v0.4 烘焙了数轮但游戏内始终没有出现烘焙阴影。
- **原因**：Blender glTF 导出器默认把 `COLOR_0` 写成归一化 `ubyte`（5121），且默认参数 `export_vertex_color="MATERIAL"` 只导出着色器节点显式引用的顶点色，导致 `map_gfx.glb` 中 247 万个顶点 `COLOR_0` 全为 `1.0`。
- **证据或验证方法**：读 LJW `BSPCreator.cpp` 确认只收 `FLOAT VEC3/VEC4`；修改 [`build_shipment_scene.py`](../tools/MapPort/work/shipment/tools/build_shipment_scene.py) 为 `export_vertex_color="NAME", export_vertex_color_name="Color"`，[`link_map.py`](../tools/MapPort/work/shipment/tools/link_map.py) `glb_fix()` 转为 `5126` float VEC4；离线检查 `COLOR_0` 分位数（1/10/50/90/99% 从全 `1.0` 变为 `0.119 / 0.119 / 0.37 / 0.991 / 1.0`）。
- **实测结果**：2026-12-04 v0.5 进游戏实测烘焙阴影首次生效。

### 4.4 无头 Blender 打开非活跃源场景导致 39.37× 缩放错误
- **现象**：在无头 Blender（`-b`）打开保存的 `.blend` 重建碰撞时，源场景物体尺寸异常（丢失 GrayWolf 根节点的米→英寸变换）。
- **原因**：`blender -b` 载入文件时不会自动评估非活跃场景的依赖图，父子对象的 `matrix_world` 保持单位阵，导致 `cod_to_gltf` 根变换丢失。
- **证据或验证方法**：检查 `run_v02.py` 与 `build_shipment_scene.py::src_scene()`，在读取 `matrix_world` 前对所有场景调用 `sc.view_layers[0].update()` 并验证导出边界框尺寸。
- **实测结果**：2026-12-04 v0.7 实测碰撞与尺度完全正常。

### 4.5 东北半图头顶斜向空气墙（644 个幽灵四面体）
- **现象**：整张图沿西北—东南对角线分割，东北半区头顶存在一面略微倾斜的隐形空气墙（只能蹲着走），但 GSC `playerphysicstrace` 网格扫描（`colscan()`）与 `map_col.glb` 静态检查均未发现该区域有几何体。
- **原因**：T6 引擎把每个 `CollisionPartition` 视为其 `uinds` 顶点的 **3D 凸包**；LJW OAT BSP 2.0 合并共边 `terrain` 三角形时**不检查共面性**，将外围墙体（`shp/me_cinderblock_wall2`）的 90° 拐角合并成了 644 个巨型斜顶四面体（最大 `part[13290]` 体积达 7,558 万立方英寸，斜穿半张场地 `z=216..272`）。
- **证据或验证方法**：
  1. 用 [`build_airwall_bisect.py`](../tools/MapPort/work/shipment/tools/build_airwall_bisect.py) 做 4 组二分包（`t1` 修 `triEdgeIsWalkable=0xFF` 与 brush `fabs(dist)` 仍未修好；`t2` 0 brush 仍有墙；`t3` 仅 2 三角平地 terrain 空气墙消失）锁定问题在 `terrain`；
  2. 离线解析 `clipMap` 定位 644 个 4 顶点非共面分区；
  3. [`link_map.py`](../tools/MapPort/work/shipment/tools/link_map.py) `split_terrain_sharp_edges()` 对 `dot < 0.999999` 的硬边沿组内切向微拆 `0.1"`，`verify_clipmap()` 离线断言 `vertCount < 65535`、`max_thick <= 0.1"`（实测 `0.04784"`）、`max_vol <= 300`（实测 `240.56`）。
- **实测结果**：2026-12-04 `mp_shipment_t5` 与 v0.6 局内实测头顶空气墙彻底消失。

### 4.6 可进集装箱门口被挡、红通道被堵、废车无法翻越
- **现象**：① v0.1 5 个可进集装箱门口像有隐形门板；② v0.2 重构为 5 块 brush 后，南北两座两头通红集装箱一端仍被堵死；③ 西南黄车与东南绿车无法翻越。
- **原因**：① 集装箱 `terrain` 碰撞触发 Linker 凸包合并（同 4.5）；② `find_containers()` 未检查是否存在 `interiordoor`，误把两头通红集装箱判成单头封闭并生成 17 块 `*_end*` 实心 brush；③ 黄车坐落土包上 OBB 顶高达 `z=277`（高度 `87 > 80`），超出了自动生成 `mantle_on` 的区间 `MANTLE_H=(16, 80)`。
- **证据或验证方法**：`t2`（0 brush）实测红通道打通、解析 `clipMap` 定位 17 块 `contbrush_01_end*` / `contbrush_06_end*`；在 `build_shipment_scene.py` 改为仅检测到 `interiordoor` 才封端，钳制黄车 `z<=252`、绿车 `z<=248` 并为黄车补 `mantle_on`。
- **实测结果**：2026-12-04 `t5` 与 v0.6 局内实测集装箱进出、红通道贯通、两车翻越全部通过。

### 4.7 地面三角形碎块明暗与草地死黑
- **现象**：v0.5 地面出现明显三角形色块，低矮草丛局部死黑（`COLOR_0` 1% 分位跌到 `0.119`，低于下限 `FLOOR=0.34`）。
- **原因**：① `MeshAcc` 导出未焊接顶点，细分时产生 T 型缝，且草丛开启了投影导致相邻三角各采不同阴影；② `NO_DENSIFY` 正则误匹配了地面材质 `ch_grass_02`；③ `apply_light()` 零光色度除法将 `FLOOR=0.34` 误压成 `0.119`。
- **证据或验证方法**：[`light_shipment.py`](../tools/MapPort/work/shipment/tools/light_shipment.py) 在细分前按 `0.02"` 焊接顶点、`EDGE_IN` 加密至 `28`、关低矮草丛投影、烘焙后按法线夹角 `< 45°` 平滑均值，修复色度除法后校验 `COLOR_0` 1% 分位恢复至 `0.328` 并目测 `preview_baked_ground.png`。
- **实测结果**：2026-12-04 v0.6 局内实测阴影过渡顺滑、草地暗部自然。

### 4.8 人机出生朝天、站桩不动与 `Path node count mismatch`
- **现象**：① 玩家和人机出生视角垂直朝天；② 加人机后完全不移动、不转头；③ 修改碰撞重编后进图报 `Path node count mismatch in bsp file`。
- **原因**：① OAT BSP Linker 对内置 `spawnpoint` 属性恒写 `angles "270 0 0"`（pitch 270° 朝天）；② r5369 仅在进图 `G_InitGame` 时根据 `g_connectpaths 1` 生成 `.paths`，进图后再设无效，无路径时人机连 `getvisiblenode` 都无法执行；③ 旧 `.paths` 记录了旧路点数，与新版 `.ff` 冲突。
- **证据或验证方法**：检查 `Unlinker` 解出的 `mapents` 角度、检查 `console_mp.log` 是否有 `Connecting paths...` 及 `raw/maps/mp/<map>.d3dbsp.paths`；改用显式模式出生点 classname（见 `SPAWN_MAP`），回读角度变为 `0 <yaw> 0`。
- **实测结果**：2026-12-04 里程碑 1b v0.3 与 Shipment v0.2/v0.6/v0.7 均实测通过。

### 4.9 动态角色/武器/连杀亮度恒定不受地图光影响（占位 `GfxLightGrid`）
- **现象**：v0.8 以前所有动态实体（人物、第一人称枪模、直升机、军犬、哨戒机枪）在阳光下与集装箱内部亮度完全一致。
- **原因**：OAT BSP 2.0 写出占位 `GfxLightGrid`（`rowDataStart` 全 0、60,000 条相同 entry、4,096 条最亮白色 `colors`），且其二进制编码与 T6 引擎真实结构不一致。
- **证据或验证方法**：逆向 `t6mp.exe` 采样链 `0x0075BB80 → 0x0075B860 → 0x0075B4B0` 确认真实格式（4 字节单位 `rowDataStart`、`0xFFFF` 空行、RLE 编码与 `visibility` 太阳可见度），使用 [`lightgrid_verify.py`](../tools/MapPort/work/shipment/tools/lightgrid_verify.py) 独立回读验证 4,000 个随机点 0 差异。
- **实测结果**：2026-12-05 v0.9-lg 局内实测动态实体出现正常地图明暗变化。

### 4.10 背光纯黑 / 地板无影子 / 室内人物不进太阳阴影
- **现象**：多轮光照方案先后出现不同缺陷：① v0.2–v0.3（`mc_lit_sm_r0c0`）背光面与远楼纯黑；② v0.4–v0.8（`wpc_unlit`）亮度正常但动态实体不在世界上投射影子；③ v0.9-shadow1/2（`mc_sw4_3d_phong_bakedlighting`）有影子但世界材质变灰蓝；④ v0.9-shadow4（`wpc_lit_sm_r0c0`）世界颜色正常但地板没影子、人物在集装箱后仍全亮；⑤ v0.9-shadow5 填充 `GfxWorld.shadowGeom` 后地板影子恢复，但人物在遮挡后依然全亮。
- **原因**：
  - `mc_lit`（lprobe）从逐模型光照坐标取环境光与远处太阳可见度，静态世界面拿不到而归 0；
  - `wpc_unlit` 像素着色器根本不采样太阳阴影贴图；
  - 地面 24 个混合层（`wpc_lit_sm_b0c0`）被错改成 unlit 盖在地板上遮住了阴影；
  - 逆向 `t6mp.exe 0x0076E800`（`r_add_bsp_sun`）`→ 0x0076E5A0` 与 `0x00751D80` 确认：太阳阴影投射开关为 `castsSunShadow[i] = (material.gameFlags & 0x40) && (GfxSurface.flags & 0x01)`，而 **`shadowGeom[]` 仅用于聚光灯，不用于太阳**。Linker 将全部 233 个 `GfxSurface.flags` 写为 0，故没有任何世界面进入太阳阴影贴图；
  - *注：`mc_sw4_3d_phong_bakedlighting`（shadow1/2）导致世界材质发灰蓝的精确着色器根因未继续逆向证实，标为 **`evidence missing`**（已弃用该方案）。*
- **证据或验证方法**：反编译 `t6mp.exe 0x00751D80` / `0x0076E800` + `lightgrid_patch.py::fix_surface_flags()` 仅对 `[litSurfsBegin, litSurfsEnd)` 置 `GfxSurface.flags` bit0（不置天空盒，避免全图发黑）+ `link_map.py` 在 `SHADOW_MODE=wpc` 保留混合层为 lit。
- **实测结果**：2026-12-05 v0.9-shadow6 局内实测通过（世界不死黑、地板实时阴影正常、人物进入遮挡后正常变暗）。

### 4.11 集装箱门面出现斜向阴影条纹
- **现象**：开启实时太阳阴影后，集装箱外门面出现一道道斜向阴影条纹。
- **原因**：并非实时太阳阴影所致。逐级关闭铰链/锁杆/门板/门框 trim 的 `CASTS_SHADOW`（v0.9-shadow7/8/9）后条纹仍在；检查烘焙顶点色数据发现每扇门仅约 120 个顶点（总计 ~3,785 顶点），Cycles 烘焙时门上细小锁杆阴影被低面数三角形插值拉成宽斜带，且 `wpc_lit` 技术集会将其放大。
- **证据或验证方法**：zone 逐字节对比确认 shadow7→8 仅改了 5 个材质的 `gameFlags`（`0x52 → 0x12`）排除实时阴影；读取 `map_gfx.glb` 蓝门 `COLOR_0` 亮度范围 `0.33..1.00`；在 [`link_map.py`](../tools/MapPort/work/shipment/tools/link_map.py) 中用 `FLATTEN_MATS` + 半径 `48` 空间中值滤波抹平细条纹。
- **实测结果**：2026-12-05 v0.9-shadow11 局内实测门面阴影自然，用户确认通过。

### 4.12 护卫无人机贴地飞行 & 疣猪攻击机扫射间隔过短
- **现象**：v0.7 实测护卫无人机只飞在约 1 个集装箱高度，疣猪攻击机两轮扫射几乎无缝衔接。
- **原因**：v0.7 将 `heli_height_lock` 盒底延伸到了地面（`Z∈[-100, 950]`），使 `getheliheightlockheight()` 被拉低；疣猪 20 节点航线外环偏小导致折返过快。
- **证据或验证方法**：对照原版 `mp_studio.ff` `cmodel[73]` 将 [`killstreak_ents.py`](../tools/MapPort/work/shipment/tools/killstreak_ents.py) 的 `heli_height_lock` 改为悬空高空薄板（`origin=(0, 68, 920)`，世界 `Z∈[880, 960]`）；将 `_warthog_nodes()` 扩为 23 节点 `±22,800` 大闭环（`speed="240"`，半圈折返约 11.5–11.7 秒）。
- **实测结果**：2026-12-05 v0.8 局内实测护卫无人机高度、龙炎无人机放置、疣猪扫射间隔与隐身直升机全部通过。

### 4.13 黄金 / 钻石迷彩在自建地图中变黑
- **现象**：在 `mp_shipment`（含合并版 `mp_weaponforge`）中装备黄金或钻石迷彩，金属反射部位呈纯黑。
- **原因**：反汇编迷彩像素着色器（`mc_sw4_3d_weapon_camo` / `_sparkles`）确认其从 `t15` 采样世界反射探针 `TextureCube` 并乘进整个反射项；OAT BSP Linker 写的探针引用是 `,$black`（1×1 二维图，引擎无内置立方体默认图）导致采样恒为 0。后续换用原版 `mp_nuketown_2020` 探针 17（v4）时因迷彩顶点着色器按 `gridSH / max(reflectionSH, 0.1)` 缩放，而原版探针 SH 在 HDR `3..5` 量纲、本图光网格在 `0.1..0.5` 量纲，导致比值仅 `~0.06`（偏暗金）。
- **证据或验证方法**：着色器反汇编 + `lightgrid_patch.py::fix_reflection_probe()` 将 `,$black\0` 原地改为 `,cubem1\0`，把 `cubem1` 打进 `mod.ff` + `mod.iwd`（引擎按已加载 `.ff` 全名查找，仅放 `.iwd` 无效），并在 v5 仅将原版探针 17 的 `SH0.xyz` 乘 `REFL_SH_SCALE=0.2`。
- **实测结果**：2026-12-06 局内实测 v1 证实黑金消除且 OAT 写出的 `mapType=0` 可被引擎当立方体使用；v2/v3/v4 均有局内实测反馈；**最终调参版 v5（`REFL_SH_SCALE=0.2`）仅完成离线构建与安装，局内实测结果 `evidence missing`**（若实测偏暗或偏亮，仅需调整 `REFL_SH_SCALE` 重跑 `lightgrid_patch.py` 覆盖 `.ff`，无需重新链接）。

### 4.14 BSP 世界几何不显示弹孔
- **现象**：子弹击中自建地图的世界墙面与地面有命中粒子特效，但无弹孔贴花（击中 `xmodel` 如靶子/书架时有弹孔）。
- **原因**：推测 OAT BSP 2.0 编译器在构建 `GfxWorld` 时省略了世界几何弹孔相关字段（如 `cell` / `aabbTree` 标记），**精确缺失字段与引擎检查地址 `evidence missing`**。
- **证据或验证方法**：对比 OAT BSP 2.0 自带官方示例图 `mp_test` 与自建 `mp_mapport_box`，两者世界几何均无弹孔，且 `console_mp.log` 无相关报错、碰撞材质未设 `nomarks`。
- **实测结果**：2026-12-04 实测确认属 BSP 编译器共性限制，暂缓处理。

---

## 5. 与 WeaponForge 合并使用

Plutonium 同一时间只能加载一个 Mod（`fs_game`）。为了让自建地图与 WeaponForge 的武器、人物、迷彩包同时可用，WeaponForge（[`tools/WeaponForge/DEV_NOTES.md`](../tools/WeaponForge/DEV_NOTES.md) §5.1）已内置地图 Mod 合并支持：

1. **先完成独立地图构建与安装**：确保 `<BO2_MODS>/mp_shipment/`（r5369 侧通过 junction 共享或位于 `<BO2_R5369>/storage/t6/mods/mp_shipment/`）下已有完整的 4 个文件：`mp_shipment.ff`（**必须是步骤 6b 补丁后的版本**）、`mod.ff`、`mod.iwd`、`mod.json`。
2. **在 WeaponForge 启用合并**：
   - 图形界面：打开 WeaponForge →「模组管理」页 → 勾选 `mp_shipment` → 点击「安装到游戏」；
   - 或命令行无头构建：在 `tools/WeaponForge/profile.json` 的 `"merge_mods"` 数组中添加 `"mp_shipment"`，关闭游戏后运行：
     ```powershell
     python -I -X utf8 tools/WeaponForge/rebuild_cli.py
     ```
     （需安装 `Pillow` 的 Python；`-X utf8` 防止重定向日志时特殊符号触发 GBK 编码错误。）
3. **合并机制**：
   - `mp_shipment/mod.ff` 里的 `vision/mp_shipment.vision`、`compass_map_mp_shipment`、`loadscreen_mp_shipment`、`image,cubem1` 按常规资产合并进 `mp_weaponforge/mod.ff`；
   - `forge_core._install_map_zones()` 自动将除 `mod.ff` 外的地图 zone（`mp_shipment.ff`）复制到 `mp_weaponforge/` 并登记在 `wf_mapzones.json`（卸载/重装时自动清理）；
   - 自动将 `mp_shipment/mod.iwd` 中地图世界独有的贴图（含 `cubem1.iwi`，Linker 不会为未在 `mod.ff` 引用的世界贴图写出像素）追加进 `mp_weaponforge/mod.iwd`。
4. **后续快速更新地图**：如果后续仅调整了光照网格或反射探针 SH（只变了 `mp_shipment.ff`，未改动 `mod.ff` 或 `mod.iwd`），关闭游戏后直接覆盖 `mp_weaponforge/mp_shipment.ff` 即可，无需重跑整个 WeaponForge 构建。
5. **大包资产池说明**：r5369 已原生扩大 `image`、`material`、`XAssetEntry` 池，但合并大量自定义武器时仍需启用 LAN 离线插件 `poolexpand_wt` 搬迁 3 张 `[256]` 武器去重表（详见 [`R5369_MIGRATION.md`](R5369_MIGRATION.md) 与 [`plugins/PoolExpand/r5369_plugin/README.md`](../plugins/PoolExpand/r5369_plugin/README.md)）。
6. **实测状态**：2026-12-06 局内实测确认加载合并后的 `mp_weaponforge` 可以正常 `map mp_shipment` 游玩（详见 [`docs/CHANGELOG.md`](CHANGELOG.md)）。

---

## 6. 移植另一张地图需要修改哪些地方

`tools/MapPort/work/shipment/tools/` 的脚本针对 Shipment 做了不少专用处理。移植另一张 MW3 地图（例如原版 `mp_dome`、`mp_alpha`、`mp_hardhat`，**避开与 BO2 Standoff 重名的 `mp_village`**）时，建议复制一份新工作目录 `tools/MapPort/work/<map>/`，按以下清单逐项改造：

| 改造模块 | 对应脚本 | 需要修改的内容 |
|---|---|---|
| **1. 源地图读取** | `convert_zone.py` / GrayWolf | 原版 MW3 `zone/<lang>/mp_<map>.ff` 跳过 `convert_zone.py`，直接由 GrayWolf 导出。若目标是另一张 ZoneTool `ver=2000` usermap，`convert_zone.py` 中 `com_map` 异或密钥仅对 Shipment 校验过，需按 [`S_zonetool_iw5_format.md`](../tools/MapPort/research/S_zonetool_iw5_format.md) 核对/补充。 |
| **2. 地图名与命名空间** | 全部脚本、`scripts/` | 替换 `MAP = "mp_shipment"`、材质目录 `shp/`、贴图前缀 `shp_`、地图脚本 `maps/mp/<map>.gsc` 及 `vision/<map>.vision`；`mp_<map>.gsc` 里的 `compassmaxrange` 按新图尺寸调整。 |
| **3. 材质与贴图规则** | `build_textures.py` | 原版 MW3 地图不需要 `IW5_USERMAP_IWD`（全在 `main/iw_*.iwd`）；按新图材质名补充 `SURFACE_RULES`（脚步/弹着材质类型）与 `classify_material()` 中未覆盖的 `techset`。 |
| **4. 碰撞与模型过滤** | `build_shipment_scene.py` | ① 更新 `NOCOL_MODEL` / `NOCOL_WORLD` 正则（过滤新图远景/植被/装饰）；<br>② 移除 Shipment 专用的 `find_containers()` / `container_brushes()` 与黄/绿车高度钳制逻辑；<br>③ 若世界 `terrain` 超出 `65,535` 三角形硬上限，须将部分建筑改用简化的 `brush` 凸包或删减非游玩区碰撞；<br>④ 原版 MW3 地图（如 `mp_dome` 自带 511 个原生 `node_*`）可直接翻译 `.map_ents` 原生路点而不必全靠洪泛，总数建议控制在 `<= 1,200`（实测超 ~3,300 会卡在 `awaiting challenge`，详见 [`E_bot_navigation.md`](../tools/MapPort/research/E_bot_navigation.md)）。 |
| **5. 光照、天空与机位** | `light_shipment.py`、`run_v02.py`、`sky_tonemap.py` | 更新 `SUN_ELEV` / `SUN_AZ`（读取新图 `worldspawn` 的 `sundirection`）、`PLAY` 游玩区半径、`EDGE_IN` / `EDGE_OUT` 细分密度、`NO_DENSIFY` / `FOLIAGE_CARD` / `GRASS_CARD` 植被正则、`LOAD_EYE` / `LOAD_TARGET` 加载图相机坐标；清空 `link_map.py` 中 Shipment 专用的 `FLATTEN_MATS`（仅在新图出现低面数烘焙斜条纹时按需填入）。 |
| **6. 外围空气墙、连杀与模式实体** | `killstreak_ents.py`、`gametype_ents.py`、`link_map.py` | 重测新图边界更新 `YARD_X0..Y1`、`OUTER_X0..Y1`、`CLIP_Z0..Z1`；调整 `heli_height_lock` 悬空板、`air_support_height` / `qrdrone_height` / `remote_mortar_height` 与直升机/疣猪航线（保证在天空盒内）；重定 `DOM_FLAGS`、`KOTH_ZONES` 坐标（如需 CTF / S&D / DEM / HQ，参照 [`A_t6_mp_map_anatomy.md`](../tools/MapPort/research/A_t6_mp_map_anatomy.md) 的实体 schema 增补）；同步修改 `link_map.py::verify_clipmap()` 中 `num_submodels == 2 + <触发盒数>` 的断言。 |
| **7. 光照网格与二进制补丁** | `lightgrid_bake.py`、`lightgrid_patch.py`、`lightgrid_verify.py` | ① 根据新图游玩区包围盒重算 `GX0, GY0, GZ0, NX, NY, NZ`（世界坐标 `XY = g*32 - 131072`，`Z = g*64 - 131072`），确保 4 块重切数组总字节数等于占位数组原跨度；<br>② 修改 `ZONE` 名称与 `locate()` 中的占位头签名（先链接一次新图，用 `t6ff.py unpack` 读取 Linker 写出的 `mins/maxs` 与数组大小）；<br>③ 若新图保留了静态 `xmodel` 实例（`smodelInsts != 0`），需重写 `locate_surfaces()` 的 `GfxSurface` 定位偏移（Shipment 将静态模型全部合进世界网格，故 `smodelInsts == 0`）。 |

---

## 7. 延伸参考资料

- 简明操作 Skill：[`skills/bo2-map-port/SKILL.md`](../skills/bo2-map-port/SKILL.md)
- 第三方工具获取与许可：[`THIRD_PARTY.md`](../THIRD_PARTY.md)、[`tools/MapPort/tools/README.md`](../tools/MapPort/tools/README.md)
- MapPort 研发日志与历史迭代：[`tools/MapPort/README.md`](../tools/MapPort/README.md)
- 研究报告合集：
  - BO2 MP 原版地图解剖：[`A_t6_mp_map_anatomy.md`](../tools/MapPort/research/A_t6_mp_map_anatomy.md)
  - MW3 36 张地图解剖与候选排序：[`B_iw5_map_anatomy.md`](../tools/MapPort/research/B_iw5_map_anatomy.md)
  - BSP 工具链与原理调研：[`C_toolchain_survey.md`](../tools/MapPort/research/C_toolchain_survey.md)
  - 人机寻路机制对比：[`E_bot_navigation.md`](../tools/MapPort/research/E_bot_navigation.md)
  - Plutonium r5369 vs r4047 差异与迁移：[`F_plutonium_r5369_vs_r4047.md`](../tools/MapPort/research/F_plutonium_r5369_vs_r4047.md)、[`R5369_MIGRATION.md`](R5369_MIGRATION.md)
  - ZoneTool IW5 `ver=2000` 格式逆向：[`S_zonetool_iw5_format.md`](../tools/MapPort/research/S_zonetool_iw5_format.md)
- 逆向工程总索引：[`REVERSE_ENGINEERING.md`](REVERSE_ENGINEERING.md)
- 引擎资产池与限制参考：[`limits.md`](limits.md)
