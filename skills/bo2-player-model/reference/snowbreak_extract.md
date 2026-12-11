# Snowbreak（Snowbreak）直接提取人物模型手册

针对 UE4 游戏包（游戏 Paks 路径通过 `BO2_SNOW_PAKS` 或 `tools/config.local.json` 的 `snow_paks` 配置）。`SKILL.md` 给出了 6 步快速流程；本文汇总工具用法、资产命名规律、脸部挂点、提取必查清单、多形态/爆衣机制、预览脚本与骨架对照数据。

直接提取的原版皮肤贴图色彩更偏暖有肉色（`body00_d` 平均 RGB 约 `192/164/159`，社区配布 PMX 常被提亮发白至 `230/202/194`），**有条件直接提取时优先提取原版模型**。所有提取资产仅限个人离线自用，严禁外传。

## 1. 提取工具

位于 `tools/SnowExtract/`（基于 CUE4Parse + .NET SDK，脚本列表见 `tools/SnowExtract/README.txt`）。

- **推荐统一入口 `se.py`**：
  ```powershell
  python -I tools/SnowExtract/se.py list|export|json|raw "<正则>" [输出目录] [--mods]
  ```
  `se.py` 自动从 `tools/paths.py` 读取 `SNOW_PAKS`，并从本地 `tools/SnowExtract/aes_key.txt` 读取用户自备密钥（**绝不打印或上传密钥**）；`--mods` 指向 `Paks/mods` 下的第三方 mod pak。
- **底层 CLI**：`dotnet <SnowExtract.dll> list|export|json|raw <Paks目录> <正则> [输出] [--aes 0x...] [--game GAME_UE4_26] [--parse-game GAME_Snowbreak]`
  - `json`：将蓝图、骨架、数据表等 UAsset 完整属性导出为 JSON；
  - `raw`：原样导出非 uasset 文本文件（配置表 `.txt`、明文 `.lua` 等）。
- **加密与挂载参数**：
  - 本体 pak（v12）索引加密，用户需自行将合法获取的 AES 密钥保存在本地 `tools/SnowExtract/aes_key.txt`（本仓库不包含密钥，也不提供获取渠道）。
  - 第三方未加密 mod pak（v3/v11）无需 AES 密钥，但必须传 `--game GAME_UE4_26` 才能挂载，导出骨骼网格还需 `--parse-game GAME_Snowbreak`（否则报 `Skeletal mesh has no LODs`）。
  - 全量挂载数百个 pak 约需数分钟，但全量文件索引 `list "."` 仅需十几秒。
- 导出脸部网格时表情子对象输出 `SKIP` 属正常现象。

## 2. 资产目录、AppearID 与选脸规则

- **角色目录规律**：`Characters/Girl/girlNNNx_MM/`（`NNN` = 角色编号，`x` = 无字母/`a`/`b`/`c` 装甲系列，`MM` = 皮肤序号）。
  - `*_body01_skm` = 原版网格；`*_skm_a` = 和谐版（材质在 `Mat_a`，**不要使用**）。
- **皮肤名 → 模型目录的准确映射**：
  - 以配置表 `Settings/item/templates/card_skin.txt` 的 `AppearID` 列为准，格式 `7|<字母位><卡号>|<序号>`（例如 `700406` → `girl004_06`，`710705` → `girl007a_05`；卡号末位 1/2/3/4 依次对应无字母/`a`/`b`/`c`，`01` 为默认装）。
  - 不要盲信 `skinDDDLL` 的编号规律（实测多个皮肤存在编号与实际 `AppearID` 对调的情况）。辅助佐证可查 `Settings/language/cardskin.txt`、过场目录 `Cinematics/Manifestation/` 引用或 `Settings/activity/gacha/try/try_girl.txt` 的 Spine 路径；多语言译名见 `Settings/all_language/` 对应表（列序 `zh_CN/zh_TW/ja_JP/ko_KR/en_US/...`）。
- **正确选脸**：以预览头蓝图 `Blueprints/Character/Hero/<目录>/Head/BP_*_Head_Preview` 引用的网格为准。
  - 不带 `Preview` 的 Head 蓝图引用的是 `face02` 简化头（仅 1 根 RootBone），不可用；少数 Preview 蓝图组件引用 `body01`，直接忽略。
  - 注意少数角色的脸网格命名不以 `_skm` 结尾（如个别系列为 `*_face01_skin`）。

