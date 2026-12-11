# CallingCard — 18 人局名片 Hexed 逆向分析与修复记录

状态：**全部完成并已实测定稿**。基于本文结论实现的 Plutonium r5369 离线插件位于 [`plugins/CallingCard/`](../../plugins/CallingCard/README.md)（包含修复插件 `r5369_cardfix` 与只读监视插件 `r5369_cardmon`）。

## 1. 复现环境与脚本索引

仅在需要复现静态逆向结论时使用（日常编译/使用插件见 [`plugins/CallingCard/README.md`](../../plugins/CallingCard/README.md)）：

- **前置依赖**：
  - 用户自有 `<BO2_GAME>\games\t6mp.exe`（32 位 PE）及其 IDA Pro 9.x 分析库 `t6mp.exe.i64`（建议复制到独立临时目录再打开，避免破坏原库）。
  - **IDA Pro 9.x**（`idalib` + Hex-Rays 反编译器，用于无界面运行分析脚本）。
- **目录结构**：
  - `ida_scripts/`：核心静态验证与反编译脚本（`ida_q1.py` / `ida_q2.py` / `ida_q6.py` 查调用链与缓存表，`ida_calls.py` / `ida_dec.py` / `ida_dis.py` / `ida_rd.py` 辅助反编译与读取）。
  - 子目录中的深度专题报告与配套脚本：包含公开资料缓存完整生命周期分析（`A_profile_cache.md`）与人机名片分配分析（`BOT_card.md`）以及对应 `script1..8` 验证脚本。

---

## 2. 静态调用链与缓存结构（已核对反编译）

名片显示调用链：

```text
nameplate.lua (CoD.NamePlate.New)                    -- 播报弹窗 / 击杀回放 / 观战名片共用
  mat = UIExpression.EmblemPlayerBackgroundMaterial(controller, xuid, isSelf)
  -> UIStreamedImage:setImage(RegisterMaterial(mat))
sub_8BECE0  = EmblemPlayerBackgroundMaterial
  idx = sub_5DEE50(isSelf ? -1 : controller, xuid)
  name = sub_6AE180(idx)  -- idx < 0 或越界 -> 回退 emblem_bg_default (Hexed)
sub_5DEE50  = 查询公开资料缓存中的名片行号
  user = sub_4E8B80(controller, xuid)       -- 64 桶哈希，按 (xuid, controller) 查找/创建用户项
  prof = user[7]; 不匹配则 sub_6EB060(controller, xuid, type=1) 分配缓存槽
  if (prof.flags & 2) return u16 *(prof + 0x5B0) else return -1
sub_6EB060  = 缓存槽分配：先找同键；找不到则 LRU 淘汰最久未用槽（flags & 9 不淘汰），清零后返回（flags=0）
```

缓存类型表 `0x1020AE0`（每项 20 字节：槽数 / 槽大小 / 池地址 / TTL 秒 / 析构函数）：

| type | 数量 | 槽大小 | 池地址 | TTL |
|---|---|---|---|---|
| 0 | 64 | `0x420` | `0x2F43C20` | 900 |
| **1（公开资料，名片在 `+0x5B0`）** | **18** | `0x5B8` | `0x2F382B0` | 900 |
| 2 | 12 | `0x5B8` | `0x2F33E08` | 900 |
| 3 | 64 | `0x50` | `0x2F54428` | 15 |
| 4 | 16 | `0x468` | `0x2F3E9A0` | 900 |

---

## 3. 阶段 A：静态逆向关键事实

1. **名片有效标志依赖徽章渲染排队**：`sub_5BF5C0`（每帧由 `sub_6B7C00` 调用，局内每帧处理 4 格）重建条目时，先将名片行号写入 `+0x5B0`，再调用 `sub_523590` 申请徽章渲染；**仅当申请成功才置 `flags |= 2`**。未置 `2` 时 `sub_5DEE50` 返回 `-1` → 显示 Hexed。
2. **徽章渲染队列仅 4 格**（`dword_11A9E58`，每格 `0x59C`，状态 `0` 空 / `1` 等待 / `2` 渲染中 / `3` 完成）。4 格占满时 `sub_523590` 返回 `0`。
3. **渲染目标仅 18 张**（`emblem_slug_0..17`，`sub_7E9070`，占用标记 `byte_11AB4CC`）。`type-1`（18 格）与 `type-2`（12 格）共用这 18 张渲染目标；等待中的请求在 `sub_51C980` 中拿不到目标会持续等待无超时，直到持有者被淘汰触发析构 `sub_91A950` → `sub_698C10` 才释放。
4. **同一玩家占用两个键**：快照解析 `sub_706500`（`0x706A89`）以 `controller = -1` 预热每个客户端，而界面 / 本人资料刷新（`sub_5EA530`）使用 `controller = 0`。因此 18 人满员对局至少需要 **19 个键**，超出 `type-1` 的 18 格容量。
5. **人机 XUID 与名片**：人机 XUID 为 `0xFFFFFFFFFFFFFF00 | clientNum`（`sub_4ED6A0`，唯一非零）；原版人机名片在本地计算 `clientNum % sub_5C08B0()`，不走 Demonware。
6. **单纯扩充 `type-1` 到 64 格会适得其反**：更多条目会更快耗尽 18 张 `emblem_slug`，诱发渲染队列阻塞。

