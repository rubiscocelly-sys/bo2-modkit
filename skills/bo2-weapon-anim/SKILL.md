---
name: bo2-weapon-anim
description: 将其他《使命召唤》作品（如 MWII / MWIII 的 .cast / .seanim / .blend 动作包）的第一人称武器动作重定向到《黑色行动2》（T6，Plutonium）多人模式的指定枪械，编码为 T6 compiled xanim（v19）并打包为动作包，配合 tools/AnimForge 工具链与 WeaponForge 合并进游戏。适用于替换换弹、拔收枪、首次拔枪、开火、冲刺、切射击模式等动画，以及排查拉机柄悬空、握弹匣偏差、换弹瞬移、冲刺截断、时间字段缩放等问题；若要整把移植 MW3 武器，使用 bo2-mw3-weapon-port。
---

# BO2 第一人称武器动作移植（AnimForge）

首个完整实测通过的案例为 MWII M16 动作 → BO2 M27（`hk416_mp`，18 个动作），随后扩展到 MWIII DG-56 → BO2 Type 25（`type95_mp`，含装榴弹动作）。工具链位于 `tools/AnimForge/`（命令、规格字段与文件说明见 `tools/AnimForge/README.txt`）。

## 链路总览

```text
源动作包（Animations/*.cast/.seanim、Models、第一人称 .blend）
   │ 第一人称 .blend 里已组装好的整套骨架（手臂 + 枪 + 弹匣）和动作
   │ tools/AnimForge/blender_dump.py（Blender 无界面）：逐帧导出每根骨骼的骨架空间变换（Blender 做 FK）
   ▼
work/mw_<枪>_all.json（本地中间产物）
   │ python -I tools/AnimForge/animforge.py pack --spec tools/AnimForge/packs/<包>.json
   │   retarget.py：以「源待机 ↔ BO2 原版待机」为参考，把源动作的变化量叠加到 BO2 待机上
   │   xanim.py：编码成 OAT 的 T6 compiled xanim（v19）
   ▼
work/packs/<包>/  anim.json（动画 + 武器/配件字段修改 + 报告）、raw/xanim/、preview.png、sheet.png
   │ WeaponForge「模组管理 → 武器动作」勾选 →「安装到游戏」
   ▼
<Plutonium>/storage/t6/mods/mp_weaponforge/mod.ff（animpack.py 合并；installed.json 记录挂载状态）
```

## BO2 侧动画机制（已实测）

- 武器动作 = weapon 资产字段里写的 xanim 名（`reloadAnim`、`raiseAnim`、`sprintLoopAnim`…）。`attachmentunique`（配件组合）会覆盖部分字段：握把、榴弹整套换，快速弹匣换换弹，瞄具换开镜。**别名武器**也有一整套字段：`sf_<枪>_mp`（射击模式切换配件）、`dualoptic_<枪>_mp`。
- 原版动画和枪模在 `<BO2_GAME>/zone/all/common_mp.ff`；用 `Unlinker --include-assets xanim,xmodel` 本地导出到 `tools/AnimForge/stock/`。
- 一个 xanim 同时动手臂和枪：`tag_weapon`（枪，`tag_torso` 的子骨骼）、`j_gun`、`j_bolt`、`j_handle`、`tag_clip`（弹匣，配件模型）、`tag_camera`（镜头抖动）、手指等，`hk416` 共 71 根。开镜动画只动 `tag_torso`；待机只有 2 帧，晃动是程序生成的。
- **拔枪 / 收枪 / 首次拔枪 / 换弹动画按时间字段缩放播放**（已用原版数据验证：原版动画普遍比时间字段长 1.2–4 倍；Type 25 原版换弹插弹匣音效在第 63/90 帧 × 2.375 s = `reloadAddTime` 1.66）。因此调快慢靠改 `firstRaiseTime` / `raiseTime` 等字段，而不是重采样帧数；DG-56 首次拔枪 1.67 s 被压进原版 1.0 s 就会显得偏快。配件组合里时间字段为 `0` 表示继承武器值。
- **时间不读动画长度**：换弹的 `reloadTime` / `reloadAddTime`（加子弹的时刻）要按新动作设置；过渡动作会被武器时间**截断**（`sprintOutTime` 到点就切回待机）。
- 声音和震动靠 notetrack：`sndnt#fly_<枪>_mag_out`、`rmbnt#reload_large` 等，沿用原版的声音名。

