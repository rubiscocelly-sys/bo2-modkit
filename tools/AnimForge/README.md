# AnimForge — 新版 CoD 第一人称武器动画重定向工具

> 将较新代《使命召唤》（如 MWII / MWIII / IW9）的第一人称武器动作重定向到《使命召唤9：黑色行动2》（T6）的武器与第一人称手臂骨架上，编译为 OAT T6 v19 `xanim`，并可独立打包或由 WeaponForge 合并进 `mp_weaponforge`。

- 完整工作流与逐枪踩坑笔记：[`skills/bo2-weapon-anim/SKILL.md`](../../skills/bo2-weapon-anim/SKILL.md)
- 原始技术速查（EN）：[`README.txt`](README.txt)
- 引擎限制与常见坑：[`docs/limits.md`](../../docs/limits.md) · [`docs/pitfalls.md`](../../docs/pitfalls.md)

---

## 1. 用途

- 读取源武器动画（经 `blender_dump.py` 从 `.blend` 导出的逐帧骨骼变换 JSON，或由 `castfile.py` 读取 Cast 骨架/动画），通过锚点场偏移（握把、护木、弹匣井、拉机柄）与 2-bone 手臂 IK 重定向到 BO2 原版枪模与手臂。
- 支持换弹/空仓/快速换弹、拔枪/收枪/首次拔枪、腰射与开镜开火、冲刺、选择开火、下挂榴弹等完整动作集，并自动调整对应的 `reloadTime` / `reloadAddTime` / `sprintOutTime` / `firstRaiseTime` 武器字段。
- 输出 `work/packs/<name>/` 动作包（含 `anim.json`、编译后的 `xanim` 与渲染预览表 `sheet.png`），可直接在 WeaponForge 中勾选合并，也支持单独编译为独立测试 mod。

---

## 2. 依赖与环境

前置总配置见 [`SETUP.md`](../../SETUP.md)。本工具所需依赖：

- **Python 3.10+**（纯标准库，安装 `Pillow` 以生成 `vmpreview.py` 预览图与动作总览表 `sheet.png`）
- **Blender**（推荐 4.x / 5.x，开发实测使用 Blender 5.2）：仅运行 `blender_dump.py` 导出源武器动作时需要
- **OpenAssetTools**（通过 `tools/paths.py` 配置 `BO2_OAT` / `BO2_OAT_341`）：
  - `Unlinker.exe`：从用户自己的正版 BO2 解包原版参考 `xanim` 与 `.glb`
  - `Linker.exe`：构建独立 mod（`standalone` / `testmod`）或经 WeaponForge 合并打包时需要（合并含武器改动请使用 OAT 0.34.1+）
- **同级工具目录**：`bo2rig.py` 依赖 `tools/CharForge/templates/` 中的原版手臂模板；`animforge.py` 导入同级 `tools/WeaponForge/forge_core.py`。

---

## 3. 用户自备输入与原版资产解包

仓库**不分发** BO2 原版模型/动画以及 MWII/MWIII 源 `.blend` 文件。使用前须从你的正版游戏目录自行准备：

| 本地路径 | 内容说明 | 获取方法 |
|---|---|---|
| `tools/AnimForge/stock/xanim/` | BO2 原版目标武器动画（如 `viewmodel_hk416_*`、`viewmodel_type95_*`） | 用 OAT `Unlinker.exe` 从 `<BO2_GAME>\zone\all\common_mp.ff` 解包 |
| `tools/AnimForge/stock/model_export/` | BO2 原版第一人称武器与弹匣 `.glb`（如 `t6_wpn_ar_hk416_view_lod0.glb`） | 用 OAT `Unlinker.exe --model-format GLB` 从 `common_mp.ff` 解包 |
| `tools/CharForge/templates/c_usa_mp_seal6_longsleeve_viewhands_lod0.gltf` | BO2 原版第一人称手臂模板（`bo2rig.py` 必需） | 按 [`tools/CharForge/README.md`](../CharForge/README.md) 中的 `Unlinker` 命令从 `common_mp.ff` 导出 |
| `tools/AnimForge/sources/*.blend` | 源武器动画 `.blend` 文件（用户自备） | 自行准备并放入 `sources/`；仓库自带的 `packs/m16_hk416.json`、`packs/dg56_type95.json` 与 `test_reload.json` 为 spec 配置范例 |

解包 BO2 原版参考资产示例命令（PowerShell）：

