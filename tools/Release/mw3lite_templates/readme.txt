MW3 武器合集（mp_mw3_weapons_lite）—— 离线一键安装说明（模板，面向旧版 r4047）
==========================================================================

更新要点：
  - 消音器修复：所有 MW3 武器装消音器后，枪声 / 枪口火光覆盖恢复正常。
  - 发枪指令 give_weapon 默认给带消音器的版本（支持消音器的枪）；要无消音器版本写 12n，
    或 set give_weapon_sil 0 让默认变回无消音器。
  - 标枪（Javelin，发枪编号 47）支持电视制导：开火后视角切到弹头上，
    用鼠标操控飞行，松开开火键后再按一次可以空中引爆（见下文 tvjavelin.gsc）。
  - 修正 1887 / KSG / SPAS-12 / Striker 的镭射瞄具位置。

适用环境：使用 Plutonium r4047 目录布局（含 bin4047\、storage\t6\）的离线多人环境。
         不适用于官方 Plutonium r5369 或其他客户端（t6rmp / Redacted）。

一、安装（3 步）
  1. 先完全关掉游戏（包括 Plutonium 进程）。
  2. 把「MW3武器合集_一键安装.exe」复制到游戏根目录，双击。
     解压路径保持默认（就是 exe 所在目录），点「解压」；问是否覆盖时选「全部是」。
     （如果双击后路径不是游戏根目录，手动改成游戏根目录。）
  3. 双击游戏根目录里的「MW3合集_检查安装.bat」，全部显示 [OK] 就装好了。

  覆盖安装 / 从旧版升级：
  - 不用先卸载，直接按上面 3 步再装一次。一定要先完全关掉游戏：游戏开着时替换 mod 文件，
    再进游戏会崩溃。
  - 解压时问「是否覆盖」选「全部是」。选了「否」的话旧文件还在，检查安装会显示 [不一致]，
    再运行一次安装包选「全部是」就行。
  - 存档（mods\mp_mw3_weapons_lite 里的 mpStats / mpClassSets，配装和等级）不在安装包里，
    覆盖安装不会动它们，升级后配装还在。
  - _mw3lite_backup\ 里保留的是原版 class.lua，覆盖安装后仍可用于卸载还原。

二、进游戏
  以 Plutonium（r4047）多人模式启动 → 主菜单「模组 / MODS」→
  选 mp_mw3_weapons_lite → 确认加载 → 自定义职业里就能选 MW3 武器。

三、装了哪些东西（为什么需要）
  storage\t6\mods\mp_mw3_weapons_lite\   mod 本体：49 把 MW3 移植武器
        mod.ff / mod.iwd / mod.json / mpl_merged.all.sabl（+ sound\ 里一份同样的音效库）
  bin4047\faultrep.dll + poolexpand.ini   PoolExpand 资源池扩容（必须）：
        49 把枪的弹匣/弹药表超过原版 256 格，不扩会踩坏内存（迷彩全失效、名片异常、
        预览棋盘格甚至崩溃）；同时把 image/material 池 ×2、XAsset 条目池扩到 65536。
        只能放 bin4047\。删掉这个 dll 就还原。只供离线用，不要联网对战。
  storage\t6\ui_mp\t6\menus\checkclasses.lua （必须）原版回大厅时会把 statstable
        序号 ≥60 的自定义武器重置成默认枪，这个覆盖去掉了这条限制。
  storage\t6\ui_mp\t6\hud\class.lua （建议）在原文件基础上加了防护，
        自定义枪图标为空时不报 LUI_ERROR。原文件备份在 _mw3lite_backup\。
  _mw3lite_backup\  原 class.lua 备份 + 文件校验清单。
  storage\t6\scripts\mp\give_weapon.gsc （方便逐把检查）控制台发枪指令，房主用，不用开 sv_cheats：
        set give_weapon 12      拿到 12 号武器（替换手里的枪、补满弹药）
        set give_weapon 38d     双持版（只限 34-43 号自动手枪 / 手枪）
        set give_weapon next    下一把（prev = 上一把），可以绑键：
        bind F5 "set give_weapon next"
        编号表见「MW3合集_武器编号.txt」。
  storage\t6\scripts\mp\tvjavelin.gsc  电视制导标枪。只在加载 mp_mw3_weapons_lite 时生效，
        别的 mod 或不加载 mod 时什么都不做。
        用法：标枪开火（导弹外观是北极星导弹）→ 视角切到弹头上（盖一层 XM25 风格的瞄准框），鼠标移动 = 导弹转向；
        撞到东西、飞 12 秒、或者松开开火键后再按一次（空中引爆）时爆炸，伤害和击杀都算标枪。
        飞行时人站在原地不能动、也不会开枪，会被打；导弹炸了就回到自己身上。移动键（WASD）不能控制导弹。
        人机用标枪还是原版直射。
        控制台可调（一般不用动）：
        set scr_tvjavelin 0            关掉电视制导，标枪变回普通直射
        set scr_tvjavelin_speed 600    导弹速度（MW3 原版 600）
        set scr_tvjavelin_turnrate 140 每秒最大转向角度
        set scr_tvjavelin_smooth 0.4   转向平滑（1 = 不平滑，越小越稳但越跟手慢）
        set scr_tvjavelin_camview 0    镜头放在导弹后面（默认 1 = 弹头视角）
        set scr_tvjavelin_ovl_aspect 2.333   屏幕不是 16:9 时填 宽/高，瞄准框比例才对
        set scr_tvjavelin_overlay none 去掉瞄准框（下一局生效）
        set scr_tvjavelin_model t6_wpn_launch_smaw_missile   导弹外观换回 SMAW 火箭弹（默认是北极星导弹，下一局生效）
        set scr_tvjavelin_trail none   去掉导弹尾焰（默认是北极星导弹的尾焰，下一局生效）

四、可选：附加_17人机_一键安装.exe
  同样放游戏根目录双击解压。效果：人机可以加到 17 个（房主 + 17 = 18 人上限）、
  每个人机难度单独算、近战距离调整、大厅人机设置菜单换成 17 人版。和武器合集无关，
  不装也能玩。卸载：双击「附加_17人机_卸载.bat」。

五、卸载
  关游戏 → 双击「MW3合集_卸载.bat」。mod 文件夹里的存档（mpStats 等）不会删。
  注意：不要整个删 mods\mp_mw3_weapons_lite 文件夹，存档在里面。

六、注意
  - 游戏开着时不要替换 mod 文件，会崩溃。
  - 游戏路径不要有中文。
  - 第一次加载 mod 是新存档，配装要重新做。
  - 本包仅含 MW3 武器合集，不含人物模型、自定义迷彩、名片徽章或无限冲刺。
