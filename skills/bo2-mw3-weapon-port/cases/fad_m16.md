# 案例：MW3 FAD + M16A4 → BO2（突击步枪，已定稿）

mod `mp_fad_mw3`（`mw3_fad_mp`，`statstable` key 41）、`mp_m16_mw3`（`mw3_m16_mp`，key 46），参照枪 `hk416_mp`。配置在 `tools/MW3Port/smg_drafts/{fad,m16}_{build,sounds}.py`，由 `smg_guns.py` 加载。

## 流程与多枪同场景注意点

- `statstable` 空行核对：key 36/37 并非空行（原版为 MK48、QBB95），改选 41 / 46。
- Blender 多枪同场景流水线：`make_scene` → `blender_build`（`SCENE_JSON`）→ `bo2_only` / `attach_anims` 用 `ADD_JSON` 导入（导入前先把骨架切到 idle）→ `blender_attach`（`ATTACH_JSON`）→ 侧视 / 开镜检查 → `blender_export`（指定 `GUN=`）→ `pack_anims` → `verify_pack` → `build_mod --install`。
- **多枪同场景执行脚本的坑**：不要在执行环境里自定义名叫 `run` 的函数（会被 `blender_build.py` 里同名函数覆盖导致报错）；每次用 `exec(compile(...), ns)` 独立命名空间（并设 `ns['__name__']='__main__'`）。第二把枪的配件预览对象叫 `att_reflex.001`，检查时按对象名定位。
- **侧视检查相机位置**：场景里枪不在 `j_gun` 原点（世界偏移约 x+6.4 / z−4.5，多枪各不相同），相机应对准 `att_reflex` 的世界包围盒中心，否则容易渲出空图。

## 枪械配置与结果

- **保险侧别**：两把均为左侧 → `sf_ref` 默认沿用 `hk416`。
- **FAD 缺 `first_time_pullout`**：BO2 握把 au 引用它，缺失会导致 `build_mod` 报 `no port anim`；处理方式：Blender 里复制 `fad_pullout`，设自定义属性 `mw3port_anim='first_time_pullout'`（`blender_export` 只导出带该属性的动作）再导出；武器字段 `firstRaiseAnim` 仍指 `pullout`。
- **M16A4 三连发**：`fireType="3-Round Burst"`、`burstFireDelay 0.1`、`rechamberTime 0`（BO2 无 `burstCount` 字段）。
- **瞄具偏移**：FAD `optic_shift = (1.2153, 0, -0.2456)`，M16A4 `optic_shift = (0.083, 0, 0.26)`。
- **`verify_pack`**：FAD `ALL OK`；M16 `putaway` 一个指尖 0.155 英寸（旋转 0.41°）略超 0.1 英寸阈值，属 int16 四元数精度，同 M4A1 接受。
- **构建回读**：FAD `mod.ff` 247 KB / `mod.iwd` 2.6 MB / `.sabl` 1.52 MB；M16 207 KB / 3.05 MB / 1.06 MB；1027 字段、39 个 xanim、模型与声音别名（10/10 与 11/11）全部齐全。
