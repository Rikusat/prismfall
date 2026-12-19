# DIST1 手順 3a: closetest2.ps1 の続き = 閉じる合図の後、外からプロセスのスレッドを 0.1 秒ごとに一瞬止めて、命令の番地（RIP）と、
#   積み重ねの上の 96 語のうち「読み込んだモジュールのコードを指す値」を控える（どの DLL のコードが動いているか・どこから呼ばれたかの目安）。
#   モジュールの一覧（名前・始まり・大きさ）は閉じる合図の前に控える（終わりの間は読めない恐れ）。読むだけ・止めるのは一瞬（Suspend → 読む → Resume）。
#   使い方: closetest3.ps1 -Exe <XGear5.exe> -Out <出す置き場> [-ExeArgs "<引数>"] [-Wait 25] [-After 120] [-Keys "8:1;12:{ENTER}"]
param([string]$Exe, [string]$Out, [string]$ExeArgs = "", [int]$Wait = 25, [int]$After = 120, [string]$Keys = "")
Add-Type -AssemblyName System.Windows.Forms
Add-Type @"
using System;
using System.Runtime.InteropServices;
public static class XgSamp {
  [DllImport("kernel32.dll")] static extern IntPtr OpenThread(int access, bool inherit, int tid);
  [DllImport("kernel32.dll")] static extern IntPtr OpenProcess(int access, bool inherit, int pid);
  [DllImport("kernel32.dll")] static extern int SuspendThread(IntPtr h);
  [DllImport("kernel32.dll")] static extern int ResumeThread(IntPtr h);
  [DllImport("kernel32.dll")] static extern bool GetThreadContext(IntPtr h, IntPtr ctx);
  [DllImport("kernel32.dll")] static extern bool ReadProcessMemory(IntPtr hp, IntPtr addr, byte[] buf, int size, out IntPtr read);
  [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
  // 返り = [RIP, RSP, 積み重ねの 96 語...]（読めない = 空）
  public static long[] Sample(int pid, int tid) {
    IntPtr h = OpenThread(0x0002 | 0x0008 | 0x0040, false, tid);
    if (h == IntPtr.Zero) return new long[0];
    IntPtr hp = OpenProcess(0x0010 | 0x0400, false, pid);
    IntPtr raw = Marshal.AllocHGlobal(1232 + 16);
    IntPtr ctx = new IntPtr((raw.ToInt64() + 15) & ~15L);
    for (int i = 0; i < 1232; i++) Marshal.WriteByte(ctx, i, 0);
    Marshal.WriteInt32(ctx, 0x30, 0x100001);
    long rip = 0, rsp = 0;
    byte[] st = new byte[96 * 8];
    bool okst = false;
    if (SuspendThread(h) != -1) {
      if (GetThreadContext(h, ctx)) {
        rip = Marshal.ReadInt64(ctx, 0xF8);
        rsp = Marshal.ReadInt64(ctx, 0x98);
        IntPtr rd;
        if (hp != IntPtr.Zero) okst = ReadProcessMemory(hp, new IntPtr(rsp), st, st.Length, out rd);
      }
      ResumeThread(h);
    }
    Marshal.FreeHGlobal(raw);
    CloseHandle(h);
    if (hp != IntPtr.Zero) CloseHandle(hp);
    if (rip == 0) return new long[0];
    long[] r = new long[2 + (okst ? 96 : 0)];
    r[0] = rip; r[1] = rsp;
    if (okst) for (int i = 0; i < 96; i++) r[2 + i] = BitConverter.ToInt64(st, i * 8);
    return r;
  }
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
  if ($kid) { $kid.Refresh(); [XgSamp]::ShowWindow($kid.MainWindowHandle, 9) | Out-Null; [XgSamp]::SetForegroundWindow($kid.MainWindowHandle) | Out-Null; Start-Sleep -Milliseconds 250; [System.Windows.Forms.SendKeys]::SendWait($e[1]); "key t=$($e[0]) [$($e[1])]" | Out-File -Append -Encoding utf8 $log }
}
$w = $Wait - ((Get-Date) - $t0).TotalSeconds
if ($w -gt 0) { Start-Sleep -Milliseconds ([int]($w * 1000)) }
foreach ($k in (Get-CimInstance Win32_Process -Filter "ParentProcessId=$($p.Id)" -ErrorAction SilentlyContinue)) { $g = Get-Process -Id $k.ProcessId -ErrorAction SilentlyContinue; if ($g -and $g.Name -like "XGear5*") { $kid = $g } }
if (-not $kid) { "🔴 子のプロセスが見つからない" | Out-File -Append -Encoding utf8 $log; exit 5 }
$kid.Refresh()
# モジュールの一覧（閉じる前に控える）
$mods = @()
foreach ($m in $kid.Modules) { $mods += [pscustomobject]@{ Name = $m.ModuleName; Base = [int64]$m.BaseAddress; Size = [int64]$m.ModuleMemorySize } }
$mods | ForEach-Object { "{0}|{1:x}|{2:x}" -f $_.Name, $_.Base, $_.Size } | Out-File -Encoding utf8 "$Out\modules.txt"
$sorted = $mods | Sort-Object Base
function ModOf([int64]$a) { foreach ($m in $sorted) { if ($a -ge $m.Base -and $a -lt ($m.Base + $m.Size)) { return ("{0}+{1:x}" -f $m.Name, ($a - $m.Base)) } }; return $null }
"child pid=$($kid.Id) ｜ モジュール $($mods.Count) 個 ｜ WS $([int]($kid.WorkingSet64/1MB)) MB" | Out-File -Append -Encoding utf8 $log
$tc = Get-Date
$ok = $kid.CloseMainWindow()
"close $($tc.ToString('HH:mm:ss.fff')) 合図=$ok" | Out-File -Append -Encoding utf8 $log
$smp = "$Out\samples.txt"
$done = $false
for ($i = 0; $i -lt $After * 10; $i++) {
  if ($kid.WaitForExit(100)) { $done = $true; break }
  try { $kid.Refresh(); $ths = @($kid.Threads) } catch { $ths = @() }
  $dt = ((Get-Date) - $tc).TotalSeconds
  if ($ths.Count -le 3) {
    foreach ($th in $ths) {
      $r = [XgSamp]::Sample($kid.Id, $th.Id)
      if ($r.Length -lt 2) { continue }
      $rip = ModOf $r[0]; if (-not $rip) { $rip = "?+{0:x}" -f $r[0] }
      $hits = @()
      for ($j = 2; $j -lt $r.Length; $j++) { $mm = ModOf $r[$j]; if ($mm) { $hits += $mm } }
      "{0:N2}|{1}|{2}|{3}|{4}" -f $dt, $th.Id, $th.ThreadState, $rip, (($hits | Select-Object -First 12) -join ";") | Out-File -Append -Encoding utf8 $smp
    }
  } else {
    "{0:N2}|threads={1}" -f $dt, $ths.Count | Out-File -Append -Encoding utf8 $smp
  }
}
$sec = [math]::Round(((Get-Date) - $tc).TotalSeconds, 2)
if ($done) { "✅ 閉じる合図の後 $sec 秒でプロセスが消えた" | Out-File -Append -Encoding utf8 $log }
else { "🔴 閉じる合図の後 $After 秒 待っても残った → 自分が起こした物なので止める" | Out-File -Append -Encoding utf8 $log; try { Stop-Process -Id $kid.Id -Force } catch {} }
Start-Sleep -Seconds 2
$p.Refresh(); if (-not $p.HasExited) { try { Stop-Process -Id $p.Id -Force } catch {} }
"end $(Get-Date -Format HH:mm:ss.fff) ｜ XGear5 の残り $(@(Get-Process | Where-Object { $_.Name -like 'XGear5*' }).Count)" | Out-File -Append -Encoding utf8 $log
Get-Content $log
