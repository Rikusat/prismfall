#!/bin/bash
# HUD4l 手順 5: 盤面 B を、ゲートの表（data/gate_runs_cck.txt）に混ぜずに 1 本（UE のログを残す = 窓ごとの fps を読む）。1 本 = 1 ジョブ・前景で待つ。
#   命令はゲートと同じ（tools/look/c2p/gate1.sh の cck と同じ xgear_cc_runs.py --kit --n 1）。違いは --out と --keep だけ。
# 使い方: gcck_iso.sh <札> [待つ秒]。終わっていなければ同じ行をもう一度（待つだけ）
cd "/c/Users/佐藤　陸/prismfall/prismfall"
T=$1; W=${2:-560}; D=/c/xgear_tools/hud4l
if [ ! -e $D/gj_cckiso_$T.txt ]; then
  (MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc H4D=$D bash tools/look/beta/hud4/scripts/h4_gj.sh cckiso_$T py -3 tools/xgear_cc_runs.py --kit --n 1 --start 1 --out C:/xgear_tools/hud4l/cckiso_$T.txt --keep C:/xgear_tools/hud4l/cckiso_${T}_keep > /dev/null 2>&1 &)
  sleep 2
fi
py -3 -X utf8 tools/look/beta/wait_job.py C:/xgear_tools/hud4l/gj_cckiso_$T.done C:/xgear_tools/hud4l/gj_cckiso_$T.txt $W | cut -c1-60
cat $D/gj_cckiso_$T.done 2>/dev/null
[ -e $D/cckiso_$T.txt ] && echo "ok=$(grep -c '✅' $D/cckiso_$T.txt) ng=$(grep -E -c '(決定論的|間欠的|致命的) +(❌|🔴|未測定)' $D/cckiso_$T.txt) $(grep -a '性能' $D/cckiso_$T.txt | grep -o '最小 [0-9.]* fps[^）]*）')"
