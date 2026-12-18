#!/bin/bash
# HUD4k 手順 3: 暗い帯の測り = 昼の基準の撮り方（開発の版・口 17）で、項目の一覧だけ差し替えて撮る（1 本 = 1 ジョブ・前景で待つ）。
#   使い方: gband.sh <札> <秒> <band_list.py の引数…>
cd "/c/Users/佐藤　陸/prismfall/prismfall"
T=$1; SEC=$2; shift 2
LIST=$(py -3 -X utf8 /c/xgear_tools/hud4k/scripts/band_list.py "$@")
[ -z "$LIST" ] && { echo "🔴 一覧が空"; exit 3; }
EX=$(py -3 -X utf8 tools/xgear_cc_hudfreeze.py --exec day | tail -1)
EX="$EX, xgear.CCShotList $LIST"
(XGEAR_LOOKDEV_RES=1920x1080 H4D=/c/xgear_tools/hud4k bash tools/look/beta/hud4/scripts/h4_gj.sh shot_$T bash tools/look/beta/hud4/scripts/h4_shot.sh $T $SEC "$EX" 6 > /dev/null 2>&1 &)
sleep 2
py -3 -X utf8 tools/look/beta/wait_job.py C:/xgear_tools/hud4k/gj_shot_$T.done C:/xgear_tools/hud4k/gj_shot_$T.txt 560 | cut -c1-50
cat /c/xgear_tools/hud4k/shot_$T.done
grep -a "撮る口 17:\|\[PERFW\]" /c/xgear_tools/hud4k/shot_$T/ue.log | sed 's/^.*Warning: //' | cut -c1-170 | tail -3
