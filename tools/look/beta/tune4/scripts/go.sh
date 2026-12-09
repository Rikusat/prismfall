#!/usr/bin/env bash
# 1 本を裏で起こして、同じ呼び出しの中で待つ（実行方式 a）。引数は fa.sh と同じ
N="$1"
(bash /c/xgear_tools/tune4/fa.sh "$@" > /dev/null 2>&1 &)
sleep 2
cd "/c/Users/佐藤　陸/prismfall/prismfall" && py -3 -X utf8 tools/look/beta/wait_job.py "C:/xgear_tools/tune4/fa_$N.done" "C:/xgear_tools/tune4/fa_$N.txt" 420 | tail -1 | cut -c1-200
cat "/c/xgear_tools/tune4/fa_$N.done"
