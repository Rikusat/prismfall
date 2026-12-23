#!/usr/bin/env bash
# RI1 段 2b: 形 A の台本 74 の 1 本（サーバー + クライアント・往復 100 ms）を起こして前景で待ち、読む道具まで。もう一度同じ行 = 待つだけ。
#   s2b_74.sh <札> <名>   名 = 74a 役 0 / 74b 役 2 / 74dm 役 1（動きながら F）/ 74p 役 0・突き出しの 150 を受ける / 74j 役 4 / 74n2 口 0・役 2 / 74dn 役 1 の陰性 / 74jn 役 4 の陰性 / 74sn 照準を戻さない陰性 / 74f 役 3 = 飛んで場の上へ → 突き出しの瞬間も宙 → 右クリックで降りて床に着く
#   キーと線 = STATE_s2.md「ゲートの線」（段 2b の決まり = docs/100 §12.3 に読み替え）。秒 = 台本 74 の最後の行までの実測 + 余り
set -o pipefail   # 🔴 網の監査 2 巡目 気づき 2: 判定の「赤」と、g2b.sh の断り（8）がパイプで消えていた
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
T="$1"; N="$2"; S=50   # 台本 74 の最後の行 = 起動から 61〜67 秒（f1j の 9 本）・手元の起動 ≈ 26 秒
SV="xgear.CCMatch 1, xgear.CCBots 1, xgear.CCBotPlayer 0, xgear.CCRuleTest 74, xgear.CCJoinNoFree 1"
CL="xgear.CCRiCliLog 1, xgear.CCSkillProbe 1, xgear.CCIdleFwd 0"
KA="3:w|8:b|9.5:|11:lmb|13:lmb+e|13.3:lmb|22:"; KB="3:w|8:b|9.5:|14:q|15.5:|28.5:q|30:"; KD="3:w|3.5:w+f|3.65:|6.5:w|8:"; KJ="3:w|s1.0:w+q|+0.15:w|+1.2:"
RI=7; F=""
case "$N" in
  74a)  R=0; K="$KA";; 74b) R=2; K="$KB";; 74dm) R=1; K="$KD"; F="--moving";; 74j) R=4; K="$KJ";;
  74p)  R=0; K="$KA"; SV="$SV, xgear.CCRi74Late 3.2"; F="--burst";;   # 敵のディフェンダーの F を 3.2 秒遅らせる = 人が床に乗った後に突き出す（150 + 毎秒 40）= 網の監査 段 2b 1 巡目 N-13。🔴 2 巡目 気づき 5: 2.7 は余白が 0.07 秒だった（人が円に入る Tr 5.56・突き出し Tr 5.63）→ 3.2 = 約 0.57 秒
  74f)  R=3; K="3:rmb|+0.15:|+0.6:w|+2.4:b|+1.8:|+0.2:rmb|+0.15:|+5:"; SV="$SV, xgear.CCRi74Late 5.0, xgear.CCSpdLog 6"; CL="$CL, xgear.CCSpdLog 6"; F="--air";;   # 🔴 監査 2 巡目 判断できない 2: 飛んでいる機体（役 3 の右クリック）を形 A で。場 = Tr 6.5・突き出し 7.9（人は宙）・終わり 14.5 → 右クリック Tr 約 9 → 約 1.2 秒で床。🔸 起動の直後は約 3 秒止まる = 早い時刻のキーは同じフレームにまとめて消えた → 3 秒から「+秒」で
  74n2) R=2; RI=0; K="3:w|7:b|8.5:|14:q|15.5:|28.5:q|30:"; F="--neg";;
  74dn) R=1; K="$KD"; SV="$SV, xgear.CCRiOwnExclOff 1"; F="--moving --negown";;
  74jn) R=4; K="$KJ"; SV="$SV, xgear.CCRiDecoyNoCopy 1"; F="--negcopy";;
  74sn) R=0; K="$KA"; CL="$CL, xgear.CCSnapAim 0"; F="--negsnap";;
  *) echo "名が違う: $N"; exit 9;; esac
bash tools/look/beta/ri1/scripts/g2b.sh "$T" netl "$N" "$S" "$SV, xgear.CCRi $RI, xgear.CCRole $R" "$CL, xgear.CCProtoKeysAt $K" || exit $?
py -3 -X utf8 tools/net/xgear_ri_net_check.py "C:/xgear_tools/ri1s2b/gates/net_${T}_${N}" --role $R $F 2>&1 | tee "C:/xgear_tools/ri1s2b/gates/net_${T}_${N}/ri74.txt" | cut -c1-300
