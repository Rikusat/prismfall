#!/usr/bin/env bash
# 控え（走る元 = D:/xgear_tools/ri1s5c/dev/bugx.sh・中で呼ぶ台本も元の置き場の物）。次の段は、置き場と札の頭を替えて使う
# 壊す口 N を入れた規則の台本（80 = 口 24 / 81 = 口 56）を 1 本。札 = <尾>_<台本>_<N>（在る札は包みが断る = 断られたら 🔴 を出す）
#   使い方: bugx.sh <80|81> <N> <札の尾> [行数] [秒]   ・ログがこの回に書かれた事（始めた時刻より新しい）を確かめてから、まとめの行を出す
cd "C:/Users/佐藤　陸/prismfall/prismfall" || exit 9
S=$1; N=$2; T=${3}_${S}_$N; RI=24; SEC=${5:-115}; [ "$S" = 81 ] && { RI=56; SEC=${5:-82}; }
L=/d/xgear_tools/ri1s5c/rt_$T/ue.log
[ -e /d/xgear_tools/ri1s5c/rt_$T ] && { echo "🔴 札 rt_$T は在る = 起こさない"; exit 8; }
T0=$(date +%s)
bash D:/xgear_tools/ri1s5c/dev/rt.sh $T $SEC "xgear.CCRuleTest $S, xgear.CCRi $RI, xgear.CCRdmBug $N" > /d/xgear_tools/ri1s5c/dev/bugx_$T.txt 2>&1
[ -e $L ] || { echo "🔴 ログが無い（起きなかった）"; tail -3 /d/xgear_tools/ri1s5c/dev/bugx_$T.txt; exit 7; }
[ $(stat -c %Y $L) -ge $T0 ] || { echo "🔴 ログが古い"; exit 7; }
echo "札 rt_$T ｜ ログ $(date -d @$(stat -c %Y $L) +%H:%M:%S) ｜ $(grep -a "CC-RDM-BUG\|壊す口" $L | head -1 | sed 's/^\[[^]]*\]\[[ 0-9]*\]LogTemp: \(Warning\|Error\): //' | cut -c1-110)"
grep -a "CC-RITEST.*まとめ" $L | sed 's/.*まとめ/まとめ/' | cut -c1-120
grep -a "CC-RITEST" $L | grep -a "台本 $S ❌" | sed "s/.*台本 $S ❌ //; s/ ｜.*//" | cut -c1-90 | head -${4:-4}
