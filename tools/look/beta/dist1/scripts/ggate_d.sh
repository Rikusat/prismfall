#!/bin/bash
# DIST1（HUD4l の写し・控えの置き場だけ dist1）（HUD4k の台本の写し）: gate_p3a.sh の 1 段を 1 ジョブで起こして前景で待つ。使い方: ggate.sh <札> <entry|flow|forma|teamkill|ship> [待つ秒]。まだ終わっていなければ同じ行をもう一度（待つだけ）
cd "/c/Users/佐藤　陸/prismfall/prismfall"
T=$1; G=$2; W=${3:-560}
if [ ! -e /c/xgear_tools/dist1/gj_${G}_$T.txt ]; then (H4D=/c/xgear_tools/dist1 bash tools/look/beta/hud4/scripts/h4_gj.sh ${G}_$T bash tools/look/beta/board/gate_p3a.sh $G $T > /dev/null 2>&1 &); sleep 2; fi
py -3 -X utf8 tools/look/beta/wait_job.py C:/xgear_tools/dist1/gj_${G}_$T.done C:/xgear_tools/dist1/gj_${G}_$T.txt $W | cut -c1-60
cat /c/xgear_tools/dist1/gj_${G}_$T.done 2>/dev/null
