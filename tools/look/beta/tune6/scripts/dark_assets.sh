#!/usr/bin/env bash
# tune6: コアを囲む電光の輪の材・終盤の暗闇の稲光の材（/Game/XGear/CC/Sky の下）を作る = 1 本 1 ジョブ（UE のエディタを画面なしで起こす）。🔴 18（盤面の建て直し）は回さない。
#   引数 1 = 札（出力 = C:/xgear_tools/tune6/dark_assets_<札>.txt・終わりの印 = .done = rc・作った行の数・END の行の数・Python の誤りの数）
T="${1:-a}"
S=/c/xgear_tools/tune6; mkdir -p "$S"
cp "/c/Users/佐藤　陸/prismfall/prismfall/tools/ue/27_build_cc_dark.py" "$S/27_build_cc_dark.py"
rm -f "$S/dark_assets_$T.done"
"/c/Program Files/Epic Games/UE_5.7/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "C:\UE\XGear5\XGear5.uproject" "-ExecutePythonScript=C:/xgear_tools/tune6/27_build_cc_dark.py" -stdout -unattended -nosplash > "$S/dark_assets_$T.txt" 2>&1
echo "rc=$? $(date +%H:%M:%S) made=$(grep -a -c 'CC-DARK\] 作った' "$S/dark_assets_$T.txt") end=$(grep -a -c '27_build_cc_dark .* END' "$S/dark_assets_$T.txt") err=$(grep -a -c 'LogPython: Error' "$S/dark_assets_$T.txt") matErr=$(grep -a -c 'Failed to compile Material\|error X[0-9]' "$S/dark_assets_$T.txt")" > "$S/dark_assets_$T.done"
