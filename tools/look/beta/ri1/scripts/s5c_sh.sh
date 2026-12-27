#!/bin/bash
# 控え（走る元 = D:/xgear_tools/ri1s5c/dev/sh.sh・中で呼ぶ台本も元の置き場の物）。次の段は、置き場と札の頭を替えて使う
# 撮る 1 本（1 ジョブ・前景で待つ）。使い方: sh.sh <札> <秒> "<命令>" <撮る間隔の秒>   … 出力 D:/xgear_tools/ri1s5c/shot_<札>/
cd "C:/Users/佐藤　陸/prismfall/prismfall" || exit 9
J="py -3 -X utf8 tools/xgear_job.py"
S=$($J start shot_$1 --dir D:/xgear_tools/ri1s5c -- bash tools/look/beta/ri1/scripts/s5c_shot.sh "$1" "$2" "$3" "${4:-0}" 2>&1)
echo "$S" | tail -1 | cut -c1-60
# 起動の門で断られた = すぐ返す（前は .done を 9 分 待っていた・2026-12-28）
[ -e /d/xgear_tools/ri1s5c/gj_shot_$1.txt ] || { echo "🔴 起きていない（門で断られた）: $(echo "$S" | tail -4 | tr '\n' ' ' | cut -c1-600)"; exit 5; }
$J wait shot_$1 --dir D:/xgear_tools/ri1s5c 540 2>&1 | tail -1 | cut -c1-60
cat D:/xgear_tools/ri1s5c/shot_$1.done
bash D:/xgear_tools/ri1s5c/dev/fr.sh