## 3. 身体 + 脸部配准与转 PMX

- **脸部独立挂接**：身体网格不含脸（脸自带 ~44 根骨骼与表情变形，与身体不共骨）。脸挂在身体骨架 `Bip001-Head` 下的 `socket_face01` 插槽：
  ```powershell
  python -I tools/SnowExtract/face_socket.py <身体.glb> <骨架.json>
  ```
  与原始配准误差约 `0.43 mm / 0.3°`。**不要猜测位置**：直接平移到头骨会明显偏高、下巴悬空；矩阵误写为转置会让整张脸向后仰（均实测踩过）。
- **缺失 `socket_face01` 的坑（额头穿刘海）**：
  - 部分角色的绝大多数皮肤骨架与蓝图内均没有 `socket_face01`（游戏运行时动态挂接），仅有某一个皮肤自带该插槽。若直接套用另一个皮肤的插槽矩阵，可能因头骨微调导致额头前倾穿出刘海或眼镜穿模；也不能仅凭颈部接缝距离判断矩阵好坏。
  - **正确规则**：骨架缺失插槽时，先借用同一角色其它皮肤的矩阵并**渲染额头特写核对**；若多套皮肤共用同一款头发网格但头位有偏差，可用带插槽皮肤的头发网格与目标皮肤头发做刚性 ICP 配准（仅允许绕左右轴俯仰 + 前后/上下平移以保持左右对称，实测可将中位误差从 ~10.7 mm 压到 ~2.7 mm），再用 Blender 渲染额头与眼镜特写复核。
- **4 节手指骨架（掌骨顺移）**：
  - 个别角色（如部分编号较新的角色或 c 系列变体）的 `Bip001` 手指为 **4 节**：掌骨 `FingerN`（距手腕仅 ~0.4 MMD 单位）+ `FingerN1/N2/N3`。若按常规 3 节映射，`FingerN` 会被当成 `指１`，导致 CharForge 把手掌拉大 ~2.5 倍、手指从掌心弯折。
  - `gltf2pmx.py` 的 `bip_for()` 已自动检测 `FingerN3` 并整体顺移一位（掌骨保留原名并入手腕，`N1/N2/N3` 映射为 `指１２３`，拇指不变）。旧工具导出的 PMX 如测得「手腕→各 `指１` 距离 < 0.6」（正常 `0.9 ~ 1.0`），需重新导出。
- **`gltf2pmx.py` 转换规范**：
  - 坐标变换 `PMX = (-z, y, -x) × 12.5`，**必须带一次左右手镜像**（glTF 右手、PMX 左手；漏镜像会导致左右骨骼反置、肩膀与胯被拧成扁横条）。导出后必查：**`左腕` 的 `x > 0`**。
  - 命令示例：
    ```powershell
    python -I tools/SnowExtract/gltf2pmx.py --out <dir>/char.pmx --texroot <导出根> --mesh 身体.glb --mesh 脸.glb --matrix <矩阵> --parent 頭
    ```
  - 常用选项：`--share <鞋等独立.glb>`（同骨架多网格复用骨骼合并）、`--uv1 "<材质名正则>"`（使用 `TEXCOORD_1`）、`--static "<glb>|..."`（刚性挂接静态特效网格，见 `cases/lv2_fx_bake.md`）。贴图导出为子目录（`x_d/x_d1.png`）时自动识别。
- **常见材质约定**：`body00` = 皮肤、`body01..04` = 服装（名称含 `body` 会被误判为 `skin`，一律手写 `kind`）、`hair01` = 头发、`face01` = 脸、`eye01` = 眼；法线为 `*_n.png`；`body02/03` 常复用 `body01` 贴图；`*_shadow`、`face01_2` 为半透明叠加层，通常 `exclude`；Masked 材质（阈值 0.33）不配 `alpha: "test"` 会有不透明毛边。

## 4. 新人物提取必查清单

