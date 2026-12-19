# HUD4l: 測る前の「他のアプリ」の控え（読むだけ・何も止めない）。
#   使い方: pwsh -File env_snap.ps1 -Out <出すファイル> [-Sec 8]
#   書く物 = ① 決まりの名前（OBS・動画の編集）が動いているか ② 窓を持つプロセスの一覧 ③ Sec 秒の間に CPU を使ったプロセスの上位 12 ④ C: の空き
#   🔴 Ric 2026-12-19 の決まり: OBS（obs64 / obs32）と動画の編集（Clipchamp）が開いていたら、測らずに止まって Ric に聞く = 終わりの行に「🔴 止まって聞く」を出す
param([string]$Out, [int]$Sec = 8)
$rule = Get-Process | Where-Object { $_.ProcessName -match '^(obs64|obs32|obs)$' -or $_.ProcessName -match 'clipchamp' }
$a = @{}; Get-Process | ForEach-Object { try { $a[$_.Id] = $_.TotalProcessorTime.TotalSeconds } catch {} }
Start-Sleep -Seconds $Sec
$rows = Get-Process | ForEach-Object {
  $c = 0.0; try { $c = $_.TotalProcessorTime.TotalSeconds - $a[$_.Id] } catch {}
  [pscustomobject]@{ Name = $_.ProcessName; Id = $_.Id; CpuSec = [math]::Round($c, 2); WS_MB = [int]($_.WorkingSet64 / 1MB); Title = $_.MainWindowTitle }
}
$L = @()
$L += "env_snap $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') ｜ C: の空き {0:N2} GB" -f ((Get-PSDrive C).Free / 1GB)
$L += "① 決まりの名前（OBS・動画の編集）: " + $(if ($rule) { ($rule | ForEach-Object { "$($_.ProcessName)/$($_.Id)" }) -join ' ' } else { "無い" })
$L += "② 窓を持つプロセス:"
$rows | Where-Object { $_.Title -ne "" } | Sort-Object Name | ForEach-Object { $L += "   {0}/{1} ｜ {2}" -f $_.Name, $_.Id, $_.Title }
$L += "③ $Sec 秒の間に CPU を使ったプロセスの上位 12（秒）:"
$rows | Sort-Object CpuSec -Descending | Select-Object -First 12 | ForEach-Object { $L += "   {0,-28} {1,6} ｜ CPU {2,6:N2} 秒 ｜ {3,6} MB" -f $_.Name, $_.Id, $_.CpuSec, $_.WS_MB }
$L += $(if ($rule) { "🔴 止まって聞く（Ric 2026-12-19 の決まり = OBS か動画の編集が開いている）" } else { "✅ 決まりの名前は動いていない" })
$L | Out-File -Encoding utf8 $Out
$L
