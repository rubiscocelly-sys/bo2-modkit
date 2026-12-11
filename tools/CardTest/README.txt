CardTest - 名片（calling card）+ 徽章（emblem）测试件，mod = mp_cardtest
====================================================================

状态：mp_cardtest（名片 Hexed 替换 + 三层徽章）用户实测全部正常（2026-11-11，镜像版也正常）。
快速上手与输入准备见 tools/CardTest/README.md。
WeaponForge 合并安装（cardpack.py）的机制和规则在 tools/WeaponForge/DEV_NOTES.md 第 6 节。

机制摘要
- 名片 = 徽章背景：patch_mp.ff 的 mp/emblemsorbackings.csv（575 个 background 行）-> 材质 em_bg_* / emblem_bg_*。
  Hexed = emblem_bg_default（默认名片，在 code_post_gfx_mp.ff，DXT1）；人多时局内播报/击杀回放里会退回 Hexed，
  所以替换 Hexed 能让这些地方也显示自定义图片（另见 plugins/CallingCard/r5369_cardfix）。同名 image + material 写进 mod.ff / mod.iwd 即可覆盖原版。
  512x128 DXT1 与左右镜像版均实测正常。
- 徽章图标在 csv 的 icon 行（261 个），没有材质，引擎按名字直接画 em_* 图片（原版 128x128 无压缩 RGBA，
  形状遮罩在 R=G=B，alpha 全 0，颜色来自图层颜色）-> 一个图层只能单色，多色图拆成多个遮罩图层。
  mp_cardtest 示例替换 em_square_full（整体轮廓，米白 242/226/199）、em_circle_full（橙 218/110/62）、
  em_heart_full（黑 39/26/21），编辑器里用「复制图层」保持位置再换图标、换颜色。
  em_circle02_full 全彩 RGBA 实验结论：透明部分有效、颜色无效。
- 建议：原版徽章编辑器支持 32 层；优先替换 GEAR 分类（csv weapon，em_weapon_*）图标。

文件
  build.py                 名片 + 徽章一起构建（路径相对）：python -I build.py，输出 work\zone_out\cardtest
  cardtest_res.py          只重建名片，任意 4:1 分辨率/源图/valign/mip（不动大构建）：--size 1024x256 --mip disabled --src X.png
  build_weapon_cards.py    把 csv 里 117 个 weapons 类别名片全部换成 3:1 图片（走 cardpack.card_image_from，
                           输出 work_weapons\，默认装到 mp_cardtest；--no-install 只构建）。
                           ** 注：该脚本与 1920x480 批量名片为后期新增（2026-11-15），未进游戏完整验证 **
  emblem_bg_default.json   材质模板
  emblem_colors.json       三层徽章颜色配置（cardpack.cardtest_cfg() 读取）
  （需本地自备，不随仓库提供：card_512.png、emblem_source.webp、stock_icon_header.dds）

安装：mod 在 <BO2_GAME>\storage\t6\mods\mp_cardtest\（mod.ff + mod.iwd + mod.json，其余是游戏写的玩家数据，不要删）。
在 WeaponForge「模组管理」里它是父条目「mp_cardtest（名片 + 徽章）」，含名片/徽章两个子开关。
