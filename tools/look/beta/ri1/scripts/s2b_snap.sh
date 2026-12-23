#!/usr/bin/env bash
# RI1 段 2b（台帳 C-441）: 形 A で人の機体を 1 回倒し、復帰した後に船体が置き直しの向きから何度曲がったかを読む。1 回の呼び出しに 1 本（約 80 秒）
#   使い方: s2b_snap.sh <札> <xgear.CCSnapAim 1|2|0> <復帰の知らせを遅らせる秒（0 = 遅らせない）>
set -o pipefail   # 🔴 監査 2 巡目 気づき 2
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
S="xgear.CCMatch 1, xgear.CCBots 1, xgear.CCBotPlayer 0, xgear.CCRuleTest 74, xgear.CCRi 7, xgear.CCRole 0, xgear.CCJoinNoFree 1, xgear.CCRigKillHumanOnce 27"
C="xgear.CCIdleFwd 0, xgear.CCSnapAim $2"; [ "$3" != "0" ] && C="$C, xgear.CCRigDeadRepLate $3"
bash tools/look/beta/ri1/scripts/g2b.sh "$1" netl snap 46 "$S" "$C" 2>&1 | tail -1 | cut -c1-80 || exit $?
LC_ALL=C grep -a "CC-NETSNAP" /c/xgear_tools/ri1s2b/gates/net_$1_snap/client.log | cut -c12-24,60-460 | tee /c/xgear_tools/ri1s2b/gates/net_$1_snap/snap.txt | tail -4
py -3 -X utf8 tools/look/beta/ri1/scripts/snap_judge.py C:/xgear_tools/ri1s2b/gates/net_$1_snap $([ "$2" = 1 ] || echo --neg) | tee -a /c/xgear_tools/ri1s2b/gates/net_$1_snap/snap.txt   # 線 = 今の形 ≤ 5°・陰性（2・0）≥ 10°（サーバーが置いた向きと比べる）
