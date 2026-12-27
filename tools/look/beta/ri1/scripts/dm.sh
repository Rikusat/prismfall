#!/bin/bash
# 段 5b D: 既定のまま（口の指定なし）・走行の型 1 の bot の試合を 1 本（M の表用）。使い方: d63.sh <札> <種> [比べる相手の札]
#   1 回目 = d63.sh da 1 → C:/xgear_tools/s5/batch/da_s1 ／ 2 回目 = d63.sh db 1 da → da_s1 と 1 字も違わないか
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
T=$1; SD=$2; B=$3; D=D:/xgear_tools/ri1s5b; J="py -3 -X utf8 tools/xgear_job.py"; N=dm_${T}_s$SD; RN=${T}_s$SD
export XGEAR_GATE_DIR=D:/xgear_tools/ri1s5b/gates; GD=/d/xgear_tools/ri1s5b/gates
[ -e /d/xgear_tools/ri1s5b/gj_$N.txt ] && { echo "🔴 札 $N は在る"; exit 8; }
$J start $N --dir $D -- bash tools/look/beta/tune2/det_seed.sh $RN "$SD" "xgear.CCMoveKind 1" "${B:+${B}_s$SD}" | tail -1 | cut -c1-60
[ -e /d/xgear_tools/ri1s5b/gj_$N.txt ] || { echo "🔴 起きていない"; exit 5; }
$J wait $N --dir $D 540 | tail -1 | cut -c1-50
echo "種 $SD（既定のまま）: $(cat $GD/det_$RN.done 2>/dev/null) ｜ $(tail -1 $GD/det_$RN.txt 2>/dev/null | cut -c1-220)"
L=$(ls /c/xgear_tools/s5/batch/$RN/*/server.log 2>/dev/null | head -1)
echo "口: $(LC_ALL=C grep -a -m1 'CC-RI\] \|RuleRi\|xgear.CCRi' "$L" | cut -c1-200)"
