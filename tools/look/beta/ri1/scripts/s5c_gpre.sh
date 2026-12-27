#!/bin/bash
# 控え（走る元 = D:/xgear_tools/ri1s5c/dev/gpre.sh・中で呼ぶ台本も元の置き場の物）。次の段は、置き場と札の頭を替えて使う
# RI1 段 5c A の確かめ（DESIGN_ri1.md §16.21 G の 3〜9）を 1 本（1 ジョブ・前景で待つ）+ 読み取り役。使い方: gpre.sh <札の頭> <名>
#   1 台   = r0 r1 r2 r3 r4（既定・役ごと・画つき）/ hold（実キー）/ holdoff（買う方の手元の門だけ外す）/ open・openoff（R の画面を開いたまま出撃と陰性対照）/ off（配らない陰性対照）/ z0 z1 z2（口 0・z0 は右クリックつき）/ sc・scoff（スコープと陰性対照）/ back0・back15（秒読みの途中で口を替える）
#   形 A   = cross（手元の門を外して出撃をまたぐ長押し）/ crossbug（陽性対照）/ join（秒読みの間に入る）/ late（始まってから入る）/ rere（秒読みの間にロールを選び直す）
#   画素   = pc・pr（秒読みの間のストアの 7 枚・閉じた形 / R の画面）→ py -3 -X utf8 tools/ui/xgear_ui_bleed_store.py <dir pc> <dir pr>
#   出力 = D:/xgear_tools/ri1s5c/shot_<札>_<名>/ か gates/net_<札>_<名>/
cd "C:/Users/佐藤　陸/prismfall/prismfall" || exit 9
T=$1; K=$2; N=${T}_$K; R="py -3 -X utf8 tools/net/xgear_rdm_pre_check.py"; DV=D:/xgear_tools/ri1s5c/dev; L=D:/xgear_tools/ri1s5c/shot_$N/ue.log; G=D:/xgear_tools/ri1s5c/gates/net_$N
SS="xgear.ShotSec 1;2;3;4;5;6;7;8;9;10;11;12;13"; P8="xgear.CCPreSec 8, xgear.CCMoveKind 1"
one() { bash $DV/sh.sh "$N" "$1" "$2" 0 | tail -3 | cut -c1-120; }
SA="xgear.CCMatch 1, xgear.CCBots 1, xgear.CCMoveKind 1, xgear.CCJoinNoFree 1"
HK="xgear.CCRdmStart 12000, xgear.CCStoreRigKeys -6.0:1:1.2/-4.0:r:0.1/-3.0:m1:0/-2.5:l:1.0/-0.9:r:0.1/-0.3:1:2.0/3.0:1:1.0, xgear.ShotSec 2;3;4;5;6;7;8;9;10;11;12;13;14;15;16"
bl() { X="$P8, xgear.CCRole 2, xgear.CCShotJitter 1, xgear.CCShotJitterDF 0, xgear.CCShotStartSec -3, xgear.CCShotPair 17, xgear.CCShotList st_on/st_off@xgear.CCHudPartHide=$1/st_off2@xgear.CCHudPartHide=$1/st_on2/st_on3/st_off3@xgear.CCHudPartHide=$1/st_n@xgear.CCHudAuditBad=128$2"
       XGEAR_LOOKDEV_RES=${3:-1920x1080} bash $DV/sh.sh "$N" 26 "$X" 7 | tail -3 | cut -c1-120; ls /d/xgear_tools/ri1s5c/shot_$N/*.png 2>/dev/null | wc -l; }
case "$K" in
  r[0-4]) V=${K#r}; one 24 "$P8, xgear.CCRole $V, $SS"; $R $L --role $V --selftest;;
  z0)     one 22 "$P8, xgear.CCRole 0, xgear.CCRi 0, xgear.CCStoreRigKeys -4.0:a:7.0, $SS"; $R $L --role 0 --want none --scope gate;;
  z[12])  V=${K#z}; one 18 "$P8, xgear.CCRole $V, xgear.CCRi 0, $SS"; $R $L --role $V --want none;;
  off)    one 18 "$P8, xgear.CCRole 2, xgear.CCPreDeal 0, $SS"; $R $L --role 2 --want off;;
  hold)   one 24 "$P8, xgear.CCRole 0, $HK"; $R $L --role 0 --rig hold --first 3.7 --selftest;;
  holdoff) one 24 "$P8, xgear.CCRole 0, xgear.CCPreGate 6, $HK"; $R $L --role 0 --rig holdoff --first 3.7;;
  open)   one 36 "$P8, xgear.CCRole 0, xgear.CCStoreRigKeys -4.0:r:0.1/11.0:r:0.1, $SS;14;15;16;17"; $R $L --role 0 --rig open --selftest;;
  openoff) one 24 "$P8, xgear.CCRole 0, xgear.CCPreGate 3, xgear.CCStoreRigKeys -4.0:r:0.1, $SS;14;15;16;17"; $R $L --role 0 --rig openoff;;
  sc)     one 22 "$P8, xgear.CCRole 0, xgear.CCStoreRigKeys -4.0:a:7.0, $SS"; $R $L --role 0 --scope gate --selftest;;
  scoff)  one 22 "$P8, xgear.CCRole 0, xgear.CCPreGate 5, xgear.CCStoreRigKeys -4.0:a:7.0, $SS"; $R $L --role 0 --scope off;;
  back0|back15) V=${K#back}; echo "-3.0 xgear.CCRi $V" > $DV/back$V.txt
          one 20 "$P8, xgear.CCRole ${3:-0}, xgear.CCRoleScriptFile $DV/back$V.txt, $SS"; $R $L --role "${3:-0}" --back $V --selftest;;
  cross|crossbug) X=""; Q="--selftest"; [ "$K" = crossbug ] && { X=", xgear.CCRdmBug 22"; Q=""; }
          NETX="--until CC-RDM-IN" bash $DV/netA.sh "$N" 130 "$SA, xgear.CCRole 0, xgear.CCPreSec 40, xgear.CCRdmStart 10000$X" "xgear.CCRdmRigHold -1.0:2.5:1, xgear.CCPreGate 6" | cut -c1-200
          $R $G/client.log --role 0 --server $G/server.log --rig $K $Q;;
  join)   bash $DV/netA.sh "$N" 34 "$SA, xgear.CCRole ${3:-0}, xgear.CCPreSec 40" "" | cut -c1-200; $R $G/client.log --role "${3:-0}" --server $G/server.log --selftest;;
  late)   bash $DV/netA.sh "$N" 26 "$SA, xgear.CCRole ${3:-0}" "" | cut -c1-200; $R $G/client.log --role "${3:-0}" --server $G/server.log --want late --selftest;;
  rere)   bash $DV/netA.sh "$N" 34 "$SA, xgear.CCRole 0, xgear.CCPreSec 40" "xgear.CCRoleReq 2, xgear.CCRoleReqAt 6" | cut -c1-200; $R $G/client.log --role 2 --rere 0 --server $G/server.log --selftest;;
  pc)     bl 8192 "" "$3"; exit 0;;
  pr)     bl 16384 ", xgear.CCStoreOpen 1" "$3"; exit 0;;
  *) echo "名が違う: $K"; exit 9;;
esac
echo "読み取り役の rc = $?"
