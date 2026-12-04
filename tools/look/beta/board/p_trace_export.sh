#!/usr/bin/env bash
# 素材の回: 取った trace（C:/xgear_tools/trace/<札>/run.utrace）から、区間（FXP*）ごとのゲームスレッドのタイマーの表を、画面なしの Insights で書き出す。
#   命令は応答ファイル（@=）で渡す = 引用符が bash → Windows で崩れない（1 回目は -Exec… ごと引用符に包まれて命令が走らなかった）。
T="$1"; TH="${2:-GameThread}"
O="C:/xgear_tools/trace/$T"
rm -f "/c/xgear_tools/trace/$T"/st_*.csv
printf 'TimingInsights.ExportTimerStatistics %s/st_{region}.csv -region=FXP* -threads=%s\n' "$O" "$TH" > "/c/xgear_tools/trace/$T/cmds.rsp"
MSYS_NO_PATHCONV=1 "/c/Program Files/Epic Games/UE_5.7/Engine/Binaries/Win64/UnrealInsights.exe" -OpenTraceFile="$O/run.utrace" -AutoQuit -NoUI -ABSLOG="$O/insights.log" -ExecOnAnalysisCompleteCmd=@="$O/cmds.rsp" > "/c/xgear_tools/trace/$T/insights_out.txt" 2>&1
echo "区間の表 $(ls "/c/xgear_tools/trace/$T"/st_*.csv 2>/dev/null | wc -l)"
