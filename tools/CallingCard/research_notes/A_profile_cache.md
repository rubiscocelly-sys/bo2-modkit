# T6 (`t6mp.exe`) 公开资料 / 名片背景缓存静态逆向报告

分析对象：`t6mp.exe`（基址 `0x400000`，32 位 PE）。所有 VA 地址、反编译片段与反汇编指令均来自对本地 `<BO2_GAME>/games/t6mp.exe` 副本的 IDA Pro 9.3 / Hex-Rays 静态分析，配套脚本位于本目录 `scripts/` 下（原始输出为本地运行生成）。

---

## A1 Lifecycle

### 1. 缓存总体架构与类型表 (`0x1020AE0`)

公开资料与徽章/状态缓存由三层结构组成（初始化于 `sub_5E05B0`，`0x5e05b0`）：

1. **自旋锁 / 引用计数**：`&unk_2F382A8` / `dword_2F382AC`（加锁函数 `sub_4F76E0` @ `0x4f76e0` / `sub_656E50` @ `0x656e50`，解锁函数 `sub_62F940` @ `0x62f940`）。
2. **64 桶哈希索引表**：`unk_2F43020..0x2F43C20`（64 项 × 48 字节 = `0xC00` 字节），由 `sub_4E8B80(int controller, int xuid_lo, int xuid_hi)`（`0x4e8b80`）按 `(xuid, controller)` 查找或 LRU 分配用户记录。用户记录偏移 `+0x18..+0x28`（`v[6]..v[10]`）保存指向 type 0..4 缓存槽的指针（`v[type + 6]`）。
3. **5 类缓存池类型表**：位于 `0x1020AE0..0x1020B43`（每项 20 字节：`{count, slotSize, pool, ttlSec, dtor}`）：
   - `type 0` @ `0x1020ae0`：`count=64, size=0x420, pool=0x2F43C20, ttl=900, dtor=0x0`（DW `ddl_mp/player.ddl` 公开资料原始数据，含 rank/prestige/kills/wins/emblem/fileID/combatRecordInfo）。
   - **`type 1` @ `0x1020af4`**：`count=18, size=0x5B8 (1464B), pool=0x2F382B0, ttl=900, dtor=0x91a950 (sub_91A950)`（已解包的 32 层徽章 + **+0x5B0 名片背景 ID** + 合成贴图句柄）。
   - `type 2` @ `0x1020b08`：`count=12, size=0x5B8, pool=0x2F33E08, ttl=900, dtor=0x91a950 (sub_91A950)`（另一份徽章/名片缓存，由 `sub_54F120` 读 `+0x5A4`、由 `sub_6B7C00` 以 `a2=1` 传给 `sub_5BF5C0`）。
   - `type 3` @ `0x1020b1c`：`count=64, size=0x50, pool=0x2F54428, ttl=15, dtor=0x0`（在线状态/Presence 字符串）。
   - `type 4` @ `0x1020b30`：`count=16, size=0x468, pool=0x2F3E9A0, ttl=900, dtor=0x0`（战队/League 徽章 DDL 数据）。

### 2. `sub_6EB060` 的全部 9 个调用者分类

槽位分配器 `sub_6EB060(int controller, int xuid_lo, int xuid_hi, int type)`（`0x6eb060`）在全程序仅有 9 个直接代码引用（均已反编译确认）：

