#!/bin/bash
# HUD4l: net_hand.ps1（Ric が手で起こす行のまま = サーバー + クライアント、または 1 本 = -Solo）を 1 ジョブで起こして前景で待つ。
# 使い方: gnh.sh <札> <引数のファイル（net_hand.ps1 に渡す残りの引数・1 行）>
#   例 引数のファイルの中身: -ServerExec "xgear.CCMatch 1, xgear.CCBots 1" -ClientDelay 15 -At "60,61" -Total 120 -ClientExtra '-ExecCmds="xgear.CCSkyT 100"'
#   終わっていなければ同じ行をもう一度（待つだけ）
cd "/c/Users/佐藤　陸/prismfall/prismfall"
N=$1; AF=$2; D=/c/xgear_tools/dist1
if [ ! -e $D/gj_nh_$N.txt ]; then
  pwsh -NoProfile -File C:/xgear_tools/hud4l/scripts/env_snap.ps1 -Out "C:/xgear_tools/dist1/env_nh_$N.txt" -Sec 3 > /dev/null 2>&1
  if grep -q "止まって聞く" "$D/env_nh_$N.txt"; then echo "🔴 OBS か動画の編集が開いている = 起こさない（Ric 2026-12-19 の決まり）"; exit 9; fi
  (H4D=$D bash tools/look/beta/hud4/scripts/h4_gj.sh nh_$N pwsh -NoProfile -Command "& C:/xgear_tools/hud4l/scripts/net_hand.ps1 -Out C:\\xgear_tools\\dist1\\$N $(cat "$AF")" > /dev/null 2>&1 &)
  sleep 2
fi
py -3 -X utf8 tools/look/beta/wait_job.py C:/xgear_tools/dist1/gj_nh_$N.done C:/xgear_tools/dist1/gj_nh_$N.txt 560 | cut -c1-60
cat $D/gj_nh_$N.done 2>/dev/null; tail -2 "$D/$N/net_hand.txt" 2>/dev/null | cut -c1-200
