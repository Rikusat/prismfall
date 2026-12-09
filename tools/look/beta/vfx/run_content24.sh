#!/usr/bin/env bash
# docs/93 P1: content の工程 24（機体のチームの色の材）だけを単独で回す（1 ジョブ・ほかの UE のジョブと重ねない）。
#   ready と同じ作法 = 全角の空白を含まない置き場へ写してから -ExecutePythonScript。終わりの印 = 「END（正常終了」・LogPython: Error が 0。
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
out="${1:-/c/xgear_tools/vfx/content24.txt}"
mkdir -p "$(dirname "$out")" /c/UE/XGear5/Saved/cc_content
cp tools/ue/24_build_cc_team_rim.py /c/UE/XGear5/Saved/cc_content/24_build_cc_team_rim.py
MSYS_NO_PATHCONV=1 "/c/Program Files/Epic Games/UE_5.7/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "C:\UE\XGear5\XGear5.uproject" "-ExecutePythonScript=C:\UE\XGear5\Saved\cc_content\24_build_cc_team_rim.py" -stdout -unattended -nosplash > "$out" 2>&1
rc=$?
echo "rc=$rc END=$(grep -a -c 'END（正常終了' "$out") PyErr=$(grep -a -c 'LogPython: Error' "$out") 🔴=$(grep -a '24_build_cc_team_rim' "$out" | LC_ALL=C grep -a -c '🔴') $(date +%H:%M:%S)"
grep -a "24_build_cc_team_rim\] OK\|24_build_cc_team_rim\] NG\|24_build_cc_team_rim\] .*SM_CC_VfxShard\|24_build_cc_team_rim\] .*Kill2\|24_build_cc_team_rim\] .*Tracer_\|24_build_cc_team_rim\] 🔴\|LogPython: Error" "$out" | cut -c1-260 | head -30
