# CardMon — 名片 Hexed 只读监视插件（Plutonium r5369 LAN，`t6mp`）

> **安全与免责声明**：本插件为离线诊断工具，**严格仅限 Plutonium r5369 LAN 离线模式使用**，切勿在联网或公共服务器加载。本仓库不分发编译后的 DLL，请按 [`../README.md`](../README.md) 自行从源码编译。

本插件用于诊断 18 人局名片 Hexed 现象（逆向分析见 [`tools/CallingCard/README.md`](../../../tools/CallingCard/README.md)）。**严格只读**：不修改游戏内存、不调用 `VirtualProtect`、不安装钩子；仅定时读取以下内存区域，状态变化时写入 `%LOCALAPPDATA%\Plutonium\plugins\cardmon.log`。

| 读取目标 | 虚拟地址 | 说明 |
|---|---|---|
| 公开资料缓存 `type 1` | `0x2F382B0`，18 格 × `0x5B8` | 名片行号位于 `+0x5B0` |
| 公开资料缓存 `type 2` | `0x2F33E08`，12 格 × `0x5B8` | 默认仅记汇总（`dump_type2_slots=1` 时逐格输出） |
| 徽章渲染队列 | `0x11A9E58`，4 格 × `0x59C` | 状态 `0` 空 / `1` 等待 / `2` 渲染中 / `3` 完成 |
| `emblem_slug` 渲染目标 | `0x11AB4C8`，18 × `{句柄, 占用字节 +4}` | 追踪渲染目标占用与泄漏 |
| 资料更新帧计数 | `0x2F54420` | 每帧 `+1`，用于确认更新器在运行 |

**启动前校验与自动禁用**：启动时先核对 14 处代码操作数与缓存类型表是否与 `games\t6mp.exe` 一致；若 Plutonium 更新改变了内存布局，任意一处不符即记录 `precheck FAILED` 并自动禁用监视线程。

## 1. 构建与文件

- `cardmon.cpp` / `cardmon.def` / `build.bat`：源码与构建脚本（Visual Studio 2022 x86，通过 `vswhere` 或 `VSDEVCMD` 定位 `vcvars32.bat`；SDK 头文件默认引用 `..\..\PoolExpand\r5369_plugin\untrusted\`）。
- `cardmon.ini`：采样间隔（默认 `1000 ms`）、心跳全量间隔（默认 30 秒）、日志体积上限（默认 `64 MB`）。
- `verify_static.py`：离线自检脚本（逐项核对预检地址与 exe 一致、确认 DLL 仅导出 `on_initialize` 且源码不含内存写入 API）。

```powershell
plugins\CallingCard\r5369_cardmon\build.bat
python plugins/CallingCard/r5369_cardmon/verify_static.py
```

## 2. 安装与卸载

1. 完全关闭游戏与 Plutonium。
2. 将 `cardmon.dll` 与 `cardmon.ini` 复制到 `%LOCALAPPDATA%\Plutonium\plugins\`（仅限 LAN 模式）。
3. **卸载**：关闭游戏后删除上述两个文件（及 `cardmon.log*`），或在 `cardmon.ini` 中设 `enabled=0`。

## 3. 日志解读

**汇总行**（有变化时输出一行；`FIRST` / `HEARTBEAT` 时附带所有在用格子）：

```text
t=<tick> CHANGE frame=<更新器帧数> | t1 used=格子数 valid=有效(flags&2) HEXED=无效 pend=等渲染 hold=持有渲染目标
 | t2 ... | queue[state:req]=1:57 1:58 3:41 1:60x free=空闲格 | slugs=18/18 ###...  DEADLOCK_SUSPECT
```

- `x` = 该队列格已被标记取消；`#` = 该 `emblem_slug` 已被占用。
- `DEADLOCK_SUSPECT` = 18 张渲染目标全占且 4 格队列无空闲（死锁状态）。

**逐格行**（`*` 表示该格本次有变化）：

```text
  t1[03]* xuid=FFFFFFFFFFFFFF05 c=-1 fl=0x011 HEXED row=194 mat=... req=0 slug=0x00000000 fetch_age=-1 acc_age=0
```

- `xuid` 以 `FFFFFFFFFFFFFF` 开头为人机（低字节为 `clientNum`）；`c=-1` 为快照解析键，`c=0` 为界面路径键。
- `fl` 标志位：`0x2` 有效、`0x4` 过期待重建、`0x10` 最近被读、`0x80` 徽章已渲染（详细标志位分析见 [`tools/CallingCard/README.md`](../../../tools/CallingCard/README.md) 及其子目录中的资料缓存分析笔记）。
- `row` 为名片行号（`emblemsOrBackings` 的 `background` 行），`mat` 为解析出的材质名。
- `req != 0` 表示该格正在等待渲染结果；`slug != 0` 表示持有一张渲染目标。

> 注意：监视线程与游戏线程并发读写，个别单行可能读到半更新状态，分析时请以连续多行趋势为准。