---

## 4. 阶段 B：运行时监视实测结论（`cardmon`）

在 Plutonium r5369 LAN 自定义房（2 人机开局 → 局内补满 18 人）通过只读插件 `cardmon.dll` 采样确认：

1. **r5369 同样复现该 bug**：2 人机时仅占用 3–5 格；补满 18 人后出现 19 个键（玩家本人 `c=-1` + 玩家本人 `c=0` + 17 名人机 `c=-1`），立即触发持续 LRU 淘汰抖动。
2. **被淘汰的往往是玩家本人**：`sub_6EB060` 在访问时间相近时优先淘汰低槽位，玩家本人最早进入缓存（位于槽 `0/1`），频繁被踢出。
3. **查询即分配空槽**：`sub_5DEE50` 查不到时当场分配空槽（`flags=0`）并立刻返回 `-1`（Hexed），需等待下一轮更新器重建；19 > 18 持续存在，导致反复变 Hexed。
4. **渲染队列未满死锁不是主因**：实测中 18/18 张 `emblem_slug` 占满但队列始终有空闲（`free=3`），因此根因确认为**缓存键冲突引起的 LRU 抖动**。
5. **排除 Lua 流式超时**：`streamed_image_timed_out` 仅在 `notificationpopups.lua` 注册，exe 与 `luistreamedimage.lua` 均无触发代码。

---

## 5. 阶段 C：三项修复与实测结果（`cardfix` v2）

在 [`plugins/CallingCard/r5369_cardfix/`](../../plugins/CallingCard/r5369_cardfix/README.md) 中实现以下修复（已全部实测定稿）：

### 5.1 键合并 + 渲染兜底（`fix_keys` + `fix_c1`）
- **`fix_keys`**：拦截 `sub_6EB060` 仅有的 4 处可能传入 `type == 1` 的调用（`0x425EC9`、`0x4B6A24`、`0x5DEEB8`、`0x6961D7`）；当 `type == 1` 且 `controller != -1` 时，若同 `xuid` 已存在 `controller == -1` 条目则直接复用，18 人稳定占 18 格，不再抖动。
- **`fix_c1`**：将 `0x5BF907` 处的 `jz`（`74 1C`）改为 `NOP`，即便徽章渲染队列满也先将名片标为有效，徽章由后续重试补渲。

### 5.2 人机随机名片（`bot_cards`）
- 原版 `sub_5BF5C0` 在 `0x5BF70C..0x5BF71E`（19 字节：`call sub_5C08B0; mov ecx,eax; mov eax,edi; cdq; idiv ecx; mov [esi+5B0h],dx`）直接按 `clientNum % 总背景数` 取固定行号（导致 17 名人机永远固定显示行 1..17，且行 1 本身就是 Hexed）。
- 补丁将这 19 字节窗口改写为 `push edi; push esi; call bot_row; add esp,8; nop×9`：
  - 使用每局变化的引擎种子（`0x28E5FA4` `sv.checksumFeed`、`0x28E5F48` `sv.serverId`、`0x28E5FA0` 开局帧时间，均在 `SV_SpawnServer` `0x469BC0` / `map_restart` `0x40B7C0` 更新）进行 `xorshift32` 洗牌；
  - 从 `cardfix.ini` 的 `[bot_cards] rows=`（默认武器页 117 张 + DLC 页末尾 6 张 `542-547` 共 123 张）按 `clientNum % n` 分配，同局内固定且人机间不重复。
  - 所有读取名片位置（`sub_8BECE0`、`sub_972A80`、`sub_982490`、`sub_98BF60`→`sub_98BCD0`、`sub_696170`）共用 `+0x5B0`，一处修改全局生效。

### 5.3 回菜单渲染目标泄漏修复（`fix_slug_leak`）
- **原版 bug**：退出对局回菜单时，`sub_5E05B0`（由 Live 会话初始化 `sub_4F35F0` 调用）直接对 5 个缓存池执行 `memset`（`0x5E05ED call _memset`），跳过析构函数 `sub_91A950`，导致 18 张 `emblem_slug` 永久泄漏（`slugs=18/18`、`hold=0`），第二局起所有徽章无法渲染。
- **修复**：将 `0x5E05ED` 处的 `call _memset` 替换为 `clear_pool(dst, val, size)`，按类型表定位对应池后，先对每个槽调用析构释放 `emblem_slug` 并取消挂起请求，再清零（不动 `0x5E05D3` 的用户哈希表 `memset`）。
- **实测验证**：回菜单时 `type 1` 析构 18 格、`type 2` 析构 12 格，`cardmon` 确认 `slugs` 归零，下一局徽章与名片均正常，`HEXED=0`。