1. **第三方外观/反和谐 mod pak 覆盖**：若游戏 `Paks/mods/` 下存在用户自装的未加密覆盖 pak（常见替换 `body00_d` 皮肤贴图及少量网格），导出后将同相对路径文件替换为 mod 版，原版备份至 `orig_censored/` 并写清单（`dorm_suits.py` 内有参考实现）。注意：若 mod pak 替换了整个身体网格，新网格引用的未和谐材质也须一并导出。如果游戏皮肤贴图画有遮挡物、同时要配社区未和谐 PMX，**不要整张换皮肤贴图**，而应按 `R - B > 25` 仅拟合肤色像素做逐通道线性调色（见 `cases/wedding.md`）。
2. **全部材质 JSON 检查（不只是头发）**：
   - `TwoSided: true` 的不透明材质 → 配置写 `"two_sided": true`（否则丝带/薄片单面被剔除）；
   - `UseUV1 = 1` 的材质 → 导出 PMX 时加 `--uv1 "<材质正则>"`（**不仅头发，部分服装 `body01` 也会设 `UseUV1=1`**；批量导出的旧 PMX 须检查 `convert_log.txt` 命令行确认是否带了 `--uv1`）；
   - `BlendMode`：0 不透明 / 1 遮罩（考虑 `alpha: "test"`）/ 2 半透明（用 `mat_alpha.py` 评估是否 `alpha: "blend"`）。
3. **扭转骨映射检查**：确认 `Twist`/`Thigh` 骨骼未意外挂在 `上半身` 下。部分角色把 `Bip001-*ThighTwist` 挂在 `上半身` 下，回退到 `pelvis` 会导致大腿上段及腿部挂件不随腿动。`charforge.py body_explicit_map()` 已显式映射 `Bip001-[LR]ThighTwist[12]`、`Bone_Thigh_[lr]0N` → `j_hip_*`，以及 `Bip001-*-ForeTwist*`（注意连字符）、`Bone_Forearm_*_0N` → `j_wristtwist_*`。其中位于肘上方的 `Bone_Forearm_*_01` 由 `joint_fix` 按空间位置纠正。
4. **腿部权重检查**：运行 `charforge.py info` 确认 `legs` 列不为 0。
5. **特效材质检查**：`diffuse=None, blend=2`（`lv2_prop*`、`lv2_fx*`）默认 `exclude`，需要发光则走 `fxbake.py`（`cases/lv2_fx_bake.md`）。
6. **身外粒子特效网格**：头饰/尾饰可能是 Niagara 网格粒子，查 `Game/Content/Effects/Girl/<girlNNN>/`。
7. **脸部挂点核对**：缺失 `socket_face01` 时务必渲染额头与侧面特写。
8. **脚底高度**：在 CharPose 静止姿测量 `j_ankle`/`j_ball` 主权重顶点最低 `y`（原版 `−0.12` 英寸），偏差明显时设 `foot_lift`（常见高跟入地 `−1.1 ~ −3.2` 英寸）。
9. **爆衣/多形态网格**：按第 6 节查数据表，不要只搜单一目录。

## 5. 本地批量提取脚本与目录约定

批量提取脚本都在 `tools/SnowExtract/`，产物输出到用户本地 `<BO2_MATERIAL>` 或 `tools/CharForge/sources/`（均不提交仓库）：

| 脚本 | 用途 | 资产结构要点 |
|---|---|---|
| `dorm_extract.py` / `dorm_suits.py` | 提取宿舍日常装与扩展换装（按摩/浴巾 `suit60`/泳装/街机等） | 宿舍 NPC 蓝图 `Blueprints/House/Character/npcNNN/BP_HouseNpcN` 常由身体 + **独立鞋网格 `shoe01`（用 `--share` 合并）** + 脸三部分组成；部分角色另有 `body02_skm` 变体；小贴花材质 `girl_iconmask01/02` 按需 `exclude` |
| `card_extract.py` | 批量提取默认战斗装（含部分 lv2） | 遍历各角色基础目录 `body01` + `face01`，输出 `summary.csv` 与总览图 |
| `skin_extract.py` | 批量提取皮肤外观（含 lv2） | 结合 `AppearID` 生成名称映射表，导出各皮肤 PMX（注意复查 `UseUV1` 与 4 节手指） |
| 手动导出 lv3 / 爆衣 | 少数含 `_LV3` 后缀或换装网格的角色 | 见第 6 节 |

