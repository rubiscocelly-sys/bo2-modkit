# 研究：玩家面部表情（眨眼 / 眼球 / 口型 / 死亡脸）

**状态：已完成全部机制逆向、参数定稿并在多人模式 5 轮实测通过（含 r5369 实测有效）**。相关脚本、6 个原始 `pf_*` 轨道统计与工具均在 `tools/CharForge/research/face/`（`pf_tracks.txt`、`pmxmorph.py`、`csc_override/`）及 `tools/CharForge/facetune.py`。

## 1. BO2 原版面部机制

### 1.1 骨骼（21 根面部骨骼）
原版多人身体模型在 `head` 下自带 21 根面部骨骼：`j_brow_le/ri`、`j_cheek_le/ri`、`j_cheekpuff_le/ri`、`j_eye_lid_top/bot_le/ri`、`j_eyeball_le/ri`、`j_jaw`、`j_levator_le/ri`、`j_lip_top/bot_le/ri`、`j_mouth_le/ri`（另含 `tag_eye`、`j_head_end`）。全部面部骨骼的绑定局部旋转相同（`-0.551, -0.443, -0.551, 0.443`）。
- 露脸的原版阵营模型（如部分 PMC/ISA/PLA/SEAL 兵种）会蒙皮到这 21 根骨；戴头盔/面罩的模型把整颗头直接绑在 `head` 上。

### 1.2 动画（6 个 `pf_*` 独立面部动画）
位于 `common_mp`，挂在 `animtrees/multiplayer.atr` 独立的 `head : client separate` 树上：
- `pf_casual_idle`（256 帧循环）：眨眼（上眼睑 `26°`）、眼球扫视（`±20°`）、轻微嘴动；
- `pf_alert_idle`（1009 帧循环）：眨眼 + 下巴 `12°` + 唇颊微动；
- `pf_firing`（249 帧循环）：上唇咧开（`14~17°`）、眯眼；
- `pf_melee`（30 帧）：瞪眼咬牙；`pf_pain`（33 帧，不循环）；`pf_death`（62 帧，不循环）：张嘴、闭眼。
- **轨道语义**：平移 = 相对绑定姿态的偏移（仅 `0.03~0.9"`），旋转 = 绝对局部旋转。因此**只要骨骼名匹配且绑定旋转照抄原版，骨骼位置可直接移到自定义人物自己的眼球/眼睑/下巴枢轴上**。

### 1.3 为什么原版多人模式玩家的脸不运动
- 服务端 `maps/mp/_serverfaceanim_mp.gsc` 与客户端 `clientscripts/mp/_clientfaceanim_mp.csc` 虽已随 `common_mp` 打包，但两边的初始化仅在僵尸模式分支（`sessionmodeiszombiesgame()`）或回放时调用，多人常规对局从未启用。
- 原版 167 个身体动画里带面部轨道，其中 15 个包含坏数据（例如 `pb_crouch_death_melee_front` 中 `j_eyeball_ri` 乱转 `100~157°`，`pt_reload_stand_rpg` 转 `95°`），原版靠戴面罩遮盖。
- 引擎可执行文件内**不存在语音驱动口型（lipsync / viseme）或自动眨眼系统**，`lookat` 仅限 Bot 转头/瞄准，因此所有面部动作均依赖预制 `pf_*` 动画与状态事件。

## 2. Snowbreak提取 PMX 的面部结构与映射方案
Snowbreak游戏提取 PMX 不带 morph（0 个），但保留完整的 ~44 根面部骨骼。`charforge.py` 的 `face_rig` 将其归并映射到原版 15 根有效面部骨骼（其余 6 根 `j_cheek*`/`j_levator*` 配合 `prune_face` 裁剪，总骨骼仍可控制在 ≤ 130）：

| BO2 目标骨骼 | 合并的Snowbreak源骨骼权重 | 枢轴位置 |
|---|---|---|
| `j_eyeball_le/ri` | `EyeJoint` + `highlight` + `PupilJoint` | 源 `EyeJoint`（眼球中心） |
| `j_eye_lid_top_le/ri` | `upperLidMain*` 等上眼睑骨 | 眼球中心后移 `lid_depth` |
| `j_eye_lid_bot_le/ri` | `lowerLidMain*` 等下眼睑骨 | 眼球中心后移 `lid_depth` |
| `j_jaw` | `JawJoint_M` + 下牙 + 舌头 | 源 `JawJoint_M` |
| `j_mouth_le/ri` | `LipJoint_L/R`（嘴角） | 源位置 |
| `j_lip_top/bot_le/ri` | `upperLipJoint*` / `lowerLipJoint*` | 源位置 |
| `j_brow_le/ri` | `EyeBrow*Joint` | 眉毛中段 |
| `head` | 上牙、脸根 | — |

**兼容三套Snowbreak面部骨骼命名（已内置于 `FACE_RIG_MAP`）**：
1. 标准类：`EyeJoint_L`、`upperLidMain8_L`、`LipJoint_L`、`JawJoint_M`；
2. 带 `Bone_` 前缀类：唇骨编号 `4/8`、无独立嘴角骨；
3. 新命名类：`Eye_uppereyelid01_L`、`Mouth_upperLip_01_L`、`Mouth_Lowerlip01_L`、`JawJoint_01`、`Tongue_01`、`Toothlower_01`、`EyeBrow_01_L`。

**排查提示**：构建日志务必核对 `face bone` 行，若只出现 eyeball / lid 而没有 jaw / lip，说明遇到新命名规范，需先扩充 `FACE_RIG_MAP`。对于仅有 morph、无面部骨骼的社区 PMX，可用 `face_donor` 从同角色游戏提取版就近借用面部权重。

