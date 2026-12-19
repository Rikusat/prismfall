#!/bin/bash
# DIST1（HUD4l の写し・控えの置き場だけ dist1）（HUD4k の台本の写し）: 同じ種 1 本（1 本 = 1 ジョブ・前景で待つ）。使い方: gdet.sh <札> <字 g|j|l|m|n|o|p|q>（種と足す命令は字で決まる = LOAD1 の 8 本と同じ・基準 z3_det_<字>）
cd "/c/Users/佐藤　陸/prismfall/prismfall"
T=$1; K=$2
case "$K" in
  g) SD=1; EX="xgear.CCTune 0";; j) SD=1; EX="xgear.CCTune 127";;
  l) SD=1; EX="xgear.CCTuneB 3, xgear.CC5tP PanelShape=0";; m) SD=2; EX="xgear.CCTuneB 3, xgear.CC5tP PanelShape=0";;
  n) SD=1; EX="xgear.CCTuneB 7, xgear.CC5tP PanelShape=0";; o) SD=2; EX="xgear.CCTuneB 7, xgear.CC5tP PanelShape=0";;
  p) SD=1; EX="";; q) SD=2; EX="";; *) echo "字が違う"; exit 9;;
esac
(H4D=/c/xgear_tools/dist1 bash tools/look/beta/hud4/scripts/h4_gj.sh det${T}_$K bash tools/look/beta/tune2/det_seed.sh ${T}_$K "$SD" "$EX" z3_det_$K > /dev/null 2>&1 &)
sleep 2
py -3 -X utf8 tools/look/beta/wait_job.py C:/xgear_tools/dist1/gj_det${T}_$K.done C:/xgear_tools/dist1/gj_det${T}_$K.txt 540 | cut -c1-50
echo "$K（種 $SD・$EX）: $(cat /c/xgear_tools/board/det_${T}_$K.done) ｜ $(tail -1 /c/xgear_tools/board/det_${T}_$K.txt | cut -c1-200)"
