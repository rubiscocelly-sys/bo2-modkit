RequiemExport - 把本机的脚本 / mod 导出成安卓 T6Requiem 能用的目录
=====================================================================
快速上手与 patch_guest.py 说明见 tools/RequiemExport/README.md。

T6Requiem 读取的东西都相对于启动器里选的「游戏文件夹」，没有 storage\t6\：
  scripts\mp\*.gsc、scripts\zm\*.gsc   自动执行脚本，必须是编译后的（本工具用 gsc-tool 编译）
  mods\<名字>\mod.ff / mod.iwd / mod.json   游戏里控制台 loadmod <名字>
  raw\ui_mp\...lua                        Lua 覆盖
细节见本文件下半部分「兼容性与引擎笔记」。全部来自对 APK 的静态分析，还没在手机上全量实测。

用法（在本文件夹里运行，需先配置 BO2_GAME 与 BO2_GSC_TOOL）：
  python -I requiem_export.py --list                         列出可导出的脚本和 mod
  python -I requiem_export.py --mods mp_cardtest             脚本 + 一个 mod（第一次测试推荐）
  python -I requiem_export.py --mods mp_weaponforge mp_mw3_weapons_lite   多个 mod
  python -I requiem_export.py --all-mods                     全部 mod
  python -I requiem_export.py --lobby-lua ...                再加上 17 人机大厅菜单（可能和 Requiem 自己的菜单冲突）
  python -I requiem_export.py --skip-scripts bots_dummy.gsc  不导出某个脚本
  python -I requiem_export.py --no-scripts                   不导出脚本
  python -I requiem_export.py --with-game ...                连游戏本体一起复制（zone\all、zone\english、sound、video + 根目录 localization*.txt，约 22 GB）
  python -I requiem_export.py --dry-run ...                  只显示会写什么
  --out <目录>  输出目录（不能放在游戏目录里面）

- 再次运行是增量的：没变的文件不重写；上次导出过、这次没选的文件会删掉
  （只删 requiem_manifest.txt 里登记过的文件，别的东西不动）。
- mod 只复制 mod.ff / mod.iwd / mod.json，不带游戏写进 mod 文件夹的玩家数据。
- storage\t6\ui、ui_mp 下其他非自改 Lua 会和 Requiem 自己的菜单重叠，不导出。
- 导出目录里的 README_Requiem.txt 写了手机上的放法。

手机上：
  1. 游戏文件夹里先放好 PC 版 zone\all、zone\english、sound、video 和根目录的
     localization.txt / localization_mp.txt / localization_zm.txt（少了 localization_mp.txt
     点 MULTIPLAYER 会闪一下就回启动器）；
  日志：游戏文件夹里的 t6requiem_log.txt（每次启动覆盖）。
  2. 把导出目录里的全部内容合并进同一个文件夹；
  3. Requiem 启动器选这个文件夹；只能离线 / 私人比赛（联机匹配时自定义脚本会被禁用）。
出问题时按 raw\ -> mods\ -> scripts\ 的顺序拿掉来定位，排查启动器日志里 [scripts] / [mods] 开头的行。

兼容性与引擎笔记（2026-11-12 静态分析 APK v2.3.0-beta，状态：未在手机上全测）
------------------------------------------------------------------------------------------
- T6Requiem（SoldadoGhost/T6Requiem-APK，只发 APK，无源码）= PC 版 exe 的 Ghidra 反编译移植，ILP32 AArch64 + DXVK/Vulkan，
  用 Steam PC 版游戏文件。guest 引擎 assets/guest/t6mp_guest.elf 带符号。
- 启动器选游戏文件夹（要有 zone/、main/、players/、mods/ 或 t6mp.exe/t6zm.exe 之一）= 引擎的 exe 目录 / fs_basepath。
- 实现了 Plutonium 的功能：replacefunc/getfunction/getfunctionname/getdetour/disabledetouronce、cmdexec、isdedicated、
  setclientdvar(s)、tell、bot*override/botmeleeparams、loadmod/unloadmod/reloadmod/listmods、fs_game mods/<名>。
  本项目脚本用到的扩展函数都有。
- 目录（相对游戏根目录，没有 storage\t6\）：
  - scripts\mp|zm\*.gsc（+ 按地图子目录），搜索根依次：根目录、mods\<fs_game>\、raw\、usermaps\<图>\；main/init 同 Plutonium。
    必须是编译后的 GSC（gsc-tool -m comp -g t6 -s pc，启动器自带同一个 gsc-tool 可「编译文件夹」）。联机匹配时禁用自定义脚本。
  - mods\<名>\mod.ff（或 mod_load.ff / mod_patch.ff）、*.iwd、images\*.iwi、mod.json。
  - Lua 覆盖：先找 raw\<路径>，再走文件系统（含 fs_game 和 iwd）；内置 HKS 编译器（源码 Lua 可用）。Requiem 自己的
    内置 Lua 会挂钩 CoD.PrivateGameLobby；和 privategamelobby_project.lua 覆盖实测能共存（17 人机大厅菜单 +
    Requiem 的 MODS 按钮）。
  - 贴图覆盖：images\ 或 raw\images\*.iwi。
