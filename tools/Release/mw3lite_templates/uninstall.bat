@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
echo ==== 卸载 MW3 武器合集 ====
echo 请先完全关闭游戏（包括 Plutonium 进程）。
echo 将删除: mod 文件（保留存档）、bin4047\faultrep.dll / poolexpand.ini、checkclasses.lua、give_weapon.gsc、tvjavelin.gsc，并还原 class.lua。
choice /C YN /M "确定卸载吗"
if errorlevel 2 goto :end
set M=storage\t6\mods\mp_mw3_weapons_lite
del /q "%M%\mod.ff" "%M%\mod.iwd" "%M%\mod.json" "%M%\mpl_merged.all.sabl" "%M%\sound\mpl_merged.all.sabl" 2>nul
del /q "bin4047\faultrep.dll" "bin4047\poolexpand.ini" "bin4047\poolexpand.log" "bin4047\poolexpand.log.1" 2>nul
del /q "storage\t6\ui_mp\t6\menus\checkclasses.lua" "storage\t6\scripts\mp\give_weapon.gsc" "storage\t6\scripts\mp\tvjavelin.gsc" 2>nul
if exist "_mw3lite_backup\storage\t6\ui_mp\t6\hud\class.lua" copy /y "_mw3lite_backup\storage\t6\ui_mp\t6\hud\class.lua" "storage\t6\ui_mp\t6\hud\class.lua" >nul
echo 卸载完成（mp_mw3_weapons_lite 文件夹里的存档保留，没删）。
:end
pause
