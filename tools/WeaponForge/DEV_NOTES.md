# WeaponForge 开发笔记

给维护和二次开发代码的人看的内部机制说明。用户用法见 [`README.md`](README.md) 与 [`使用说明.txt`](使用说明.txt)。历史变更记录见 [`docs/CHANGELOG.md`](../../docs/CHANGELOG.md)。
状态标记：已定稿 = 实机测试正常；未实测 = 只做过离线验证。

## 0. 概览

- 启动 `启动修改器.bat`（Python 3.10 + tkinter，标准库 + Pillow）；自测 `python forge_core.py --selftest`。
- 界面两页：「武器数值」+「模组管理」。产物 = `<BO2_GAME>\storage\t6\mods\mp_weaponforge\`（`mod.ff` + `mod.iwd` + `mod.json` + 合并后的 `.sabl`）。
- 模块：`forge_core.py`（构建主流程、全局脚本模板）、`forge_data.py`、`modpack.py`（外部 mod 资产合并）、`modpreview.py`、`cardpack.py`、`scopepack.py`、`collection.py` + `collections.json`、`dualmag.py`、`dwcompat.py`、`dwvariant.py`、`lite_strip.py` + `build_lite.py`（纯武器轻量化合集）、`WeaponForge.pyw`（界面）。人物/动作合并分别在 `tools/CharForge/charpack.py`、`tools/AnimForge/`。
- 配置：`profile.json`（键：`weapons`、`pack_mode`、`dual_sync`、`unlimited_sprint`、`scav_gl_ammo`、`scav_drop_explosive`、`fast_mag_ext_clip`、`dw_attach_compat`、`dw_attach_variant`、`merge_mods`、`characters`、`animpacks`、`card`、`emblem`、`scope_ring`）。公开仓库随附的 `profile.json` 为空白模板，用户按需勾选本地已构建的 mod / 人物 / 动作包。

## 1. 数据与构建流水线

- 武器在 `zone\all\common_mp.ff`（172 weapon、502 attachmentunique、48 attachment），导出为纯文本 `WEAPONFILE\键\值\…`（每把约 1028 字段），读写用 latin-1 可逐字节往返。原版导出缓存在 `vanilla\`（首次启动约 1 分钟）。
- `forge_core.build`：
  - Linker 必须同时 `--load patch_mp.ff` 和 `--load common_mp.ff`（`defaultattachment` 本体在 `patch_mp`）。
  - 武器依赖的 `accuracy\aivsai\*.accu` 等子资源要复制进 `raw\`。
  - 找不到的资源以 `类型,,名字` 登记为外部引用并重试；结果缓存 `ref_cache.txt`。
  - zone 里固定放 `rawfile,weaponforge/info.txt`，保证只开全局选项时也能构建。
  - 精简打包（模型/动画/贴图/材质全改为引用）已实测可用，全部枪械约 100 KB；完整打包约 17 MB（含大量合并资产时 `mod.ff` 可达数十 MB、`mod.iwd` 可达数百 MB）。**合并进来的资产名进 `own` 集合，不会被改成引用。**
  - 构建中间件在 `build\`（可重建）；`build\*.json`、`vanilla\`、`ref_cache.txt` 保留。
- 必须使用 **OAT 0.34.1+**（0.34.0 会把 `au_*_none` 的 `soundOverrides`/`effectOverrides` 写为 `0` 导致消音器等失效，通过 `tools/paths.py` 的 `OAT_341` 解析）。

## 2. 武器字段规则

- **双持手枪**由两个资源组成：`xxx_dw_mp`（右手，`DualWieldWeapon=xxx_lh_mp`）和 `xxx_lh_mp`（左手，`inventoryType=dwlefthand`，原版伤害是通用模板值）。改动**只从右手同步到左手**；伤害+距离、部位倍率各按整组复制；左手的手动修改优先。（`dual_sync`）
- `attachmentunique` 也带一套部位倍率（多为模板值），游戏是否使用未确认；默认不同步，界面有实验性开关。
- 「最大/初始备弹」在 `ammoCountClipRelative=1` 的武器上按**弹匣数**计；`ammoCountClipRelative=0`（如 `gl_*_mp` 下挂榴弹）单位是「发」，且 `startAmmo` 是**总弹数**（2 = 枪膛 1 + 备弹 1），`maxAmmo` 是备弹上限。
- 无限耐力：安装时写 `storage\t6\scripts\mp\weaponforge_sprint.gsc`，出生时发原版技能 `specialty_unlimitedsprint`（One in the Chamber 同款），每 0.5 s 补一次；仅 `fs_game` 含 `mp_weaponforge` 时生效。**不要用 `player_sprintUnlimited` dvar。**

## 3. 食腐鸟（profile `scav_gl_ammo` / `scav_drop_explosive`，已定稿：2026-11-14 实测补弹和爆炸掉包都生效）

- 补下挂榴弹：原版 `_weapons::scavenger_think`（`_weapons.gsc:1791`）只补手雷/装备/主武器，`gl_*_mp`（9 把，`inventoryType=altmode`）在 `getweaponslist(1)` 里但没有 case，永远不补。做法 = 武器资产把 9 把 `gl_*_mp` 的 `maxAmmo` 1→3、`startAmmo` 2→3（出生 1+2；只改 `maxAmmo` 出生仍 1+1）+ 替换 `scavenger_think` 加 `gl_` 分支每包 +1。
- 爆炸击杀掉包：卡在 `_globallogic_player.gsc:1913` 的死因白名单（排除 `MOD_GRENADE/_SPLASH`、`MOD_EXPLOSIVE/_SPLASH`、`MOD_PROJECTILE_SPLASH`）。替换 `_weapons::dropweaponfordeath`（唯一调用点 `_globallogic_player.gsc:1918`，参数带 `sweapon`/`smeansofdeath`，已过滤自杀/队友杀）：开头补一次 `dropscavengerfordeath`，其余照抄原函数（93 行整段复制）。
- 两个替换都写在 `forge_core.py` 的 `SCAV_SCRIPT` 模板 → 安装时生成 `storage\t6\scripts\mp\scav_tweak.gsc`。`replacefunc` 后原函数不能回调，跨文件调用改全路径（`loadout_get_offhand_weapon`、`shoulddroplimitedweapon`、`droplimitedweapon`、`watchpickup`、`deletepickupafterawhile`、`_weapon_utils::ishackweapon`）。
- 弹药包存在时间做不了：`dropscavengeritem` 是引擎内建（`t6mp.exe` 0x823ED0），无计时器，WeaponDef 无生存时间字段；唯一旋钮 `avoidDropCleanup`（整个 common_mp 只有 riotshield = 1），未采用。
- **坑**：`getdvarfloatdefault`/`getdvarintdefault` 是 GSC 函数不是内建，别的文件裸调用进图报 `Unresolved external`；`scav_tweak.gsc` 内联成 `wf_scav_clip_multiplier()`（只调 `getdvar`）。

## 4. 模组页（2026-11-12 起统一列表 + 右侧说明栏，未实测）

- 顺序：`mp_weaponforge` 本身 → 人物合集 → 单个人物包 → 动作包 → MW3 武器合集 → 其他已装独立 mod（含「名片」「徽章」行、外部 mod 资产合并行）。
- 「开关」列单击切换（空格也行），开 = 下次「安装到游戏」合并进 `mp_weaponforge`（profile `characters` / `animpacks` / `merge_mods` / `card` / `emblem`）；独立 mod 没有开关（游戏一次只加载一个）。
- **人物合集（母 mod）= `tools/CharForge/installed.json` 里带 ≥2 个人物的已装 mod**（`mp_weaponforge` 除外；一个人物只挂在按名字排序的第一个合集下）。父行开关批量开/关子项，部分开显示「⬓ 部分 k/n」+ 黄底，全开绿底；开关不影响合集 mod 本身。冲突检查同 `charpack.slots`，批量开时一次列出全部冲突再问一次。人物自己的 `mp_<名字>` 不单列，显示在人物行的「游戏里」列。
- 逻辑在 `tools/CharForge/charpack.py`（`scan_mods`、`install_standalone`、`remove_mod_files`、`FACTION_MAPS`）；`charforge.py install/uninstall` 走同一套。「从游戏移除」只删 `mod.ff`/`mod.iwd`/`mod.json`。
- 预览与点击放大（2026-11-29）：侧边栏 `_side()` 的缩略图支持鼠标悬停手形并点击弹出 `Toplevel`（PIL `ImageTk`，超大图等比缩至屏幕 85% 以内，点击图片或按 `Esc` 关闭），人物 / 动作包 / 模组 / 名片 / 徽章共用；人物预览由 `tools/CharForge/blender_preview.py`（调用 `tools/SnowExtract/render_pmx.py` 传入人物配置）生成 `work\<名>\preview_blender.png`，`charpack.preview_path()` 优先返回它、缺失再回退 `preview.png`。
- 界面自测：把 `core.save_profile` 换成空函数后驱动 App 并截图（不改 `profile.json`）。Tk 的 ☑☐⬓ 是全尺寸字形，◩▣◐ 会缩成小方块。

## 5. 外部 mod 资产合并（`modpack.py`，profile `merge_mods`，离线验证 + 合集/MW3 枪实测在用）

游戏一次只加载一个 mod，「皮肤 mod + 武器改动」只能合并。
- 构建时 `OAT Unlinker --image-format IWI --model-format GLTF` 把该 mod 的 `mod.ff` 解包到 `build\_merge_src\<mod>\`，只把**自建资产行**（`type,name`）当 zone 行，`type,,name`（引用）原样保留——否则 Linker 会打出无像素的同名贴图，把 `weapon_camo_neutral` 这类全局贴图搞黑（QxsqDM 踩过同一个坑）。
- 解包树拷进 `build\raw\`（Linker 的 `?base?/raw` 搜索路径），有贴图时必须 `>iwd,mod`（像素进 `mod.iwd`）。同名文件冲突保留先合并的；同名 zone 行冲突以 WeaponForge 自己的改动为准。
- 候选过滤：含人物 / 动作包的已装 mod 不出现在这一栏（走 CharForge / AnimForge 合并路径，那里有阵营与动画轨道冲突检查；直接解包并 ff 会绕过）。合集 mod（`mp_mw3_rifles`）本身不能作候选（避免和子项重复）。
- 往返验证：`mp_qxsq_dm` 解包→重链的资产清单与原 ff 零差异，xmodel 回读 76398 / 72420 顶点、6 个材质不变（gltf 有 1~9 字节序列化差异）；合并进 `mp_weaponforge` 后 16 张贴图与原 `mod.iwd` 逐字节一致，完整/精简都能链接。
- **武器 mod 合并补齐**（普通同名拷贝会丢三样）：
  1. `mp/statstable.csv` 按第一列 key、以原版 `patch_mp` 表为基线三方合并（缓存 `vanilla\mp\statstable.csv`；ACR 填原版预留的第 33 行，两个武器 mod 各占一行；同一行双方都改则后合并者优先）；
  2. `english/localizedstrings/mod.str` 按 REFERENCE 块合并（两个 mod 都带 `localize,mod` 时文本都保留，同名覆盖）；
  3. soundbank 的 `<bank>.sabl` 不在 `mod.ff` 里，Linker 产出后 `install` 复制到 mod 根目录 + `sound\`，卸载/重装清旧文件——不做这步合并后的枪没声音。**2026-11-22 修复 32 个 `sound` 资产池上限（实测通过）**：BO2 引擎同时加载的 soundbank 上限为 32；`modpack.prepare` 现自动调 `merge_soundbanks()` 把多个单一 `.aliases.csv` 音效库（如 24 个 MW3 武器库，共 256 条 alias）合并成单个 `mpl_merged.all.sabl`，无论合入多少把武器都只占 1 个 `sound` 槽位。**合集再合并的坑（2026-11-25 修）**：每个合集的库都叫 `mpl_merged.all`，两个合集一起合并时同名 `.aliases.csv` 以前被当成冲突、只留第一个 → 后者全部哑火；现在 `_copy_tree` 调 `merge_aliases()` 按 alias 名逐条合并（后者优先）。
  实测：ACR+黑金 4.8 s → `mod.ff` 360 KB / `mod.iwd` 2.4 MB / `sabl` 1.28 MB；ACR+MW3 MP7 → 519.6 KB / 4.6 MB / 2 个 bank，statstable 第 20、33 行并存；24 把 MW3 全合并进 `mp_weaponforge` → `mpl_merged.all.sabl` 29.9 MB、游戏内正常加载不爆池。
- **识别与预览（`modpreview.py`，未实测）**：按 `mod.iwd` 里的菜单图分类：`menu_mp_weapons_*` → 「武器 mod」、`menu_camo_*` → 「迷彩 mod」，其余「外部 mod」；右侧说明栏显示预览（ACR `menu_mp_weapons_acr_big` 512×256、黑金 `menu_camo_mtx_mil` 256×128）。IWI 直接从 iwd zip 解（DXT1 fmt 0x0B / DXT5 fmt 0x0D、64 字节头、魔数 `IWi`），缓存 `preview\<mod>\`（按 `mod.ff`/`mod.iwd` 大小 + 修改时间失效）。19 个候选冷扫 0.60 s、热扫 0.03 s；没带 `menu_camo_*` 的迷彩（gold115、ivoryPap）不显示预览。

### MW3 武器合集（`collection.py` + `collections.json`）
- `collections.json` 含八大合集：`mp_mw3_rifles`（10 把步枪）、`mp_mw3_smgs`（6 把冲锋枪）、`mp_mw3_lmgs`（5 把轻机枪）、`mp_mw3_snipers`（6 把狙击枪）、`mp_mw3_shotguns`（6 把霰弹枪）、`mp_mw3_mpistols`（4 把自动手枪，含双持）、`mp_mw3_pistols`（6 把手枪）、`mp_mw3_launchers`（6 把发射器）。`python -I collection.py build <合集> --install [--only ...]` 用 `modpack.prepare` 把 children 合成独立 mod（statstable 三方合并、localize 合并、soundbank 自动合成为单库 `mpl_merged.all.sabl`），装到 `storage\t6\mods\<合集>`。**单枪 mod 重建后要重新跑一次合集构建**（WF 合集行的「重新构建并安装」按钮）。
- 模组页：仅当某合集在 `mods\` 里确实存在未归属人物的单枪子 mod（记录于 `active_colls`）时，才生成父条目（kind `wgroup`，类型「武器合集」）并挂接子单枪；已删除单枪目录、仅保留合集版的条目不再被跳过，直接以普通 `modmerge`（「资产合并」）行显示。父开关批量，开 = 下次安装合并进 `mp_weaponforge`。
- **迷彩合并修复（2026-11-23）**：
  - `modpack.py` 新增 `propagate_custom_camos()`：把合并进来的自定义迷彩槽位（4 黑金 / 6 蓝白 / 9 白金 / 13 红白）同步写入 MW3 自定义枪的 `camo_mw3_*` / `camo_mp5mw3`（含狙击镜），避免自定义迷彩在合并包里漏到 MW3 枪上。
  - 过滤 `refs` 中与 `own` 同名的外部引用：避免后合并的 mod 带的 `camo,,camo_hk416` 等引用行覆写前面已自建的 18 个原版/瞄具 camo 资产（从 35 恢复至 53 自有 / 0 外部引用）。
- **`mod.json` 描述长度坑（2026-11-23 实测确认）**：`forge_core.py` 原本把大量子 mod 名重复拼进 `description`（超过 1,700 字符），会撑爆 BO2 模组加载确认弹窗布局导致对话框 UI 消失；现已截短至 < 120 字符。
- 枪的移植细节见 [`skills/bo2-mw3-weapon-port/SKILL.md`](../../skills/bo2-mw3-weapon-port/SKILL.md)。

### 武器 / 配件静态上限与纯武器轻量化合集（`lite_strip.py` + `build_lite.py`，2026-11-24 实测通过）
- **问题根因（2026-11-23 定位）**：
  - **2026-11-25 更正（见 [`tools/WeaponLimit/README.md`](../WeaponLimit/README.md) 与 [`docs/limits.md`](../../docs/limits.md)）**：`pool[48]` 是 `scriptparsetree`，`attachmentunique` 是 `pool[30]`（原版 2048）；真正的限制是 8 位武器序号（≤256）和 3 张无边界检查的 `[256]` 去重表（弹匣表 `0x0324A958` 越界踩迷彩计数）。下面几条里的「attachmentunique 1024」是旧的误判，保留作历史记录。
  - `t6mp.exe` 池表（`0x00D4AFD0`）中 `pool[25]`（`weapon`）上限为 **`256`**；原版 MP 常驻基线（`common_mp + patch_mp + common_patch_mp + 地图` 并集）已占 **`176 weapon` / `520 attachmentunique`**，留给 mod 的净余量仅 **80 weapon**。
  - 当大量武器全量合并进 `mp_weaponforge` 后，总数超过 256：
  - Plutonium 虽然在加载层扩过 XAsset 池（因此不报 `Exceeded limit`），但游戏内**伴随的静态数组仍按 256 写死**，越界后会静默踩穿相邻的 `weaponOptions` 内存：
    1. `UIExpression.GetWeaponOptionImage(nil, 45/47)` 返回 `nil` → `ui/t6/classpreview.lua:175` 报 `LUI_ERROR`（已在 `scripts/ui_mp/t6/hud/class.lua` 加 nil 保护），选枪预览出现**棋盘格**；
    2. **局内所有武器（原版枪 + mod 枪）的迷彩全部失效**。
  - 8 位 `weapon` 索引深度耦合在网络结构、位域与静态表里，不适合直接扩过 256；正确解法是把武器总数控制在 **≤ 256** 内，而 256 弹匣去重表越界可通过 [`plugins/PoolExpand`](../../plugins/PoolExpand/r5369_plugin/README.md)（仅限离线 / LAN）扩展。
- **轻量化方案（`mp_mw3_weapons_lite`）**：
  - `lite_strip.py` + `build_lite.py` 合并全部纯 MW3 武器 mod（不含人物 / 名片 / 徽章 / 迷彩 / 原版枪数值 / 双弹匣 / 10x 握把 / 瞄具圈；重置 `camo_mp5mw3` 槽 9 为原版 `zmb_dlc2` 不夹带白金迷彩）。
  - 剔除所有 `Full Auto` 武器的选择开火（`sf_*`，删 14 把；保留点射/半自动的 `sf_mw3_{m16,type95,mk14}_mp`）与全部武器的混合瞄具（`dualoptic_*`，删 16 把），共释放 **30 个 `weapon`、44 个 `attachmentunique`**。
  - 42 武器阶段实测占用：**`weapon` 228 / 256（余 28）**、**`attachmentunique` 992 / 2048**、`camo` 5 自有 / 18 引用、`stringtable` 仅 `mp/statstable.csv`、`mpl_merged.all.sabl` 40 库 / 425 条 alias（`mod.ff` 11.14 MB、`mod.iwd` 116.43 MB）。
  - 用法：在 WeaponForge 模组页取消勾选所有单独武器 mod，改为勾选 `mp_mw3_weapons_lite` + 人物 + 独立迷彩再安装。**2026-11-24 实测通过。**

### 5.1 地图 mod 的合并（2026-12-05，`forge_core._install_map_zones`）
- 自定义地图 mod（例如 `mp_shipment`：`mod.ff` = 调色 `.vision` rawfile + 迷你地图 / 加载画面材质，另有 `<地图>.ff` 和 `mod.iwd` 世界贴图）不能和 `mp_weaponforge` 同时加载。`merge_mods` 加入地图 mod 后：`mod.ff` 里的资产照常合并（2 贴图、2 材质、2 rawfile、1 techniqueset）；`install()` 把合并 mod 目录里除 `mod.ff` 以外的 `*.ff`（地图 zone）复制到 `mp_weaponforge` 目录，并把该 mod 的 `mod.iwd` 里合并结果缺的贴图追加进已安装的 `mod.iwd`（地图贴图只被地图 zone 引用，Linker 不会写出）；复制的文件名记在 `wf_mapzones.json`，卸载 / 重装时按清单删除。
- 无界面安装：`py -3.11 -X utf8 -I rebuild_cli.py`（需要有 PIL 的 Python；输出重定向时要 `-X utf8`，否则日志里的警告符号会让 GBK 崩溃）。顺序与界面「安装到游戏」一致。
- 2026-12-05 实测（离线）：`mod.iwd` 追加 186 个贴图（共 188 个地图贴图，缺失 0），已装 `mod.ff` 含 `vision/mp_shipment.vision`、`compass_map_mp_shipment`、`loadscreen_mp_shipment`；进游戏联调待实测。
- 地图 zone 以后若重建，需要重装 WeaponForge（或手动覆盖 `mp_weaponforge\<地图>.ff`）才会带进合并版。

## 6. 名片 / 徽章（`cardpack.py`，profile `card` / `emblem`）

机制（测试件 `tools/CardTest`，细节见其 README）：
- 名片 = 徽章背景：`patch_mp.ff` 的 `mp/emblemsorbackings.csv`（575 个 background 行）→ 材质 `em_bg_*`/`emblem_bg_*`（256×64，UI 材质，`mipMap disabled`）。**Hexed = `emblem_bg_default`**（默认名片，在 `code_post_gfx_mp.ff`，DXT1）；人多时局内播报/击杀回放里自己的名片会退回 Hexed，所以替换 Hexed 能让这些地方也显示自定义图片（详见 `tools/CallingCard/` 逆向研究）。
- 实测（`mp_cardtest`，已定稿）：`mod.ff` 同名 image + material `emblem_bg_default` 能覆盖 `code_post_gfx_mp` 原版，512×128 DXT1 放 `mod.iwd` 正常显示；左右镜像版也实测正常。
- 徽章图标在 csv `icon` 行（261 个），**没有材质**，引擎按名字直接画图片 `em_*`（`code_post_gfx_mp.ff`，techset `trivial_emblem_*`）。原版图标 128×128 无压缩 RGBA、无 mip，形状遮罩在 R=G=B，**alpha 全 0**，颜色来自图层颜色 → **一个图层只能单色，多色图一律拆遮罩图层**（`em_circle02_full` 全彩 RGBA 实验：透明有效、颜色无效）。编辑器里用「复制图层」保持位置再换图标、换颜色。
- **徽章规则（2026-11-12）：原版徽章编辑器允许 32 层；做徽章 mod 优先替换「GEAR」分类图标**（WF 默认 GEAR、最多 32 色）。

WeaponForge 合并安装：
- profile `card` = `{on, image, mirror, valign, size, source}`（图片按 4:1 铺满裁剪成 512×128 DXT1，材质模板 `cards\_template\emblem_bg_default.json`）；`emblem` = `{on, image, colors, slots, layer_colors, source}`（不透明像素分色，k-means；第 1 层 = 图片 alpha 轮廓、最多的颜色，其余按面积）。图片存 `tools/WeaponForge/cards/`，`cards/installed.json` 记已装的 `mp_weaponforge` 带没带。zone 行放在人物之前；有名片/徽章时也加 `>iwd,mod`，`install` 只要构建产出 `mod.iwd` 就复制。
- **图标选择器 5 页 ↔ csv 分类**（只按名字对应，Lua 里是数字 FilterId，无直接证据）：EMBLEMS = `icon`（挑战奖励 `EM_CH_*`）、TYPE = `alphanumeric`、**GEAR = `weapon`**（`em_weapon_*`，39 行，解锁列 0）、RANKS = `ranks`、TOOLS = `symbol`。`em_weapon_*` 与 symbol 图标格式完全一样（dds 头逐字节相同）；`em_weapon_peacekeeper`（DLC，不在 `code_post_gfx_mp`）、`em_weapon_m32`（csv 无行）不用 → 38 个槽。`cardpack.SLOT_SETS = {gear, symbol}`，颜色数上限 `min(32, 槽数)`（`MAX_LAYERS` 32 = `emblemcategoriesorlayers.csv` 的 32 行 layer）。symbol 槽依次 `em_square_full`、`em_circle_full`、`em_heart_full`、`em_circle02_full`、`em_diamond_cards_full`、`em_rectangle01_full`。分色最近色用按不同颜色缓存的精确计算（PIL palette quantize 是近似的，约 0.1% 像素分错）：32 色 512² 约 3 s。**GEAR 页里这些图标是否真显示成遮罩、是否不用解锁，未进游戏确认**（`mp_cardtest` 原图用 symbol 三层，游戏里已验证）。
- **mp_cardtest 父行**：模组页里「名片」「徽章」两行挪到父条目「mp_cardtest（名片 + 徽章）」下，用法同人物合集（父开关批量、`⬓ 部分 1/2`），`mp_cardtest` 不再单列。没选图片时开开关 → `cardpack.cardtest_cfg()` 会尝试从 `tools/CardTest` 导入 `card_512.png` / `emblem_source.webp`（若不存在则提示自选图片），徽章写 `layer_colors`（按顺序做第 1~3 层，跳过 k-means 和按面积排序）；重新选图或改颜色数会去掉 `layer_colors`。
- 离线验证：名片 iwi 与已实测的 `CardTest` 逐字节一致；三个徽章遮罩 iwi 头相同、像素平均差 ≤2.2/255；gear 8 色构建出 8 个 `em_weapon_*` iwi，大小同原版。**整体合并版未实测。**

## 7. 狙击镜细圆框（`scopepack.py`，profile `scope_ring`，未实测）

- 机制：武器文件 `adsOverlayShader` / `adsOverlayWidth` / `adsOverlayHeight`（虚拟 640×480，480 = 屏幕高度）+ 当前镜片的 `attachmentunique` 里的 `adsOverlayShader`。原版四把狙击（dsr50/ballista/svu/as50=XPR-50）材质 `scope_overlay_<x>`（`patch_mp` 里，图片 `scope_overlay_<x>_1024` 1024×1024）：圆外不透明黑、圆内透明 + 十字线，圆半径约占高度 82%。可变倍率 `scope_overlay_vzoom`、红外 `scope_overlay_envg_ir`（预乘 alpha，`srcBlendRgb one`）与别的武器（LMG、弩）共用，所以**不改原材质，新建**。
- 实现：`scope_ring = {on, size 0.98, thick 0.006}`（界面「狙击镜细圆框」）：给四把枪 + 40 个 `attachmentunique` 指向新材质 `scope_ring_{dsr50,ballista,svu,xpr50,vzoom,envg_ir}`，图 3840×960 DXT5（`mod.iwd`），原图缩放到圆直径 = 0.98 屏高，加 6 像素细黑圈，圈外全透明；武器遮罩尺寸改 1920×480 盖住超宽屏。原图素材需用户自行从 `patch_mp.ff` / `common_mp.ff` 导出至 `scope\images\`。离线构建通过（`mod.ff` 13 KB + `mod.iwd` 2.2 MB，回读字段正确）。
- **Zoom（可变倍率）镜扩展（2026-11-21，离线构建通过，未实测）**：Zoom 镜在狙击枪上用 `vzoom`（已覆盖），但在机枪（HAMR / LSAT / MK48 / QBB95）上用 **`scope_overlay_specter`**（带测距分划的圆框），十字弩用 `vzoom`；这些武器自己的 `adsOverlayShader` 为空，镜片图全在各自 `attachmentunique` 里。`scopepack.py` 新增 `ZOOM_HOSTS`（hamr/lsat/mk48/qbb95/crossbow）和 `specter` 材质（`scope\materials\scope_overlay_specter.json` = vzoom 那份只换图片名，原版几个材质 json 彼此只差图片名；底图 `scope\images\scope_overlay_specter_1024.dds`）。这些武器只把 `adsOverlayWidth/Height` 改成 1920×480，并把它们**所有**带镜片的 au（含 IR 红外、`ir+vzoom`）指向新材质——**必须连 IR 一起改，否则 1920×480 的矩形会把原版方图横向拉伸 4 倍**。共 55 个 au / 7 套材质；离线构建通过（`scope_ring_specter` 已在 zone 里）。
- **未确认**：屏幕两侧黑边是引擎涂的还是图片本身；非方形遮罩尺寸引擎是否接受；红外镜片的圆框效果。**安装前必须完全关闭游戏。**

## 8. 双持与 6 种配件同装（`dwcompat.py`，profile `dw_attach_compat`，默认关；正式方案 `dwvariant.py`，profile `dw_attach_variant`，默认关；2026-11-27 实测原版 + MW3 手枪均生效）

- **配件槽（2026-11-27 确认）**：多人副武器默认只有 1 个配件槽，双持本身占掉它；要「双持 + 1 个配件」必须带通配符「副武器枪手」（2 槽）。所以实际能出现的组合只有双持 + 1 个配件。
- **表机制**：`patch_mp.ff` 的 `mp/attachmenttable.csv` 第 4 行 `dw`（槽位 `bottom`）第 11 列兼容清单原版为空，6 个目标配件（`fmj`、`steadyaim`（即镭射 Laser Sight，icon `cac_mods_laser`）、`extbarrel`、`silencer`、`dualclip`、`extclip`）第 11 列也不含 `dw`。`t6mp.exe` 的 `Lua_AreAttachmentsCompatible`（`0x00974010` → `0x00487730`）及配装校验（`0x004f7d80`、`0x0084e430`）对第 11 列做**双向检查**；`dwcompat._edit_rows` 在 `dw` 行加入 6 个配件并在 6 行各自加入 `dw`。`dwcompat.enabled(profile)` 在 `dw_attach_compat` 为开 **或** `dw_attach_variant` 为开时均返回 `True`（默认两者皆关）。
- **与 `dualmag.py` 共存**：`dualmag._edit_rows` 已改为按匹配行数计数（幂等），`forge_core.build` 改为收集所有启用的编辑器依次作用在同一份 `mp/attachmenttable.csv`（支持 merged mod 自带该表），只写一次 `stringtable,mp/attachmenttable.csv`。
- **CAC / statstable / Lua**：原版手枪（`patch_mp` `mp/statstable.csv` 第 2~6 行）和 MW3 手枪/自动手枪（`mp_mw3_pistols` 第 108~113 行、`mp_mw3_mpistols` 第 100~103 行、`mp_mw3_weapons_lite`）第 8 列均已含 `dw` 与对应配件（`silencer_shotgun`/`extclip_b23r`/`extclip_sig`/`dualclip_judge` 通过 attachment 资产映射到规范名；`judge` 不支持 `extclip`）。`patch_mp` Lua（`attachmentgridbutton.lua`、`cacutility.lua`）与 `scripts/ui_mp/t6/menus/checkclasses.lua` 均无额外的 `dw` 专属排斥逻辑。
- **仅改表实测结论（2026-11-27）**：只开 `dw_attach_compat` 时建班可选组合，但进局副武器槽损坏切不出枪（`getloadoutweapon` at `0x00855430` 拼出不存在的 `<枪>_dw_<配件>_mp`）。故 `dw_attach_compat` 已默认关且从界面移除。
- **方案 `dw_attach_variant`（`dwvariant.py` + `weaponforge_dwvariant.gsc`，2026-11-27 实测生效）**：
  - **踩过的坑**：第一版把 `givekillstreaks` 写成 `_killstreaks::` → 进图报 `Unresolved external`；它定义在 `_class.gsc`。照抄原版函数时，无路径的调用要按「定义它的文件」补全路径。
  - **引擎 `+` 变体机制**：`G_GetWeaponIndexForName`（`0x004a6d50` → `0x006980d0` → `0x00681f00`）对 `<base>_dw_mp+<att1>[+<att2>]` 按规范名查配件 ID 0..29，检查 `*(wvd+0x18)[attId] != 0`，并在 bits `[25:8]` 编码 + `0x00448e90` 排序。`BG_SetupWeaponVariant`（`0x00956140`）在 `0x00956254` 跳过 `dw` 只是跳过从 `<base>_mp` 自动拼 `<att>_<base>_mp` 子武器，不阻止 `<base>_dw_mp` 自身挂载配件。
  - **左手同步机制**：`BG_GetDualWieldWeapon`（`0x00554d60`）仅替换 `[7:0]` 为 `DualWieldWeapon`（`<base>_lh_mp`）并保留 `[25:8]` 配件位；`G_GivePlayerWeapon`、`CG_RegisterWeapon` 及弹匣/装填计算（`0x00950790` / `0x0094dd00` / `0x00421260` / `0x00617d20`）均会按同一配件位读取 `<base>_lh_mp` 的 `WeaponAttachment`。故 `<base>_lh_mp` 必须同步补齐 `attachments` 和干净的 `attachmentUniques`。
  - **上限**：`+` 变体只把 `<base>_dw_mp` 登记进 8 位武器索引表（`+0` 武器序号，不碰 256 上限）；`extclip` 仅当 `AU[i] != AU[0]` 时写入 `0x0324A958` 弹匣表（`PoolExpand` 已扩到 4096）；每对双持武器仅生成 4~6 个清理后 AU（15 对共 88 个），远低于 `pool[30]` 2048 上限。
  - **规避崩溃 / 错乱坑**：`BG_GetAttachmentUnique`（`0x0068dde0`）在启用配件时无条件读 `*(wvd+0x1c)[0]`（空数组必 `0xC0000005`），且原版 `au_fnp45_*`、`au_judge_*`、`au_*_dualclip` 混有单手 `reloadAnim`、`segmentedReload=1` 或单手挂件模型，MW3 `_lh_view` 骨骼名带 `1` 后缀。因此 `dwvariant.prepare` **不生成 `+` 组合 AU**，仅以干净模板（`au_kard_none`）按右手/左手分别保留各自 `loc*`/`camo`/`hideTags` 生成 `au_<base>_dw_none`/`_extclip`/`_silencer` 与 `au_<base>_lh_none`/`_extclip`/`_silencer`（`_silencer` 仅复制开火音效与枪口焰 FX），其余 `fmj`/`steadyaim`/`extbarrel`/`dualclip` 走 `0x00405f40` 读 `attachment/*` 并回落到 `[0]`（`none`）。
  - **GSC**：`install_scripts` 写入 `storage\t6\scripts\mp\weaponforge_dwvariant.gsc`，`replacefunc` 替换 `_class.gsc::giveloadout`（全段复制，不回调原函数），在 `removeduplicateattachments` 前对 `primary` 与 `secondary` 调 `wf_dwv_rewrite`；`build()` 返回 `dwv_own` 并入 `slim` 模式 `own` 集合。

## 9. 约定

- 坑：Windows 终端下用 heredoc 往文件写中文时注意默认 GBK 编码导致乱码；打印或重定向中文日志统一使用 `python -I -X utf8`。
- 改了人物配置后，`mp_weaponforge` 和对应单独 mod 都要重装。
