蓝白迷彩 mp_bluewhite（2026-11-15，实机验收通过，已定稿）
====================================================
（前置依赖与 shared/ 原版资产解包命令见上一级 tools/Camo/README.md）

替换 DLC 页的「Elite Member」（camo_elite1）：A 层 = 白色喷漆，B 层 = 深海军蓝金属。

做法
- Elite Member 原本是图案型（weaponoptions: camo_elite1,0,15 -> camoSets[15]），没有 A/B 层。
  改成材质型：camo_elite1,1,9 -> camoMaterials[9]（原版第 9 槽是僵尸侧悬空材质 zmb_dlc2，MP 里选不到）。
- 48 个 camo_<枪> 的 camoMaterials[9] 重写：A/B 分区照抄该枪某个原版双层迷彩（优先黄金；
  黄金没有 B 层的枪换别的双层迷彩；8 个瞄具固定用黄金分区，多数只有 A 层 = 全白）。
  M27：A = 本体 + camo3 + grip（约 68%），B = camo2 + grip_camo2 + camo4（约 32%）。
- 12 个新材质 mtl_weapon_camo_bluewhite[_1.._3|_attach*] / _alt...（克隆 mtl_weapon_camo_gold，只换 3 张图）。
- 6 张 128x128 贴图（规格同黄金：col DXT1 11064 B、spc DXT5 22000 B、nml BC5 22020 B，8 mip）：
    A  col (238,239,242)   spc (58,58,60) gloss 120    法线平
    B  col (9,24,68)       spc (24,66,170) gloss 235   法线平，col/spc 带 +-7% 横向拉丝
- 选单缩略图：同名 image menu_camo_elite_pattern（256x128 DXT1）；attachmenttable 标签改成 "BLUE WHITE"
  （DLC 页的标签是否读这一列未确认）。

构建 / 安装
    python -I tools\Camo\bluewhite\build.py [--install]
  依赖 tools\Camo\shared（dxt.py、用户解包的原版 camo json、黄金材质模板、共用贴图、mp 表格）。
  Linker 0 warnings 0 errors；回读 camo 48、stringtable 2、自建 image 7 + 共用 2。
  产物安装至 <BO2_GAME>\storage\t6\mods\mp_bluewhite（mod.ff ~130 KB + mod.iwd ~3 KB + mod.json）。
  卸载只删这三个文件。

预览
  bluewhite_m27.blend（场景 BlueWhite_M27，EEVEE，4 盏面光 + 渐变世界），preview\m27_bluewhite_34.png，
  preview\blue_candidates.png（4 种蓝候选，最终选用 3 深海军蓝）。
  Blender 是 PBR 近似，实机是假金属着色器，以进游戏为准。

实测结论（2026-11-15）
  - 图案型改指材质型槽 9 实机生效；白漆 / 蓝金属亮度合适。
  - 注意：太阳直射下白漆会发亮。
  - 同一槽 9 之后也被白金迷彩（mp_whitegold 系，Benjamins）使用；单独加载互斥，不冲突。
  - 全流程案例：skills/bo2-custom-camo/cases/bluewhite.md
