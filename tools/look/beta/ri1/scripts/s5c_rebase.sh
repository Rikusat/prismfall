#!/usr/bin/env bash
# RI1 段 5c C（Rb 2026-12-27）: 既定 63 に合わせた「基準の取り直し」の**空回し**。1 回の呼び出しに 1 本（1 ジョブ・前景で待つ）。
#   🔴 登録の口は持たない（登録 = Rb が確認部屋で合格を出した後の、次の短い依頼）。出力は C:/xgear_tools/s5/batch/<札>n_<字>（同じ種）・D:/xgear_tools/ri1s5c/（ほか）。
# 使い方: s5c_rebase.sh <札> <種類> [引数]
#   det <g|j|l|m|n|o|p|q|k>   既定 63（口の指定なし）の同じ種 1 本 → 今の基準 z5_det_<字>（口 0）と並べる。k = 字 p の命令 + 走りの型 1（製品の既定・基準 zk2_det_p と並べる）
#   hud <day|night|resp>       HUD の画素の基準の 1 組を今の既定で撮る → 登録済みの基準と比べる（--check だけ）
#   hudsum                     撮った 3 組をまとめて比べ、変わった場面と所（どの部品か）を出す（UE なし）
#   world                      世界の見えの基準の撮り（約 6 分半）→ --check
#   sum                        同じ種の 9 本の違いを 1 つの表にする（UE なし）
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
T=$1; G=$2; K=$3; D=D:/xgear_tools/ri1s5c; J="py -3 -X utf8 tools/xgear_job.py"
export XGEAR_GATE_DIR=D:/xgear_tools/ri1s5c/gates; GD=/d/xgear_tools/ri1s5c/gates
case "$G" in
  det) REF=z5_det_$K
       case "$K" in
         g) SD=1; EX="xgear.CCTune 0";; j) SD=1; EX="xgear.CCTune 127";;
         l) SD=1; EX="xgear.CCTuneB 3, xgear.CC5tP PanelShape=0";; m) SD=2; EX="xgear.CCTuneB 3, xgear.CC5tP PanelShape=0";;
         n) SD=1; EX="xgear.CCTuneB 7, xgear.CC5tP PanelShape=0";; o) SD=2; EX="xgear.CCTuneB 7, xgear.CC5tP PanelShape=0";;
         p) SD=1; EX="";; q) SD=2; EX="";; k) SD=1; EX="xgear.CCMoveKind 1"; REF=zk2_det_p;;
         *) echo "字が違う: $K"; exit 9;; esac
       N=reb_${T}_$K; RN=${T}n_$K
       [ -e /d/xgear_tools/ri1s5c/gj_$N.txt ] && { echo "🔴 札 $N は在る"; exit 8; }
       $J start $N --dir $D -- bash tools/look/beta/tune2/det_seed.sh $RN "$SD" "$EX" "" | tail -1 | cut -c1-60
       [ -e /d/xgear_tools/ri1s5c/gj_$N.txt ] || { echo "🔴 起きていない"; exit 5; }
       $J wait $N --dir $D 540 | tail -1 | cut -c1-50
       py -3 -X utf8 tools/look/beta/ri1/scripts/s5c_rebase_read.py det "$T" "$K" "$REF";;
  hud) bash tools/look/beta/ri1/scripts/g5c.sh $T shot $K $( [ "$K" = day ] && echo 46 || echo 40 );;
  hudsum) py -3 -X utf8 tools/look/beta/ri1/scripts/s5c_rebase_read.py hud "$T";;
  world) N=reb_${T}_world
       [ -e /d/xgear_tools/ri1s5c/gj_$N.txt ] && { echo "🔴 札 $N は在る"; exit 8; }
       $J start $N --dir $D -- bash -c "py -3 -X utf8 tools/xgear_cc_freeze.py --capture && py -3 -X utf8 tools/xgear_cc_freeze.py --check" | tail -1 | cut -c1-60
       [ -e /d/xgear_tools/ri1s5c/gj_$N.txt ] || { echo "🔴 起きていない"; exit 5; }
       $J wait $N --dir $D 570 | tail -1 | cut -c1-60; tail -30 /d/xgear_tools/ri1s5c/gj_$N.txt | cut -c1-260;;
  sum) py -3 -X utf8 tools/look/beta/ri1/scripts/s5c_rebase_read.py sum "$T";;
  *) echo "種類が違う: $G"; exit 9;;
esac
