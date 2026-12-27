#!/usr/bin/env bash
# 段 5b 確認部屋 ①: 既定のままの bot の試合の行（違いは xgear.CCRole だけ）を窓で開いて同じ順に押す。使い方: room1.sh <ロール 0〜4> <技のキー>
cd "C:/Users/佐藤　陸/prismfall/prismfall" || exit 9
R=$1; K=$2; G=/d/xgear_tools/ri1s5b/room_d1_r$R
[ -e $G ] && { echo "🔴 札 room_d1_r$R は在る"; exit 8; }
[ "$(tasklist 2>/dev/null | grep -i -c 'UnrealEditor\|XGear5')" = 0 ] || { echo "🔴 UE が動いている"; exit 7; }
pwsh -NoProfile -File tools/look/beta/ri1/scripts/room_hold.ps1 -Tag d1_r$R -Cmds "xgear.Shell 0, xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCBots 1, xgear.CCMoveKind 1, xgear.CCRole $R" -At "50,62,118,128,240,248" -Hold "45:center:;58:tap:$K;59:down:LMB;64:up:LMB;112:down:1;114:down:1;117:up:1;124:down:R;130:up:R;232:down:3;234:down:3;237:up:3;244:tap:V" -Root 'D:\xgear_tools\ri1s5b' > /d/xgear_tools/ri1s5b/dev/room1_r$R.txt 2>&1
tail -1 $G/oscap.txt | cut -c1-60
F='s/^\[[^]]*\]\[[ 0-9]*\]LogTemp: \(Warning\|Error\): //'
grep -a "技の絵" $G/ue.log | sed "$F" | sed 's/^.*技の絵 //' | cut -c1-60 | tr '\n' '/'; echo
grep -a "CC-RDM\] t=.*PILOT.*\(買えた\|使った\|退けた\|を置いた（盤面\)" $G/ue.log | sed "$F" | cut -c1-150
grep -a "CC-RI\] t=.*XGearCCPawn_0\|CC-SKILL\] t=.*XGearCCPawn_0" $G/ue.log | sed "$F" | cut -c1-110 | head -3
grep -a "CC-RULE\] t=.*撃破 XGearCCPawn_0" $G/ue.log | sed "$F" | cut -c1-40 | tr '\n' '/'; echo
