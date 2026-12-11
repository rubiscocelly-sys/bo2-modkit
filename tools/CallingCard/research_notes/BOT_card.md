# T6 (`t6mp.exe`) 人机名片选号与 117 张武器名片随机化静态逆向报告

分析对象：`t6mp.exe`（32 位 PE，基址 `0x400000`，`.text` 文件偏移 = `VA - 0x400C00`）。所有 VA 地址、反编译与反汇编结果均来自对本地 `t6mp.exe.i64` 副本的 IDA Pro 9.3 / idalib 静态分析，配套脚本位于本目录 `scripts/` 下（原始输出为本地运行生成）。

---

## B1 Bot row formula

在 `sub_5BF5C0`（`0x5bf5c0`）中，当 `type-1` / `type-2` 缓存槽位进入重建分支（`0x5bf6c6..0x5bf71f`）时，首先检测 XUID 是否为人机模式：

- `0x5bf6d1..0x5bf6e0`：`([esi] & 0xFFFFFF00) == 0xFFFFFF00 && [esi+4] == -1`。
- `0x5bf6e6..0x5bf6e8`：从 `ecx`（`xuid_lo`）提取低字节到 `edi`（`and edi, 0FFh`），即 `clientNum`。
- `0x5bf6ee..0x5bf707`：若 `dword_113F18C`（`v29`）非空，则从 `[ecx + eax + 69AC0h]` 读取军衔等客户端信息写入栈变量 `[esp+24h+var_14]`（`v28`）并置 `bl = 1`（`v8 = 1`），同时置 `[esp+24h+arg_14] = 1`（`v33 = 1`）。

紧接着计算并写入名片背景行号 `+0x5B0` 的连续指令区间位于 **`0x5bf70c..0x5bf71f`**（共 **19 字节**，不含 `0x5bf71f`）：

```text
0x5bf70c  e8 9f 11 00 00            call    sub_5C08B0
0x5bf711  8b c8                     mov     ecx, eax
0x5bf713  8b c7                     mov     eax, edi
0x5bf715  99                        cdq
0x5bf716  f7 f9                     idiv    ecx
0x5bf718  66 89 96 b0 05 00 00      mov     [esi+5B0h], dx
```

- **起始 VA**：`0x5BF70C`
- **原始字节（19 字节）**：`e8 9f 11 00 00 8b c8 8b c7 99 f7 f9 66 89 96 b0 05 00 00`
- **关键输入位置**：
  - `clientNum` 在 **`edi`**（`0..255`，来自 `and edi, 0FFh` @ `0x5bf6e8`）。
  - 缓存条目指针 `v9` 在 **`esi`**（`+0x5B0` 为 `word ptr [esi+5B0h]`）。
- **执行到 `0x5bf71f` 后的存活状态（`regs_live_after`）**：
  - `esi`：缓存条目指针（后续 `0x5bf727`、`0x5bf8e1`、`0x5bf909` 等继续使用）。
  - `bl`：`v8` 标志（`0x5bf71f: test bl, bl` 立即检查；若为 `0` 则跳 `loc_5BF929` 跳过徽章生成，若非 `0` 则顺序执行 `0x5bf727`）。
  - `ebp`：外层 `a1`（`controller`）与循环栈帧指针（在 `0x5bf925` / `loc_5BF615` 复用）。
  - `esp`：栈指针；`eax`、`ecx`、`edx`、`edi` 在 `0x5bf718` 之后均已死亡（若 `bl != 0`，`0x5bf72a` 立即 `xor edi, edi`；若 `bl == 0`，跳至 `0x5bf929` 不再读 `edi`）。
- **最稳妥的替换方式**：
  在 `0x5bf70c..0x5bf71e` 的 19 字节窗口内写入标准 `__cdecl` 调用并补 `NOP`：
  ```asm
  57                push edi          ; clientNum
  56                push esi          ; entry_ptr
  E8 <rel32>        call plugin_set_bot_row
  83 C4 08          add  esp, 8
  90 * 9            nop               ; 10 + 9 = 19 bytes
  ```
  由 `__cdecl` 被调用方（`plugin_set_bot_row(void* entry, uint32_t clientNum)`）自动保护 `ebx/esi/edi/ebp`，直接把新行号写入 `*(uint16_t*)((char*)entry + 0x5B0)` 即可。

---

## B2 Divisor

`sub_5C08B0`（`0x5c08b0`）仅包含两条内存读取指令：

```c
int sub_5C08B0()
{
  return *(_DWORD *)(dword_322C298 + 58540); // +0xE4AC
}
```

- **数据来源与含义**：`dword_322C298`（`0x322c298`）指向徽章/名片背景资产结构。在初始化函数 `sub_4A5E50`（`0x4a5e50`）中，游戏解析 `mp/emblemsOrBackings.csv`：
  1. 对每一行调用 `sub_567210`（`0x567210`），将有效背景行写入 `+0xE4B0`（`a1 + 14636`，`uint16[]` 数组），并将最大行号 `+1` 写入 `+0x9318`（`a1[9414]` = `37656`，供 `sub_6AE180` 边界检查）。
  2. 随后 `sub_4A5E50` 将 `+0xE4B0` 中非 `0xFFFF` 的有效背景项压缩计数，并将有效背景总数写入 **`dword_322C298 + 0xE4AC`**（`a1[14635]`）。