| 调用者 VA | 传入 `type` | 角色 / 用途 | 关键反编译证据 |
|---|---|---|---|
| `0x425e80` (`sub_425E80`) | **通用 (`a4`: 0/1/2/3/4)** | 通用槽位获取/分配包装函数；自身不加锁，由其 33 个调用者加锁后调用。其中传 `type=1` 的调用点有 `0x4030b9` (`0x402fd0`)、`0x5c8345` (`0x5c81e0`)、`0x5d8693` (`0x5d8660`)、`0x5ea614` (`0x5ea530`)、`0x6512ac` (`0x651110`)、`0x98bfac` (`0x98bf60`) | `result = (_DWORD *)v4[a4 + 6]; if (!result || ...) { result = (_DWORD *)sub_6EB060(v4[2], *v4, v4[1], a4); v4[a4 + 6] = result; }` |
| `0x4b69c0` (`sub_4B69C0`) | **`1`** | **Type-1 失效器**：把指定 `(controller, xuid)` 标为过期（`flags |= 4` @ `0x4b6a38`）；由大厅/队伍更新 `sub_601A60` (`0x601ebe`) 与快照解析 `sub_706500` (`0x706a75`) 调用 | `v4 = (_DWORD *)sub_6EB060(v3[2], *v3, v3[1], 1); ... v5[6] |= 4u; v5[5] = _time64(nullptr);` |
| `0x4b83c0` (`sub_4B83C0`) | **`0`** | 本地玩家 `uploadprofile` 触发器（控制台命令 `0x91a9a0` -> `0x4fed20` -> `0x4b83c0`）；若 `flags & 2` 则置 `flags |= 0x41`（`0x4b846a`）以触发 `sub_62DE20` 上传 | `v4 = (_DWORD *)sub_6EB060(v2[2], *v2, v2[1], 0); ... if ((v3[6] & 2) != 0) v3[6] |= 0x41u;` |
| `0x54f120` (`sub_54F120`) | **`2`** | Type-2 合成徽章句柄读取器；若 `flags & 2` 返回 `v4[361]`（`+0x5A4`），否则返回 `0`；由 `0x574500` 调用 | `v5 = (_DWORD *)sub_6EB060(v3[2], *v3, v3[1], 2); ... if ((v4[6] & 2) != 0) result = v4[361]; else return 0;` |
| `0x569520` (`sub_569520`) | **`3`** | Type-3 在线状态指针读取器；若 `flags & 2` 返回 `v4 + 8`（`+0x20`），否则 `nullptr`；由 `0x42d1a0`/`0x6982d0`/`0x919f90` 调用 | `v5 = (_DWORD *)sub_6EB060(v3[2], *v3, v3[1], 3); ... if ((v4[6] & 2) != 0) return v4 + 8; else return nullptr;` |
| `0x5aebf0` (`sub_5AEBF0`) | **`3`** | Type-3 在线状态字符串拷贝器；若 `flags & 2` 调用 `sub_667EB0` 拷贝到缓冲区，否则返回 `""`；由 `0x49f550`/`0x618070`/`0x66e790`/`0x982490` 调用 | `v7 = (_DWORD *)sub_6EB060(v5[2], *v5, v5[1], 3); ... if ((v6[6] & 2) != 0) { sub_667EB0((int)(v6 + 8), a3, Size); ... }` |
| `0x5dee50` (`sub_5DEE50`) | **`1`** | **名片背景 ID 读取器**：若 `flags & 2` 返回 `*(uint16*)(v4 + 0x5B0)`，否则 `-1`；由 `UIExpression.EmblemPlayerBackgroundMaterial` (`0x8bece0`) 及玩家信息构造器 `0x972a80`、`0x982490` 调用 | `v5 = sub_6EB060(v3[2], *v3, v3[1], 1); ... if ((*(_DWORD *)(v4 + 24) & 2) != 0) result = *(unsigned __int16 *)(v4 + 1456); else return -1;` |
| `0x696170` (`sub_696170`) | **`1`** | **Type-1 徽章句柄读取与快照预热器**：若 `flags & 2` 返回 `+0x5A4` 句柄（可选通过 `sub_603660` 写 `fileID`），否则 `0`；由 `0x481090`、`0x4b38f0`、`0x651110` 及快照解析 `0x706500` (`0x706a89`) 调用 | `v6 = sub_6EB060(v4[2], *v4, v4[1], 1); ... if ((*(_DWORD *)(v5 + 24) & 2) != 0) { ... result = *(_DWORD *)(v5 + 1444); }` |
| `0x6b54a0` (`sub_6B54A0`) | **`0`** | 清除本地玩家 type-0 上传标志（`flags &= ~0x41` @ `0x6b554a`, `v3[4] = 0`）；由 `0x4a5070`、`0x6700c0` 调用 | `v4 = (_DWORD *)sub_6EB060(v2[2], *v2, v2[1], 0); ... if ((v3[6] & 2) != 0) { v3[6] &= 0xFFFFFFBE; v3[4] = 0; }` |

### 3. Type-1 槽位布局与 `entry + 0x18` (`+24`) 标志位含义

