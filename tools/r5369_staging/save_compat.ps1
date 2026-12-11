param(
    [ValidateSet('apply','restore')][string]$mode,
    [string]$GameDir = $(if ($env:BO2_GAME) { $env:BO2_GAME } else { (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path }),
    [string]$ModName = 'mp_weaponforge',
    [string]$BackupDir = ''
)
$src = Join-Path $GameDir "storage\t6\mods\$ModName"
$r5369 = if ($env:BO2_R5369) { $env:BO2_R5369 } else { Join-Path $env:LOCALAPPDATA 'Plutonium' }
$dst = Join-Path $r5369 "storage\t6\players\mods\$ModName"
$bk = if ($BackupDir) { $BackupDir } else { Join-Path $GameDir '_archive\2026-12-05_r5369_migration_backup\r5369_weaponforge_saves_pre_compat' }
if (Get-Process plutonium-bootstrapper-win32 -ErrorAction SilentlyContinue) { Write-Host 'Close Plutonium first'; exit 1 }
if ($mode -eq 'apply') { foreach($f in 'mpStats','mpClassSets'){ Copy-Item "$src\$f" "$dst\$f" -Force }; Write-Host 'r4047 saves copied into r5369' }
else { foreach($f in 'mpStats','mpClassSets'){ Copy-Item "$bk\$f" "$dst\$f" -Force }; Write-Host 'r5369 original saves restored' }
