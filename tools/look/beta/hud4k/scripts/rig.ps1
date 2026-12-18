# PKG1: 製品の版か開発の版を、計器の引数（-XGearProbe= と -XGearExec=）で画面の外で起こし、撮るリグの枚と probe.txt を集める（1 本 = 1 ジョブ・前景）。
#   shiprig.ps1 の後継（製品の版と開発の版を同じ台本・同じ引数で起こせる = 2 つの版の差を「起こし方」から分ける）。
#   使い方: rig.ps1 -Kind ship|dev -Out <出す置き場（新しい名前）> -Exec "<カンマ区切りの命令>" [-Sec 70] [-Res 1920x1080]
#           [-Stage <stage の Windows>]（ship の時・既定 C:\xgear_tools\pkg1\stage\Windows）
#           [-Vis ship|dev]  ship = -RenderOffscreen -windowed -ForceRes（既定）/ dev = -RenderOffscreen だけ（開発の版の撮るリグ xgear_ready.py --lookdev と同じ）
#           [-Via probe|execcmds]  probe = -XGearExec=（既定）/ execcmds = -ExecCmds=（開発の版だけ・計器 -XGearProbe= は付けたまま）
#           [-Extra "<足す引数>"]
#   枚 = その版の保存の置き場（ship = %LOCALAPPDATA%\XGear5\Saved\Screenshots\XGearAuto・dev = C:\UE\XGear5\Saved\Screenshots\XGearAuto）から、
#        この回の始まりより新しい物だけを写す（置き場の物は消さない・動かさない）。
#   終わり = ゲームが自分で終わる（xgear.SmokeSec）か、-Sec 秒で、起こしたプロセスとその子のうちゲーム本体（XGear5*）だけを止める。
param([string]$Kind = "ship", [string]$Out, [string]$Exec, [int]$Sec = 70, [string]$Res = "1920x1080",
      [string]$Stage = "C:\xgear_tools\hud4j\stage\Windows", [string]$Vis = "ship", [string]$Via = "probe", [string]$Extra = "", [switch]$NoProbe, [string]$IgnorePid = "")
if (Test-Path $Out) { "🔴 札 $Out は在る（前の枚を上書きしない）= 別の名前で"; exit 8 }
# HUD4i: -IgnorePid "<番号,番号>" = 先に動いている別の XGear5（Ric が確認部屋で開いたままの配る版）を見逃す（止めない・触らない）
$ign = @($IgnorePid.Split(",") | Where-Object { $_ -ne "" } | ForEach-Object { [int]$_ })
if (Get-Process | Where-Object { ($_.Name -like "UnrealEditor*" -or $_.Name -like "XGear5*") -and ($ign -notcontains $_.Id) }) { "🔴 UnrealEditor か XGear5 が動いている = 起こさない"; exit 7 }
New-Item -ItemType Directory -Force $Out | Out-Null
$rx, $ry = $Res.Split("x")
$t0 = Get-Date
$visArgs = if ($Vis -eq "dev") { "-RenderOffscreen -ResX=$rx -ResY=$ry" } else { "-RenderOffscreen -windowed -ForceRes -ResX=$rx -ResY=$ry" }
$execArg = if ($Via -eq "execcmds") { "-ExecCmds=`"$Exec`"" } else { "-XGearExec=`"$Exec`"" }
$probeArg = if ($NoProbe) { "" } else { "-XGearProbe=$Out" }   # -NoProbe = 計器の引数なし（開発の版の -ExecCmds の時だけ意味が在る）
$common = "$visArgs -unattended -nosplash -XGearNoSavedSettings $probeArg $execArg $Extra"
if ($Kind -eq "dev") {
  $exe = "C:\Program Files\Epic Games\UE_5.7\Engine\Binaries\Win64\UnrealEditor.exe"
  $args2 = "C:\UE\XGear5\XGear5.uproject /Game/XGear/Maps/XGear_CCK_HaloB -game -log $common"
  $shots = "C:\UE\XGear5\Saved\Screenshots\XGearAuto"
} else {
  if ($Via -eq "execcmds") { "🔴 製品の版は -ExecCmds を読まない"; exit 6 }
  $exe = "$Stage\XGear5.exe"
  $args2 = $common
  $shots = "$env:LOCALAPPDATA\XGear5\Saved\Screenshots\XGearAuto"
}
"$exe $args2" | Out-File -Encoding utf8 "$Out\args.txt"
$p = Start-Process -FilePath $exe -ArgumentList $args2 -PassThru
$done = $p.WaitForExit($Sec * 1000)
$how = "自分で終わった"
if (-not $done) {
  $how = "$Sec 秒で止めた"
  $kids = Get-CimInstance Win32_Process -Filter "ParentProcessId=$($p.Id)" -ErrorAction SilentlyContinue
  foreach ($k in $kids) { if ($k.Name -like "XGear5*") { try { Stop-Process -Id $k.ProcessId -Force -ErrorAction Stop } catch {} } }
  $p.Refresh(); if (-not $p.HasExited) { try { Stop-Process -Id $p.Id -Force } catch {} }
}
Start-Sleep -Milliseconds 1200
$n = 0
if (Test-Path $shots) { Get-ChildItem $shots -Filter *.png -File | Where-Object { $_.LastWriteTime -gt $t0 } | ForEach-Object { Copy-Item $_.FullName "$Out\" ; $n++ } }
if ($Kind -eq "dev" -and (Test-Path "C:\UE\XGear5\Saved\Logs\XGear5.log")) { Copy-Item "C:\UE\XGear5\Saved\Logs\XGear5.log" "$Out\ue.log" }
$pr = if (Test-Path "$Out\probe.txt") { (Get-Content "$Out\probe.txt" -Encoding utf8 | Measure-Object -Line).Lines } else { -1 }
"rc=0 $(Get-Date -Format HH:mm:ss) $Kind $how ｜ $([int]((Get-Date) - $t0).TotalSeconds) 秒 ｜ 枚 $n ｜ probe.txt $pr 行 ｜ C: の空き {0:N2} GB" -f ((Get-PSDrive C).Free / 1GB) | Tee-Object "$Out\run.txt"
