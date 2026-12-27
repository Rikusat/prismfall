#!/usr/bin/env bash
# 控え（走る元 = D:/xgear_tools/ri1s5c/dev/room5c.sh・中で呼ぶ台本も元の置き場の物）。次の段は、置き場と札の頭を替えて使う
# 段 5c 確認部屋 ①: 既定のままの bot の試合の行（秒読み 8 秒・違いは xgear.CCRole だけ）を窓で開き、秒読みの間に 1 を押す。使い方: room5c.sh <ロール 0〜2> <札>
#   起こしてから試合の時計 0 まで 約 22〜28 秒（ビルドの後の 1 本目は約 60 秒）= 12 秒から 2 秒おきに 1 を 1 秒 押す（出撃の後の押しは残高が無いので何も買えない）
cd "C:/Users/佐藤　陸/prismfall/prismfall" || exit 9
R=$1; T=$2; G=/d/xgear_tools/ri1s5c/room_$T
[ -e $G ] && { echo "🔴 札 room_$T は在る"; exit 8; }
[ "$(tasklist 2>/dev/null | grep -i -c 'UnrealEditor\|XGear5')" = 0 ] || { echo "🔴 UE が動いている"; exit 7; }
H="10:center:"; for s in $(seq 12 2 ${3:-38}); do H="$H;$s:down:1;$((s+1)):up:1"; done
A=$(seq -s, 10 1 ${4:-42})
pwsh -NoProfile -File tools/look/beta/ri1/scripts/room_hold.ps1 -Tag $T -Cmds "xgear.Shell 0, xgear.CCMatch 1, xgear.CCPreSec 8, xgear.CCBots 1, xgear.CCMoveKind 1, xgear.CCRole $R" -At "$A" -Hold "$H" -Root 'D:\xgear_tools\ri1s5c' | tail -2 | cut -c1-200
tail -1 $G/oscap.txt | cut -c1-90
F='s/^\[[0-9.]*-[0-9.]*\.\([0-9][0-9]\.[0-9][0-9]:[0-9]*\)\]\[[ 0-9]*\]LogTemp: \(Warning\|Error\|Display\): /\1 /'
grep -a "出撃の前: 口の写しを配った\|出撃の前は買えない\|技の絵 役 $R\|相 = 試合\|出撃の前に見せた枠と\|枠 = サーバーの欄を読む\|買えた\|満ちた" $G/ue.log | sed "$F" | cut -c1-170 | head -24
