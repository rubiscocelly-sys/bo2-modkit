# 铁瞄对齐屏幕中心（实测正常）

针对 MP7、PP90M1 铁瞄偏高、沙鹰偏低的问题，使前准星上沿与照门对齐屏幕中心点。

## 方法

- 在 Blender 取开镜末帧，于镜头空间量前准星尖 $P(y_1, d_1)$ 与照门翼顶 $R(y_2, d_2)$（排除 `tag_rail` 顶点）；
- 平头对齐：$y' = y + t + \theta \cdot d$，令 $P$、$R$ 同时落在中心线上：
  $$\theta = -\frac{y_1 - y_2}{d_1 - d_2}, \quad t = -(y_2 + \theta \cdot d_2)$$
- 刚体绕眼睛（相机在原点，X 前 Z 上）：$\text{Adj} = T(0, 0, t) \cdot R_y(-\theta)$，按开镜进度 $s$ 渐变乘到 `ads_up` / `ads_down` 的 `tag_ads`。

## 工具与结果

- 工具：`tools/MW3Port/apply_ads_fix.py`（修改本地 `work/<枪>/edited.json`，`--restore` 可还原；数值相对修前状态）。
- `ads_fire` 不用改：BO2 的 `torso` 来自 `ads_up`，`ads_fire` 的子骨骼相对它；`verify_pack` 已识别 `ads_fix` 并补偿，三把均 `ALL OK`。
- 实测数值：
  - **MP7**：$\theta = -0.061°$，$t = -0.125$（基本撤销早期的 `+0.14` 抬高）；
  - **PP90M1**：$\theta = -0.93°$，$t = +0.163$；
  - **Desert Eagle**：$\theta = +0.63°$，$t = -0.092$。
- 回读验证：三把开镜末帧前准星 / 照门偏移均为 `0.0 px`（65° FOV、525 px 高渲染）。
- 光学瞄具（reflex 等）的开镜是按原版对齐的独立动画，不受此修正影响。

## 重建顺序

`build_mod.py --install`（三把单枪）→ `tools/WeaponForge/collection.py build mp_mw3_smgs` / `mp_mw3_pistols --install` → 如需精简版则再跑 `tools/WeaponForge/build_lite.py` → 如集成进 WeaponForge 则重装 `mp_weaponforge`（`tools/PrestigeClear/merge_into_wf.py`）。
