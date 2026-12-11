#!/usr/bin/env bash
# tune7 段 A-7 の対策 ③ の材（/Game/XGear/CC/Look/M_CC_HullHole）を作る = 1 本 1 ジョブ（UE のエディタを画面なしで起こす）。
#   引数 1 = 札（出力 = C:/xgear_tools/tune7/hull_hole_<札>.txt・終わりの印 = .done = rc・作った行・END の行・Python の誤り・材の誤りの数）
T="${1:-a}"
S=/c/xgear_tools/tune7; mkdir -p "$S"
if tasklist 2>/dev/null | grep -qi "UnrealEditor"; then echo "🔴 UnrealEditor が動いている = 起こさない"; exit 7; fi
cp "/c/Users/佐藤　陸/prismfall/prismfall/tools/ue/33_build_cc_hull_hole.py" "$S/33_build_cc_hull_hole.py"
rm -f "$S/hull_hole_$T.done"
"/c/Program Files/Epic Games/UE_5.7/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "C:\UE\XGear5\XGear5.uproject" "-ExecutePythonScript=C:/xgear_tools/tune7/33_build_cc_hull_hole.py" -stdout -unattended -nosplash > "$S/hull_hole_$T.txt" 2>&1
echo "rc=$? $(date +%H:%M:%S) made=$(grep -a -c 'CC-HULLHOLE\] 作った' "$S/hull_hole_$T.txt") had=$(grep -a -c 'CC-HULLHOLE\] 在る' "$S/hull_hole_$T.txt") end=$(grep -a -c '33_build_cc_hull_hole .* END' "$S/hull_hole_$T.txt") err=$(grep -a -c 'LogPython: Error' "$S/hull_hole_$T.txt") matErr=$(grep -a -c 'Failed to compile Material\|error X[0-9]' "$S/hull_hole_$T.txt")" > "$S/hull_hole_$T.done"
