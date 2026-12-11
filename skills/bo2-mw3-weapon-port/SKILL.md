---
name: bo2-mw3-weapon-port
description: 将《使命召唤8：现代战争3》（MW3 / IW5）的武器完整移植到《黑色行动2》（T6，Plutonium）多人模式，做成可在配装菜单选择的新武器：涵盖第一人称枪模与弹匣、贴图、全套第一人称动作（换弹/空仓/拔收/首次拔枪/开火/开镜/冲刺）、BO2 独有动作（匍匐、快速拔收）、MW3 数值与时间字段、配件与第三人称、MW3 原版音效（自建声音库 .sabl）及特效处理，配合 tools/MW3Port 工具链与 Blender 演示面板。用于移植 MW3 武器、新增武器、排查 IW5 xanim / 消音器 / 发射器弹道 / 武器音效问题；若仅为 BO2 现有武器替换动画，使用 bo2-weapon-anim。
---

# MW3 武器移植到 BO2（MW3Port）

首个跑通的完整案例为 ACR（基础动作、MW3 数值、配件与第三人称、MW3 原版声音全部实测通过，见 `cases/acr.md`）。工具链位于 `tools/MW3Port/`（命令与文件说明见 `tools/MW3Port/README.txt`）；已移植武器状态表、合集、命名规范、HUD 图标与数值核对见 `guns_status.md`。

## 核心事实（改工具前先读）

- **MW3 和 BO2 的第一人称手臂是同一套骨架、同样的静止位置** → MW3 动画原样照搬，不做重定向；BO2 手臂换上去穿模比 MW3 自己的手臂还少（逐帧量过）。只有两处引擎差异，`pack_anims.py` 精确换算：
  - 腰射：MW3 腰射 `tag_ads` = (−1.11, 0, 0)，每个腰射动画写 `tag_torso` z −0.377（冲刺 −1.377）；BO2 腰射动画不写 `tag_torso`（静止 −1.377）→ 差值逐帧折进 `tag_torso` 的子骨骼（`tag_weapon`、两肩）。
  - 开镜：MW3 `ads_up/down` 只动 `tag_ads`，BO2 只动 `tag_torso`：`torso(f) = tag_ads(f) · ADS_HIP⁻¹ · rest`。
- 枪模必须放在 **MW3 原位**（`j_gun` 空间不动），开镜用 MW3 自己的数据，准星自然居中。不要按 BO2 某把枪的机瞄线强行挪动模型（那样会让手和枪错开）。
- IW5 xanim v17 = T6 v19，只差版本号；平移单位相同（英寸），**不要 ×0.3937**。
- 枪模骨骼（`j_bolt`、`tag_clip`…）的动画平移是相对静止位置的偏移；手臂骨骼和 `tag_weapon` 是绝对值。
- MW3 换弹只有一个弹匣（旧弹匣掉出画面后瞬移进手里当新弹匣，都在画面外）。BO2 可以真的同时显示两个弹匣：枪模里加一个藏在镜头后的弹匣挂自己的骨骼，动画把它移进弹匣井（SWAT-556 `tag_clip_full`，见规则 14）。
- BO2 弹匣 = `attachViewModel7` 单独的刚性模型（根骨骼 `tag_clip`），偏移字段 = MW3 枪模里 `tag_clip` 的位置。
- MW3 枪模常带两套瞄具：`tag_sight_on`（立起的机瞄，材质 `aimsightup`）和 `tag_sight_off`（装镜时的折叠瞄具）→ 只留 on，改名 `tag_sights`（BO2 瞄具配件靠 `hideTags` 藏它）。
- glTF：OAT 刚性模型根骨骼旋转 −90° 绕 X（COD → glTF = `(x, z, −y)`），UV 与 `xmodel_export` 相同，三角形顺序要和 `xmodel_export` **相反**（回读后和原版在 glTF 空间同向）。

## 规则清单（跨枪通用，新枪先过一遍）

已移植武器状态表和跨枪专题（合集、改名、HUD 图标、数值核对）在 `guns_status.md`；每把枪的案例在 `cases/`。

