#!/usr/bin/env bash
# tune5 段 2（docs/78 §5z-28「音の処理の重さ（ms）を測る」）: 本試合・bot 8 機（自機も bot が操る）・HUD あり・csvprofile（エンジンの音の欄 Audio = 音のスレッド + 今回の欄 XGearSnd = 手元のゲームスレッドの音の ms・ドローンの向きの部品の数）。1 本 = 1 ジョブ。
#   ドローン = xgear.CCRigDroneHuman 20（試合の 20 秒から 15 秒ごとに敵のオペレーターの bot が自機へドローンを送る）・向きの部品の入 / 切 = 台本 t5_dsp.txt（30 秒ごと）。読む = tools/look/beta/tune5/cost_read.py
#   引数 1 = 札（出力 C:/xgear_tools/tune5/cost_<札>/）/ 2 = 足す命令（カンマ区切り・空でもよい）。🔴 前のランは消さない（札ごとの新しいフォルダ・始まりの印より新しい物だけ写す）
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
T="$1"; ADD="${2:-}"
O="/c/xgear_tools/tune5/cost_$T"
mkdir -p "$O"; rm -f "$O.done"; touch "$O/.start"
EX="xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCBots 1, xgear.CCBotSeed 1, xgear.CCBotPlayer 1, xgear.CCMatchSec 300, xgear.CCEndgameSec 180, xgear.CCRigDroneHuman 20, xgear.CCRoleScriptFile C:/xgear_tools/tune5/t5_dsp.txt, DisableAllScreenMessages, r.GPUCsvStatsEnabled 1, CsvCategory Audio enable, csvprofile start${ADD:+, $ADD}"
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --skip-pull --lookdev --kill \
  --lookdev-sec 330 --shots 0 --force-attack 0 --exec-extra "$EX" > "$O/ready.txt" 2>&1
rc=$?
L=/c/UE/XGear5/Saved/Logs/XGear5.log
if [ "$L" -nt "$O/.start" ]; then cp "$L" "$O/ue.log"; else echo "🔴 ログが始まりの印より古い（UE が起きていない）" > "$O/ue.log"; fi
for f in /c/UE/XGear5/Saved/Profiling/CSV/*.csv; do [ -f "$f" ] && [ "$f" -nt "$O/.start" ] && cp "$f" "$O/"; done
echo "rc=$rc $(date +%H:%M:%S) csv $(ls "$O"/*.csv 2>/dev/null | wc -l)" > "$O.done"
