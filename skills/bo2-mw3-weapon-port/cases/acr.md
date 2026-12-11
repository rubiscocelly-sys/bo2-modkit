# 案例：MW3 ACR → BO2 `mp_acr_mw3`（已定稿）

第一把用 MW3Port 工具链完整跑通的武器。后续步枪移植的流程与主要坑点均源于此案。

## 结果

- mod：`%LOCALAPPDATA%\Plutonium\storage\t6\mods\mp_acr_mw3\`（`mod.ff` 约 310 KB + `mod.iwd` 2.4 MB + `mpl_acr_mw3.all.sabl` 1.28 MB，`.sabl` 在根目录和 `sound/` 各放一份）。
- 武器 `mw3_acr_mp`（早期曾叫 `acr_mp`，配装里显示 **ACR (MW3)**，`statstable` 第 33 号，突击步枪类），别名武器 `sf_mw3_acr_mp`、`dualoptic_mw3_acr_mp`，18 个 `au_mw3_acr_*`。
- 60 个第一人称动画，第一人称 / 第三人称模型、弹匣、握把模型，MW3 数值，MW3 声音（11 个别名）。
- 实测分四轮验证：基础动作 → MW3 数值 → 配件 + 第三人称 → 声音（第一版立体声 wav 截断问题修复后通过）。

## 关键实现与决策

1. **基础资产**：整份复制原版 `hk416_mp`（1027 字段）、`statstable` 第 33 号、localize、成对图标 `menu_mp_weapons_acr` + `_big`，解包到本地 `work/acr/base/` 作为底子。精简版（533 字段）武器文件进图必崩 `0x624D3E`。
2. **动作不重定向**：实测 MW3 和 BO2 第一人称手臂骨架与静止位置完全一致 → 动画原样照搬。早期尝试把枪按 HK416 放、手按 MW3 放的重定向方案会导致手枪错开，已放弃。仅做两处引擎差值换算：腰射 `tag_torso` 差值折进子骨骼，开镜 `tag_ads` → `tag_torso`。`verify_pack` 全部动作 `<= 0.024` 英寸 / `0.12°`。
3. **枪模放 MW3 原位**，去掉折叠瞄具 `tag_sight_off`，`tag_sight_on` → `tag_sights`。弹匣拆成 `attachViewModel7`，偏移 `(6.116, 0, −1.042)`。材质 = 原版 hk416 武器材质 + ACR 贴图（重编码为 T6 `.iwi`）+ 白 AO。
4. **BO2 独有动作**（`bo2_only.py`）：匍匐 6 个从 `hk416` 迁移（`hk416` 匍匐里双手全程握枪 `< 0.04` 英寸 → 枪的运动按增量叠到 ACR 待机上，手刚性跟枪，两段 IK）；快速拔收 = MW3 拔收枪帧。鱼跃趴下 `hk416` 未设字段，未做。
5. **时间字段**用 MW3 值：换弹 1.899 / 空仓 2.5、拔 0.75 / 收 0.6 / 首次 1.1、开镜 0.3、冲刺 0.23 / 0.579（后调为 0.869）/ 0.3；`reloadQuick*` = 普通换弹。
6. **MW3 数值**：伤害折线两端线性（直接写两端、清掉 `damage2..5`）、爆头 1.4、射速 0.085、散布和后坐照抄（注意 `Min > Max` 排序）；弹药、晃动、bob、近战、移速保留 BO2。
7. **配件 + 第三人称**：瞄具挂点 = hk416 偏移 + `(0.75, 0, −2.23)`，开镜让瞄具在镜头前和 hk416 装同一瞄具时完全一致；消音器按枪口对齐（后统一升级为 MW3 消音器模型，见 `SKILL.md` 规则 29）；MW3 世界模型 = 第一人称网格整体 `x −12.466`。快速弹匣只用 BO2 通用 `reloadTimeScale` 0.675。握把是例外：借 MW3 MG36 左手做了 21 个 `grip_*` + MW3 前握把模型（此后定规则：**原枪没有握把动作的，握把不显示模型、用无握把动画**）。
8. **声音**：
   - MW3 音频 = `common.ff` 内嵌 `loadedsound`，本地解包为 `.wav`。别名表里的文件用 zone 指针引用，不能按名字猜 → 用 `tools/MW3Port/mw3_aliases.py` 解压 zone 读 `snd_alias_list` 记录。
   - 查得：开火 `weap_magpul_slst_4b`（立体声，玩家）/ `slmn_4b`（单声道，NPC），**MW3 播放音高 1.1–1.2** → BO2 `+165 ~ +316` 音分；消音 = **M4 消音声**（`soundOverrides`），音高 `0.95–1.05`；换弹 foley = M4 的 `wpfoly_m4reload_*_v10`，首次拔枪上膛 = AK47 的；空仓扳机 `weap_dryfire_smg`；拔收枪声保留 BO2。MW3 没有开镜声字段，BO2 的 `fly_generic_ads_plr` 随武器文件自带。
   - BO2 侧：`mod.ff` 自带 `soundbank,mpl_acr_mw3.all`，60 列 `aliases.csv` 的行抄原版 hk416。玩家开火不挂 Secondary（MW3 文件自带尾音），NPC 开火挂原版远处枪声 `wpn_hk416_fire_npc_dist`。换弹音靠 xanim notetrack `sndnt#fly_acr_mw3_*`，重打包 6 个动画。
   - Plutonium T6 能加载 mod 自带声音库（换弹 foley 实测出声即验证）。

