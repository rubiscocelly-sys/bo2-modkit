# BO2（T6 多人模式）引擎硬限制（实测汇总）

下表汇总在《使命召唤9：黑色行动2》多人模式（Plutonium T6，含 r4047 与 r5369 对比）逆向与实测过程中确认的全部引擎硬上限、资源池容量及绕过手段。

---

## 1. 引擎限制总表

| 项 | 上限 | 备注与实测说明 |
|---|---|---|
| 玩家数 | **18**（房主 + 17 人机） | `party_maxplayers` 只读。原版只能选 11 个人机只是大厅菜单（`ui_mp/t6/gameoptions.lua`）的限制，引擎本身支持 18 人。详见 [`docs/BOTS.md`](BOTS.md) |
| `image` / `material` 资源池 | 原版 **5376 / 4992** → 扩容 ×2 = **10752 / 9984** | **Plutonium r5369 已自带扩容**（实测 `listassetpool`：`material=9984`、`image=10752`、`xanim=10400`、`xmodel=2800`、`weapon=512`、`attachmentunique=2048`、`localize=28672`，且已扩 `entrypool` 并重定位 `g_materialTable`），无需旧版 PoolExpand 扩这两个池。<br>旧版 **r4047** 未扩这两个池（只扩了 `xanim`、`xmodel`），需使用 [`plugins/PoolExpand/`](../plugins/PoolExpand/release/STATUS.md) 的 `faultrep.dll`（DLL 代理，只能放 `bin4047\`）+ `poolexpand.ini`（含条目池扩容 + `initFn` 调用约定修复 + 武器去重表搬迁 `weaptables` + 只读计数监视器，删 DLL 即还原）。详见 [`plugins/PoolExpand/release/STATUS.md`](../plugins/PoolExpand/release/STATUS.md) |
| 武器序号 / 弹匣去重表 | **已注册武器 ≤ 256**（8 位序号，硬上限，无法扩容）；<br>3 张武器去重表（弹匣 / 弹药 / 共享弹药上限）原版 **`[256]`** 无边界检查 → **PoolExpand `weaptables` 搬迁至 `[4096]`**（可配 `512..16384`） | **最先爆的是弹匣表**：每把枪 + 每个改弹匣的配件组合各占 1 格（实测记录：已注册武器 `222/256` 时，弹匣表已达 `262/4096`）。未搬迁时，弹匣表 `0x0324A958[256]` 越界会直接踩穿相邻的共享弹药计数与武器选项计数（`0x0324AD58`），导致 `GetWeaponOptionImage` 返回 `nil`（`classpreview.lua:175` 报 `LUI_ERROR` / 预览棋盘格）、**全局原版与 mod 枪迷彩全部失效**，在 r5369 上还会直接于 `sub_624d20`（`0x00624D5F`）崩溃。<br>Plutonium 虽把 `weapon` 资产池扩到 `512` 使加载不报错，但武器运行期序号仍是 8 位（超过 256 绕回 0）。注册计入的是 `statstable` 中开局全部展开的武器（含 `sf_` / `dualoptic_` 等副武器变体）+ 脚本 `precache` 的武器，而非 `.ff` 中全部未注册资产；`statstable` 空 key 另算。r5369 仍需搬迁这 3 张表，对应纯 `weaptables` 插件见 [`plugins/PoolExpand/r5369_plugin/README.md`](../plugins/PoolExpand/r5369_plugin/README.md)。<br>**勘误记录**：`attachmentunique` 是 `pool[30]`，原版上限为 **2048**，不是 1024（1024 是 `pool[48]` `scriptparsetree`）。详见 [`tools/WeaponLimit/README.md`](../tools/WeaponLimit/README.md)。<br>**注**：局内名片变成默认 Hexed 与弹匣表无关，根因是 type-1 公开资料缓存只有 18 格被 `(xuid, controller)` 双键挤占；r5369 插件 [`plugins/CallingCard/r5369_cardfix/`](../plugins/CallingCard/r5369_cardfix/README.md) 已实测修复该问题，并一并修复回菜单后徽章泄漏不渲染以及将人机随机名片扩展至 123 张，详见 [`tools/CallingCard/README.md`](../tools/CallingCard/README.md) |
| `sound`（soundbank）池 | **32** | 同时加载超过 32 个音效库会报错 `Exceeded limit of 32 'sound' assets`。[`tools/WeaponForge/modpack.py`](../tools/WeaponForge/modpack.py) 在合并 mod 时已自动将自定义音效合并为单个音效库 `mpl_merged.all.sabl`（仅占 1 槽） |
| XAsset 全局条目池（`XASSET_ENTRY_POOL_SIZE`） | 原版 **38400** → PoolExpand **65536**（u16 下标上限，已到顶） | 所有资产类型共用（含每一条 `localize`）。对局中原版已占用约 **30,000**（overflow 地图 + 阵营）；未扩时 mod 资产约 **6,600** 个即触发 `Could not allocate asset - increase XASSET_ENTRY_POOL_SIZE`。扩到 65536 后 mod 余量约 **33,000**。合并大包前可用 `Unlinker --list` 统计 mod 资产数。**r5369 已内置条目池扩容**；r4047 扩容实测记录见 [`plugins/PoolExpand/release/STATUS.md`](../plugins/PoolExpand/release/STATUS.md) |
| `mod.json` `description` | 建议 **< 120 字符** | 超过约 **1700 字符**会撑爆 BO2 模组加载确认弹窗布局，导致对话框 UI 消失 |
| 扩池通用教训 | — | 扩容任何引擎资产池时，不能只改写死的池容量常量，**必须同时排查所有「按池序号做下标的静态伴随数组」**（例如 `g_materialTable`、`weapon` / `attachmentunique` 伴随表），否则越界会静默破坏相邻内存 |
| 人物骨骼 | 每角色 **≤ 160**（含手持武器与背部挂载）；<br>构建要求：主体 + 附件 **≤ 130**（启用面部借骨时放宽至 **131**） | 超过 160 根角色出生即报错 |
| 动画轨道（xanim tracks） | 单条动画 **≤ 160** 根；原版动画最多 **111** 根 → **同一 mod 内物理链骨骼合计 ≤ 49** | 超过 160 根会直接写溢出崩溃，exe 不做边界检查 |
| 模型顶点数 | 动画模型每个 LOD **≤ 32767** | 超出时按材质拆分为主体 + 附件模型 |
| 贴图打包 | OAT 构建的 `image` 在 `mod.ff` 里**不包含像素数据** | **必须配套 `mod.iwd`**，否则游戏内贴图全黑 |
| 迷彩选单 | 普通页 **18** 格；引擎选项表 **47** 项 | 原版已占 **17 / 46** → 普通页最多只能**新增 1 个**；DLC 页无法新增槽位，只能替换现有迷彩 |
| 徽章（Emblem） | **32** 层；单图层仅支持**单色** | 多色图案需拆成多个纯色遮罩图层；替换图标时优先替换 `GEAR`（`weapon`）分类图标 |
| 安卓 T6Requiem | `image` 池保持 **5376** 未扩容 | 如需加载大型 mod，需对 guest ELF 打补丁。详见 [`tools/RequiemExport/README.txt`](../tools/RequiemExport/README.txt) |

---

## 2. r5369 与 r4047 资源池差异速查

| 项目 | 原版 / r4047（未装 PoolExpand） | r4047 + PoolExpand | Plutonium r5369（原生） | r5369 + `poolexpand_wt` |
|---|---|---|---|---|
| `image` 池 | 5376 | 10752 | **10752**（自带） | 10752 |
| `material` 池 | 4992 | 9984 | **9984**（自带） | 9984 |
| `XASSET_ENTRY_POOL_SIZE` | 38400 | 65536 | **已扩容**（自带） | 已扩容 |
| 武器序号上限 | 256（8 位硬上限） | 256 | 256 | 256 |
| 3 张武器去重表（弹匣/弹药/共享弹药） | `[256]`（易越界） | `[4096]` | `[256]`（**仍会越界崩溃**） | **`[4096]`**（可配） |
| 自定义 BSP 地图 | 崩溃 | 崩溃 | **支持** | 支持 |

> **插件安全提示**：`plugins/` 下的内存补丁（`PoolExpand`、`CallingCard`、`BotSkill` 等）均**仅供离线 / LAN 模式使用**，严禁在任何联机或公开服务器加载；Plutonium 更新后偏移可能变动（插件均内置逐字节预检，不符则自动中止不写入）。
