#!/bin/bash
# RI1 段 1d（段 1c の g1c.sh の写し・結果の置き場 = C:/xgear_tools/ri1s1d/gates）: ゲートの 1 段を、包み tools/xgear_job.py で 1 ジョブ起こして前景で待つ（1 回の呼び出しに 1 本）。
# 使い方: g1.sh <札> <種類> [引数…]
#   det <字 g|j|l|m|n|o|p|q>          同じ種 1 本（基準 z3_det_<字>・種と足す命令は字で決まる = DIST1 の 8 本と同じ）
#   deta <字> "<足す命令>"            同じ種 1 本に命令を足す（基準は同じ = 足した命令が試合に触らない証拠）
#   entry | flow | forma | teamkill | ship   gate_p3a.sh の 1 段
#   cck                                盤面 B（約 22 分 = 終わっていなければ同じ行をもう一度 = 待つだけ）
#   shot <day|night|resp> <秒> [足す命令]   HUD の画素の基準の 1 組
#   net <名> "<サーバーの命令>" "<クライアントの命令>"   サーバー + クライアント 70 秒（結果 = gates/net_<札>_<名>/）
# まだ終わっていなければ、同じ行をもう一度（待つだけ）。
cd "/c/Users/佐藤　陸/prismfall/prismfall"
T=$1; G=$2; D=C:/xgear_tools/ri1s1d; J="py -3 -X utf8 tools/xgear_job.py"
export XGEAR_GATE_DIR=C:/xgear_tools/ri1s1d/gates; GD=/c/xgear_tools/ri1s1d/gates   # 🔴 C:/xgear_tools/board は使わない（Ric 2026-12-20 23:26）
detex() { case "$1" in
  g) SD=1; EX="xgear.CCTune 0";; j) SD=1; EX="xgear.CCTune 127";;
  l) SD=1; EX="xgear.CCTuneB 3, xgear.CC5tP PanelShape=0";; m) SD=2; EX="xgear.CCTuneB 3, xgear.CC5tP PanelShape=0";;
  n) SD=1; EX="xgear.CCTuneB 7, xgear.CC5tP PanelShape=0";; o) SD=2; EX="xgear.CCTuneB 7, xgear.CC5tP PanelShape=0";;
  p) SD=1; EX="";; q) SD=2; EX="";; *) echo "字が違う"; exit 9;; esac; }
