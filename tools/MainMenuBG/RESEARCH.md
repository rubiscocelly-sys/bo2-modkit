# BO2（T6 / Plutonium）多人模式主界面背景图调研报告

> 范围说明：本报告基于对反编译/导出 Lua 脚本、`zone\all\*.ff` 资产列表、Unlinker 导出结果及工具链的静态分析（路线 A 已由 `build.py` 落地并进游戏实测通过；超宽屏边角表现等未实测项已明确标注为「推测」）。

---

## 1. 核心结论（已确认）

进入《黑色行动2》多人模式（MP）后的**主菜单（`MainMenu`）背景不是视频（`.bik` / `.webm`），也不是 3D 地图场景**，而是一张静态 2D 贴图叠加一层纯着色器烟雾与标题 Logo：

| 角色 | Image 资产名 | Material 资产名 | 所在 Fastfile | 尺寸 | 格式 / Mips | 备注 |
|---|---|---|---|---|---|---|
| **主背景（灰白三士兵图）** | `menu_mp_soldiers` | `menu_mp_soldiers` | `zone\all\ui_mp.ff`、`zone\all\patch_ui_mp.ff` | **1024 × 1024** | **DXT1**，1 mip（无 mipmap） | **确认目标**：黑白色调、强逆光雾气中的三名士兵 |
| 前景滚动烟雾叠加 | *无贴图（纯 Shader）* | `ui_smoke` | `zone\all\ui_mp.ff` | — | `techniqueSet`: `sw4_2d_scrolling_smoke_8f37q752` | 叠加于屏幕下半部分（`alpha = 0.1`） |
| 标题 Logo（主） | `menu_mp_title_screen` | `menu_mp_title_screen` | `zone\all\ui_mp.ff`、`zone\all\patch_ui_mp.ff` | 512 × 64 | DXT5，1 mip | 白色 `BLACK OPS II` 标题字样 |
| 标题 Logo（副） | `menu_mp_title_screen_mp` | `menu_mp_title_screen_mp` | `zone\all\ui_mp.ff`、`zone\all\patch_ui_mp.ff` | 512 × 32 | DXT5，1 mip | 灰色 `MULTIPLAYER` 字样（仅英文/英式英语语言显示） |

### 关于 IWI / DDS 实测数据（从 `ui_mp.ff` 导出确认）
- `menu_mp_soldiers.dds`：1024×1024，DXT1（FourCC `DXT1`），`mipmap = 1`，文件大小 `524,416` 字节。
- `menu_mp_soldiers.iwi`：IWI 头 `IWi` v`0x1b`，format `0x0b`，flags `0x02`，1024×1024×1，大小 `524,352` 字节。
- **关于 `patch_ui_mp.ff` 的说明**：`Unlinker.exe --list` 显示 `patch_ui_mp.ff` 中也声明了 `image, menu_mp_soldiers` 与 `material, menu_mp_soldiers`（`materials/menu_mp_soldiers.json` 内容与 `ui_mp.ff` 导出版逐字节一致）；单独 Unlink `patch_ui_mp.ff` 时因缺少对应 `.ipak` 索引会报 `ERROR: Could not find data for image ...`，应从 `ui_mp.ff`（加载 `base.ipak`、`mp.ipak`、`so.ipak`）导出原图像素。

---

## 2. 完整引用链（Lua → Material → Image）

### 2.1 多人主菜单 `MainMenu`（已确认）
Plutonium 客户端通过 `ui_mp/t6/mainmenu.lua` 覆盖原版 `patch_mp.ff` 中的同名脚本（经对 `patch_mp.ff` 的 LuaQ 字节码常量扫描确认，背景与标题部分的常量序列一致）：

1. **创建菜单与背景元素**（`ui_mp/t6/mainmenu.lua` 第 15–51 行）：
   - `LUI.createMenu.MainMenu`（L15）调用 `CoD.Menu.New("MainMenu")`（L16）。
   - `if CoD.isZombie == false then`（L38）：
     - 背景图（L39–44）：
       ```lua
       local MainMenuBackgroundMP = LUI.UIImage.new()
       MainMenuBackgroundMP:setLeftRight(false, false, -640, 640)
       MainMenuBackgroundMP:setTopBottom(false, false, -360, 360)
       MainMenuBackgroundMP:setImage(RegisterMaterial("menu_mp_soldiers"))
       MainMenuBackgroundMP:setPriority(-1)
       MainMenuWidget:addElement(MainMenuBackgroundMP)
       ```
     - 烟雾层（L45–50）：
       ```lua
       local MainMenuBackgroundMP = LUI.UIImage.new()
       MainMenuBackgroundMP:setLeftRight(false, false, -640, 640)
       MainMenuBackgroundMP:setTopBottom(false, false, 180, 360)
       MainMenuBackgroundMP:setImage(RegisterMaterial("ui_smoke"))
       MainMenuBackgroundMP:setAlpha(0.1)
       MainMenuWidget:addElement(MainMenuBackgroundMP)
       ```
   - 标题 Logo（L63–81）：在 `left = 0..384`、`top = 210..258` 绘制 `RegisterMaterial("menu_mp_title_screen")`，英文环境下在 `top = 260..284` 叠加 `RegisterMaterial("menu_mp_title_screen_mp")`。
   - 隐藏 3D 地球（L118）：调用 `HideGlobe()`，确保底层大厅地球不显示在主菜单下方。

