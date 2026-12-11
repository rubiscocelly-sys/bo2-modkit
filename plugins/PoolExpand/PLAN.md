# 引擎资源池扩容 —— 工作计划书

日期：2026-11-13　状态：计划（未开工，未改任何文件）

## 1. 目标

让 `mp_weaponforge`（多人物合集，mod.ff 约 54 MB、mod.iwd 约 140 MB）在**所有地图**（尤其 mp_village / Standoff）都能正常进图，不用删人物。

做法：用 Plutonium 插件在启动时把 image、material 等资源池放大，并补上绕过池表的代码。不改 exe 文件，删插件即恢复原样。

非目标：不联网、不碰反作弊、不做通用修改器；只服务本机离线自用。

## 2. 背景与已确认的事实

| 事实 | 依据 |
|---|---|
| 进 mp_village 加载末尾崩溃，Cove（mp_castaway）正常 | 用户实测 2026-11-13 |
| 4 次崩溃同一地址：`0xC0000005`，`0x0073FA03`（读 `[edi+0x5c]`，指针为空/坏） | `crashdumps\*.txt` |
| mod 自带：image 810、material 约 404、xmodel 82、xanim 18 | Unlinker `--list`，mod.iwd 810 条 |
| 原版池上限：image 5376、material 4992、xmodel 1400、xanim 5200 | `games\t6mp.exe` 池表，与 `t6mpv43.exe` 完全相同 |
| Standoff 估算 image 余量约 160（常驻约 3640 + 地图 1374 + 阵营约 196） | `docs/limits.md` 估算，**未精确核对** |
| Plutonium 的 T6 部分没有扩池代码（只有 iw5、t5 的 `asset_pools`） | bootstrapper 字符串 |
| Plutonium 插件机制可用：`omnimovement.dll` 导出 `on_initialize`，用 `VirtualProtect` 改内存，放在 `%LOCALAPPDATA%\Plutonium\plugins` | 已检查导出表和导入表 |

PC 版 exe 的相关地址（`games\t6mp.exe`，映像基址 0x400000）：

- 池大小表 `0xD4AFD0`，池指针表 `0xD4B390`，初始化函数表 `0xD4B0C0`，每项 4 字节，按资源类型号索引（image = 8，material = 6，xmodel = 5，xanim = 4）。
- 初始化循环在 `0x7FD44E`：对每个类型调用 `initFn(poolPtr, size)`。
- image 池起点 `0x150E9E0`，每项 80 字节；代码里按绝对地址引用的只有 `0x4DEC1B`、`0x65AB9B` 两处（按序号取 image 的小函数）。
- 写死 5376（`0x1500`）的立即数共 12 处：`0x5A6EF8` `0x5F2391` `0x70A44C` `0x76F0EF` `0x76F243` `0x7DE2BB` `0x8A174A` `0x9533AE` `0x9533C6` `0x9A794D` `0x9AF5E6` `0xAF08C3`。**哪些是真正的池循环尚未判断。**

安卓 Requiem 的教训（`docs/limits.md`）：只改池大小会让 IPak 流式加载读到旧的静态池，UI 大面积缺图。必须同时改所有直接读旧池或写死数量的代码。扩别的池之前，先查有没有代码绕过池表。

## 3. 总体方案

1. 写一个 32 位 Plutonium 插件 `poolexpand.dll`，`on_initialize` 里在 `DB_Init`（`0x7FD44E` 那个循环）之前改内存：
   - 池大小表：image、material 翻倍（xmodel、xanim 视测量结果）；
   - 池指针表：指向 `VirtualAlloc` 申请的新内存（旧静态池留着不用）；
   - 补丁所有直接访问旧池或写死旧数量的代码。
2. 先本地静态验证，再请用户进游戏实测。
3. 失败的退路：删掉插件即恢复；或退回「减少人物数量」。

## 4. 工作步骤

### 阶段 0：测量（不改任何东西）
- 0.1 用 Unlinker 逐张图统计原版自带的 image / material / xmodel / xanim 数量（31 张图 + 各阵营），算出各池真实余量，**确认除 image 外还有哪些池会满**（material 很可能先满）。
- 0.2 为 `0x73FA03` 的崩溃找到调用链（解析完整 dmp 的栈），确认崩溃确实是池溢出，而不是别的 bug。
- 0.3 验收：得到一张「每张图 × 每个池」的预算表。

### 阶段 1：逆向 exe（只读）
- 1.1 逐个反汇编那 12 处 `0x1500`，分成：池循环（要改）、无关常量（不改）。
- 1.2 找出所有读取池基址、池大小的代码：image 池（`0x150E9E0` 及其字段偏移）、material 池、以及 IPak 邻接表（`Built adjacency info for IPaks`）对 image 序号和数量的假设（Requiem 里邻接表按 int16 存，需要核实 PC 版缓冲区容量）。
- 1.3 找出池满时的报错路径（`Exceeded limit of ... assets`），确认哪个池满会崩溃、哪个会报错。
- 1.4 验收：写成补丁清单（地址、原字节、新字节、理由），每条都有反汇编证据。