1. **命名**：步枪武器 `mw3_<名>_mp`、`gun='mw3_<名>'`（au `au_mw3_<名>_*`、别名 `sf_` / `dualoptic_` + 武器名）；SMG / 发射器沿用 `<名>mw3_mp`。**任何自有资产名（动画前缀、au、sf、武器、模型、声音库）都不能等于参照枪的名字**，否则同名覆盖原版；构建后查 `zone_source/*.zone` 自有行有无重名（`xanim,,名` 双逗号是引用，不算）。
2. **保险侧别 → `sf_ref`**：左侧 → `hk416`（默认，不写）；右侧（AK 系、MK14）→ `sf_ref=dict(gun='an94', model=...)`。不确定侧别时先核对模型拨杆位置与真枪资料。
3. **握把规则**：MW3 原枪没有握把动作（只有机枪 / 霰弹枪有）→ 握把配件只保留 BO2 数值，不显示模型、用无握把动画（`attach_anims.GUNS[..]['grip']=[]` 与 `build_mod` 不写 `grip_view` 必须一致）。ACR 是例外。
4. **小图标** = MW3 自己的 HUD 灰度图 `hud_<枪>`（128×64 DXT5），`weapon_<枪>` 彩色图只给 `_big`；工具 `tools/MW3Port/hud_icons.py`。
5. **先查 MW3 动画 fps**（`iw5port.load_iw5_anim`）：不是 30 的在 `pack_anims.GUNS[..]['fps']` 写原值（如 RPG-7 = 24）。Blender 导出的 fps 是场景值。
6. **冲刺循环**：步枪默认 `slow={'sprint_loop': 1.5}` + `sprintLoopTime` 0.869；SMG 统一 9/10 速（27 fps，`slow={'sprint_loop': 10/9}`）；发射器 `{'sprint_loop': 2}` + 字段 ≈ 新长度 × 1.06；进入 / 退出不动。
7. **改了 `optic_shift` / 挂点 / `optic_extra` 之后**必须：`attach_anims` → 把 `attach.json` 以 `ADD_JSON` 导入 Blender（先把骨架切到 idle，否则 `add_actions` 删当前动作报错）→ 重新导出（`GUN=`）→ `pack_anims` → `verify_pack` → `build_mod`。核对：`<gun>_reflex_ads_up` 末帧眼睛 z（`j_gun` 空间）= 原版 hk416 的 `5.138 + optic_shift z`。`optic_shift` 一律用侧视正交渲染核对（相机 `(12, −200, 0.5)`、`ortho_scale 34`、2800×1000，关掉默认 Cube），通用「上导轨顶」规则容易悬空。
8. **射击模式配件根因**：原版 hk416 每个 au 带 `altDropAnim = ..._putaway`，和 `au_*_sf` 合并时盖掉 `select_fire_in` → 切模式播收枪。`attachments.py` 把所有非 sf / dualoptic 的 au 的 `altDropAnim` 改成该枪的 `select_fire_in`（`sf_anim_fix`，默认开；AK-47 实测修好）。原版 BO2 本来就不允许同时装多个模式切换配件（混合瞄具 / 下挂榴弹 / 选择开火）。
9. **消音器 au 的枪声 / 火光要 OAT 0.34.1+ 打包才生效**（已查清）：T6 只看武器 `attachmentUniques[0]`（`au_*_none`）的 `soundOverrides` / `effectOverrides`，OAT 0.34.0 把它写成 0 → 所有配件声光覆盖被忽略。`build_mod.py` 已默认要求 OAT 0.34.1+。验证：解包后 `au_*_none` 的 `+0xFC` / `+0x138` 应含所有兄弟 au 的位。旧研究归档见 `silencer-research.md`（已过时）。消音器**模型和位置**见第 29 条。
10. **伤害 = 折线插值点**（`damage/damageRangeN/minDamage`，0 = 不用）：MW3 两端线性 → 写两端、清 `damage2..5`。**`playerDamage` 不是多人伤害**，只用 `damage` / `minDamage`。**狙击 / 半自动 / 栓动的 `rpm_calc` 不可用**，射击间隔看 `rechamberTime` + 动画长度。
11. **音频**：提取器 `numSamples` 是所有声道合计（立体声 wav 曾长一倍，已修；新提取先比 `slst` / `slmn` 时长）；`.sabl` 安装时放 mod 根目录 + `sound/` 两处；`FileSource` 以 `.wav` 结尾、48 kHz。
12. **合集**：单枪 mod 重建后要重跑 `python -I tools/WeaponForge/collection.py build mp_mw3_rifles --install`（合集母行也在 WeaponForge 模组页）。
13. **FX**：OAT 不能做 T6 / IW5 fx；MW3 fx 用 GrayWolf 导出；`--fx-shell` 显式开启才覆盖抛壳模型（全局生效）；枪口闪光保留 BO2。
14. **骨架事实**：MW3 与 BO2 第一人称手臂同一套骨架 → 动画原样照搬；枪模放 MW3 原位。**多弹匣**：枪模可带任意额外骨骼（SWAT-556 的 `tag_clip_full` 静止在镜头后，换弹动画把它移进弹匣井；`au_*_dualclip` 用 `hideTags tag_clip_full` 藏）；MW3 ACR 换弹只用一个弹匣，不需要。新骨骼要加进 `retarget.run` 的 `driven`（`BaiShaZouMing` 用同一机制，见 `skills/bo2-weapon-model-swap/SKILL.md`）。
15. **Blender 演示面板** `tools/MW3Port/blender_panel.py`（见本文「Blender 演示面板」）每把枪必用；多枪同场景：`blender_export` 用 `GUN='<枪>'`；在 Blender 脚本里别自定义名叫 `run` 的函数（会被 `blender_build.py` 同名函数覆盖），用 `exec(compile(...), ns)` + `ns['__name__']='__main__'`；渲染前先 `bpy.app.handlers.frame_change_post.clear()`（`on_frame` 会把相机重设成第一人称），渲完 `extend` 回去；`clip_end` 默认 100；在 Git Bash 里不要用 `python - <<'E'` 写中文（易 GBK 乱码），先存成 UTF-8 文件。
16. **批量作业拆分（可选）**：单枪移植中「资料采集、1027 字段武器文本、statstable 空行检查、声音与构建配置草稿、图标与 `base/` 准备」与「Blender 场景/开镜对齐/匍匐/配件预览/导出 + 回读验收」天然解耦；批量移植时可将前置准备拆分给子 agent 产出草稿，再统一在 Blender 中检查导出并做构建校验。
17. **`verify_pack` 例外**：xanim int16 四元数在 `w≈0` 时只有约 0.6° 精度，M4A1 / M16 `putaway` 指尖 0.155 英寸、CM901 `select_fire` 0.118、SCAR `select_fire` 0.109 属已接受的例外；RPG `idle_empty` FAIL 是正常的（故意移走 `tag_clip`）。末行 `ADS:` 只是信息行。
18. **新枪 `statstable` key**：找原版空行（`< 256`，追加表尾读不到；36/37 是 MK48 / QBB95，24 是 XM8，都不是空行；`>= 79` 需要配套 Lua 覆盖防返厅还原，见 `scripts/ui_mp/t6/menus/checkclasses.lua`）；`build_mod` 修过世界模型材质槽多于第一人称的 `KeyError`（`__missing__`）。
19. **FAD 类缺 `first_time_pullout`**：BO2 握把 au 引用它 → 映射缺失时 `build_mod` 报 `no port anim`；处理：Blender 复制 `pullout`，设自定义属性 `a['mw3port_anim']='first_time_pullout'`（`blender_export` 只导出带该属性的动作）。
20. 游戏开着时 `build_mod --install` 会拒绝；新 mod 文件夹可手动复制。重装前关游戏（替换正在使用的 `mod.ff` 会崩）。
21. **发射器弹道（逆向结论，见 `tools/MW3Port/research/launchers/`）**：MW3 `rocketlauncher` 类无重力且**忽略** `projectileSpeedUp`；BO2 会把它加到 Z 速度 → 火箭类一律写 `projectileSpeedUp 0`。MW3 RPG 的「飘」是 `destabilize*` 三个字段（照抄 MW3 值）；MW3 制导类（Sidewinder / Javelin）不飘，BO2 Sidewinder 会飘 → 写 `destabilizationRateTime 0`。MW3 `grenade` 类（M320）要抛物线：BO2 所有 `weaponType projectile` 都走 `G_FireRocket`，只有 `guidedMissileType` 3/7/**4 Ballistic** 开重力 → 保持 `rocketlauncher` + `Ballistic` + `destabilizationRateTime 0`（同 BO2 弩）。**不要改 `weaponClass grenade`**：实测榴弹看不见、没有拖尾。弹药：两边引擎都是 `startAmmo` = 出生总数、`maxAmmo` = 备弹上限。
22. **MW3 声音不全在 `common.ff`**：部分别名（标枪 / 毒刺 / AT4 开火等）只在 `<MW3_GAME>/zone/<lang>/localized_common_mp.ff`（签名格式，解法见 `tools/MW3Port/research/launchers/mw3_sound_audit.py::load_ff`），RPG 开火 plr 在 `mp_*.ff` 地图 zone。`mw3_aliases.py` 查不到时去这些 zone 找。OAT Unlinker 能直接读签名 zone：`Unlinker --include-assets loadedsound,sound -o <dir> <ff>` 导出全部 1344 个 wav，但 IW5 不输出别名表，别名 → 文件仍用 `mw3_aliases.py` / `tools/MW3Port/research/launchers/inspect_vptrs.py`。
23. **`ads_torso` 带旋转**：开镜写在 `tag_torso` 上的枪（RPG-7）torso 有旋转，`make_scene` 已按全变换处理（`ads_torso_rot=False` 退回旧的只取平移）。
24. **合集子 mod 安装**：`collections.json` 里的子 mod，`build_mod --install` 装到 `tools/WeaponForge/weapon_mods/`（本地生成目录），并仅移走 `<Plutonium>/storage/t6/mods/<mod>` 里的 `mod.*` / `.sabl`（**不删文件夹**，避免丢失玩家存档 `mpStats`/`mpClassSets`）。
25. **开镜全屏界面**：MW3 用 `adsOverlayInterface` / 脚本画全屏 UI 的枪（标枪 CLU、XM25）在 BO2 用 `adsOverlayShader`（模板 `scope_overlay_dsr50`）+ 自制 overlay 图，否则开镜镜头贴进目镜一片黑。
26. **狙击枪装红点要用 `reflex_sniper`（逆向结论，未实测）**：开镜 FOV（`t6mp` `0x797eb0`）在 `adsFrac <= 1 - adsZoomInFrac` 时保持腰射 FOV，之后插值到 `adsZoomFov`，`adsFrac = 1` 时直接取 `adsZoomFov`；`adsZoomInFrac` 取配件 `+0x44`（和默认配件不同才覆盖），否则取武器值（`0x613f90`）。狙击底板 `adsZoomInFrac 0` 被高倍镜遮住，原版 `reflex` 配件也是 0 → 红点开镜全程 65、完成瞬间跳到 50。修法照原版 `reflex_pistol`：武器 `attachments` 和 statstable 写变体名，au 仍叫 `au_<枪>_reflex`；配置 `reflex_att='reflex_sniper'`，`build_mod` 写出 `attachment,reflex_sniper`（= 原版 reflex，仅 `InFrac 0.5` / `OutFrac 0.4`，同 `is`）。`attachmentunique` 没有缩放 / 待机晃动字段，这类数值只能走 `attachment` 资产。
27. **配件挂点骨骼必须在 MW3 枪模里**：原版 au 的 `viewModelTag` 会被继承（870mcs 镭射挂 `tag_pump`），MW3 枪模没有这根骨时引擎把配件放到世界原点（地图中心）。`attachments.make` 已自动清空不存在的 tag 并打印 `[attachments] ... not in model -> cleared`；构建日志里看到这行要确认偏移是 `j_gun` 空间。
28. **底板带的 `*Empty*` 动画字段必须全部映射**：`anims` 没写的字段保留底板原版动画。`saiga12` 底板有 `sprintIn/Loop/OutEmptyAnim`（`viewmodel_saiga12_sprint_*_empty`，无 MW3 腰射 `tag_torso` 换算）→ AA-12 / USAS 空仓奔跑枪托怼脸。修法：映射到 `sprint_in/loop/out`。新底板先列出全部非空 `*Anim` 字段，确认每个都指向 mod 自己的动画（原版只有 `saiga12` / `usrpg` 带空仓冲刺动画）。已实测修好。
29. **消音器挂法（模型 / 位置 / 狙击消音声均已实测定稿）**：不要再用 BO2 原版消音器 + 原版偏移（BO2 消音器套在枪管上，原版偏移带 7.2/5.0/3.8″ 插入深度 → 吞掉准星、刚过枪口）。改用 MW3 原版消音器模型 `viewmodel/weapon_silencer_01`（步枪 / 机枪 / 冲锋枪）、`02`（左轮）、`03`（狙击 / 霰弹）挂在 MW3 枪模的 `tag_silencer`、偏移 0（模型原点在后端）；`hideTags` 只藏 `tag_tip`（巴雷特 / AS50 的大制退器）。没有 `tag_silencer` 时挂 `tag_flash`（.44）。**例外**：非左轮手枪 + 自动手枪保留 BO2 盒式消音器（`box_offset`：后端在枪口后 0.44″、盒顶比枪管中心高 0.65″、超过准星 +0.05″ 就压低、横向对准 `j_gun` 中轴 —— Five-Seven / Deagle 的 `tag_silencer` 偏离中轴 ±0.1″）；折开式左轮（MP412）用 `silencer_bone='j_reload'` 让消音器跟枪管折叠。代码在 `tools/MW3Port/attachments.py`（`MW3_SIL_KIND`、`mw3_silencer`、`box_offset`）+ `build_mod.py`（sil 段、材质 `mc/mtl_t6_attach_suppressor_mw3`）；新枪要在 `MW3_SIL_KIND` 登记类别（按 MW3 武器文件里的 `silencer/silencer02/silencer03`）。狙击消音声 = `weap_snipersilenced_slst/slmn`（音高 0.95–1.05，实测正确）。消音枪声分组：步枪照 MW3 分 `m4silenced`（ACR/M4/AK47/CM901/FAD）和 `magpulsilenced`（G36C/M16/MK14/SCAR/Type95）两组；冲锋枪含 P90 一律 `mp5sd` 0.8–0.9（实测）；半自动手枪 / 左轮保留 `usp45sd` 0.75–0.85，自动手枪 `mp5sd` 0.95–1.05。49 把枪对照表与数据在 `tools/MW3Port/research/silencer_1202/`。

## 流程（移植一把新枪）

1. **准备 MW3 资产**：用 OAT / GrayWolf 从合法零售版 MW3 的 `common_mp.ff` / `common.ff` 在本地解包，路径通过 `tools/paths.py` 配置（脚本里读 `iw5port.MW3_ROOT`，包含 `model_export/viewmodel_<枪>_iw5_lod0.xmodel_export`、`xanim/viewmodel_<枪>_*`、`weapons/iw5_<枪>_mp`、`sound/`、`fx/`）。参考元数据目录配置见 `tools/MW3Port/ref/README.txt`（`paths.MW3_REF`）。换枪前先跑 `python -I tools/MW3Port/extract_fx.py --gun <枪>` 查看它引用的 fx。
2. **配置**：在 `make_scene.py`、`pack_anims.py`、`bo2_only.py`、`attach_anims.py`、`sounds.py`、`build_mod.py` 的 `GUNS` 各加一项，或直接放草稿进 `tools/MW3Port/smg_drafts/` 由 `smg_guns.py` 自动加载（配置模型路径、动画前缀、BO2 参照枪、武器字段 → 动画、时间字段、配件挂点、声音）。notetrack 映射写在 `sounds.GUNS[<枪>]['notes']`（`pack_anims` 引用它）：MW3 foley 音 → `sndnt#fly_<枪>_mw3_*`，震动沿用 BO2 同类枪的 `rmbnt#`。先做第 6.5 步查清 MW3 的声音再写。
3. `python -I tools/MW3Port/make_scene.py --gun <枪>` → Blender 里设 `SCENE_JSON=...` 执行 `blender_build.py`。N 面板「MW3Port」逐个看动作（相机 = 第一人称 `cg_fov 65`；绿色 MW3 手臂可开关对照）。开镜看 `ads_fire`：准星应居中。
4. **BO2 独有动作**：`python -I tools/MW3Port/bo2_only.py --gun <枪>` → Blender 设 `ADD_JSON=...` 执行 `blender_build.py`。匍匐从 BO2 参照枪迁移（参照枪的匍匐里双手必须全程握枪，先量），快速拔收复用 MW3 拔收枪。
5. 需要手 K 就在 Blender 里改骨架关键帧（英寸，X 前 / Y 左 / Z 上）。**重跑 `blender_build.py`（不带 `ADD_JSON`）会删掉骨架和所有动作，先导出。**
6. Blender 设 `OUT_JSON=...` 执行 `blender_export.py` → `python -I tools/MW3Port/pack_anims.py --gun <枪>` → `python -I tools/MW3Port/verify_pack.py --gun <枪>` 必须 `ALL OK`。
6.5. **声音**：`python -I tools/MW3Port/mw3_aliases.py "^weap_(<枪>_|<开火族>|<消音族>)"` 列出别名 → wav / 音量 / 音高（开火族、消音族名字看 MW3 武器文件的 `fireSoundPlayer`、`soundOverrides`），填 `sounds.GUNS`（见下「声音」）。
7. **新武器的基础资产（`work/<枪>/base/`，本地生成）**：
   - 整份复制同类原版 BO2 枪的完整武器文件（1027 字段一个都不能少，缺字符串字段进图必崩 `0x624D3E`），改 `displayName` 和图标字段。
   - `mp/statstable.csv` 找一个空 key（`< 256`；追加到表尾读不到；`>= 79` 需搭配 `scripts/ui_mp/t6/menus/checkclasses.lua`）。**同时加载的 mod 只有一个**，多把新枪要合并进同一个 mod 的同一张 `statstable`。
   - 成对图标：小图用 MW3 `hud_<枪>` 灰度（256×128 DXT5），大图 `_big` 用 MW3 `weapon_<枪>` 彩色（512×256 DXT1/DXT5）。
   - 贴图要 BO2 格式 `.iwi`（从 MW3 `.iwi` 转 DDS 再经 `ImageConverter --t6` 重编码）。
8. `python -I tools/MW3Port/build_mod.py --gun <枪> --install`（游戏开着会拒绝安装）。回读检查武器字段、动画数、两个模型、声音库别名数和音频数；安装会复制 `mod.ff` / `mod.iwd` / `mod.json` / `<声音库>.sabl`（mod 根目录 + `sound/` 各一份）。
9. 实机验收清单：能进图、贴图、开镜准星、普通 / 空仓换弹（弹匣跟手）、拔收枪 / 首次拔枪 / 快速拔收、冲刺、匍匐、各配件（瞄具开镜居中、消音、握把、快速弹匣）、第三人称、声音（玩家开火含连射、消音、空仓扳机、换弹 foley、别人近处 / 远处开枪）。新 mod 文件夹的配装存档是独立的，需重新选枪。
   - 开镜音效：MW3 没有开镜声字段；BO2 的是 `adsRaiseSoundPlayer fly_generic_ads_plr`（轻衣料声），复制原版枪时自带。

## 切换射击模式的参考枪

**MW3 枪的保险（拨杆）在哪一侧，决定 `select_fire_in/out` 从哪把 BO2 原版枪迁移**：左侧（M4A1、ACR、SCAR 等 AR-15 / 左侧拨杆）→ `hk416`；右侧（AK-47 系、MK14）→ `an94`。`attach_anims.GUNS[<枪>]['sf_ref']=dict(gun='an94', model=<an94 view glb>)`；`an94` 的 `idle` / `select_fire_in/out` 与第一人称 glb 可从原版 `common_mp.ff` 本地解包放进 `AnimForge` 对应 stock 目录。见 `cases/ak47.md`。

## 配件 / 第三人称

- `attach_anims.py`：瞄具开镜（让瞄具在镜头前的位置和原版枪装同一瞄具时完全一样；时间曲线用 MW3 机瞄曲线变形）、切射击模式 / 双瞄具切换（从原版迁移，`transfer(hand_delta=True)`：手相对枪的变化和手指变化一并带过来）。新枪要在 `GUNS` 里给：瞄具平移（x 按两枪右手腕、z 按侧视正交贴合导轨测量）、激光位置。
- **握把动作规则**：MW3 原枪有握把动作（MW3 只有机枪 / 霰弹枪有，`viewmodel_<枪>_grip_*`）才做握把版动作；**原枪没有的，握把配件只保留 BO2 数值：不显示握把模型、用无握把动画** —— `attach_anims.GUNS` 里 `grip=[]`、不写 `grip_src`，`build_mod.GUNS` 不写 `grip_view` 等握把模型配置（两边必须一致，否则 `build_mod` 报错）；`attachments.make` 把 `au_<枪>_grip`、`grip+sf` 的模型清空，`AnimMap` 把握把动画名映射到普通版。ACR 是唯一例外（借 MG36 左手单独做了 21 个 `grip_*`）。
- `attachments.py`（`build_mod` 调用）：复制原版枪的 `au_*`（去掉榴弹）→ 挂点、动画名映射；快速弹匣只清模型（加速来自 BO2 通用配件 `0.675`）；激光 / MMS 特殊首次拔枪去掉；别名武器 `sf_` / `dualoptic_` = 新武器 + 原版别名的差异；au 文件头是 `ATTACHMENTUNIQUEFILE`。
- 第三人称：MW3 世界模型（3 档 LOD）和第一人称通常是同一网格平移，挂点按平移换算（部分武器如 MP5 不同网格，按包围盒算 `world_shift`）。
- 先在 Blender 里看（`blender_attach.py` 配件网格、开镜画面居中、握把手型），再进游戏。

## 声音（`sounds.py` + `mw3_aliases.py`）

- MW3 音频 = `<MW3_GAME>/zone/<lang>/common.ff`（以及部分发射器的 `localized_common_mp.ff`）里的 `loadedsound`，本地解包为 `.wav`。**别名 → 文件不能按名字猜**（ACR 没有专属 foley，用的是 M4 / AK47 的），用 `mw3_aliases.py`：解压 zone（`IWffu100`，偏移 21 起单个 zlib 流），找 `snd_alias_list` 记录（`ff×8` + 个数 + 名字 + 每条 `0x70` 字节 `snd_alias_t`：`+0x14` SoundFile 指针、`+0x1c/+0x20` 音量、`+0x28/+0x2c` 音高）。wav 第一次被用到时，`SoundFile + loadedsound + <路径>.wav` 名字紧跟在别名后面；之后再用就是 zone 指针（`0x3xxxxxxx`）→ 看同族别名（`_aki`、同 mixer）用的文件。玩家用立体声 `slst`、NPC 用同名单声道 `slmn`。
- 先看 MW3 武器的 `fireSoundPlayer` / `fireSound` / `emptyFireSound*`、`notetrackSoundMap`、**`soundOverrides`（消音器换成别的族；au 里的消音声 / 火光需 OAT 0.34.1+ 才生效，见第 9 条）**。**MW3 会给枪声变音高**（ACR 1.1–1.2），BO2 的 `PitchMin/Max` 是音分：`1200·log2(比值)`。
- 新枪：在 `sounds.GUNS` 加一项（声音库名、别名 → `(模板行, wav, Secondary, 音高)`、武器字段、消音字段、notetrack 映射），`pack_anims.GUNS[<枪>]['notes']` 指向它；模板行不够就从原版 `mpl_common.all` 导出（`Unlinker --include-assets soundbank common_mp.ff`）补进模板 CSV。
- **立体声 wav 先查时长**：MW3 `loadedsound` 头里的 `numSamples` 是所有声道合计；按每声道算会多出一倍（后半段串进下一个资产）。`slst`（立体声）和 `slmn`（单声道）同名版本时长应接近。
- Linker 坑：`FileSource` 必须以 `.wav` 结尾（否则 `Unable to find a compatible file`），非 48 kHz 会警告（构建时重采样）。`.sabl` 写在 `mod.ff` 旁边，安装时复制到 mod 文件夹和 `sound/` 两处。
- 实测要听：玩家开火 / 消音 / 空仓扳机 / 换弹四段 foley，别人开枪（近处、远处 —— 远处靠跨声音库 Secondary 如 `wpn_hk416_fire_npc_dist`）；`console.log` 里查 `Adding prioritized sound bank` 和 `SOUND: Unable to find sound bank entry`。

## 特效（fx）

- OAT v0.34 **不能** dump IW5 `FxEffectDef`（IW5 dumping/loading 均为不支持）；`--include-assets fx` 只写 `zone_source`，498 个 fx 一个不出。改用 **GrayWolf v0.13.0**（GPLv3，离线读 ff，不启动游戏）：`disk-export <common_mp.ff> --game mw3 --install <MW3_GAME> --type fx` → 498/498、19.4 MB、0 failures、1.4 s。封装在 `tools/MW3Port/extract_fx.py`（`--export` / `--check` / `--audit`）。
- `python -I tools/MW3Port/extract_fx.py --gun <枪>`：读 MW3 武器字段（`view/worldFlashEffect`、`view/worldShellEjectEffect` 等），递归展开 `visuals[].effect`，写本地 `work/<枪>/fx.json`。
- **T6 不新建 fx**：OAT 的 T6 `FxEffectDef` 同样不支持。只做 **BO2 同名资产覆盖**：
  - `fx_rifle_shell`、`fx_rifle_shell_blur`（BO2 `xmodel,,` 引用）→ MW3 抛壳模型；
  - `mc/mtl_fx_shell`、`mc/mtl_fx_shell_alpha`（BO2 `material,,` 引用）→ 不覆盖，直接用 BO2 材质。
  `build_mod.py --fx-shell` 才把两个抛壳模型打进 `mod.ff`；默认不加，保持 BO2 的 `xmodel,,` 引用。**这是全局覆盖**：加载 mod 时原版步枪也会用 MW3 壳。MP7 的 `fx_pistol_shell` 是 BO2 自己定义（`xmodel,` 单逗号，所有手枪共用），不覆盖，`--fx-shell` 对 MP7 无效。
- **枪口闪光保留 BO2 原版**：MW3 的 `gfx_muzflash_m16`、`gfx_smk_white_atlas`、`gfx_glow_org`、`gfx_explosion_flash_atlas`、`gfx_distortion_heat_far` 在 BO2 没有同名项；BO2 的 `gfx_fxt_*` 是爆炸/烟雾共用的全局材质，不能覆盖。

## 数值

`build_mod.py` 的 `STAT_COPY`（同名照抄）/ `STAT_PAIRS`（Min/Max 排序，MW3 有时 Min > Max）/ `STAT_CLEAR`（含 `adsViewKickMinMagnitude = 0`）；武器配置 `stats=True` 才生效。BO2 伤害是穿过 `(maxDamageRange, damage)`、`(damageRangeN, damageN)`…、`(minDamageRange, minDamage)` 的折线（0 = 不用），MW3 是两端线性 → 直接写两端、清掉 `damage2..5`。弹药、晃动、开镜呼吸、bob、近战、移速保留 BO2 值（量纲不同或不确定）。后坐照抄后以实测手感为准。

## 已实测的坑

| 现象 | 原因 | 处理 |
|---|---|---|
| 手和枪错开 | 枪按 BO2 某枪位置放、手按 MW3 放（早期重定向尝试） | 全部照搬 MW3，只做腰射 / 开镜两处换算 |
| 校验报指尖差 0.08 英寸 | 读回的四元数不是单位长度；肩膀 `w≈0.07`，int16 格式在 `w≈0` 只有约 0.6° 精度 | FK 前归一化；阈值 0.1 英寸 / 0.6° |
| `blender_build` 的蒙皮里缺指尖骨 | MW3 手臂模型没有 `j_*_3`，动画和 BO2 手臂有 | `make_scene.py` 按后缀规则补骨骼，静止值取待机 |
| 解析 `Unlinker --list` 混进 `Finished with 0 warnings, 0 errors` | 按 `, ` 判断资产行 | 只认 `^[a-z_]+, ` 开头的行 |
| 进图崩 `0x624D3E` | 新武器文件缺字段（裁剪版 533 字段） | 用完整 1027 字段的原版拷贝 |
| 配装图标棋盘格 | UI 取 `<图标>_big` | 成对提供小图和 `_big` |
| Linker `Unable to find a compatible file for sound` | `aliases.csv` 的 `FileSource` 没以 `.wav` 结尾 | `FileSource` = 文件相对路径（带 `.wav`） |
| 枪声播完约 2 秒后又响两段怪声 | 提取器把 MW3 `numSamples`（所有声道合计）当成每声道 → 立体声 wav 长一倍，后半段串进下一个资产 | 立体声 wav 按声道数截半；新提取的先核对 `slst`/`slmn` 时长 |
| 加载 mod 后原版同名枪的换弹声 / 消音火光被换成移植版 | 新枪的动画前缀、`gun`（au / sf 名）和参照枪同名（`viewmodel_mp7_*`、`au_mp7_*`、`sf_mp7_mp`），`mod.ff` 同名资产覆盖原版 | `anim_prefix` / `out_prefix` / `gun` 全部加 `mw3` 标识；构建后查 zone 里自有资产不能和参照枪重名，见 `cases/mp7.md` |
| 每个配件装上去都是消音枪声 | 参照枪（MP7）每个 au 都重复写 `fireSound`，旧逻辑「有 `fireSound` 就换消音声」 | 只有 `attachmentType=silencer` 的 au 用消音声，其余用新枪普通声 |
| 装消音器后消音枪声 / 消音火光不出现（模型正常） | OAT 0.34.0 把 `au_*_none` 的声光覆盖标志写成 0，引擎只看 none 槽（OAT PR #1090） | 用 OAT 0.34.1+ 重打（`build_mod` / WeaponForge 已默认）；测试可用 `scripts/mp/give_weapon.gsc` |
| 铁瞄开镜只看见准星、照门在下面 | MW3 数据把镜头放在照门顶边高度 | `blender_ads_drop.py` 或 `apply_ads_fix.py` 对齐准星与照门，见 `cases/mp7.md` / `cases/ads_alignment.md` |
| 整把枪的动作都偏快（RPG-7 换弹没播完就结束） | Blender 场景固定 30 fps，`blender_export` 写的是场景 fps，不是 MW3 动画原 fps（RPG-7 是 24） | 移植前先用 `iw5port.load_iw5_anim` 查每个动画的 fps；非 30 的在 `pack_anims.GUNS[<枪>]['fps']` 写原值 |
| 发射器持续奔跑（`sprint_loop`）播放速度翻倍，进入/退出正常 | 只在 `rocketlauncher` 类出现，BO2 原版发射器 `sprintLoopTime` 1.68（步枪 0.895、冲锋枪 0.66），MW3 字段值照搬偏快 | 只放慢循环：`slow={'sprint_loop': 2}`（fps 减半）+ `sprintLoopTime` ≈ 新动画长度 × 1.06；**进入/退出的 fps 和字段不动** |
| Blender 里两把枪同在，导出的动画混了 | `blender_export` 取第一个 rig、全部动作 | 导出时指定 `GUN='<枪>'` |
| 裸枪及 `sf_*` 半自动举镜错位、装任何配件又正常 | `anims` 字典漏写 `adsUpAnim` / `adsDownAnim`（基础武器沿用底板，`au_*` 被 `AnimMap` 覆盖） | `anims` 必须显式映射 `adsUpAnim` / `adsDownAnim` |
| 装冲锋枪 mod 后 2 号默认配装 MP7 变成 mod 枪 | `statstable.csv` 第 11 列复制了 MP7 的 `class_custom_smg` | 所有自建枪的 `statstable` 第 11 列必须留空 |
| 无世界弹匣的枪第三人称出现超大黑块（P90） | `world_mag=None` 但底板武器残留 `attachWorldModel7` / `worldClipModel` | `fields` 中显式清空 `attachWorldModel7`、`worldClipModel` 及偏移 |
| MW3 彩图 `_big` 解码报 `KeyError: 1` | `weapon_<枪>.iwi` 为未压缩 IWI v8 `fmt=1`（300×152 BGRA8888，偏移 32 字节） | 按 BGRA8888 解码后缩放至 512×256 DXT5 |
| 战术刀固定在枪管下方不跟左手 | 枪模保留了空 `tag_knife` 骨，BO2 `DObjCreate` 跳过后挂载刀模的同名根骨 `tag_knife` | 枪模必须 `drop_bones=['tag_knife', 'tag_knife_fx']`，由独立附件刀模独占 `tag_knife` |
| 挂在活动骨（如 P99 `j_bolt`）的红点贴图开镜偏心 | `j_bolt` 静止姿态自带非零旋转（`-1.41°` 俯仰），只做了平移逆变换未补偿旋转 | `attachments.py` 启用 `optic_tags` 时同时把 `tag_inv[tag].q` 换算写入 `viewModelOffsetPitch/Yaw/Roll` |
| MW3 持刀近战结束后手臂闪现回位 | MW3 `tac_melee` 仅 15–16 帧单程挥砍，BO2 结束硬切回 `tac_idle[0]` | `tac_anims.py` 追加 FK 锁手的 smoothstep+SLERP 回归段至 23 帧（0.767s），末帧与 `tac_idle[0]` 误差 `<0.001 in` |

## Blender 演示面板（`tools/MW3Port/blender_panel.py`）

N 面板 → 标签 **MW3Port**。装载：`exec(open('tools/MW3Port/blender_panel.py', encoding='utf-8').read())`（`blender_build.py` 重建场景时也会自动装载；修改面板后重新 exec 即可，旧类会自动注销再注册）。
- 场景里每把枪一个 `MW3Rig_<gun>`；面板顶部按钮选枪，只显示当前枪的对象。动作按组列出：Base / Sprint / Crawl / Optics ADS / Select fire / Grip / Other（只列该枪的 `<gun>_*` 动作）。
- **点一个动作**：切换 action、设帧范围、选相机、自动播放（循环）、3D 视图切到相机视角；光学瞄具类动作自动显示对应的 `att_*` 预览模型（reflex / eotech(=holo) / rangefinder / mms）。
- 相机按钮：First person（`MW3Demo_FP_<gun>`，跟着 `tag_camera`，垂直 FOV 51.1°）、Side（正交，固定在世界里，看手和枪的相对运动）、Top、3/4 rear。播放速度 1x / 0.5x / 0.25x（改 `fps_base`），Play/pause，**Play all**（按组依次把每个动作播两遍，便于局外一次性扫完找问题动作）。另有 MW3 参考臂 / BO2 臂 / 全部配件开关，以及帧数与秒数显示。
- 演示与抓图：先 `blender_build` + `ADD_JSON`（`bo2_only`、`attach`）把所有动作装进去再加载面板；自动抓图时用 `bpy.ops.mw3port.use_action(action='<gun>_reload')` + `set_camera(cam='SIDE')` + `bpy.ops.render.render(write_still=True)` 渲染到文件查看更可靠。
- 坑：`blender_build.build_camera` 的 `MW3Cam` 只有一个，多把枪同场景时会跟着最后一把；面板用自己的每枪相机，不依赖它。`blender_attach` 生成的预览对象在第二把枪时会叫 `att_reflex.001`，面板按名字前缀识别。

## 多把枪加载器（`tools/MW3Port/smg_guns.py` + `tools/MW3Port/smg_drafts/`）

每把枪的 `GUNS` 配置放在 `tools/MW3Port/smg_drafts/<gun>_build.py`、`<gun>_sounds.py`，6 个工具各在自己的 `GUNS` 表后调用 `smg_guns.add(...)`。新增同类枪时复制配置模块并在 `smg_guns.py` 的枪名元组里加名字即可，不用逐一改 6 个工具。

## 案例索引

- `cases/acr.md`：第一把枪完整流程（ACR 步枪）。
- `cases/mp7.md`：第二把枪（SMG），重点是命名不能与参照枪重名、SMG 与 ACR 差异、铁瞄抬高、匍匐 `hand_delta`。
- `cases/mp5_ump45.md`：MP5 / UMP45 的骨骼/tag 差异、`optic_shift` 测量、开镜居中检查、世界弹匣低 LOD 补丁。
- `cases/ads_alignment.md`：铁瞄前准星与照门对齐屏幕中心（`apply_ads_fix.py`）。
- `cases/m320.md`、`cases/smaw_rpg.md`、`cases/launchers_1125.md`：发射器 M320 / SMAW / RPG-7 / Javelin / Stinger / XM25，弹道与音效调查。
- `cases/m4.md`、`cases/ak47.md`（右侧保险 `an94`）、`cases/g36c_cm901.md`、`cases/fad_m16.md`（三连发）、`cases/scar_type95_mk14.md`（含 `sf` 补做）、`cases/pm9_p90_pp90m1.md`（PM-9 / P90 / PP90M1 + `mp_mw3_smgs` 合集）。

## 尚未实现 / 已知边界

AT4（非 CAC 武器，未做）、M203 下挂榴弹（M320 副武器已做）、鱼跃趴下（`hk416` 未设相关字段）、T6 fx 编译器（MW3 枪口闪光保留 BO2 原版；抛壳模型可用 `--fx-shell` 可选覆盖，默认不改原版）。快速弹匣不做专属动作：加速来自 BO2 通用配件 `dualclip` 的 `reloadTimeScale` 0.675（所有枪共用，换弹 −32.5%）。
