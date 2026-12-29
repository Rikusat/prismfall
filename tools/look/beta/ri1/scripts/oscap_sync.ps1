# 本作成 1 回目: oscap_hold.ps1 の写し + 試合の時計に合わせる口（-Sync 1 = -At と -Hold の秒を「試合の秒」で書く。台本の 1 行目 [CC-ROLE-SCRIPT] の時刻から 0 秒を決める = 起動の長さが揺れてもずれない）
# RI1 段 2: oscap.ps1（hud4l）の写し + キーを「押し続ける」口（確認部屋の窓のテストで W・Space・Q を押したままにする）。
#   使い方: pwsh -NoProfile -File oscap_hold.ps1 -Exe <exe> -Out <置き場> -At "30,32" -ExeArgs "<引数>" -Hold "36:down:W;36:down:SPACE;44:up:SPACE;44:up:W;40:tap:E;45:center:"
#   キー = OS のキーの押しと離し（keybd_event）。押しは、ゲームの窓が前に出た時だけ送る（前に無ければ送らず 🔴 を書く = ほかの窓へ打たない）。
#          離しはいつも送る（害が無い）。最後に、押したままのキーを全部離す。同じキーの down を何度か書いてよい（窓が遅れて出た時の取りこぼしを拾う）。
#   center = マウスのカーソルを窓の中身の真ん中へ動かすだけ（クリックはしない・窓が前に出た時だけ）。走行の型 1 の照準はカーソル = サポートのロックの向きを前にそろえる。
#   最後に、起こしたプロセスとその子のうちゲーム本体（XGear5*）だけを止める（oscap.ps1 と同じ）。
param([string]$Exe, [string]$Out, [string]$At = "30", [string]$ExeArgs = "", [string]$Hold = "", [int]$Sync = 0)
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class XgWin2 {
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
  [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }
  [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
  [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint flags, UIntPtr extra);
  [DllImport("user32.dll")] public static extern uint MapVirtualKey(uint code, uint type);
  [DllImport("user32.dll")] public static extern void mouse_event(uint flags, uint dx, uint dy, uint data, UIntPtr extra);
  [DllImport("user32.dll")] public static extern bool GetCursorPos(out POINT p);
  [DllImport("user32.dll")] public static extern IntPtr WindowFromPoint(POINT p);
  [DllImport("user32.dll")] public static extern IntPtr GetAncestor(IntPtr h, uint f);
}
"@
$vk = @{ "W" = 0x57; "A" = 0x41; "S" = 0x53; "D" = 0x44; "E" = 0x45; "Q" = 0x51; "F" = 0x46; "SPACE" = 0x20; "LMB" = 0x01; "RMB" = 0x02; "SHIFT" = 0x10; "CTRL" = 0x11; "1" = 0x31; "2" = 0x32; "3" = 0x33; "R" = 0x52; "V" = 0x56; "ESC" = 0x1B }   # LMB = 左クリック（RI1 段 2b: オーバードライブの連射を測る）
New-Item -ItemType Directory -Force $Out | Out-Null
$log = "$Out\oscap.txt"
$events = @()
foreach ($t in $At.Split(",")) { if ($t -ne "") { $events += ,@([double]$t, "shot", "", "") } }
if ($Hold -ne "") { foreach ($k in $Hold.Split(";")) { $q = $k.Split(":"); $events += ,@([double]$q[0], $q[1], $q[2], "") } }
$events = $events | Sort-Object { $_[0] }, { if ($_[1] -eq "shot") { 1 } else { 0 } }
$down = @{}
$t0 = Get-Date
if ($ExeArgs -ne "") { $p = Start-Process -FilePath $Exe -ArgumentList $ExeArgs -PassThru } else { $p = Start-Process -FilePath $Exe -PassThru }
"start pid=$($p.Id) $(Get-Date -Format HH:mm:ss.fff) exe=$Exe args=[$ExeArgs]" | Out-File -Encoding utf8 $log
if ($Sync) {
  $lim = $t0.AddSeconds(170); $hit = $false; $tp = $t0
  while (-not $hit -and (Get-Date) -lt $lim) {
    Start-Sleep -Milliseconds 250
    foreach ($n in "XGear5.log", "XGear5_2.log", "XGear5_3.log") {
      $f = "C:\UE\XGear5\Saved\Logs\$n"; if (-not (Test-Path $f)) { continue }
      try { $fs = [IO.File]::Open($f, 'Open', 'Read', 'ReadWrite'); $sr = New-Object IO.StreamReader($fs, [Text.Encoding]::UTF8); $tx = $sr.ReadToEnd(); $sr.Close() } catch { continue }
      $o = [regex]::Match($tx, 'Log file open, (\d\d)/(\d\d)/(\d\d) (\d\d):(\d\d):(\d\d)')   # このランが開いたログか（手元の時刻）
      if (-not $o.Success) { continue }
      $od = Get-Date -Year (2000 + [int]$o.Groups[3].Value) -Month ([int]$o.Groups[1].Value) -Day ([int]$o.Groups[2].Value) -Hour ([int]$o.Groups[4].Value) -Minute ([int]$o.Groups[5].Value) -Second ([int]$o.Groups[6].Value)
      if ($od -lt $t0.AddSeconds(-2)) { continue }
      $m = [regex]::Match($tx, '\[(\d{4})\.(\d\d)\.(\d\d)-(\d\d)\.(\d\d)\.(\d\d):(\d{3})\][^\n]*\[CC-ROLE-SCRIPT\][^\n]*試合 ([\d.]+) 打つ')
      if ($m.Success) {
        $u = [DateTime]::new([int]$m.Groups[1].Value, [int]$m.Groups[2].Value, [int]$m.Groups[3].Value, [int]$m.Groups[4].Value, [int]$m.Groups[5].Value, [int]$m.Groups[6].Value, [int]$m.Groups[7].Value, [DateTimeKind]::Utc)
        $t0 = $u.ToLocalTime().AddSeconds(-[double]$m.Groups[8].Value); $hit = $true
        "sync 試合の 0 秒 = $($t0.ToString('HH:mm:ss.fff'))（起こしてから $([math]::Round(($t0 - $tp).TotalSeconds, 1)) 秒・$n）" | Out-File -Append -Encoding utf8 $log; break
      }
    }
  }
  if (-not $hit) { "🔴 sync 台本の 1 行目が 170 秒のうちに出なかった = 秒は起こしてからのまま" | Out-File -Append -Encoding utf8 $log }
}
function Get-GameProc {
  $kids = Get-CimInstance Win32_Process -Filter "ParentProcessId=$($p.Id)" -ErrorAction SilentlyContinue
  foreach ($k in $kids) { $g = Get-Process -Id $k.ProcessId -ErrorAction SilentlyContinue; if ($g -and $g.MainWindowHandle -ne 0) { return $g } }
  $p.Refresh(); if (-not $p.HasExited -and $p.MainWindowHandle -ne 0) { return $p }
  return $null
}
function Send-Key([string]$name, [bool]$isUp) {
  if ($name -eq "LMB") { [XgWin2]::mouse_event($(if ($isUp) { 4 } else { 2 }), 0, 0, 0, [UIntPtr]::Zero); return }
  if ($name -eq "RMB") { [XgWin2]::mouse_event($(if ($isUp) { 16 } else { 8 }), 0, 0, 0, [UIntPtr]::Zero); return }   # RI1 段 2c: 右クリック（ジャマーの透明）
  $c = [byte]$vk[$name]; $sc = [byte]([XgWin2]::MapVirtualKey([uint32]$c, 0))
  [XgWin2]::keybd_event($c, $sc, $(if ($isUp) { 2 } else { 0 }), [UIntPtr]::Zero)
}
foreach ($e in $events) {
  $wait = $e[0] - ((Get-Date) - $t0).TotalSeconds
  if ($wait -gt 0) { Start-Sleep -Milliseconds ([int]($wait * 1000)) }
  $g = Get-GameProc
  if (-not $g) { "t=$($e[0]) $($e[1]) $($e[2]) 🔴 ゲームの窓が無い" | Out-File -Append -Encoding utf8 $log; continue }
  $h = $g.MainWindowHandle
  $now = "{0:0.00}" -f ((Get-Date) - $t0).TotalSeconds
  if ($e[1] -eq "up") {
    if ($vk.ContainsKey($e[2])) { Send-Key $e[2] $true; $down.Remove($e[2]) }
    "key t=$($e[0]) (実 $now) 離し $($e[2])" | Out-File -Append -Encoding utf8 $log
  } elseif ($e[1] -eq "down" -or $e[1] -eq "tap") {
    if (-not $vk.ContainsKey($e[2])) { "key t=$($e[0]) 🔴 知らないキー $($e[2])" | Out-File -Append -Encoding utf8 $log; continue }
    if ([XgWin2]::GetForegroundWindow() -ne $h) { [XgWin2]::ShowWindow($h, 9) | Out-Null; [XgWin2]::SetForegroundWindow($h) | Out-Null; Start-Sleep -Milliseconds 200 }
    $fg = ([XgWin2]::GetForegroundWindow() -eq $h)
    if (-not $fg) { "key t=$($e[0]) (実 $now) 🔴 窓が前に無い = $($e[1]) $($e[2]) を送らない" | Out-File -Append -Encoding utf8 $log; continue }
    if ($e[2] -eq "LMB" -or $e[2] -eq "RMB") {   # 🔴 カーソルの下がこのゲームの窓の時だけ押す（ほかの窓をクリックしない）
      $cp = New-Object XgWin2+POINT; [XgWin2]::GetCursorPos([ref]$cp) | Out-Null
      if ([XgWin2]::GetAncestor([XgWin2]::WindowFromPoint($cp), 2) -ne $h) { "key t=$($e[0]) (実 $now) 🔴 カーソルの下がゲームの窓でない = LMB を押さない" | Out-File -Append -Encoding utf8 $log; continue }
    }
    Send-Key $e[2] $false
    if ($e[1] -eq "tap") { Start-Sleep -Milliseconds 80; Send-Key $e[2] $true } else { $down[$e[2]] = 1 }
    "key t=$($e[0]) (実 $now) $(if ($e[1] -eq 'tap') { '短く押した' } else { '押した' }) $($e[2]) 前に出た=$fg" | Out-File -Append -Encoding utf8 $log
  } elseif ($e[1] -eq "at") {
    # RI1 段 4: カーソルを窓の中身の割合の所へ（"秒:at:0.41x0.46" = 横 41 %・縦 46 %）= ストアの R の画面で品を指す。クリックはしない
    if ([XgWin2]::GetForegroundWindow() -ne $h) { [XgWin2]::ShowWindow($h, 9) | Out-Null; [XgWin2]::SetForegroundWindow($h) | Out-Null; Start-Sleep -Milliseconds 200 }
    if ([XgWin2]::GetForegroundWindow() -ne $h) { "mouse t=$($e[0]) (実 $now) 🔴 窓が前に無い = カーソルを動かさない" | Out-File -Append -Encoding utf8 $log; continue }
    $f = $e[2].Split("x")
    $r = New-Object XgWin2+RECT; [XgWin2]::GetClientRect($h, [ref]$r) | Out-Null
    $pt = New-Object XgWin2+POINT; $pt.X = [int](($r.R - $r.L) * [double]$f[0]); $pt.Y = [int](($r.B - $r.T) * [double]$f[1])
    [XgWin2]::ClientToScreen($h, [ref]$pt) | Out-Null
    $okc = [XgWin2]::SetCursorPos($pt.X, $pt.Y)
    "mouse t=$($e[0]) (実 $now) カーソルを窓の $($e[2]) = $($pt.X), $($pt.Y) へ（クリックなし）= $okc" | Out-File -Append -Encoding utf8 $log
  } elseif ($e[1] -eq "center") {
    if ([XgWin2]::GetForegroundWindow() -ne $h) { [XgWin2]::ShowWindow($h, 9) | Out-Null; [XgWin2]::SetForegroundWindow($h) | Out-Null; Start-Sleep -Milliseconds 200 }
    if ([XgWin2]::GetForegroundWindow() -ne $h) { "mouse t=$($e[0]) (実 $now) 🔴 窓が前に無い = カーソルを動かさない" | Out-File -Append -Encoding utf8 $log; continue }
    $r = New-Object XgWin2+RECT; [XgWin2]::GetClientRect($h, [ref]$r) | Out-Null
    $pt = New-Object XgWin2+POINT; $pt.X = [int](($r.R - $r.L) / 2); $pt.Y = [int](($r.B - $r.T) / 2)
    [XgWin2]::ClientToScreen($h, [ref]$pt) | Out-Null
    $okc = [XgWin2]::SetCursorPos($pt.X, $pt.Y)
    "mouse t=$($e[0]) (実 $now) カーソルを窓の真ん中 $($pt.X), $($pt.Y) へ（クリックなし）= $okc" | Out-File -Append -Encoding utf8 $log
  } else {
    $r = New-Object XgWin2+RECT; [XgWin2]::GetClientRect($h, [ref]$r) | Out-Null
    $w = $r.R - $r.L; $hh = $r.B - $r.T
    if ($w -le 0 -or $hh -le 0) { "t=$($e[0]) shot 🔴 窓の中身の大きさが 0" | Out-File -Append -Encoding utf8 $log; continue }
    $bmp = New-Object System.Drawing.Bitmap $w, $hh
    $gr = [System.Drawing.Graphics]::FromImage($bmp)
    $dc = $gr.GetHdc(); $ok = [XgWin2]::PrintWindow($h, $dc, 3); $gr.ReleaseHdc($dc)
    $name = "os_t{0:000.0}.png" -f $e[0]
    $bmp.Save("$Out\$name", [System.Drawing.Imaging.ImageFormat]::Png)
    $gr.Dispose(); $bmp.Dispose()
    "shot t=$($e[0]) (実 $now) $name 窓 $w x $hh PrintWindow=$ok pid=$($g.Id)" | Out-File -Append -Encoding utf8 $log
  }
}
foreach ($k in @($down.Keys)) { Send-Key $k $true; "end: 押したままの $k を離した" | Out-File -Append -Encoding utf8 $log }
$kids = Get-CimInstance Win32_Process -Filter "ParentProcessId=$($p.Id)" -ErrorAction SilentlyContinue
foreach ($k in $kids) {
  if ($k.Name -like "XGear5*") { try { Stop-Process -Id $k.ProcessId -Force -ErrorAction Stop; "stop child $($k.ProcessId) $($k.Name)" | Out-File -Append -Encoding utf8 $log } catch {} }
  else { "keep child $($k.ProcessId) $($k.Name)" | Out-File -Append -Encoding utf8 $log }
}
$p.Refresh(); if (-not $p.HasExited) { try { Stop-Process -Id $p.Id -Force } catch {} }
"end $(Get-Date -Format HH:mm:ss.fff)" | Out-File -Append -Encoding utf8 $log
