#!/bin/bash
# DIST1 手順 4: 形 A（開発の版のサーバー + 開発の版のクライアント・往復 100 ms・揺れ 10・bot あり）を 1 ジョブで起こして前景で待つ。
# 使い方: gmot.sh <名前> <回す秒> "<クライアントの命令>" "<サーバーの足す命令>"
#   重さ = クライアントの xgear.CCHudSeqVar xgear.CCProxyMotion + xgear.CCHudSeq 0:1:… + xgear.CCHudSeqSec 20 → [CC-HUD-SEQ-MS]（段ごとの平均・頭 3 秒は捨てる）
#   数   = 両側の xgear.CCLAMotionLog 0.1 → [LA-MOTION]（同じ機体のサーバーの値とクライアントの値を突き合わせる）
cd "/c/Users/佐藤　陸/prismfall/prismfall"
N=$1; SEC=$2; CX=${3:-}; SX=${4:-}; D=/c/xgear_tools/dist1
SE="xgear.CCMatch 1, xgear.CCBots 1"; [ -n "$SX" ] && SE="$SE, $SX"
if [ ! -e $D/gj_net_$N.txt ]; then
  pwsh -NoProfile -File C:/xgear_tools/hud4l/scripts/env_snap.ps1 -Out "C:/xgear_tools/dist1/env_net_$N.txt" -Sec 3 > /dev/null 2>&1
  if grep -q "止まって聞く" "$D/env_net_$N.txt"; then echo "🔴 OBS か動画の編集が開いている = 起こさない（Ric 2026-12-19 の決まり）"; exit 9; fi
  (MSYS_NO_PATHCONV=1 H4D=$D bash tools/look/beta/hud4/scripts/h4_gj.sh net_$N py -3 -X utf8 tools/net/xgear_net_run.py --map /Game/XGear/Maps/XGear_CCK_HaloB --sec $SEC --lag 100 --jitter 10 --res 1920x1080 --client-exec "$CX" --server-exec "$SE" --out C:/xgear_tools/dist1/net_$N > /dev/null 2>&1 &)
  sleep 2
fi
py -3 -X utf8 tools/look/beta/wait_job.py C:/xgear_tools/dist1/gj_net_$N.done C:/xgear_tools/dist1/gj_net_$N.txt 560 | cut -c1-40
cat $D/gj_net_$N.done 2>/dev/null; tail -1 $D/gj_net_$N.txt | cut -c1-160
grep -a "Join succeeded" $D/net_$N/server.log | head -2 | cut -c1-60
echo "時間切れ・切断の行: $(grep -aci 'timed out\|ConnectionLost\|NetworkFailure\|UNetConnection::Close' $D/net_$N/server.log)"
echo "[LA-MOTION] サーバー $(grep -ac '\[LA-MOTION\]' $D/net_$N/server.log) 行 / クライアント $(grep -ac '\[LA-MOTION\]' $D/net_$N/client.log) 行 ｜ [CC-HUD-SEQ-MS] $(grep -ac 'CC-HUD-SEQ-MS' $D/net_$N/client.log) 行"
