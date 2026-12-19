#!/bin/bash
# DIST1（HUD4l の写し・控えの置き場だけ dist1）（HUD4k の台本の写し）: 盤面 B のゲート（約 22 分）を 1 ジョブで起こして前景で待つ。使い方: gcck.sh <札> [待つ秒]。終わっていなければ同じ行をもう一度（待つだけ）
cd "/c/Users/佐藤　陸/prismfall/prismfall"
T=$1; W=${2:-560}
if [ ! -e /c/xgear_tools/dist1/gj_cck_$T.txt ]; then (H4D=/c/xgear_tools/dist1 bash tools/look/beta/hud4/scripts/h4_gj.sh cck_$T bash /c/xgear_tools/gate_job.sh cck 1 ${T}_cck > /dev/null 2>&1 &); sleep 2; fi
py -3 -X utf8 tools/look/beta/wait_job.py C:/xgear_tools/dist1/gj_cck_$T.done C:/xgear_tools/dist1/gj_cck_$T.txt $W | cut -c1-60
cat /c/xgear_tools/dist1/gj_cck_$T.done 2>/dev/null; tail -2 /c/xgear_tools/${T}_cck.out 2>/dev/null | cut -c1-300
