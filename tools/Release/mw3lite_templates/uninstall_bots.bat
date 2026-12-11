@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
echo ==== 卸载 附加: 17 人机 ====
choice /C YN /M "确定还原原版人机脚本吗"
if errorlevel 2 goto :end
del /q "storage\t6\scripts\mp\bots_17.gsc" "storage\t6\scripts\mp\bots_melee.gsc" 2>nul
copy /y "_bots17_backup\storage\t6\scripts\mp\bots.gsc" "storage\t6\scripts\mp\bots.gsc" >nul
copy /y "_bots17_backup\storage\t6\ui_mp\t6\menus\privategamelobby_project.lua" "storage\t6\ui_mp\t6\menus\privategamelobby_project.lua" >nul
echo 已还原。
:end
pause
