# 第三方工具与依赖说明（THIRD_PARTY）

**重要声明**：下表列出的所有第三方软件、客户端、可执行文件与运行库**均不随本仓库分发**。请从各自官方渠道下载并遵守其原有开源或软件许可协议；本仓库仅包含调用它们的自研脚本、文档与插件源码。

---

## 1. 游戏客户端与核心 Modding 工具

| 名称 | 用途 | 要求 / 实测版本 | 官方主页 / 获取方式 | 许可证 |
|---|---|---|---|---|
| **Plutonium（T6 客户端）** | 运行 BO2 多人模式 Mod、明文 GSC 脚本、Lua UI 覆盖与自定义地图（**请使用 LAN 模式**） | **r5369**（推荐，支持自定义 BSP 与内置池扩容）；旧版文档兼容说明涉及 r4047 | https://plutonium.pw | 闭源免费（以官方条款为准） |
| **Plutonium Plugin SDK（V1 头文件）** | 编译 `plugins/` 下的 r5369 离线插件 DLL（`poolexpand_wt`、`cardfix`、`botskill`） | V1 SDK | 搜索 `Plutonium plugin sdk`（官方插件开发头文件） | 以官方仓库为准 |
| **OpenAssetTools（OAT）** | `Linker.exe`（构建 `mod.ff` / `mod.iwd`）、`Unlinker.exe`（解包/回读 `.ff`）、`ImageConverter.exe`（DDS ↔ IWI） | **同时需要两个版本**：<br>• **0.34.1+**（`BO2_OAT_341`，武器构建必需，修复配件声效覆盖清零 bug）<br>• **0.34.0**（`BO2_OAT`，CharForge / Camo / UI 构建验证版本） | https://github.com/Laupetin/OpenAssetTools | GPL-3.0 |
| **OpenAssetTools BSP 分支（LJW-Dev）** | 仅 `MapPort` 编译自定义 T6 BSP 地图（主线 OAT 不支持从几何编译 BSP） | BSP 2.0 分支 | 搜索 `LJW-Dev OpenAssetTools BSP` | GPL-3.0（基于 OpenAssetTools） |
| **gsc-tool** | GSC 语法校验（供 `tools/gsc_check.py` 调用）、反编译原版脚本以及 `RequiemExport` 编译安卓用 `.gsc` | **1.6.2** | https://github.com/xensik/gsc-tool | GPL-3.0 |
| **GrayWolf** | 离线读取 IW5 / MW3 fastfile，导出武器 FX 与地图几何/碰撞/实体（供 `MW3Port`、`MapPort` 使用） | **0.13.0** | 搜索 `GrayWolf CoD fastfile` | GPL-3.0 |
| **Bot Warfare（T6）** | 多人模式人机 AI 增强、自动补位与配装基础脚本（`bots.gsc` + `bots_adapter_pt6.gsc`；本仓库 `bots_17.gsc` / `bots_dummy.gsc` 依赖其工作） | **1.1.1**（r5369 需配套新版适配层） | 搜索 `Bot Warfare T6 INeedGames` / `ineedbots` | GPL-3.0（以原仓库为准） |

---

## 2. 建模、预览与构建工具

| 名称 | 用途 | 要求 / 实测版本 | 官方主页 / 获取方式 | 许可证 |
|---|---|---|---|---|
| **Blender** | 人物/武器/迷彩/动画进游戏前的 EEVEE 渲染预览、PMX 渲染、MW3Port 动作预览面板、部分模型几何导出 | 4.x / 5.x（支持命令行无界面运行） | https://www.blender.org | GPL-3.0 |
| **Visual Studio 2022（MSVC x86 工具集）** | 从源码编译 `plugins/` 下的 32 位 x86 内存补丁插件 DLL（`build.bat` 调用 `vcvars32.bat` 与 `cl.exe`） | Visual Studio 2022（含 C++ 桌面开发与 x86 工具集） | https://visualstudio.microsoft.com | 专有软件（Community 版个人免费） |
| **.NET SDK** | 仅构建与运行 `tools/SnowExtract/`（UE4 资源提取命令行工具） | **.NET 10.0**（`net10.0`） | https://dotnet.microsoft.com | MIT |
| **CUE4Parse / CUE4Parse-Conversion** | `tools/SnowExtract/SnowExtract.csproj` 通过 NuGet 引用的 UE4 pak 解析与转换库 | `1.2.2.202611`（以 `.csproj` 为准） | 搜索 `FabianFG CUE4Parse` | Apache-2.0（以原仓库为准） |
| **7-Zip** | 仅 `tools/Release/` 离线安装包脚本用于压缩打包 | 任意现代 Windows 版本 | https://www.7-zip.org | GNU LGPL 等（详见官网） |
| **IDA Pro**（可选，仅研究脚本） | 仅运行 `tools/BotEngineDiff/`、`tools/CallingCard/`、`tools/MW3Port/research/` 下的离线静态逆向脚本（日常制作 Mod 不需要） | 9.x（支持 `idalib` / Hex-Rays） | 搜索 `Hex-Rays IDA Pro` | 商业软件 |

---

## 3. Python 与第三方 Python 库

| 名称 | 用途 | 安装方式 | 官方主页 | 许可证 |
|---|---|---|---|---|
| **Python** | 运行全部构建器、转换器、检查脚本与 WeaponForge GUI（需包含标准库 `tkinter`） | **3.10+** | https://www.python.org | PSF License |
| **Pillow（`PIL`）** | 贴图读写、裁切缩放、迷彩/图标/名片/主菜单背景生成与预览拼接（必需） | `pip install Pillow` | https://python-pillow.org | MIT-CMU（HPND） |
| **NumPy** | 迷彩程序化纹理生成、骨骼与网格数值处理（必需） | `pip install numpy` | https://numpy.org | BSD-3-Clause |
| **SciPy** | 仅个别 `CharForge` 网格拼接分析脚本使用（按需） | `pip install scipy` | https://scipy.org | BSD-3-Clause |
| **pefile** | 解析 PE 文件节与偏移，供 `plugins/` 离线静态验证脚本和 `WeaponLimit` 探针使用（按需） | `pip install pefile` | https://github.com/erocarrera/pefile | MIT |
| **Capstone** | x86 反汇编引擎，供 `PoolExpand` / `WeaponLimit` 离线分析脚本使用（按需） | `pip install capstone` | https://www.capstone-engine.org | BSD-3-Clause |

---

## 4. 参考项目致谢

- `MapPort` 的自定义 BSP 研究与工作流参考了社区作品 `zm_ShepsNacht` 及 `BO1-to-BO2-Porter`（搜索 `ShepFX BO1-to-BO2-Porter`）。
- 本仓库不包含上述任何第三方项目的二进制或受版权保护的游戏资产。
