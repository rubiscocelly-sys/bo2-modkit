红白迷彩 mp_redwhite（v1.3，2026-11-16：FN57 改回两层 + 关 useColorMap，v1.3 待实机复验）
==============================================================
（前置依赖与 shared/ 原版资产解包命令见上一级 tools/Camo/README.md）

替换 DLC 页的「CE Digital」（camo_collectors）：A 层 = 喷漆纯白，B 层 = **烤红金属**。

v1.3 改了什么（2026-11-16，黑金迷彩实测后回头修）
- v1.2 的「FN57 只吃 camo 层 0」是**误判**。真因：FN57 原版黄金槽第 2 层 useColorMap = true
  （画武器自己的颜色贴图），被照抄了，所以写在层 1 的滑块显示原厂黑；48 个资产里只有它。
- 现在所有层 useColorMap 强制 false；三把手工分区（fiveseven / ballista / scarh）改回真正的两层：
  白 -> 层 0，红 -> 层 1，迷彩材质后缀 = 层内位置（原版全是这个规律）。

v1.2 改了什么（其中 FN57 的结论已被 v1.3 推翻）
- SCAR-H 的 A/B 反了：通用分区照抄到第 3 槽，而该槽层序与金色相反。改成用**金色自己的层序**
  （{"gold": True}：层 0 → 白，层 1 → 红）。
  → 由此得到经验：pick_source 选分区要**核对层序**，不能只看覆盖槽数。

v1.1 改了什么
- 第一版 B 层亮绯红 (222,38,62)/光泽 242 偏像红宝石/通透 → 换烤红：
  选中色 (198,26,48)、spc (234,31,57)、光泽 232、底色 (83,11,20)，降光泽压掉玻璃感。

做法
- CE Digital 原本是图案型（weaponoptions: camo_collectors,0,14 -> camoSets[14]），没有 A/B 层。
  改成材质型：camo_collectors,1,13 -> camoMaterials[13]（原版第 13 槽是僵尸侧悬空的
  mtl_weapon_camo_3layer / zmb_dlc4_alt，MP 里选不到；空槽 4 / 9 / 13，蓝白用了 9）。
- 分区：
    * 默认 42 把：照抄该枪自己的某个原版双层迷彩（优先黄金）。
    * 手工（build.py 的 PARTITION）：
        camo_fiveseven  white=[camo1]            red=[camo2, camo3]
        camo_ballista   white=[camo1, scope_camo1] red=[camo2, camo3, scope_camo2]
        camo_scarh      gold=True（层 0 白 / 层 1 红，即金色原序）
  Ballista 这套等于原版金色（槽 1）的分法。
- 12 个新材质 mtl_weapon_camo_redwhite[_1.._3|_attach*] / _alt...（克隆 mtl_weapon_camo_gold）。
- 6 张 128x128 贴图：A col (238,239,242) / spc (58,58,60) gloss 120；B col (83,11,20) /
  spc (234,31,57) gloss 232，均带 ±7% 横向拉丝。规格同黄金：DXT1 11064 / DXT5 22000 / BC5 22020，8 mip。
- 缩略图同名覆盖 menu_camo_bo2_collectors_pattern（256x128 DXT1）；attachmenttable 第 3 列 = "RED WHITE"。

分区粒度的硬限制（实测，改不动）
- 材质是按位置编号的（camo1/2/3），一把枪只有 3~6 个可用材质，所以「某个零件单独红」只能做到材质级：
    FN57   : 弹匣 / 弹匣释放钮 与枪身框架同一个材质(camo1) -> 只能跟框架一起白或一起红。
    Ballista: 两脚架与枪身同材质(camo1) -> 跟枪身白；瞄准镜架与镜体同材质(scope_camo1) -> 跟镜体白；
              机瞄(sights)未进迷彩（原版金色也不含它），保持原色。
- 想整体翻面（框架红/滑块白，或镜子整体红）只需改 build.py 的 PARTITION 再构建一次。

构建 / 安装
    python -I tools\Camo\redwhite\build.py [--install]
  Linker 0 warnings 0 errors；回读 camo 48、stringtable 2、自建 image 7 + 共用 2。
  产物安装至 <BO2_GAME>\storage\t6\mods\mp_redwhite（mod.ff ~131 KB / mod.iwd ~3 KB）。卸载只删 mod.ff / mod.iwd / mod.json。
  依赖 tools\Camo\shared（dxt.py 及用户解包的原版资产）。

工具
  build.py            一条龙（贴图→DDS→IWI→改 48 个 camo 资产 + 2 张表→Linker→回读→--install）
  tools\showcase.py   多枪验收场景 + 渲染
  tools\blender_scene.py  单枪（M27）验收场景
  tools\preview_gun.py    按 build 出来的 json 还原某把枪的迷彩长相（诊断分区用）
  tools\matiso.py / matsheet.py  逐材质高亮 / 伪色，认件用
  tools\render_candidates.py / candidate_sheet.py  候选 look-dev

未实测说明
  - 第一版已实测；v1.3 对 FN57 与两层结构做了一致性修复，实机亮度/反光与 Ballista 比例可按需微调。
  - 案例文档：skills/bo2-custom-camo/cases/redwhite.md
