# HUD4j: 製品の版の窓を「× で閉じる」のと同じ合図（CloseMainWindow）で閉じて、プロセスが終わるかを見る（1 本 = 1 ジョブ・前景）。
#   経緯: Ric が 17:16 に起こした測る版（bot の試合）は、閉じる合図の後も窓だけ消えてプロセスが残った（HUD4j の頭）。
#   使い方: closetest.ps1 -Exe <XGear5.exe> [-ExeArgs "<引数>"] [-Wait 25] [-Keys "8:1;12:{ENTER}"]
#   終わらなければ、自分が起こしたプロセスとその子だけを止める。
param([string]$Exe, [string]$ExeArgs = "", [int]$Wait = 25, [int]$After = 40)
if (Get-Process | Where-Object { $_.Name -like "UnrealEditor*" -or $_.Name -like "XGear5*" }) { "🔴 UnrealEditor か XGear5 が動いている = 起こさない"; exit 7 }
$p = if ($ExeArgs -ne "") { Start-Process -FilePath $Exe -ArgumentList $ExeArgs -PassThru } else { Start-Process -FilePath $Exe -PassThru }
Start-Sleep -Seconds $Wait
$kid = $null
foreach ($k in (Get-CimInstance Win32_Process -Filter "ParentProcessId=$($p.Id)" -ErrorAction SilentlyContinue)) { $g = Get-Process -Id $k.ProcessId -ErrorAction SilentlyContinue; if ($g -and $g.Name -like "XGear5*") { $kid = $g } }
if (-not $kid) { "🔴 子のプロセスが見つからない"; exit 5 }
"起こした: $($kid.Name) $($kid.Id)・窓の握り $($kid.MainWindowHandle)・$Wait 秒 待った"
$t0 = Get-Date
$ok = $kid.CloseMainWindow()
$done = $kid.WaitForExit($After * 1000)
$sec = [math]::Round(((Get-Date) - $t0).TotalSeconds, 1)
if ($done) { "✅ 閉じる合図（$ok）の後 $sec 秒でプロセスが終わった" }
else {
  $kid.Refresh()
  "🔴 閉じる合図（$ok）の後 $After 秒 待ってもプロセスが残った（窓の握り $($kid.MainWindowHandle)・CPU 累計 $([math]::Round($kid.CPU,1)) 秒）→ 自分が起こした物なので止める"
  try { Stop-Process -Id $kid.Id -Force } catch {}
}
Start-Sleep -Seconds 2
$left = Get-Process | Where-Object { $_.Name -like "XGear5*" }
if ($left) { "残り: " + (($left | ForEach-Object { $_.Name + " " + $_.Id }) -join " / ") } else { "XGear5 = 0 個" }
