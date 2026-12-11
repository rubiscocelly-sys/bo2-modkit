# Enable / disable the Bot Warfare group on r5369 (run with game closed).
param([ValidateSet('on','off')]$mode='on')
$src="$PSScriptRoot\bots"; $dst="$env:LOCALAPPDATA\Plutonium\storage\t6\raw\scripts\mp"
$files='bots.gsc','bots_adapter_pt6.gsc','bots_17.gsc','bots_dummy.gsc'
foreach($f in $files){ if($mode -eq 'on'){ Copy-Item "$src\$f" "$dst\$f" -Force } else { Remove-Item "$dst\$f" -ErrorAction SilentlyContinue } }
"$mode done: $($files -join ', ')"
