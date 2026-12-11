# CallingCard 插件集 — 名片 Hexed 监视与修复（Plutonium r5369 LAN）

> **安全与免责声明（必读）**
> - **严格仅限离线 / LAN 模式使用**：切勿在联机或公共服务器上加载本目录下的任何插件（Plutonium 非 LAN 模式加载插件存在反作弊封号风险）。
> - **不分发预编译 DLL**：本仓库仅提供源码与构建脚本，请自行从源码编译。
> - **版本兼容性与自担风险**：Plutonium 更新可能改变游戏内存布局导致硬编码地址失效；两款插件启动前均会逐字节/逐地址校验，任意一处不符即自动禁用（`ABORT` / `precheck FAILED`，零写入）。使用本插件的风险由使用者自行承担。

本目录包含面向 **Plutonium r5369（`t6mp` LAN 模式）** 的两款名片相关插件源码；完整逆向根因与分析脚本见 [`tools/CallingCard/README.md`](../../tools/CallingCard/README.md)。

| 子目录 | 插件名 | 类型 | 作用 | 状态 |
|---|---|---|---|---|
| [`r5369_cardfix/`](r5369_cardfix/README.md) | `cardfix.dll` | 内存补丁 | 修复 18 人局公开资料缓存键冲突导致的名片 Hexed、回菜单 `emblem_slug` 渲染目标泄漏，并为人机分配不重复的随机名片 | **已定稿 / 已实测** |
| [`r5369_cardmon/`](r5369_cardmon/README.md) | `cardmon.dll` | 只读监视器 | 不修改游戏内存，实时记录公开资料缓存、徽章渲染队列与 `emblem_slug` 占用状态，用于诊断或对比验证 | 可与 `cardfix` 共存 |

## 1. 从源码构建

### 前置依赖
1. **Visual Studio 2022**（安装「使用 C++ 的桌面开发」工作负载，包含 **x86 工具集 `vcvars32.bat`**）。
2. **Plutonium V1 Plugin SDK 头文件**（第三方代码，不随本仓库分发，见 [`THIRD_PARTY.md`](../../THIRD_PARTY.md)）：两款插件的 `build.bat` 默认通过 `/I"..\..\PoolExpand\r5369_plugin"` 引用 `plugins/PoolExpand/r5369_plugin/untrusted/` 下的 SDK 头文件，请先将官方 V1 SDK 的 `untrusted/` 目录放置到该位置（或修改 `build.bat` 中的 `SDK` 路径）。

### 编译命令
`build.bat` 会自动通过 `vswhere.exe` 查找 Visual Studio 2022（也支持预先设置环境变量 `VSDEVCMD` 或 `VCVARS` 指向 `vcvars32.bat`）：

```powershell
# 编译修复插件 cardfix.dll
plugins\CallingCard\r5369_cardfix\build.bat

# 编译只读监视插件 cardmon.dll（可选）
plugins\CallingCard\r5369_cardmon\build.bat
```

编译产物留在各自子目录内，不会自动写入游戏或 Plutonium 目录。部署前可先运行离线静态校验（需 `pefile`）：

```powershell
python plugins/CallingCard/r5369_cardfix/verify_static.py
python plugins/CallingCard/r5369_cardmon/verify_static.py
```

## 2. 安装位置与校验机制

- **DLL 放置位置**：完全关闭游戏与 Plutonium 后，将 `cardfix.dll` + `cardfix.ini`（以及可选的 `cardmon.dll` + `cardmon.ini`）复制到：
  ```text
  %LOCALAPPDATA%\Plutonium\plugins\
  ```
- **仅限 r5369 LAN 模式**：不适用于旧版 r4047。
- **启动前校验与自动禁用**：
  - `cardfix.dll` 写入前逐字节校验全部目标补丁点原始字节，任何一处不符即零写入并记录 `ABORT`；若中途写入失败会自动回滚已写字节。
  - `cardmon.dll` 启动前核对 14 处代码操作数与缓存类型表，任何一处不符即记录 `precheck FAILED` 并停止监视。
- **卸载**：关闭游戏后删除 `%LOCALAPPDATA%\Plutonium\plugins\` 中对应的 `.dll` 与 `.ini` 文件即可完全恢复原版。

详细补丁点、配置项与日志解读请参阅：
- [`r5369_cardfix/README.md`](r5369_cardfix/README.md)
- [`r5369_cardmon/README.md`](r5369_cardmon/README.md)
