---
name: bo2-map-port
description: 将《使命召唤8：现代战争3》（MW3 / IW5）多人地图离线移植到《黑色行动2》（BO2 / T6，Plutonium r5369 LAN 模式）做成独立新地图 Mod 或合并进 WeaponForge：涵盖 ZoneTool 格式转换、GrayWolf 离线导出、T6 材质贴图批转、Blender 场景/碰撞/攀爬与 Cycles 顶点色烘焙、天空/小地图/加载图、连杀与据点/热点实体、LJW OAT BSP 2.0 链接、GfxLightGrid 光照网格与太阳阴影/反射探针二进制补丁、以及 r5369 寻路生成。用于移植 MW3 地图、排查自建地图空气墙/黑金/角色无阴影/人机寻路或与 WeaponForge 合并问题；武器移植用 bo2-mw3-weapon-port，人物用 bo2-player-model，迷彩用 bo2-weapon-camo。
---

# BO2（T6）多人地图移植（MapPort）

完整分步指南、全部命令、实测踩坑证据与跨地图改造清单见 [**`docs/MAP_PORTING.md`**](../../docs/MAP_PORTING.md)；工具与研发记录在 [`tools/MapPort/README.md`](../../tools/MapPort/README.md) 与 [`tools/MapPort/work/shipment/tools/`](../../tools/MapPort/work/shipment/tools/)。

## 何时使用

- 将 MW3 原版地图（`zone/<lang>/mp_*.ff`）或 Plutonium IW5 ZoneTool `ver=2000` usermap 移植为 BO2 多人新地图（参考范例：`mp_shipment` v0.11，2026-12-05 实测定稿）。
- 排查自定义 BSP 地图的幽灵空气墙、集装箱/翻越碰撞、人机站桩、`Path node count mismatch`、动态模型无阴影、世界面不投太阳阴影或黄金/钻石迷彩变黑。
- 将独立地图 Mod 合并进 `mp_weaponforge` 与武器/人物包共存。

## 硬约束（动手前先确认）

1. **只支持 Plutonium r5369（LAN 模式）**：r4047 加载自建 BSP 会因 `GameWorldMp` 空节点崩溃；使用任何客户端 DLL 插件（如合并大武器包所需的 `poolexpand_wt`）时严禁联机。
2. **两套 OAT 严禁混用**：编译地图 BSP 专用 `tools/MapPort/tools/OAT_BSP_2.0/`（LJW-Dev BSP 2.0 分支）；解包、转图和打包 `mod.ff` 外壳使用 `BO2_OAT_341`（主线 OAT 0.34.1+）。外部工具获取见 [`THIRD_PARTY.md`](../../THIRD_PARTY.md) 与 [`tools/MapPort/tools/README.md`](../../tools/MapPort/tools/README.md)。
3. **路径统一走 [`tools/paths.py`](../../tools/paths.py)**：先跑 `python -I tools/paths.py` 确认 `BO2_GAME`、`BO2_MW3_GAME`、`BO2_R5369`、`BO2_OAT_341`、`BO2_GRAYWOLF`、`BO2_BLENDER`、`BO2_GSC_TOOL` 全部 `ok`。
4. **安全安装**：替换 `.ff` 前确认无 `plutonium*` / `t6*` 进程；**永不删除整个 mod 文件夹**（只替换 4 个构建文件）；修改寻路点数量后必须移走旧 `raw/maps/mp/<map>.d3dbsp.paths`，进图前执行 `set g_connectpaths 1`。
5. **当前边界**：已实现 TDM / FFA / KC / 据点（DOM）/ 热点（KOTH）与全套连杀；**未做**夺旗（CTF）/ 搜索摧毁（S&D）/ 爆破（DEM）/ 总部（HQ）目标点；BSP 世界几何无弹孔、无 PVS（`numClusters=1`）。

## 流水线步骤摘要（以 `mp_shipment` 为例）

