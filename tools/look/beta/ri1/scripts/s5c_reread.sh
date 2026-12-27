#!/bin/bash
# 控え（走る元 = D:/xgear_tools/ri1s5c/dev/reread.sh・中で呼ぶ台本も元の置き場の物）。次の段は、置き場と札の頭を替えて使う
# 撮り済みのログ全部に、今の読み取り役を当て直す（UE は走らせない）。使い方: reread.sh <1 台の札> <形 A の札> [open の札]
cd "C:/Users/佐藤　陸/prismfall/prismfall" || exit 9
R="py -3 -X utf8 tools/net/xgear_rdm_pre_check.py"; S=/d/xgear_tools/ri1s5c/shot_$1; G=/d/xgear_tools/ri1s5c/gates/net_$2; O=/d/xgear_tools/ri1s5c/shot_${3:-$1}
say() { n=$1; shift; out=$("$@" 2>&1); rc=$?; echo "$([ $rc = 0 ] && echo ✅ || echo "❌ rc $rc") $n ｜ $(echo "$out" | grep -a 'RDM-PRE' | cut -c1-90 | tr '\n' ' ')"; [ $rc = 0 ] || echo "$out" | grep -a '❌\|🔴' | head -8 | cut -c1-220; }
f() { [ -e "$1" ]; }
for v in 0 1 2 3 4; do f ${S}_r$v/ue.log && say r$v $R ${S}_r$v/ue.log --role $v --selftest; done
f ${S}_z0/ue.log && say z0 $R ${S}_z0/ue.log --role 0 --want none --scope gate --selftest
for v in 1 2; do f ${S}_z$v/ue.log && say z$v $R ${S}_z$v/ue.log --role $v --want none --selftest; done
f ${S}_off/ue.log && say off $R ${S}_off/ue.log --role 2 --want off
f ${S}_hold/ue.log && say hold $R ${S}_hold/ue.log --role 0 --rig hold --first 3.7 --selftest
f ${S}_holdoff/ue.log && say holdoff $R ${S}_holdoff/ue.log --role 0 --rig holdoff --first 3.7
f ${S}_sc/ue.log && say sc $R ${S}_sc/ue.log --role 0 --scope gate --selftest
f ${S}_scoff/ue.log && say scoff $R ${S}_scoff/ue.log --role 0 --scope off
for b in 0 15; do f ${S}_back$b/ue.log && say back$b $R ${S}_back$b/ue.log --role 0 --back $b --selftest; done
f ${O}_open/ue.log && say open $R ${O}_open/ue.log --role 0 --rig open --selftest
f ${O}_openoff/ue.log && say openoff $R ${O}_openoff/ue.log --role 0 --rig openoff
f ${G}_join/client.log && say 形A-join $R ${G}_join/client.log --server ${G}_join/server.log --role 0 --selftest
f ${G}_late/client.log && say 形A-late $R ${G}_late/client.log --server ${G}_late/server.log --role 0 --want late --selftest
f ${G}_rere/client.log && say 形A-rere $R ${G}_rere/client.log --server ${G}_rere/server.log --role 2 --rere 0 --selftest
f ${G}_cross/client.log && say 形A-cross $R ${G}_cross/client.log --server ${G}_cross/server.log --role 0 --rig cross --selftest
f ${G}_crossbug/client.log && say 形A-crossbug $R ${G}_crossbug/client.log --server ${G}_crossbug/server.log --role 0 --rig crossbug
true