2. **Material 定义**（由 Unlinker 导出的 `materials/menu_mp_soldiers.json`）：
   - `techniqueSet`: `"trivial_9z33feqw"`
   - `textures[0]`: `name = "colorMap"`, `image = "menu_mp_soldiers"`, `semantic = "2D"`, `filter = "linear"`, `mipMap = "disabled"`, `clampU/V/W = true`
   - 混合与测试：`alphaTest = "gt0"`, `srcBlendRgb = "srcalpha"`, `dstBlendRgb = "invsrcalpha"`, `depthTest = "disabled"`, `depthWrite = false`

3. **其他文件对 `menu_mp_soldiers` 的复用（重要副作用，已确认）**：
   - `patch_ui_mp.ff` 中的 `ui_mp/t6/menus/crcareer.lua`（Combat Record 生涯页面）：在 `defaultProfileShotImage` 处同样引用 `RegisterMaterial("menu_mp_soldiers")`（区域 `-640..640, -360..360`，`alpha = 0.6`），作为玩家尚无自定义截图时的默认背景占位图。

---

## 3. 其他候选资产及与大厅 / 视频 / 3D 场景的区分

在反编译与解包资产中还发现以下常被误认为主界面背景的资产，已逐一核实其实际用途：

1. **进入在线大厅（`MainLobby`）后的背景（非 `MainMenu`）**
   - 当点击进入游戏（`OpenMainLobby`）打开 `MainLobby`（`ui/t6/mainlobby.lua`）并关闭 `MainMenuWidget` 后，由 `ui/t6/lobby.lua`（`CoD.Lobby.New`）调用 `ShowGlobe()`。
   - 此时显示的不是静态图 `menu_mp_soldiers`，而是由 `ui_mp/t6/main.lua` 在 `LUI.roots.UIRootFull` 上预初始化的根元素：
     - `lui_bkg`（`ui_mp.ff`，1024×1024 无压缩 ARGB8/RGBA8，黑底六边形暗纹 + 右下白色光晕）
     - `ui_holotable_grid` / `ui_holotable_grid2` / `ui_holotable_grid3`（`setXRot(-80)` 透视全息网格）
     - `CoD.globe`（material `ui_globe`，`techniqueSet = "sw4_2d_globe_52723j21"`，引用 `globe_map_mesh` + `globe_map`）
   - `lobby.lua` 中的 `backgroundContainer` / `background`（`alpha = 0.05`）仅为 `CreateInfoPane()` 信息面板的半透明暗色底框，并非全屏主背景。

2. **`ui_mp.ff` 中的 BO1 遗留背景资产（T6 多人界面未使用，已确认）**
   - `menu_mp_background_main`（1024×1024 DXT1，含“CLASSIFIED”字样）
   - `menu_mp_background_main2`（1024×1024 DXT1，BO1 丛林持手枪士兵与直升机）
   - `menu_mp_background_glow`（512×512 DXT5）、`menu_mp_background_logo`（512×256 DXT5，旧版 `BLACK OPS` 标志）、`bg_fogscrollthin`（2048×512 DXT5，material `animbg_fogscrollthin`）。
   - 在已搜索的 MP Lua 文件及字节码中均无引用，属于早期 `ui/main.menu` 遗留资产。

3. **3D 场景 `frontend.ff` 与 `video/*.bik` / `*.webm`（用于单人战役 SP，不用于 MP 主菜单，已确认）**
   - `zone\all\frontend.ff`（包含 `maps/frontend.d3dbsp`、VTOL 机舱模型等）及 `ui/t6/briefing.lua` 调用的 `nicaragua_frontend.webm`、`panama_frontend.webm`、`blackout_frontenda/b.webm` 等均属**单人战役（SP）前端与过场简报**。
   - 多人模式启动后由 `main.lua` 触发并停留在 LUI 界面，不加载 3D `frontend` 场景，也不在 `MainMenu` 播放背景视频。

---

## 4. 多分辨率 / 宽屏与安全区处理

