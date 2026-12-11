@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
echo ==== 卸载 WeaponForge ====
echo 请先完全关闭游戏（包括 Plutonium 进程）。
echo 将删除: mod 文件（保留存档）、PoolExpand、全部附带脚本，并还原 class.lua / bots.gsc / 大厅 lua 为整合包原版。
choice /C YN /M "确定卸载吗"
if errorlevel 2 goto :end
set M=storage\t6\mods\mp_weaponforge
set S=storage\t6\scripts\mp
del /q "%M%\mod.ff" "%M%\mod.iwd" "%M%\mod.json" "%M%\mpl_merged.all.sabl" "%M%\sound\mpl_merged.all.sabl" 2>nul
del /q "bin4047\faultrep.dll" "bin4047\poolexpand.ini" "bin4047\poolexpand.log" "bin4047\poolexpand.log.1" 2>nul
del /q "storage\t6\ui_mp\t6\menus\checkclasses.lua" 2>nul
del /q "%S%\charforge.gsc" "%S%\weaponforge_sprint.gsc" "%S%\scav_tweak.gsc" "%S%\weaponforge_dwvariant.gsc" "%S%\give_weapon.gsc" "%S%\tvjavelin.gsc" "%S%\charface.gsc""%S%\bots_17.gsc" "%S%\bots_melee.gsc" 2>nul
set B=_weaponforge_backup\storage\t6
copy /y "%B%\ui_mp\t6\hud\class.lua" "storage\t6\ui_mp\t6\hud\class.lua" >nul
copy /y "%B%\ui_mp\t6\menus\privategamelobby_project.lua" "storage\t6\ui_mp\t6\menus\privategamelobby_project.lua" >nul
copy /y "%B%\scripts\mp\bots.gsc" "%S%\bots.gsc" >nul
echo 卸载完成（mp_weaponforge 文件夹里的存档保留，没删）。
:end
pause
