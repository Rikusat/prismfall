#!/usr/bin/env bash
# 段 5b D: 壊す口 13（並びが変わると全部の枠を頭から置き直す）の証人をリグだけで取る（C++ に触らない）。使い方: fa13.sh <札> <0|13>
#   形 A・往復 100 ms: 40 秒にコンデンサを買う（枠 1 が 5 秒 空）→ 43 秒に倒れる（枠 2 の並びが メガ → 砂時計 に替わる）
#   壊さない形 = 枠 1 は買ってから 5 秒後（約 45.8 秒）に戻る ／ 壊す口 13 = 倒れた回り（約 43 秒）に戻る
S="xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCBots 0, xgear.CCMatchSec 70, xgear.CCJoinNoFree 1, xgear.CCRdmPrice 1, xgear.CCRigKillHumanOnce 43, xgear.CCRole 2, xgear.CCRi 63, xgear.CCRdmBug $2"
C="xgear.CCRdmRigHold 40:1.2:1"
bash D:/xgear_tools/ri1s5b/dev/netA.sh $1_slot13_$2 82 "$S" "$C" 2>&1 | tail -2 | cut -c1-200
G=/d/xgear_tools/ri1s5b/gates/net_$1_slot13_$2
ls -la --time-style=+%H:%M:%S $G/server.log | awk '{print "server.log", $6}'
F='s/^\[[^]]*\]\[[ 0-9]*\]LogTemp: \(Warning\|Error\): //'
grep -a 'CC-RDM\] t=.*\(枠を置いた\|買えた\|退けた\|使った\)\|CC-RULE\] t=.*\(撃破\|復帰\) XGearCCPawn_7\|CC-RDM-BUG' $G/server.log | sed "$F" | cut -c1-170 | head -16
