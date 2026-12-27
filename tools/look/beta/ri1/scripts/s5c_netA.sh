#!/bin/bash
# 控え（走る元 = D:/xgear_tools/ri1s5c/dev/netA.sh・中で呼ぶ台本も元の置き場の物）。次の段は、置き場と札の頭を替えて使う
# 形 A（サーバー + クライアント）を 1 本（1 ジョブ・前景で待つ）。使い方: netA.sh <札> <秒> "<サーバーの命令>" "<クライアントの命令>" [解像度]
#   出力 = D:/xgear_tools/ri1s5c/gates/net_<札>/（server.log・client.log・net_run.txt）
cd "C:/Users/佐藤　陸/prismfall/prismfall" || exit 9
J="py -3 -X utf8 tools/xgear_job.py"; N=net_$1; D=D:/xgear_tools/ri1s5c
[ -e /d/xgear_tools/ri1s5c/gates/$N ] && { echo "🔴 札 $N は在る（上書きしない）"; exit 8; }
MSYS_NO_PATHCONV=1 $J start $N --dir $D -- py -3 -X utf8 tools/net/xgear_net_run.py --map /Game/XGear/Maps/XGear_CCK_HaloB --sec "$2" --lag 100 --jitter 10 --res "${5:-1280x720}" --server-exec "$3" --client-exec "$4" --out $D/gates/$N $NETX 2>&1 | tail -1 | cut -c1-80   # NETX = 足す引数（例 NETX="--until CC-RDM-IN"）
$J wait $N --dir $D 540 2>&1 | tail -1 | cut -c1-80
head -c 400 /d/xgear_tools/ri1s5c/gates/$N/net_run.txt; echo
