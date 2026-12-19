#!/bin/bash
# RI1 段 1: RUNBOOK に書く「Ric が手で起こす命令」（窓つき）を、同じ引数で 1 回だけ起こして、見えの口が働いた行を数える（約 50 秒で自分が起こした物だけ止める）。
# 使い方: hand_test.sh <札> <xgear.CCRiDemoLoop の値>
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
py -3 -X utf8 tools/xgear_job.py gate "hand_test $1" --owner "$(cat /proc/$$/winpid)" || exit $?
L=C:/xgear_tools/ri1s1/hand_$1.log
MSYS_NO_PATHCONV=1 "/c/Program Files/Epic Games/UE_5.7/Engine/Binaries/Win64/UnrealEditor.exe" "C:\\UE\\XGear5\\XGear5.uproject" /Game/XGear/Maps/XGear_CCK_HaloB -game -windowed -ResX=1600 -ResY=900 -log -abslog=$L \
  -ExecCmds="xgear.Shell 0, xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCBots 1, xgear.CCRole 1, xgear.CCIdleFwd 0, xgear.CCRiDemoLoop $2" &
P=$!
sleep 55
kill $P 2>/dev/null; sleep 3
tasklist 2>/dev/null | grep -i UnrealEditor | awk '{print $2}' | while read w; do taskkill //PID $w //F > /dev/null 2>&1; done
echo "見えの行 [CC-X3] = $(grep -a -c 'CC-X3\]' $L)・出した行 = $(grep -a -c 'CC-X3\] スローフィールドの見え\|CC-X3\] 回復の弾の見え' $L)"
grep -a 'CC-X3\] 見えの計器' $L | tail -1 | sed 's/^.*CC-X3\]/[CC-X3]/' | cut -c1-120
