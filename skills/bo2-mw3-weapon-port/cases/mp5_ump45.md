# 案例：MW3 MP5 + UMP45 → BO2（SMG，已定稿）

mod `mp_mp5_mw3`（武器 `mp5mw3_mp`，`statstable` key 21）、`mp_ump45_mw3`（`ump45mw3_mp`，key 22）；两个独立 mod（后并入 `mp_mw3_smgs` 合集），参照枪均为原版 `mp7_mp`。实测全部通过。

## 配置加载架构引入

从此案起引入 `tools/MW3Port/smg_drafts/` + `tools/MW3Port/smg_guns.py` 加载器：每把枪的构建与声音配置放进 `smg_drafts/<gun>_build.py`、`<gun>_sounds.py`，6 个主工具在各自 `GUNS` 表后调用 `smg_guns.add(...)`。新增同类枪时不再需要逐一修改 6 个主脚本。

## 两把枪的骨骼与资产事实

- **MP5**：
  - 枪机 = `j_reload`（拉机柄），另带 `j_clip_release`、4 根吊带骨；有 `tag_foregrip` 但 MW3 没有握把动作（按握把规则：无模型、无握把动作）；
  - 有真正的 `first_time_pullout`（40 帧）和 `new_ads_fire`；ADS 动作名 `new_ads_up/down`；
  - 消音器挂 `tag_silencer`（枪管螺纹，在 `tag_flash` 之后 3 英寸），不是 `tag_flash`。
  - 第一人称弹匣蒙皮在枪模 `tag_clip` 上，世界弹匣从世界枪模里拆；世界枪模 LOD2 没有弹匣面 → `build_mod` 已加入补丁：低 LOD 弹匣为空时沿用上一级。
- **UMP45**：
  - 枪机 = `j_bolt`（`bo2_ref` 不能用 mp7 的 idle，用 `viewmodel_hk416_idle`，因为 mp7 idle 没有 `j_bolt`），带 `j_string` 吊带骨；
  - 没有 `first_time_pullout`（用 `pullout` 副本）、没有 `tag_foregrip`；`fire_ads` 是 ADS 开火；`tag_silencer == tag_flash`；没有单独弹匣模型（第一人称和世界都从枪模拆）。
- 两把枪都没有 `tag_sight_off`；`tag_sight_on` 改名 `tag_sights`。

## 测量与校验

- **铁瞄开镜**：Blender 里从 `(−300, 0, 0)`、长焦（`lens=1500`，近似正交）朝 `+X` 看 ADS 末帧（原点相机会被枪托挡住），渲染 700×525 核对中心像素。MP5 圆形照门环中心与屏幕中心重合、UMP45 照门孔与准星居中 → 无需额外抬高。
- **`optic_shift` 测量公式**：相对 BO2 `mp7` 的平移 = `(右手腕 x 差, 0, 上导轨顶 z 差)`：
  - 右手腕 = Blender `idle` 第 1 帧 `j_wrist_ri` 在 `j_gun` 空间的 x（MP5 `−4.869`、UMP45 `−3.422`，BO2 mp7 `−3.7248`）；
  - 导轨顶 = 网格 `x∈[−3, 2]` 最高点（MP5 `4.634`、UMP45 `2.895`，BO2 mp7 `3.400`）；
  - 得出 MP5 `(−1.14, 0, +1.23)`，UMP45 `(+0.30, 0, −0.505)`。（后续步枪验证发现通用导轨顶法有时会悬空，须再用侧视正交渲染复核。）
- **激光（`steadyaim`）**：MP5 `(8.0, −0.914, 2.285)`、UMP45 `(7.5, −0.914, 0.0)`；消音器后续统一按 MW3 消音器规则挂 `tag_silencer`（见 `SKILL.md` 规则 29）。
- **匍匐**：两把枪均设 `hand_delta=['crawl_left']`（与 MP7 同一参照动画，右手在 `crawl_left` 中有滑动）；MP5 有真 `first_time_pullout`，`bo2_only` 的 `reuse` 里不能再写它（否则覆盖真动作）。
- **第三人称位移**：MP5 世界枪模与第一人称并非同一网格，位移按包围盒算 `world_shift`。

## 构建回读与演示

- MP5：`mod.ff` 213 KB + `mod.iwd` 2.95 MB + `.sabl` 1.38 MB；UMP45：`mod.ff` 208 KB + `mod.iwd` 2.97 MB + `.sabl` 0.87 MB。
- 回读：武器 1027 字段无差异、30 个 xanim、两个模型、声音库别名 11/11 和 10/10；zone 无原版同名自建资产；`verify_pack` 均为 `ALL OK`。
- 从本案起启用 Blender N 面板演示工具 `tools/MW3Port/blender_panel.py`（详见 `SKILL.md`）。
