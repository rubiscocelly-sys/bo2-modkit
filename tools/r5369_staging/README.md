# r5369_staging — Plutonium r5369 迁移辅助脚本

用于配合 [`docs/R5369_MIGRATION.md`](../../docs/R5369_MIGRATION.md) 的两个 PowerShell 辅助脚本。**运行前请先完全关闭 Plutonium / 游戏进程。**

## 1. `bots_switch.ps1` — 快速启用/禁用 r5369 的 Bot Warfare 脚本组

在 `%LOCALAPPDATA%\Plutonium\storage\t6\raw\scripts\mp\` 中批量复制或移除 `bots.gsc`、`bots_adapter_pt6.gsc`、`bots_17.gsc`、`bots_dummy.gsc`（便于在测试 r5369 适配层或回退原版 AI 之间快速切换）。

- **本地输入**：需先在本目录旁新建 `bots/` 子目录并放入你自己的 4 个 `.gsc`（其中第三方 Bot Warfare 的 `bots.gsc` 与 `bots_adapter_pt6.gsc` 不随本仓库分发，见 [`THIRD_PARTY.md`](../../THIRD_PARTY.md)）。
- **用法**：
  ```powershell
  # 启用（复制到 r5369 raw\scripts\mp）
  .\tools\r5369_staging\bots_switch.ps1 -mode on

  # 禁用（从 r5369 raw\scripts\mp 移除）
  .\tools\r5369_staging\bots_switch.ps1 -mode off
  ```

## 2. `save_compat.ps1` — 将 r4047 的 Mod 存档迁移到 r5369（支持回滚）

将旧版 r4047 位于 `<BO2_GAME>\storage\t6\mods\<ModName>\` 的 `mpStats` 与 `mpClassSets` 复制到 r5369 的 `%LOCALAPPDATA%\Plutonium\storage\t6\players\mods\<ModName>\`，以保留旧档的等级、解锁和自定义配装。

- **参数**：
  - `-mode apply | restore`（必填）：`apply` 拷入 r4047 存档，`restore` 从 `-BackupDir` 恢复 r5369 原存档
  - `-GameDir`：BO2 根目录（默认读 `BO2_GAME` 环境变量）
  - `-ModName`：目标 Mod 名（默认 `mp_weaponforge`）
  - `-BackupDir`：存放 r5369 原存档备份的目录（建议 `apply` 前先手动备份 r5369 原档）
- **用法**：
  ```powershell
  # 迁移存档（确保 Plutonium 已关闭；脚本会检测进程是否存在）
  .\tools\r5369_staging\save_compat.ps1 -mode apply -GameDir "<BO2_GAME>" -ModName mp_weaponforge

  # 回滚到备份的 r5369 原存档
  .\tools\r5369_staging\save_compat.ps1 -mode restore -ModName mp_weaponforge -BackupDir "<BACKUP_DIR>"
  ```
