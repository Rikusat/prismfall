#!/bin/bash
# 段 5b 設計の監査 L3・実装の監査 1 巡目（後で 5）: 名指しの誤予測 = 押した刻みの入力が欠ける・1 刻みだけ離した所が欠ける・0.5 秒の内の 2 回押し。形 A・往復 100 ms。使い方: fa11.sh <札> <run|slow>
#   40・46・52 秒 = 加速パネルを 3 つ買う ／ (a) 55.0 秒 V（0.3 秒）+ 54.95〜55.20 秒の包みを送らない ／ (d) 62.0 と 62.25 秒に V を 2 回（0.5 秒の内）／ (b) 70.0 秒 V 0.2 秒 → 0.01 秒 離す → もう一度 0.2 秒 + 70.15〜70.25 秒の包みを送らない
MK=""; [ "$2" = slow ] && MK=", xgear.CCMoveKind 1"
S="xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCBots 0, xgear.CCMatchSec 100, xgear.CCJoinNoFree 1, xgear.CCVfxDo after:38:rdm:me:hash:60000, xgear.CCRole 2, xgear.CCRi 63$MK"
C="xgear.CCRdmRigHold 40:1.2:6/46:1.2:6/52:1.2:6/55:0.3:v/62:0.1:v/62.25:0.1:v/70:0.2:v/70.21:0.2:v, xgear.CCRdmRigDrop 54.95:0.25/70.15:0.10$MK"
bash D:/xgear_tools/ri1s5b/dev/netA.sh $1_drop_$2 112 "$S" "$C" 2>&1 | tail -2 | cut -c1-200
G=/d/xgear_tools/ri1s5b/gates/net_$1_drop_$2
ls -la --time-style=+%H:%M:%S $G/server.log | awk '{print "server.log", $6}'
F='s/^\[[^]]*\]\[[ 0-9]*\]LogTemp: \(Warning\|Error\): //'
echo "== サーバー"; grep -a 'CC-RDM\] t=.*\(使った\|退けた\|買えた\)\|CC-SKILL\] t=.*加速パネル\|CC-FALL' $G/server.log | sed "$F" | cut -c1-220 | head -16
grep -a "加速パネル v2（運動の刻みの中）" $G/server.log | sed 's/.*加速パネル v2/加速パネル v2/' | cut -c1-200
echo "== クライアント"; grep -a -c 'CC-NET-DROP' $G/client.log; grep -a 'CC-NETCAUSE\] 戻し' $G/client.log | sed "$F" | cut -c1-200 | head -24
grep -a 'CC-NET\] 自機' $G/client.log | tail -1 | sed "$F" | cut -c1-330
