#!/usr/bin/env bash
# 同じ種の 1 試合を 1 本だけ回して、基準のランと比べる（1 本 = 1 ジョブ・鎖にしない）。
#   引数 1 = 名前（C:/xgear_tools/s5/batch/<名前>）/ 2 = 足す命令（カンマ区切り・空でもよい）/ 3 = 比べる相手のランの名前（C:/xgear_tools/s5/batch/<相手>）
#   出力 = C:/xgear_tools/board/det_<名前>.txt・終わりの印 = .done
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
N="$1"; EX="$2"; REF="$3"
O="/c/xgear_tools/board/det_${N}"
rm -f "$O.done"
export MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc
py -3 -X utf8 tools/net/xgear_bot_batch.py --name "$N" --seeds 1 --comps 0 --exec "$EX" --max-min 12 > "$O.txt" 2>&1
rc=$?
py -3 -X utf8 tools/net/xgear_bot_same.py "C:/xgear_tools/s5/batch/${REF}/s001_c0/server.log" "C:/xgear_tools/s5/batch/${N}/s001_c0/server.log" >> "$O.txt" 2>&1
rc=$((rc + $?))
echo "rc=$rc $(date +%H:%M:%S)" > "$O.done"