## 3. 二次元面部幅度与眨眼调优（`facetune.py`，实测定稿）

原版 `pf_*` 针对写实男性大脸设计，直接套在二次元角色上会嘴型歪斜、龇牙咧嘴且眼睛闭不严。通过 `tools/CharForge/facetune.py` 离线调优并输出共用的 `tools/CharForge/research/face/tuned_pf/`（保留 xanim delta 字节，支持 CharPose 面板「Face」组直接预览）：

1. **嘴部幅度缩放（定稿）**：`--mouth 0.25 --jaw 0.35`（按相对绑定旋转的 slerp 缩放并缩放平移偏移），缩小后张嘴微启、开火/受伤轻露齿尖、待机无歪嘴。
2. **眼睑后移枢轴（`lid_depth: 1.4`）**：二次元眼睛较扁平，绕眼球中心旋转上眼睑只会往前翻、转 65° 也盖不到瞳孔一半。将上下眼睑枢轴沿头部局部 `−X` 后移 `1.4"` 后，旋转 `25°` 即可近似竖直扫下闭严双眼。
3. **眨眼重映射（默认开启）**：原版眼睑静止即左右不对称半垂且有单边眯眼。`facetune.py` 取每帧左右上眼睑角度均值做 `smoothstep`（`--blink-open 14 --blink-close 21 --blink-angle 25 --blink-lower 0.3`），双侧同步且眼睑平移清零 → 静止完全睁开，眨眼 2~4 帧干脆全闭（`casual_idle` 3 次、`alert_idle` 10 次、`melee` 1 次，`firing/pain/death` 不眨）。
4. **窄眼角色 `lid_gain`**：部分眼型较窄的角色上眼睑仅转 ~10° 就全闭（常规角色 ~25°）。在配置写 `"face_rig": {"lid_depth": 1.4, "lid_gain": 0.4}`（`≈ 全闭角 / 25`），使指定比例权重留在眼皮骨、其余归 `head`，即可实现“眨眼全闭、死亡半闭”。

## 4. 驱动方案 B：`mod.ff` 覆盖 `_load.csc` / `_callbacks.csc`（实测可行）

相比把面部轨道全烘进 734 个身体动画（无法响应开火/受伤事件），采用覆盖原版客户端脚本 + 轻量服务端桥接效果最完整（在 r4047 与 r5369 均实测通过，见 `docs/R5369_MIGRATION.md`）：
- **客户端覆盖**（`tools/CharForge/research/face/csc_override/`）：
  - 覆盖版 `clientscripts/mp/_load.csc` 在多人分支补上 `init_clientfaceanim()` 与 `level._faceanimcbfunc = clientscripts\mp\_clientfaceanim_mp::doface`；
  - 覆盖版 `clientscripts/mp/_callbacks.csc` 在 `codecallback_creatingcorpse` 中为尸体立刻播放 `pf_death`（解决尸体继承待机脸继续眨眼的问题）；
  - 通过 `build_csc.py` 调用 `gsc-tool` 编译，并由 `fix_name.py` 重定位内嵌脚本路径名后经 OAT Linker 打入 `mod.ff`（exe 的 `Scr_LoadScript` 只校验魔数不校验 CRC）。
  - **全局副作用**：加载带 `face_anims` 的 mod 时，同局中所有带面部骨骼的模型（含原版露脸阵营）都会启用面部表情。
- **服务端桥接（`scripts/mp/charface.gsc`）**：启动 `maps/mp/_serverfaceanim_mp::init()`，监听开火、近战、掉血、死亡并转发为 `level notify("face", ...)` → `sendfaceevent`。默认按 `scr_charface_mods` 白名单匹配 `fs_game` 生效，也可用 `scr_charface 1` 强制开启。

## 5. 尸体死亡表情的三道关键坑（5 轮实测总结）

1. **死亡嘴型重写**：原版 `pf_death` 嘴型在二次元脸上像坏笑；`facetune.py` 改为上眼睑 `14°`（半闭可见瞳孔）、下眼睑 `×0.3`、下巴张 `3°`（6° 过惊）、下唇绕下巴枢轴随动、嘴角跟 `0.5`、眉毛 `×0.3`、不眨眼。
2. **布娃娃开始时冻结尸体脸 → 严禁渐入**：实测发现仰面/扑倒/空中死亡闭眼不足，原因是尸体脸在动画触发 `start_ragdoll` 的瞬间即被引擎冻结。**最终规则：`pf_death` 必须从第 0 帧即为目标姿势（`--death-ramp 0`，且尸体 `setanimknob` blend 为 `0`）**，并辅以 `_callbacks.csc` 的短周期重套防护。
3. **23 个原版死亡动画自带睁眼脸轨混合**：背后刀杀、爆头、霰弹、蹲姿近战等 23 个原版死亡动画（如 `pb_death_melee_back*`、`*_headshot_*`、`*_shotgun_*`）自带中性睁眼面部轨道，引擎会将其与面部树的 `pf_death` 混合，导致闭眼只剩一半。
   - **最终规则**：`facetune.py` 自动生成去除脸部骨骼轨道的 23 个同名死亡动画到 `research/face/tuned_death/`，`face_anims: true` 时由 `charforge` / `charpack` 自动打入 `mod.ff`（与物理烘焙同名动画冲突时保留物理版并就地剔除脸轨）。

## 6. 实测结论与未验证组合
- **已验证通过**：待机眨眼全闭、眼球转动自然、开火/近战/受伤表情克制自然、各类死法（正面/背后刀杀、爆头、霰弹、空中击杀）尸体均保持半闭眼且不再变化。
- **尚未实测**：物理链 `chains` 与 `face_anims` 在同一 mod 中同时启用的组合。
