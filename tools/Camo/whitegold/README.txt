白金迷彩 mp_whitegold + 两个变种（2026-11-16 定稿；雪花白、暖沙白实测通过，贝母虹彩终版未实测）
==============================================================
（前置依赖与 shared/ 原版资产解包命令见上一级 tools/Camo/README.md）

替换 DLC 页的「Benjamins」（camo_benjamins）：A 层 = 细纹雪花白（抛光白大理石），B 层 = 黑金同款暗金。

做法（和黑金相同，只列不同点）
- Benjamins 是图案型（weaponoptions: camo_benjamins,0,19；两张表里同名）。改成材质型
  camo_benjamins,1,9 -> camoMaterials[9]（黑金用 4，错开，可合进同一个 mod）。
- 分区：**不再挑**，直接读 skills/bo2-custom-camo/partitions.json 里黑金验收过的整条 entry
  （层常量、标志、覆盖表），只把 {A}/{B} 换成 mc/mtl_weapon_camo_whitegold / _whitegold_alt。
- A 层 512x512、10 mip，平铺 3：
    col = tools\marble_white.py 的 1_snow v2/v3（冷白底 + 淡灰云雾 + 浅青灰烟纹，叠两层高斯晕染）
    spc = cand_tex\1_snow_spc.png；法线平。
- B 层与黑金逐字节相同（同一随机种子）：col (46,32,10)、spc (146,108,40)、光泽 222。
- 缩略图同名覆盖 menu_camo_mtx_ben（256x128）和 menu_camo_mtx_ben_32；标签 "WHITE GOLD"。

变种（都替换 Benjamins，互斥）
    python -I build.py --variant=snow|sand|pearl|calacatta [--install]
    snow -> mp_whitegold    sand -> mp_whitegold_sand    pearl -> mp_whitegold_pearl    calacatta -> mp_whitegold_calacatta

构建 / 安装
    python -I tools\marble_white.py cand_tex 512    （要 numpy；改石纹才需要）
    python -I build.py --variant=snow --install
  Linker 0 warnings 0 errors；回读 camo 48、stringtable 2、自建 image 8 + 共用 2。
  产物安装至 <BO2_GAME>\storage\t6\mods\mp_whitegold（mod.ff ~131 KB / mod.iwd ~112 KB）。卸载只删 mod.ff / mod.iwd / mod.json。

v1.1（2026-11-16，依据实机反馈）
- v1.0 实测亮度过高，A 层烟纹几乎不可见，Blender 预览则显得正常
  → **白色石材不能照搬黑石材的高光**：游戏把高光叠加在底色上，底色 237 + spc 96 / 光泽 250 直接溢出。
- 改动（tools\marble_white.py + build.py）：
    底色整体 ×0.91（TONE）：雪花白均值 237 -> 213；云雾对比 7 -> 10
    高光 spc (96,96,100) -> (52,52,54)（贝母 (58,58,60) ± 24 虹彩）；光泽 250 -> 236
    烟纹：颜色 (150,158,170) -> (92,100,116)、强度 0.62 -> 0.9、硬芯 0.12 -> 0.32、晕染略收窄
- 参照：蓝白迷彩实测通过的白漆是 col 238 + spc 58 / 光泽 120。

定稿与变种（2026-11-16）
- **雪花白 v1.1 实测通过** → 白色石材可用口径：底色均值约 213、spc 52、光泽 236。
- **暖沙白 v1.2 实测通过**：TONE 0.87、底色色调 (1, 0.955, 0.875)、沙斑 (-14,-30,-60)，均值 RGB (205,193,171)，spc (52,52,54) / 234。
- **贝母虹彩 v1.3（未实测）**：实测确认彩色高光贴图在游戏内有效；v1.3 取 v1.1（±24 亮处偏弱）与 v1.2（±36 过于明显）中间值：
    TONE 0.855（均值约 200）；底色虹彩幅度 13.5；高光 (59,59,61) ± 30；光泽 240。
- 阳光直射下浅色发亮属游戏光照与泛光特性，只能通过下调 marble_white.py 的 TONE 压暗底色。
- 案例文档：skills/bo2-custom-camo/cases/whitegold.md
