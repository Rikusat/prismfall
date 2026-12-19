#!/bin/bash
# DIST1（HUD4l の写し・控えの置き場だけ dist1）: gshot.sh の写し = 撮る口 17 の命令をファイルから渡す（開発の版のいつもの撮り方 xgear_ready.py --lookdev・1920×1080）。1 本 = 1 ジョブ・前景で待つ。
# 使い方: gshotx.sh <札> <命令のファイル> [秒 = 60]。終わっていなければ同じ行をもう一度（待つだけ）
cd "/c/Users/佐藤　陸/prismfall/prismfall"
T=$1; EF=$2; S=${3:-60}
EX=$(cat "$EF")
if [ ! -e /c/xgear_tools/dist1/gj_shot_$T.txt ]; then
  (XGEAR_LOOKDEV_RES=1920x1080 H4D=/c/xgear_tools/dist1 bash tools/look/beta/hud4/scripts/h4_gj.sh shot_$T bash tools/look/beta/hud4/scripts/h4_shot.sh $T $S "$EX" 6 > /dev/null 2>&1 &)
  sleep 2
fi
py -3 -X utf8 tools/look/beta/wait_job.py C:/xgear_tools/dist1/gj_shot_$T.done C:/xgear_tools/dist1/gj_shot_$T.txt 400 | cut -c1-50
cat /c/xgear_tools/dist1/shot_$T.done 2>/dev/null
