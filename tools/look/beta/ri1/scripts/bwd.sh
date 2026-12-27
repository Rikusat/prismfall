#!/usr/bin/env bash
# 段 5b D: 通信量 1 本（形 A・bot 7 + 人 1・段 5a の測りと同じ命令。口は渡さない = 既定 ／ 2 つ目の引数 r0 = サーバーだけ xgear.CCRi 0・手元は何も渡さない）
#   使い方: bwd.sh <札> <def|r0>
X=""; [ "$2" = r0 ] && X=", xgear.CCRi 0"
S="xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCBots 1, xgear.CCMatchSec 400, xgear.CCMoveKind 1, xgear.CCRdmStart 12000$X"
bash D:/xgear_tools/ri1s5b/dev/netA.sh bw_$1 110 "$S" "xgear.CCSkillProbe 1" 2>&1 | tail -1 | cut -c1-120
G=/d/xgear_tools/ri1s5b/gates/net_bw_$1
ls -la --time-style=+%H:%M:%S $G/client.log | awk '{print "client.log", $6}'
py -3 -X utf8 D:/xgear_tools/ri1s5b/dev/bw.py $G/client.log
F='s/^\[[^]]*\]\[[ 0-9]*\]LogTemp: \(Warning\|Error\): //'
echo "サーバー: [CC-RDM] $(grep -a -c 'CC-RDM\]' $G/server.log) 行 ｜ 口の指定 = $(grep -a -m1 'Command Line' $G/server.log | grep -o 'xgear.CCRi [0-9]*' | head -1)（空 = 既定）"
echo "手元: 技の絵の行 = $(grep -a 'CC-HUD-PARTS\] 技の絵' $G/client.log | grep -o '口 xgear.CCRi [0-9]*' | sort | uniq -c | tr '\n' ' ') ｜ 口の指定 = $(grep -a -m1 'Command Line' $G/client.log | grep -o 'xgear.CCRi [0-9]*' | head -1)（空 = 既定）"
grep -a 'CC-SKILLV\] t=' $G/client.log | tail -1 | sed "$F" | grep -o '戻し [^｜]*' | cut -c1-120