## 操作步骤（换一把枪或换一个动作源）

1. **解压素材到独立空目录**（不可信数据，Python 加 `-I`）。确认有带骨架的第一人称 `.blend` 或可组装的 `.cast` 模型（解包资源仅限个人离线使用），将 `.blend` 放到本地 `tools/AnimForge/sources/`。
2. **列动作并导出**：`blender_dump.py -- out.json x "?"` 列出骨架和动作（中文动作名用 `#序号` 指定），再把待机和所有要用的动作导出到 `work/mw_<枪>_all.json`。
3. **核对源骨架**（用脚本实测打印，不凭印象）：
   - 单位（MW 是厘米）；枪根骨骼挂在哪（MW：`j_gun` 在 `j_wrist_ri` 下）。
   - 弹匣骨骼（MW：`j_mag1` 旧弹匣、`j_mag2` 新弹匣）、枪机 `j_bolt`、拉机柄 `j_charginghandle` 的名字。换别的枪可能不同，需在规格 `source` 段配置。
   - 各动作首尾是否等于待机（决定 `blend_start` / `blend_end`）；帧率（MW 开火为 60 fps）；开镜是否靠 `tag_ads` 实现（是则所有动作都在 `tag_torso` 空间、腰射姿势下做）。
4. **BO2 侧准备**：在 `tools/AnimForge/animforge.py` 的 `GUNS` 中登记该枪（枪模 glb、弹匣 glb、`attachViewModelOffset`、待机动画名），从 `common_mp.ff` 本地导出原版 xanim 和模型到 `stock/`。
5. **写包规格** `tools/AnimForge/packs/<包>.json`（照 `m16_hk416.json` 改，字段说明见 `README.txt`）：每个动作对应源动作、替换哪些原版动画名、首尾平滑、重采样、notetrack 规则、时间字段。
6. **构建与静态检查**：
   ```powershell
   python -I tools/AnimForge/animforge.py pack --spec tools/AnimForge/packs/<包>.json
   python -I tools/AnimForge/animforge.py selftest
   ```
   - 报告里每个动作的 `reach`（手臂够不着的距离）必须为 `0`；`mags` 是弹匣切换帧；`events` 是检测到的拔/插弹匣、枪机、拉机柄帧。
   - 查看 `sheet.png`；关键帧用 `tools/AnimForge/vmpreview.py` 放大，以及「左视 / 正视」特写（握弹匣、拉拉机柄）。
   - 用 WeaponForge 的 `forge_core.build` 试构建（不安装），`Unlinker` 回读核对新动画与字段。
7. 单独测试某个动作包：
   ```powershell
   python -I tools/AnimForge/animforge.py standalone --pack <包> --mod mp_<名> --install
   ```
   （只含该包的动画与字段改动，回读校验，登记到 `installed.json`。）
8. **安装前完全关闭游戏**（含 Plutonium 进程），再在 WeaponForge 中勾选动作包并安装。
9. **实机验收清单**（每次少改几处便于定位）：能加载；换弹（普通 / 空仓 / 快速弹匣）时左手握住弹匣、拉机柄不悬空、换完不瞬移；拔收枪、首次拔枪；开火、打空最后一发；冲刺进入 / 循环 / 退出的速度和衔接；射击模式切换；声音同步。

## 已实测的坑（症状 → 原因 → 处理）

