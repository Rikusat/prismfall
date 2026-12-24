# RI1 段 2c A4: 重さの測りの間、ほかのプロセスの CPU の時間と書いた量を 3 秒おきに控える（読むだけ・何も止めない・何も変えない）
#   使い方: pwsh -NoProfile -File samp.ps1 <出す CSV> <止める印のファイル>
param([string]$Out, [string]$Stop)
$ErrorActionPreference = 'SilentlyContinue'
"utc,pid,name,cpu_ms,write_bytes,read_bytes,ws_mb" | Out-File -FilePath $Out -Encoding ascii
$deadline = (Get-Date).AddSeconds(420)
while (-not (Test-Path $Stop) -and (Get-Date) -lt $deadline) {
    $t = [DateTime]::UtcNow.ToString('HH:mm:ss.fff')
    $rows = Get-CimInstance Win32_Process -Property ProcessId, Name, KernelModeTime, UserModeTime, WriteTransferCount, ReadTransferCount, WorkingSetSize |
        ForEach-Object { '{0},{1},{2},{3},{4},{5},{6}' -f $t, $_.ProcessId, $_.Name, [int64](($_.KernelModeTime + $_.UserModeTime) / 10000), $_.WriteTransferCount, $_.ReadTransferCount, [int]($_.WorkingSetSize / 1MB) }
    $rows | Out-File -FilePath $Out -Append -Encoding ascii
    Start-Sleep -Milliseconds 2600
}
