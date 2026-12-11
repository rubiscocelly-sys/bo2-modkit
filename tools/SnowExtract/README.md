# SnowExtract — UE4（Snowbreak）角色模型提取与 PMX 转换工具

> 基于 CUE4Parse（.NET 10）从用户本地已安装的 UE4.26 游戏 `.pak` 包中只读提取角色网格、贴图与材质属性，并转换为带标准 MMD 骨骼命名的 `.pmx` 文件，供 [`tools/CharForge`](../CharForge/README.md) 制作 BO2 多人玩家模型。

- UE4 资源结构与转换技术参考：[`skills/bo2-player-model/reference/snowbreak_extract.md`](../../skills/bo2-player-model/reference/snowbreak_extract.md)
- 角色进游戏完整工作流：[`skills/bo2-player-model/SKILL.md`](../../skills/bo2-player-model/SKILL.md)
- BO2 角色引擎上限说明：[`docs/limits.md`](../../docs/limits.md)
- 原始英文脚本速查：[`README.txt`](README.txt)

> [!IMPORTANT]
> **版权与密钥声明**：本仓库仅包含提取与格式转换脚本源码，**不分发任何游戏文件、模型/贴图、编译产物或 AES 密钥，也不提供获取 AES 密钥的方法**。请仅对您合法拥有的本地游戏安装进行个人学习/离线 Mod 研究使用。

---

## 1. 用途

- **核心解包（`Program.cs` / `SnowExtract.csproj` → `SnowExtract.dll`）**：基于 `CUE4Parse` 1.2.2，支持对 `.pak` 执行列表查询（`list`）、导出网格/贴图（`export`）、导出任意 uasset 属性 JSON（`json`）及原始文本/Lua 配置（`raw`）。
- **glTF → PMX 转换（`gltf2pmx.py`）**：合并身体、面部与附加部件，将 UE4 骨骼映射为标准 MMD 骨骼名，支持面部挂点矩阵（`face_socket.py`）、第二套 UV（`--uv1`）与无光照特效贴图烘焙（`fxbake.py`）。
- **批量提取与 Blender 预览**：提供面向默认战斗装、换装皮肤与宿舍服装的批量提取与 EEVEE 渲染脚本（`render_pmx.py`、`render_glb.py`）。

---

## 2. 依赖与编译

前置路径配置见 [`SETUP.md`](../../SETUP.md)。本工具所需依赖：

- **.NET 10 SDK**（用于从源码自行编译 `SnowExtract.dll`；仓库不包含 `bin/`、`obj/` 或便携版 SDK）：
  ```powershell
  cd tools\SnowExtract
  dotnet build SnowExtract.csproj -c Release -o bin\out
  ```
  > 注：`se.py` 默认尝试调用 `tools/_downloads/dotnet/dotnet.exe`；若使用系统已安装的 `dotnet`（在 `PATH` 中），可直接调用 `dotnet tools\SnowExtract\bin\out\SnowExtract.dll ...` 或将 `se.py` 中的 `DN` 改为 `'dotnet'`。
- **Python 3.10+** + `Pillow` + `numpy`（`pip install Pillow numpy`）
- **Blender**（推荐 4.x / 5.x，配置 `BO2_BLENDER` 或放入 `PATH`）：运行 `render_pmx.py`、`render_glb.py`、`facereg.py`、`girl_preview.py` 时需要
- **同级仓库工具**：批量转换脚本依赖同级 [`tools/CharForge`](../CharForge/README.md) 中的 `pmx.py`。

---

## 3. 用户自备输入

| 配置 / 文件 | 作用 | 配置方式 |
|---|---|---|
| `BO2_SNOW_PAKS`（`tools/config.local.json` 键 `"snow_paks"`） | 本地 UE4.26 游戏 `Content\Paks` 目录路径（只读访问） | 在 `tools/config.local.json` 中填写你本机的 `Paks` 路径，或设置环境变量 `BO2_SNOW_PAKS` |
| `BO2_MATERIAL`（`tools/config.local.json` 键 `"material"`） | 批量脚本导出 PMX / 贴图的目标根目录 | 在 `tools/config.local.json` 中填写本地输出目录 |
| `tools/SnowExtract/aes_key.txt` | 本地基础游戏加密 Pak 所需的 AES 密钥文件（单行，由用户自备） | 仅在需要读取加密基础 Pak 时由用户自行创建；`se.py` 运行时读取且绝不打印；**切勿提交到 git** |

