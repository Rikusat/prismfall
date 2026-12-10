#!/usr/bin/env bash
# 同じ種の 1 本を回して待ち、結果の最後の行と、色の決めの証人の行（サーバーのログ）を出す（1 本 = 1 ジョブ）。
#   引数 1 = 名前 / 2 = 種 / 3 = 足す命令 / 4 = 比べる基準
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
N="$1"; SD="$2"; EX="$3"; REF="$4"
if tasklist 2>/dev/null | grep -qi "UnrealEditor"; then echo "🔴 UnrealEditor が動いている = 起こさない"; exit 7; fi
(bash tools/look/beta/tune2/det_seed.sh "$N" "$SD" "$EX" "$REF" > /dev/null 2>&1 &)
sleep 2
py -3 -X utf8 tools/look/beta/wait_job.py "C:/xgear_tools/board/det_$N.done" "C:/xgear_tools/board/det_$N.txt" 565 | cut -c1-230
S3=$(printf "s%03d_c0" "$SD")
py -3 -X utf8 -c "
import io,sys
n=0
for l in io.open(sys.argv[1],encoding='utf-8',errors='replace'):
    if '[CC-RULE] チームの色' in l:
        n+=1; print('  証人:', l[l.index('[CC-RULE]'):].rstrip()[:120])
print('  色の決めの行', n)
" "C:/xgear_tools/s5/batch/$N/$S3/server.log"
