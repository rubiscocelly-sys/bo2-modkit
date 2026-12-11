# 推荐开发与测试工作流

本文整理在 BO2（Plutonium T6）离线 mod 开发中行之有效的标准流程、备份规范与安全守则。

---

## 1. 基本原则：先确认机制，再动手改

1. **先读原版数据**：修改任何游戏行为前，先查原版反编译脚本、stringtable 或 Unlinker 导出的资产 JSON，确认引擎机制，不凭猜测硬写。
2. **改动优先级**：优先采用 **GSC 脚本 → Lua UI 覆盖 → `mod.ff` / `mod.iwd`**；非引擎硬限制（如武器去重表 `[256]`、资料缓存 18 格、引擎层人机难度 dvar）不碰内存补丁，绝不直接修改游戏原版 `zone/` 或 exe 文件。
3. **诚实标注验证状态**：区分四种状态并在文档中注明——**已定稿**（实机进游戏测试通过）、**部分实测**、**未实测**、**已放弃**；未经进游戏实测的结论必须明确说明。

---

## 2. 标准迭代循环：静态检查 → 预览 → 进游戏实测

### 第一步：离线静态检查
- **GSC 脚本**：每次改动后立即运行：
  ```powershell
  python tools/gsc_check.py
  ```
- **Mod 构建产物**：构建完成后，用 OAT `Unlinker.exe --list mod.ff` 回读资产清单，确认没有误打入未带像素的同名原版 `image`，也没有意外覆盖原版参照枪的 `xanim` / `attachmentunique`。
- **Python 工具自测**：例如 WeaponForge 修改后先运行 `python tools/WeaponForge/forge_core.py --selftest`；路径变更后先运行 `python tools/paths.py`。
- **内存补丁插件**：改动任何偏移或汇编前，先运行插件目录下的 `verify_static.py` 离线核对 `t6mp.exe` 原始字节，并在 `.ini` 中用 `dry_run=1` 做只读预检。

### 第二步：Blender 离线预览
- 凡涉及模型、贴图、骨骼、动作的修改，进游戏前一律先在 **Blender（EEVEE）** 中渲染预览：
  - **人物模型**：PMX 预处理用 `tools/SnowExtract/render_pmx.py`；进游戏前先在 Blender 姿态面板检查关节变形与穿模。
  - **MW3 武器移植**：用 `tools/MW3Port/` 的 Blender N 面板逐一演示动作与铁瞄对齐。
  - **自定义迷彩**：用各迷彩目录下的 `tools/class_row.py` 渲染标准对比图。

### 第三步：安装与进游戏实测
1. **替换已加载 mod 前必须完全关闭游戏**（含 Plutonium 进程）。游戏本次未加载过的全新 mod 文件夹可以直接复制。
2. 若修改了全局脚本/Lua，在 r5369 下运行：
   ```powershell
   python tools/r5369_sync.py
   ```
3. 以 **LAN 模式**启动 Plutonium T6，加载目标 mod，必要时使用无 AI 假人脚本（[`docs/dummy_commands.md`](dummy_commands.md)）或发枪命令（[`docs/give_weapon_list.md`](give_weapon_list.md)）快速逐项验收。
4. 检查日志（`%LOCALAPPDATA%\Plutonium\storage\t6\main\console_mp.log` 及各插件 `plugins\*.log`）确认无 `LUI_ERROR`、`Unresolved external` 或 `ABORT`。

---

## 3. 备份与目录卫生规范

- **改动/删除游戏目录前先列出内容**，确认范围后再操作。
- **永远不要删除整个 mod 文件夹**：游戏在 mod 目录（或 r5369 的 `players\mods\mp_<名>\`）保存玩家存档（`mpStats`、`mpClassSets`、`games_mp.log`）。卸载或重建时只删除/替换 `mod.ff`、`mod.iwd`、`mod.json`。
- **原版/第三方文件备份**：首次修改任何非自建文件（原版脚本、第三方脚本、客户端随附文件）前，保留一份带统一后缀（如 `.bak17`）的原件，一个文件留一份。
- **旧构建归档**：不要在 `mods\mp_<名>\` 目录内原地堆积旧版 `mod.ff.old`；替换前将旧版 `mod.*` 移到仓库外的本地归档目录（例如按日期分类的 `_archive/`）。
- **严禁把备份放进会被自动扫描的目录**：
  - 例如 `tools/AnimForge/packs/`、`skills/`、`scripts/mp/` 等目录会被脚本或工具自动枚举，备份文件放进去会造成重复加载或误解析。
- **区分可重建缓存与源码/手调配置**：
  - **可随时删除重建**：各工具的 `build/`、`work/_merged_*`、Unlinker 临时解包目录。
  - **不要误删**：手工调教好的模型配置、手绘贴图源、对齐参数与工程脚本。

---

## 4. 命名约定

- **Mod 文件夹**：`mp_<纯ASCII名>`（例如 `mp_weaponforge`、`mp_mw3_rifles`）。
- **原创/换皮新武器**：使用完整词组的大小写混合命名（如 `<WeaponName>_mp`），避免难以辨认的首字母缩写。
- **MW3 移植武器**：统一使用 `mw3_<枪名>_mp`。

---

## 5. 配合 AI 编程助手（Claude Code）使用

- 本仓库根目录的 [`CLAUDE.md`](../CLAUDE.md) 与 [`skills/`](../skills/) 为 Claude Code 提供了完整的 BO2 T6 领域知识与分任务 SOP：
  - 做人物模型任务 → 加载 `skills/bo2-player-model/`
  - 做 MW3 武器移植 → 加载 `skills/bo2-mw3-weapon-port/`
  - 做第一人称武器动作 → 加载 `skills/bo2-weapon-anim/`
  - 做迷彩研究或制作新迷彩 → 加载 `skills/bo2-weapon-camo/`、`skills/bo2-custom-camo/`
  - 做外部枪模换皮 / 新武器 → 加载 `skills/bo2-weapon-model-swap/`
- 批量文件处理、资料整理或静态分析草稿可以按需委托给子代理（sub-agent）完成，但最终改动应先通过离线静态检查，再由用户进游戏实测验收。
- **安全边界**：切勿让自动化脚本或代理自动向 Plutonium 目录部署未经审查的二进制补丁，也不要自动启动联网游戏。
