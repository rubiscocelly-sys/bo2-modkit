# MapPort 外部工具（第三方外部工具，需用户自行下载）

| 目录 | 来源 | 内容 |
|---|---|---|
| `OAT_BSP_2.0\` | https://github.com/LJW-Dev/OpenAssetTools/releases/tag/2.0（`OAT.BSP.v2.0.zip`，2026-08-08，GPL-3.0） | Linker / Unlinker / ImageConverter（BSP 分支），`BSP Util\` 教程 + `util.blend/glb` + 示例图 |
| `BO1-to-BO2-Porter\` | https://github.com/ShepFX/BO1-to-BO2-Porter（main 分支 zip，最后推送 2026-09-25，无许可证声明） | Nacht 作者的 Python / sh 流程脚本（光照烘焙、寻路、材质、道具），**只作参考，运行前先读代码** |
| `dl_oat_bsp_2.0\`、`dl_porter\` | 原始下载包 + 发布说明 | 下载时的 sha256：OAT zip `3867059B…E8E1F2`，Porter zip `25746717…E0C219D` |

**两套 OAT 不要混用**：武器 / 人物等现有工具链仍然用 `<OAT_341>\` 和 `OpenAssetTools\`；这里的 BSP 版只用来编地图。

## BSP Util 要点（摘自 `OAT_BSP_2.0\BSP Util\*.txt`）

- 输入：`zone_raw\<map>\bsp\map_gfx.glb`（画面）+ `map_col.glb`（碰撞，可选）。Blender 导出 glTF 二进制时要勾选：Remember export data、Custom properties、Punctual Lights、Full collection hierarchy。
- zone 文件：`>game,t6` + `>map,mp`。编译命令：`linker.exe --load "<BO2>\zone\all\mp_studio.ff" mp_test`（示例 MP 图借用 mp_studio 的资产）。
- 面类型用节点自定义属性 `type` 设置：lit_opaque / lit_transparent / emissive_opaque / emissive_transparent。碰撞用 `model` 属性设置：terrain（按三角形碰撞，**整张图最多 65535 个三角形**）或 brush（凸包）。
- 实体：内置实体有 `xmodel`（静态模型）、`spawnpoint`（MP 填 attacker / defender / all）；其他实体靠 `classname` 属性。
- 寻路：放 `node_pathnode`，**第一次载入地图时在控制台执行 `g_connectpaths 1`**。这需要 Plutonium r5140 以上，所以要用 r5369。
