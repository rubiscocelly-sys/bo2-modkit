# BotSkill — 引擎层人机难度按槽位区分（Plutonium r5369 插件）

> **安全与免责声明（必读）**
> - **严格仅限离线 / LAN 模式使用**：切勿在联机或公共服务器上加载本插件（Plutonium 非 LAN 模式加载插件存在反作弊封号风险）。
> - **不分发预编译 DLL**：本仓库仅提供源码与构建脚本，请自行从源码编译。
> - **版本兼容性与自担风险**：Plutonium 更新可能改变游戏内存布局导致硬编码地址失效；插件启动前会逐字节校验目标地址，任意一处不符即自动禁用（日志输出 `ABORT`、零写入）。使用本插件的风险由使用者自行承担。

状态：**已定稿 / 已实测**（新兵与老兵的转向速度、连射间隔差异明显）。

## 1. 功能说明

原版 T6 引擎仅有 3 个真正影响人机表现的全局 dvar，本插件将其改为按每个人机的槽位难度（由 [`scripts/mp/bots_17.gsc`](../../scripts/mp/bots_17.gsc) 的 `bots17_mix` 分配）分别返回对应数值：

| dvar | 作用 | 新兵 / 普通 / 困难 / 老兵（默认 = 原版数值） |
|---|---|---|
| `bot_YawSpeed` | 转向速度（偏航与俯仰一起乘） | `1.0` / `1.2` / `1.4` / `2.0` |
| `bot_MinFireTime` / `bot_MaxFireTime` | 连射间隔（ms） | `900–1000` / `600–800` / `400–600` / `100–250` |

其余 `bot_*` 难度 dvar 在引擎层未被读取（详见 [`tools/BotEngineDiff/REPORT.md`](../../tools/BotEngineDiff/REPORT.md)）；反应时间与瞄准收敛在脚本层，已由 `bots_17.gsc` 按人机区分。`bot_SprintDistance` 四档原版相同，未做覆盖。

## 2. 原理与启动前校验

- **Hook 方式**：将 `t6mp.exe` 中 3 条 `call Dvar_Get*` 的 `rel32` 改指向插件桩函数：
  - `0x0081F538`（`bot_YawSpeed`，`esi` = `bot_t + 0x98`）
  - `0x0056F147` / `0x0056F157`（`bot_MaxFireTime` / `bot_MinFireTime`，`edi` = `bot_t`）
- **槽位映射**：由 `bot_t` 指针计算槽位 `(bot - [0x02366BB4]) / 0x510`（越界则走原函数），查询 dvar `bots17_diff_<槽位>`（`Dvar_FindVar` `0x563A70`，缓存指针）；值在 `0..3` 时返回对应档位数值，其余值回落到原 `Dvar_Get*` 保持原版行为。
- **GSC 配合**：`bots_17.gsc` 每局开局将 `bots17_diff_0..17` 清零为 `-1`，人机进场时写入其难度编号，离场时写回 `-1`。关闭 `bots17_mix` 时不写入，插件自动透传原版行为。
- **启动前字节校验与自动禁用**：加载时先逐字节核对 10 处上下文（3 个调用点前后指令、寄存器来源及 3 个引擎函数入口），**只要任意一处不匹配就整体放弃打补丁（日志记录 `ABORT`，零字节写入）**，防止在版本不符的客户端上崩溃；退出游戏时自动还原原指令。

## 3. 从源码构建

### 前置依赖
1. **Visual Studio 2022**（安装「使用 C++ 的桌面开发」工作负载，包含 **x86 工具集 `vcvars32.bat`**）。
2. **Plutonium V1 Plugin SDK 头文件**（第三方代码，不随本仓库分发，见 [`THIRD_PARTY.md`](../../THIRD_PARTY.md)）：将 SDK 的 `untrusted/` 头文件目录放到本目录（`plugins/BotSkill/untrusted/`）。

### 编译命令
`build.bat` 会自动通过 `vswhere.exe` 查找已安装的 Visual Studio 2022（若未安装标准路径，可先设置环境变量 `VSDEVCMD` 或 `VCVARS` 指向 `vcvars32.bat`）：

```powershell
# 在仓库根目录执行（编译产物仅输出到当前插件目录，不会自动部署）
plugins\BotSkill\build.bat
```

编译成功后生成 `plugins/BotSkill/botskill.dll`。可在部署前运行离线静态核对（需 `pefile`）：

```powershell
python plugins/BotSkill/verify_static.py
```

## 4. 文件说明

- `botskill.cpp` / `botskill.def` / `build.bat`：插件源码、导出定义与 x86 构建脚本。
- `botskill.ini`：各档位数值配置；支持 `yawspeed=0` / `firetime=0` 单独开关，或 `dry_run=1` 仅校验不写入。
- `verify_static.py`：离线核对源码字节窗口与本地 `<BO2_GAME>\games\t6mp.exe` 是否一致。

## 5. 安装、验证与卸载（Plutonium r5369 LAN）

1. **完全关闭**游戏和 Plutonium 客户端。
2. 将 `botskill.dll` 与 `botskill.ini` 复制到 Plutonium r5369 插件目录：
   ```text
   %LOCALAPPDATA%\Plutonium\plugins\
   ```
3. 配套脚本：启用 [`scripts/mp/bots_17.gsc`](../../scripts/mp/bots_17.gsc)（可通过 [`tools/r5369_staging/bots_switch.ps1`](../../tools/r5369_staging/bots_switch.ps1) 开启同步到 `%LOCALAPPDATA%\Plutonium\storage\t6\raw\scripts\mp\`）。
4. **仅以 LAN 模式启动**，查看 `%LOCALAPPDATA%\Plutonium\plugins\botskill.log`：
   - 确认状态为 `status: active`，且包含 `slot N -> ...` 难度分配记录；退出时 `served overrides` 不为 0。
   - 可在控制台设置 `set bots17_mix "1 0 0 1"`（新兵与老兵各半）进图验证转身与连射差异。
5. **卸载**：完全关闭游戏后，删除 `plugins\` 下的 `botskill.dll` 与 `botskill.ini` 即完全恢复原版（GSC 写入的 `bots17_diff_*` 在无插件时无副作用）。
