黑金迷彩 mp_blackgold + 三个变种（v1.1 定稿，2026-11-16，四个 mod 全部实测通过）
==============================================================
（前置依赖与 shared/ 原版资产解包命令见上一级 tools/Camo/README.md）

替换 DLC 页的「Jungle Warfare」：A 层 = 黑郁冰花（抛光黑大理石），B 层 = 暗金。

做法
- Jungle Warfare 是图案型：weaponoptions 里叫 camo_mango（0,17），attachmenttable 里叫 camo_mtp
  （MPUI_MTP，两张表按顺序对应，名字不同）。改成材质型 camo_mango,1,4 -> camoMaterials[4]
  （原版第 4 槽 = zombies 材质，MP 没有选项引用；蓝白用 9、红白用 13）。
- 分区：默认照抄该枪某个原版双层迷彩（MP7 = 钻石槽 3：A = camo3+camo4 约 31%，B = camo1+camo2 约 68%）；
  fiveseven / ballista / scarh 沿用红白的手工分区（"white" = A 石材，"red" = B 暗金）。
- A 层贴图 512x512、10 mip（DXT1 174,904 / DXT5 349,680 / BC5 349,700）：
    col = tools\marble.py 的 1_marquina（炭黑均值约 27/255，云雾深浅 + 3 条细长白主脉 + 分叉 + 发丝纹，
          白脉 >0.1 的像素约 2.5%，四方连续）
    spc = RGB (92,92,96)、光泽 250（抛光石材：中性高光、最高光泽）；法线平。
  A 层 shaderConsts[0:2] 改成 3（TILE_A；黄金是 10 配 128 px 图）。（平铺系数已实测确认成立。）
- B 层贴图 128x128、8 mip：col (46,32,10)、spc (146,108,40)、光泽 222，±5% 横向拉丝。
  （原版黄金 spc (158,136,83)/247、col (21,20,13)：这里更暗、更饱和、光泽更低。）
- 缩略图同名覆盖 menu_camo_mtx_mil（256x128 DXT1，patch_ui_mp）和 menu_camo_mtx_mil_32（32x32，patch_mp）；
  attachmenttable 第 3 列 = "BLACK GOLD"。

构建 / 安装
    python -I tools\marble.py cand_tex 512     （要 numpy；改石纹才需要）
    python -I build.py --variant=marquina|inkjade|granite|portoro [--install]
  Linker 0 warnings 0 errors；回读 camo 48、stringtable 2、自建 image 8 + 共用 2。
  卸载只删 mod.ff / mod.iwd / mod.json。四个互斥（都替换 Jungle Warfare），配装数据按文件夹分开。

预览
  preview\a_layer_candidates.png   四种 A 层候选（最终选 1 黑郁冰花）
  preview\mp7_blackgold_34/side/detail.png、blackgold_mp7.blend（场景 BlackGold_MP7）  Blender 验收
  preview\classes\class_*.png      按枪械种类的效果图（灰色 = 该材质没进迷彩）

工具
  tools\marble.py             程序石纹（FFT 周期噪声做底 + 显式石脉游走，四方连续）
  tools\render_candidates.py  MP7 上渲染候选；tools\candidate_sheet.py 拼对比图
  tools\blender_scene.py      Blender 验收场景
  tools\class_row.py          按枪种横排（灯光瓦数按排长平方缩放，黑石材对曝光很敏感）

实测结论（2026-11-16，v1.1 四个 mod）
- 黑郁冰花：暗金到位，A 层纹理表现良好；FN57 修好，PDW-57 反转后更好，Ballista / SCAR-H 符合预期。
- 墨玉：和黑郁冰花的主要差别是镜面更明显。
- 炭黑花岗岩：颗粒不算明显，但增加了质感。
- 金丝黑玉：和 Blender 预览一致。
- 由此确认：A 层平铺系数 3（shaderConsts[0:2] 确是平铺）、石材 spc 84~102 / 光泽 238~252、暗金 spc (146,108,40) / 222 都可直接复用。

分区来源统计（48 个 camo 资产 = 40 把武器/装备 + 8 个瞄具）
- 手工 4 个：fiveseven、ballista、pdw57（按零件挑的）、scarh（用原版黄金的分法和层序）。
- 自动 36 把：照抄该枪自己的某个原版双层迷彩（MP7 = 钻石槽）。
- 瞄具 8 个：固定照抄黄金。

v1.1（2026-11-16，依据实机反馈）
- FN57 曾显示错乱的武器自身贴图：原因是 FN57 原版黄金槽第 2 层 useColorMap = true（48 个资产里只有它）。
  build.py 现将所有层的 useColorMap 强制为 false。
- 手工分区改回真正的两层（A -> 层 0，B -> 层 1，材质后缀 = 层内位置，和原版一致），不再压进层 0。
- PDW-57 反转：A = camo2+camo3，B = camo1+camo4。
- 变种（都替换 Jungle Warfare，互斥）：python -I build.py --variant=<名> [--install]
    marquina -> mp_blackgold（最终版，黑郁冰花）      build\           textures\
    inkjade  -> mp_blackgold_jade（墨玉）             build_inkjade\   textures_inkjade\    spc (100,102,106)/252
    granite  -> mp_blackgold_granite（炭黑花岗岩）    build_granite\   textures_granite\    spc (84,84,86)/238
    portoro  -> mp_blackgold_portoro（金丝黑玉）      build_portoro\   textures_portoro\    spc (92,92,96)/250
  石纹源图在 cand_tex\<n>_col.png（build.py 直接读这里）；B 层、分区、表、缩略图构图完全相同。
- --install 在游戏运行且目标 mod 已有 mod.ff 时拒绝覆盖。
- 案例文档：skills/bo2-custom-camo/cases/blackgold.md
