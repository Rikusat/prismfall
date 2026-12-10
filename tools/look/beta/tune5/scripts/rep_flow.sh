#!/usr/bin/env bash
# docs/78 §5z-29: ジャマーの射撃の音 = 製品の導線（--shell・導線の台本 xgear.CCFlowRig 1 = ロール選択で 5 = ジャマー）の本物の試合で録る（1 本 = 1 ジョブ）。
#   引数 1 = 札 / 2 = 台本 / 3 = 録る秒 / 4 = 足す命令。🔴 前の録音は消さない（始まりの印より新しい物だけ写す）
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
T="$1"; SC="$2"; SEC="${3:-45}"; ADD="${4:-}"
O="/c/xgear_tools/tune5/rep_$T"
mkdir -p "$O"; rm -f "$O.done"; touch "$O/.start"
EX="xgear.CCFlowRig 1, xgear.CCMatchSec 70, xgear.CCEndgameSec 50, xgear.CCSoundLog 1, xgear.CCSfxRec $SEC, xgear.CCRoleScriptFile $SC${ADD:+, $ADD}"
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --skip-pull --lookdev --kill --shell --lookdev-sec $((SEC + 60)) --shots 0 --force-attack 0 --exec-extra "$EX" > "$O/ready.txt" 2>&1
rc=$?
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$O/ue.log"
NEW=$(find /c/UE/XGear5/Saved/XGearAuto -name "sfx_rec_*.wav" -newer "$O/.start" | sort | tail -1); [ -n "$NEW" ] && cp "$NEW" "$O/rec.wav"
echo "rc=$rc $(date +%H:%M:%S) rec $(ls "$O"/rec.wav 2>/dev/null | wc -l)" > "$O.done"
