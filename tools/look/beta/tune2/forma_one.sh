#!/usr/bin/env bash
# 形 A（サーバー + クライアント・往復 100 ms）を 1 本だけ回す（1 本 = 1 ジョブ）。
#   引数 1 = 名前（C:/xgear_tools/board/fa_<名前>）/ 2 = サーバーに足す命令 / 3 = クライアントに足す命令 / 4 = 秒（既定 150）
#   出力 = C:/xgear_tools/board/fa_<名前>.txt・終わりの印 = .done・ログ = C:/xgear_tools/board/fa_<名前>/{server,client}.log
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
N="$1"; SX="$2"; CX="$3"; SEC="${4:-150}"
O="/c/xgear_tools/board/fa_${N}"
rm -f "$O.done"
export MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc
py -3 -X utf8 tools/net/xgear_net_run.py --map /Game/XGear/Maps/XGear_CCK_HaloB --sec "$SEC" --lag 100 --jitter 10 --out "C:/xgear_tools/board/fa_${N}" \
  --server-exec "xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCBots 1, xgear.CCBotSeed 1, xgear.CCBotCost 1, xgear.CCMatchSec 120, xgear.CCEndgameSec 60, xgear.CCNetAuto 1${SX:+, $SX}" \
  --client-exec "xgear.CCNetAuto 1, xgear.CCSkillProbe 1${CX:+, $CX}" > "$O.txt" 2>&1
rc=$?
echo "rc=$rc $(date +%H:%M:%S)" > "$O.done"