经 `sub_6EB060`、`sub_5DEE50`、`sub_696170`、`sub_5BF5C0` 与析构函数 `sub_91A950` 交叉验证，type-1 槽位（`0x5B8` = 1464 字节）布局如下：
- `+0x00..+0x07` (`v[0..1]`): `uint64_t xuid`
- `+0x08` (`v[2]`): `int controller`（`-1` 或本地控制器号 `0..3`）
- `+0x0C` (`v[3]`): `int type`（`1`）
- `+0x10` (`v[4]`): `uint32_t lastFetchTime`（`_time64`，新分配槽清零为 `0`）
- `+0x14` (`v[5]`): `uint32_t lastAccessTime`（`_time64`，用于 `sub_6EB060` LRU 淘汰）
- `+0x18` (`v[6]`): `uint32_t flags`
- `+0x20..+0x59F` (`v[8..359]`): 32 层徽章结构（32 × 44 = 1408 字节）
- `+0x5A0` (`v[360]`): 异步徽章合成任务 ID（`sub_523590` 分配，由 `sub_4E8B50`/`sub_6B5E90` 轮询回收，析构时 `sub_698C10` 取消）
- `+0x5A4` (`v[361]`): 合成徽章贴图句柄（`emblem_slug_%d`，析构时 `sub_5218B0` 释放）
- `+0x5A8..+0x5AF` (`v[362..363]`): `uint64_t fileID`
- **`+0x5B0` (`*(uint16*)(v + 1456)`, `word[728]`)**: **名片背景行号**（传给 `sub_6AE180` 查 `emblemsOrBackings.csv`）
- `+0x5B4` (`v[365]`): 解析后的材质指针（`sub_6AE180` 返回值）

各标志位（基于反编译/反汇编实证）：

- **`0x1`（在途上传/固定不淘汰）**：在 `sub_6EB060` (`0x6eb0be`: `test byte ptr [eax+18h], 9`) 阻止淘汰，在 `sub_42FFC0` / `sub_5BC0C0` / `sub_6C6FB0` 阻止重复发起 GET。仅用于 type-0 上传/脏标记（置位于 `0x4b846a`, `0x570fbc`, `0x5c831d`, `0x5ea5ea`, `0x6f15ad`, `0x91ad7d`, `0x91adc7`；清除于 `0x6b554a`, `0x91ab3c`, `0x6eb119`）。**Type-1 槽位从未见置位 `0x1`**。
- **`0x2`（数据有效/就绪）**：Type-1 读取端 `sub_5DEE50` 与 `sub_696170` 均以 `(flags & 2) != 0` 为准；未置位则分别返回 `-1`（`emblem_bg_default` / Hexed）与 `0`。
  - 置位：`sub_5BF5C0` @ `0x5bf917`（type-1/2，前提是 `sub_523590` 返回非 0）；type-0/3/4 写回在 `0x4030a4`, `0x6e43a6`, `0x8772ea`, `0x91aa29`, `0x91ac51`, `0x91adca`。
  - 清除：`sub_6EB060` (`0x6eb119` `memset`)、启动初始化 `sub_5E05B0` (`0x5e05d3` `memset`)。
- **`0x4`（过期 / 需刷新重建）**：当 `now - lastFetchTime > ttlSec`（900 秒；新槽 `lastFetchTime == 0` 因此立即满足 `now - 0 > 900`）时由各读取函数置位，或被主动失效置位。
  - 置位：TTL 检查 `0x4b8448`, `0x54f1bd`, `0x5695bd`, `0x576dfe`, `0x5aec90`, `0x5deeee`, `0x69620d`, `0x6b5528`；主动失效 `sub_4B69C0` (`0x4b6a38`), `sub_585EB0` (`0x585ebb`), `sub_55DFF0` (`0x55e030`)。
  - 清除：type-1/2 在 `sub_5BF5C0` (`0x5bf917`: `v9[6] = v9[6] & 0xFFFFFF79 | 2`，**仅在 `sub_523590` 成功时**清除 `0x84` 并置 `0x2`)；type-0 在 `sub_42FFC0` (`0x4301a3`)；type-3 在 `sub_6C6FB0` (`0x6c70c4`)；type-4 在 `sub_5BC0C0` (`0x5bc18a`)；`memset` 于 `0x6eb119`, `0x5e05d3`。
- **`0x8`（本地玩家固定不淘汰）**：`sub_6EB060` (`0x6eb0be`) 检查 `flags & 9`。仅由 `sub_42FFC0` (`0x430080`, type-0) 与 `sub_6C6FB0` (`0x6c7062`, type-3) 对当前本地 XUID 置位，并对其余 XUID 清除（`0x430192`, `0x6c70b3`）。**Type-1 从未置位 `0x8`**，因此本地玩家的 type-1 槽位随时可被淘汰。
- **`0x10`（近期被查询 / 活跃需求）**：几乎所有读取函数每次访问都置 `0x10`（`0x4b8429`, `0x54f19e`, `0x56959e`, `0x576ddf`, `0x5aec71`, `0x5deecf`, `0x6961ee`, `0x6b5509`）。在 `sub_5BF5C0` (`0x5bf6c8`) 中触发条件为 `(v12 & 4) != 0 || (v12 & 0x10) != 0 && !sub_47EAC0(v9[361])`，进入处理后立即清除 `0x10`（`v9[6] &= ~0x10u`）。
- 其他观察到的标志位：`0x20` = DW 请求失败/无此玩家公开资料（`0x91ab16`, `0x91ad07`，经 `0x5bf814` 从 type-0 传给 type-1，`sub_98BF60` 与 `sub_651110` 见此位停止转圈并回退）；`0x40` = 强制立即上传本地资料；`0x80` = 异步徽章合成完成。

