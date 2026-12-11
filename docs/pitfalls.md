# 跨任务关键坑（实测踩坑记录）

本文总结跨武器、人物、迷彩、动画、脚本与插件开发中最常遇到、定位耗时最长的坑。所有条目均来自实测复现与根因确认。

---

## 1. OpenAssetTools（OAT）与 Zone 构建坑

### 1.1 Linker 外部引用写错会把原版全局贴图弄黑
- **规则**：凡不是本次 mod 自己制作的资产，在 `.zone` 中**一律写成外部引用**（双逗号语法）：
  ```text
  image,,<原版贴图名>
  material,,<原版材质名>
  xmodel,,<原版模型名>
  ```
- **后果**：如果漏写逗号写成普通资产声明，OAT 会打包出一个**没有像素数据**的同名 `image` 覆盖原版，直接把 `weapon_camo_neutral` 这类全局贴图弄黑，波及游戏里大量原版材质。

### 1.2 `--base-folder` 指错层级导致静默回退原版
- **规则**：`Linker.exe --base-folder` 必须指向**同时包含 `raw/` 和 `zone_source/` 的那一层目录**（通常是 `build/`）。
- **后果**：如果误写成 `build/raw`，Linker 找不到预期目录结构，会把所有本应编译进去的资源静默当成外部引用处理——构建不报错，进游戏后看到的却全是原版资产。

### 1.3 Zone 名称与 IWD 声明
- **规则**：Zone 名必须是 `mod`（即 `>name,mod`），编译产物才会叫 `mod.ff`。
- **贴图必备**：只要 mod 包含自定义贴图，zone 里必须加 `>iwd,mod` 并将生成的 `mod.iwd` 一同安装；OAT 打出的 `mod.ff` 本身不含贴图像素，缺 `mod.iwd` 会全部显示纯黑。

### 1.4 自定义资产不要与原版或参照枪重名
- **规则**：除非明确要替换原版资产，否则新制作的 `xanim`、`attachmentunique`、`weapon` 等资产名绝不能与原版或参照武器重名。
- **检查方法**：构建完成后用 `Unlinker.exe --list mod.ff` 回读产物列表，核对是否有意外重名覆盖原版资产的情况（移植武器第一版曾因 `attachmentunique` / `xanim` 重名污染原版参照枪）。

### 1.5 构建武器必须使用 OAT 0.34.1+（重要！）
- **根因**：**OAT 0.34.0 存在缺陷**，会把 `au_*_none` 的 `soundOverrides` 和 `effectOverrides` 字段写成 `0`；而 T6 引擎恰恰只读取这个槽位，结果导致**所有配件的枪声与枪口火光覆盖（例如消音器）全部失效**。
- **分工规则**：
  - **武器构建（MW3Port、WeaponForge 等）**：一律使用 **OAT 0.34.1+**（在 `tools/paths.py` 中配置为 `BO2_OAT_341` / `oat_341`；MW3Port `build_mod.py` 和 WeaponForge `config.json` 已默认指向 0.34.1）。
  - **人物、迷彩、UI 构建（CharForge、Camo、MainMenuBG、PrestigeClear 等）**：继续使用验证稳定的 **OAT 0.34.0**（配置为 `BO2_OAT` / `oat`）。

---

## 2. 脚本与 Lua 坑

### 2.1 `gsc-tool` 查不出 `Unresolved external`
- `gsc-tool` 只验证语法，不会校验你调用的外部函数或同文件函数是否存在；拼错函数名要到进游戏载图时才会抛出 `Unresolved external`。
- **应对**：每次改完 GSC 必须跑 `python tools/gsc_check.py`，它会在 `gsc-tool` 之外额外检查本文件未定义的 `::函数指针` 和同前缀函数调用；跨文件调用一律写全路径。

### 2.2 `getsubstr` 第三个参数是结束索引，不是长度
- T6 GSC 的 `getsubstr(str, start, end)` 中 `end` 是结束下标（不含），不是长度。曾因按「长度」传参导致后缀检测失败、把 `*_mp` 拼成 `*_mp_mp`。拆分前后缀优先用 `strtok`。

### 2.3 `getdvarintdefault` / `getdvarfloatdefault` 不是引擎内建
- 这两个函数定义在 `maps\mp\_utility` 中，并非 exe 内建函数，直接裸调会报未定义；跨文件调用需带路径或自行封装。

### 2.4 Bot Warfare 补人残留（`bots_manage_add`）
- Bot Warfare 在每局结束时 `handleBots()` 会把 `bots_manage_add` 写成当前场上人机数，导致下一局即便关了自动补位开关，人机仍会被自动加回来。详见 [`docs/BOTS.md`](BOTS.md) 与 [`scripts/mp/bots_17.gsc`](../scripts/mp/bots_17.gsc)。

---

## 3. 外部资产提取坑（UE4 / PMX）

- **反和谐 / 补丁 pak 优先**：从 UE4 游戏（如 Snowbreak）自提模型时，先确认是否需要读取反和谐或更新后的 pak，避免导出旧版或被遮挡的网格。
- **材质标志检查**：导出后务必核对材质 JSON 中的 `UseUV1`（决定是否使用第二套 UV）和 `TwoSided`（决定裙摆、薄布、发片等是否需要双面渲染，避免单面透视穿帮）。
- **密钥与素材保密**：如果本地工具需要密钥文件（如 `tools/SnowExtract/aes_key.txt`），**严禁提交到仓库、严禁在日志或文档中打印密钥**；从第三方游戏或社区 PMX 提取的素材仅供个人离线学习与游玩，不得二次分发。

---

## 4. 资源池与内存补丁坑

- **只扩池不查伴随表 = 静默内存损坏**：扩容任意资产池时，若遗漏按池下标寻址的静态数组（如 `g_materialTable` 或武器去重表），游戏不会在加载时报错，而是在对局中引发看似无关的症状（迷彩全黑、预览棋盘格、随机崩溃）。详见 [`docs/limits.md`](limits.md)。
- **Plutonium 自动更新**：官方 r5369 客户端可能自动更新导致 exe 内存偏移变动。所有插件（`plugins/`）均带有启动前逐字节校验，若发现字节不符会自动 `ABORT` 并停用补丁、不破坏游戏；若需要恢复功能，需用各插件目录内的 `verify_static.py` 针对新版 exe 重新核对偏移后再从源码编译。
- **仅限离线 / LAN 模式**：凡 `plugins\` 目录下存在任何自编 DLL 时，**绝对不要以非 LAN 模式启动或连接公开服务器**。
