# DIST1: tools/look/beta/dist1/scripts/mk_net_ship.py が net_hand.ps1 から作った写し（-ClientExe = 製品の版のクライアントを直に起こす）
# HUD4k: 対戦の形を「Ric が手で起こす行」のまま起こして、クライアントの窓を OS の側から撮る（1 本 = 1 ジョブ・前景）。
#   サーバー = UnrealEditor <uproject> <map> -server -nullrhi -unattended -nosplash -log -port=7787 -log=XGearNet_server.log -ini:…NetServerMaxTickRate=60 -ExecCmds="<ServerExec>"
#   クライアント = UnrealEditor <uproject> 127.0.0.1:7787 -game -nosplash -log=XGearNet_client.log [<ClientExtra>]   （保存した設定を当てる = 道具の旗 -XGearNoSavedSettings を付けない）
#   使い方: pwsh -File net_hand.ps1 -Out <新しい置き場> -ServerExec "xgear.CCMatch 1, xgear.CCKillTest 1" -ClientDelay 80 -At "30,40,50" -Total 130 [-ClientExtra '-ExecCmds="…"'] [-Solo "<map と引数>"]
#   -Solo を渡すと、サーバーを起こさず 1 本だけ（確認部屋の起動の行）を起こして撮る。-Keys "12:{ENTER};…" = 窓を前へ出してキー。
#   止めるのは、この台本が起こした 2 つのプロセスだけ（PID で）。
param([string]$Out, [string]$ServerExec = "xgear.CCMatch 1, xgear.CCKillTest 1", [double]$ClientDelay = 80, [string]$At = "30,40", [double]$Total = 60,
      [string]$ClientExtra = "", [string]$Solo = "", [string]$Keys = "", [string]$Tag = "XGearNet", [string]$ClientExe = "")
