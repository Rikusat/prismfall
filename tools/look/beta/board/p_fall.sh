#!/usr/bin/env bash
# β 橋と撮影（Ric 2026-11-27）: 橋が倒れる 20 秒を通した fps を測る（本試合・bot 8 機・HUD あり・夜は試合の時計のまま = 倒れ始めが夜になり切る時刻）。1 本 = 1 ジョブ。
#   フレームごとの時間 = UE の csvprofile（コードを変えない・計器の重さ GPU +0.16 ms = lc0 の実測）。枚は撮らない。
#   終盤 = 試合の 100 秒（倒れる 100〜120 秒）= ランの中に倒れる前の 20 秒・倒れる 20 秒・倒れた後の 20 秒が全部入る。
#   引数 1 = 札（出力 C:/xgear_tools/ui/fall_<札>/）/ 2 = 足す命令（カンマ区切り・空でもよい）
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
T="$1"; ADD="${2:-}"
O="/c/xgear_tools/ui/fall_$T"
mkdir -p "$O"; rm -f "/c/xgear_tools/ui/fall_$T.done"
mkdir -p /c/UE/XGear5/Saved/Profiling/CSV/_old && mv /c/UE/XGear5/Saved/Profiling/CSV/*.csv /c/UE/XGear5/Saved/Profiling/CSV/_old/ 2>/dev/null
EX="xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCBots 1, xgear.CCBotPlayer 1, xgear.CCRole 1, xgear.CCMatchSec 300, xgear.CCEndgameSec 100, DisableAllScreenMessages, r.GPUCsvStatsEnabled 1, csvprofile start${ADD:+, $ADD}"
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --lookdev --kill \
  --lookdev-sec 185 --shots 0 --force-attack 0 --exec-extra "$EX" > "$O/ready.txt" 2>&1
rc=$?
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$O/ue.log"
cp /c/UE/XGear5/Saved/Profiling/CSV/*.csv "$O/" 2>/dev/null
echo "rc=$rc $(date +%H:%M:%S) csv $(ls "$O"/*.csv 2>/dev/null | wc -l)" > "/c/xgear_tools/ui/fall_$T.done"
