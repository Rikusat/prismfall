#!/bin/bash
# DIST1 手順 3a: closetest2.ps1 を 1 ジョブで起こして前景で待つ。使い方: gclose.sh <札> <exe> <Wait 秒> [exe の引数] [キー]
cd "/c/Users/佐藤　陸/prismfall/prismfall"
N=$1; EXE=$2; W=$3; XA=${4:-}; KEYS=${5:-}; D=/c/xgear_tools/dist1
if [ ! -e $D/gj_close_$N.txt ]; then
  pwsh -NoProfile -File C:/xgear_tools/hud4l/scripts/env_snap.ps1 -Out "C:/xgear_tools/dist1/env_close_$N.txt" -Sec 2 > /dev/null 2>&1
  if grep -q "止まって聞く" "$D/env_close_$N.txt"; then echo "🔴 OBS か動画の編集が開いている = 起こさない（Ric 2026-12-19 の決まり）"; exit 9; fi
  (H4D=$D bash tools/look/beta/hud4/scripts/h4_gj.sh close_$N pwsh -NoProfile -File C:/xgear_tools/hud4l/scripts/closetest2.ps1 -Exe "$EXE" -Out "C:\\xgear_tools\\dist1\\$N" -Wait $W -ExeArgs:"$XA" -Keys:"$KEYS" > /dev/null 2>&1 &)
  sleep 2
fi
py -3 -X utf8 tools/look/beta/wait_job.py C:/xgear_tools/dist1/gj_close_$N.done C:/xgear_tools/dist1/gj_close_$N.txt 560 | cut -c1-60
cat $D/gj_close_$N.done 2>/dev/null; grep -a "close \|✅\|🔴\|child" "$D/$N/close.txt" 2>/dev/null | cut -c1-200
