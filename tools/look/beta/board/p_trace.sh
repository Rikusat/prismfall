#!/usr/bin/env bash
# 素材の回（2026-12-04・docs/78 §5z-10）: 見えの重さを Unreal Insights の trace で名指す。p_fx.sh と同じ本試合（bot 8 機・HUD あり・A-B-A）に trace を足した物。1 本 = 1 ジョブ。
#   区間 = FXP<相>_<番号>（入れ替えの 8 秒後 〜 次の入れ替え・XGearCCFx2.cpp が打つ）。自分のコードの scope = XG_*。
#   引数 1 = 札（出力 C:/xgear_tools/trace/<札>/）/ 2 = 命令 A / 3 = 命令 B（空白は _・| 区切り）/ 4 = 1 で順を逆に / 5 = 足す命令（カンマ区切り・例 stat_namedevents は使えない = "stat namedevents"）
#   🔴 trace は細かい scope の多いコードを重く見せる = ms の大きさは trace なしの p_fx.sh で裏を取る。読む = p_trace_read.py。
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
T="$1"; CA="${2:-xgear.CCFxSet_0}"; CB="${3:-xgear.CCFxSet_3}"; FL="${4:-0}"; ADD="${5:-}"
O="/c/xgear_tools/trace/$T"
mkdir -p "$O"; rm -f "/c/xgear_tools/trace/$T.done" "$O"/*.utrace "$O"/*.csv
EX="xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCBots 1, xgear.CCBotSeed 1, xgear.CCBotPlayer 1, xgear.CCMatchSec 300, xgear.CCEndgameSec 180, xgear.CCFxABCmdA $CA, xgear.CCFxABCmdB $CB, xgear.CCFxABFlip $FL, xgear.CCFxABSec 20, DisableAllScreenMessages, Trace.File C:/xgear_tools/trace/$T/run.utrace default${ADD:+, $ADD}"
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --lookdev --kill   --lookdev-sec 225 --shots 0 --force-attack 0 --exec-extra "$EX" > "$O/ready.txt" 2>&1
rc=$?
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$O/ue.log"
sz=$(ls -la "$O/run.utrace" 2>/dev/null | awk '{print $5}')
# 画面なしの Insights で、区間ごとのタイマーの表を書き出す（ゲームスレッドだけ）
if [ -f "$O/run.utrace" ]; then
  MSYS_NO_PATHCONV=1 "/c/Program Files/Epic Games/UE_5.7/Engine/Binaries/Win64/UnrealInsights.exe" -OpenTraceFile="C:/xgear_tools/trace/$T/run.utrace" -AutoQuit -NoUI -ABSLOG="C:/xgear_tools/trace/$T/insights.log" -ExecOnAnalysisCompleteCmd="TimingInsights.ExportTimerStatistics C:/xgear_tools/trace/$T/st_{region}.csv -region=FXP* -threads=GameThread" > "$O/insights_out.txt" 2>&1
fi
echo "rc=$rc $(date +%H:%M:%S) utrace ${sz:-0} bytes・区間の表 $(ls "$O"/st_*.csv 2>/dev/null | wc -l)" > "/c/xgear_tools/trace/$T.done"