### 4. 拉取触发、结果写回与「淘汰后重建是否会重新请求」

完整请求链（均已反编译验证）：
- **每帧调度**：`sub_446460` -> `sub_420210` (`0x420210`) -> `sub_6B7C00(0, v9)`（`0x6b7c00`）。
  - 其中 `v9` 在 `sub_420210`（`0x4202b0` 调用 `sub_684670(0)`、`0x4203d6` 调用 `sub_6E6500`、`0x4203ee` 调用 `sub_6B7C00`）计算：`v6 = sub_684670(0)`（检查 `dword_11C7840` bit 5），`if (v6 && !sub_6E6500(sub_705300(0))) v9 = true;`。
  - **关键分支**：在 `sub_6B7C00` 中，当 `a2 != 0`（对局内：`0x6b7c1e..0x6b7c68`）时，仅轮询 type-1（**每次只扫 4 格**，`push 4` @ `0x6b7c1e`）、type-2（3 格）与 type-4（4 格），**完全跳过 `sub_42FFC0`（type-0 DW 请求）和 `sub_6C6FB0`（type-3）**！仅当 `a2 == 0`（`0x6b7c69..0x6b7ce1`，大厅/非局内）时才执行 `sub_42FFC0`（批量最多 16 个 XUID 调用 `sub_A44AB0` 发起 Demonware `pcacheGetPublicProfiles`）及 `sub_6C6FB0`，并将 type-1 扫表批大小设为 `18`。
- **DW 回调写回**：`pcacheGetPublicProfiles` 成功回调 `sub_91AB90`（`0x91ab90`，通过任务表 `0xc8a7a0` 挂接）用 `ddl_mp/player.ddl` 解码（或置默认值）写入 **type-0** 槽位 `+0x20` 并置 `flags |= 2`（`0x91ac51`）；未返回或失败则调用 `sub_91AAD0` / `0x91ad07` 置 `flags |= 0x20`。
- **Type-1 填充 (`sub_5BF5C0`, `0x5bf5c0`)**：对满足 `(v9[6] & 4) != 0 || ((v9[6] & 0x10) != 0 && !v9[361])` 的 type-1 槽位按三种来源填充：
  1. **人机 XUID (`(v13 & 0xFFFFFF00) == 0xFFFFFF00 && v14 == -1`)**（`0x5bf6d1..0x5bf70c`）：不查 DW，直接赋值 `*((_WORD *)v9 + 728) = (unsigned __int8)v13 % sub_5C08B0();`（`+0x5B0` = `clientNum % 背景总数`）。
  2. **`controller == -1` (`v9[2] == -1`)**（`0x5bf7a5..0x5bf7b5`）：通过 `sub_522D80(&Tm, *v9, v9[1])`（或 `sub_473680`）找到客户端编号 `v18`，读取配置串 `sub_454410(v18 + 342)`，调用 `sub_56DC80` -> `sub_50D860` / `sub_4FC4E0` 直接把编码在 configstring 里的 `backgroundId` 写入 `+0x5B0` 与 32 层徽章。
  3. **其余 `controller != -1`**（`0x5bf804..0x5bf84a`）：调用 `sub_425E80(v6, v13, v14, 0)` 取 **type-0** 槽位；若 `sub_576DD0(type0)` 为真（type-0 有 `flags & 2`）且时间较新，调用 `sub_5A1540` -> `sub_6F0FD0` 从 type-0 DDL 解包写入 `+0x5B0` 和 32 层徽章。
  4. **最终提交门控（极关键）**：上述三条路径都必须经过 `0x5bf8f7: v23 = sub_523590(v9 + 8, 32);`，**只有当 `v23 != 0` 时**才会在 `0x5bf917` 执行 `v9[6] = v9[6] & 0xFFFFFF79 | 2`（清 `0x84` 并置 `0x2`）和更新 `v9[4] = _time64(nullptr)`！

