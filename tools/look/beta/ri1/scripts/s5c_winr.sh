#!/bin/bash
# 控え（走る元 = D:/xgear_tools/ri1s5c/dev/winr.sh・中で呼ぶ台本も元の置き場の物）。次の段は、置き場と札の頭を替えて使う
# RI1 段 5c A の確かめ 16（DESIGN_ri1.md §16.21 G・実装の監査 2 巡目 5）: 描かないサーバー 1 本 + 窓つきのクライアント 1 本（形 A・往復 100 ms・揺れ 10）で、秒読みの間に窓へ本物の R キーを押す。1 ジョブ・前景。
#   使い方: winr.sh <札> <open|openoff>      出力 = gates/net_<札>/（server.log・client.log）・room_<札>/（窓の枚と oscap.txt）
#   時刻（秒 = クライアントを起こしてから）: 44 = R（開く）→ 出撃 = 約 68（サーバーの秒読み 70 秒）→ 84 = もう 1 度 R（自分で開く）→ 100 で終わり
cd "C:/Users/佐藤　陸/prismfall/prismfall" || exit 9
export LC_ALL=C.UTF-8
T=$1; K=$2; N=net_$T; D=D:/xgear_tools/ri1s5c; J="py -3 -X utf8 tools/xgear_job.py"
[ -e /d/xgear_tools/ri1s5c/gates/$N ] || [ -e /d/xgear_tools/ri1s5c/room_$T ] && { echo "🔴 札 $T は在る（上書きしない）"; exit 8; }
[ "$(tasklist 2>/dev/null | grep -i -c 'UnrealEditor\|XGear5')" = 0 ] || { echo "🔴 UE が動いている"; exit 7; }
CX="NetEmulation.PktLag 50, NetEmulation.PktLagVariance 10"; [ "$K" = openoff ] && CX="$CX, xgear.CCPreGate 3"
SA="xgear.CCMatch 1, xgear.CCBots 1, xgear.CCMoveKind 1, xgear.CCJoinNoFree 1, xgear.CCRole 0, xgear.CCPreSec ${PRE:-70}"
MSYS_NO_PATHCONV=1 $J start $N --dir $D -- py -3 -X utf8 tools/net/xgear_net_run.py --map /Game/XGear/Maps/XGear_CCK_HaloB --server-only --sec ${SEC:-112} --lag 100 --jitter 10 --server-exec "$SA" --out $D/gates/$N 2>&1 | tail -1 | cut -c1-90
ok=0; for i in $(seq 1 90); do grep -aq '聞き始めた' /d/xgear_tools/ri1s5c/gj_$N.txt 2>/dev/null && { ok=1; break; }; sleep 1; done
[ $ok = 1 ] || { echo "🔴 サーバーが聞き始めない"; $J wait $N --dir $D 200 | tail -1; exit 6; }
pwsh -NoProfile -File tools/look/beta/ri1/scripts/oscap_hold.ps1 -Exe 'C:\Program Files\Epic Games\UE_5.7\Engine\Binaries\Win64\UnrealEditor.exe' -Out "D:\\xgear_tools\\ri1s5c\\room_$T" \
  -At "${AT:-42,46,60,64,66,67,68,69,70,71,72,76,82,86,92}" -Hold "${HOLD:-44:tap:R;84:tap:R;100:center:}" \
  -ExeArgs "\"C:\\UE\\XGear5\\XGear5.uproject\" 127.0.0.1:7787 -game -windowed -ResX=1600 -ResY=900 -unattended -nosplash -log=XGearNet_client.log -XGearNoSavedSettings -ExecCmds=\"$CX\"" | tail -2
$J wait $N --dir $D 400 2>&1 | tail -1 | cut -c1-90
grep -a 'key t=\|🔴' /d/xgear_tools/ri1s5c/room_$T/oscap.txt | cut -c1-120
py -3 -X utf8 tools/net/xgear_rdm_pre_check.py $D/gates/$N/client.log --server $D/gates/$N/server.log --role 0 --rig $K $([ "$K" = open ] && echo --selftest)
echo "読み取り役の rc = $?"
