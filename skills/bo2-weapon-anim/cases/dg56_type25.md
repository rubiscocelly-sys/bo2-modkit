# 案例：动作包 `dg56_type95`（MWIII DG-56 → BO2 Type 25 / `type95_mp`）

状态：16 个基础动作实测大部分正常（首次拔枪偏快已调）；调速后与 7 个装榴弹（GL）动作**均未实测**。规格文件在 `tools/AnimForge/packs/dg56_type95.json`；源第一人称 `.blend` 需由用户在本地放置于 `tools/AnimForge/sources/`（解包资源仅限个人离线自用）。

## 动作清单与源动作号

16 个基础动作：普通 / 空仓 / 快速 / 空仓快速换弹、拔收枪、快速拔收、首次拔枪、开火、最后一发、瞄准开火、冲刺三段（源包 RPK 冲刺组）、切射击模式（Type 25 只有 `select_fire_in`）。
导出中间文件本地路径 `work/mw_dg56_all.json`（rig `COD20_DG56_FirstPerson_Rig`）。源动作序号：`#42` idle、`#8` reload、`#10` empty、`#7` fast、`#9` fast empty、`#1/#4` raise/drop、`#2/#3` quick、`#5` first raise、`#38/#39` hip fire / last（60 fps）、`#36` ADS fire（60 fps）、`#19` sprint loop、`#32` walk→sprint、`#22` sprint→walk、`#48` select semi on。
换弹时间：普通 `3.2 s`（原版 2.375）、空仓 `3.87 s`（原版 2.945）。跑射延迟保持原版 `0.2 s`（同 M16 包）。

## 机制与处理

- Type 25 枪模只有 `j_gun` + `j_reload`（枪机和拉机柄同一根骨骼，只平移，行程 3.27 in）；原版开火第 0 帧就把它踢到 `-3.27` → 开火动作 `handle_blend: false`，不能被首尾平滑抹掉。
- MWIII 空仓时枪机挂机（拉机柄停在后方 3.13 in），空仓换弹只再多拉 0.9 in → `handle_hold_open` 只保留多拉的部分并拉伸到 3.27；`handle_follow` 让拉机柄锚点跟着柄头走，否则柄头从手指下跑开约 2 in。
- 柄头锚点（枪空间）：DG-56 `(-7.36, 0, 1.87)`、Type 25 `(0.25, 0, 2.84)`。`gun_shift`（枪旋转枢轴）= 四个锚点偏移均值 `(7.7, 0, -0.2)`。
- 弹匣根骨骼不同（DG-56 `j_mag1` 在中部，BO2 `tag_clip` 在顶部）→ 弹匣中心对应（`src/dst_mag_center`）；Type 25 弹匣 8.5 in 长、前倾 18°。只有一根弹匣骨骼（同一 `j_mag1` 拔出再插回），无弹匣切换。
- DG-56 普通 / 空仓换弹由**右手**换弹匣（快速换弹是左手）→ `mag_hands: [le, ri]`。
- **Blender 预览后的两处修正**：
  1. 普通 / 空仓换弹插弹匣时右手食指中指穿进弹匣，整体挪开又悬空 → 拿弹匣的手按弹匣形状对应（`src/dst_mag_axis` + 中剖面轮廓 `src/dst_mag_profile`），推弹匣段用 `palm_on_base`：掌心直接摆在 Type 25 弹匣底板上（`GUNS[...]['retarget']['dst_mag_base']` = 底板中心 + 法线，掌心向上、四指包弹匣左侧、拇指在右侧；源掌心在弹匣下端时生效，掌心到弹匣距离 4–6.5 in 渐出，帧 65–71）。`carry_hand_shift` 整体平移无效，不用。
  2. 快速换弹拔弹匣的左手露在屏幕边 → `opts.carry_push` 把左手 + 弹匣往下 3 in、往左 0.8 in（`tag_torso`），从离弹匣井 0.3 in 起，帧 13–29 出画。
  - 穿模测量法：把手的顶点变到 `tag_clip` 坐标，与弹匣中剖面轮廓对比（弹匣网格不封闭，常规奇偶内外判定不可靠）。
- **预览方法**：xanim 逐帧蒙皮 → 第一人称相机空间 `.pc2` 点缓存 → Blender `MESH_CACHE` 修改器预览；更新 `.pc2` 后需重建修改器才会刷新缓存。

## 首次拔枪速度（时间字段规则实例）

拔枪类动画按时间字段缩放播放（原版动画普遍比时间字段长 1.2–4 倍）。DG-56 首次拔枪 1.67 s 被压进原版 1.0 s 显得偏快 → 放慢 40%：`firstRaiseTime` `1.0 → 1.667 s`（= 动画原长）。**两个握把组合的 `firstRaiseTime` 必须显式写回 `1`**（配件组合里时间字段 `0` 表示继承武器值；若不写，原版握把的首次拔枪也会一起变慢）。

## 榴弹（GL）动作（Blender 预览通过，未实测）

- 装榴弹 `au_type95_gl`（步枪模式）的冲刺三段 `gl_sprint_in/loop/out`：沿用同一组 DG-56 冲刺源动作与参数，按配置 `GUNS['type95_gl']`（原版 GL 待机为基准，左手握 M320 握把）；规格支持单个动作 `"gun"` 覆盖，manifest 记 `guns`；`GUNS[...]['attach']` 用于附加预览用刚性模型 `(glb, viewModelOffset)`。循环同长 → 共用武器字段 `sprintLoopTime 3.3 s`；循环里肩膀前探 1.43 in（上限 1.5）。仅多改 `au_type95_gl` 的 6 个冲刺字段，原 16 个动画逐字节不变。
- 换弹四个：`gl_reload` / `gl_reload_empty`（`au_type95_gl`）、`gl_reload_fast` / `gl_reload_empty_fast`（`au_type95_dualclip+gl` 的 `gl_fastmag[_quick]`、`gl_fastmag_empty[_quick]`），源动作与修正（托底、快速换弹左手出画）同普通版，长度相同共用武器层面换弹时间；原有 19 个动画逐字节不变。
- 榴弹模式（`gl_type95_mp` 的 `gl_grenade_*`）保留原版。

## 独立成 mod

```powershell
python -I tools/AnimForge/animforge.py standalone --pack dg56_type95 --mod mp_dg56_type25 --install
```

只含本包 23 个动画 + Type 25 字段改动，Unlinker 回读校验，登记 `installed.json`（备份旧包应放 `work/packs_backup/`，不要放 `work/packs/`）。
