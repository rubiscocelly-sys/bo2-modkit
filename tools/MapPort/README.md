# MapPort — 将 IW4 / IW5 多人地图移植到 BO2（T6）多人

> **快速上手（外部读者指南）**
> - **必需客户端**：**官方 Plutonium T6 r5369（LAN 模式）**。旧版 r4047 加载自建 BSP 地图会在寻路节点连线处崩溃，不支持本工具链。
> - **必需外部工具**（不随仓库分发，见 [`THIRD_PARTY.md`](../../THIRD_PARTY.md) 与 [`tools/README.md`](tools/README.md)）：
>   1. **LJW-Dev OpenAssetTools BSP 2.0 分支**（放到 `tools/MapPort/tools/OAT_BSP_2.0/`；与主线 OAT 0.34.0 / 0.34.1 分开，仅用于编译地图 BSP）。
>   2. **GrayWolf 0.13.0**（离线读取 MW3/IW5 地图 `.ff` 导出几何、静态模型摆放、碰撞与 `mapents`）。
>   3. **Blender 4.x / 5.x**（无头命令行导出 `map_gfx.glb` / `map_col.glb` 与光照烘焙）。
>   4. **Python 3.10+** + `Pillow`、`numpy`。
> - **前置素材**：用户需自备正版 BO2（`<BO2_GAME>`，编译时 `--load` 借用 `mp_raid.ff` / `mp_studio.ff` / `common_mp.ff` 的技术集与公共资产）与正版 MW3（`<MW3_GAME>`）地图 `.ff`/`.iwd`。
> - **Shipment（`mp_shipment`）参考流水线顺序**（脚本位于 `work/shipment/tools/`）：
>   1. `convert_zone.py`：若源地图来自 Plutonium IW5 ZoneTool，先转为标准 IW5 fastfile 供 GrayWolf 读取；
>   2. `build_textures.py` / `sky_tonemap.py` / `redo_loadscreen.py` / `minimap_rotate.py`：分类并生成 T6 材质、贴图、天空盒、载入图与小地图；
>   3. `build_shipment_scene.py` / `light_shipment.py` / `reexport_glb.py`：在 Blender 中合并几何与碰撞、烘焙顶点色光照并导出 `map_gfx.glb` / `map_col.glb`；
>   4. `gametype_ents.py` / `killstreak_ents.py`：生成多人模式出生点、模式实体与连杀奖励节点；
>   5. `link_map.py`：调用 `OAT_BSP_2.0/Linker.exe` 编译 `mp_shipment.ff` 与外壳 `mod.ff`；
>   6. `lightgrid_bake.py` / `lightgrid_patch.py` / `lightgrid_verify.py`：烘焙并修补 `GfxLightGrid`（解决 Linker 默认白光占位与角色/武器过曝问题）；
>   7. 安装到 `%LOCALAPPDATA%\Plutonium\storage\t6\mods\mp_shipment\`，进图后控制台执行 `g_connectpaths 1` 生成 `.paths` 寻路文件。
>
> 下文为完整的研发、逆向与各版本迭代技术记录。

---

状态：**研究阶段（2026-12-04 开始）**，什么都没进游戏测过。

## 目录

- `research\` —— 研究报告（A–G、S 静态逆向与工具链调研报告）
- `work\` —— Unlinker 解包等可重建缓存（可删）
- `checks\check.py` —— 研究交付物验收脚本（研究交付物自动验收脚本）

## 2026-12-04 前期侦察结论

1. **社区参考 `zm_ShepsNacht v1.4`**（BO1 亡者之夜 → BO2 僵尸，作者 Shep）：
   - 做法是**在 mod 文件夹里放同名 `zm_transit.ff`（187 MB）整张覆盖原版 TranZit**，外加 `zm_transit_patch.ff`（脚本 / 武器）和 `mod.ff`（只有 gamesettings + 载入图）。不是新地图名，是**替换现有地图**。
   - `zm_transit.ff` 里的 BSP 资产：`clipmap`、`comworld`、`gfxworld`、`gameworldmp`、`mapents`、`xglobals`、`skinnedverts`、`lightdef`×8，以及 2511 image / 2376 material / 959 xmodel 等。
   - CREDITS：**用 LJW-Dev 的 OpenAssetTools BSP 分支 + 自定义 Husky 导出器**构建。光照是从 BO1 光照数据重建的真 lightmap（v1.3）。
2. **本地 OAT 0.34.1**：能读 T6 / IW5 地图 ff（`Unlinker --list` 全部成功），但 Linker 里没有 BSP / custom_map 相关字符串 → **主线 OAT 大概率不能从几何编 BSP**，需要那个分支（未下载，需用户同意）。
3. **MW3 素材**：`<MW3_GAME>\zone\chinese\` 有 16 张原版 MP 图（alpha bootleg bravo carbon dome exchange hardhat interchange lambeth mogadishu paris plaza2 radar seatown underground village）+ `zone\dlc`。OAT 读 `mp_dome.ff` 正常：comworld / fxworld / lightdef / gfxworld / glassworld / mapents / clipmap 各 1。**IW4（MW2）本机没有**。
4. 注意 `mp_village` 在 MW3 和 BO2 里重名。

## 路线（待研究确认）

- 只能**覆盖现有 BO2 地图**（同名 ff 放 mod 文件夹；一次只能 1 个 mod → 以后要并进 mp_weaponforge 或单独测试）。
- 两条候选：
  - **几何路线**：导出 IW5 地图几何 / 材质 / 实体 → 用 OAT BSP 分支重建 T6 BSP（Nacht 就是这条）。
  - **结构直转**：IW5 gfxworld/clipmap 结构 → T6 结构逐字段转换。大概率太难（T6 gfxworld 差别很大），只做评估。
- 多人特有问题：出生点 / 各模式实体（mapents）、**人机寻路节点**（用户常开 17 人机）、小地图、载入图、地图脚本 `maps/mp/mp_<名>.gsc` / `.csc`、玻璃、FX。

## 研究专题总览（2026-12-04）

| 编号 | 内容 | 交付 |
|---|---|---|
| A | BO2 MP 原版地图解剖（mp_nuketown_2020）+ 和 Nacht 的自建 BSP 对比 | `research\A_*.md/json` |
| B | MW3 地图解剖（16 张图资产清单、OAT 能导出什么、IW5↔T6 结构差异） | `research\B_*.md/json` |
| C | 工具链调查（OAT BSP 分支、Husky / GrayWolf 几何导出、Plutonium 地图加载、人机寻路、先例） | `research\C_toolchain_survey.md` |
| D | 汇总成推荐流程 + 第一个里程碑 | `research\D_pipeline_proposal.md` |
| E | 人机寻路（MW3 Bot Warfare 路点 vs BO2 pathnode）+ MW2 地图的 IW5 版本 | `research\E_*.md/json` |

上述 5 份专题报告均已通过 `checks/check.py` 静态验收并完成复核。**以下结论都还没进游戏验证。**

## 研究结论摘要（2026-12-04）

- **推荐流程**：GrayWolf 0.13.0（本地已有，离线读 MW3 ff → 世界网格 glb + 静态模型摆放 + 碰撞 + 解码后的 mapents）+ OAT 0.34.1（材质 / 贴图 / xmodel）→ Python 转换（`map_gfx.glb` / `map_col.glb`、实体、出生点、寻路节点）→ **LJW-Dev OAT BSP 分支 2.0** `Linker.exe`（`>map,mp`）编 6 个 BSP 资产 → 覆盖 BO2 原版图（首选 `mp_nuketown_2020`；避开 `mp_village`）。参考实现：`ShepFX/BO1-to-BO2-Porter`（就是 Nacht 作者的流程）。
- **结构直转不可行**：IW5 和 T6 的 gfxworld / clipmap 差异太大；OAT 0.34.1 导不出 IW5 的世界几何 / 碰撞 / lightmap / 静态模型摆放。
- **光照**：LJW 分支的 lightmap UV 写死成 0、反射探针是黑的；Nacht 的做法是把原 lightmap 采样烘焙进顶点色 `COLOR_0`。
- **人机**：BO2 人机走引擎 pathnode（`addgoal` / `findpath` / `getnodesinradius`）。方案 c1：把 MW3 mapents 里原生的 511 个 `node_*` 转成 T6 `node_pathnode` 放进 mapents（Nacht 用这种方式验证过约 1200 个节点；约 3300 个节点会卡在 awaiting challenge；只在僵尸 actor 上证实过）。备选方案：用脚本按 Bot Warfare `wps_*.gsc` 路点驱动人机（`botmovementoverride`）。
- **最大风险**：Plutonium 更新日志写着 r5124 才支持加载 unsigned 自定义地图 ff，**我们的 r4047 能否覆盖地图 ff 未知** → 先做里程碑 0。
- **MW2 / CoD4 地图**：MW3 的 `storage\iw5\usermaps` 里有 59 张移植图（Shipment、Rust、Favela 等），但都是 ZoneTool 格式（`IWffu100` v2000 + zstd），OAT 读不了，后面再说。

## 里程碑 0 实测（2026-12-04，r4047 僵尸模式 + zm_ShepsNacht v1.4）

- 用户在地球菜单选 TranZit Classic。`console.log` 显示 `loadmod: loaded mods/zm_ShepsNacht` → 加载了 `zm_transit_patch` / `zm_transit` → `maps/mp/zm_transit.gsc loaded successfully`，**载入图是 Nacht 的** → **r4047 接受 mod 文件夹里未签名的替换地图 ff**。
- 随后闪退，没生成 crashdump。PoolExpand 在僵尸模式下自检失败，什么也没写（`ABORT: xanim capacity is 1` / `weaptables: SKIPPED`），排除是它导致的。它的崩溃过滤器记下的第一个异常：`t6zm.exe` eip `0x005FFD13`，`movzx eax, word ptr [esi+ebx+4]`，`esi = [edi+0x40] = 0x65646F6E`（ASCII "node"），也就是某个结构体（+0x3c 是 u16 计数，+0x40 是 16 字节一项的数组指针，每项 +4 的 u16 是全局 `[0xD65774]+0xC` 处 144 字节一项的表的下标）的指针字段读到了字符串数据。后面那串 `0x7884247D` 异常的 esp 逐次下降，像是异常处理在递归，属于连带现象。
- 推测（未证实）：Plutonium 更新日志写着 r5124「Custom maps will now correctly load」，很可能就是修这类加载问题；r4047 能读 ff，但运行自建 BSP 时崩溃。验证办法：用新版 Plutonium 跑同一个 mod；或者逆向 0x5FFD13 所在的函数，查清是哪个资产 / 字段。

## r5369 对照研究（2026-12-04，任务 F；静态分析）

报告 `research\F_plutonium_r5369_vs_r4047.md`，数据在 `F_plutonium_diff.json`。官方 Plutonium 已更新到 r5369，装在 `%LOCALAPPDATA%\Plutonium`。信箱报过一次「越界」，原因是静态逆向把 3 个 exe 复制进了 `work\plutonium_diff\`。Claude 核对过它们和原件 sha256 相同，已删除。

- `games\*.exe` 两版逐字节相同；差别全在 bootstrapper（两版都用 Themida 加壳，但 `.main` / `.clr` 段在磁盘上可读）。
- **里程碑 0 崩溃的机制（静态分析）**：0x5FFD13 在 `sub_5ffb30` 里（`G_InitGame` 调用，处理 DYNAMICPATH 实体旁边的 pathnode 连线）。Nacht 的 `gameworldmp` 是 `nodeCount=0`，节点全在 mapents 里（998 个 `node_pathnode`）。r4047 读到的 pathnode 结构其实是字符串 "pathnode"，于是 `totalLinkCount=0x6170`、`Links="node"`。
- **r5369 的修复（静态分析）**：r5140 起，r5369 解析 `pathData` / `G_ConnectPaths`，支持 `g_connectpaths 1|2` 生成路径、从 `raw\` 加载 `<map>.paths`。没有 `.paths` 时会把所有节点的 `totalLinkCount` 清零 → 正好挡住这个崩溃。**这对 MP 移植意义重大：人机寻路可以用 `g_connectpaths` 生成或加载 `.paths`，不必自己编 gameworldmp。**
- r5124：只要 `fs_game`（即 mod）已加载，就能加载未签名的地图 ff。r4875：MP 能加载 SP 图和 zm_nuked。r5338：mods 里的 `.ipak` 能加载了。
- **和现有玩法相关的变化**：
  - r4891 / r4906 起，mod 存档不再写在 mod 文件夹里，改到 `storage\t6\players\mods\<mod>\`。
  - r5304 起，只有加载了 mod 时才读散放的 LUI / CSC。
  - r5304 修了 `BG_AddAmmoClip` 武器过多时的崩溃。
  - r4891 起，材质池做了重定位；XAsset 哈希表扩到 2 倍（具体容量在加壳段里，读不到）。
  - 新增大量 GSC 内建函数（`replacebuiltinfunction`、`typeof`、struct 系列、文件读写等）。
- **PoolExpand**：
  - 客户端插件（`plugins\*.dll`）按官方文档「只允许服务器」，客户端加载会被封号；r5369 的 console.log 里也没有扫描插件的记录。
  - faultrep.dll 代理放进 `%LOCALAPPDATA%\Plutonium\bin\` 理论上能被加载，但会和 r5369 自己的补丁冲突，要先测 dry_run。
  - r5369 没登录就要用 LAN 模式；反作弊在非 LAN 模式下照样运行。
- 迁移步骤（还没执行）：见报告 `## Migration`。
- **任务 G（武器上限，`research\G_weapon_limits_r5369.md`，静态分析，验收通过）**：
  - r5369 **没扩 T6 武器上限**。8 位武器序号（256）、CS_WEAPONS 配置串、`0x0324CD88` 都没有被引用。
  - 弹匣 / 弹药 / 共享弹药三张 [256] 表也一处都没碰 → PoolExpand `weaptables` 仍然需要。
  - 更新日志里那几句「Too many weapons」：两条是 **T5（BO1）**专用的 hook；`BG_SetAmmoInClip` 那条修的是 T6 的 heldWeapons[15] 空指针问题，和 [256] 表无关。
  - T6 weapon 资产池在 r4047 已经是 512。
  - 运行时可以用 `listassetpool` 或 `listassetpool <编号>` 实测容量（不需要作弊；25 = weapon，30 = attachmentunique，6 = material，8 = image）。

