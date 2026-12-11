# Javelin & XM25 BO2 ADS Overlay 说明（`scope_overlay_javelinmw3` / `scope_overlay_xm25mw3`）

---

## 1. BO2 原版模板来源与机制（OAT Unlinker 实测）

- 使用 `<OAT>\Unlinker.exe --include-assets material,image` 从 `<BO2_GAME>\zone\all\common_mp.ff` 导出参照模板。
- **材质模板**：`scope_overlay_dsr50.json`（与 `ballista` / `svu` / `xpr50` 相同）
  - `techniqueSet`: `"trivial_9z33feqw"`
  - `stateBits[0]`: `alphaTest = "gt0"`、`srcBlendRgb = "srcalpha"`、`dstBlendRgb = "invsrcalpha"`、`srcBlendAlpha = "invdestalpha"`、`dstBlendAlpha = "one"`、`depthTest = "disabled"`、`depthWrite = false`、`cullFace = "back"`
  - `stateBitsEntry`: 第 2 项为 `0`，其余 `-1`
  - `textures[0]`: `name = "colorMap"`、`semantic = "2D"`、`samplerState = {clampU: true, clampV: true, clampW: true, filter: "linear", mipMap: "disabled"}`
- **贴图尺寸与格式**：`scope_overlay_dsr50_1024.dds` 原版为 `1024×1024` RGBA（DXT5）；`tools/WeaponForge/scopepack.py` 验证过 `3840×960`（`4:1` 宽幅 DXT5 含完整 mip 链）配合虚拟尺寸 `1920×480` 可消除 16:9 / 超宽屏左右引擎黑边。采用 `3840×960` DXT5（经 `charforge.dds_with_mips` + `ImageConverter.exe --t6` 生成 T6 IWI v27，`fmt=0x0D` DXT5）。
- **BO2 武器字段**（对照 `dsr50_mp` / `ballista_mp` / `svu_mp`）：
  - BO2 1027 字段中**没有独立的 `hideViewModel` 字段**：只要 `adsOverlayShader` 非空，引擎在开镜进度达到阈值时自动隐藏第一人称枪模并绘制覆盖层。
  - `adsOverlayShader`: `'scope_overlay_javelinmw3'` / `'scope_overlay_xm25mw3'`
  - `adsOverlayShaderLowRes`: `''`
  - `adsOverlayReticle`: `'crosshair'`
  - `adsOverlayInterface`: `'None'`（BO2 不存在 MW3 `Javelin` 界面枚举）
  - `adsOverlayWidth` / `adsOverlayHeight`: `'1920'` / `'480'`（`480` = 屏幕全高；`1920` 覆盖 16:9 与 21:9 全宽）
  - `adsOverlayAlphaScale`: `'1'`
  - `adsZoomInFrac`: `'0'`（完全开镜到目镜后再切入覆盖层并隐藏枪模）
  - `adsZoomOutFrac`: `'0.05'`（松开右键即退出覆盖层并播收镜动画）

---

## 2. 标枪（`scope_overlay_javelinmw3`）图像处理过程

- **素材来源**（用户从正版 MW3 本地提取）：
  - 底图：`<IW5_DIR>\images\hud_javelin_bg.iwi`（IW5 v8 `fmt=13` DXT5，`1024×1024`）
  - 状态灯：`hud_javelin_clu_on.iwi`、`hud_javelin_dir_on.iwi`、`hud_javelin_rocket_on.iwi`（均为 `64×64` DXT1 黑底发光图）
- **合并理由与方式**：
  - 原版 `hud_javelin_bg.iwi` 中央观景窗自带透明镂空（`x=246..771, y=249..785`, `alpha=0`），四周深蓝灰 CLU 壳体 `alpha=255`，但 12 个状态灯全是熄灭状态。因标枪改为直射火箭，将 `CLU`（红橙指示）、`DIR`（直攻模式绿灯）、`[rocket]`（有弹绿灯）叠亮；`LOCK` / `TOP` / `NO-ROCKET` 保持熄灭。
  - **长宽比校正**：实测 `hud_javelin_bg` 上状态圆环高宽比约 `108:64 ≈ 1.69`（MW3 为全屏拉伸设计）。将 `1024×1024` 横向拉宽为 `1620×960`（`1.582×`）使圆环恢复正圆，再将三盏 `64×64` 指示灯按实测圆环中心坐标对齐叠加。
  - **边栏与准星**：对 `1620×960` 左右外缘 48px 渐暗至纯黑 `(0,0,0)`，居中嵌入 `3840×960` 纯黑不透明画布；透明观景窗中心绘制细绿色 CLU 刻度准星与四角取景框（`alpha=215`）。

---

## 3. XM25（`scope_overlay_xm25mw3`）图像处理过程

- **素材来源**（从正版 MW3 安装目录 `<MW3_GAME>\main\` 只读提取）：
  - `iw_03.iwd\images\mp_xm25_overlay.iwi`（IW5 v8 **`fmt=2` 未压缩 BGR888**，`640×360` 16:9，四角落橙红 HUD 外框）
  - `iw_03.iwd\images\mw3_xm25_ui_a1_target_copy.iwi`（DXT1，`512×512` 1:1，XM25 中央瞄准镜密位刻度与镜片划痕）
  - `iw_02.iwd\images\hud_xm25_25mm.iwi`（DXT1，`128×32`，左下角 `25MM` 标识）
- **合成方式**：
  - 在 `3840×960` 中：中间 `1707×960`（16:9）放缩放后的 `mp_xm25_overlay` 外框，中央 `900×900`（1:1）叠加裁掉 4px DXT 边缘杂线的 `mw3_xm25_ui_a1_target_copy`，左下角叠加 `25MM` 标识（`192×48`）。
  - **黑底转透明**：MW3 原材质为黑底加法混合（`srcBlendRgb=one, dstBlendRgb=one`），而 BO2 `scope_overlay_dsr50` 模板采用 Alpha 混合（`srcalpha / invsrcalpha`）。将黑底像素的亮度映射为透明通道（`alpha = min(255, max(r,g,b) * 1.35)`，反乘恢复亮橙色 RGB，亮度 `<= 6` 的压缩底噪置全透明），确保进图后视野通透不黑屏。

---

## 4. 注意事项

1. 若举镜末段出现贴目镜黑帧或过早切覆盖层，可微调 `adsZoomInFrac`（如 `0.1`）与 `adsZoomOutFrac`。
2. `mw3_xm25_ui_a1_target_copy` 上的密位读数为静态贴图；若 `adsOverlayReticle='crosshair'` 与贴图自带中心十字重叠可将 `adsOverlayReticle` 改为 `'none'`。
3. 宽幅 `3840×960` 含完整 mip 链约 4.9 MB / 张；如需减半体积可改 `2048×512` 或单 mip。