**核心问题结论：被淘汰后重建的空槽是否会被重新请求？**
- **答案：`yes`（有条件重新拉取，并非"绝对不重拉"）**。`sub_6EB060` 淘汰并 `memset(0)` 后，下次 `sub_5DEE50` / `sub_696170` 会置 `flags |= 0x10` 且因 `v4[4] == 0` 满足 `now - 0 > 900` 而置 `flags |= 4`。`sub_6B7C00 -> sub_5BF5C0` 每帧仍会扫描并尝试重填 `flags & 4` 的 type-1 槽：
  - 若 `controller == -1`（本地/快照路径）或人机 XUID（`0xFFFFFFFFFFFFFFxx`），`sub_5BF5C0` **无需 DW 即可重填**；
  - 若 `controller != -1` 且为真人 XUID，需依赖 type-0（64 格）；若 type-0 仍在池中且有效（`flags & 2`），仍可复制；但若 type-0 尚未拉取或已被清空，**对局中 (`a2 != 0`) `sub_6B7C00` 不调用 `sub_42FFC0`，因此无法在局内发起新的 DW `pcacheGetPublicProfiles` 请求**。
- 然而即便对 `controller == -1` 和人机存在重填路径，在 18 人局仍会因**高频 LRU 抖动 + 每帧只处理 4 格 + 下游 18 格 `emblem_slug_%d` 渲染池竞争**导致永远读到未就绪槽位（见 Verdict）。

---

## A2 Demand count

### 1. 局内创建/访问 type-1 条目的所有入口

经对 `sub_5DEE50`、`sub_696170`、`sub_4B69C0` 和 `sub_425E80(..., 1)` 全部调用点的梳理，一局比赛期间访问 type-1 的路径包括：

1. **快照客户端解析 `sub_706500`**（`0x706a75`, `0x706a89`）：
   每帧处理快照内所有 `*(a2 + 10780)` 名客户端（18 人局即全部 **18 名玩家**，含本地玩家与所有人机），对每一名玩家调用：
   ```c
   if ( v136 != *(_DWORD *)(v25 + 96) )
     sub_4B69C0(-1, v33, v34);
   sub_696170(-1, *(_DWORD *)(v25 + 120), *(_DWORD *)(v25 + 124), 0);
   ```
   **仅 `sub_706500` 一处就在每帧持续占用全部 18 个 `(xuid_i, controller = -1)` 槽位！**
2. **UIExpression `EmblemPlayerBackgroundMaterial` (`sub_8BECE0`, `0x8bece0`)**：
   被 `nameplate.lua`（`CoD.NamePlate.New`，用于击杀播报、击杀回放 Killcam、观战名片、通知弹窗等）调用。`nameplate.asm.txt`（行 134–160）先比较 `UIExpression.GetXUID(controller) == playerInfo.xuid` 计算 `isSelf`：
   - 若 `isSelf` 为真：`sub_5DEE50(-1, xuid)`（`0x8bece0` 内部调用 `0x8bedab: call sub_5DEE50`）；
   - 若 `isSelf` 为假（**全部其他 17 名玩家/人机**）：`sub_5DEE50(sub_701590(a1), xuid)`（即 **`controller = 0`**）。
3. **HUD / 徽章绘制 `sub_98BF60` (`0x98bf60`) 与 `sub_651110` (`0x651110`)**：
   - `sub_98BF60`（由 `setupPlayerEmblemByXUID` 注册表 `0x4c30f0` 绑定）当 `*(int16*)(a2+184)` 非 0 时传 `controller = -1`，否则传 `sub_701590(a1)`（`controller = 0`）调用 `sub_425E80(..., 1)`（`0x98bfac`）。
   - `sub_651110`（由 `0x46df10` <- `0x986880` / `0x98bcd0` 调用，用于玩家卡片内嵌徽章绘制）先以 `sub_701590(a1)`（`controller = 0`）调用 `sub_696170`（`0x651255`），未就绪时再调用 `sub_425E80(..., 1)`（`0x6512ac`）。
4. **3D 世界 / 武器挂件徽章 `sub_481090` (`0x481303`) 与 `sub_4B38F0` (`0x4b39a5`)**：传 `controller = -1` 调用 `sub_696170`。
5. **Playercard 弹窗 / 在线玩家信息 `sub_972A80` (`0x972b91`) 与 `sub_982490` (`0x98296e`)**：直接传 `controller`（`v2`/`v1`，通常为 `0`）调用 `sub_5DEE50`，即使查的是本地玩家本人也传 `0` 而不传 `-1`。

### 2. 本人是否真的占两个 type-1 槽位？

