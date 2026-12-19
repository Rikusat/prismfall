#!/bin/bash
# HUD4l（HUD4k の台本の写し）: LOAD1 の測り直し = 開発の版のサーバー + クライアント（製品の版か開発の版）・往復 100 ms・揺れ 10・フレームの計器（1 本 = 1 ジョブ・前景で待つ）
# 使い方: gnet.sh <名前> <ship|dev> <当たりの台本の秒> <撃破の手柄の台本の秒> <回す秒> [入る秒 = 製品の版だけ・既定 12] [足すクライアントの引数]
cd "/c/Users/佐藤　陸/prismfall/prismfall"
N=$1; KIND=$2; D=/c/xgear_tools/hud4l; JA=${6:-12}
CA="-XGearFrameRec=C:/xgear_tools/hud4l/rec_$N.csv"; CE=()
if [ "$KIND" = "ship" ]; then CA="$CA -XGearJoin=127.0.0.1:7787 -XGearJoinAt=$JA"; CE=(--client-exe "C:/xgear_tools/hud4l/stage/Windows/XGear5/Binaries/Win64/XGear5-Win64-Shipping.exe"); fi
[ -n "$7" ] && CA="$CA $7"
(MSYS_NO_PATHCONV=1 H4D=$D bash tools/look/beta/hud4/scripts/h4_gj.sh net_$N py -3 -X utf8 tools/net/xgear_net_run.py --map /Game/XGear/Maps/XGear_CCK_HaloB --sec $5 --lag 100 --jitter 10 "--client-args=$CA" "${CE[@]}" --client-exec "xgear.CCSkillProbe 1, xgear.CCClockLog 0.1" --server-exec "xgear.CCMatch 1, xgear.CCRuleTest 11, xgear.CCHitTest $3, xgear.CCKillTest $4, xgear.CCClockLog 0.1" --out C:/xgear_tools/hud4l/net_$N > /dev/null 2>&1 &)
sleep 2
py -3 -X utf8 tools/look/beta/wait_job.py C:/xgear_tools/hud4l/gj_net_$N.done C:/xgear_tools/hud4l/gj_net_$N.txt 500 | cut -c1-40
tail -1 $D/gj_net_$N.txt | cut -c1-160
echo "== フレーム"; py -3 -X utf8 tools/net/xgear_frame_rec.py C:/xgear_tools/hud4l/rec_$N.csv --gate 2>&1 | grep -a "①\|②\|画が出\|✅\|❌\|🔴" | cut -c1-320
grep -a "Login request\|Join request\|Join succeeded" $D/net_$N/server.log | cut -c1-48
echo "時間切れ・切断の行: $(grep -aci 'timed out\|ConnectionLost\|NetworkFailure\|UNetConnection::Close' $D/net_$N/server.log)"