### 阶段 2：搞清插件接口
- 2.1 反汇编 `omnimovement.dll`，还原 `plugin@sdk@plutonium` 的虚表布局、`on_initialize` 的调用约定、加载时机（是否早于 `DB_Init`）。
- 2.2 查本机有没有 32 位编译器（MSVC / mingw-w64）；没有就先确认安装来源，**下载前先问用户**。
- 2.3 验收：能编出一个只打日志的空插件，并在 `console.log` 里看到它被加载，且早于 `Loading fastfile` 的资源加载。

### 阶段 3：实现与离线自测
- 3.1 补丁表驱动实现：每条补丁先校验原字节，不匹配就整个插件放弃补丁并写日志（避免错版本 exe 被改坏）。
- 3.2 池扩容系数做成配置（`poolexpand.ini`，默认 image ×2、material ×2）。
- 3.3 备份并保留原版插件目录；插件放在 `%LOCALAPPDATA%\Plutonium\plugins`，改前先列出该目录内容。
- 3.4 离线自测：对补丁后的内存做静态检查（脚本模拟补丁，反汇编新字节确认语义）。

### 阶段 4：进游戏实测（请用户配合）
按顺序，每步通过再下一步：
1. 不装 mod，进 Cove、Standoff，确认 UI、字体、地图贴图都正常（回归，防止补丁破坏原版）。
2. 装 `mp_weaponforge`，进 Cove。
3. 装 `mp_weaponforge`，进 Standoff。
4. 逐张大图各进一次（Vertigo、Takeoff、Nightclub、Frostbite、Village），再进多队模式。
5. 玩完整一局：杀人、换图、重开，观察是否有缺图、花屏、泄漏。
- **每次重装 mod 前必须让用户完全关闭游戏**（`docs/loading_rules.md` 中的热替换坑）。

### 阶段 5：收尾
- 5.1 把结论写进 `docs/limits.md`（新增一节「资源池扩容」，含补丁清单、实测结论、失败条件）。
- 5.2 WeaponForge 里加一行资源预算提示（自带 image / material 数 vs 预算）。
- 5.3 把所有备份、中间脚本放进 `plugins/PoolExpand/`。

## 5. 风险

| 风险 | 影响 | 对策 |
|---|---|---|
| 漏改某处读取旧池的代码 | UI 缺图、花屏、崩溃 | 阶段 1 系统扫描 + 阶段 4 回归；先 ×2 而不是更大 |
| 插件加载时机晚于 `DB_Init` | 补丁不生效 | 阶段 2 先验证时机；必要时改用别的挂钩点 |
| 插件接口（虚表）还原错误 | 插件加载失败或崩溃 | 以 `omnimovement.dll` 为参照，先编空插件 |
| 其他池（xmodel、techset 等）也满 | 换了一个池继续崩 | 阶段 0 预算表；补丁表支持任意池 |
| Plutonium 后续更新改了内存布局 | 补丁字节校验失败 | 补丁带原字节校验，不匹配就不动 |
| 反作弊 VibeCheck | 离线一般不拦，但属于改内存 | 用官方插件机制；项目只离线自用（见 §6） |
| 内存增加 | image 池翻倍约 +420 KB，material 池类似，量很小 | 无需特别处理 |

## 6. 约束与前提

- **只离线自用。** 建议先在系统防火墙添加出站阻止规则，严格仅在离线/LAN 环境下使用内存补丁。
- 不删除 mod 文件夹，只动 `mod.ff` / `mod.json`。改任何已有文件前做好备份。
- GSC / Lua / 脚本注释保持纯 ASCII。
- 没实测的结论一律注明「未实测」。

## 7. 验收标准

1. `mp_weaponforge`（多人物合集）能进所有 31 张图，UI 与原版一致，无缺图。
2. 不装插件时行为与现在完全一致（回归）。
3. 删掉插件后游戏恢复原状，无残留修改。
4. 补丁清单、实测记录写进 `docs/limits.md`。

## 8. 待用户决定

1. 同意先按 §6 加防火墙出站阻止规则吗？
2. 扩容系数先 ×2，还是想直接试 ×3？
3. 阶段 2 若本机没有 32 位编译器，是否允许我下载并安装一个（mingw-w64 约几百 MB）？
4. 阶段 0 的结果若显示只扩 image 池就够，material 是否仍顺带扩？（建议顺带，代价很小）

## 9. 退路

如果阶段 1~2 发现补丁点过多或不可靠：改走「减少人物数量」方案（保留 5～6 个人物，其余拆成独立 mod，每次只加载一个），或只在 Cove 这类小图使用完整版。