- 日志：游戏文件夹根目录 t6requiem_log.txt（每次启动覆盖，MTP 可直接拷回电脑）。
- 坑（实测）：游戏根目录要有 localization_mp.txt（还有 localization.txt、localization_zm.txt），缺了启动器拒绝启动引擎
  （engine cannot read the game folder，表现为点 MULTIPLAYER 闪一下就回来）。日志里
  main/iw_07.iwd -> 只是路径映射，不是错误。
- 换 mod（实测）：MODS 菜单 / loadmod 把 mod 名写进 mods\active_mod.txt，再尝试 ShellExecute 重启 exe，安卓不支持
  （日志 Could not start a new instance; restart the game by hand ...）。要手动把 App 完全划掉再开，启动时按
  active_mod.txt 加载；unloadmod 同理（或删掉 active_mod.txt）。MODS 菜单里的名字/说明来自 mod 文件夹里可选的
  modload.txt（<= 4096 字节）。

image 池 5376 的问题与补丁（仅离线 / 私人比赛使用）
- PC 上旧版 Plutonium 同样没扩 image / material 池（5376 / 4992；r5369 已原生翻倍）。
  Requiem 扩了 weapon/xmodel/xanim/techset/fx 等（日志开头 asset pool 'x': a -> b），没扩 image。
- 2026-11-12 实测：大型合并 mod 在 mp_la 加载时 Com_ERROR: Exceeded limit of 5376 'image' assets（一直卡加载界面）。
  mod.ff 里自带的 image 全部占池（image,,名字 这样的引用不占），当时合并 mod 有 338 个自建 image。
  池内常驻约 3640（common_mp 1522、code_post_gfx_mp 1298、patch_mp 708、其他约 110）+ 地图 + 两个阵营 + mod；
  各图自带 image：village 1374、vertigo 1334、takeoff 1303、nightclub 1287、frostbite 1279、la 1248、castaway 369；
  阵营 82~135（multiteam 251~285）。估算 mod 自带 image 上限：全图通用约 160（最紧 mp_village），只看 mp_la 约 300。
- 扩 image 池的办法：Requiem 的 DB_Init 按 DB_Init()::s_grow（guest va 0x11f0c38，只读段 va = 文件偏移）里 15 组
  (XAssetType, 倍数) 放大池；第 4 组 (30, 2) 在 MP 里不起作用，改成 (8 = image, 2) -> 5376 -> 10752。
  类型号（原版 t6mpv43.exe 池大小表）：[0]64 [1]physpreset 65 [4]xanim 5200 [5]xmodel 1400 [6]material 4992 [7]techset 2048
  [8]image 5376（t6zmv41.exe image 5248）。
  - v1（只改 s_grow）实测失败：UI 大面积不显示，日志 2741 条 ERROR: image '...' is missing。原因：IPak 流式加载的 4 个函数
    （IPak_CompareImageOffsets / CompareImagePartHashes / BuildAdjacencyInfo / InvalidateImages）经 GOT 槽 0x1955df8
    直接读静态 g_GfxImagePool，数量也写死（mov w0,#0x1500；InvalidateImages 是 #0x380 x 展开 6）。
  - v2（22 处 GOT 读取改读 DB_XAssetPool[8]（0x1bada00），两个循环数翻倍；邻接表在 g_fileBuf 里放得下 0x11500 个 int16）：
    2026-11-12 实测可正常运行，mp_weaponforge 能进图，UI 正常。v2 只改 92 字节。
  - v3（2026-11-14）：同时将 material 池 4992 -> 9984（改 s_grow[14] + 重写 Material_Sort 防止 rgp.sortedMaterials 越界 +
    跳过 ghidra_check_material_pool），详见 patch_guest.py 顶部注释。
  - 脚本：python -I patch_guest.py <APK|elf> <输出.elf>（校验原 guest sha256，仅支持 APK v2.3.0-beta）。
    加载方式：host 自带环境变量 T6_GUEST_ELF_MP 覆盖 guest 路径，
    启动器「设置 -> 环境变量」填 T6_GUEST_ELF_MP=/storage/emulated/0/<游戏目录>/<elf 名>，不用重签 APK。
  - 教训：以后扩别的池，先查有没有代码绕过 DB_XAssetPool 直接读静态池，以及有没有按池序号下标的静态数组（见 plugins/PoolExpand）。