- 因此 `sub_5C08B0` 返回的是 **`mp/emblemsOrBackings.csv` 中已加载的有效 background 总数**（并非仅 weapons 分类）。`sub_5C08B0` 全程序仅有 2 个调用者：`0x5bf5c0`（人机名片取模）与 `0x8b5e70`（UI 计数表达式）。

---

## B3 Other readers

对 `sub_6AE180`（`0x6ae180`）全部 9 个调用者、`sub_696170`（`0x696170`）及其调用者以及字符串交叉引用的静态核查结果如下：

1. **同样直接读取或间接消费人机 `+0x5B0` 的路径**：
   - `sub_8BECE0`（`0x8bece0`，`UIExpression.EmblemPlayerBackgroundMaterial`）：调用 `sub_5DEE50`（`0x5dee50`）读取 `+0x5B0`，再调用 `sub_6AE180` 转成材质名（`nameplate.lua` 击杀播报/Killcam/观战卡）。**来自同一个 `+0x5B0`**。
   - `sub_972A80`（`0x972a80`，Playercard 信息构造）与 `sub_982490`（`0x982490`，`GetOnlinePlayerInfoByIndex`）：均调用 `sub_5DEE50` 读取 `+0x5B0` 并经 `sub_6AE180` 生成 `"emblemBackground"` 字段。**来自同一个 `+0x5B0`**。
   - `sub_98BF60`（`0x98bf60`，`setupPlayerEmblemByXUID` 绘制）-> `sub_98BCD0`（`0x98bcd0`）：`sub_98BF60` 通过 `sub_425E80(..., 1)` 获取 type-1 槽位，直接读取 `*(uint16*)(slot + 1456)`（即 `+0x5B0`）并传给 `sub_98BCD0` 调 `sub_6AE180`。**来自同一个 `+0x5B0`**。
   - `sub_696170`（`0x696170`，调用者为 `0x481090`、`0x4b38f0`、`0x651110`、`0x706500`）：主要返回 `+0x5A4` 徽章句柄；若参数 `a3 != 0`，也会读取 `*(uint16*)(slot + 1456)`（`+0x5B0`）传给 `sub_603660`。其中 `0x706500`（`0x706a89`）传 `a3 = 0` 仅用于每帧预热（触发 `sub_5BF5C0` 重建 `+0x5B0`）。**来自同一个 `+0x5B0`**。

2. **不读取人机 `+0x5B0` 的 `sub_6AE180` 调用者**：
   - `sub_8BEC20`（`0x8bec20`）：通用 UIExpression，直接把 Lua 传入的行号整数转给 `sub_6AE180`。
   - `sub_987D60`（`0x987d60`）与 `sub_98A940`（`0x98a940`）：大厅/武器名片选择网格界面（使用 `menu_mp_lobby_locked` 与 `sub_630780` 解锁目录索引）。
   - `sub_98C380`（`0x98c380`）：由 `setupPlayerEmblemServer`（`0x62a1e0` -> `0x986780`）驱动，读取 Lua 传入的 `*(_WORD *)(a2 + 184)`，不读 type-1 缓存。

3. **服务端 GSC / exe 字符串**：
   - 本地解包的 `dumps/` 下的 `.gsc` 为已编译二进制字节码，未发现文本态 GSC 给人机设置名片背景；在 `t6mp.exe` 内搜 `emblemBackground` / `emblem_bg_default` / `playercard` 亦无服务端为人机下发背景行号的路径。**人机名片完全由客户端 `sub_5BF5C0` 本地计算写入 `+0x5B0`**。

---

## B4 Per-match seed

以下 3 个 `.data` 全局 `DWORD` 在每次开局 `SV_SpawnServer`（`sub_469BC0`，`0x469bc0`）时更新，且在整局内保持不变，C++ 插件可直接按 VA 读取：

1. **`0x28E5FA4`（`dword_28E5FA4`，`sv.checksumFeed`）**：
   - **含义**：服务器校验种子。
   - **证据**：在 `sub_469BC0` 的 `0x469e2f` 处由 `(sub_6EB2F0() << 16) ^ sub_6EB2F0() ^ sub_57EC40()`（随机数 + `Sys_Milliseconds()`）生成并写入，局内只读（`0x577b5a`、`0x694d47`、`0x892ba2`）。
2. **`0x28E5F48`（`dword_28E5F48`，`sv.serverId`）**：
   - **含义**：服务器关卡 ID（每次新开局或 `map_restart` 递增 `0x10`，取低字节 `0x10..0xF0`，跳过 `0`）。
   - **证据**：在 `sub_469BC0` 的 `0x46a001` / `0x46a00d` 写入，且在 `sub_40B7C0`（`map_restart`，`0x40b919`）也会递增更新。
