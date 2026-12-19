# DIST1（網の監査 net_audit_dist1 の判断できない 1・2）: 配る版のクライアントを -XGearJoin= だけで開発の版のサーバー（形 A・遅れつき）へ入れ、
#   試合の中で枚を撮り、窓を閉じて（× と同じ CloseMainWindow）、クライアントが消えるまでの秒と、サーバーのログの切断の行を控える。1 本 = 1 ジョブ・前景。
#   使い方: pwsh -File net_close.ps1 -Out <新しい置き場> -ClientExe <…\XGear5-Win64-Shipping.exe> -ClientExtra "<引数>" [-ServerExec "…"] [-ClientDelay 40] [-At "40,50"] [-CloseAt 70] [-After 60]
#   止めるのは、この台本が起こした 2 つのプロセスだけ（PID で）。サーバーのログは C:\UE\XGear5\Saved\Logs\<Tag>_server.log → <Out>\server.log へ写す。
param([string]$Out, [string]$ClientExe, [string]$ClientExtra = "", [string]$ServerExec = "xgear.CCMatch 1, xgear.CCBots 1, NetEmulation.PktLag 50, NetEmulation.PktIncomingLagMin 50, NetEmulation.PktIncomingLagMax 60",
      [double]$ClientDelay = 40, [string]$At = "40,50", [double]$CloseAt = 70, [double]$After = 60, [string]$Tag = "XGearNetC",
      [double]$FireFrom = -1, [double]$FireTo = -1, [switch]$Kill, [switch]$Freeze)
