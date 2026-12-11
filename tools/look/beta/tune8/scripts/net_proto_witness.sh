#!/usr/bin/env bash
# tune8（網の監査 tune8 の「判断できない 2」）: スタンドアロンでない世界（専用サーバー + クライアント）で操作の試作の口を入れても、試作が掛からない事の証人のラン（1 本 = 1 ジョブ）。
#   引数 1 = 札（出力 C:/xgear_tools/tune8/net_wit_<札>/）。見る物 = クライアントのログに「[CC-PROTO] 🔴 スタンドアロンの世界でない」が在り、「[CC-PROTO] 入（」が 0 行。
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
T="$1"; O="/c/xgear_tools/tune8/net_wit_$T"
py -3 -X utf8 tools/look/beta/tune8/scripts/mem_gate.py "net_wit $T" || { echo "🔴 メモリの門で止まった"; exit 7; }
if [ -d "$O" ]; then echo "🔴 札 $T は在る"; exit 8; fi
MSYS_NO_PATHCONV=1 py -3 -X utf8 tools/net/xgear_net_run.py --map /Game/XGear/Maps/XGear_CCK_HaloB --sec 45 --lag 100 --jitter 10 --out "C:/xgear_tools/tune8/net_wit_$T" \
  --server-exec "xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCBots 1, xgear.CCBotSeed 1, xgear.CCMatchSec 120, xgear.CCEndgameSec 60, xgear.CCNetAuto 1, xgear.CCProto 1" \
  --client-exec "xgear.CCProto 1, xgear.CCProtoLog 2${2:+, $2}" > "$O.txt" 2>&1
rc=$?
echo "rc=$rc $(date +%H:%M:%S) ｜ クライアント: 歯止めの行 $(grep -a -c 'CC-PROTO\] 🔴 スタンドアロンの世界でない' "$O"/client*.log 2>/dev/null | tr '\n' ' ') ・入の行 $(grep -a -c 'CC-PROTO\] 入（' "$O"/client*.log 2>/dev/null | tr '\n' ' ') ｜ サーバー: 歯止めの行 $(grep -a -c 'CC-PROTO\] 🔴 スタンドアロンの世界でない' "$O"/server.log 2>/dev/null) ・入の行 $(grep -a -c 'CC-PROTO\] 入（' "$O"/server.log 2>/dev/null)" > "$O.done"
cat "$O.done"