- **答案：`yes`**。
- 依据：`sub_4E8B80` (`0x4e8c08`: `if ( v9[2] == a1 && *v9 == a2 && v9[1] == a3 )`) 和 `sub_6EB060` (`0x6eb0a8..0x6eb0b8`: 分别比较 `arg_4`, `arg_8`, `arg_0`) 都以三元组 `(xuid_lo, xuid_hi, controller)` 为键。
- 本地玩家在 `sub_706500` (`0x706a89`)、`sub_481090` (`0x481303`)、`sub_4B38F0` (`0x4b39a5`) 以及 `isSelf != 0` 的 `sub_8BECE0` / `sub_98BF60` 中使用 **`controller = -1`**；而在 `sub_972A80`、`sub_982490`、`sub_651110`（`0x651255`: `sub_696170(v8, xuid, 0)` where `v8 = sub_701590(a1)`）以及 `isSelf == 0` 的 `sub_8BECE0` / `sub_98BF60` 中使用 **`controller = 0`**。两者在哈希表和 type-1 池中互不匹配，各自占一格。
- **更重要的是**：不仅仅是本人，**其余 17 名玩家（人机）同样在 `sub_706500` 占 `(bot_xuid, -1)`，在 `nameplate.lua` / `sub_651110` / `sub_98BF60`（对他人 `isSelf` 恒为 0）占 `(bot_xuid, 0)`**！

### 3. 18 人局峰值需求估算

- 2 人机（共 3 人）开局：快照占 3 格 (`-1`) + 播报/记分板/观战/名片最多再占 3 格 (`0`) = **最多 6 格 <= 18 格**，零淘汰，稳定正常。
- 18 人满员局：
  - `sub_706500` 每帧强占 **18 格**（18 个 `(xuid, -1)`）。
  - 只要 UI 渲染任意一个非本人的 `CoD.NamePlate`（击杀播报、Killcam、观战卡，必走 `isSelf=0` -> `controller=0`）或打开一次玩家卡/记分板，`controller=0` 键就会新增 **1 到 18 格**，**总活跃键数瞬间达到 19–36 个 > 18 格**！
  - 而且 `sub_6EB060` (`0x6eb09a..0x6eb0a1`: `cmp edx, -1; jz ...; inc var_8`) 对 `controller != -1` 的槽位在计算 LRU 时间戳时额外 `+1`，导致同一秒内被访问时，**`controller == -1` 的槽位（含本人 `nameplate` 所读的 `(local_xuid, -1)`）在平局时优先被淘汰**！

---

## A3 Bot XUID

1. **`SV_AddTestClient` (`sub_5514B0`, `0x5514b0`) 生成的 connect userinfo**：
   在 `0x55156c..0x55159c` 处将 `xuid` 设为 `0xFFFFFFFFFFFFFF00`（`v18[0] = -256; v18[1] = -1;`），经 `sub_47C120` (`_ui64toa(..., 16)`) 格式化为十六进制字符串 `"ffffffffffffff00"` 拼入 `connect "...\xuid\%s..."`。
2. **服务端接入时按 `clientNum` 分配唯一非零 XUID (`sub_4ED6A0`, `0x4ed6a0`)**：
   `sub_670590` (`SV_DirectConnect`) 调用 `sub_4ED6A0(clientNum)` 解析 userinfo 的 `"xuid"`（`sub_6543C0`, `_strtoui64(..., 16)`）：
   ```c
   v9 = v16;
   if ( (v16 & 0xFFFFFF00) == 0xFFFFFF00 && HIDWORD(v16) == -1 )
   {
     v9 = (int)(a1 | 0xFFFFFF00);
     v16 = v9;
   }
   *(_QWORD *)(v2 + 21872) = v9;
   ```
   （`0x4ed838..0x4ed84d`）当高位为 `-1` 且低 32 位高 24 位为 `0xFFFFFF00` 时，将低字节替换为 `clientNum`（`a1`，范围 `0..17`），在 32 位有符号转 64 位后得到 **`0xFFFFFFFFFFFFFF00 | clientNum`**。因此原生 `t6mp.exe` 中所有人机的 XUID 均**非零且按槽位唯一**（`0xFFFFFFFFFFFFFF00`..`0xFFFFFFFFFFFFFF11`）。
3. **人机资料来源（不走 Demonware）**：
   `sub_5BF5C0`（`0x5bf6d1..0x5bf70c`）专门识别 `(xuid_lo & 0xFFFFFF00) == 0xFFFFFF00 && xuid_hi == -1`，跳过 Demonware / type-0 查询，直接用本地规则填充：`*((_WORD *)v9 + 728) = (unsigned __int8)v13 % sub_5C08B0();`（以低字节 `clientNum` 对 `emblemsOrBackings.csv` 背景数取模，军衔从 `dword_113F18C` 客户端信息读取）。
