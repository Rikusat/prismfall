#!/usr/bin/env bash
# 同じ種の 1 試合を 1 本だけ回す（種を選べる版・1 本 = 1 ジョブ）。
#   引数 1 = 名前（C:/xgear_tools/s5/batch/<名前>）/ 2 = 種 / 3 = 足す命令（空でもよい）/ 4 = 比べる相手のラン（空 = 比べない = 基準を作る時）
#   出力 = <置き場>/det_<名前>.txt・終わりの印 = .done（置き場 = 環境の値 XGEAR_GATE_DIR = board/gate_dir.sh。渡さなければ動かない）
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
N="$1"; SD="$2"; EX="$3"; REF="$4"
GD="$(bash tools/look/beta/board/gate_dir.sh)" || exit $?
O="$GD/det_${N}"
rm -f "$O.done"
if [ -d "/c/xgear_tools/s5/batch/${N}" ]; then echo "🔴 ${N} のランがもう在る = 名前を替える" > "$O.txt"; echo "rc=8 $(date +%H:%M:%S)" > "$O.done"; exit 8; fi
export MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc
py -3 -X utf8 tools/net/xgear_bot_batch.py --name "$N" --seeds "$SD" --comps 0 --exec "$EX" --max-min 12 > "$O.txt" 2>&1
rc=$?
S3=$(printf "s%03d_c0" "$SD")
if [ -n "$REF" ]; then
  py -3 -X utf8 tools/net/xgear_bot_same.py "C:/xgear_tools/s5/batch/${REF}/${S3}/server.log" "C:/xgear_tools/s5/batch/${N}/${S3}/server.log" >> "$O.txt" 2>&1
  rc=$((rc + $?))
fi
echo "rc=$rc $(date +%H:%M:%S)" > "$O.done"
