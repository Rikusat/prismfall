# PKG1: 製品の版を計器の引数（-XGearProbe= と -XGearExec=）で画面の外で起こし、撮るリグの枚と probe.txt を集める（1 本 = 1 ジョブ・前景）。
#   使い方: pwsh -File shiprig.ps1 -Stage <stage の Windows> -Out <出す置き場（新しい名前）> -Exec "<カンマ区切りの命令>" [-Sec 70] [-Res 1920x1080]
#   枚 = 製品の版の保存の置き場（%LOCALAPPDATA%\XGear5\Saved\Screenshots\XGearAuto）から、この回の始まりより新しい物だけを写す（置き場の物は消さない・動かさない）。
#   終わり = ゲームが自分で終わる（xgear.SmokeSec）か、-Sec 秒で起こしたプロセスとその子（XGear5*）だけを止める。
param([string]$Stage, [string]$Out, [string]$Exec, [int]$Sec = 70, [string]$Res = "1920x1080")
if (Test-Path $Out) { "🔴 札 $Out は在る（前の枚を上書きしない）= 別の名前で"; exit 8 }
if (Get-Process | Where-Object { $_.Name -like "UnrealEditor*" -or $_.Name -like "XGear5*" }) { "🔴 UnrealEditor か XGear5 が動いている = 起こさない"; exit 7 }
New-Item -ItemType Directory -Force $Out | Out-Null
$rx, $ry = $Res.Split("x")
$t0 = Get-Date
$args2 = "-RenderOffscreen -windowed -ForceRes -ResX=$rx -ResY=$ry -unattended -nosplash -XGearNoSavedSettings -XGearProbe=$Out -XGearExec=`"$Exec`""
$args2 | Out-File -Encoding utf8 "$Out\args.txt"
$p = Start-Process -FilePath "$Stage\XGear5.exe" -ArgumentList $args2 -PassThru
$done = $p.WaitForExit($Sec * 1000)
$how = "自分で終わった"
if (-not $done) {
  $how = "$Sec 秒で止めた"
  $kids = Get-CimInstance Win32_Process -Filter "ParentProcessId=$($p.Id)" -ErrorAction SilentlyContinue
  foreach ($k in $kids) { if ($k.Name -like "XGear5*") { try { Stop-Process -Id $k.ProcessId -Force -ErrorAction Stop } catch {} } }
  $p.Refresh(); if (-not $p.HasExited) { try { Stop-Process -Id $p.Id -Force } catch {} }
}
Start-Sleep -Milliseconds 800
$shots = "$env:LOCALAPPDATA\XGear5\Saved\Screenshots\XGearAuto"
$n = 0
if (Test-Path $shots) { Get-ChildItem $shots -Filter *.png -File | Where-Object { $_.LastWriteTime -gt $t0 } | ForEach-Object { Copy-Item $_.FullName "$Out\" ; $n++ } }
$pr = if (Test-Path "$Out\probe.txt") { (Get-Content "$Out\probe.txt" -Encoding utf8 | Measure-Object -Line).Lines } else { -1 }
"rc=0 $(Get-Date -Format HH:mm:ss) $how ｜ $([int]((Get-Date) - $t0).TotalSeconds) 秒 ｜ 枚 $n ｜ probe.txt $pr 行 ｜ C: の空き {0:N2} GB" -f ((Get-PSDrive C).Free / 1GB) | Tee-Object "$Out\run.txt"
