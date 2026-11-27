#!/usr/bin/env bash
# β 音の作り直し（Ric 2026-11-28）: 音の重さを同じランの A-B-A で測る（本試合・bot 8 機・HUD あり）。1 本 = 1 ジョブ。
#   xgear.CCSfxABSec 20 = 試合の時計で 20 秒ごとに xgear.CCSfxSet を 前 ↔ 新 と入れ替える（[CC-SOUND-PERF] に入れ替えた時刻）。
#   フレームごとの時間 = UE の csvprofile（p_fall.sh と同じ）。枚は撮らない。読む = p_sfx_read.py。
#   引数 1 = 札（出力 C:/xgear_tools/ui/sfx_<札>/）/ 2 = 足す命令（カンマ区切り・空でもよい）
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
T="$1"; ADD="${2:-}"
O="/c/xgear_tools/ui/sfx_$T"
mkdir -p "$O"; rm -f "/c/xgear_tools/ui/sfx_$T.done"
mkdir -p /c/UE/XGear5/Saved/Profiling/CSV/_old && mv /c/UE/XGear5/Saved/Profiling/CSV/*.csv /c/UE/XGear5/Saved/Profiling/CSV/_old/ 2>/dev/null
EX="xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCBots 1, xgear.CCBotSeed 1, xgear.CCBotPlayer 1, xgear.CCMatchSec 300, xgear.CCEndgameSec 180, xgear.CCSfxABSec 20, DisableAllScreenMessages, r.GPUCsvStatsEnabled 1, csvprofile start${ADD:+, $ADD}"
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --lookdev --kill \
  --lookdev-sec 225 --shots 0 --force-attack 0 --exec-extra "$EX" > "$O/ready.txt" 2>&1
rc=$?
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$O/ue.log"
cp /c/UE/XGear5/Saved/Profiling/CSV/*.csv "$O/" 2>/dev/null
echo "rc=$rc $(date +%H:%M:%S) csv $(ls "$O"/*.csv 2>/dev/null | wc -l)" > "/c/xgear_tools/ui/sfx_$T.done"
