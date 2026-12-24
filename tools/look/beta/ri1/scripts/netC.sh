#!/bin/bash
# 形 A（サーバー + クライアント・往復 100 ms）: クライアントの画面で、敵のジャマーの透明（描かない）と、味方のジャマーの透明（半透明の殻）を、xgear.CCCloakShell 1 → 0 → 1 → 0 → 1 で撮る。使い方: netC.sh <ビルドの札> <名>
cd "C:/Users/佐藤　陸/prismfall/prismfall" || exit 9
. C:/xgear_tools/ri1vfx/dev/dfguard.sh
T=$1; N=$2; O=C:/xgear_tools/ri1s2c/cap/$N; [ -e "$O" ] && { echo "🔴 $O は在る"; exit 3; }; mkdir -p "$O"
py -3 -X utf8 -c "
L=[]
for nm,t0 in (('E',25.0),('A',33.0)):
    L.append('%.3f xgear.CCCap C:/xgear_tools/ri1s2c/cap/$N/%s 0.00/0.40/0.80/1.20/1.60 1 1'%(t0+1.199,nm))
    L+=['%.3f xgear.CCCloakShell %d'%(t0+1.2+0.2+0.4*i,v) for i,v in enumerate((${SEQ:-0,1,0,1}))]
open('C:/xgear_tools/ri1s2c/dev/cli_$N.txt','w',encoding='ascii',newline='\n').write('\n'.join(sorted(L,key=lambda s:float(s.split()[0])))+'\n')"
SV="xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCBots 0, xgear.CCMatchSec 400, xgear.CCJoinNoFree 1, xgear.CCRole 0, xgear.CCIdleFwd 0"
for r in "27:me:0:-104:0" "27.2:foe:9:2" "27.3:ally:-90:30" "28.0:foeskill:alt:4:5.0" "34.0:foe:90:40" "34.3:ally:9:2" "36.0:allyskill:alt:4:5.0"; do SV="$SV, xgear.CCVfxDo after:$r"; done
bash tools/look/beta/ri1/scripts/g2c.sh $T netl $N 46 "$SV" "xgear.CCRiCliLog 1, xgear.CCIdleFwd 0, xgear.CCTeamColor 2, xgear.CCSkyT 90, xgear.CCRoleScriptFile C:/xgear_tools/ri1s2c/dev/cli_$N.txt"
D=C:/xgear_tools/ri1s2c/gates/net_${T}_$N
echo "-- server"; LC_ALL=C grep -a "CC-ALT\] t=\|リグ foeskill\|リグ allyskill" $D/server.log | sed 's/^\[[^]]*-\([0-9.:]*\)\]\[[ 0-9]*\]\(LogTemp: Warning: \)*/\1 /' | cut -c1-170 | head -10
echo "-- client"; LC_ALL=C grep -a "CC-CAP\] 始め\|CC-CAP\] 終わり\|CC-ALT\] 見え.*: [0-9] → [12]\|CC-ALT\] 見え.*: [12] → " $D/client.log | sed 's/^\[[^]]*-\([0-9.:]*\)\]\[[ 0-9]*\]LogTemp: Warning: /\1 /' | cut -c1-170 | head -14
ls $O | wc -l; df -k /c | tail -1 | awk '{printf "%.2f GiB\n", $4/1048576}'; date '+%H:%M:%S'
