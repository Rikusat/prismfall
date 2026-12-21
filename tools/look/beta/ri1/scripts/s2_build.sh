#!/bin/bash
# RI1 段 2（段 1d の締めを含む）: 開発の版のビルド・取り込みを、包み tools/xgear_job.py で 1 ジョブ起こして前景で待つ（1 回の呼び出しに 1 本）。
# 使い方: s2_build.sh build <札> ｜ s2_build.sh cont <札> <段の番号> ｜ 終わっていなければ同じ行をもう一度（待つだけ）
cd "/c/Users/佐藤　陸/prismfall/prismfall"
K=$1; T=$2; D=C:/xgear_tools/ri1s2; J="py -3 -X utf8 tools/xgear_job.py"
export XGEAR_GATE_DIR=C:/xgear_tools/ri1s2/gates
case "$K" in
  build) N=build_$T; A="--skip-pull --no-launch --kill --skip-content";;
  cont)  N=cont_$T;  A="--skip-pull --skip-build --content $3 --no-launch --kill";;
  *) echo "種類が違う: $K"; exit 9;;
esac
[ -e /c/xgear_tools/ri1s2/gj_$N.txt ] || $J start $N --dir $D -- bash tools/look/beta/board/run_ready.sh ri1s2_$N $A | tail -1 | cut -c1-60
$J wait $N --dir $D 560 | tail -1 | cut -c1-70
cat /c/xgear_tools/ri1s2/gates/ri1s2_$N.done 2>/dev/null
grep -n 'error\|エラー\|🔴' /c/xgear_tools/ri1s2/gates/ri1s2_$N.txt 2>/dev/null | head -20 | cut -c1-300
tail -3 /c/xgear_tools/ri1s2/gates/ri1s2_$N.txt 2>/dev/null | cut -c1-240