| 症状 | 原因 | 处理 |
|---|---|---|
| 换弹时拉机柄悬空在枪上方约 3 英寸 | **枪模 / 配件模型骨骼**（`j_bolt`、`j_handle`、`tag_bullet`、`tag_fast_mag`）的位移轨是相对静止位置的**偏移**（原版第 0 帧都是 0）；手臂骨骼和 `tag_weapon` 才是绝对值 | `bo2rig.relative` 集合：这些骨骼只写偏移 |
| 左手拿弹匣时偏到一边、没握住 | 用「BO2 握护木 vs 源握护木」的固定修正去转手，离开护木后修正失效；两边手掌大小形状也不同 | 手按中指指根定位；靠近待机握点用原修正，远离时按掌骨方向（指根坐标系）对齐源动作；手指远离握点时直接对齐源动作每一节指向 |
| 换弹结束胳膊瞬移 | 肘部方向直接用源的，与 BO2 待机肘部不一致 | 肘部方向 = BO2 待机方向 + 源动作变化量；首尾 6 帧平滑到 BO2 待机姿势 |
| 换弹时看不到新弹匣插入 | 源动作两个弹匣同时在手里，BO2 只有一个弹匣模型 | 旧弹匣拔出 3 英寸后切换为跟随新弹匣；隐藏弹匣移到画面外（原版同法） |
| 冲刺时枪甩出画面 | 源的枪离镜头更远（MW 19 英寸，BO2 12.8 英寸），同样位移在 BO2 显得过大 | 冲刺三段设 `gun_move_scale: 0.66` |
| 冲刺进入 / 退出快一倍 | 过度压缩 24 帧过渡到 11 帧 | 过渡按原速播放；循环按手感放慢到 2/3（99 帧） |
| 停止冲刺回待机只有约 0.25 秒 | 引擎在 `sprintOutTime`（原版 0.2 秒）到点就切回待机，不等动画播完 | 若要完整播完则需调大 `sprintOutTime`（会增加跑射延迟），或接受截断保留原版 0.2 s |
| 快速弹匣的换弹别扭 | BO2 快速弹匣是双弹匣并联模型 + 翻转动作，与源的单弹匣快速换弹不搭 | 三个 `dualclip` 组合改用普通弹匣模型（`extra_edits`），单装时用源的快速换弹 |
| 加载 mod 时崩溃（`0xC0000005`） | 游戏开着时替换了正在使用的 `mod.ff`，再次载入同名 mod | 每次安装前完全关闭游戏与 Plutonium 进程 |
| 打包后回读的 xanim 与写入字节不同 | OAT 按轨道类型给骨骼重新排序 | 回读按骨骼名比较解码后的数值，不直接比字节 |
| 误差函数报 `0.3°～0.9°` 的误差 | 解码出的四元数非单位长度（w 由读取端重建） | 比较前先归一化；int16 格式在 `w≈0` 精度极限约 `0.6°` |

## 关键事实（改工具前先读）

- **xanim 格式**（OAT「compiled xanim」v19）：10 字节头（版本、帧数 H：循环动画 N、非循环 N+1，骨骼数、flags、类型、fps）+ flip/half 位图 + 骨骼名 + 每骨骼四元数轨（`int16×3`，w 由读取端重建且 `>= 0`；或 2D 只存 z）+ 位移轨（常量 `float×3`，或 min/size + u8/u16 量化，值 = `min + q·size/255` 或 `65535`）+ notetrack（u8 个数，名字 + u16 帧，不写结尾的 `end`）。`xanim.py` 对 `common_mp` 全部 4233 个动画均可完整读到文件尾；delta 类型（人物 / 狗）不支持，武器动画用不到。
- **参考姿势**：所有动作都表示成「源待机 → 当前帧」的变化，叠加到 BO2 原版待机上，因此腰射位置、开镜对准、握姿均保持原版。待机、开镜进出、匍匐、鱼跃保持原版。
- **枪**：源枪在源 `tag_torso` 空间的变化（先用弹匣口偏移把枪原点对齐到 BO2 枪原点再算）→ BO2 `tag_weapon`；`j_gun` 不动。
- **锚点场**：M16 和 HK416 各部件相差约 `(8, 0, 2)` 英寸但非刚性一致（弹匣口 7.8、拉机柄 8.8、握把 8.3）。按握把、护木、弹匣口、拉机柄四个锚点做反距离加权偏移；握弹匣时手和弹匣共用同一偏移。
- **手臂**：两骨 IK（BO2 上臂 12.09、前臂 11.57 英寸）；够不着时肩膀最多前探 1.5 英寸；前臂扭转一半分给 `j_wristtwist`。
- **手指对应**：BO2 `_0.._3` ↔ MW `_1.._4`，`ringpalm` / `pinkypalm` ↔ `metaring_1` / `metapinky_1`。MW 的中指、无名指、小指没有 `_4`，BO2 指尖骨保持原值。
- **时间**：`reload*Time` = 动作长度 − 1 帧，`reload*AddTime` = 插入弹匣那一帧；拔收枪、冲刺进入时间默认不改（保持原版手感）。
- **WeaponForge 合并**：先套动作包字段，再叠加「武器数值」页的修改（同字段数值页优先）；精简打包不会把动作包的动画改成引用；配件组合修改和「部位倍率同步」合并写入。

