#!/bin/bash
# HUD4l: 網の監査 hud4l2 §4.3 A = 自機の戻しが xgear.LAClient の値で変わらない事の計器の証拠（N-13 の行 5）。
#   形 A（往復 100 ms・揺れ 10）・bot なし・自動の周回（xgear.CCNetAuto 1 = 両側）・クライアントの口を 20 秒ごとに替える（並びは呼び手が回す）。
# 使い方: gwa.sh <札> <値の並び> [回す秒 280] [クライアントに足す命令（陰性対照・陽性対照）]。1 本 = 1 ジョブ・前景で待つ
cd "/c/Users/佐藤　陸/prismfall/prismfall"
N=$1; SEQ=$2; S=${3:-280}; X=${4:-}; D=/c/xgear_tools/hud4l
CX="xgear.CCNetAuto 1, xgear.CCHudSeqVar xgear.LAClient, xgear.CCHudSeqSec 20, xgear.CCHudSeq $SEQ"
[ -n "$X" ] && CX="$CX, $X"
if [ ! -e $D/gj_net_$N.txt ]; then
  pwsh -NoProfile -File C:/xgear_tools/hud4l/scripts/env_snap.ps1 -Out "C:/xgear_tools/hud4l/env_net_$N.txt" -Sec 3 > /dev/null 2>&1
  if grep -q "止まって聞く" "$D/env_net_$N.txt"; then echo "🔴 OBS か動画の編集が開いている = 起こさない（Ric 2026-12-19 の決まり）"; exit 9; fi
  (MSYS_NO_PATHCONV=1 H4D=$D bash tools/look/beta/hud4/scripts/h4_gj.sh net_$N py -3 -X utf8 tools/net/xgear_net_run.py --map /Game/XGear/Maps/XGear_CCK_HaloB --sec $S --lag 100 --jitter 10 --res 1920x1080 --server-exec "xgear.CCMatch 1, xgear.CCBots 0, xgear.CCNetAuto 1" --client-exec "$CX" --out C:/xgear_tools/hud4l/net_$N > /dev/null 2>&1 &)
  sleep 2
fi
py -3 -X utf8 tools/look/beta/wait_job.py C:/xgear_tools/hud4l/gj_net_$N.done C:/xgear_tools/hud4l/gj_net_$N.txt 560 | cut -c1-60
cat $D/gj_net_$N.done 2>/dev/null; tail -1 $D/gj_net_$N.txt 2>/dev/null | cut -c1-220
