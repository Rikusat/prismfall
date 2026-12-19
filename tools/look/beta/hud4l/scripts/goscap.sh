#!/bin/bash
# HUD4l: oscap.ps1（製品の版を起こして OS の側から窓を撮る・キー）を 1 ジョブで起こして前景で待つ。
# 使い方: goscap.sh <札 = 出す置き場> <exe> <撮る秒（カンマ）> [exe の引数] [キー（秒:キー;…）]
cd "/c/Users/佐藤　陸/prismfall/prismfall"
N=$1; EXE=$2; AT=$3; XA=${4:-}; KEYS=${5:-}; D=/c/xgear_tools/hud4l
if [ ! -e $D/gj_os_$N.txt ]; then
  (H4D=$D bash tools/look/beta/hud4/scripts/h4_gj.sh os_$N pwsh -NoProfile -File C:/xgear_tools/hud4l/scripts/oscap.ps1 -Exe "$EXE" -Out "C:\\xgear_tools\\hud4l\\$N" -At "$AT" -ExeArgs "$XA" -Keys "$KEYS" > /dev/null 2>&1 &)
  sleep 2
fi
py -3 -X utf8 tools/look/beta/wait_job.py C:/xgear_tools/hud4l/gj_os_$N.done C:/xgear_tools/hud4l/gj_os_$N.txt 560 | cut -c1-60
cat $D/gj_os_$N.done 2>/dev/null; tail -3 "$D/$N/oscap.txt" 2>/dev/null | cut -c1-160
