# 案例：MW3 SCAR-L / Type 95 / MK14 → BO2（突击步枪，已定稿）

三把步枪补齐全部 10 把 MW3 突击步枪，并入 `mp_mw3_rifles` 合集。武器：`mw3_scar_mp`（`statstable` key 51）、`mw3_type95_mp`（52）、`mw3_mk14_mp`（69），参照 `hk416_mp`；单枪 mod `mp_scar_mw3` / `mp_type95_mw3` / `mp_mk14_mw3`；配置模块位于 `tools/MW3Port/smg_drafts/{scar,type95,mk14}_{build,sounds}.py`。

## 流程与检验

- 动画前缀统一用 `viewmodel_mw3_<名>_*`（与早期 `<名>mw3` 不冲突）。
- Blender 多枪同场景各占独立 collection；侧视正交渲染确认三把红点底座均贴合导轨 / Type 95 提把；自由相机（相机 `+Z` 方向后退 30 英寸，场景单位 `×0.0254`）确认三把铁瞄准星 / 照门均居中。

## 枪械差异

- **保险侧别**：SCAR-L、Type 95 左侧 → `hk416`；**MK14 右侧 → `sf_ref=an94`**。
- **Type 95**：三连发（`fireType="3-Round Burst"`、`burstFireDelay 0.1`、`rechamberTime 0`）；无托结构（bullpup）：弹匣在握把后、抛壳在后部；无 `first_time_pullout`（复制 `pullout`）。
- **MK14**：单发，枪模是 `viewmodel_m14_iw5`，动画前缀 `m14ebr`；**弹匣不拆分**（`tag_clip` 的父骨骼 `j_bullet` 参与动画）。
- 三把均无握把动作 / `tag_laser`，激光挂点按预览目测微调。瞄具挂点：Type 95 靠提把 `(−3.259, 0, 1.396)`，MK14 `(7.420, 0, 0.218)`，SCAR `(1.219, 0, −0.635)`。
- **`verify_pack`**：Type 95 / MK14 `ALL OK`；SCAR-L `select_fire` 一个指尖 `0.109` 英寸（旋转 `0.52°`，xanim int16 精度），同 CM901 例外，接受。

## 选择射击模式（`sf`）补做（已构建，待实测）

- MW3 原作 Type 95 / MK14 无 `sf`，SCAR-L（全自动 → 三连发）可直接复用 hk416 差异。为让 Type 95 / MK14 支持 BO2 选择开火模式，`tools/MW3Port/attachments.py` 新增 `cfg['sf_override']`（在 hk416 `sf` 差异之后覆盖别名武器字段），`stock_statstable_atts` 加回 `sf`。
- **数值类比依据**（取自 `common_patch_mp.ff` 原版补丁后的 `sf` 对；注意 `common_mp` 里的无射程变化）：
  - 半自动 → 全自动（`sa58` = FAL OSW、`saritch` = SMR）：`fireType Full Auto`、`fireTime + 0.032`（625→468、535→416 发/分）、`flourishTime` 同值、`maxDamageRange` 减半（650→300、1000→500，末端不变）、后坐回中速度 `sa58 × 0.58` / `saritch × 0.98`；
  - 爆发 → 全自动（`xm8`、`sig556`）：`xm8` `fireTime + 0.016`、回中速度 `× 0.64`，`sig556` 射程大幅缩短、`× 0.69`。
- **MK14（75-49 单发）按 `sa58`/`saritch` 类比**：全自动 `fireTime 0.141`（≈425 发/分）、`maxDamageRange 1000→500`、回中速度 `1400→1090`。
- **Type 95（55-20 三连发）按 `xm8`/`sig556` 类比**：全自动 `fireTime 0.075`（≈800 发/分）、`maxDamageRange 800→400`、回中速度 `1200→800`，`burstFireDelay` 保持 `0.1`。偏航范围不动，手感以实测为准。