基于 `ui_mp/t6/mainmenu.lua`、`ui/t6/codbase.lua`、`codmenu.lua` 及 `ui/t6/menus/safeareamenu.lua` 分析：

1. **安全区与父容器**：
   - `CoD.Menu.New("MainMenu")` 使用 `CoD.Menu.Width = CoD.SDSafeWidth (864)`、`CoD.Menu.Height = CoD.SDSafeHeight (648)`，并调用 `sizeToSafeArea` 将菜单本身限制在用户设定的安全区内居中。
   - 标题 Logo（`leftAnchor = true, left = 0`）与左下角按钮列表（`MainMenuWidget.buttonList`）受安全区边界约束。
   - **但 `MainMenuBackgroundMP` 不受安全区收缩影响**：它设置了 `setLeftRight(false, false, -640, 640)` 与 `setTopBottom(false, false, -360, 360)`（四向锚点全为 `false`，即以父容器几何中心为原点偏移固定 ±640×±360 虚拟单位，总计 **1280×720**），因此即使调小安全区，背景图仍按 1280×720 铺展。

2. **贴图固有拉伸（重要！）**：
   - 原图 `menu_mp_soldiers` 像素分辨率为 **1024×1024（1:1 正方形）**，而 LUI 绘制区域为 **1280×720（16:9）**。
   - 引擎渲染时会将 1:1 贴图横向拉伸约 **1.778×**（直接查看原图时人物纵向偏细长，正是为了抵消 16:9 拉伸而预先横向压缩制作的结果）。
   - 因此制作替换图时，若沿用 1024×1024（或 2048×2048）方形贴图配合原版 `(-640, 640, -360, 360)` 坐标，**必须先把 16:9 原画非等比缩放到 1:1**（`build.py` 已自动完成）；或者改用 2048×1024 等接近 16:9 的 2 的幂尺寸 / 走路线 B 修改 Lua 坐标。

3. **不同屏幕纵横比表现（基于 Lua 坐标推断，未实机验证）**：
   - **16:9（720p / 1080p / 1440p / 4K）**：1280×720 虚拟坐标系等比铺满全屏，无裁切、无黑边。
   - **4:3 / 16:10（窄于 16:9）**：由于 `(-640, 640)` 固定按 1280 宽居中绘制，左右边缘会超出屏幕可见范围并被对称裁切。
   - **21:9 等超宽屏（宽于 16:9）**：由于锚点不是 `setLeftRight(true, true, 0, 0)`，若 `LUIRoot` 以 720 高度等比缩放，`±640` 在超宽屏左右两侧可能无法覆盖屏幕最外缘，从而露出底层 `BlackMenu` / `lui_bkg`（可通过路线 B 改锚点或加宽解决）。

---

## 5. 制作替换 Mod 的两条路线与注意事项

参照 [`docs/loading_rules.md`](../../docs/loading_rules.md)、[`docs/pitfalls.md`](../../docs/pitfalls.md) 及同类 UI 贴图替换案例 [`tools/PrestigeClear/build.py`](../PrestigeClear/build.py)：

