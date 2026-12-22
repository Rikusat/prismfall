# RI1 段 2: 確認部屋の命令（RUNBOOK に書く 1 行）を、同じ引数で窓つきで 1 回起こし、キーを押し続けて（W・Space・Q）OS の側から窓を撮る。
#   room_test.ps1（段 1b）の写し。違い = oscap_hold.ps1 を呼ぶ（-Hold "秒:down|up|tap:キー;…"）・終わった後に UE のログ（起こした後に書かれた XGear5*.log）を ue.log へ写す。
#   使い方: pwsh -NoProfile -File room_hold.ps1 -Tag <札> -Cmds "<-ExecCmds の中身の全部 = RUNBOOK に書く物と 1 字ずつ同じ>" -At "30,32" -Hold "…" -Root C:\xgear_tools\ri1s2
#   🔴 監査 9 巡目 気づき 5（2026-12-23）: 写した ue.log がこのランの物かを room_log_check.py で確かめる（別の UE が並んで動くと別のランのログを写しうる）
#   🔸 起こしてから試合の始めまで = 温まった時 約 20 秒・ビルドの後の 1 本目 約 60 秒（段 1d の room_f1 = 61 秒）→ キーと撮る秒は広めに・down は何度か書く
param([string]$Tag, [string]$Cmds, [string]$At = "30", [string]$Hold = "", [string]$Root = "C:\xgear_tools\ri1s2")
$exe = "C:\Program Files\Epic Games\UE_5.7\Engine\Binaries\Win64\UnrealEditor.exe"
$xa = '"C:\UE\XGear5\XGear5.uproject" /Game/XGear/Maps/XGear_CCK_HaloB -game -windowed -ResX=1600 -ResY=900 -log -ExecCmds="' + $Cmds + '"'
$out = $Root + "\room_" + $Tag
New-Item -ItemType Directory -Force -Path $out | Out-Null
Set-Content -Path ($out + "\command.txt") -Value ('"' + $exe + '" ' + $xa) -Encoding UTF8
$t0 = Get-Date
& pwsh -NoProfile -File (Join-Path $PSScriptRoot "oscap_hold.ps1") -Exe $exe -Out $out -At $At -ExeArgs $xa -Hold $Hold
$lg = Get-ChildItem "C:\UE\XGear5\Saved\Logs\XGear5*.log" -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -ge $t0 } | Sort-Object LastWriteTime -Descending | Select-Object -First 1
if ($lg) {
    Copy-Item $lg.FullName ($out + "\ue.log") -Force; "ue.log = " + $lg.Name | Out-File -Append -Encoding utf8 ($out + "\oscap.txt")
    # 🔴 監査 9 巡目 気づき 5: 写したログがこのランの物か（ue.log の Command Line = command.txt の uproject より後ろ）を確かめ、結果の 1 行を oscap.txt へ
    & py -3 -X utf8 (Join-Path $PSScriptRoot "room_log_check.py") $out --append ($out + "\oscap.txt") | Out-Null   # 字が化けないよう Python が自分で足す
}
else { "🔴 起こした後に書かれた UE のログが無い" | Out-File -Append -Encoding utf8 ($out + "\oscap.txt") }
