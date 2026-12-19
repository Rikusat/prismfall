#!/bin/bash
# HUD4l 手順 2（重さ）+ 網の監査 hud4l の N-13 の行: 形 A（サーバー + クライアント・往復 100 ms・揺れ 10・bot あり）で、クライアントの xgear.LAClient を
#   20 秒ごとに切り替える（同じランの前と後）。重さ = クライアントの [CC-HUD-SEQ-MS]（段ごとの平均・段の頭 3 秒は捨てる）/ 網 = [LA]・[LA-CLIENT]・[CC-NETCAUSE] 戻し。
# 使い方: gwn.sh <札> <値の並び（例 0:1:3:0:1:3:…）> [回す秒 280]。1 本 = 1 ジョブ・前景で待つ。終わっていなければ同じ行をもう一度（待つだけ）
cd "/c/Users/佐藤　陸/prismfall/prismfall"
N=$1; SEQ=$2; S=${3:-280}; D=/c/xgear_tools/hud4l
if [ ! -e $D/gj_net_$N.txt ]; then
  pwsh -NoProfile -File C:/xgear_tools/hud4l/scripts/env_snap.ps1 -Out "C:/xgear_tools/hud4l/env_net_$N.txt" -Sec 3 > /dev/null 2>&1
  if grep -q "止まって聞く" "$D/env_net_$N.txt"; then echo "🔴 OBS か動画の編集が開いている = 起こさない（Ric 2026-12-19 の決まり）"; exit 9; fi
  (MSYS_NO_PATHCONV=1 H4D=$D bash tools/look/beta/hud4/scripts/h4_gj.sh net_$N py -3 -X utf8 tools/net/xgear_net_run.py --map /Game/XGear/Maps/XGear_CCK_HaloB --sec $S --lag 100 --jitter 10 --res 1920x1080 --server-exec "xgear.CCMatch 1, xgear.CCBots 1" --client-exec "xgear.CCHudSeqVar xgear.LAClient, xgear.CCHudSeqSec 20, xgear.CCHudSeq $SEQ" --out C:/xgear_tools/hud4l/net_$N > /dev/null 2>&1 &)
  sleep 2
fi
py -3 -X utf8 tools/look/beta/wait_job.py C:/xgear_tools/hud4l/gj_net_$N.done C:/xgear_tools/hud4l/gj_net_$N.txt 560 | cut -c1-60
cat $D/gj_net_$N.done 2>/dev/null; tail -1 $D/gj_net_$N.txt 2>/dev/null | cut -c1-200