4. **Plutonium 边界说明**：Plutonium 为闭源客户端/服务端补丁（代码不在 `t6mp.exe` 内）。若 Plutonium 在运行时 Hook 了 `SV_AddTestClient` 或改写了人机 XUID（例如改为非 `0xFFFFFFxx` 格式或真实/随机 XUID），则行为可能偏离上述原生逻辑，需以阶段 B 运行时监视确认。

---

## A4 Pool expansion

### 1. 对池 `0x2F382B0..0x2F3E9A0` 与类型表 `0x1020AF4..0x1020B07` 的直接引用

经对整个 `.text`、`.rdata`、`.data` 段进行交叉引用与 32 位立即数扫描（排除指令编码中偶然撞字节的相对偏移/非对齐匹配后），**全部真实引用**如下：

- **池基址 `0x2F382B0` 的直接引用（非仅通过类型表！）**：
  1. `0x1020afc`（`.data`）：类型表 type-1 的 `pool` 字段。
  2. **`0x6b7c23`**（`sub_6B7C00` 局内分支）：`push 4; push eax; push 12h; push offset unk_2F382B0; push 0; push esi; call sub_5BF5C0` —— **硬编码了池地址 `0x2F382B0`、数量 `18` (`0x12`) 和扫描步长 `4`**。
  3. **`0x6b7c6e`**（`sub_6B7C00` 大厅分支）：`push 12h; push eax; push 12h; push offset unk_2F382B0; push 0; push esi; call sub_5BF5C0` —— **同样硬编码了池地址 `0x2F382B0` 与数量 `18` (`0x12`)**。
- **池末边界 `0x2F3E9A0`（= `0x2F382B0 + 18 * 0x5B8`，同时也是 type-4 池起点）**：在 `0x6b7c53`、`0x6b7c9e`（`sub_6B7C00`）及 `0x1020b38`（type-4 表项）被引用，属于 type-4 而非 type-1。
- **类型表 `0x1020AF4..0x1020B07`**：无直接硬编码引用；`sub_6EB060`（`0x6eb06f`, `0x6eb086`, `0x6eb0e8`, `0x6eb0f3`, `0x6eb10f`）、`sub_5E05B0`（`0x5e05db`）和 TTL 读取点均以基址 `0x1020AE0 + 20 * type`（或 `+0xC` `0x1020AEC + 20 * type`）变址访问。

### 2. 扩容可行性结论与隐藏的「伴生 18 槽瓶颈」

- **Pool `0x2F382B0` 是否仅通过类型表访问？—— `no`**。只改类型表 `0x1020AF4`（count）和 `0x1020AFC`（pool）**不够**，因为 `sub_6B7C00` 会继续用旧地址 `0x2F382B0` 和 count=`18` 扫描，导致新池第 19..N 格永远不被 `sub_5BF5C0` 填充！必须同步 Patch `sub_6B7C00` 的 `0x6b7c21..0x6b7c28` 与 `0x6b7c6c..0x6b7c73`（将 `0x2F382B0` 改为新池地址、将 `0x12` 改为新数量，并可适当调大 `push 4` 扫描批大小）。
- **还发现了另一个硬编码 `18` 槽位数组（极其关键的扩容隐患）**：
  因此，`sub_5BF5C0` (`0x5bf8f7`) 必须调用 `sub_523590` 成功才置 `flags |= 2`。而 `sub_523590`（`0x523590`）向 4 格队列 `dword_11A9E58` 提交任务，渲染线程 `sub_51C980`（`0x51c980`）调用 `sub_7E9070`（`0x7e9070`）从全局 **`emblem_slug_%d` 池 (`dword_11AB4C8` / `byte_11AB4CC`) 分配渲染槽位——该池硬编码容量也是 `18`**（`0x7e907e: cmp esi, 12h`；`0x5218c0: cmp eax, 12h`；`0x51cade: cmp eax, 12h`），并且由 **type-1（18 格）和 type-2（12 格）共用**，直到 `sub_91A950` 析构时才通过 `sub_5218B0` 释放！
  因此：**若只把 type-1 池扩到 64 格而不处理 `dword_11AB4C8`（18 格 `emblem_slug_%d`），一旦池中同时有 18 个以上（type-1 + type-2）条目持有有效 `emblem_slug_%d` 句柄，`sub_7E9070` 会返回 0，4 格队列 `dword_11A9E58` 被 `*v4 == 1` 堵死，`sub_523590` 开始返回 0，新建条目仍无法置位 `flags |= 2` 而继续显示 Hexed！**

