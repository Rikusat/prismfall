#!/usr/bin/env bash
# 撮影の 1 本 = 1 ジョブ。引数 1 = 台本の名前（tools/film/shots/<名前>.txt）/ 残り = film_run.py の引数。出力 = C:/xgear_tools/film/<名前>_run.txt・終わりの印 = .done
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
N="$1"; shift
rm -f "/c/xgear_tools/film/${N}.done"
py -3 -X utf8 tools/film/film_run.py "tools/film/shots/${N}.txt" "$@" > "/c/xgear_tools/film/${N}_run.txt" 2>&1
echo "rc=$? $(date +%H:%M:%S)" > "/c/xgear_tools/film/${N}.done"
