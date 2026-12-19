#!/bin/bash
# DIST1（HUD4l の写し・控えの置き場だけ dist1）（HUD4k の台本の写し）: HUD の画素の基準の 1 組を開発の版のいつもの撮り方（xgear_ready.py --lookdev）で撮る（1 本 = 1 ジョブ・前景で待つ）。使い方: gshot.sh <札> <day|night|resp> <秒> [足す命令]
cd "/c/Users/佐藤　陸/prismfall/prismfall"
T=$1; G=$2
EX=$(py -3 -X utf8 tools/xgear_cc_hudfreeze.py --exec $G | tail -1)
[ -n "$4" ] && EX="$EX, $4"
(XGEAR_LOOKDEV_RES=1920x1080 H4D=/c/xgear_tools/dist1 bash tools/look/beta/hud4/scripts/h4_gj.sh shot_${T}$G bash tools/look/beta/hud4/scripts/h4_shot.sh ${T}$G $3 "$EX" 6 > /dev/null 2>&1 &)
sleep 2
py -3 -X utf8 tools/look/beta/wait_job.py C:/xgear_tools/dist1/gj_shot_${T}$G.done C:/xgear_tools/dist1/gj_shot_${T}$G.txt 400 | cut -c1-50
cat /c/xgear_tools/dist1/shot_${T}$G.done
