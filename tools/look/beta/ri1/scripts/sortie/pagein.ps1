param([string]$out, [string]$stop)
"utc,pages_in,page_reads,avail_mb" | Out-File $out -Encoding ascii
$t0 = Get-Date
while (-not (Test-Path $stop) -and ((Get-Date) - $t0).TotalSeconds -lt 200) {
  $m = Get-CimInstance Win32_PerfRawData_PerfOS_Memory -Property PagesInputPersec, PageReadsPersec, AvailableMBytes
  "$([DateTime]::UtcNow.ToString('HH:mm:ss.fff')),$($m.PagesInputPersec),$($m.PageReadsPersec),$($m.AvailableMBytes)" | Out-File $out -Append -Encoding ascii
  Start-Sleep -Milliseconds 80
}