---

## 4. 常用命令

```powershell
# 1. 编译 .NET 核心（首次使用或修改 Program.cs 后）
dotnet build tools\SnowExtract\SnowExtract.csproj -c Release -o tools\SnowExtract\bin\out

# 2. 通过 se.py 封装检索 / 导出（基础包自动读 aes_key.txt；--mods 读未加密 Paks\mods）
python -I tools\SnowExtract\se.py list "<regex>"
python -I tools\SnowExtract\se.py export "<regex>" <outDir>
python -I tools\SnowExtract\se.py json "<regex>" <outDir>
python -I tools\SnowExtract\se.py --mods export "<regex>" <outDir>

#    或直接使用系统 dotnet 调用已编译的 DLL：
dotnet tools\SnowExtract\bin\out\SnowExtract.dll list "<SNOW_PAKS>" "<regex>" --aes "<YOUR_KEY>"

# 3. 从骨骼 JSON 计算面部挂点矩阵（socket_face01 -> 12 个矩阵数值）
python -I tools\SnowExtract\face_socket.py <body.glb> <skeleton.json>

# 4. 将导出的 glTF 身体 + 面部合并转换为 PMX（含 MMD 骨骼名）
python -I tools\SnowExtract\gltf2pmx.py <body.glb> <face.glb> <out.pmx> --matrix "<12 numbers>" --parent head [--uv1 "<mat_regex>"]

# 5. （可选）烘焙无光照特效材质为 RGBA 贴图
python -I tools\SnowExtract\fxbake.py --white 0.05 --white-mix 0.45 --exposure 0.4 ...

# 6. Blender EEVEE 离线渲染预览 PMX / glTF
blender -b --python tools\SnowExtract\render_pmx.py -- <list_file>
```

### 其余批量脚本速查

| 脚本 | 用途 |
|---|---|
| `dorm_extract.py` / `dorm_suits.py` | 提取宿舍服装与扩展套装（`51 / 60 / 80 / 90 / 91`） |
| `card_extract.py` / `skin_extract.py` | 批量提取默认战斗装 / 换装皮肤并转换为 PMX |
| `dorm_overview.py` / `dorm_overview_suits.py` / `girl_preview.py` | 生成预览联系表 |
| `facereg.py` / `render_glb.py` | Blender 面部配准与头部特写预览（`FACEM=<matrix>`、`ZOOM=1`） |

---

## 5. 输出产物

- 单次提取：输出 `.glb` / `.gltf` / `.png` / `.json` 到用户指定的 `<outDir>`。
- `gltf2pmx.py`：输出可直接交给 `CharForge` 构建的 `.pmx` 与对应贴图。
- 批量脚本：默认输出到 `paths.MATERIAL`（`<BO2_MATERIAL>`）下的子目录与预览 PNG。

---

## 6. 限制与注意事项

- **强依赖 UE 4.26 特定版本目录布局**：`dorm_*`、`card_*`、`skin_*` 等批量脚本针对特定版本的 UE4.26 游戏 Pak 路径与命名规则编写，游戏大版本更新后可能需要自行调整匹配规则。
- **左右镜像自检**：`gltf2pmx.py` 转换完成后务必验证**左手腕 `x > 0`**（需做一次镜像），否则进 CharForge 后左右会反。
- **预览渲染缓存不自动失效**：重做 PMX 后若要重新运行 `girl_preview.py`，须先移走旧的 `*_front.png` / `*_back.png`。
- **面部挂点缺失处理**：若某个换装骨骼 JSON 缺少 `socket_face01`，需借用同角色其他同体型版本的面部矩阵，并用头部特写图核对额头与发际线接缝。
