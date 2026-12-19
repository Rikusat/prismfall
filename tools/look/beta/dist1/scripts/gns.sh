#!/bin/bash
# DIST1 3f: net_ship.ps1（net_hand.ps1 の写し + 製品の版のクライアント -ClientExe）を 1 ジョブで起こして前景で待つ。
# 使い方: gns.sh <札> <引数のファイル（net_ship.ps1 に渡す残りの引数・1 行）>。終わっていなければ同じ行をもう一度（待つだけ）
cd "/c/Users/佐藤　陸/prismfall/prismfall"
N=$1; AF=$2; D=/c/xgear_tools/dist1
if [ ! -e $D/gj_ns_$N.txt ]; then
  pwsh -NoProfile -File C:/xgear_tools/hud4l/scripts/env_snap.ps1 -Out "C:/xgear_tools/dist1/env_ns_$N.txt" -Sec 3 > /dev/null 2>&1
  if grep -q "止まって聞く" "$D/env_ns_$N.txt"; then echo "🔴 OBS か動画の編集が開いている = 起こさない（Ric 2026-12-19 の決まり）"; exit 9; fi
  (MSYS_NO_PATHCONV=1 H4D=$D bash tools/look/beta/hud4/scripts/h4_gj.sh ns_$N pwsh -NoProfile -Command "& C:/xgear_tools/dist1/scripts/net_ship.ps1 -Out C:/xgear_tools/dist1/$N $(cat "$AF")" > /dev/null 2>&1 &)
  sleep 2
fi
py -3 -X utf8 tools/look/beta/wait_job.py C:/xgear_tools/dist1/gj_ns_$N.done C:/xgear_tools/dist1/gj_ns_$N.txt 560 | cut -c1-60
cat $D/gj_ns_$N.done 2>/dev/null; tail -3 "$D/$N/net_hand.txt" 2>/dev/null | cut -c1-200