## 下一步

0. **里程碑 0 通过（2026-12-04 用户实测）**：在官方 Plutonium r5369（LAN 模式）上，zm_ShepsNacht 能正常玩完整局，僵尸寻路也正常（r4047 一进图就崩）。→ **地图移植的目标客户端定为 r5369**（`%LOCALAPPDATA%\Plutonium`，LAN 模式启动）。日常 mod 还在 r4047 上；要不要整体迁移另说（步骤见 F 报告 `## Migration`，要注意 PoolExpand 兼容和存档位置）。
1. ~~下载 LJW-Dev OAT BSP 2.0 和 BO1-to-BO2-Porter~~：2026-12-04 已下载到 `tools\`（见 `tools\README.md`）。OAT 自带一个 MP 示例图 `mp_test`（借用 mp_studio 的资产），可以直接作为里程碑 1 的起点。
2. **里程碑 1a（2026-12-04，待用户实测）**：
   - 用 `tools\OAT_BSP_2.0\Linker.exe --load <BO2>\zone\all\mp_studio.ff -b work\m1_mp_test mp_test` 原样编译 OAT 示例图。编译成功，产物 `mp_test.ff` 233 KB，6 个 BSP 资产都在。日志里 7 个「Missing asset」是编译器建资产前的查找提示，不是真错误。
   - mp_studio 的贴图 / 模型直接打进了 ff，不是外部引用；贴图像素可能在 mp_studio.ipak 里，所以画面可能缺贴图。
   - 外壳 `mod.ff` 只有一个 rawfile，用 OAT 0.34.1 打包（`work\m1_mp_test\modshell`）。
   - 装在 r5369：`%LOCALAPPDATA%\Plutonium\storage\t6\mods\mp_maptest\`（mp_test.ff + mod.ff + mod.json）。
   - 测法：LAN 模式 → 多人 → Mods 加载 mp_maptest → 控制台 `map mp_test`。
   - **2026-12-04 用户实测通过：能正常进图并游玩**。`console_mp.log` 的记录：
     - 只缺 `loadscreen_mp_test` 和 `configStrings_mp_test.csv` 两个文件，地图照常加载；
     - `mp_test.gsc` 能运行，没有 `gamemode_callback_setup` 函数也不影响；
     - 新地图名不改 mapstable 也能用 `map` 命令直接载入（模式 tdm）。
   - **更正 F 报告**：r5369 客户端（LAN 模式）**会**加载 `plugins\*.dll`。日志里有 `omnimovement.dll` / `poolexpand.dll` 的 CRC 记录，`plugins\poolexpand.log` 当天也写过。旧的 11-13 插件版 PoolExpand（dry_run=1）因为自检不过（`xanim capacity is 10400, expected 5200`）中止了，什么都没写。由此得到一个实测数据点：**r5369 的 xanim 池已经是 10400**（原版的 2 倍）。官方文档说客户端加载插件会封号，所以只能在 LAN 模式下用。
3. **里程碑 1**：Blender 盒子房间 → `mp_nuketown_2020` 覆盖（只放出生点，不放人机）→ 然后做不打光的 mp_dome / mp_courtyard_ss 外壳。
4. **里程碑 1b（2026-12-04，已编译安装，未实测）**：自建 Blender 盒子房间 `mp_mapport_box`，工作目录 `work\m1b_box\`。
   - 场景脚本 `build_box_scene.py`：在 Blender 里建场景 `mp_mapport_box`（不动用户原来的场景），`build()` 建模，`export_glb()` 导出两个 glb 并另存 `mp_mapport_box.blend`。1 Blender 单位 = 1 游戏单位（英寸），Z 朝上，导出器转成 glTF 的 Y 朝上。
   - 布局：室内 1024×1024，墙高 256、厚 32，地板厚 16（顶面 z=0）；中间柱子 128×128×256，南北两段矮墙（高 48），东西两块铁皮隔板（高 72），四个木箱（两个高 48，两个高 112）。材质借 mp_studio：`wpc/concrete_floor_garage01`、`wpc/concrete_cinder_block_wall_clean`、`wpc/jun_art_wood_roughplank`、`wpc/metal_corrugated_clean_01`；UV 按世界坐标每 128 单位平铺一次。
   - `map_gfx.glb`：14 个网格，节点属性 `type=lit_opaque`；材质属性 `name=<游戏材质名>`；太阳光带 `sunlight=True`（强度 5 → 导出为 3415，和 mp_test 一样）。
   - `map_col.glb`（照 zm 示例的分法，实体都放在碰撞文件里）：地板 + 四面墙 `model=terrain`，9 个掩体各一个节点 `model=brush`；碰撞材质 `surfaceflags`=concrete / brick / wood / metal，`contentflags=solid`；实体有 worldspawn（`skybox_mp_studio`，重力 800）、mp_global_intermission、info_player_start；出生点 attacker 5（西）、defender 5（东）、all 12（散布）；`node_pathnode` 80 个（间距 96、离地 16，掩体 24 单位以内的格点跳过）。
   - zone / GSC / CSC 照抄 mp_test（只改文件名）。编译：`cd work\m1b_box; ..\..\tools\OAT_BSP_2.0\Linker.exe --load <BO2>\zone\all\mp_studio.ff mp_mapport_box`，日志 `link.log`，产物 169 KB，7 个「Missing asset」查找提示和 mp_test 完全一样。
   - Unlinker 回读（`unlinker_list.txt`）：资产种类和 mp_test 相同（6 个 BSP 资产 + 4 材质 + 天空盒）。解出的 mapents 里有 80 个 node_pathnode，每个出生点都展开成各模式的出生类（attacker/defender → tdm/ctf/dem/dom/res/sd 的 allies/axis 和 _start；all → dm/tdm/dom/multi_team 各 12）。
   - **已知限制**：Linker 对内置 `spawnpoint` 一律写 `angles "270 0 0"`，不管节点怎么转（mp_test 也一样，照样能玩）→ 出生朝向没法用这个方式设定。以后要设朝向，可以直接用 `classname=mp_tdm_spawn` 之类的实体（普通实体的 yaw 能正确转换，intermission 测到 `0 45 0`），未实测。
   - 安装：`%LOCALAPPDATA%\Plutonium\storage\t6\mods\mp_mapport_box\`（mp_mapport_box.ff + 外壳 mod.ff（`modshell\`，OAT 0.34.1）+ mod.json），新文件夹直接复制。
   - 测法（r5369，LAN 模式）：多人 → Mods 加载 mp_mapport_box → 控制台 `map mp_mapport_box` → 走一圈查碰撞（墙、柱子、矮墙能否翻越、箱子能否跳上去）和出生点 → 控制台 `g_connectpaths 1` → 加人机看寻路。
   - **v0.1 用户实测（2026-12-04）**：能进图，碰撞正常。两个问题：① 木箱、矮墙都不能翻越（再矮也不行）；② 子弹打上去有命中特效，但没有弹孔。人机没测（当时不知道命令）。
   - **翻越的做法（拆 mp_studio 碰撞得到，Unlinker 能把原版图拆成 `map_col.glb`）**：原版不是给掩体本身加标记，而是在掩体外另放刷子，材质 `mantle_on`（爬上去，71 个）或 `mantle_over`（翻过去，7 个）。标记：surfaceflags `noimpact, nomarks, nodraw, nonsolid, nocastshadow, mantleon|mantleover`，contentflags `interactible, detail`。刷子大多包住整个障碍物（例如 44×63×46 的刷子套住一个高 46 的东西）。
   - **v0.2（2026-12-04，已编译安装，未实测）**：`build_box_scene.py` 给每个掩体加一个外扩 2 单位的翻越刷子（每个刷子一个节点）：木箱（高 48）用 `mantle_on`，矮墙（48）和铁皮隔板（72，试一下这个高度能不能翻）用 `mantle_over`，高木箱（112）和柱子不加。回读的 `map_col.glb` 里有 2 个 mantle_on + 4 个 mantle_over 刷子，标记和原版一致。旧 ff 移到 `_archive\2026-12-04_old_mod_builds\mp_mapport_box_r5369\`。
   - **弹孔：未解决**。我们的画面材质和原版一样都没有 surfaceflags，碰撞材质也没有 nomarks；console_mp.log 里没有相关报错。怀疑是 OAT BSP 编译器建 GfxWorld 时少了弹孔要用的数据（cell / aabbTree 之类），源码里没找到编译器代码，未确认。排查办法：把原版 mp_studio 拆成 glb 再用同一个 Linker 编回去，看有没有弹孔——没有就是编译器的问题。
   - **加人机**：原版 `_bot.gsc::init()` 开局时读 dvar `bot_friends` / `bot_enemies`（都是 0 就不加），难度读 `bot_difficulty`。所以要在 `map` 之前设：`set bot_enemies 5`、`set bot_friends 4`、`set bot_difficulty 1`，再 `map mp_mapport_box`（或者在自定义游戏大厅里先设好人机再输 `map`）。
   - **v0.2 用户实测（2026-12-04）**：攀爬、翻越都正常（72 高的隔板也能翻）。人机能加进来，但完全不动、一直保持出生时朝天的视角。
   - **人机不动的原因**：`console_mp.log` 里那次进图时 `g_connectpaths` 还是 `0`，没有打印 "Connecting paths..."，`storage\t6\raw\maps\mp\` 下也没有 `mp_mapport_box.d3dbsp.paths`（僵尸图那次生成过 `zm_transit.d3dbsp.paths`，console_zm.log 里有 "Connecting paths..."）。r5369 是在**进图时**（G_InitGame）连路径并存 `.paths` 文件，所以 **`g_connectpaths 1` 必须在 `map` 之前设**，进图后再设没用。没有路径时，原版人机连「看向哪里」（`getvisiblenode`）都做不了，所以连头都不转。
   - **`.paths` 文件注意**：生成在 `%LOCALAPPDATA%\Plutonium\storage\t6\raw\maps\mp\mp_mapport_box.d3dbsp.paths`，以后进图直接读它。**改过寻路点后重编地图，要先删这个文件再重新生成**，否则会报 "Path node count mismatch"。
   - **朝天的原因 / v0.3（2026-12-04，已编译安装，未实测）**：Linker 对内置 `spawnpoint` 一律写 `angles "270 0 0"`（pitch 270 = 朝天）。v0.3 不再用 `spawnpoint` 键，改为按 Linker 的展开表直接写 classname 实体（attacker 13 类、defender 13 类、all 4 类，表在 `build_box_scene.py` 的 `SPAWN_CLASSES`），一共 178 个。普通实体的朝向会正确转换：回读的 mapents 里出生类数量和 v0.2 完全一样，角度变成 `0 <yaw> 0`（进攻方 0°、防守方 180°，FFA 点朝房间中心）。v0.2 的 ff 移到 `_archive\2026-12-04_old_mod_builds\mp_mapport_box_r5369\v0.2\`。
   - **v0.3 用户实测（2026-12-04）：通过**。出生视角水平；按「先 `set g_connectpaths 1` 再 `map`」进图后人机会寻路、会战斗。**里程碑 1b 完成**（流程：Blender 场景 → 两个 glb → BSP Linker → 新地图名 mod，在 r5369 上可玩）。
   - **弹孔（暂缓）**：用户确认 mp_maptest（mp_test）也没有弹孔，只有靶子和书架这两个模型上有。说明不是我们场景的问题，而是 BSP 编译器产出的世界几何（不是 xmodel）不出弹孔。以后再查。

5. **里程碑 2：移植 Shipment（2026-12-04 开始，用户指定优先）**，工作目录 `work\shipment\`。
   - 源文件：MW3 Plutonium 的 `storage\iw5\usermaps\mp_shipment\`（mp_shipment.ff 6.8 MB + iwd 63 张图 + _load）。ff 是 ZoneTool 格式：21 字节头（`IWffu100`、版本 2000、9 个 0）+ 一整个 zstd 帧。Python 没有 zstd，用 Node 24 自带的 `zlib.zstdDecompressSync` 解压（`tools\unz.js`）→ `src\mp_shipment.zone`（24.5 MB，2085 个资产，clipmap / comworld / glassworld / mapents / fxworld / gfxworld 各 1）。
   - 解压后的 XFile 有 9 个块大小（44 字节）。改包成标准未签名 IW5 ff（`tools\rewrap.js`）后，OAT 报 `invalid block 11`，GrayWolf 也读不到底 → 某个资产的序列化和原版 IW5 不同。
   - 已分析格式差异并编写转换器 `tools\convert_zone.py`（验收 `checks\check.py S`：重跑转换 → OAT 完整列出 → GrayWolf 导出地图）。
   - 后续计划：GrayWolf 导出世界网格 / 碰撞 / 静态模型 / mapents → 转成 `map_gfx.glb` / `map_col.glb`（沿用 1b 的出生点、寻路点、翻越写法）→ 材质贴图转 T6（mod.iwd）→ BSP Linker → `mods\mp_shipment`。
   - **格式转换完成（2026-12-04，验收 `check.py S` 通过）**：报告 `research\S_zonetool_iw5_format.md`。ZoneTool 和原版的差别：techset（41 个）、fx_map、com_map 的头被异或加密；18 个指针写成了 ZoneTool 自己堆上的地址（`0x5xxxxxxx`，在 phys_collmap.geoms、col_map_mp.staticModelList、FxElemDef.visuals 里）；rawfile 没压缩。`tools\convert_zone.py` 解密、把这些指针改成 -1、压缩 rawfile、修正块大小，再包成未签名 IW5 ff → `out\mp_shipment.ff`。OAT 能列出全部 2085 个资产；GrayWolf 能导出 `gw\mw3\maps\mp_shipment.glb`（世界网格按材质分，加上 1400 多个静态模型）、`.map_ents`、`.materials.json`。限制：com_map 的密钥只对这张图验证过；贴图要另外从 usermap 的 iwd 取（GrayWolf 只找 MW3 本体的 iwd，报 433 张没有像素）。
   - 检查过的内容：Blender 俯视图就是 Shipment 的布局（中间 2×2 四组集装箱）。GrayWolf 的 glb 单位是米（缩放 0.0254）。mapents 里**没有寻路点**，要自己生成；出生点有 dm / tdm / dom / ctf / sd / sab，各 8 个左右。
   - 下一步 v0.1 计划：① 世界网格 + 静态模型合并进 `map_gfx.glb`，碰撞先用同一套网格（terrain）；② iwd 贴图 → DDS → T6 材质，放进 mod.iwd（脚本批量转换）；③ 出生点按 T6 类名转换，寻路点用射线检测在地面上铺网格；④ 编译，装到 `mods\mp_shipment`。
   - **v0.1（2026-12-04，已编译安装，未实测）**，流程（都在 `work\shipment\`）：
     1. `tools\convert_zone.py` → `out\mp_shipment.ff`；GrayWolf 导出到 `gw\`（命令见上）。
     2. `tools\build_textures.py`（验收 `check.py T`）：202 个材质分类（opaque 141 / alphatest 13 / decal_blend 24 / decal_multiply 11 / decal_add 10 / 跳过天空、海面、shadowcaster 3），按 `templates\` 里 5 个 mp_studio 材质模板生成 `shp/<名>` 材质；180 张颜色贴图 IW5 iwi → T6 iwi（`ImageConverter --iw5` → `--t6`），改名 `shp_*` 避免和 BO2 原版重名。**会清空 `build\`**。本版只有颜色贴图，没有法线 / 高光。
     3. `tools\build_shipment_scene.py`（Blender，`build()` + `export_glb()` → `geo\`）：GrayWolf glb 是米制 → ×1/0.0254 回到游戏单位（已用出生点下方射线确认，地面 z≈193）。画面：世界网格 + 1370 个静态模型按材质合并，每节点 ≤ 6 万顶点，共 203 个节点。碰撞：世界网格中 opaque / alphatest 材质做 terrain（47416 三角形，上限 65535），静态模型每个做一个外包盒 brush（561 个；树、草、远处楼房、塔吊等不做；薄片最少 4 厚），高 16–80 的盒子加 mantle_on（193 个）。实体：出生点按 MW3 类名映射成 T6 各模式（sab 没有对应，sd 同时给 dem），射线贴地；寻路点 48 间距网格，检查净空后从出生点洪泛，1162 个，全部在围栏内。太阳方向取 worldspawn 的 sundirection，天空盒暂用 skybox_mp_studio。
     4. `tools\link_map.py`：拼 `link\zone_raw`（glb + 材质 / 贴图 + 1b 的脚本桩改名）→ BSP Linker（`--load mp_studio.ff`）→ Unlinker 回读 → mod 外壳（mod.ff 一个 rawfile；**mod.iwd = images\*.iwi 直接打 zip**）→ `dist\`。
   - **坑：Linker 只认 float 的 COLOR_0**（报 `Accessor for COLOR_0 has unsupported component type 5121`），Blender 导出总是 ubyte → `link_map.py` 的 `glb_color_to_float()` 导出后改写。顶点色要保留：地面的砂石 / 枯草贴花靠顶点 alpha 过渡。
   - 产物：`mp_shipment.ff` 17.2 MB（gfxworld / clipmap / comworld / mapents / gameworldmp / skinnedverts 各 1，材质 189，贴图 174），mod.iwd 32.7 MB（180 张）。日志只有那 7 个「Missing asset」查找提示。回读 mapents：每种出生类 8 个（sd 防守 16 个），角度 `-0 <yaw> 0`，z 贴地，node_pathnode 1162 个。
   - 安装：`%LOCALAPPDATA%\Plutonium\storage\t6\mods\mp_shipment\`（新文件夹）。测法同 1b：LAN 模式 → Mods 加载 mp_shipment → 控制台 `set g_connectpaths 1`、`set bot_enemies 5`、`set bot_friends 4`、`set bot_difficulty 1` → `map mp_shipment`。
   - 已知问题 / 待验证：没有原图的隐形墙（玩家可能爬上集装箱翻出围栏）；静态模型碰撞是外包盒（推车、车辆周围会比外观大）；没有光照烘焙；天空盒不对；没有小地图 / 载入图；gfx 网格没有共享顶点（glb 89 MB，以后可优化）。
   - **v0.1 用户实测（2026-12-04）**：贴图、碰撞、攀爬正常，人机寻路基本正常，帧数尚可；**5 个能进的集装箱在门口被挡住，跳也过不去**；小地图、载入图是棋盘格。
   - **v0.2（2026-12-04，已安装，未实测）**：用 `blender -b geo\mp_shipment_v01.blend --python tools\run_v02.py`（`--quick` 是低质量快速版，约 5 分钟，显卡满载）→ `py -3.12 -I tools\link_map.py` 生成。
     - 集装箱：门口被挡的原因没查清（Linker 生成碰撞时出的问题）。处理办法：在 `build_shipment_scene.py` 里配对 `me_cargocontainer_interiorwall` 的面，找出能进人的集装箱。这些集装箱的网格不再做 terrain 碰撞，改成 5 块 brush（两面墙、地板、顶、封闭端）。找到 8 个：5 个在场内，3 个在场外背景。
     - 光照：BSP Linker 不做 lightmap，所以世界光照只能靠顶点色。`tools\light_shipment.py` 的做法：
       - 长边细分后 Cycles 烘焙「太阳 + 天空」漫反射到顶点色。太阳高度 43°、方位 51.5°（约上午 10 点，偏暖白）。
       - 按 90 分位亮度归一，gamma 0.55，饱和度 0.65，下限 0.12。
       - 游戏内太阳强度从 v0.1 的 3415 改成 2（KHR light 的 `extras.intensity`）。
     - 天空：Blender MULTIPLE_SCATTERING 天空 + 程序生成的积云，渲成 6 面 1024 的立方体。贴到地图外的 6 个 unlit 方片上（材质 `shp/sky_*`，模板是 mp_studio 的 `wpc/stu_light_celing`，scaleRGB 为 1）。
     - 调色：`scripts\vision\mp_shipment.vision`，基于 nuketown，暗部和中间调偏冷。由 `scripts\maps\mp\mp_shipment.gsc` 的 `visionsetnaked` 启用。这个 gsc 还会调用 `setupminimap`，并设置 `compassmaxrange 1800`。
     - 小地图：俯视正交渲染，北朝上，两个 `minimap_corner` 取寻路点外包方框外扩 300。用 nuketown 的 compass 材质模板，图像 512²。
     - 载入图：用烘焙后的效果渲染（`tools\redo_loadscreen.py` 可以单独重出），2048×1024。用 patch_mp 的 `loadscreen_mp_raid` 材质模板。小地图和载入图都放在 mod.ff 里。
     - 预览贴图：GrayWolf 没有导出像素，用 `tools\extract_preview_textures.py` 从 MW3 iwd 转出 183 张 DDS 到 `build\tex_dds`，供 Blender 烘焙和渲染使用。
     - 产物：`mp_shipment.ff` 23.5 MB（多了 6 个天空材质和贴图）；mod.ff 2.8 KB（vision、小地图、载入图）；mod.iwd 37.0 MB（188 张）。旧版移到了 `_archive\2026-12-04_old_mod_builds\mp_shipment_v0.1\`。
     - 首次进图报 "Path node count mismatch in bsp file"：v0.1 生成的 `%LOCALAPPDATA%\Plutonium\storage\t6\raw\maps\mp\mp_shipment.d3dbsp.paths` 记的是 1162 个节点，换集装箱碰撞后变成 1159 个。已把旧文件移到上面的 archive 目录。**以后每次重编并安装 Shipment，都要同时移走这个 .paths 文件**，进图时再用 `set g_connectpaths 1` 重新生成。
     - **v0.2 用户实测（2026-12-04）**：集装箱能进了；天空和光照效果不错；小地图、载入图正常。问题：
       - 集装箱背光面极黑；东边大楼离远了也会变黑；
       - 地图东北方向有空气墙，只能蹲着走（不确定 v0.1 是否已经有）；
       - 用户想要的是 v0.2 第一版载入图那种偏白、明亮的码头画面（源场景 AgX 渲染）。
   - **v0.3（2026-12-04，已安装，未实测）**：
     - 光照：
       - 判断是近处有实时太阳，超出阴影图范围后只剩烘焙的顶点色，所以背光面和远处都太暗（官方 Nuketown 不设雾，排除雾的原因）。
       - 烘焙曲线改为 GAMMA 0.55→0.42、FLOOR 0.12→0.30，BAKE_SUN 8→6（天光占比更高），游戏太阳强度 2→1。
       - 注：glb 里太阳颜色仍是 1,1,1，SUN_COLOR 没有导出。
     - 空气墙诊断：
       - 静态检查 map_col.glb，东北方向没有大块 brush 或三角形。
       - 子代理读了 LJW Linker 源码：brush 平面距离被取了 `fabs`，每个 brush 都会做成凸包；terrain 分区最多 2 个相邻三角形；没找到能直接解释的原因。
       - 所以在 `mp_shipment.gsc` 里加了 `colscan()`：进图 3 秒后按 48 网格做 `playerphysicstrace`（从 z700 向下找地面，从 z196 向上到 266），可疑格写进 games_mp.log 的 `SHPCOL` 行；`set shp_colscan 0` 可关闭。
       - 结果用 `py -3.11 -I tools\colscan_report.py` 叠加到小地图 → `build\art\colscan.png`。
     - 安装：v0.2 文件、v0.2 的 .paths 和测试日志已移到 `_archive\2026-12-04_old_mod_builds\mp_shipment_v0.2\`。
     - **v0.3 用户实测**：整体亮度合格。问题：
       - 背光面仍是纯黑，远处楼房全黑；
       - 地图被西北—东南对角线分开，东北一侧头顶都有空气墙（略倾斜，西北高；只能蹲）；
       - 西面红色集装箱通道朝西南的入口有空气墙；东南黄色废车翻不过去；
       - 帧数约 115（其他图能到 240 上限）。
       - colscan 结果：玩家盒子的物理检测在开阔地完全没碰到这块空气墙。日志里从 v0.1 起就有人机 MOD_DROWN 死亡。
   - **v0.4（2026-12-04，已安装，未实测）**：
     - **光照改成 unlit**。官方 lit 世界着色器的环境光和远处太阳可见度都从 lightmap 取，而 BSP Linker 不写 lightmap，所以阴影面和超出阴影图范围的地方都是 0。
       - `link_map.py` 的 `to_unlit()` 把 lit 材质换成 unlit 模板：opaque → `wpc_unlit_replace`；alphatest → `mc_unlit_alphatest`（common_mp，模板 `templates\unlit_alphatest.json`）；blend → `wpc_unlit_blend`（mp_raid，`templates\unlit_blend.json`）。保留原 colorMap、剔除面和表面位。
       - glb 节点 `lit_*` 改成 `emissive_*`；Linker 额外 `--load mp_raid.ff common_mp.ff`。
       - unlit 输出 = 贴图 × 顶点色 × scaleRGB（vs/ps 的 COLOR0 已确认），游戏画面应该和 Blender `preview_baked_*` 一致。
       - 曲线改为 TOP 1.0、GAMMA 0.40、FLOOR 0.34。玩家仍由太阳（强度 1）照亮。
     - **空气墙**。LJW Linker 的 brush 面距离用了 `fabs`，所有面（包括轴向面）都写进 sides。trace 会被 brush 包围盒裁掉，但点内容检测（溺水、站立）很可能不裁，于是：
       - 193 个 mantle brush（contents interactible|detail）膨胀成幽灵体积 → 改成 terrain 三角形（不受影响）；
       - 旋转的 brush 会填满整个包围盒 → `emit_brush()` 把超出面积 > 600 的旋转 brush 沿长轴切成 12 单位宽的轴对齐条（1532 块）。
       - 这是推断，引擎这一侧没有验证。
     - 帧数：顶点加密边长 32/192 → 48/288。
     - 安装：v0.3 文件、.paths 和测试日志已移到 `_archive\2026-12-04_old_mod_builds\mp_shipment_v0.3\`。寻路点 1145 个。
     - **v0.4 用户实测**：
       - 背光面和楼房不黑了，亮度好，但完全没有阴影（像到处都是假光源）；
       - 空气墙完全没有改善；
       - 帧数约 310（之前的 115/120 是锁帧）。
   - **v0.5（2026-12-04，已安装，已实测）**：
     - 找到光照的根本原因：`export_glb()` 用 glTF 默认的 `export_vertex_color="MATERIAL"`，v0.2–v0.4 的 COLOR_0 全部是 1.0，烘焙结果从来没进过游戏。
     - 改为 `NAME` + `"Color"` 后，用 `tools\reexport_glb.py` 从 `geo\mp_shipment_v04_baked.blend` 重新导出。
     - 安装：确认进程关闭后，将 v0.4 的 4 个 mod 文件移至 `_archive\2026-12-04_old_mod_builds\mp_shipment_v0.4\`（保留 mod 文件夹内日志和原 `.paths`，寻路点同为 1145 个），再复制 `dist\` 的 4 个文件到 `%LOCALAPPDATA%\Plutonium\storage\t6\mods\mp_shipment\`。
     - **v0.5 用户实测（2026-12-04）**：
       - 烘焙阴影生效，集装箱和整体冷调质感不错；但地面出现明显三角形块状明暗（原因：`MeshAcc` 未焊接顶点、`densify` 在未焊接三角上切分且草丛未关投影，导致相邻三角各采不同阴影，后续修）。
       - 天空上方蓝天白云满意，但地平线雾气过亮刺眼（后续调低）。
       - 空气墙表现与 v0.4 完全一致；`cg_drawViewpos` 不存在、`viewpos` 未在控制台打印。
     - **之后由 Gemini 接手，交接文档 `work\shipment\HANDOFF_SHIPMENT.md`。**
   - **空气墙二分与二进制补丁测试版（`mp_shipment_t1`–`t4`，2026-12-04，已安装，未实测）**：
     - 离线解析 v0.5 `mp_shipment.ff` 的 `clipMap` 确认：① `triEdgeIsWalkable` 16,040 字节全为 `0x01`（位图打包问题，约 75% 边不可行走）；② 9,716 个 brush 平面中有 4,827 个负偏移平面被 `fabs(dist)` 反转了符号；③ brush AABB 无异常、11 个 `leafbrushNodes` 和 25 个 `cNode_t` 分割面均正常。`CharForge\t6ff.py` 已实测能逐字节复现 Linker 输出的 `mp_shipment.ff`。
     - 用 `tools\build_airwall_bisect.py` 构建并安装 4 个独立新 mod 文件夹（复用 `dist\` 的 `mod.ff`/`mod.iwd`，保留 1145 寻路点，不动原 `mp_shipment` 与 `.paths`），均含内置 GSC 实时坐标显示（`iprintln`）与按 F 键标记（`SHPMARK` 写入 `games_mp.log`），均通过 `gsc_check.py` 与 OAT `Unlinker --list` 校验（注意 OAT Unlinker 按 `.ff` 文件名推导解密种子，须命名为 `mp_shipment.ff`）：
       - `mp_shipment_t1`：全量碰撞 + 二进制补丁（`triEdgeIsWalkable=0xFF` + 修复全部 4,827 个 `fabs` 反转平面符号）。
       - `mp_shipment_t4`：全量碰撞 + 仅补丁 `triEdgeIsWalkable=0xFF`。
       - `mp_shipment_t2`：去掉全部 1,532 个 brush（`numBrushes=0`，仅留 42,768 三角形 terrain），无补丁。
       - `mp_shipment_t3`：仅保留 2 个三角形的水平地板 terrain（`z=192`）+ 全部 1,532 个 brush，无补丁。
     - **二分实测与根因定案（2026-12-04）**：
       - `t1` 无修复 → 排除 `triEdgeIsWalkable` 与 brush `fabs(dist)`；跳过 `t4`。
       - `t2`（0 brush）：红集装箱通道打通、黄车失碰、进集装箱掉出地图（底板是 brush），但东南头顶空气墙仍在 → **头顶空气墙在 terrain**。
       - `t3`（2 三角平地 terrain + 全 brush）：**头顶空气墙彻底消失**，红集装箱仍堵、黄车土包失碰、全封闭集装箱部分面可穿模。
       - 解析编译后的 `clipMap` 彻底查明三大根因：
         1. **头顶空气墙（644 个幽灵四面体）**：T6 引擎将每个 `CollisionPartition` 视为其 `uinds` 顶点的 **3D 凸包**；LJW OAT BSP 2.0 合并共边三角形时不检查共面性，把 `shp/me_cinderblock_wall2` 外围墙 90° 拐角合成巨大斜顶四面体（`part[13290]` 体积 7,558 万、`part[13247]` 体积 1,955 万立方英寸，斜穿半张场地 `z=216..272`）。
         2. **红集装箱通道被堵**：南北两座斜放红集装箱（`contbrush_01`、`contbrush_06`）两头皆通、无 `interiordoor`，但 `find_containers()` 误判为单头封闭（`closed=-1`）并在一端生成了 17 块 `contbrush_01_end*` / `contbrush_06_end*` 实心 brush。
         3. **车辆难翻越**：西南黄车（`yeldest_0186`）坐落在土包上，OBB 顶高达到 `z=277`（高度 87 > 80），既未生成 `mantle_on` 又是 85 英寸直墙；东南绿车（`greendest_0083`）顶高 `z=258.3`（离地 66 英寸）偏高。
   - **碰撞全修测试版（`mp_shipment_t5`，2026-12-04，已安装，已实测通过）**：
     - 用 `tools\build_t5_colfix.py` 构建并校验安装（新文件夹 `%LOCALAPPDATA%\Plutonium\storage\t6\mods\mp_shipment_t5\`，复用 `dist\` 的 `mod.ff`/`mod.iwd`，不动原 `mp_shipment` 与 `.paths`）：
       - 对所有 terrain 非共面硬边（`dot < 0.999999`）沿组内面内切向微拆 `0.1"`（2.5 mm），彻底阻断跨面合包：`vertCount=57,996`（< 65,535），4 顶点分区最大厚度降到 `0.04784"`（最大体积 `240.56`），原有 644 个幽灵四面体全部消除。
       - 移除 17 块红通道误封口 brush（`numBrushes: 1532 → 1515`）。
       - 压低黄车（`z<=252`）与绿车（`z<=248`）碰撞高度，并为西南黄车补上 `mantle_on` 碰撞盒。
     - **用户实测（2026-12-04）：全部正常**（头顶空气墙消失、红通道两头贯通、全封闭集装箱不再穿模、黄车土包与两车翻越均正常）。之后将 `mp_shipment_t1`–`t5` 内的 4 个 mod 文件归档至 `_archive\2026-12-04_old_mod_builds\mp_shipment_bisect\`（保留原文件夹）。
   - **v0.6（2026-12-04，已安装，已实测通过）**：
     - 碰撞修复全合入正式流水线（`build_shipment_scene.py` + `link_map.py`）：
       - `find_containers()` / `container_brushes()` 仅在检测到 `interiordoor` 时生成封闭端 brush（不再误封两头通的红通道）；
       - 压低黄车（`z<=252`）与绿车（`z<=248`）碰撞高度，黄车自动补上 `mantle_on`；
       - `link_map.py` 内置 `split_terrain_sharp_edges()` 与 `verify_clipmap()` 离线校验（`brushes=1507`、`verts=58,004 < 65,535`、`max_vol=240.56`、`max_thick=0.04784"`、`pathnodes=1148`）。
     - 画面与光照三项修复（`light_shipment.py`）：
       - **地面三角碎块消除**：`_split_long()` 细分前按 `0.02"` 焊接顶点消 T 型缝、`EDGE_IN` 加密 `48→28`、关闭低矮草丛投影、烘焙后按同顶点且面法线夹角 `< 45°` 平滑均值，预览图地面阴影过渡顺滑。
       - **草地死黑 bug 修复**：修正 `NO_DENSIFY` 误匹配地面（`ch_grass_02`）的问题，并修复 `apply_light()` 零光色度除法把 `FLOOR=0.34` 误乘成 `0.119` 的 bug（`COLOR_0` 1% 分位从 `0.119` 升至 `0.328`），草木暗部恢复自然。
       - **地平线压暗**：`aerosol/dust_density` 降为 `0.35`、`ground_rgb=(2.4,2.7,3.2)` 并加地平线平滑衰减，压掉纯白过曝雾带。
     - `mp_shipment.gsc` 默认关闭 `shp_colscan`（`0`）。寻路点由 `1145` 增至 **`1148`**。
     - 安装与实测（2026-12-04）：v0.5 及旧 `.paths` 归档至 `_archive\2026-12-04_old_mod_builds\mp_shipment_v0.5\`，用户进图实测反馈全部正常（阴影、色调、碰撞、人机均正常）。
   - **v0.7（2026-12-04，已安装，已实测）**：
     - 复用 v0.6 已烘焙 `geo\map_gfx.glb`（未重跑 GPU 烘焙），仅重构 `map_col.glb`（`src_scene()` 增加 `sc.view_layers[0].update()` 修复非活跃场景缩放、`build(do_gfx=False)` 与 `export_col_glb()`），新增 `tools\killstreak_ents.py`。
     - **外围防出界空气墙**：沿围栏与墙体（内侧 `X ∈ [-760, 736], Y ∈ [-632, 768]`，外侧 `X ∈ [-768, 744], Y ∈ [-640, 776]`，`Z ∈ [180, 900]`）添加 4 对独立 `terrain` 空气墙（`clip_player_ai`，`playerclip | monsterclip | detail`，无 `vehicleclip`/`solid`），防止翻集装箱跳出地图且不挡无人机或子弹。
     - **路径点清理**：因围栏阻挡，寻路洪泛自然收敛至场地内，路径点由 `1148` 收紧至 **`575`**（`X ∈ [-700, 692], Y ∈ [-575, 721]`），清除场外 573 个泄漏路点。
     - **BO2 连杀奖励全适配**：
       - `script_struct`：`air_support_height` (`z=1250`)、`qrdrone_height` (`z=780`)、`remote_mortar_height` (`z=4500`)；
       - `heli_height_lock`（`model="*1"`，`submodels=2`）覆盖 `[-1600,1600] x [-1532,1668] x [-100,950]`，用于龙炎无人机放置与护卫无人机限高；
       - 地狱风暴导弹 `remoteMissileSpawn` × 5；直升机 / 隐身 / VTOL / 空投图谱（`heli_start` × 4 含 `primary`、`heli_dest` × 2、`heli_loop_start`、`heli_gunner_loop_start`、`heli_attack_area` × 4、`heli_leave` × 4、`heli_crash_start`，全在 `±12817` 天空盒内）；
       - 疣猪攻击机 `warthog_start` 20 节点 `info_vehicle_node` 闭环双趟掠过场地；
       - K9 军犬：`dog_spawner`（`actor_enemy_dog_mp`）、8 `spawn` + 8 `exit` 路径点，并在 `mp_shipment.zone` 从 `mp_studio.ff` 链接 `enemy_dog_mp.gsc/.csc`、`character_mp_german_shepherd.gsc/.csc` 与 `german_shepherd` 模型。
     - `mp_shipment.gsc` 新增 `shp_giveks` 调试发放辅助（`gsc_check.py` `OK`）。离线校验：`brushes=1508 verts=58,036 (<65,535) tris=42,796 parts=23,123 submodels=2 max_vol=240.56 max_thick=0.04784" pathnodes=575`、`mapents=922`（0 断链/重复键）。
     - 归档与安装：v0.6 的 4 个 mod 文件及旧 `mp_shipment.d3dbsp.paths`（283,034 B）归档至 `_archive\2026-12-04_old_mod_builds\mp_shipment_v0.6\`，v0.7 安装至 `%LOCALAPPDATA%\Plutonium\storage\t6\mods\mp_shipment\`。
     - **用户实测反馈（2026-12-04）**：绝大多数连杀奖励与防出界/寻路正常工作，仅发现两项需调优及一项待后续修复的已知问题：
       1. 疣猪攻击机每轮扫射间隔过短（转弯回环太小）；
       2. 护卫无人机飞行高度仅约 1 个集装箱高（`heli_height_lock` 盒底延伸到了地面导致 `getheliheightlockheight()` 下压）；
       3. **待修 backlog**：人物/动态模型当前完全不受地图阴影影响（需后续排查 `lightgrid` / 动态光照与阴影投射数据后修复）。
     - 备份：`tools\*.bak_1204v6`、`scripts\mp_shipment.gsc.bak_1204v6`。
   - **v0.8（2026-12-05，已安装，待实测）**：
     - `tools\killstreak_ents.py`：
       - **护卫无人机高度修复**：参照原版 `mp_studio.ff` `cmodel[73]`，`heli_height_lock` 改为悬空高空薄板（`origin=(0, 68, 920)`、局部 `[-1600,1600] x [-1600,1600] x [-40, 40]` -> 世界 `Z ∈ [880, 960]`），使 `getheliheightlockheight()` 悬停在玩家上方 ~700" 处；
       - **疣猪扫射间隔翻倍**：`_warthog_nodes()` 扩展为 23 节点大回环（外环扩展至 `±22,800`、`speed="240"`），半圈折返时间拉长至 2 倍以上。
     - 备份：`tools\killstreak_ents.py.bak_1204v7`、`tools\link_map.py.bak_1204v7`。
     - 安装（2026-12-05）：确认无游戏进程后，v0.7 的 4 个 mod 文件归档至 `_archive\2026-12-04_old_mod_builds\mp_shipment_v0.7\`，v0.8 自 `dist\` 安装（MD5 一致），保留 575 点 `.paths`，无需重跑 `g_connectpaths 1`。待测：护卫无人机高度、龙炎无人机能否放置、疣猪间隔、隐身直升机 `helicopter_comlink_mp`。
   - **v0.8 实测通过（2026-12-05）**：护卫无人机高度、龙炎无人机放置、疣猪间隔、隐身直升机均正常。新发现：所有动态实体（人物 / 直升机 / 军犬 / 哨戒机枪）亮度恒定、不受地图光影响。
   - **v0.9-lg 光照网格补丁（2026-12-05，已安装，待实测）**：原因是 BSP Linker 写出占位 `GfxLightGrid`（`rowDataStart` 全 0、60000 条相同 entry、4096 条相同的最亮白色颜色）。逆向 `t6mp.exe`（采样链 `0x75bb80` → `0x75b860` → `0x75b4b0`）得到引擎真实格式：`rowDataStart` 单位 4 字节（`0xffff` = 空行）；行头 `colStart,colCount,zStart,zCount`(u16) + `firstEntry`(u32) + RLE 记录 `[colRunLen,zRunLen,zStartOffset]`；`coeffCount==0` 用 `colors[colorsIndex]`（56 个 rgb，线性亮度 `(v/255)^2*32`）；`entry.visibility` = 太阳可见度 0..255；网格外 = 全日照 + `colors[0/1]`。开源分支的格式与引擎不一致。
   - 工具（`work\shipment\tools\`）：`lightgrid_bake.py`（Blender 无界面，对 `map_col.glb` 做 BVH 射线：64×64×20 格点，世界 X/Y -1024..1024、Z 0..1216，太阳 5 条射线 + 天空 16 条余弦射线，固体内部格点用相邻空气点填充）、`lightgrid_patch.py`（在原字节范围内重切四块数组，zone 大小与偏移不变，只改 3 个计数）、`lightgrid_verify.py`（独立按引擎算法回读：4000 个采样 0 不一致）。环境光 0.08..0.50（按天空可见度，环境变量 `LG_AMB_MIN` / `LG_AMB_MAX`）。
   - 安装：v0.8 的 `mp_shipment.ff` 归档到 `_archive\2026-12-05_old_mod_builds\mp_shipment_v0.8\`，装入 `work\shipment\lg\mp_shipment.ff`（MD5 `a6271fcd…`）。重新链接会还原占位网格，需重跑 `lightgrid_patch.py`。
   - **v0.9-lg 实测通过（2026-12-05）**：实体有地图明暗；剩余问题：实体不在世界表面投射影子。
   - **v0.9-shadow（2026-12-05，已安装，待实测）**：原因 = 无光照世界着色器 `wpc_unlit_replace` 不采样太阳阴影贴图（对 `common_mp` / `mp_studio` 技术集与像素着色器反汇编）。找到不依赖 lightmap 的原版 lit 技术集 `mc_sw4_3d_phong_bakedlighting_q65j9w91`（环境光 = 顶点色 × `BakedLightingIntensity`，漫反射 = N·L × 阴影贴图可见度 × 太阳 + 环境光）。`link_map.py` 环境变量 `SHADOW_RECV=1` 把 141 个不透明世界材质改成它（模板 `templates\bakedlit.json` = 原版 `mtl_veh_t6_air_fa38_cockpit_baked_low`，高光 / 反射 0、平法线，`BAKED_INTENSITY` 默认 0.6），对应 glb 节点保持 `lit_opaque`；alphatest / blend 仍 unlit；`LINK_OUT` 改输出目录。未验证：世界顶点切线是否有效、世界绘制是否填远处太阳可见度。
   - 产物：`work\shipment\dist_shadow`（链接通过）+ 光照网格补丁 → `lg\mp_shipment_shadow.ff`（MD5 `87711f15…`）已装入；上一版（只有光照网格）= `lg\mp_shipment.ff`（`a6271fcd…`）可随时拷回回滚。整体亮度 / 对比度会变（顶点色改线性环境光并多一份太阳项），用 `BAKED_INTENSITY` 调。
   - **v0.9-shadow1 实测（2026-12-05）**：实体有影子，但换了 bakedlit 的世界材质大多变灰蓝（草 / 地表无光照材质正常，影子只投在换了材质的物体上）；另要求降低直视太阳时的天空亮度。
   - **v0.9-shadow2（已安装，待实测）**：灰蓝原因未确认（材质 JSON 检查无误），怀疑两个法线槽用 `$identitynormalmap` 被该着色器解成偏斜法线 → 改用模板自带的 `global_normal_flat_16x16`。天空：`tools\sky_tonemap.py` 对 6 面天空贴图做软膝压缩 + 太阳 40° 锥角内最多压暗 30%（峰值 1.00 → 0.72；原 png 不动，旧 dds 存 `.bak_1205`）。装入 `lg\mp_shipment_shadow2.ff`（MD5 `04e4b234…`）+ `dist_shadow\mod.iwd`（MD5 `476c7cdd…`）；上一版归档 `_archive\2026-12-05_old_mod_builds\mp_shipment_v0.9shadow1\`。若仍灰蓝需反馈：纹理细节在但偏色，还是纯色无纹理。
   - **v0.9-shadow2 实测（2026-12-05）**：换成 bakedlit 的世界材质几乎丢光颜色，只剩灰蓝和隐约纹理，平整法线图无效 → 放弃 `mc_sw4_3d_phong_bakedlighting`。
   - **v0.9-shadow3（已安装，待实测）**：`SHADOW_RECV=1 SHADOW_MODE=lit` 保留原版 `mc_lit_sm_r0c0` 世界材质（v0.3 颜色正常，当时背光面纯黑是占位光照网格造成，现已是真实网格），产物 `dist_shadow_lit` + 光照网格补丁（回读 0 不一致），装入 `lg\mp_shipment_lit.ff`；shadow2 的 ff 归档 `_archive\2026-12-05_old_mod_builds\mp_shipment_v0.9shadow2\`。预期：世界比烘焙版更暗 / 对比更高，用 `LG_AMB_MAX` 调光照网格环境光后重跑 `lightgrid_patch.py`。
   - **v0.9-shadow3 实测（2026-12-05）**：lit 世界材质纹理正常、有影子，但背光面纯黑、远处房屋又变黑（用户：整体亮度不要动）；天空太阳处压得发灰。原因（推断，与 v0.3 吻合）：`mc_lit`（lprobe）的环境光 / 远处太阳可见度来自每次绘制传入的模型光照坐标，世界静态面拿不到 → 0。
   - **v0.9-shadow4（已安装，待实测）**：技术分析：世界技术集 `wpc_lit_sm_r0c0_73z9fq5w` 从光照贴图 t13 取环境光 / 方向光 / 远处太阳可见度（三带，坐标 `(u, v/3+k/3)`；原版 lightmap = 512×3072 RGBA8 无 mip 非 sRGB）；Linker 写 `,$gray` 引用 + lmapCoord (0,0)，均匀灰图推算为均匀环境光、无方向项、远处太阳可见度≈1，故先不自制贴图。`SHADOW_MODE=wpc`：材质只改 `techniqueSet` + `gameFlags` 加 `"2"`。产物 `dist_shadow_wpc` + 光照网格补丁（回读 0 不一致），已装入 `lg\mp_shipment_wpc.ff` + `dist_shadow_wpc\mod.iwd`（天空改轻：峰值 0.91）；shadow3 已归档到 `_archive\2026-12-05_old_mod_builds\mp_shipment_v0.9shadow3\`。风险：烘焙顶点色被引擎光再乘一次，可能偏亮、阴影更暗（可把顶点色往白色拉）；`$gray` 实际数值未验证。
   - **v0.9-shadow4 实测（2026-12-05）**：此前问题全部修好；新问题：人物在室内 / 集装箱后和空地一样亮；实体影子投不到地板。
   - **v0.9-shadow5（已安装，待实测）**：原因 1（zone 里确认）：Linker 写的 `GfxWorld.shadowGeom[0..1]` 的 `surfaceCount` = 233 但 `sortedSurfIndex` 全 0 → 太阳阴影图只画 0 号表面，世界不投影，阴影图范围内的实体太阳可见度恒为 1（光照网格的太阳可见度只在阴影图范围之外使用）。原因 2：地面的 24 个混合层（碎石 / 草 / 沥青补丁，`wpc_lit_sm_b0c0`）被改成无光照混合盖在有光照的地面上，遮住了影子。修复：`lightgrid_patch.py` 的 `fix_shadow_geom()` 把太阳那一项填成 `litSurfsBegin..litSurfsEnd`（光照不透明表面，0..163），数组长度不变；天空 / 自发光 / 透明表面故意不列入（天空盒进阴影图会整个场景发黑）；`link_map.py` 的 `SHADOW_MODE=wpc` 保持混合材质为 lit。产物 `lg\\mp_shipment_wpc2.ff`（MD5 `e7685770…`）+ `dist_shadow_wpc2\\mod.iwd`，shadow4 归档 `_archive\\2026-12-05_old_mod_builds\\mp_shipment_v0.9shadow4\\`。未验证：id 的索引空间（本图恒等，无差别）、世界开始投影后可能的自阴影 / 噪点、地面颜色可能略变。
   - **v0.9-shadow5 实测（2026-12-05）**：地板影子正常、其余都正常；人物在室内 / 集装箱后仍和空地一样亮（`shadowGeom` 填充无效）。
   - **v0.9-shadow6（已安装，待实测）**：逆向确认：太阳阴影只收集 `[litSurfsBegin,End)` 和 `[emissiveOpaqueBegin,End)`（`0x76e800` → `0x76e5a0`），要求 `surfaceVisData[1+级联][i]` 和 `surfaceCastsSunShadow[i]`（每表面 1 字节）；这两个数组由引擎 `0x751d80` 运行时填：`castsShadow = 材质 gameFlags & 0x40`，`castsSunShadow = castsShadow && GfxSurface.flags & 1`；`shadowGeom` 不用于太阳。Linker 把 233 个表面的 `flags` 全写 0 → 没有任何表面进太阳阴影图。修复：`lightgrid_patch.py` 的 `fix_surface_flags()` 把光照不透明表面（0..163）的 `GfxSurface.flags`（每项 0x50 字节，偏移 +0x37）置 bit0，天空（emissiveOpaque）保持不置位；只改 164 字节，zone 长度不变。产物 `lg\\mp_shipment_wpc3.ff`（MD5 `181aa15d…`），shadow5 归档 `_archive\\2026-12-05_old_mod_builds\\mp_shipment_v0.9shadow5\\`。未验证：后端深度渲染、可能的自阴影噪点、阴影图范围外靠光照网格太阳可见度。
   - **v0.9-shadow6 实测（2026-12-05）**：人物在遮挡后变暗（已修好）；新问题：集装箱门面出现一道道错误阴影（铰链 / 锁杆凸出门面往门上投影）；迷你地图需逆时针转 90°。
   - **v0.9-shadow7（已安装，待实测）**：`link_map.py` 在 `SHADOW_RECV` 下让 `mtl_cargocontainerdoorhinge*`（4 个）和 `mtl_cargocontainerlockingbar` 去掉 `CASTS_SHADOW`（`NO_CAST_PREFIXES`，其他细小零件投怪影可往里加前缀）；`tools\\minimap_rotate.py` 把 `compass_map_mp_shipment.dds` 逆时针转 90°（`np.rot90 k=1`，方向为推算、未目测；`MINIMAP_ROT90=-1` 为顺时针；只转图片，边角实体没动；旧 dds 存 `.bak_1205`）。产物 `lg\\mp_shipment_wpc4.ff`（MD5 `3582c63e…`）+ `dist_shadow_wpc3\\mod.iwd`（MD5 `7119fbd0…`），shadow6 归档 `_archive\\2026-12-05_old_mod_builds\\mp_shipment_v0.9shadow6\\`。
   - **v0.9-shadow7 实测（2026-12-05）**：迷你地图旋转正确（完成）；门面斜向虚影无变化（铰链 / 锁杆不是源头）。用户观察：像是门框凸出的一圈没投影，只有安装在门上的东西在投影。
   - **v0.9-shadow8（诊断版，已安装，待实测）**：`link_map.py` 的环境变量 `NO_CAST`（逗号分隔材质前缀）设定不投影名单；本版 = 铰链 / 锁杆 + 三色外门 + 外门 / 内门材质。读法：条纹消失 → 门板是源头（保留门框投影，另找温和方案）；条纹还在 → 来源是门框或其他表面（可能是阴影图偏移问题）。产物 `lg\\mp_shipment_wpc5.ff`（MD5 `143bcb55…`），shadow7 归档 `_archive\\2026-12-05_old_mod_builds\\mp_shipment_v0.9shadow7\\`。
   - **v0.9-shadow8 实测（2026-12-05）**：门面虚影仍在。zone 逐字节对比 shadow7 → shadow8 只有 5 字节不同（5 个门材质 gameFlags `0x52` → `0x12`，即 `CASTS_SHADOW` 已清），说明标志修改有效，门板 / 铰链 / 锁杆不是源头；推测竖杠是集装箱 trim 材质。
   - **v0.9-shadow9（诊断 2，已安装，待实测）**：`NO_CAST` 再加 `me_cargocontainer_exttrim*`、三色 `trim*`（共 26 个材质）。产物 `lg\mp_shipment_wpc6.ff`（MD5 `7014e9d2…`），shadow8 归档 `_archive\2026-12-05_old_mod_builds\mp_shipment_v0.9shadow8\`。读法：虚影消失 → trim 在投影；仍在 → 来源是集装箱墙面本身或阴影图精度 / 偏移伪影（下一步：在地图 gsc 里设 `sm_polygonOffsetBias` / `sm_sunSampleSizeNear` 等 dvar，并看其他朝向的面）。
   - **v0.9-shadow9 实测（2026-12-05）**：门、铰链、锁杆、trim 都不投影，门面虚影仍在 → 不是引擎实时太阳阴影。数据：蓝门材质的烘焙顶点色亮度 0.33..1.00，只有约 3785 个顶点（每扇门约 120 个），烘焙时铰链 / 竖杠阴影边缘被三角形插值成斜带，lit 技术集（顶点色平方）使其明显。
   - **v0.9-shadow11（已安装，待实测）**：`link_map.py` 的 `FLATTEN_MATS`（默认三色外门 + 外门材质）在 `glb_fix` 里对 `COLOR_0` 做空间中值滤波（半径 `FLATTEN_RADIUS` = 48 单位，同一图元，alpha 不动）；按连通块取中值无效（687 个小碎块），已废弃。`NO_CAST` 默认清空，门 / 铰链 / 锁杆 / trim 恢复投影。产物 `lg\mp_shipment_wpc8.ff`（MD5 `23df1842…`），上一版（连通块版）归档 `_archive\2026-12-05_old_mod_builds\mp_shipment_v0.9shadow10\`。未验证：半径 48 是否合适；其他同类低面数烘焙阴影需把材质加进 `FLATTEN_MATS`。
   - **v0.9-shadow11 实测（2026-12-05）**：门板变成一大块阴影，用户认可。
   - **v0.10 目标点（已安装，待实测）**：新增 `tools\gametype_ents.py` + `tools\run_col.py`（只重建碰撞 / 实体 glb）。据点：3 个 `trigger_radius flag_primary`（半径 160、高 128、`script_label _a/_b/_c`、`script_index 1..3`、`script_gameobjectname "dom onslaught"`、模型 `mp_flag_neutral`）：A 绿车旁 (467,-404)、B 田字格中间路口 (0,62)、C 与 A 过中心对称 (-467,528)；3 个 `flag_descriptor`（flag1↔flag2↔flag3）。热点：5 个 `trigger_multiple koth_zone_trigger`（带碰撞盒的实体）+ `koth_zone_center`：路口 220×220×120，4 个单向开口集装箱（`colbrush_me_cargocontainersingleface_green_0037/39` 左侧封口朝北、`_0041/42` 右侧封口朝南）中心 (-708,82)、(-608,82)、(576,95)、(680,95)，盒 84×230×96。`link_map.py` 的子模型检查改为 7，直升机高度锁编号变 `*6`。链接 941 个实体、0 断链、路点仍 575。产物 `lg\mp_shipment_gt1.ff`（MD5 `99069dd7…`），上一版归档 `_archive\2026-12-05_old_mod_builds\mp_shipment_v0.9shadow11\`。未验证：据点链接、热点触发区是否对玩家非实心、人机是否使用目标点；夺旗 / 搜索摧毁 / 爆破 / 总部未做（无位置）。
   - **v0.11（2026-12-05，已安装，待实测）**：热点收成 3 个（路口 + 左侧靠内 (-608,82) + 右侧靠外 (680,95)；用户：4 个单向开口集装箱只有 2 个真开口，南边那对留靠内、北边那对留靠外，另外两个全封闭；南 / 北按小地图逆转 90° 后的方向理解为旋转前的左 / 右，若反了要换）；删除 `mp_shipment.gsc` 里的 `shp_giveks` 与 `ks_test_watcher()`（备份 `.bak_1205`，保留默认关闭的 `shp_colscan`）；子模型检查改 5。链接 937 个实体、0 断链、路点 575。产物 `lg\mp_shipment_gt2.ff`（MD5 `fbbbb48c…`），上一版归档 `_archive\2026-12-05_old_mod_builds\mp_shipment_v0.10\`。未做：夺旗 / 搜索摧毁 / 爆破 / 总部目标点。
   - **v0.11 实测通过（2026-12-05）：装卸货场（mp_shipment）移植完成。** 重建流程：`toolsun_col.py`（Blender，只重建碰撞 / 实体）→ `SHADOW_RECV=1 SHADOW_MODE=wpc LINK_OUT=<目录> py -3.12 -I tools\link_map.py` → `lightgrid_patch.py <目录>\mp_shipment.ff lg\cells.bin <输出.ff>`（碰撞有变化时先用 Blender 重跑 `lightgrid_bake.py`）→ `lightgrid_verify.py`。未做：夺旗 / 搜索摧毁 / 爆破 / 总部目标点。
   - **黄金 / 钻石迷彩在地图里变黑（2026-12-06）**：逆向确认：这类迷彩的像素着色器把世界反射探针的立方体贴图（`t15`）乘进整个反射项；Linker 写的探针图像是 `,$black`（内置 1×1 二维图，引擎没有内置立方体默认图）→ 采样为 0 → 黑金；探针球谐只是分母（钳到 0.1），为 0 反而放大约 10 倍。修复（zone 长度不变）：`lightgrid_patch.py` 的 `fix_reflection_probe()` 把 `,$black` 原地改成 `,cubem1`，并把探针球谐设成 `(1,1,1,0) / (0,0,0,K) / 0`（`REFL_SH_K` 默认 0.3）；`build\art\cubem1.dds`（16×16 RGBA8 立方体：天空 / 地平线 / 地面渐变）经 `link_map.py` 进模组壳 `mod.ff`（`image,cubem1`）和 `mod.iwd`（引擎按全名在已加载 ff 里找图，光放进 iwd 不行）。独立 `mp_shipment` 和合并版 `mp_weaponforge` 都已重装（合并版 `mod.ff` 含 `image, cubem1`、`mod.iwd` 含 `cubem1.iwi`）。未验证：引擎是否把该图当立方体（OAT 写的 `mapType` 是 0，原版探针是 5；兜底 = 把 `mod.ff` 里该字节改成 5）；反射亮度取决于立方体亮度和 `REFL_SH_K`。
