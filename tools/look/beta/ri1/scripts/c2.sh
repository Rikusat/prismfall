#!/bin/bash
# 段 5b C: ストアのはみ出しの枚を 1 本撮る（撮る口 17・時間を止めた同じ瞬間に 7 枚）。使い方: c2.sh <札> <r|rd|f> <1920x1080|1600x900>
#   r = R の画面（生きている・ポーチに品 2 つ + 砂時計）/ rd = R の画面（倒れている = 枠 2 が砂時計）/ f = 閉じた形で、買った品がポーチへ飛ぶ途中（飛ぶ動きを 40 倍 遅く）
H=16384; [ "$2" = f ] && H=8192
L="xgear.CCShotJitter 1, xgear.CCShotJitterDF 0, xgear.CCShotPair 17, xgear.CCShotList st_on/st_off@xgear.CCHudPartHide=$H/st_off2@xgear.CCHudPartHide=$H/st_on2/st_on3/st_off3@xgear.CCHudPartHide=$H/st_n@xgear.CCHudAuditBad=128"
case $2 in
  r)  X="xgear.CCRi 63, xgear.CCRole 2, xgear.CCRdmStart 60000, xgear.CCStoreOpen 1, xgear.CCShotStartSec 6, xgear.CCVfxDo after:3.8:rdm:me:give:pan, xgear.CCVfxDo after:3.9:rdm:me:give:pan, xgear.CCVfxDo after:4.0:rdm:me:give:hglass, $L"; SEC=34;;
  rd) X="xgear.CCRi 63, xgear.CCRole 2, xgear.CCRdmStart 60000, xgear.CCStoreOpen 1, xgear.CCRigKillHumanOnce 5, xgear.CCShotStartSec 8, $L"; SEC=36;;
  f)  X="xgear.CCRi 63, xgear.CCRole 2, xgear.CCRdmStart 60000, xgear.CCStoreFlySlow 200, xgear.CCRdmRigHold 6:1.2:6, xgear.CCShotStartSec 77, $L"; SEC=112; EV=95;;   # 飛ぶ動き = 浮く 30 秒 + 弧 80 秒 = 77 秒目は弧の真ん中（7 枚を撮る間の実時間の動きを小さく）
  *) echo "形が違う"; exit 9;;
esac
XGEAR_LOOKDEV_RES=$3 bash D:/xgear_tools/ri1s5b/dev/sh.sh $1 $SEC "$X" ${EV:-7} 2>&1 | tail -3 | cut -c1-200
G=/d/xgear_tools/ri1s5b/shot_$1
F='s/^\[[^]]*\]\[[ 0-9]*\]LogTemp: \(Warning\|Error\): //'
ls $G/*.png 2>/dev/null | wc -l
grep -a 'CC-HUD-RECT\].*st_on .*kind=store\|CC-HUD-RECT\] st_on .*kind=store' $G/ue.log | sed "$F" | cut -c1-170 | head -8
grep -a 'CC-RDM\] t=.*\(買えた\|倒れ\)\|CC-KILL\|撃破' $G/ue.log | sed "$F" | cut -c1-150 | head -3