3. **`0x28E5FA0`（`dword_28E5FA0`，服务器启动帧时间基准）**：
   - **含义**：开局 / 重开局时锁存的 `dword_25E45B8`（`com_frameTime`）。
   - **证据**：在 `sub_469BC0` 的 `0x46a018` 与 `sub_40B7C0` 的 `0x40b91f` 写入。

**推荐种子组合**：`uint32_t seed = *(uint32_t*)0x28E5FA4 ^ *(uint32_t*)0x28E5F48 ^ *(uint32_t*)0x28E5FA0;` —— 同时覆盖冷开局与 `map_restart`（fast_restart），且在本地离线主机下始终非零变化。

**关于 `sub_5E05B0`（`0x5e05b0`）**：经交叉引用核实，`sub_5E05B0` 全程序仅有 1 个调用者 `sub_4F35F0`（`0x4f35f0`，Live/DW 初始化），**仅在进程启动时执行一次，退出对局时并不会调用 `sub_5E05B0`**。因此不能依赖 `sub_5E05B0` 作为换局信号；直接基于上述服务端每局全局变量做确定性洗牌即可。

---

## B5 Patch plan

### 1. 补丁方案

- **Hook 点**：覆盖 `0x5BF70C..0x5BF71E`（19 字节）：
  ```asm
  push edi
  push esi
  call SetBotCallingCardRow   ; __cdecl void SetBotCallingCardRow(uint8_t* entry, uint32_t clientNum)
  add esp, 8
  nop (x9)
  ```
- **伪代码**：
  ```cpp
  // 从 ini 读取或内置 weapons 页 117 个行号:
  // 2..110 (109 个), 328 (1 个), 331..337 (7 个) => 共 117 个
  static const uint16_t kWeaponCardRows[117] = { 2, 3, ..., 110, 328, 331, ..., 337 };

  extern "C" void __cdecl SetBotCallingCardRow(uint8_t* entry, uint32_t clientNum) {
      uint32_t seed = *(volatile uint32_t*)0x28E5FA4
                    ^ *(volatile uint32_t*)0x28E5F48
                    ^ *(volatile uint32_t*)0x28E5FA0;
      if (seed == 0) seed = 0x9E3779B9u;

      // Fisher-Yates 洗牌一份 117 元素的局部/缓存表（当 seed 变化时重建一次）
      uint16_t shuffled[117];
      BuildShuffledTable(seed, shuffled); // xorshift32 / splitmix32

      uint32_t idx = clientNum % 117u;
      *(uint16_t*)(entry + 0x5B0) = shuffled[idx];
  }
  ```
- **效果**：同一局内 `seed` 恒定，缓存条目无论重建多少次，同一个 `clientNum` 永远映射到同一张；`clientNum` 在 `0..17` 内（18 人局）严格互不重复；换图或 `map_restart` 后 `seed` 改变，全体人机重新洗牌。

### 2. 风险评估

1. **`clientNum` 范围**：MP `com_maxclients` 在 `0x88bcf0` 与 `0x5199c0` 限制为 `1..18`（即 `0..17`），但 `0x5bf6e8` 取 `xuid_lo & 0xFF`（`0..255`），代码必须用 `clientNum % 117` 取模防越界。
2. **`sub_5C08B0` 为 0 的情况**：原版 `idiv ecx` 在 `sub_5C08B0() == 0` 时会触发除零崩溃；补丁替换为固定 `117` 表后消除了该除零风险（仍建议确保表非空）。
3. **人机 XUID 被 Plutonium 改写的可能**：若 Plutonium 运行时将部分或全部人机 XUID 改为非 `0xFFFFFFFFFFFFFFxx` 格式，则 `0x5bf6d1..0x5bf6e0` 分支不会命中，本补丁不会对这些人机生效。
4. **行号越界是否会崩溃**：不会。`sub_6AE180`（`0x6ae180`）在 `0x6ae185..0x6ae1a9` 严格检查 `a1 < 0 || a1 >= *(_DWORD *)(dword_322C298 + 37656)`，越界时安全回退返回 `dword_3218B9C`（默认材质指针），不会越界访存崩溃。

---

## Unconfirmed

1. **Plutonium r5369 运行时是否改写 `sv.checksumFeed` / `sv.serverId`**：若 Plutonium 闭源 DLL Hook 了 `SV_SpawnServer`（`0x469bc0`）或覆盖了 `0x28E5FA4` / `0x28E5F48` / `0x28E5FA0` 的写入逻辑，需在游戏内实测确认这三个全局值确实随每局刷新。
2. **`map_restart`（fast_restart）时人机缓存条目是否会触发重建**：`0x40b7c0` 会更新 `0x28E5F48` 与 `0x28E5FA0`，但因为 `sub_5E05B0` 不在局间清空缓存，fast_restart 后旧 type-1 槽位需等待 `sub_4B69C0`（`flags |= 4`）或 LRU 淘汰才会重算 `+0x5B0`。
3. **联机非主机客户端场景**：若玩家作为纯客户端加入远端服务器（本地不运行 `SV_SpawnServer`），`0x28E5FA4` 等服务端全局变量不会更新；本方案针对的是用户当前的本地离线主机/人机模式。
