#!/usr/bin/env bash
# HUD4: UE の 1 ジョブを裏で回す包み（1 本 = 1 ジョブ・鎖にしない）。メモリの門 → ジョブの表（見張りの最小の空きを出す元）→ 命令 → 終わりの印
#   使い方: (bash tools/look/beta/hud4/scripts/h4_gj.sh <札> <命令…> > /dev/null 2>&1 &) の後、同じターンの前景で
#           py -3 -X utf8 tools/look/beta/wait_job.py C:/xgear_tools/hud4/gj_<札>.done C:/xgear_tools/hud4/gj_<札>.txt 560 を繰り返す
#   出力 = C:/xgear_tools/hud4/gj_<札>.txt（命令の出力）・gj_<札>.done（rc）。🔴 札が在れば起こさない（前の結果を上書きしない）
#   ジョブの表 = C:/xgear_tools/hud4/jobs.txt（tools/look/beta/tune9/scripts/t9_jobmem.py が読む）
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
N="$1"; shift
D="${H4D:-/c/xgear_tools/hud4}"   # 🔴 HUD4b: 置き場を替えられる（既定 = 前のまま）
mkdir -p "$D"
# 🔴 RI1 段 1（DESIGN_ri1 §11）: この前の包みも、新しい包み tools/xgear_job.py の門を通る = 印の無い直の起動は断る（rc 6）・同じ札の 2 つ目の道具は断る（rc 5）
#    前の版の台本（g*.sh）を使う時 = py -3 -X utf8 tools/xgear_job.py start <札> --dir <置き場> -- bash <台本> <引数…>
py -3 -X utf8 tools/xgear_job.py gate "h4_gj $N" --owner "$(cat /proc/$$/winpid)" > "$D/gj_${N}_gate.txt" 2>&1; GRC=$?
if [ $GRC -ne 0 ]; then echo "rc=$GRC 包みの門で断られた $(date +%H:%M:%S)" > "$D/gj_${N}_gate.done"; cat "$D/gj_${N}_gate.txt"; exit $GRC; fi
if [ -e "$D/gj_$N.txt" ] || [ -e "$D/gj_$N.done" ]; then echo "🔴 札 $N は在る = 別の札で" > "$D/gj_${N}_dup.txt"; exit 8; fi
py -3 -X utf8 tools/look/beta/tune8/scripts/mem_gate.py "hud4 $N" > "$D/gj_$N.txt" 2>&1 || { echo "rc=7 メモリの門で止まった $(date +%H:%M:%S)" > "$D/gj_$N.done"; exit 7; }
echo "gj_$N $(date +%H:%M:%S)" >> "$D/jobs.txt"
"$@" >> "$D/gj_$N.txt" 2>&1
rc=$?
echo "gj_$N end $(date +%H:%M:%S)" >> "$D/jobs.txt"
echo "rc=$rc $(date +%H:%M:%S)" > "$D/gj_$N.done"
exit $rc