case "$G" in
  det)  K=$3; detex $K; N=det${T}_$K
        [ -e /c/xgear_tools/ri1s1d/gj_$N.txt ] || $J start $N --dir $D -- bash tools/look/beta/tune2/det_seed.sh ${T}_$K "$SD" "$EX" z3_det_$K | tail -1 | cut -c1-60
        $J wait $N --dir $D 540 | tail -1 | cut -c1-50
        echo "$K（種 $SD・$EX）: $(cat $GD/det_${T}_$K.done 2>/dev/null) ｜ $(tail -1 $GD/det_${T}_$K.txt 2>/dev/null | cut -c1-200)";;
  deta) K=$3; detex $K; [ -n "$EX" ] && EX="$EX, $4" || EX="$4"; N=det${T}_$K
        [ -e /c/xgear_tools/ri1s1d/gj_$N.txt ] || $J start $N --dir $D -- bash tools/look/beta/tune2/det_seed.sh ${T}_$K "$SD" "$EX" z3_det_$K | tail -1 | cut -c1-60
        $J wait $N --dir $D 540 | tail -1 | cut -c1-50
        echo "$K（種 $SD・$EX）: $(cat $GD/det_${T}_$K.done 2>/dev/null) ｜ $(tail -1 $GD/det_${T}_$K.txt 2>/dev/null | cut -c1-200)";;
  base) K=$3; detex $K; N=z4_det_$K   # 段 1d: 最終の規則の基準（z4_det_<字>・比べない = 基準を作る）
        [ -e /c/xgear_tools/ri1s1d/gj_$N.txt ] || $J start $N --dir $D -- bash tools/look/beta/tune2/det_seed.sh z4_det_$K "$SD" "$EX" "" | tail -1 | cut -c1-60
        $J wait $N --dir $D 540 | tail -1 | cut -c1-50
        echo "$K（基準・種 $SD・$EX）: $(cat $GD/det_z4_det_$K.done 2>/dev/null) ｜ $(grep -a '試合・' $GD/det_z4_det_$K.txt 2>/dev/null | tail -1 | cut -c1-120)";;
  det4) K=$3; detex $K; N=det${T}_$K   # 段 1d: 基準 z4_det_<字> と比べる
        [ -e /c/xgear_tools/ri1s1d/gj_$N.txt ] || $J start $N --dir $D -- bash tools/look/beta/tune2/det_seed.sh ${T}_$K "$SD" "$EX" z4_det_$K | tail -1 | cut -c1-60
        $J wait $N --dir $D 540 | tail -1 | cut -c1-50
        echo "$K（種 $SD・$EX・基準 z4）: $(cat $GD/det_${T}_$K.done 2>/dev/null) ｜ $(tail -1 $GD/det_${T}_$K.txt 2>/dev/null | cut -c1-200)";;
  entry|flow|forma|teamkill|ship) N=${G}_$T; W=${3:-560}
        [ -e /c/xgear_tools/ri1s1d/gj_$N.txt ] || $J start $N --dir $D -- bash tools/look/beta/board/gate_p3a.sh $G $T | tail -1 | cut -c1-60
        $J wait $N --dir $D $W | tail -1 | cut -c1-50
        tail -4 /c/xgear_tools/ri1s1d/gj_$N.txt | cut -c1-300;;
  cck)  N=cck_$T; W=${3:-560}
        [ -e /c/xgear_tools/ri1s1d/gj_$N.txt ] || $J start $N --dir $D -- bash /c/xgear_tools/gate_job.sh cck 1 ri1s1d/gates/cck_${T} | tail -1 | cut -c1-60
        $J wait $N --dir $D $W | tail -1 | cut -c1-50
        tail -2 $GD/cck_${T}.out 2>/dev/null | cut -c1-300;;
  shot) GP=$3; N=shot_${T}$GP
        EX=$(py -3 -X utf8 tools/xgear_cc_hudfreeze.py --exec $GP | tail -1); [ -n "$5" ] && EX="$EX, $5"
        [ -e /c/xgear_tools/ri1s1d/gj_$N.txt ] || XGEAR_LOOKDEV_RES=1920x1080 H4D=/c/xgear_tools/ri1s1d $J start $N --dir $D -- bash tools/look/beta/hud4/scripts/h4_shot.sh ${T}$GP $4 "$EX" 6 | tail -1 | cut -c1-60
        $J wait $N --dir $D 400 | tail -1 | cut -c1-50
        cat /c/xgear_tools/ri1s1d/shot_${T}$GP.done 2>/dev/null;;
  net)  NM=$3; N=net_${T}_$NM
        [ -e /c/xgear_tools/ri1s1d/gj_$N.txt ] || MSYS_NO_PATHCONV=1 $J start $N --dir $D -- py -3 -X utf8 tools/net/xgear_net_run.py --map /Game/XGear/Maps/XGear_CCK_HaloB --sec 70 --lag 100 --jitter 10 --res 1920x1080 --server-exec "$4" --client-exec "$5" --out C:/xgear_tools/ri1s1d/gates/$N | tail -1 | cut -c1-60
        $J wait $N --dir $D 400 | tail -1 | cut -c1-50
        cat /c/xgear_tools/ri1s1d/gj_$N.done 2>/dev/null;;
  netl) NM=$3; S=$4; N=net_${T}_$NM   # 秒を決めて回す: g1d.sh <札> netl <名> <秒> "<サーバー>" "<クライアント>"
        [ -e /c/xgear_tools/ri1s1d/gj_$N.txt ] || MSYS_NO_PATHCONV=1 $J start $N --dir $D -- py -3 -X utf8 tools/net/xgear_net_run.py --map /Game/XGear/Maps/XGear_CCK_HaloB --sec $S --lag 100 --jitter 10 --res 1280x720 --server-exec "$5" --client-exec "$6" --out C:/xgear_tools/ri1s1d/gates/$N | tail -1 | cut -c1-60
        $J wait $N --dir $D 540 | tail -1 | cut -c1-50
        cat /c/xgear_tools/ri1s1d/gj_$N.done 2>/dev/null;;
  *) echo "種類が違う: $G"; exit 9;;
esac
