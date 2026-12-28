#!/bin/bash
# 追記（Rb 2026-12-28 23:27）= 形 A・往復 100 ms で、敵の加速パネルを踏む 3 通り（走り・ブースト中・牛歩）+ 走っている足元に今 置かれる。1 本 = 1 ジョブ・前景
#   使い方: net_pan.sh <札> <run|slow> [サーバーに足す命令]     出力 = D:/xgear_tools/vfx_r1/gates/net_<札>/・手元の台本 = dev/nc/pan_<札>.txt
cd "C:/Users/佐藤　陸/prismfall/prismfall" || exit 9
T=$1; K=$2; X="$3"; C=D:/xgear_tools/vfx_r1/dev/nc/pan_$T.txt; mkdir -p D:/xgear_tools/vfx_r1/dev/nc; : > "$C"
SB="xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCBots 0, xgear.CCMatchSec 400, xgear.CCJoinNoFree 1, xgear.CCRole 0"; A=""
v() { A="$A, xgear.CCVfxDo after:$1"; }
key() { echo "$(py -3 -c "print(round($1-3.0,3))") xgear.CCProtoKeys $2" >> "$C"; }   # 🔴 サーバーの after: は秒読み（CCPreSec 3）から・手元の台本は出撃から = 3 秒ずれる（1 本目 pr1 と pr3 は、ずれたまま = 前から在るパネルを踏む場面だけになった）
if [ "$K" = run ] || [ "$K" = run1 ]; then
  if [ "$K" = run ]; then SB="$SB, xgear.CCIdleFwd 0, xgear.CCMoveKind 0"; CB="xgear.CCIdleFwd 0, xgear.CCMoveKind 0"; else SB="$SB, xgear.CCMoveKind 1"; CB="xgear.CCMoveKind 1"; fi   # run1 = 製品の走りの型
  v 26:rdm:foe:role:2
  # N = 走り出してから、進む先（自機がもう中に入る所）に敵が置く ×2（y = −112・−104）
  t=28; for y in -112 -104; do
    v $t:me:-12:$y:0; v $(py -3 -c "print($t+0.05)"):foe:9:0; v $(py -3 -c "print($t+0.3)"):rdm:foe:give:pan; v $(py -3 -c "print($t+1.5)"):rdm:foe:use:0; v $(py -3 -c "print($t+1.55)"):foe:-30:20
    key $(py -3 -c "print($t+1.0)") w; key $(py -3 -c "print($t+4.0)") ""; t=$((t+7)); done
  # R = 前から在る敵のパネルを走って踏む ×2
  for y in -112 -104; do v $t:me:-12:$y:0; key $(py -3 -c "print($t+1.0)") w; key $(py -3 -c "print($t+4.0)") ""; t=$((t+7)); done
  # B = ブースト中に踏む ×2
  for y in -112 -104; do v $t:me:-12:$y:0; key $(py -3 -c "print($t+1.0)") "w space"; key $(py -3 -c "print($t+3.2)") ""; t=$((t+7)); done
  # D = 斜め（30°）に踏む・A = 味方のパネル（対照）
  v $t:me:-10:-106:-30; key $(py -3 -c "print($t+1.0)") w; key $(py -3 -c "print($t+3.5)") ""; t=$((t+7))
  S=$((t+4))
elif [ "$K" = boost1 ]; then
  # 製品の走りの型で、16 m の助走から = 走り ×2・ブースト ×3（敵のパネルは x = +4）
  SB="$SB, xgear.CCMoveKind 1"; CB="xgear.CCMoveKind 1"; v 26:rdm:foe:role:2; t=28; i=0
  for y in -112 -104 -112 -104 -112; do i=$((i+1))
    v $t:me:-12:$y:0
    [ $i -le 2 ] && { v $(py -3 -c "print($t+0.05)"):foe:16:0; v $(py -3 -c "print($t+0.2)"):rdm:foe:give:pan; v $(py -3 -c "print($t+0.35)"):rdm:foe:use:0; v $(py -3 -c "print($t+0.4)"):foe:-30:20; }
    if [ $i = 1 ] || [ $i = 4 ]; then key $(py -3 -c "print($t+0.8)") w; else key $(py -3 -c "print($t+0.8)") "w space"; fi
    key $(py -3 -c "print($t+4.2)") ""; t=$((t+7)); done
  S=$((t+4))
elif [ "$K" = cap4 ] || [ "$K" = cap41 ]; then
  # 監査 net_audit_vfxr1_panel.md §2 ①: 敵が 4 枚目を置いて、いちばん古い 1 枚（= 自機がこれから踏む板）が消える瞬間に踏む。4 枚目の時刻を 0.05 秒ずつずらして 7 回（cap41 = 製品の走りの型 1）
  if [ "$K" = cap4 ]; then SB="$SB, xgear.CCIdleFwd 0, xgear.CCMoveKind 0"; CB="xgear.CCIdleFwd 0, xgear.CCMoveKind 0"; else SB="$SB, xgear.CCMoveKind 1"; CB="xgear.CCMoveKind 1"; fi
  p() { py -3 -c "print(round($1+$2,3))"; }
  v 26:rdm:foe:role:2; t=28
  for d in ${CAPD:-1.90 1.95 2.00 2.05 2.10 2.15 2.20}; do
    v $t:me:-12:-104:0; v $(p $t 0.05):rdm:me:clear:0
    v $(p $t 0.10):foe:9:0;  v $(p $t 0.15):rdm:foe:give:pan; v $(p $t 0.20):rdm:foe:use:0
    v $(p $t 0.30):foe:9:8;  v $(p $t 0.35):rdm:foe:give:pan; v $(p $t 0.40):rdm:foe:use:0
    v $(p $t 0.50):foe:16:8; v $(p $t 0.55):rdm:foe:give:pan; v $(p $t 0.60):rdm:foe:use:0
    v $(p $t 0.70):foe:22:8; v $(p $t 0.75):rdm:foe:give:pan; v $(p $t $d):rdm:foe:use:0
    key $(p $t 1.0) w; key $(p $t 3.2) ""; t=$(p $t 5); done
  S=$(py -3 -c "print(int($t+3))")
else
  SB="$SB, xgear.CCMoveKind 1"; CB="xgear.CCMoveKind 1"
  v 26:rdm:foe:role:2
  t=28; for y in -112 -104; do
    v $t:me:-7:$y:0; v $(py -3 -c "print($t+0.05)"):foe:7:0; v $(py -3 -c "print($t+0.3)"):rdm:foe:give:pan; v $(py -3 -c "print($t+0.6)"):rdm:foe:use:0; v $(py -3 -c "print($t+0.65)"):foe:-30:20; t=$((t+8)); done
  for y in -112 -104; do v $t:me:-7:$y:0; t=$((t+8)); done
  # 足元に今 置かれる（牛歩で寄っている所）。🔴 1 本目（ps1）は敵を 5 m 前に置いて機体どうしが触れた = 接触の戻しが混じった → 6.2 m
  v $t:me:-7:-96:0; v $(py -3 -c "print($t+0.05)"):foe:6.2:0; v $(py -3 -c "print($t+0.3)"):rdm:foe:give:pan; v $(py -3 -c "print($t+1.4)"):rdm:foe:use:0; v $(py -3 -c "print($t+1.45)"):foe:-30:20; t=$((t+8))
  S=$((t+4))
fi
LC_ALL=C sort -s -n -k1,1 -o "$C" "$C"
bash D:/xgear_tools/vfx_r1/dev/netA.sh "$T" $S "$SB${X:+, $X}$A" "$CB, xgear.CCRoleScriptFile $C"
