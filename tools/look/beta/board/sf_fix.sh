#!/usr/bin/env bash
# 盤面 B を流れの時刻で固定して 1 本（1 段 = 1 ジョブ）。引数 1 = 秒 / 2 = 札
cd "/c/Users/佐藤　陸/prismfall/prismfall"
rm -f /c/xgear_tools/board/gate_fix_$2.done
XGEAR_CC_EXEC_EXTRA="xgear.CCSkyT $1" MSYS_NO_PATHCONV=1 py -3 -X utf8 tools/xgear_cc_runs.py --kit --n 1 --start 1 --out C:/xgear_tools/board/gate_runs_cck_$2.txt > /c/xgear_tools/board/gate_fix_$2.out 2>&1
echo "rc=$? $(date +%H:%M:%S)" > /c/xgear_tools/board/gate_fix_$2.done
