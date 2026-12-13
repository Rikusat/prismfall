#!/usr/bin/env bash
# tune9 段 2: ゲートの 1 ジョブを裏で回す包み（1 本 = 1 ジョブ・鎖にしない）。メモリの門 → ジョブの表（見張りの最小の空きを出す元）→ 命令 → 終わりの印
#   使い方: (bash tools/look/beta/tune9/scripts/t9_gj.sh <札> <命令…> > /dev/null 2>&1 &) の後、同じターンの前景で
#           py -3 -X utf8 tools/look/beta/wait_job.py C:/xgear_tools/tune9/gj_<札>.done C:/xgear_tools/tune9/gj_<札>.txt 560 を繰り返す
#   出力 = C:/xgear_tools/tune9/gj_<札>.txt（命令の出力）・gj_<札>.done（rc）。🔴 札が在れば起こさない（前の結果を上書きしない）
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
N="$1"; shift
D="/c/xgear_tools/tune9"
if [ -e "$D/gj_$N.txt" ] || [ -e "$D/gj_$N.done" ]; then echo "🔴 札 $N は在る = 別の札で" > "$D/gj_${N}_dup.txt"; exit 8; fi
py -3 -X utf8 tools/look/beta/tune8/scripts/mem_gate.py "gate $N" > "$D/gj_$N.txt" 2>&1 || { echo "rc=7 メモリの門で止まった $(date +%H:%M:%S)" > "$D/gj_$N.done"; exit 7; }
echo "gj_$N $(date +%H:%M:%S)" >> "$D/jobs_s2.txt"
"$@" >> "$D/gj_$N.txt" 2>&1
rc=$?
echo "gj_$N end $(date +%H:%M:%S)" >> "$D/jobs_s2.txt"
echo "rc=$rc $(date +%H:%M:%S)" > "$D/gj_$N.done"
exit $rc