## 踩过的坑

| 坑 | 现象 | 处理 |
|---|---|---|
| 武器文件缺字段 | 进图崩 `0x624D3E` | 整份复制原版 1027 字段 |
| 图标不成对 | 配装里棋盘格 | 小图 + `_big` 都给 |
| 手枪错开 | 早期重定向尝试 | 照搬 MW3，只换算两处 |
| xanim 四元数 | 校验指尖差 0.08 英寸 | 读回后归一化；阈值 0.1 英寸 / 0.6° |
| MW3 手臂缺指尖骨 | Blender 蒙皮缺骨 | `make_scene` 按后缀补 |
| Unlinker `--list` 解析 | 混进统计行 | 只认 `^[a-z_]+, ` |
| Linker 声音找不到文件 | `Unable to find a compatible file` | `aliases.csv` `FileSource` 要带 `.wav` |
| Linker 44.1 kHz 警告 | `should have a framerate of 48000` | 构建时重采样 48 kHz |
| **立体声 wav 长一倍** | 枪声 2 秒后多出两段怪声 | 提取器把 `numSamples`（所有声道合计）当每声道；修提取器、立体声 wav 截半 |
| shell 文本工具吃反斜杠 | CSV 路径错乱 | CSV 一律用 Python 写 |

## 关键公式与补遗

- 工具链：`tools/MW3Port/`（详见 `tools/MW3Port/README.txt`），声音 `sounds.py` / `mw3_aliases.py`；中间数据与构建缓存由脚本在本地 `work/acr/`、`build/acr/` 生成。
- 瞄具开镜公式：`torso_end = hk416终点 × tw_hk × 挂点_hk × 挂点_acr⁻¹ × (C × tw_acr)⁻¹`，时间曲线用 MW3 机瞄开镜曲线变形。
- 握把等贴图：MW3 iwi（v8，32 字节头，mip 从小到大）→ dds（`iw5port.iw5_iwi_to_dds`，像素不动）→ `ImageConverter --t6`。
- 消音器声光：早期 OAT 0.34.0 打包时消音枪声/火光未生效，升级 OAT 0.34.1+ 后已彻底解决（见 `SKILL.md` 规则 9 与 `silencer-research.md`）。

## 未做项

下挂榴弹发射器、鱼跃趴下。