### 通用硬规则（两条路线都必须遵守）
1. **必须同时输出 `mod.ff` 与 `mod.iwd`**：OAT `Linker.exe` 打进 `mod.ff` 的 `image` 资产**不包含像素数据**，必须把 `images/<name>.iwi` 打入同级 `mod.iwd`（zone 头加 `>game,T6`、`>name,mod`、`>iwd,mod`），否则进游戏全黑。
2. **`--base-folder` 与外部引用**：`Linker.exe --base-folder` 必须指向包含 `raw\` 和 `zone_source\` 的父目录（如 `build\`），不可指到 `build\raw`；zone 中**非自建资产**必须写成外部引用（`image,,名` / `material,,名`），自建/覆盖资产写单逗号（`image,名` / `material,名`）。
3. **单 Mod 限制与合并**：Plutonium 一次只能加载一个 mod，最终需像 [`tools/PrestigeClear/merge_into_wf.py`](../PrestigeClear/merge_into_wf.py) 一样将该独立 mod 加入 `WeaponForge` 的 `merge_mods` 合并进 `mp_weaponforge`（切勿直接删除已有 mod 文件夹以防丢失 `mpStats`/`mpClassSets`）。
4. **贴图制作规范**：分辨率应为 2 的幂（推荐 `1024×1024`、`2048×1024` 或 `2048×2048`），经 `ImageConverter.exe --t6` 从 `.dds` 转 `.iwi`；`mipMap` 保持 `"disabled"`（DDS 仅生成 1 级 mip）即可避免 UI 模糊与额外显存占用。若改 Lua 脚本，注释保持纯 ASCII。

---

### 路线 A：`mod.ff` 同名资产覆盖 + `mod.iwd`（不改 Lua）
- **做法**：
  - 复制本地导出的 `orig/materials/menu_mp_soldiers.json` 到构建目录 `raw/materials/menu_mp_soldiers.json`。
  - 将目标背景图处理后输出为无压缩 RGBA8（推荐，避免渐变色带）或 DXT1/DXT5、仅 1 级 mip 的 `.dds`，用 `ImageConverter.exe --t6` 生成 `raw/images/menu_mp_soldiers.iwi`。
  - `.zone` 声明 `>game,T6`、`>name,mod`、`>iwd,mod`、`image,menu_mp_soldiers`、`material,menu_mp_soldiers`；`Linker.exe` 打包为 `mod.ff` + `mod.iwd`。
- **优点**：
  - 零 Lua 改动，不触碰全局 `ui_mp/t6/mainmenu.lua`。
  - 可直接通过 `WeaponForge` `merge_mods` 无缝合并进 `mp_weaponforge`，卸载 mod 即恢复原版背景。
- **注意点 / 局限**：
  - **会连带改变 Combat Record 默认图**：`crcareer.lua` 复用同一 `menu_mp_soldiers` 材质，生涯页面无截图时也会显示新图。
  - 屏幕上仍保留原版 `ui_smoke`（底部 10% 透明度飘动烟雾）与左上角 `BLACK OPS II / MULTIPLAYER` Logo（除非同时覆盖 `ui_smoke` / `menu_mp_title_screen*` 为全透明，类似 `PrestigeClear`）。
  - 必须维持 16:9 画面预先压扁为 1:1（若用 1024×1024 / 2048×2048），否则会被引擎 `(-640..640, -360..360)` 拉宽变形。

---

### 路线 B：Lua 覆盖 `ui_mp/t6/mainmenu.lua` + 新建独立 Material/Image
- **做法**：
  - 在 `mod.ff` + `mod.iwd` 中创建全新命名的资产（例如 `image,menu_mp_custom_bg` 与 `material,menu_mp_custom_bg`，避免与任何原版资产重名）。
  - 在 `ui_mp/t6/mainmenu.lua` 第 42 行把 `RegisterMaterial("menu_mp_soldiers")` 改为 `RegisterMaterial("menu_mp_custom_bg")`，并按需修改尺寸/锚点、透明度或隐藏 `ui_smoke` / 标题 Logo。
- **优点**：
  - 不污染 `crcareer.lua` 的默认生涯占位图。
  - 可自由控制显示布局（如按超宽屏比例调整坐标或改用全屏锚点、去掉 `ui_smoke` 与 `BLACK OPS II` 标题、调整按钮色调/位置）。
- **注意点 / 风险**：
  - **全局 Lua 覆盖非随 mod 开关**：若加载了不含 `menu_mp_custom_bg` 的其它 mod，主菜单背景会黑屏/缺失材质或触发 LUI 异常；因此该路线**依赖常驻加载包含该资产的合并 mod**。
  - 务必**基于 Plutonium 现有的 `mainmenu.lua` 修改**，保留菜单精简逻辑，不要覆盖为旧版 `patch_mp.ff` 逻辑。

---

## 6. 原版资产参数参考（由 OAT Unlinker 本地导出自 `ui_mp.ff`，不随仓库提供）

| 资产名 | 尺寸 | 格式 | 大小（字节） | 说明 |
|---|---|---|---|---|
| `menu_mp_soldiers` | 1024 × 1024 | DXT1（1 mip） | 524,416（DDS） | **MP 主菜单主背景原图（三名士兵）** |
| `menu_mp_title_screen` | 512 × 64 | DXT5（1 mip） | 32,896（DDS） | MP 主菜单标题 `BLACK OPS II` |
| `menu_mp_title_screen_mp` | 512 × 32 | DXT5（1 mip） | 16,512（DDS） | MP 主菜单副标题 `MULTIPLAYER` |
| `lui_bkg` | 1024 × 1024 | 无压缩 RGBA8（1 mip） | 4,194,432（DDS） | 大厅地球底层背景（`main.lua`） |
| `menu_mp_background_main` | 1024 × 1024 | DXT1（1 mip） | 524,416（DDS） | `ui_mp.ff` 遗留候选（BO1 CLASSIFIED） |
| `menu_mp_background_main2` | 1024 × 1024 | DXT1（1 mip） | 524,416（DDS） | `ui_mp.ff` 遗留候选（BO1 士兵） |
| `materials/*.json` | — | JSON | — | `menu_mp_soldiers`、`ui_smoke`、`lui_bkg`、`menu_mp_title_screen`、`menu_mp_title_screen_mp` 材质定义 |
