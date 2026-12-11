# 案例：UE 无光照特效服装与粒子挂件静态烘焙（`fxbake.py`）

**状态：已定稿（v4 参数进游戏实测效果良好）**。本案例完整记录如何将 UE 无光照（Unlit）VFX 发光服装（裙摆、靴子、飘带、尾巴）及 Niagara 网格粒子头饰离线烘焙进 BO2 玩家模型。**后续处理其他同类 lv2 特效部件（`lv2_prop*`、`lv2_fx*`）推荐直接以 v4 参数 + `glow: 8` 起步。**

## 1. 背景与材质机制
部分角色的高阶形态（lv2）服装由 UE 无光照双面 VFX 材质构成，没有常规漫反射颜色贴图：材质通过多通道打包遮罩 × 两层噪声计算强度值，再查渐变曲线图集（如 `e_ColorCurve_*`，按 0 起算行号 `ColorCurveIndex`）得到 HDR 颜色与 alpha，透明度并乘以顶点色 R 通道（glTF 中为 `_UE_COLOR_0`）。不做处理时 CharForge 会回退成不透明灰板（故一般角色默认 `exclude`）。

## 2. 推荐烘焙命令（v4 定稿参数）

```powershell
python -I tools/SnowExtract/fxbake.py <提取目录> --white 0.05 --white-mix 0.45 --exposure 0.4
```

若包含身外 Niagara 粒子静态网格，追加 `--mesh-fx`：
```text
--mesh-fx "<材质实例json>|<静态网格glb>|<输出名>|<curve|value|mask>[|nomask]"
```
其中 `mask` 对应 Masked 材质（0.333 阈值软边），同样支持 `--white-mix`。脚本输出 `<提取目录>/fx/<材质>.png`（取 `t = 0` 单帧 RGBA）及棋盘底/RGB/Alpha 对照图 `sheet.png`；缺失的渐变曲线图集会自动调用 `se.py` 导出。

**CharForge 材质配置**：
- 半透明发光特效：`"alpha": "unlit"`（`mc_unlit_blend`，克隆 `common_mp` 的 `missing_fx`）；
- 不透明发光特效（`BlendMode 0`）：`"alpha": "unlit_opaque"`（`mc_unlit_replace`，克隆 `mtl_t6_wpn_shield_light_fx`）；
- 配 `"color": "../fx/<材质>.png"` 与 `"glow": 8`（默认双面，不生成法线/高光/热成像贴图；不写这些字段时普通人物构建逐字节一致）。特效材质建议归入附件组（`parts` 第 1 组及以后）。

## 3. 四轮实测调优演进（关键经验）

| 版本 | 改动 | 实测结论与教训 |
|---|---|---|
| v1 | 直接输出，透明度乘噪声值，`glow: 1` | BO2 中可正常显示且**半透明排序无闪烁错乱**；但平均 alpha 仅 `0.26`，又暗又薄，HDR 逐通道压缩呈饱和紫红 |
| v2 | `--alpha curve`（不乘噪声值）+ `--white 0.05` + A/B 测 `glow 2/4/6/8` | `glow: 4` 仍偏暗，**`glow: 8` 接近原版亮度**；但未算 UV 扰动导致噪声拉成横条（像“条纹毛巾”） |
| v3 | 加入**两层噪声 UV 扰动**（`NoiseTex1/2` 或 `MaskNoiseTex` G/B 通道 + `NoiseIntensity_*` + `NoiseMultiplyVertexColorB_*`）+ 双线性采样 + `--alpha soft`（`曲线 alpha × 顶点 R × smoothstep(0.02, 0.3, 值)`） | 火焰轮廓质感显著改善；但 `--white` 在 HDR 值（R ≈ 46）上直接算会导致高亮区域大片死白，单调小 `--white` 无效；完全去掉又退回过饱和品红 |
| v4（定稿） | 引入 **`--white-mix 0.45`**（按比例混合未偏白与偏白）+ **`--exposure 0.4`**，全特效部件含粒子头饰统一参数，`glow: 8` | 核心保留适度高光白、主体色饱和自然、边缘柔和渐隐，进游戏实测认可 |

**预览坑**：`render_pmx.py` 把配置中的 `glow` 直接当 Blender 自发光强度，`glow 6~8` 会将整件模型冲成纯白；检查贴图色彩需用 `glow: 1` 的临时配置渲染。

## 4. 身外 Niagara 网格粒子（头饰等）提取与挂接
头顶特效耳饰等往往不在主身体网格内，而是挂在骨架插槽上的 Niagara 网格粒子：
1. 搜索特效资源：`python -I tools/SnowExtract/se.py list "(?i)^Game/Content/Effects/Girl/<girlNNN>/.*"`，定位系统资产（`e_<girl>_body_*_p`）。
2. 在导出 JSON 中读 `NiagaraMeshRendererProperties` 获取静态网格与材质实例，在身体骨架 JSON 的 `Sockets` 中找挂点骨骼（`FX_<骨骼名>`）。
3. 从 spawn 脚本 `CachedScriptVM.ScriptLiterals`（去重 float 常量表）识别变换：四元数满足模长为 1，左右对称系统取反的分量是 Y（注意 UE 与 glTF 交换 Y/Z）。**若某层网格按常量解释方向异常（例如平躺），尝试复用同粒子另一子网格的变换并用渲染对比参考图确认。**
4. 刚性挂入 PMX：
   ```powershell
   python -I tools/SnowExtract/gltf2pmx.py --static "<glb>|<身体节点>|qx,qy,qz,qw|tx,ty,tz(cm)|缩放|<材质名>" ...
   ```
   新网格追加在 PMX 材质列表末尾，不改变既有材质序号；若静态网格绕序与法线全反，`gltf2pmx.py` 会自动翻转法线以通过 CharForge winding 校验。

## 5. 动态流动版调研结论（暂未实装，留作技术储备）
当前为 `t = 0` 静态单帧烘焙，无流动、菲涅尔、溶解与 WPO 顶点偏移。BO2 原版存在两种动画材质可供后续探索（原版动画武器迷彩可用于蒙皮枪模/手臂，静态 unlit 已在人物上实测可用，推测蒙皮人物大概率支持）：
- **逐帧翻页 `mc_sw4_3d_animated_unlit`**（`common_mp`，如 `mtl_veh_t6_v78_screens1`）：单张 `colorMap` 拼 `Grid` 格（2×2/4×4），支持 `FPS`/`Grid`/`hdrAmount`/`Padding`。配合 `fxbake` 采样 `OffsetAndPanner_*` 速度分量连烘多帧可高度还原流动，但**默认不透明**（`depthWrite`、`sortKey 4`），直接适用不透明靴底/尾芯，半透明部件需验证修改 `stateBits` 后着色器是否输出 alpha。
- **双层滚动 `mc_sw4_3d_scrolling_alpha2`**（`patch_mp`，如 `mtl_fxuse_oneflag_flagbase_cylinder`）：原生半透明（`alphaTest gt0`、不写深度、`sortKey 40`），支持 `AlphaMap`/`colorMap` 各自独立缩放与滚动（`AlphaScale/AlphaSpeed`、`ColorScale/ColorSpeed`）及边缘增亮（`FalloffBoost/FalloffPower`），另需 `radiantDiffuseMap`（`sw_radiant_default`）。适合固定底色 + 流动噪声透明度，但需验证 `AlphaMap` 是否与 `colorMap` 自身 alpha 相乘。
- **建议验证路径**：先做单人小测试 mod，仅将不透明特效部件改为 16 帧翻页验证蒙皮兼容性，通过后再试半透明部件。
