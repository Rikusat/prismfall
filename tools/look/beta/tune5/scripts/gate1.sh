#!/usr/bin/env bash
# ゲートの 1 段を回して待つ（1 段 = 1 ジョブ）。引数 1 = 段（entry | flow | forma | teamkill | ship）/ 2 = 札
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
K="$1"; T="$2"
if tasklist 2>/dev/null | grep -qi "UnrealEditor"; then echo "🔴 UnrealEditor が動いている = 起こさない"; exit 7; fi
rm -f "/c/xgear_tools/board/gate_${K}_${T}.done"
(bash tools/look/beta/board/gate_p3a.sh "$K" "$T" > /dev/null 2>&1 &)
sleep 2
py -3 -X utf8 tools/look/beta/wait_job.py "C:/xgear_tools/board/gate_${K}_${T}.done" "C:/xgear_tools/board/gate_${K}_${T}.txt" 565 | cut -c1-200
cat "/c/xgear_tools/board/gate_${K}_${T}.done" 2>/dev/null
py -3 -X utf8 -c "
import io,sys
ok=bad=0
for l in io.open(sys.argv[1],encoding='utf-8',errors='replace'):
    if '🔴' in l or '❌' in l: bad+=1; print('  ', l.rstrip()[:230])
    elif '✅' in l: ok+=1
print('  ✅ の行', ok, '・🔴 の行', bad)
" "C:/xgear_tools/board/gate_${K}_${T}.txt"
