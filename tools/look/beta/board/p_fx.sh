#!/usr/bin/env bash
# P1 VFX（2026-12-03）: 見えの重さを同じランの A-B-A で測る（本試合・bot 8 機・HUD あり）。1 本 = 1 ジョブ。
#   xgear.CCFxABSec 20 = 試合の時計で 20 秒ごとに 命令 A ↔ 命令 B を流す（[CC-FX-PERF] に入れ替えた時刻）。フレームごとの時間 = csvprofile。読む = p_fx_read.py。
#   引数 1 = 札（出力 C:/xgear_tools/ui/fx_<札>/）/ 2 = 命令 A / 3 = 命令 B（空白は _・| 区切り）/ 4 = 1 で順を逆に / 5 = 足す命令（カンマ区切り）
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
T="$1"; CA="${2:-xgear.CCFxSet_0}"; CB="${3:-xgear.CCFxSet_1}"; FL="${4:-0}"; ADD="${5:-}"
O="/c/xgear_tools/ui/fx_$T"
mkdir -p "$O"; rm -f "/c/xgear_tools/ui/fx_$T.done"
mkdir -p /c/UE/XGear5/Saved/Profiling/CSV/_old && mv /c/UE/XGear5/Saved/Profiling/CSV/*.csv /c/UE/XGear5/Saved/Profiling/CSV/_old/ 2>/dev/null
EX="xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCBots 1, xgear.CCBotSeed 1, xgear.CCBotPlayer 1, xgear.CCMatchSec 300, xgear.CCEndgameSec 180, xgear.CCFxABCmdA $CA, xgear.CCFxABCmdB $CB, xgear.CCFxABFlip $FL, xgear.CCFxABSec 20, DisableAllScreenMessages, r.GPUCsvStatsEnabled 1, csvprofile start${ADD:+, $ADD}"
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --lookdev --kill   --lookdev-sec 225 --shots 0 --force-attack 0 --exec-extra "$EX" > "$O/ready.txt" 2>&1
rc=$?
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$O/ue.log"
cp /c/UE/XGear5/Saved/Profiling/CSV/*.csv "$O/" 2>/dev/null
echo "rc=$rc $(date +%H:%M:%S) csv $(ls "$O"/*.csv 2>/dev/null | wc -l)" > "/c/xgear_tools/ui/fx_$T.done"
