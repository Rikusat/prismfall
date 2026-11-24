#!/usr/bin/env bash
# docs/78 §5t: ロールを 1 つ抜いた編成どうしの総当たり（種 1〜2 × 編成 20 = 40 試合）の 1 ジョブ（≤ 18 分 = 続きから回す）。
#   引数 1 = 束の名前（tools/look/cc_final/s5/<名前>.jsonl）/ 2 = サーバーへ渡す cvar（カンマ区切り・既定 = 乗り換え切）
#   終わりの印 = C:/xgear_tools/board/k3_<名前>.done（rc と時刻と、今の行の数）
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
N="$1"; X="${2:-xgear.CCBotSwap 0}"; SD="${3:-1-2}"   # 3 = 種（既定 1-2・on4 = 3-4）
O="/c/xgear_tools/board/k3_${N}"
rm -f "$O.done"
export MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc
py -3 -X utf8 tools/net/xgear_bot_batch.py --name "$N" --seeds "$SD" --comps 11,12,13,14,15,17,18,19,20,21,23,24,25,26,27,29,30,31,32,33 --exec "$X" --max-min 18 > "$O.txt" 2>&1
rc=$?
J="tools/look/cc_final/s5/${N}.jsonl"
n=0; [ -f "$J" ] && n=$(grep -c . "$J")
echo "rc=$rc $(date +%H:%M:%S) rows=$n" > "$O.done"
