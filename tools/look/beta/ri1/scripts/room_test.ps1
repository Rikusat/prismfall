# RI1 段 1b: 確認部屋の命令（RUNBOOK に書く 1 行）を、同じ引数で窓つきで 1 回起こし、OS の側から窓を撮る（docs/78 §5z-63 の決まり = 窓つきで起こして確かめてから渡す）。
#   使い方: pwsh -NoProfile -File room_test.ps1 -Tag <札> -Cmds "<-ExecCmds の中身の全部 = RUNBOOK に書く物と 1 字ずつ同じ>" [-At "14,20,26"]
#   撮った枚 = C:\xgear_tools\ri1s1b\room_<札>\  ・ command.txt = 起こした 1 行（これを RUNBOOK に写す）・最後に、起こしたプロセスとその子だけを止める（oscap.ps1 の作り）
param([string]$Tag, [string]$Cmds, [string]$At = "14,20,26", [string]$Keys = "", [string]$Root = "C:\xgear_tools\ri1s1c", [string]$Pre = "")   # Pre = -ExecCmds の前に置く引数（例 -dpcvars=xgear.CCFxPlain=0 = 起動の時から効く口・VFX の外しの回）
$exe = "C:\Program Files\Epic Games\UE_5.7\Engine\Binaries\Win64\UnrealEditor.exe"
$xa = '"C:\UE\XGear5\XGear5.uproject" /Game/XGear/Maps/XGear_CCK_HaloB -game -windowed -ResX=1600 -ResY=900 -log ' + $(if ($Pre) { $Pre + ' ' } else { '' }) + '-ExecCmds="' + $Cmds + '"'
$out = $Root + "\room_" + $Tag
New-Item -ItemType Directory -Force -Path $out | Out-Null
Set-Content -Path ($out + "\command.txt") -Value ('"' + $exe + '" ' + $xa) -Encoding UTF8
& pwsh -NoProfile -File "C:\Users\佐藤　陸\prismfall\prismfall\tools\look\beta\hud4l\scripts\oscap.ps1" -Exe $exe -Out $out -At $At -ExeArgs $xa -Keys $Keys