## 6. 多形态 / 开大换装（爆衣）机制

游戏内换装并非材质切换或变形动画，而是**整套身体骨骼网格替换**：
- 数据表：`Blueprints/Character/Hero/Anim/NoRef/DT_MeshReplaceConfig`（行 ID = 皮肤 `AppearID`），目标网格列为 `CharacterReplaceMesh_Body`（和谐版列为 `CharacterReplaceMesh_Body_AllAges`，`Head` 列为空）。
- 运行时脚本：`Script/Ability/Magics/ReplaceMesh(_Player).lua` 调用 `Client_SetTempSkeletalMesh`。总表 `Blueprints/Character/CharacterSkinTemplate` 的 `bMultipleForms` 标记多形态皮肤。
- **目标网格路径并不唯一**：
  - 高阶成年形态（lv2）通常在 `Characters/Girl/<目录>/<目录>_lv2_body01_skm`；
  - 换装/爆衣网格有的在 `Characters/Titan/<titanNNN_MM>/`，但**也有角色放在 `Props/Girl/<girlNNN*_prop02>/`**（甚至个别资源文件名存在官方拼写错误如 `porp02`）。
  - **规则：找换装/爆衣网格一律先查 `DT_MeshReplaceConfig`，切勿只搜 `Characters/Titan/`。**
- 换装目录通常不含脸部网格，复用原皮肤的 `face01` 及对应原身体骨架的 `socket_face01` 矩阵；多套皮肤共用同一换装网格时，只需导出一个共享 PMX。

## 7. 批量预览图脚本与缓存坑

```powershell
python -I tools/SnowExtract/girl_preview.py [NNN ...] [--out DIR] [--burst DIR]
```
内部调用 `render_pmx.py`（Blender EEVEE，单视图 1600 px，支持多进程），自动分组展示默认装、皮肤、换装/爆衣与宿舍装。
- **缓存坑**：脚本只检查缓存图片文件是否存在，**不会校验 PMX 修改时间**。重新导出或修正脸部矩阵/UV1 后，必须手动删除或移走对应的旧 `*_front.png` / `*_back.png` 缓存再重跑。
- 无贴图 VFX 材质（`lv2_prop*`/`lv2_fx*`）默认渲染为纯色块；给 `render_pmx.py` 第 3 参数传入 CharForge 配置 JSON 可隐藏 `exclude` 材质并按自发光渲染 `unlit` 材质（检查色彩时用 `glow: 1`）。
- 预览统一用 Blender，PIL 版 `pmxsheet.py`/`matsheet.py` 仅用于逐材质编号排查。

## 8. 游戏骨架与 BO2 原版对比数据

工具在 `tools/CharForge/research/skelcmp/`（可针对本地提取资产重新统计）。在 `scale = 3.2` 下对比 BO2 原版 SEAL 骨架：

| 部位 | BO2 原版 SEAL（英寸） | Snowbreak女性角色典型倍率 | 备注 |
|---|---|---|---|
| 肩宽（左右肩关节） | `15.45` | `0.50 ~ 0.69×`（约 `7.7 ~ 10.5"`） | 不可改肩骨，靠 `skeleton.shoulder` 改网格 |
| 手臂总长 | `21.93` | `0.74 ~ 0.85×` | 保持原版骨长，避免持枪/换弹抓空 |
| 躯干（骨盆→颈） | `23.32` | `0.72 ~ 0.85×` | 配合 `skeleton.spine` + `neck` |
| 腿长 | 原版基准 | `0.91 ~ 1.04×` | 基本接近原版 |

**共骨架规律**：游戏中多个角色共用同一套基础身体骨架，仅头高略有差异：
- 小体型骨架组：肩宽约 `7.69"`（常需考虑原比例 `skeleton` 五项全 1 + `legs: 1`）；
- 中等体型骨架组：肩宽约 `8.97"`；
- 高挑体型骨架组：肩宽约 `9.59"`；
- 同组角色之间的 `skeleton` 比例参数可直接互相参考；高阶成年形态（lv2）有的与本体完全同骨，有的身高 +9%、肩宽 +20%、腿长 +11%，需单独测量后再定配置。
