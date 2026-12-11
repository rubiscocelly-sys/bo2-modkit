# Plutonium T6（BO2 多人模式）加载规则

本文记录在《使命召唤9：黑色行动2》（Call of Duty: Black Ops II，T6）多人模式 Plutonium 客户端上实测验证过的脚本、UI、Mod 与资产加载规则。主要面向 **Plutonium r5369（LAN 模式）**，并注明与旧版便携客户端（r4047）的差异。

---

## 1. 客户端目录与文件加载位置

### 1.1 Plutonium r5369（官方客户端，LAN 模式，推荐）

- **用户数据根**：`%LOCALAPPDATA%\Plutonium\storage\t6\`
- **Mods 目录**：`%LOCALAPPDATA%\Plutonium\storage\t6\mods\`
  - 如果你的构建工具直接输出到 `<BO2_GAME>\storage\t6\mods\`，可以将 `%LOCALAPPDATA%\Plutonium\storage\t6\mods` 设为指向 `<BO2_GAME>\storage\t6\mods` 的 NTFS 目录联接（junction），这样所有构建工具无需改写输出路径。
- **全局脚本与 Lua 覆盖**：r5369 从 `%LOCALAPPDATA%\Plutonium\storage\t6\raw\` 读取散放脚本与 UI：
  - `raw\scripts\mp\*.gsc`
  - `raw\ui_mp\...`
  - 推荐在 `<BO2_GAME>\storage\t6\scripts\mp\` 与 `ui_mp\` 中维护自定义脚本，再用 [`tools/r5369_sync.py`](../tools/r5369_sync.py) 同步到 `raw\`（脚本会自动跳过 `bots*.gsc`、`ranked.gsc`、`mainmenu.lua` 以及较新的官方文件）。
  - 人机脚本切换可配合 [`tools/r5369_staging/bots_switch.ps1`](../tools/r5369_staging/bots_switch.ps1) 管理。
- **Mod 玩家存档**：位于 `%LOCALAPPDATA%\Plutonium\storage\t6\players\mods\mp_<名>\`。从旧版 r4047 迁移 `mpStats` / `mpClassSets` 时必须在游戏完全关闭后复制（可参考 [`tools/r5369_staging/save_compat.ps1`](../tools/r5369_staging/save_compat.ps1)）。
- **日志**：`%LOCALAPPDATA%\Plutonium\storage\t6\main\console_mp.log`。
- **插件目录**：`%LOCALAPPDATA%\Plutonium\plugins\*.dll`（**仅限 LAN 模式**；绝对不要在加载自定义插件时联网或登录非 LAN 模式）。

### 1.2 旧版 r4047 及不兼容客户端

- 旧版便携 r4047 的文件搜索根为 `<BO2_GAME>\storage\t6\scripts\`、`storage\t6\ui_mp\`、`storage\t6\mods\`；r4047 运行自建地图（自定义 BSP）会崩溃，而 r5369 可以正常运行。
- 旧版 r372（`t6rmp.exe`、`t6r\`）和 Redacted（`t6mpv43.exe`）**不读取** `storage\t6\scripts`，不要用于测试本仓库的脚本和 mod。

---

## 2. 全局脚本与 Lua 覆盖规则（已实测）

- **GSC 源码直接加载**：`scripts\mp\*.gsc` 每次加载地图都会直接加载**纯文本源码**（无需预编译），且**与当前是否加载 mod 无关**。
- **执行顺序**：按文件名顺序加载；**所有脚本的 `main()` 全部执行完毕后，才会依次执行 `init()`**。
- **Lua UI 覆盖**：`ui_mp\t6\...` 下的 `.lua` 按 `require` 路径名覆盖原版界面脚本（例如 `ui_mp\t6\menus\privategamelobby_project.lua`、`ui_mp\t6\menus\checkclasses.lua`、`ui_mp\t6\hud\class.lua`）。在 r5369 上，散放的 LUI 覆盖仅在加载 mod 时或按 `raw\ui_mp\` 规则生效，请勿用旧版原厂 Lua 覆盖 r5369 自带的较新官方文件。
- **不要覆盖客户端自带的 `ranked.gsc`**：r5369 自带更新版 `ranked.gsc`，切勿用旧客户端版本覆盖。

---

## 3. Mod 目录与合并规则（已实测）

- **Mod 结构**：`mods\mp_<名>\mod.ff`（可选配套 `mod.iwd`、`mod.json`；自定义地图还会包含同名地图 `.ff`）。
- **命名要求**：Mod 文件夹名**必须以 `mp_` 开头且仅使用纯 ASCII 字符**。
- **单 Mod 限制**：**游戏一次只能加载 1 个 mod**。要同时使用多个独立改造（人物、武器、迷彩、动作包、名片徽章、主菜单背景、地图等），必须通过 [`tools/WeaponForge/`](../tools/WeaponForge/) 将它们合并打包进同一个 mod（如 `mp_weaponforge`）。
- **同名覆盖**：`mod.ff` 中的同名 `xmodel` / `xanim` / `image` / `material` / `weapon` 会直接覆盖原版资产。
- **玩家数据保护（红线）**：
  - 游戏会向 mod 目录（或 r5369 的 `players\mods\mp_<名>\`）写入玩家存档与日志（`mpStats`、`mpClassSets`、`games_mp.log`）。
  - **永远不要直接删除整个 mod 文件夹**——卸载或重装时只删除/替换 `mod.ff`、`mod.iwd`、`mod.json`（及地图 `.ff`）。
  - 玩家存档按 mod 文件夹名隔离，更换文件夹名等于开启一份全新存档。
- **热替换崩溃规则（红线）**：
  - **游戏运行期间，如果替换了已经加载过的 mod 的 `mod.ff`，再次载入该 mod 会直接崩溃。**
  - 重装前必须**完全关闭游戏及 Plutonium 进程**。
  - 游戏本次会话中尚未加载过的**全新 mod 文件夹**可以直接复制进去。
  - 纯文本 GSC 脚本（如通过 `r5369_sync.py` 同步）在下次切图时读取，无需重启游戏。

---

## 4. GSC 编写与 Hook 规则（已实测）

- **`replacefunc` 替换机制**：
  - 使用 `replacefunc(getfunction("maps/mp/...", "函数名"), ::新函数)` 替换原版 GSC 函数。
  - 同一文件内部对该函数的调用也会走替换后的新函数。
  - **替换函数内部不能直接回调原函数**（除非使用特定一次性禁用绕过机制），常规写法需将原函数逻辑整段复制并修改。
- **注释字符集**：GSC 与 Lua 文件中的所有注释**保持纯 ASCII**，避免编码或解析异常。
- **静态检查与外部引用**：
  - 每次修改 GSC 后，先运行：
    ```powershell
    python tools/gsc_check.py
    ```
  - `gsc-tool` 只做语法检查，**不会检查外部函数是否存在**（`Unresolved external` 要到进游戏加载地图时才报错）。
  - 跨文件调用函数一律写全路径（如 `maps\mp\teams\_teams::set_player_model(...)`）。
  - `getdvarintdefault` / `getdvarfloatdefault` 是 `_utility.gsc` 里定义的 GSC 函数，**不是引擎内建函数**（判断一个函数是否为引擎内建，可在 `games\t6mp.exe` 中搜索其函数名字符串）。
- **`getsubstr` 常见陷阱**：
  - **`getsubstr(s, start, end)` 的第三个参数是结束索引（exclusive），不是子串长度！**
  - 例如 `getsubstr("acr_mp", 3, 3)` 返回空字符串。按分隔符或后缀切分字符串请优先使用 `strtok`。

---

## 5. Fastfile 补丁规则（已实测）

- T6 PC 端的 fastfile（`.ff`）可以解密、修改并重新打包（参考 [`tools/CharForge/t6ff.py`](../tools/CharForge/t6ff.py)）。
- 对任意 `.ff` 编写二进制补丁前，**必须先做到在未修改任何数据时逐字节复现 Linker 的原始输出**；只要有一个字节或对齐偏差，游戏加载就会崩溃。