$ED = "C:\Program Files\Epic Games\UE_5.7\Engine\Binaries\Win64\UnrealEditor.exe"
$UP = "C:\UE\XGear5\XGear5.uproject"
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class XgWinC2 {
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
  [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
  [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f, int dx, int dy, uint d, UIntPtr e);
  [DllImport("ntdll.dll")] public static extern int NtSuspendProcess(IntPtr h);
}
"@
if (Test-Path $Out) { Write-Output "🔴 置き場 $Out は在る"; exit 8 }
$busy = Get-Process | Where-Object { $_.ProcessName -like 'XGear5*' -or $_.ProcessName -like 'UnrealEditor*' }
if ($busy) { Write-Output "🔴 XGear5 か UnrealEditor が動いている = 起こさない"; exit 9 }
New-Item -ItemType Directory -Force $Out | Out-Null
$log = "$Out\net_close.txt"
$sa = "`"$UP`" /Game/XGear/Maps/XGear_CCK_HaloB -server -nullrhi -unattended -nosplash -log -port=7787 -log=${Tag}_server.log -XGearNoSavedSettings -ini:Engine:[/Script/OnlineSubsystemUtils.IpNetDriver]:NetServerMaxTickRate=60 -ExecCmds=`"$ServerExec`""
$srv = Start-Process -FilePath $ED -ArgumentList $sa -PassThru -WindowStyle Minimized
"server pid=$($srv.Id) $(Get-Date -Format HH:mm:ss.fff) args=[$sa]" | Out-File -Encoding utf8 $log
Start-Sleep -Milliseconds ([int]($ClientDelay * 1000))
$cl = Start-Process -FilePath $ClientExe -ArgumentList $ClientExtra -PassThru
$t0 = Get-Date
"client pid=$($cl.Id) $($t0.ToString('HH:mm:ss.fff')) exe=$ClientExe args=[$ClientExtra]" | Out-File -Append -Encoding utf8 $log
$evs = @()
foreach ($t in ($At.Split(",") | Where-Object { $_ -ne "" })) { $evs += ,@([double]$t, "shot") }
if ($FireFrom -ge 0) { $evs += ,@($FireFrom, "down"); $evs += ,@($FireTo, "up") }
$evs = $evs | Sort-Object { $_[0] }
function Fire-Mouse([bool]$down) {
  $cl.Refresh(); if ($cl.HasExited -or $cl.MainWindowHandle -eq 0) { "fire 🔴 窓が無い" | Out-File -Append -Encoding utf8 $log; return }
  $h = $cl.MainWindowHandle; [XgWinC2]::SetForegroundWindow($h) | Out-Null; Start-Sleep -Milliseconds 200
  $r = New-Object XgWinC2+RECT; [XgWinC2]::GetClientRect($h, [ref]$r) | Out-Null
  $p = New-Object XgWinC2+POINT; $p.X = [int](($r.R - $r.L) / 2); $p.Y = [int](($r.B - $r.T) / 2); [XgWinC2]::ClientToScreen($h, [ref]$p) | Out-Null
  [XgWinC2]::SetCursorPos($p.X, $p.Y) | Out-Null
  if ($down) { [XgWinC2]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero) } else { [XgWinC2]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero) }
  "fire $(if ($down) {"押す"} else {"離す"}) $(Get-Date -Format HH:mm:ss.fff) 画面 ($($p.X), $($p.Y))" | Out-File -Append -Encoding utf8 $log
}
foreach ($ev in $evs) {
  $t = $ev[0]
  $w = $t - ((Get-Date) - $t0).TotalSeconds
  if ($w -gt 0) { Start-Sleep -Milliseconds ([int]($w * 1000)) }
  if ($ev[1] -eq "down") { Fire-Mouse $true; continue }
  if ($ev[1] -eq "up") { Fire-Mouse $false; continue }
  $cl.Refresh()
  if ($cl.HasExited -or $cl.MainWindowHandle -eq 0) { "t=$t shot 🔴 クライアントの窓が無い" | Out-File -Append -Encoding utf8 $log; continue }
  $h = $cl.MainWindowHandle
  $r = New-Object XgWinC2+RECT; [XgWinC2]::GetClientRect($h, [ref]$r) | Out-Null
  $ww = $r.R - $r.L; $hh = $r.B - $r.T
  if ($ww -le 0 -or $hh -le 0) { "t=$t shot 🔴 窓の中身の大きさが 0" | Out-File -Append -Encoding utf8 $log; continue }
  $bmp = New-Object System.Drawing.Bitmap $ww, $hh
  $gr = [System.Drawing.Graphics]::FromImage($bmp)
  $dc = $gr.GetHdc(); $ok = [XgWinC2]::PrintWindow($h, $dc, 3); $gr.ReleaseHdc($dc)
  $name = "os_t{0:000.0}.png" -f $t
  $bmp.Save("$Out\$name", [System.Drawing.Imaging.ImageFormat]::Png); $gr.Dispose(); $bmp.Dispose()
  "shot t=$t $name 窓 $ww x $hh PrintWindow=$ok $(Get-Date -Format HH:mm:ss.fff)" | Out-File -Append -Encoding utf8 $log
}
$w = $CloseAt - ((Get-Date) - $t0).TotalSeconds
if ($w -gt 0) { Start-Sleep -Milliseconds ([int]($w * 1000)) }
$cl.Refresh()
if ($cl.HasExited) { "🔴 閉じる前にクライアントが消えていた（終わりの番号 $($cl.ExitCode)）" | Out-File -Append -Encoding utf8 $log }
else {
  $tc = Get-Date
  if ($Kill) { Stop-Process -Id $cl.Id -Force; $okc = "落とした（Stop-Process -Force = taskkill /F と同じ）" }
  elseif ($Freeze) { $st = [XgWinC2]::NtSuspendProcess($cl.Handle); $okc = "止めた（NtSuspendProcess = 口は開いたまま・何も送らない）rc=$st" }
  else { $okc = $cl.CloseMainWindow() }
  "close $($tc.ToString('HH:mm:ss.fff')) 合図=$okc（UTC $($tc.ToUniversalTime().ToString('HH:mm:ss.fff'))）" | Out-File -Append -Encoding utf8 $log
  if ($Freeze) { Start-Sleep -Seconds $After; "止めたまま $After 秒待った → 落とす" | Out-File -Append -Encoding utf8 $log; try { Stop-Process -Id $cl.Id -Force } catch {} }
  elseif ($cl.WaitForExit([int]($After * 1000))) { "✅ 閉じる合図の後 $([math]::Round(((Get-Date) - $tc).TotalSeconds, 2)) 秒でクライアントが消えた" | Out-File -Append -Encoding utf8 $log }
  else { "🔴 閉じる合図の後 $After 秒 待っても残った → 自分が起こした物なので止める" | Out-File -Append -Encoding utf8 $log; try { Stop-Process -Id $cl.Id -Force } catch {} }
}
Start-Sleep -Seconds 8
$srv.Refresh(); if (-not $srv.HasExited) { try { Stop-Process -Id $srv.Id -Force; "stop server pid=$($srv.Id)" | Out-File -Append -Encoding utf8 $log } catch {} }
Start-Sleep -Seconds 3
Copy-Item "C:\UE\XGear5\Saved\Logs\${Tag}_server.log" "$Out\server.log" -ErrorAction SilentlyContinue
$left = Get-Process | Where-Object { $_.ProcessName -like 'XGear5*' -or $_.ProcessName -like 'UnrealEditor*' }
"end $(Get-Date -Format HH:mm:ss) 残り = $(@($left).Count)" | Out-File -Append -Encoding utf8 $log
Get-Content $log
