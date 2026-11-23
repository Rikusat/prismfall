#!/usr/bin/env bash
# β P3b（docs/59 C-352）: 形 A（サーバー + クライアント・往復 100 ms ± 10・盤面 B・bot 7・150 秒）を 1 本 = 1 ジョブで回す。
#   引数 1 = 名前（出力 = C:/xgear_tools/net/<名前>）/ 2 = クライアントに足す命令（カンマ区切り・省略可）/ 3 = サーバーに足す命令（省略可）
#   終わりの印 = C:/xgear_tools/net/<名前>.done。読む道具 = tools/look/beta/net/netq_read.py
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
S="/c/xgear_tools/net"; mkdir -p "$S"
N="$1"; CX="${2:-}"; SX="${3:-}"
rm -f "$S/$N.done"
export MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc
py -3 -X utf8 tools/net/xgear_net_run.py --map /Game/XGear/Maps/XGear_CCK_HaloB --sec 150 --lag 100 --jitter 10 ${LOSS:+--loss $LOSS} --out "C:/xgear_tools/net/$N" \
  --server-exec "xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCBots 1, xgear.CCBotSeed 1, xgear.CCBotCost 1, xgear.CCMatchSec 120, xgear.CCEndgameSec 60, xgear.CCNetAuto 1${SX:+, $SX}" \
  --client-exec "xgear.CCNetAuto 1, xgear.CCNetAutoFire 2, xgear.CCSkillProbe 1, xgear.CCAllySilWhy 1${CX:+, $CX}" > "$S/$N.txt" 2>&1
echo "rc=$? $(date +%H:%M:%S)" > "$S/$N.done"
