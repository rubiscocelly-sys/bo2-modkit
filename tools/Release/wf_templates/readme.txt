WeaponForge（mp_weaponforge）—— 离线一键安装说明（模板，面向旧版 r4047）
====================================================================

内容：mp_weaponforge 总合并包（无限冲刺、食腐鸟、自定义人物、动作包、MW3 武器、迷彩、
名片/徽章、狙击圈、双持+配件、主菜单背景等）+ 17 人机 + 电视制导标枪 + 发枪脚本 +
PoolExpand 资源池扩容。全部在一个安装包里，不用另装别的。

适用环境：使用 Plutonium r4047 目录布局（含 bin4047\、storage\t6\）的离线多人环境。
         不适用于官方 Plutonium r5369 或其他客户端（t6rmp / Redacted）。

一、安装（3 步）
  1. 先完全关掉游戏（包括 Plutonium 进程）。游戏开着时替换 mod 文件，再进游戏会崩溃。
  2. 把「WeaponForge_一键安装.exe」复制到游戏根目录，双击。
     解压路径保持默认（就是 exe 所在目录），点「解压」；问是否覆盖时选「全部是」。
  3. 双击游戏根目录里的「WeaponForge_检查安装.bat」，全部显示 [OK] 就装好了。

二、进游戏
  以 Plutonium（r4047）多人模式启动 → 主菜单「模组 / MODS」→
  选 mp_weaponforge → 确认加载。人物按阵营自动替换，自定义配装里可选自定义武器。
  第一次加载是新存档，可在控制台按需解锁等级与配装。

三、装了哪些东西
  storage\t6\mods\mp_weaponforge\     mod.ff / mod.iwd / mod.json / mpl_merged.all.sabl（+ sound\ 一份）
  bin4047\faultrep.dll + poolexpand.ini   PoolExpand 资源池扩容（必须）：武器/弹匣表搬迁、
        image/material 池 x2、XAsset 条目池 65536。不装会内存损坏或崩溃。
        只能放 bin4047\；删掉 dll 就还原。只供离线用，不要联网对战。
  storage\t6\ui_mp\t6\menus\checkclasses.lua   （必须）去掉自定义武器回大厅被重置的限制
  storage\t6\ui_mp\t6\hud\class.lua            （建议）枪图标为空时不报错；原版备份在 _weaponforge_backup\
  storage\t6\ui_mp\t6\menus\privategamelobby_project.lua   大厅人机设置 17 人版菜单；原版已备份
  storage\t6\scripts\mp\ 下的脚本：
    charforge.gsc            人物按阵营/兵种映射
    weaponforge_sprint.gsc   无限冲刺
    scav_tweak.gsc           食腐鸟补下挂榴弹 + 爆炸击杀掉包
    weaponforge_dwvariant.gsc  双持 + 配件
    tvjavelin.gsc            电视制导标枪（发射后视角切到弹头，鼠标操控，松开再按一次空中引爆）
    charface.gsc             人物面部表情（待机/眨眼/开火/近战/受伤/死亡表情；客户端部分在 mod.ff 里，
                             加载 mp_weaponforge 自动生效。控制台 set scr_charface 0 可关）
    give_weapon.gsc          控制台发枪（房主，不用 sv_cheats）：
                               set give_weapon 12     拿 12 号武器
                               set give_weapon 38d    双持版（34-43 号手枪类）
                               set give_weapon next   下一把（prev = 上一把），可绑键：
                               bind F5 "set give_weapon next"
                             编号表见「WeaponForge_武器编号.txt」
    bots.gsc / bots_17.gsc / bots_melee.gsc   17 人机（房主 + 17 = 18 人上限）、每个人机
                             难度单独算、近战距离调整。bots.gsc 替换原文件（原版已备份）。
  _weaponforge_backup\     原版 class.lua / bots.gsc / 大厅 lua 备份 + 文件校验清单

四、标枪制导控制台参数（一般不用动）
  set scr_tvjavelin 0            关掉电视制导，标枪变回普通直射
  set scr_tvjavelin_speed 600    导弹速度
  set scr_tvjavelin_turnrate 140 每秒最大转向角度
  set scr_tvjavelin_smooth 0.4   转向平滑
  set scr_tvjavelin_camview 0    镜头放在导弹后面（默认 1 = 弹头视角）
  set scr_tvjavelin_ovl_aspect 2.333   屏幕不是 16:9 时填 宽/高
  人机用标枪还是原版直射。

五、覆盖安装 / 升级
  不用先卸载，关游戏后重新运行安装包，覆盖选「全部是」。存档（mpStats / mpClassSets）
  不在安装包里，不会被动。检查安装显示 [不一致] 说明覆盖时选了「否」，再装一次选「全部是」。

六、卸载
  关游戏 → 双击「WeaponForge_卸载.bat」。存档不会删；不要整个删 mods\mp_weaponforge 文件夹。

七、注意
  - 游戏路径不要有中文。
  - 游戏一次只能加载 1 个 mod，所以人物/武器/迷彩都已合并在 mp_weaponforge 里。
  - 武器总数接近引擎 256 上限，继续加枪前请检查余量。
