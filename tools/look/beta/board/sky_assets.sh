#!/usr/bin/env bash
# β 空の流れ: 空に貼る軽い雲の資産（材と MPC）を作る = 1 本 1 ジョブ（UE のエディタを画面なしで起こす）。🔴 18（盤面の建て直し）は回さない。
#   出力 = C:/xgear_tools/board/sky_assets.txt・終わりの印 = .done（rc・作った行の数・END の行の数）
mkdir -p /c/xgear_tools/board
cp "/c/Users/佐藤　陸/prismfall/prismfall/tools/ue/26_build_cc_sky_cloud.py" /c/xgear_tools/board/26_build_cc_sky_cloud.py
rm -f /c/xgear_tools/board/sky_assets.done
"/c/Program Files/Epic Games/UE_5.7/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "C:\UE\XGear5\XGear5.uproject" "-ExecutePythonScript=C:/xgear_tools/board/26_build_cc_sky_cloud.py" -stdout -unattended -nosplash > /c/xgear_tools/board/sky_assets.txt 2>&1
echo "rc=$? $(date +%H:%M:%S) made=$(grep -a -c 'CC-SKYCLOUD\] 作った' /c/xgear_tools/board/sky_assets.txt) end=$(grep -a -c '26_build_cc_sky_cloud .* END' /c/xgear_tools/board/sky_assets.txt) err=$(grep -a -c 'LogPython: Error' /c/xgear_tools/board/sky_assets.txt)" > /c/xgear_tools/board/sky_assets.done