$ED = "C:\Program Files\Epic Games\UE_5.7\Engine\Binaries\Win64\UnrealEditor.exe"
$UP = "C:\UE\XGear5\XGear5.uproject"
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class XgWinK {
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
  [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern void mouse_event(uint f, int dx, int dy, uint d, UIntPtr e);
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint f, UIntPtr e);
}
"@
if (Test-Path $Out) { Write-Output "🔴 置き場 $Out は在る"; exit 8 }
$busy = Get-Process | Where-Object { $_.ProcessName -like 'XGear5*' -or $_.ProcessName -like 'UnrealEditor*' }
if ($busy) { Write-Output "🔴 XGear5 か UnrealEditor が動いている = 起こさない: $($busy | ForEach-Object { "$($_.ProcessName)/$($_.Id)" })"; exit 9 }
New-Item -ItemType Directory -Force $Out | Out-Null
$log = "$Out\net_hand.txt"
$srv = $null
if ($Solo -eq "") {
  $sa = "`"$UP`" /Game/XGear/Maps/XGear_CCK_HaloB -server -nullrhi -unattended -nosplash -log -port=7787 -log=${Tag}_server.log -ini:Engine:[/Script/OnlineSubsystemUtils.IpNetDriver]:NetServerMaxTickRate=60 -ExecCmds=`"$ServerExec`""
  $srv = Start-Process -FilePath $ED -ArgumentList $sa -PassThru -WindowStyle Minimized
  "server pid=$($srv.Id) $(Get-Date -Format HH:mm:ss.fff) args=[$sa]" | Out-File -Encoding utf8 $log
  Start-Sleep -Milliseconds ([int]($ClientDelay * 1000))
  $ca = "`"$UP`" 127.0.0.1:7787 -game -nosplash -log=${Tag}_client.log"
  if ($ClientExe -ne "") { $ca = "" }   # DIST1: 製品の版 = URL を使わない（-XGearJoin= を ClientExtra に）
} else {
  "solo $(Get-Date -Format HH:mm:ss.fff)" | Out-File -Encoding utf8 $log
  $ca = "`"$UP`" $Solo"
  if ($ClientExe -ne "") { $ca = "$Solo" }
}
if ($ClientExtra -ne "") { $ca = "$ca $ClientExtra" }
$t0 = Get-Date
$cl = if ($ClientExe -ne "") { Start-Process -FilePath $ClientExe -ArgumentList $ca -PassThru } else { Start-Process -FilePath $ED -ArgumentList $ca -PassThru }
"client pid=$($cl.Id) $(Get-Date -Format HH:mm:ss.fff) args=[$ca]" | Out-File -Append -Encoding utf8 $log
$events = @()
foreach ($t in $At.Split(",")) { if ($t -ne "") { $events += ,@([double]$t, "shot", "") } }
if ($Keys -ne "") { foreach ($k in $Keys.Split(";")) { $q = $k.Split(":", 2); $events += ,@([double]$q[0], "key", $q[1]) } }
$events = $events | Sort-Object { $_[0] }
foreach ($e in $events) {
  $wait = $e[0] - ((Get-Date) - $t0).TotalSeconds
  if ($wait -gt 0) { Start-Sleep -Milliseconds ([int]($wait * 1000)) }
  $cl.Refresh()
  if ($cl.HasExited -or $cl.MainWindowHandle -eq 0) { "t=$($e[0]) $($e[1]) 🔴 クライアントの窓が無い" | Out-File -Append -Encoding utf8 $log; continue }
  $h = $cl.MainWindowHandle
  if ($e[1] -eq "key") {
    [XgWinK]::ShowWindow($h, 9) | Out-Null; [XgWinK]::SetForegroundWindow($h) | Out-Null; Start-Sleep -Milliseconds 250
    $fg = ([XgWinK]::GetForegroundWindow() -eq $h)
    # HUD4k: マウスの入力（手の行の確かめ）= MMOVE:dx,dy（生の動き）/ MDOWN / MUP（左ボタン）/ MCLICK:ms（押して ms 待って離す）
    if ($e[2] -like 'MMOVE:*') { $q2 = $e[2].Substring(6).Split(','); [XgWinK]::mouse_event(1, [int]$q2[0], [int]$q2[1], 0, [UIntPtr]::Zero) }
    elseif ($e[2] -eq 'MDOWN') { [XgWinK]::mouse_event(2, 0, 0, 0, [UIntPtr]::Zero) }
    elseif ($e[2] -eq 'MUP') { [XgWinK]::mouse_event(4, 0, 0, 0, [UIntPtr]::Zero) }
    elseif ($e[2] -like 'MCLICK:*') { [XgWinK]::mouse_event(2, 0, 0, 0, [UIntPtr]::Zero); Start-Sleep -Milliseconds ([int]$e[2].Substring(7)); [XgWinK]::mouse_event(4, 0, 0, 0, [UIntPtr]::Zero) }
    # HUD4l: キーを押したまま / 離す = KDOWN:CTRL / KUP:CTRL（左の Ctrl = ブレーキ・走行の型 1）。SendKeys は押したままにできない
    elseif ($e[2] -eq 'KDOWN:CTRL') { [XgWinK]::keybd_event(0x11, 0x1D, 0, [UIntPtr]::Zero) }
    elseif ($e[2] -eq 'KUP:CTRL') { [XgWinK]::keybd_event(0x11, 0x1D, 2, [UIntPtr]::Zero) }
    else { [System.Windows.Forms.SendKeys]::SendWait($e[2]) }
    "key t=$($e[0]) [$($e[2])] 前に出た=$fg $(Get-Date -Format HH:mm:ss.fff)" | Out-File -Append -Encoding utf8 $log
    continue
  }
  $r = New-Object XgWinK+RECT; [XgWinK]::GetClientRect($h, [ref]$r) | Out-Null
  $w = $r.R - $r.L; $hh = $r.B - $r.T
  if ($w -le 0 -or $hh -le 0) { "t=$($e[0]) shot 🔴 窓の中身の大きさが 0" | Out-File -Append -Encoding utf8 $log; continue }
  $bmp = New-Object System.Drawing.Bitmap $w, $hh
  $gr = [System.Drawing.Graphics]::FromImage($bmp)
  $dc = $gr.GetHdc(); $ok = [XgWinK]::PrintWindow($h, $dc, 3); $gr.ReleaseHdc($dc)
  $name = "os_t{0:000.0}.png" -f $e[0]
  $bmp.Save("$Out\$name", [System.Drawing.Imaging.ImageFormat]::Png)
  $gr.Dispose(); $bmp.Dispose()
  "shot t=$($e[0]) $name 窓 $w x $hh PrintWindow=$ok $(Get-Date -Format HH:mm:ss.fff)" | Out-File -Append -Encoding utf8 $log
}
$wait = $Total - ((Get-Date) - $t0).TotalSeconds
if ($wait -gt 0) { Start-Sleep -Milliseconds ([int]($wait * 1000)) }
[XgWinK]::keybd_event(0x11, 0x1D, 2, [UIntPtr]::Zero)   # HUD4l: 押したままの Ctrl を必ず離す（止める前）
foreach ($q in @($cl, $srv)) {
  if ($q) { $q.Refresh(); if (-not $q.HasExited) { try { Stop-Process -Id $q.Id -Force -ErrorAction Stop; "stop pid=$($q.Id)" | Out-File -Append -Encoding utf8 $log } catch { "🔴 止められない pid=$($q.Id)" | Out-File -Append -Encoding utf8 $log } } }
}
Start-Sleep -Seconds 3
$L = "C:\UE\XGear5\Saved\Logs"
if ($Solo -eq "") { Copy-Item "$L\${Tag}_server.log" "$Out\server.log" -ErrorAction SilentlyContinue; Copy-Item "$L\${Tag}_client.log" "$Out\client.log" -ErrorAction SilentlyContinue }
else { Copy-Item "$L\XGear5.log" "$Out\solo.log" -ErrorAction SilentlyContinue }
$left = Get-Process | Where-Object { $_.ProcessName -like 'XGear5*' -or $_.ProcessName -like 'UnrealEditor*' }
"end $(Get-Date -Format HH:mm:ss) 残り = $(@($left).Count)" | Out-File -Append -Encoding utf8 $log
Get-Content $log
