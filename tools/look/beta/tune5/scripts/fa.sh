#!/usr/bin/env bash
# tune5 旧の音の差し替え 1 回目（網の監査 r1 の判断できない 1 = N-13）: 形 A（サーバー + クライアント・往復 100 ms・tune4 の fa.sh と同じ引数）を 1 本だけ回す（1 本 = 1 ジョブ）。
#   写しの元 = C:/xgear_tools/tune4/fa.sh。環境 LAG = 往復の遅れ ms（既定 100）・LOSS = 欠け %（既定 0）
#   引数 1 = 名前（C:/xgear_tools/tune5/fa_<名前>）/ 2 = サーバーに足す命令 / 3 = クライアントに足す命令 / 4 = 秒（既定 150）
#   🔴 前のランは消さない（名前ごとの新しいフォルダ）
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
N="$1"; SX="$2"; CX="$3"; SEC="${4:-150}"
O="/c/xgear_tools/tune5/fa_${N}"
rm -f "$O.done"
export MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc
py -3 -X utf8 tools/net/xgear_net_run.py --map /Game/XGear/Maps/XGear_CCK_HaloB --sec "$SEC" --lag "${LAG:-100}" --jitter 10 --loss "${LOSS:-0}" --out "C:/xgear_tools/tune5/fa_${N}" \
  --server-exec "xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCBots 1, xgear.CCBotSeed 1, xgear.CCBotCost 1, xgear.CCMatchSec 120, xgear.CCEndgameSec 60, xgear.CCNetAuto 1${SX:+, $SX}" \
  --client-exec "xgear.CCNetAuto 1, xgear.CCNetAutoFire 2, xgear.CCSkillProbe 1, xgear.CCAllySilWhy 1${CX:+, $CX}" > "$O.txt" 2>&1
rc=$?
echo "rc=$rc $(date +%H:%M:%S)" > "$O.done"
