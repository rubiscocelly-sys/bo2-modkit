# CardFix — 名片 Hexed 修复插件（Plutonium r5369 LAN，`t6mp`）

> **安全与免责声明**：本插件修改游戏进程内存，**严格仅限 Plutonium r5369 LAN 离线模式使用**，切勿在联网或公共服务器加载。本仓库不分发编译后的 DLL，请按 [`../README.md`](../README.md) 自行从源码编译；Plutonium 更新若改变内存布局，内置字节校验会自动禁用本插件。

状态：**已定稿 / 已实测**（v2：`fix_keys` + `fix_c1` + `bot_cards` + `fix_slug_leak`，玩家名片、徽章与人机随机名片均正常）。完整逆向分析见 [`tools/CallingCard/README.md`](../../../tools/CallingCard/README.md)。不适用于 r4047。

## 1. 修复内容与根因

**根因**（由 `cardmon` 实测确认）：`type-1` 公开资料缓存仅 18 格，键为 `(xuid, controller)`。快照解析为每个玩家建立 `controller = -1` 的键，而本人资料刷新（`sub_5EA530`）与玩家卡等 UI 路径又建立 `controller = 0` 的键。18 人局需要 19 个以上键位，缓存持续互相挤出；查询命中被挤出的键时，游戏当场分配空槽并返回 `-1`，表现为名片变 **Hexed**。

| INI 开关 | 补丁位置 | 作用 |
|---|---|---|
| `fix_keys` | 4 处 `call sub_6EB060` 重定向到插件包装函数：`0x425EC9`（`sub_425E80`）、`0x4B6A24`（`sub_4B69C0`）、`0x5DEEB8`（`sub_5DEE50`）、`0x6961D7`（`sub_696170`） | `type == 1` 且 `controller != -1` 时，若同 `xuid` 已有 `controller == -1` 条目则直接复用，不再新建第二个键；18 人局稳定占 18 格不再抖动 |
| `bot_cards` | `0x5BF70C` 19 字节窗口改为 `push edi; push esi; call bot_row; add esp,8; nop×9` | 人机名片按每局洗牌后的行号表 `[clientNum]` 分配；行号表来自 `cardfix.ini` 的 `[bot_cards] rows=`（默认武器页 117 张 + DLC 国旗 542–547 共 123 张），同局内固定且人机间不重复 |
| `fix_slug_leak` | `0x5E05ED`：`sub_5E05B0` 清缓存循环中的 `call _memset` → `clear_pool` | 清空前对每槽调用析构 `sub_91A950`，释放 18 张 `emblem_slug` 并取消等待中的渲染（修复原版回菜单后泄漏导致后续徽章不渲染的问题） |
| `fix_c1` | `0x5BF907` 的 `jz`（`74 1C`）→ `NOP` | 徽章渲染排不上队时仍将名片标为有效；徽章由游戏原有重试逻辑补渲 |

- 上述 4 处是 `sub_6EB060` 仅有可能传入 `type == 1` 的调用点（其余 5 处均传常量 0/2/3，且 exe 中无该函数指针），可由 `verify_static.py` 逐一验证。
- **回退机制**：若 `controller == -1` 条目持续无效超过 `invalid_grace_ms`（默认 5 秒），自动退回原分配逻辑；菜单或局外玩家保持原路径。
- **启动前校验与安全回滚**：写入前逐字节校验全部目标位置原始字节，任意一处不符即零写入并记录 `ABORT`；若写入中途失败则回滚全部已写字节。成功打补丁后将自身 DLL 钉住防止被卸载。
- 可与 `cardmon.dll` 同时加载：`cardmon` 严格只读，且预检地址与本插件补丁不重叠。

## 2. 构建与文件

- `cardfix.cpp` / `cardfix.def` / `build.bat`：源码与构建脚本（Visual Studio 2022 x86，通过 `vswhere` 或 `VSDEVCMD` 定位 `vcvars32.bat`；SDK 头文件默认引用 `..\..\PoolExpand\r5369_plugin\untrusted\`）。
- `cardfix.ini`：各功能开关、`[bot_cards] rows=` 配置与 `dry_run=1`（仅校验不写入）。
- `verify_static.py`：离线静态校验脚本（需 `pefile`）。

```powershell
plugins\CallingCard\r5369_cardfix\build.bat
python plugins/CallingCard/r5369_cardfix/verify_static.py
```

## 3. 安装与卸载

1. 完全关闭游戏与 Plutonium。
2. 将 `cardfix.dll` 与 `cardfix.ini` 复制到 `%LOCALAPPDATA%\Plutonium\plugins\`（仅限 LAN 模式；如需对比可同时保留 `cardmon.dll`）。
3. **卸载**：关闭游戏后删除上述两个文件；也可在 `cardfix.ini` 中分别关闭开关或设 `dry_run=1`。

## 4. 日志解读（`plugins\cardfix.log`）

- **启动成功**：7 行 `VERIFIED` → 7 行 `PATCHED`（4 个调用点 + C1 + 人机名片窗口 + 清缓存调用）→ `module pinned` → `status: fix_keys=ACTIVE fix_c1=ACTIVE fix_slug_leak=ACTIVE bot_cards=ACTIVE (123 rows: ...)`。
- **对局记录**：每局开局输出 `bot cards: new match seed ...`；回菜单时输出 `pool clear (sub_5E05B0): type 1/2, N slots destructed`。
- **异常中止**：若出现 `ABORT`，说明游戏版本/内存字节不符，插件已自动禁用且未修改任何字节。
- **定期统计**（每 30 秒，有变化才写入）：`stats redirect=… (while_invalid=…) grace_out=… passthru=…`
  - `redirect`：`controller = 0` 查询合并到 `-1` 条目的次数；
  - `passthru`：不存在 `-1` 条目、走原逻辑的次数；
  - `grace_out`：`-1` 条目无效超时、回退原逻辑的次数。

验证方法：LAN 自定义房 2 人机开局 → 补满 18 人游玩数分钟，观察击杀播报与观战中玩家及人机名片；配合 `cardmon.log` 应看不到 `c=0` 条目，`type-1` 稳定在 18 格且无 `HEXED`。
