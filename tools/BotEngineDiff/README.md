# BotEngineDiff — T6 引擎层人机难度差异静态逆向工具集

本目录记录对 `t6mp.exe` 引擎层 `bot_*` 难度 dvar 的完整静态逆向分析（报告见 [`REPORT.md`](REPORT.md)），也是 [`plugins/BotSkill/`](../../plugins/BotSkill/README.md) 按槽位区分人机难度的地址与逻辑依据。

## 1. 核心结论摘要

- 原版 T6 引擎中仅 **3 个**全局 dvar 真正影响人机行为：`bot_YawSpeed`（转向速度，调用点 `0x0081F538`）、`bot_MaxFireTime`（`0x0056F147`）与 `bot_MinFireTime`（`0x0056F157`）。
- 其余常见 `bot_*` 难度 dvar 在引擎层注册后未被核心 AI 逻辑读取；反应速度与瞄准收敛位于脚本层（见 [`scripts/mp/bots_17.gsc`](../../scripts/mp/bots_17.gsc)）。

## 2. 复现环境与前置输入

仅用于复现离线静态分析（日常使用 Mod 或编译 `BotSkill` 插件**无需**运行本目录脚本）：

- **必需输入**（由用户从自有正版 BO2 安装目录准备，不随仓库分发）：
  - `<BO2_GAME>\games\t6mp.exe`（32 位 PE）
  - 使用 IDA Pro 对 `t6mp.exe` 生成的只读分析库 `t6mp.exe.i64`（配置 `BO2_REA_PROJ` 或通过 `tools/paths.py` 指向本地逆向目录）
- **工具依赖**：
  - Python 3.10+
  - 仅原始二进制扫描脚本：纯 Python 标准库（无需 IDA）
  - IDA 反编译/交叉引用脚本：**IDA Pro 9.x**（`idalib` + Hex-Rays 反编译器，需在 IDA 绑定的 Python 环境中运行）

## 3. 脚本索引（`work/`）

| 脚本类别 | 文件 | 依赖 | 用途 |
|---|---|---|---|
| 原始二进制扫描 | `raw_scan_and_related.py`、`scan_gsc_tables.py`、`verify_exact_sites.py`、`verify_gsc_globals.py`、`verify_remaining.py` | Python 标准库 | 直接扫描 `t6mp.exe` 核对指令字节、GSC 内置函数表与全局地址 |
| Dvar 注册与引用 | `analyze_dvars.py`、`dump_reg_and_xrefs.py`、`trace_dvar_reads.py` | Python / IDA (`idalib`) | 枚举全部 `bot_*` dvar 注册点与交叉引用 |
| 引擎 AI 管线与结构体 | `trace_bot_engine.py`、`trace_bot_pipeline.py`、`dump_tables_and_bot_struct.py`、`inspect_bot_details.py`、`search_extra_strings.py` | IDA Pro (`idalib` + Hex-Rays) | 反编译人机更新管线、还原 `bot_t`（步长 `0x510`）结构与槽位基址 `0x02366BB4` |
| GSC 内置函数与 Plutonium 核对 | `check_builtins_and_pluto.py`、`check_gsc_methods.py`、`dump_all_gsc_builtins.py` | IDA Pro (`idalib`) | 核对 GSC 暴露的人机方法与客户端差异 |

运行示例（纯 Python 校验脚本）：

```powershell
python tools/BotEngineDiff/work/verify_exact_sites.py
```

详细地址表、反编译证据与寄存器上下文请参阅 [`REPORT.md`](REPORT.md)。
