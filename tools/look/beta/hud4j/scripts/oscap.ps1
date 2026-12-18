# PKG1: 製品の版（計器の口が無い exe）を起こして、OS の側から窓を撮る（1 本 = 1 ジョブ・前景）。
#   使い方: pwsh -File oscap.ps1 -Exe <exe> -Out <出す置き場> -At "12,20" [-ExeArgs "<引数>"] [-Keys "12.5:{ENTER};..."]
#   撮る物 = ゲームの窓（PrintWindow の全部描く旗 = ほかの窓が前に在っても窓の中身を撮る）。秒 = 起こしてからの秒。
#   キー = 窓を前へ出してから SendKeys。最後に、起こしたプロセスとその子だけを止める（名前の型で止めない）。
param([string]$Exe, [string]$Out, [string]$At = "12,20", [string]$ExeArgs = "", [string]$Keys = "")
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class XgWin {
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
  [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
}
"@
New-Item -ItemType Directory -Force $Out | Out-Null
$log = "$Out\oscap.txt"
$events = @()
foreach ($t in $At.Split(",")) { $events += ,@([double]$t, "shot", "") }
if ($Keys -ne "") { foreach ($k in $Keys.Split(";")) { $q = $k.Split(":", 2); $events += ,@([double]$q[0], "key", $q[1]) } }
$events = $events | Sort-Object { $_[0] }
$t0 = Get-Date
if ($ExeArgs -ne "") { $p = Start-Process -FilePath $Exe -ArgumentList $ExeArgs -PassThru } else { $p = Start-Process -FilePath $Exe -PassThru }
"start pid=$($p.Id) $(Get-Date -Format HH:mm:ss) exe=$Exe args=[$ExeArgs]" | Out-File -Encoding utf8 $log
function Get-GameProc {
  $kids = Get-CimInstance Win32_Process -Filter "ParentProcessId=$($p.Id)" -ErrorAction SilentlyContinue
  foreach ($k in $kids) { $g = Get-Process -Id $k.ProcessId -ErrorAction SilentlyContinue; if ($g -and $g.MainWindowHandle -ne 0) { return $g } }
  $p.Refresh(); if (-not $p.HasExited -and $p.MainWindowHandle -ne 0) { return $p }
  return $null
}
foreach ($e in $events) {
  $wait = $e[0] - ((Get-Date) - $t0).TotalSeconds
  if ($wait -gt 0) { Start-Sleep -Milliseconds ([int]($wait * 1000)) }
  $g = Get-GameProc
  if (-not $g) { "t=$($e[0]) $($e[1]) 🔴 ゲームの窓が無い" | Out-File -Append -Encoding utf8 $log; continue }
  $h = $g.MainWindowHandle
  if ($e[1] -eq "key") {
    [XgWin]::ShowWindow($h, 9) | Out-Null; [XgWin]::SetForegroundWindow($h) | Out-Null; Start-Sleep -Milliseconds 250
    $fg = ([XgWin]::GetForegroundWindow() -eq $h)
    [System.Windows.Forms.SendKeys]::SendWait($e[2])
    "key t=$($e[0]) [$($e[2])] 前に出た=$fg" | Out-File -Append -Encoding utf8 $log
  } else {
    $r = New-Object XgWin+RECT; [XgWin]::GetClientRect($h, [ref]$r) | Out-Null
    $w = $r.R - $r.L; $hh = $r.B - $r.T
    if ($w -le 0 -or $hh -le 0) { "t=$($e[0]) shot 🔴 窓の中身の大きさが 0" | Out-File -Append -Encoding utf8 $log; continue }
    $bmp = New-Object System.Drawing.Bitmap $w, $hh
    $gr = [System.Drawing.Graphics]::FromImage($bmp)
    $dc = $gr.GetHdc(); $ok = [XgWin]::PrintWindow($h, $dc, 3); $gr.ReleaseHdc($dc)   # 3 = 窓の中身だけ（枠と題の帯を除く）+ 全部描く
    $name = "os_t{0:000.0}.png" -f $e[0]
    $bmp.Save("$Out\$name", [System.Drawing.Imaging.ImageFormat]::Png)
    $gr.Dispose(); $bmp.Dispose()
    "shot t=$($e[0]) $name 窓 $w x $hh PrintWindow=$ok pid=$($g.Id)" | Out-File -Append -Encoding utf8 $log
  }
}
$kids = Get-CimInstance Win32_Process -Filter "ParentProcessId=$($p.Id)" -ErrorAction SilentlyContinue
# 🔴 止めるのは、起こしたプロセスと、その子のうちゲーム本体（XGear5*）だけ。開発の版の子（zenserver・LiveCodingConsole・ShaderCompileWorker）は止めない
foreach ($k in $kids) {
  if ($k.Name -like "XGear5*") { try { Stop-Process -Id $k.ProcessId -Force -ErrorAction Stop; "stop child $($k.ProcessId) $($k.Name)" | Out-File -Append -Encoding utf8 $log } catch {} }
  else { "keep child $($k.ProcessId) $($k.Name)" | Out-File -Append -Encoding utf8 $log }
}
$p.Refresh(); if (-not $p.HasExited) { try { Stop-Process -Id $p.Id -Force } catch {} }
"end $(Get-Date -Format HH:mm:ss)" | Out-File -Append -Encoding utf8 $log
