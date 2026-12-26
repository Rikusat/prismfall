#!/bin/bash
# 段 5b C: 敵どうしの人 2 人（形 A・クライアント 2 本・2 本目は描かない）= 持ち主だけの欄とノイズのビットが相手に届かない事。使い方: fa12.sh <札>
#   サーバー = リグ xgear.CCRigJoinFoe 1（2 人目を相手のチームへ）・両方ジャマー・入力の番号 1200 ごろに両方を盤面 (0, 0) へ置く（xgear.CCNetPlace）
#   1 人目 = 残高 60,000 を貰う（55 秒）→ ノイズビーコンを買う（60 秒）→ 110 秒に V で置く = 2 人目（敵）がノイズの中
S="xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCBots 0, xgear.CCMatchSec 170, xgear.CCJoinNoFree 1, xgear.CCRigJoinFoe 1, xgear.CCIdleFwd 0, xgear.CCRole 4, xgear.CCRi 63, xgear.CCVfxDo after:55:rdm:me:hash:60000, xgear.CCNetPlace 600:0:0:90"
C1="xgear.CCIdleFwd 0, xgear.CCRdmRigHold 60:1.2:8/110:0.3:v"
C2="xgear.CCIdleFwd 0"
bash D:/xgear_tools/ri1s5b/dev/netA2.sh $1_foe2 185 "$S" "$C1" "$C2" 2>&1 | tail -2 | cut -c1-240
G=/d/xgear_tools/ri1s5b/gates/net_$1_foe2
ls -la --time-style=+%H:%M:%S $G/*.log | awk '{print $7, $6}'
F='s/^\[[^]]*\]\[[ 0-9]*\]LogTemp: \(Warning\|Error\): //'
echo "== サーバー"; grep -a 'CCRigJoinFoe\|CC-NETPLACE\|CC-RDM\] t=.*\(買えた\|使った\|退けた\)\|ビーコン' $G/server.log | sed "$F" | cut -c1-230 | head -10
grep -a 'CC-STORE-NET' $G/server.log | sed "$F" | cut -c1-260 | tail -2
for c in client client2; do echo "== $c"; grep -a 'CC-STORE-NET' $G/$c.log | sed "$F" | cut -c1-260 | tail -6; grep -a 'CC-JAM-L' $G/$c.log | sed "$F" | cut -c1-140 | head -4; done
