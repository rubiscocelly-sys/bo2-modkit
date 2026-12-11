# PoolExpand — T6 引擎资产池与武器去重表扩容插件

> **安全与免责声明（必读）**
> - **严格仅限离线 / LAN 模式使用**：切勿在联机或公共服务器上加载本目录下的任何内存补丁插件（Plutonium 非 LAN 模式加载插件存在反作弊封号风险）。
> - **不分发预编译 DLL**：本仓库仅提供源码、构建脚本与逆向记录，请自行使用 Visual Studio 2022 从源码编译。
> - **版本兼容性与自担风险**：Plutonium 更新可能改变游戏内存布局导致硬编码地址失效；插件内置启动前逐字节/逐地址校验，任意一处不符即自动禁用（`ABORT` / `SKIPPED`，零写入）。使用本插件的风险由使用者自行承担。

## 1. 版本选择（r5369 vs 旧版 r4047）

| 目标客户端 | 子目录 | 产物与部署位置 | 补丁范围 |
|---|---|---|---|
| **Plutonium r5369（推荐）** | [`r5369_plugin/`](r5369_plugin/README.md) | `poolexpand_wt.dll` + `poolexpand_wt.ini` → `%LOCALAPPDATA%\Plutonium\plugins\` | **仅搬迁三张 `[256]` 武器去重表**（`sharedAmmoCap` / `ammo` / `clip` → 默认 `4096`）+ 只读 `weaplimit` 监视器。r5369 已内置 `image`/`material`/`xanim`/`xmodel`/`entrypool` 扩容，绝不再重复打旧池补丁。 |
| **旧版 Plutonium r4047（Legacy）** | [`release/`](release/STATUS.md) | `faultrep.dll`（代理加载器）+ `poolexpand.ini` → `<BO2_GAME>\bin4047\`（与 `plutonium-bootstrapper-win32.exe` 同目录） | `image`/`material` 资产池 ×2、`g_materialTable` 重定位、`XAssetEntry` 38400→65536、三张 `[256]` 武器去重表搬迁 + `weaplimit` 监视器。 |

> 附：[`PLAN.md`](PLAN.md) 为早期立项计划书；[`entrypool/REPORT.md`](entrypool/REPORT.md) 为 `XAssetEntry` 池静态逆向报告；[`release/budget.md`](release/budget.md) 与 [`release/patchlist.md`](release/patchlist.md) 为原版 31 张地图资源预算表与完整补丁字节清单。

## 2. 从源码构建

### 前置依赖
1. **Visual Studio 2022**（安装「使用 C++ 的桌面开发」工作负载，包含 **x86 工具集 `vcvars32.bat`**）。
2. **仅 r5369 插件需要**：**Plutonium V1 Plugin SDK 头文件**（第三方代码，不随本仓库分发，见 [`THIRD_PARTY.md`](../../THIRD_PARTY.md)），将官方 SDK 的 `untrusted/` 目录放到 `plugins/PoolExpand/r5369_plugin/untrusted/`。

### 编译命令
所有 `build.bat` 均自动通过 `vswhere.exe` 查找 Visual Studio 2022（若安装在非标准路径，可先设置环境变量 `VSDEVCMD` 或 `VCVARS` 指向 `vcvars32.bat`）：

```powershell
# 1) 编译 Plutonium r5369 插件（推荐）
plugins\PoolExpand\r5369_plugin\build.bat
# 离线静态校验 43 处地址与本地 t6mp.exe 一致（需 pefile）
python plugins/PoolExpand/r5369_plugin/verify_static.py

# 2) 编译旧版 r4047 faultrep.dll 代理（仅旧版用户按需）
plugins\PoolExpand\release\src\build_shim.bat
```

## 3. 部署位置与卸载

- **Plutonium r5369（LAN 模式）**：
  - 将 `r5369_plugin\poolexpand_wt.dll` 与 `r5369_plugin\poolexpand_wt.ini` 复制到 `%LOCALAPPDATA%\Plutonium\plugins\`。
  - 若目录中存在旧版原型 `poolexpand.dll`，请先删除。
  - 卸载：完全关闭游戏后删除上述文件即可。
- **旧版 Plutonium r4047（Legacy，代理模式）**：
  - r4047 无可用官方插件系统，因此通过 `faultrep.dll` 代理注入宿主进程；将 `release\build\faultrep.dll` 与 `release\poolexpand.ini` 放入 `<BO2_GAME>\bin4047\`（不可放 `games\` 或 `%LOCALAPPDATA%\Plutonium\plugins\`）。
  - 卸载：完全关闭游戏后删除 `bin4047\faultrep.dll` 与 `poolexpand.ini` 即可（不会修改任何游戏 exe）。

## 4. 启动前校验与自动禁用机制

- **r5369 `poolexpand_wt.dll`**：
  - 仅在检测到 `t6mp` 时生效（`t6zm` 自动跳过）。
  - 写入前检查全部 43 处 `.text` 字节可读且等于预期原 `disp32`，且 3 个计数器与 3 张表首元素均为 `0`；**任意一处不符即记录 `ABORT:` 并零写入退出**。
  - 支持 `poolexpand_wt.ini` 中设置 `dry_run=1` 仅执行校验不写入；写入中途若任意回读校验失败，按逆序回滚全部已修改地址。
- **r4047 `faultrep.dll`**：
  - 同样在写入前逐项校验原字节与初始化状态，校验不通过时跳过对应补丁模块并在 `poolexpand.log` 中记录原因；支持 `dry_run=1`。
