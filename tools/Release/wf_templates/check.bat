@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
echo ==== WeaponForge 安装检查 ====
echo 当前目录: %CD%
if not exist "bin4047\plutonium-bootstrapper-win32.exe" (
  echo [错误] 这里不是 BO2 整合包根目录（找不到 bin4047\plutonium-bootstrapper-win32.exe）。
  echo        请把安装包放到游戏根目录（有 COD9启动器.exe 的那一层）重新解压。
  goto :end
)
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$bad=0; Get-Content '_weaponforge_backup\manifest.md5' | ForEach-Object { if($_ -match '^([0-9a-f]{32}) \*(.+)$'){ $h=$matches[1]; $p=$matches[2]; if(-not (Test-Path -LiteralPath $p)){ Write-Host ('[缺失] '+$p); $bad++ } elseif((Get-FileHash -Algorithm MD5 -LiteralPath $p).Hash.ToLower() -ne $h){ Write-Host ('[不一致] '+$p); $bad++ } else { Write-Host ('[OK] '+$p) } } }; if($bad){ Write-Host ''; Write-Host ('有 '+$bad+' 个文件不对，请重新运行安装包（覆盖时选 全部是）。') } else { Write-Host ''; Write-Host '全部文件正确。' }; if($PWD.Path -match '[^\x00-\x7F]'){ Write-Host '[警告] 游戏路径里有中文/全角字符，整合包要求路径不要有中文。' }"
:end
echo.
pause
