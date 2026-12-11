# MapPort 交接（2026-12-04 阶段总结）

**Shipment 移植（里程碑 2）的当前交接：`work\shipment\HANDOFF_SHIPMENT.md`（2026-12-04，v0.5）。** 下面是更早的阶段总结。

新会话先读这一份，再按需看 `README.md`（完整记录）和 `tools\README.md`（BSP 工具要点）。

## 已确认（用户实测）

1. **客户端**：地图移植只能用**官方 Plutonium r5369**（`%LOCALAPPDATA%\Plutonium`，启动器 `bin\plutonium-launcher-win32.exe`，**LAN 模式**启动）。
   - r4047 能加载地图 ff，但运行自建 BSP 会崩（pathnode 连线读到垃圾）。
   - r5369 的 storage 是 `%LOCALAPPDATA%\Plutonium\storage\t6\`，和 r4047 的 `<BO2_GAME>\storage\t6\` 分开。日常 mod 仍在 r4047 上，没有迁移。
2. **里程碑 0**：社区图 zm_ShepsNacht 在 r5369 上能完整玩，僵尸寻路正常。
3. **里程碑 1a**：LJW-Dev OAT BSP 2.0 自带的 MP 示例图 `mp_test` 已编译，装成 `mods\mp_maptest`（mp_test.ff + 最小 mod.ff + mod.json），用 `map mp_test` 正常进图游玩。
   - **新地图名直接能用，不必覆盖原版图。**
   - 只缺 `loadscreen_mp_test` 和 `configStrings_mp_test.csv`，都不影响运行。
4. **r5369 客户端（LAN 模式）会加载 `plugins\*.dll`**（console_mp.log 里有 CRC 记录）。
   - 旧的插件版 PoolExpand（dry_run）因自检失败中止，没写任何东西。
   - 由此测得 r5369 的 xanim 池 = 10400。
   - 官方说客户端加载插件会封号 → **plugins 里有 DLL 时绝不能用非 LAN 模式**。

## 静态研究结论（`research/`，静态分析）

- A–E：BO2 / MW3 地图解剖、工具链、人机寻路。推荐流程：GrayWolf 导出 MW3 → 转成 glb → LJW BSP Linker → 新地图名放进 mod。
- F（r5369 vs r4047）：r5140 起有 `g_connectpaths 1|2`、能从 raw 加载 `.paths`；没有 `.paths` 时会把节点连线清零。r5369 的 mod 存档在 `players\mods\<mod>\`；散放的 LUI 只在加载 mod 时生效。**F 说「客户端不加载插件」是错的**（见上第 4 条）。
- G（武器上限）：r5369 没扩 T6 武器上限（序号仍是 256，[256] 的弹匣 / 弹药表都没动），PoolExpand weaptables 仍需要。

## 工具和文件

- `tools\OAT_BSP_2.0\`：BSP 版 Linker（只用来编地图）。`BSP Util\*.txt` 是 glb 节点属性规则（type / model / spawnpoint / classname），`util.blend` 是辅助模板。
- `tools\BO1-to-BO2-Porter\`：Nacht 作者的脚本，只作参考。
- `work\m1_mp_test\`：示例图工作副本 + `link.log` + `modshell\`（mod.ff 外壳，用 OAT 0.34.1 打包）。
- 编译：`cd work\<项目>; ..\..\tools\OAT_BSP_2.0\Linker.exe --load "<BO2>\zone\all\mp_studio.ff" -b <项目目录> <地图名>`。日志里的「Missing asset … d3dbsp」是查找提示，可以忽略；要看产物，用 `Unlinker --list`。
- 安装：复制到 `%LOCALAPPDATA%\Plutonium\storage\t6\mods\mp_<名>\`（新文件夹可以直接复制；替换已加载过的 ff 之前要先完全关掉游戏）。
- 验收脚本 `checks\check.py`（阶段 A–G）。

## 下一步：里程碑 1b — Blender 盒子房间

目标：把我们自己的整条流程跑通 → 新地图 `mp_mapport_box`（暂定名），装成新 mod 文件夹。

1. 读 `tools\OAT_BSP_2.0\BSP Util\` 下的 txt 和 `util.blend`，以及示例 `mp_test` 的 glb 结构（节点自定义属性）。
2. Blender（可以用 Blender MCP，先给用户预览）：盒子房间 + 几个掩体。画面网格 `type=lit_opaque`，碰撞用 `map_col.glb` 或 brush；材质先借 mp_studio 的。
   - `spawnpoint` 放 attacker / defender / all 各几个；
   - 放一批 `node_pathnode`（网格排布）用来测人机。
3. 照「Exporting glb files.txt」的勾选导出 `map_gfx.glb` / `map_col.glb`，再写 zone（`>game,t6` + `>map,mp`）和 `maps\mp\<名>.gsc` / `.csc`（照抄 mp_test）。
4. 编译，用 Unlinker 回读，安装。
5. 用户实测：先单人进图检查碰撞 / 出生点 → 控制台 `g_connectpaths 1` 生成路径 → 加人机，看寻路。
6. 结果写进 README 和 CHANGELOG。

之后：里程碑 2 = MW3 mp_dome 外壳（GrayWolf 导出，不打光）。
