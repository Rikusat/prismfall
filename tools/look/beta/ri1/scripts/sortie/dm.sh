#!/bin/bash
# D の切り分け: 空きのメモリを減らすと、出撃の後の 2 コマが重くなるか。dm.sh <札> <押さえる MB（0 = 押さえない）> <off|pre>（off = 出撃の近くで撮らない）
cd "C:/Users/佐藤　陸/prismfall/prismfall" || exit 9
T=$1; MB=$2; TMP=D:/xgear_tools/vfx_off/dev/mem_$T; [ -e "$TMP" ] && { echo "🔴 $TMP は在る"; exit 3; }; mkdir -p $TMP
H=""; if [ "$MB" != 0 ]; then py -3 -X utf8 D:/xgear_tools/vfx_off/dev/hog.py $MB $TMP/stop > $TMP/hog.txt 2>&1 & H=$!; sleep 6; fi
pwsh -NoProfile -File D:/xgear_tools/vfx_off/dev/pagein.ps1 $TMP/page.csv $TMP/stop & P=$!
bash D:/xgear_tools/vfx_off/dev/dp2.sh "$T" "$3" | head -2
touch $TMP/stop; sleep 4; [ -n "$H" ] && wait $H; wait $P; cat $TMP/hog.txt 2>/dev/null | tr '\n' ' '; echo
py -3 -X utf8 D:/xgear_tools/vfx_off/dev/dm_read.py "$T"