## 参考动作包（详细案例在 `cases/`）

| 包 | 内容 | 状态 | 案例 |
|---|---|---|---|
| `m16_hk416` | MWII M16 → M27（`hk416`），18 个动作 | **已定稿**（三轮实测通过；恢复原版跑射延迟改动未复测） | `cases/m16_hk416.md` |
| `dg56_type95` | MWIII DG-56 → Type 25（`type95_mp`），16 基础 + 7 装榴弹动作 | 基础动作实测大部分正常；首次拔枪放慢后与 GL 动作**未实测** | `cases/dg56_type25.md` |

要点速记：
- **拔枪 / 收枪 / 首次拔枪 / 换弹按时间字段缩放播放**：改 `firstRaiseTime` 等字段而不重采样帧数（DG-56 首次拔枪 `firstRaiseTime` `1.0 → 1.667 s` = 动画原长）。**配件组合里时间字段 `0` = 继承武器值**，握把组合要把 `firstRaiseTime` 显式写回 `1`，否则原版握把的首次拔枪也会被放慢。
- Type 25：枪机 + 拉机柄同一根 `j_reload`；空仓挂机用 `handle_hold_open`；开火动作 `handle_blend: false`；右手换弹匣 `mag_hands: [le, ri]`；推弹匣用 `palm_on_base`，快速换弹左手出画用 `carry_push`。
- 装榴弹（`au_type95_gl`）动作：规格里单个动作可写 `"gun"` 覆盖（`GUNS['type95_gl']`），manifest 记 `guns`。
- **新增骨骼的动作（如双弹匣 `tag_clip_full`）**：`retarget.run` 会清掉模板动画里没有的骨骼轨道（`driven` 集合），新骨骼要加进 `driven`；`retarget.py` 支持选项 `dual_mag`（未开启时逐字节不变）。实例见 `skills/bo2-weapon-model-swap/cases/baisha_m27.md`。
- **坑：备份动作包不要放在 `work/packs/`**（`animpack.list_packages()` 会扫描该目录下所有含 `anim.json` 的子目录，旧包可能覆盖新包；备份应放 `work/packs_backup/`）。

与枪模外观替换（同名 xmodel 覆盖、开镜镜头算法、做成新武器）的配合见 `skills/bo2-weapon-model-swap/SKILL.md`。

## 尚未覆盖 / 可扩展方向

- 握把、开镜动作仍沿用原版；装握把时换弹时间受武器级字段影响（配件组合不能覆盖武器换弹时长）。
- 开火时照门抖动每发重置（可考虑把源后坐叠加动画 `recoil_additive` 合进开火前几帧）。
- 未做空仓待机（`emptyIdleAnim`）、检视动作（BO2 无检视键）、近战（BO2 近战走刀）。
- 源枪音频导入请参考 `skills/bo2-mw3-weapon-port/SKILL.md` 的声音库流程。
- 跨枪参数化：源骨骼名、BO2 枪模骨骼名、锚点、弹匣中心、拉机柄行程均已在 `retarget.DEFAULT_CFG` 中参数化，BO2 侧写进 `animforge.GUNS[gun]['retarget']`，源侧写进规格 `source`。默认值为 M16 → `hk416`，修改 `retarget.py` 后可用 `m16_hk416` 做逐字节回归校验。
