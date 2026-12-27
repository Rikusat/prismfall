#!/usr/bin/env bash
# VFX の外しの回 A（Rb 2026-12-28）: 既定（口 63）の同じ種の基準 z6 を作って登録する。1 回の呼び出しに 1 本（1 ジョブ・前景で待つ）。
#   run <g|j|l|m|n|o|p|q|k> <1|2>   既定のまま（口を渡さない）の同じ種 1 本。1 = z6r1_<字> / 2 = z6r2_<字>（1 回目と 1 字ずつ比べる）。k = 字 p の命令 + 走りの型 1
#   reg                              2 回が 1 字も違わない字だけを C:/xgear_tools/s5/batch/z6_det_<字> へ写して登録の札（REGISTERED.txt）を置く。1 つでも違えば何も登録しない（UE なし）
#   chk                              登録した物が、1 回目・2 回目・段 5c の空回し（r5cn_<字>）と同じかを読む（UE なし）
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
G=$1; K=$2; R=$3; D=D:/xgear_tools/vfx_off; J="py -3 -X utf8 tools/xgear_job.py"; B=/c/xgear_tools/s5/batch
export XGEAR_GATE_DIR=D:/xgear_tools/vfx_off/gates; GD=/d/xgear_tools/vfx_off/gates
ex() { case "$1" in
  g) SD=1; EX="xgear.CCTune 0";; j) SD=1; EX="xgear.CCTune 127";;
  l) SD=1; EX="xgear.CCTuneB 3, xgear.CC5tP PanelShape=0";; m) SD=2; EX="xgear.CCTuneB 3, xgear.CC5tP PanelShape=0";;
  n) SD=1; EX="xgear.CCTuneB 7, xgear.CC5tP PanelShape=0";; o) SD=2; EX="xgear.CCTuneB 7, xgear.CC5tP PanelShape=0";;
  p) SD=1; EX="";; q) SD=2; EX="";; k) SD=1; EX="xgear.CCMoveKind 1";; *) echo "字が違う: $1"; exit 9;; esac; }
lg() { echo "$B/$1/$(printf 's%03d_c0' "$SD")/server.log"; }
case "$G" in
  run) ex "$K"; case "$R" in 1) REF="";; 2) REF=z6r1_$K; [ -e "$(lg $REF)" ] || { echo "🔴 1 回目が無い"; exit 9; };; *) echo "回は 1 か 2"; exit 9;; esac
       N=detz6r${R}_$K; RN=z6r${R}_$K
       [ -e $D/gj_$N.txt ] && { echo "🔴 札 $N は在る"; exit 8; }
       $J start $N --dir $D -- bash tools/look/beta/tune2/det_seed.sh $RN "$SD" "$EX" "$REF" | tail -1 | cut -c1-60
       [ -e $D/gj_$N.txt ] || { echo "🔴 起きていない"; exit 5; }
       $J wait $N --dir $D 540 | tail -1 | cut -c1-50
       L=$(lg $RN)
       echo "$K 回 $R（種 $SD・${EX:-足す命令なし}）: $(cat $GD/det_$RN.done 2>/dev/null) ｜ 口の指定 = $(LC_ALL=C grep -a -m1 'Command Line' "$L" | grep -o 'xgear.CCRi [0-9]*' || echo なし)・ストアの行 $(LC_ALL=C grep -a -c 'CC-RDM' "$L") ｜ $(tail -1 $GD/det_$RN.txt 2>/dev/null | cut -c1-170)";;
  reg) BAD=0; for K in g j l m n o p q k; do ex $K; A=$(lg z6r1_$K); C=$(lg z6r2_$K)
         py -3 -X utf8 tools/net/xgear_bot_same.py "${A/#\/c/C:}" "${C/#\/c/C:}" --label "字 $K の 2 回" || BAD=$((BAD+1)); done
       [ $BAD = 0 ] || { echo "🔴 違う（か、無い）字が $BAD = 登録しない・止まって聞く"; exit 1; }
       for K in g j l m n o p q k; do [ -e $B/z6_det_$K ] && { echo "🔴 z6_det_$K は在る = 上書きしない"; exit 8; }; done
       DLL=$(ls -la --time-style=+%F_%H:%M:%S /c/UE/XGear5/Binaries/Win64/UnrealEditor-XGear5.dll | awk '{print $6}')
       for K in g j l m n o p q k; do ex $K; cp -r $B/z6r1_$K $B/z6_det_$K
         H=$(LC_ALL=C grep -a -o '\[CC-DIGEST\].*\|\[CC-MATCH\] 結果.*' "$(lg z6_det_$K)" | tr -d '\r' | md5sum | cut -c1-8)
         echo "z6_det_$K ｜ 登録 $(date '+%F %H:%M:%S') ｜ 種 $SD ｜ 足す命令 = ${EX:-なし} ｜ 既定のまま（xgear.CCRi 63）｜ ビルド ${VO_BUILD:-?}（DLL $DLL）｜ 行の md5 = $H" | tee $B/z6_det_$K/REGISTERED.txt; done;;
  chk) for K in g j l m n o p q k; do ex $K; A=$(lg z6_det_$K); for X in z6r2_$K r5cn_$K; do C=$(lg $X); [ -e "$C" ] || { echo "  — $X は無い"; continue; }
         py -3 -X utf8 tools/net/xgear_bot_same.py "${A/#\/c/C:}" "${C/#\/c/C:}" --label "z6_det_$K と $X" | head -1; done; done;;
  *) echo "種類が違う: $G"; exit 9;;
esac