详细命令、输入、输出与校验标准见 [`docs/MAP_PORTING.md`](../../docs/MAP_PORTING.md#3-端到端移植流水线以-mp_shipment-为例)：

1. **前置桩与调色**：确保 5 个最小 `.gsc`/`.csc` 桩脚本与 `scripts/vision/mp_shipment.vision` 就位，校验主脚本 `python -I tools/gsc_check.py tools/MapPort/work/shipment/scripts/maps/mp/mp_shipment.gsc`。
2. **源地图导出**：ZoneTool `ver=2000` usermap 先用 Node 24+ 解压 zstd 帧 → [`convert_zone.py`](../../tools/MapPort/work/shipment/tools/convert_zone.py) 转标准未签名 IW5 `.ff`（原版 MW3 地图跳过此步）→ GrayWolf `disk-export --game mw3 --type map` 导出 `.glb` / `.map_ents` / `.materials.json`。
3. **贴图与材质**：运行 [`build_textures.py`](../../tools/MapPort/work/shipment/tools/build_textures.py)（会清空 `build/`）生成 T6 材质与 `IWi v27` 贴图，再运行 [`extract_preview_textures.py`](../../tools/MapPort/work/shipment/tools/extract_preview_textures.py) 导出 Blender 烘焙用 DDS。
4. **Blender 构建与烘焙**：首次将源 GLB 存为 `geo/mp_shipment_v01.blend` 后运行 [`run_v02.py`](../../tools/MapPort/work/shipment/tools/run_v02.py)（串联 `build_shipment_scene.py`、`killstreak_ents.py`、`gametype_ents.py`、`light_shipment.py`）完成几何/碰撞/实体构建、Cycles GPU 顶点色烘焙与天空/小地图/加载图渲染。仅改碰撞或实体时用 [`run_col.py`](../../tools/MapPort/work/shipment/tools/run_col.py) 复用已烘焙 `map_gfx.glb`。
5. **艺术后期与反射探针图**：按需运行 [`sky_tonemap.py`](../../tools/MapPort/work/shipment/tools/sky_tonemap.py)、[`minimap_rotate.py`](../../tools/MapPort/work/shipment/tools/minimap_rotate.py)、[`redo_loadscreen.py`](../../tools/MapPort/work/shipment/tools/redo_loadscreen.py)；从自有 BO2 `mp_nuketown_2020.ff` 解出 `_reflection_probe17.dds` 放入 `build/art/cubem1.dds`。
6. **链接地图与外壳**：设 `SHADOW_RECV=1`、`SHADOW_MODE=wpc` 运行 [`link_map.py`](../../tools/MapPort/work/shipment/tools/link_map.py)（自动完成 `COLOR_0` 转 float、门板色中值滤波、terrain 尖边 `0.1"` 拆分、OAT BSP 2.0 链接、clipMap/MapEnts 断言及 `mod.ff` + `mod.iwd` 打包）。
7. **光照网格与阴影/探针补丁**：碰撞有变时在 Blender 中运行 [`lightgrid_bake.py`](../../tools/MapPort/work/shipment/tools/lightgrid_bake.py) 生成 `lg/cells.bin`；每次重新链接后**必须**运行 [`lightgrid_patch.py`](../../tools/MapPort/work/shipment/tools/lightgrid_patch.py)（原地修补 `GfxLightGrid`、`shadowGeom`、`GfxSurface.flags` bit0、反射探针 `,cubem1` + SH），并用 [`lightgrid_verify.py`](../../tools/MapPort/work/shipment/tools/lightgrid_verify.py) 确认 0 越界、0 采样差异。
8. **安装与合并**：将补丁后的 `mp_shipment.ff` 与 `mod.ff`/`mod.iwd`/`mod.json` 装入 `<BO2_R5369>/storage/t6/mods/mp_shipment/`；首次或改路点后在控制台先 `set g_connectpaths 1` 再 `map mp_shipment`。如需与大武器/人物包共存，在 WeaponForge 勾选 `mp_shipment` 并运行 `python -I -X utf8 tools/WeaponForge/rebuild_cli.py`。

## 高频致命坑速查

| 症状 | 根因与对策 |
|---|---|
| 场地上空出现巨大斜向空气墙 | T6 将每个 `CollisionPartition` 视作 3D 凸包，OAT BSP 2.0 合并非共面 terrain 三角形；`link_map.py::split_terrain_sharp_edges()` 沿切向微拆 `0.1"` 根治。 |
| 烘焙阴影完全不生效 / Linker 报 `5121` | Blender 默认 `export_vertex_color="MATERIAL"` 输出全白 ubyte；须改 `NAME`/`"Color"` 并经 `link_map.py::glb_fix()` 转 float VEC4。 |
| 角色/武器不受阴影、室内仍全亮 | OAT BSP 2.0 写出占位 `GfxLightGrid` 且把全部 `GfxSurface.flags` 写 0；必须用 `SHADOW_RECV=1 SHADOW_MODE=wpc` + `lightgrid_patch.py` 置位 `GfxSurface.flags` bit0。 |
| 黄金 / 钻石迷彩在图里纯黑 | Linker 将反射探针写成 2D 图 `,$black`；`lightgrid_patch.py` 替换为立方体 `,cubem1` 并缩放探针 SH（`REFL_SH_SCALE`，须将 `image,cubem1` 打进 `mod.ff` 与 `mod.iwd`）。 |
| 人机朝天且原地不动 | Linker 内置 `spawnpoint` 写死 `270 0 0`（改用显式模式出生点 classname）；r5369 须在 `map` **之前**执行 `set g_connectpaths 1`。 |
| 护卫无人机贴地飞 | `heli_height_lock` 盒底不能落到地面，应参照 `mp_studio` 做成玩家上方高空薄板（`Z∈[880, 960]`）。 |

## 相关文档

- 完整指南与跨图泛化清单：[`docs/MAP_PORTING.md`](../../docs/MAP_PORTING.md)
- Plutonium r5369 迁移与插件说明：[`docs/R5369_MIGRATION.md`](../../docs/R5369_MIGRATION.md)
- T6 地图与实体结构参考：[`tools/MapPort/research/A_t6_mp_map_anatomy.md`](../../tools/MapPort/research/A_t6_mp_map_anatomy.md)
- ZoneTool IW5 `ver=2000` 格式逆向：[`tools/MapPort/research/S_zonetool_iw5_format.md`](../../tools/MapPort/research/S_zonetool_iw5_format.md)
