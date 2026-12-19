#!/bin/bash
# HUD4j: 撃破の印の測り = 開発の版のサーバー + 開発の版のクライアント（対戦の形）・往復 100 ms・揺れ 10。撃破の手柄の台本（人の機体がいちばん近い敵を倒す）。1 本 = 1 ジョブ・前景で待つ。
# 使い方: knet.sh <名前> <撃破の秒（試合の頭から）> <回す秒> [クライアントに足す命令（例 "xgear.CCClockFix 0" = 陰性対照 = 前の時計）] [往復の遅れ ms・既定 100]
cd "/c/Users/佐藤　陸/prismfall/prismfall"
N=$1; D=/c/xgear_tools/hud4l; LAG=${5:-100}
CX="xgear.CCClockLog 0.1"; [ -n "$4" ] && CX="$CX, $4"
if [ -e $D/net_$N ]; then echo "🔴 札 $N は在る"; exit 8; fi
(MSYS_NO_PATHCONV=1 H4D=$D bash tools/look/beta/hud4/scripts/h4_gj.sh net_$N py -3 -X utf8 tools/net/xgear_net_run.py --map /Game/XGear/Maps/XGear_CCK_HaloB --sec $3 --lag $LAG --jitter 10 --res 1920x1080 --client-exec "$CX" --server-exec "xgear.CCMatch 1, xgear.CCRuleTest 11, xgear.CCKillTest $2, xgear.CCKillTestNear 1, xgear.CCClockLog 0.1" --out C:/xgear_tools/hud4l/net_$N > /dev/null 2>&1 &)
sleep 2
py -3 -X utf8 tools/look/beta/wait_job.py C:/xgear_tools/hud4l/gj_net_$N.done C:/xgear_tools/hud4l/gj_net_$N.txt 500 | cut -c1-40
tail -1 $D/gj_net_$N.txt | cut -c1-160
ls $D/net_$N | tr '\n' ' '; echo
grep -a "撃破の手柄の台本" $D/net_$N/server.log | cut -c1-200
grep -a "CC-HUD-KM\|撃破の印の決め\|撃破の印を相手の位置に出した" $D/net_$N/client.log | cut -c1-330