---

## Verdict

1. **原工作假设部分成立、部分被修正**：
   - **证实**：type-1 缓存只有 **18 格**，键为 `(xuid, controller)`；本地玩家确实可同时占 **`controller=-1` 与 `controller=0` 两格**（且 17 个他人在 `sub_706500` 与 `nameplate.lua` 下同样各占两格），18 人满员局需求远超 18 格（19–36 键），触发剧烈 LRU 淘汰（且 `sub_6EB060` 在 `0x6eb09a` 对 `controller == -1` 给予了 1 秒的 LRU 劣势，使其更容易被先淘汰）。
   - **修正**：原假设认为"被淘汰重建后的空槽永远不会被重新请求"并不完全准确——`sub_6B7C00 -> sub_5BF5C0` 每帧（`a2!=0` 时每次 4 格）**确实会尝试重填** `flags & 4` 的槽位（对 `controller=-1` 读 configstring `342+clientNum`，对人机 `0xFFFFFFxx` 本地取模，仅对缺失 type-0 的非人机 `controller!= -1` 在局内无法发 DW 请求）。
2. **最可能的双重静态根因**：
   - **(a) 18 格 type-1 池在 18 人局持续 LRU 抖动**：`sub_706500` 每帧访问全部 18 个 `(-1)` 键 + UI 访问 `(0)` 键，使槽位刚被淘汰重建（`flags=0 -> 0x14`）就来不及等 `sub_5BF5C0`（每帧 4 格）和异步渲染完成便再次被淘汰，`sub_5DEE50` 持续返回 `-1`（`emblem_bg_default` / Hexed）。
   - **(b) `emblem_slug_%d` 18 格渲染句柄池与 4 格队列饱和死锁（解释为何"不恢复直到重启进程"）**：type-1（18 格）与 type-2（12 格）共用仅 **18 格**的 `emblem_slug_%d` 池（`dword_11AB4C8`），且 `sub_5E05B0` 仅在进程启动时初始化、局间不清空。一旦超过 18 个存活条目耗尽 `emblem_slug_%d` 并把 4 格队列 `dword_11A9E58` 填满（`*v4 == 1`），`sub_523590` 返回 `0`，`sub_5BF5C0` (`0x5bf917`) 就再也无法置 `flags |= 2`，导致本地/他人名片永久卡在 `-1`（Hexed）直至进程重启。

---

## Unconfirmed

以下事项无法仅凭 `t6mp.exe` 静态分析 100% 证实，需在阶段 B（只读运行时监视）中验证：

1. **Plutonium 闭源 DLL 的运行时行为**：Plutonium 在加载 `t6mp.exe` 后可能 Hook 或替换 `SV_AddTestClient`、人机 XUID 生成规则、或 Demonware `bdProfiles`（`pcacheGetPublicProfiles`）实现；静态分析只能证明原生 `t6mp.exe` 的行为，不能直接推断 Plutonium r5369 的运行时覆盖情况。
2. **`emblem_slug_%d` (`dword_11AB4C8`) 与 4 格队列 (`dword_11A9E58`) 在实际 18 人局退局/换图后的真实状态**：静态上已证实 `sub_51C980` 在 `sub_7E9070()==0` 时不会推进 `*v4 == 1`，但实际游玩中"退回少人局仍不恢复"究竟是 `dword_11A9E58` / `dword_11AB4C8` 饱和未释放，还是 `sub_706500`/UI 仍在持续访问、亦或是 `sub_454410(v18 + 342)`（configstring）在特定情况下为空，需在阶段 B 转储 `0x2F382B0`、type-2 池 `0x2F33E08`、`dword_11A9E58` 与 `byte_11AB4CC` 实测验证。
3. **`sub_684670(0)` 与 `sub_6E6500(v8)` 在离线/局域网主机与非主机下的实际返回值**：静态上证实 `0x4202b0`/`0x4203d6` 控制 `sub_6B7C00` 的 `a2` 参数（决定是否跳过 `sub_42FFC0`），离线主机场景下 `sub_6E6500` 的具体值需运行时确认。
4. **Lua 层 `UIStreamedImage` 超时回退占比**：`notificationpopups.asm.txt` 等 Lua 侧是否因流式贴图加载队列满而额外触发回退 `emblem_bg_default`，未做运行时打点前无法定量区分。
