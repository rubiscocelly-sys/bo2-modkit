# Shipment 移植交接（2026-12-04，Claude → 下一位接手者）

这一份是 **work\shipment** 当前状态的完整交接。先读它，再按需看：
- `tools/MapPort\README.md` 第 5 项：每一版的详细记录；
- `docs/CHANGELOG.md`：按日期的过程；
- 仓库根目录 `CLAUDE.md` 与 `docs/loading_rules.md`：全项目硬规则。

## 0. 目标

把 MW3 Plutonium usermap 的 Shipment 移植成 BO2 MP 新地图 `mp_shipment`。只在官方 Plutonium **r5369、LAN 模式**下运行（r4047 跑自建 BSP 会崩）。

用户的画面要求：
- 蓝天白云、艳阳高照、早上 10 点；
- 真实感、色调略偏冷，类似 MW2019；
- 用户最喜欢的参考图：v0.2 第一版载入图（源场景 AgX 渲染，偏白、明亮的码头画面）。现在的 `build\art\loadscreen_raw.png` 是烘焙版，不是那张。

## 1. 当前状态（一句话）

**v0.5 已构建在 `dist\` 但未安装**：交接时用户的游戏正开着（plutonium-bootstrapper 在运行），按规则不能替换已加载过的 ff。游戏里装的是 v0.4。

## 2. 版本与实测结果

| 版本 | 内容 | 用户实测 |
|---|---|---|
| v0.1 | 首版：GrayWolf 导出 → glb → BSP Linker | 贴图、碰撞、攀爬、人机、帧数基本 OK；5 个能进的集装箱门口被挡；小地图 / 载入图是棋盘格；日志里人机 MOD_DROWN（只在 v0.1 出现过） |
| v0.2 | 集装箱用 5 块 brush 重做；天空盒（立方体 6 面）；小地图、载入图、vision；太阳强度 3415→2 | 集装箱能进了；天空 OK；小地图、载入图 OK；背光面极黑，远处楼房变黑；东北方向有空气墙（只能蹲） |
| v0.3 | 烘焙提亮；太阳强度 1；地图脚本加 `colscan()` 诊断 | 整体亮度 OK；背光面和远楼仍纯黑；空气墙不变 |
| v0.4 | 世界材质全部换 unlit；mantle 盒子改 terrain；旋转 brush 切成轴对齐小条 | 不黑了，但**完全没有阴影**（像到处都是假光源）；**空气墙完全没有改善**；帧数约 310（之前的 115/120 是用户锁帧） |
| v0.5 | 修复顶点色导出（见 §3.1），其他同 v0.4 | **未安装、未实测** |

## 3. 已确认的事实（有数据支撑）

### 3.1 光照：v0.2–v0.4 的烘焙从来没进过游戏
- `build_shipment_scene.export_glb()` 原来用 glTF 导出的默认值 `export_vertex_color="MATERIAL"`：只导出材质用到的顶点色。所以 **map_gfx.glb 的 COLOR_0 全部是 1.0**（Linker 前已验证：247 万顶点全是 1）。
- 已改为 `export_vertex_color="NAME", export_vertex_color_name="Color"`。v0.5 的 COLOR_0 分位数（1/10/50/90/99%）：0.119 / 0.119 / 0.37 / 0.991 / 1.0。
- **v0.2 / v0.3 的「亮度变化」其实只来自太阳强度**，那几轮关于「顶点色只是染色」的推断不成立。
- LJW Linker（源码已读，GitHub `LJW-Dev/OpenAssetTools` tag 2.0）：
  - `BSPCreator.cpp` 只接受 FLOAT 的 VEC3 / VEC4 COLOR_0；缺失时默认白色。
  - `GfxWorldLinker.cpp` 的处理：`gfxVertex->color.packed = Vec4PackGfxColor(color)`；`lmapCoord` 恒为 0；`lightmaps[0].primary = nullptr`，secondary = `$gray`；reflection probe = `$black`；lightgrid 只用太阳颜色。
  - **没有任何 lightmap 输入**，顶点色是唯一能带入烘焙光的通道。
- unlit techset（`wpc_unlit_replace` / `mc_unlit_alphatest`）：technique 里 `vertex.color[0] = code.color`，ps 的输入签名读取 COLOR0（xyzw 全读）。**预期** unlit 输出 = 贴图 × 顶点色 × scaleRGB，未在游戏里验证。
- 这样 v0.5 的游戏画面应该接近 `build\art\preview_baked_*.png`（Blender EEVEE：emission = 贴图 × Color 属性）。
- 待查：约 10% 的顶点是 0.119，低于 FLOOR 0.34。可能是 `NO_DENSIFY`（foliage / grass / tree）这类没有 Bake 属性的物体，沿用了 GrayWolf 原有的 Color 数据，需要确认。

### 3.2 空气墙：原因仍未知（最难的问题）
- 用户描述（v0.3 和 v0.4 一样）：
  - 整张图被西北—东南对角线分开，**东北一侧头顶都有空气墙**；略倾斜，西北端高一点（能站，但一跳就顶头），走两步就只能蹲；西南一侧没有。
  - 西面红色集装箱通道，朝西南的入口有空气墙。
  - 东南的黄色废车翻不过去（没有空气墙的一侧也翻不过去）。
  - 不确定 v0.1 是否已有（v0.1 时用户没报告）。
- 已排除：
  1. **map_col.glb 输入里没有**能覆盖这个区域的三角形或 brush（`tools\fabs_sim.py`、临时扫描脚本、逐三角形检查都做过）。terrain 唯一顶点 21862 个（低于 uint16 上限），三角形 42768 个（≤65535）。
  2. **玩家碰撞盒检测（`playerphysicstrace`）碰不到它**：`colscan()` 按 48 网格扫了整张图，开阔地全部通过，red 格全是真实物体。结果图 `build\art\colscan.png`。注意：上扫起点 z196 时盒子可能已经和平面重叠，这类检测会漏掉单面三角形；下扫从 z700 也穿过去了。
  3. v0.4 把 mantle 改成 terrain、把旋转 brush 切成轴对齐条（`emit_brush()`），**没有改善**。所以「fabs 让 mantle brush 膨胀」的假设基本不成立，不过切条本身对旋转 brush 仍然是对的（见下）。
- LJW Linker 的已知缺陷（源码确认，影响未在引擎侧验证）：
  - brush 的每个凸包面都写进 sides（包括轴向面），并且 `planeDist = fabs(planeDist)`，偏移为负的面被镜像到原点另一侧。
  - `triEdgeIsWalkable` 用 `memset(...,1,...)`，但它是按位打包的，所以只有每字节的 bit0 = 1，大部分边被标成「不可行走」。**这是下一个重点怀疑对象**：不可行走边可能让引擎把三角面边缘当成墙或天花板处理。
  - `loadBSPNode` 用 int16 存子节点 / 叶子索引（≥32768 会出错，本图应该没到）。
  - 纯 terrain 的叶子和 cmodel 的 mins/maxs 不写，保持 0。
  - contents 名称映射：solid 0x1, water 0x20, playerclip 0x10000, interactible 0x1000000, detail 0x8000000。
- 建议的下一步诊断（按成本排序）：
  1. 请用户在空气墙下 `noclip` 再 `cg_drawViewpos 1`（或类似指令），报几个坐标和高度，用来确定平面方程。看平面是否正好穿过地图中心（原点）：如果是，就和 fabs / 原点有关。
  2. **二分构建**：做几个只缺一类碰撞的测试版（例如去掉全部 brush、只留 terrain；或去掉某些材质的 terrain），让用户各进图走一遍东北角。每次都要换 ff、先关游戏，所以要一次做好几个文件夹名不同的 mod 一起测，比如 `mp_shipment_t1`（新文件夹可以直接复制，不用关游戏）。
  3. 解析编译出的 ff 里的 clipMap，看实际写进去的 partition / brush / 叶子数据，和 glb 对照。ff 是 T6 格式，项目里 `CharForge\t6ff.py` 能解密 / 重打包。
  4. 如果确认是 `triEdgeIsWalkable`，可以在 ff 里直接把这段全写 0xFF（逐字节补丁，用 t6ff.py 重打包）。

### 3.3 其他
- 帧数：v0.4 约 310 fps，不是问题。
- MOD_DROWN 只出现在 v0.1 的会话里。

## 4. 流水线（都在 `tools/MapPort\work\shipment\`）

1. 烘焙 + 构建（约 5 分钟，GPU 满载，先确认用户没在玩）：
   `blender -b geo\mp_shipment_v01.blend --python tools\run_v02.py`
   - 加 `--quick` 是低质量快速版，加 `--skip-bake` 跳过烘焙。
   - 输入固定用 `geo\mp_shipment_v01.blend`（v0.1 的场景）。
   - 输出：`geo\map_gfx.glb`、`map_col.glb`、`geo\mp_shipment.blend`（带烘焙结果的副本），以及 `build\art\` 里的预览图、天空、小地图、载入图 DDS。
   - 只想重新导出 glb：`blender -b geo\mp_shipment_v04_baked.blend --python tools\reexport_glb.py`（v0.5 就是这样做的）。
   - 只重出载入图：`tools\redo_loadscreen.py`。
2. 链接打包：`py -3.12 -I tools\link_map.py`。
   - 产物在 `dist\`：mp_shipment.ff、mod.ff、mod.iwd、mod.json。
   - 日志在 `link\`（link.log 里固定有 6 条 "Missing asset" 查找提示，可以忽略）。
   - 回读文件：`unlinker_list.txt`、`modshell_list.txt`。
3. 安装（只能由我们自己做，不派 Worker）：
   1. 先确认游戏和 Plutonium 进程都关了：`Get-Process | ? { $_.ProcessName -match 'plutonium|^t6' }` 结果为空。
   2. 把 `%LOCALAPPDATA%\Plutonium\storage\t6\mods\mp_shipment\` 里旧的 4 个文件移到 `_archive\2026-12-04_old_mod_builds\mp_shipment_vX.Y\`。**不要删 mod 文件夹**（里面有 games_mp.log 等游戏数据）。
   3. 寻路点数量变了时，把 `%LOCALAPPDATA%\Plutonium\storage\t6\raw\maps\mp\mp_shipment.d3dbsp.paths` 也移走，否则报 "Path node count mismatch"。v0.5 的寻路点和 v0.4 一样是 1145 个，不用移。
   4. 复制 `dist\` 的 4 个文件进去。
4. 用户测法：LAN 模式启动 r5369 → Mods 加载 mp_shipment → 控制台 `set g_connectpaths 1`（只在 .paths 被移走后需要）→ `map mp_shipment`。
5. 诊断：
   - `colscan()` 默认开着（`set shp_colscan 0` 关），结果写在 mod 文件夹的 games_mp.log 里；
   - 用 `py -3.11 -I tools\colscan_report.py` 生成 `build\art\colscan.png`（需要 numpy / PIL，用 py -3.11）。

## 5. 关键文件

| 文件 | 作用 |
|---|---|
| `tools\build_shipment_scene.py` | 场景构建：gfx 按材质合并；terrain 碰撞；静态模型 OBB brush；`emit_brush()` 把旋转 brush 切条；mantle 用 terrain；`find_containers()` / `container_brushes()` 处理能进的集装箱；实体、出生点、寻路点；`export_glb()` |
| `tools\light_shipment.py` | 太阳 / 天空、`densify`、Cycles 烘焙 → Bake → `apply_light` 写入 `Color`（TOP / GAMMA / SAT / FLOOR 曲线）、天空盒渲染、小地图、载入图、`preview_baked` |
| `tools\run_v02.py` | 总驱动 |
| `tools\link_map.py` | glb 修正：COLOR_0 转 float、太阳 `extras.intensity`、`lit_*` 改成 `emissive_*`；`to_unlit()` 换材质；天空材质；BSP Linker（`--load mp_studio mp_raid common_mp`）；mod.ff 外壳（OAT 0.34.1：vision、小地图、载入图）；dist |
| `scripts\maps\mp\mp_shipment.gsc` | `_load` + 小地图 + vision + `colscan()`（改完先跑 `python tools/gsc_check.py <文件>`，注释只用 ASCII） |
| `scripts\vision\mp_shipment.vision` | 调色（基于 nuketown，偏冷） |
| `templates\*.json` | 材质模板：unlit / unlit_alphatest / unlit_blend / compass / loadscreen 等 |
| `tools\colscan_report.py`、`tools\fabs_sim.py` | 空气墙诊断工具 |
| `tools\extract_preview_textures.py` | MW3 iwd → `build\tex_dds`（Blender 用的贴图） |
| 备份 | `tools\*.bak_1204`、`link_map.py.bak_1204b`。按项目规则，实测通过后移到 `_archive\<日期>_tool_backups\` |

## 6. 规则摘要（详见仓库根目录 `CLAUDE.md` 与 `docs/loading_rules.md`）

- 永远不删 mod 文件夹；游戏开着时不替换已加载过的 ff；改游戏目录前先列出内容。
- 不做改内存 / 改 exe 的修改器（PoolExpand 例外）；地图只用 r5369 的 LAN 模式。
- 没实测的结论必须写明「未实测」；每次改动都写进 README 第 5 项和 CHANGELOG。
  - CHANGELOG 不是合法 UTF-8，要用 Python 按字节插入；也不要用会重编码整个文件的编辑方式。
- 用户和本机游戏共用一台电脑：GPU 重活（烘焙约 4 分钟）开跑前先告诉用户。
- 和用户交流用中文。