```powershell
# 1. 导出原版 xanim 与 glb 到临时目录，再复制目标武器相关文件到 tools\AnimForge\stock\
& "<OAT>\Unlinker.exe" --include-assets xanim -o "<TEMP_XANIM>" "<BO2_GAME>\zone\all\common_mp.ff"
& "<OAT>\Unlinker.exe" --include-assets xmodel --model-format GLB -o "<TEMP_MODEL>" "<BO2_GAME>\zone\all\common_mp.ff"
# 将所需的 viewmodel_<枪>_* 放入 tools\AnimForge\stock\xanim\
# 将所需的 t6_wpn_*_view_lod0.glb / t6_attach_mag_*_view_lod0.glb 放入 tools\AnimForge\stock\model_export\
```

---

## 4. 常用命令

```powershell
# 1. 查看源 .blend 中的骨架名与动作列表
blender -b tools\AnimForge\sources\<your_gun>.blend --python tools\AnimForge\blender_dump.py -- out.json x "?"

# 2. 导出所需动作到逐帧变换 JSON
blender -b tools\AnimForge\sources\<your_gun>.blend --python tools\AnimForge\blender_dump.py -- tools\AnimForge\work\mw_dump.json <RigName> "#39" "#8" "#10"

# 3. 按 spec 打包动作包（产出 work\packs\<name>\）
python -I tools\AnimForge\animforge.py pack --spec tools\AnimForge\packs\m16_hk416.json

# 4. 单独构建一个动作包的独立 mod（不经过 WeaponForge）
python -I tools\AnimForge\animforge.py standalone --pack dg56_type95 --mod mp_dg56_type25 --install

# 5. 自测 / 单条动作转换 / 软件渲染预览 / 独立测试 mod
python -I tools\AnimForge\animforge.py selftest
python -I tools\AnimForge\animforge.py convert --mw tools\AnimForge\work\mw_dump.json --idle "#39" --action "#8" --out out_xanim --name viewmodel_test
python -I tools\AnimForge\vmpreview.py preview.png <xanim1> [xanim2 ...] --frames 0,10,20 [--side]
python -I tools\AnimForge\animforge.py testmod --spec tools\AnimForge\test_reload.json --install
```

合并到综合包：打开 [`WeaponForge`](../WeaponForge/README.md) →「模组管理」→「武器动作」勾选对应动作包 → 点击「安装到游戏」（**安装前必须先关闭游戏**）。

---

## 5. 输出产物

- `tools/AnimForge/work/packs/<name>/`：
  - `anim.json`（清单：包含生成的 `xanim` 列表、武器与 `attachmentunique` 字段修改及报告）
  - `raw/xanim/`（T6 v19 二进制 `xanim`）
  - `preview.png`（WeaponForge 缩略图）与 `sheet.png`（全部动作各 7 帧的联系表）
- 独立安装时输出至 `<BO2_GAME>\storage\t6\mods\<mod>\`（`mod.ff` + `mod.json`），并登记至 `installed.json`。

---

## 6. 限制与已知坑

- **切勿在 `work/packs/` 下保留备份文件夹**：`list_packages()` 会遍历该目录，旧备份会被当成有效动作包扫出来（请放 `work/packs_backup/`）。
- **替换已加载 mod 的 `mod.ff` 前必须彻底关闭游戏**，否则再次载入直接崩溃。
- **自定义骨骼白名单**：`retarget.run` 会裁掉不在 `driven` 集合中的骨骼轨道；为双弹匣（`dual_mag` / `tag_clip_full`）或自定义部件新增骨骼时必须加入 `driven`。
- **坐标与轨道语义**：武器/配件骨骼（`j_bolt`、`j_handle`、`tag_clip` 等）的平移轨道是相对 rest 的**偏移量**；第一人称手臂骨骼是**绝对局部值**。MW 系列单位为 cm，BO2 为英寸。
- **时间字段耦合**：换弹动画按自身速度播放，必须同步更新 `reloadTime` / `reloadAddTime`；切换类动画（如 `sprintOutTime`、`firstRaiseTime`）会被武器字段截断或缩放，需要与动作长度匹配。
- **已验证状态**：`m16_hk416`（18 动作）已实机验证通过；`dg56_type95` 基础动作已实测可用，其 `firstRaiseTime` 修正与 7 个下挂榴弹（GL）动作尚未进游戏验证。
