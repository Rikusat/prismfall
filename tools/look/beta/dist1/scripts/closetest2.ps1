# DIST1 手順 3a: 製品の版の窓を「× で閉じる」のと同じ合図（CloseMainWindow）で閉じ、プロセスが消えるまでの秒を測る（1 本 = 1 ジョブ・前景）。
#   HUD4j の closetest.ps1 の写し + 時刻の控え（閉じる合図の壁の時計・プロセスの始まり・消えた時刻）+ 残っている間の CPU と IO を 0.5 秒ごとに控える。
#   使い方: closetest2.ps1 -Exe <XGear5.exe> -Out <出す置き場> [-ExeArgs "<引数>"] [-Wait 25] [-After 120] [-Keys "8:1;12:{ENTER}"]
#   終わらなければ、自分が起こしたプロセスとその子だけを止める（名前の型で止めない）。
param([string]$Exe, [string]$Out, [string]$ExeArgs = "", [int]$Wait = 25, [int]$After = 120, [string]$Keys = "")
Add-Type -AssemblyName System.Windows.Forms
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class XgWinC {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
}
"@
if (Test-Path $Out) { "🔴 置き場 $Out は在る"; exit 8 }
if (Get-Process | Where-Object { $_.Name -like "UnrealEditor*" -or $_.Name -like "XGear5*" }) { "🔴 UnrealEditor か XGear5 が動いている = 起こさない"; exit 7 }
New-Item -ItemType Directory -Force $Out | Out-Null
$log = "$Out\close.txt"
$p = if ($ExeArgs -ne "") { Start-Process -FilePath $Exe -ArgumentList $ExeArgs -PassThru } else { Start-Process -FilePath $Exe -PassThru }
"start pid=$($p.Id) $(Get-Date -Format HH:mm:ss.fff) exe=$Exe args=[$ExeArgs]" | Out-File -Encoding utf8 $log
$t0 = Get-Date
$kid = $null
$events = @()
if ($Keys -ne "") { foreach ($k in $Keys.Split(";")) { $q = $k.Split(":", 2); $events += ,@([double]$q[0], $q[1]) } }
$events = $events | Sort-Object { $_[0] }
foreach ($e in $events) {
  $w = $e[0] - ((Get-Date) - $t0).TotalSeconds
  if ($w -gt 0) { Start-Sleep -Milliseconds ([int]($w * 1000)) }
  foreach ($k in (Get-CimInstance Win32_Process -Filter "ParentProcessId=$($p.Id)" -ErrorAction SilentlyContinue)) { $g = Get-Process -Id $k.ProcessId -ErrorAction SilentlyContinue; if ($g -and $g.Name -like "XGear5*") { $kid = $g } }
  if ($kid) { $kid.Refresh(); [XgWinC]::ShowWindow($kid.MainWindowHandle, 9) | Out-Null; [XgWinC]::SetForegroundWindow($kid.MainWindowHandle) | Out-Null; Start-Sleep -Milliseconds 250; [System.Windows.Forms.SendKeys]::SendWait($e[1]); "key t=$($e[0]) [$($e[1])] $(Get-Date -Format HH:mm:ss.fff)" | Out-File -Append -Encoding utf8 $log }
}
$w = $Wait - ((Get-Date) - $t0).TotalSeconds
if ($w -gt 0) { Start-Sleep -Milliseconds ([int]($w * 1000)) }
foreach ($k in (Get-CimInstance Win32_Process -Filter "ParentProcessId=$($p.Id)" -ErrorAction SilentlyContinue)) { $g = Get-Process -Id $k.ProcessId -ErrorAction SilentlyContinue; if ($g -and $g.Name -like "XGear5*") { $kid = $g } }
if (-not $kid) { "🔴 子のプロセスが見つからない" | Out-File -Append -Encoding utf8 $log; Get-Content $log; exit 5 }
$kid.Refresh()
"child pid=$($kid.Id) 始まり $($kid.StartTime.ToString('HH:mm:ss.fff')) ｜ 窓の握り $($kid.MainWindowHandle) ｜ WS $([int]($kid.WorkingSet64/1MB)) MB ｜ CPU 累計 $([math]::Round($kid.CPU,2)) 秒" | Out-File -Append -Encoding utf8 $log
$tc = Get-Date
$ok = $kid.CloseMainWindow()
"close $($tc.ToString('HH:mm:ss.fff')) 合図=$ok ｜ プロセスの始まりから $([math]::Round(($tc - $kid.StartTime).TotalSeconds, 2)) 秒" | Out-File -Append -Encoding utf8 $log
$done = $false
$prevCpu = $kid.CPU
for ($i = 0; $i -lt $After * 2; $i++) {
  if ($kid.WaitForExit(500)) { $done = $true; break }
  $kid.Refresh()
  $dc = $kid.CPU - $prevCpu; $prevCpu = $kid.CPU
  "  +{0:N1} 秒 ｜ 窓 {1} ｜ スレッド {2} ｜ WS {3} MB ｜ この 0.5 秒の CPU {4:N2} 秒" -f ((Get-Date) - $tc).TotalSeconds, $kid.MainWindowHandle, $kid.Threads.Count, [int]($kid.WorkingSet64 / 1MB), $dc | Out-File -Append -Encoding utf8 $log
}
$sec = [math]::Round(((Get-Date) - $tc).TotalSeconds, 2)
if ($done) { "✅ 閉じる合図の後 $sec 秒でプロセスが消えた（$(Get-Date -Format HH:mm:ss.fff)・終わりの番号 $($kid.ExitCode)）" | Out-File -Append -Encoding utf8 $log }
else { "🔴 閉じる合図の後 $After 秒 待っても残った → 自分が起こした物なので止める" | Out-File -Append -Encoding utf8 $log; try { Stop-Process -Id $kid.Id -Force } catch {} }
Start-Sleep -Seconds 2
$p.Refresh(); if (-not $p.HasExited) { try { Stop-Process -Id $p.Id -Force } catch {} }
$left = Get-Process | Where-Object { $_.Name -like "XGear5*" }
"end $(Get-Date -Format HH:mm:ss.fff) ｜ XGear5 の残り $(@($left).Count)" | Out-File -Append -Encoding utf8 $log
Get-Content $log
