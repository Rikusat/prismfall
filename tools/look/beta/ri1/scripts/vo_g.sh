#!/bin/bash
# VFX の外しの回（g5c.sh の写し・置き場 = D:/xgear_tools/vfx_off）。RI1 段 4（g3.sh の写し・結果の置き場 = D:/xgear_tools/vfx_off/gates = Rb 2026-12-25「D: を使ってよい」。同じ種の試合と bot の試合のログは今までどおり C:/xgear_tools/s5/batch = 基準と同じ所・小さい）: ゲートの 1 段を、包み tools/xgear_job.py で 1 ジョブ起こして前景で待つ（1 回の呼び出しに 1 本）。
# 使い方: g4.sh <札> <種類> [引数…]
#   base <字>                         新しい既定（壁の新しい形 = xgear.CC5t 175）の同じ種の基準 z5_det_<字> を作る（比べない）
#   det <字>                          同じ種 1 本（基準 z5_det_<字> と比べる・種と足す命令は字で決まる = DIST1 の 8 本と同じ）
#   det6 <字>                         既定のまま（口 63）の同じ種 1 本を、2026-12-28 に登録した基準 z6_det_<字> と比べる
#   deto <字> <基準 z4|z5> "<足す命令>"  同じ種 1 本に命令を足して、決めた基準と比べる（例: deto p z4 "xgear.CC5t 47" = 前の口で前の基準と同じ）
#   entry | flow | forma | teamkill | ship   gate_p3a.sh の 1 段
#   cck                                盤面 B（約 22 分 = 終わっていなければ同じ行をもう一度 = 待つだけ）
#   shot <day|night|resp> <秒> [足す命令]   HUD の画素の基準の 1 組
#   shotcmp                            撮った 3 組（day・night・resp）を、登録した HUD の画素の基準と比べる（比べるだけ = 登録しない・UE なし）
#   world                              世界の見え 24 枚を撮って、登録した基準と比べる（約 6 分半・比べるだけ = 登録しない）
#   net <名> "<サーバーの命令>" "<クライアントの命令>"   サーバー + クライアント 70 秒（結果 = gates/net_<札>_<名>/）
#   netl <名> <秒> "<サーバー>" "<クライアント>"           秒を決めて回す
#   bot <口> <種>                     段 2 §14.12: bot の試合 1 本（xgear.CCRi <口>・種・比べない）= 数は tools/net/xgear_ri_bot_stats.py で読む
#   botk1 <口> <種>                   bot と同じ + サーバーに xgear.CCMoveKind 1（走行の型 1 = Ric が遊ぶ型・道具のランの既定は 0）= server.log の [CC-MOVEKIND] で型 1 を確かめる
# まだ終わっていなければ、同じ行をもう一度（待つだけ）。
cd "/c/Users/佐藤　陸/prismfall/prismfall"
T=$1; G=$2; D=D:/xgear_tools/vfx_off; J="py -3 -X utf8 tools/xgear_job.py"
export XGEAR_GATE_DIR=D:/xgear_tools/vfx_off/gates; GD=/d/xgear_tools/vfx_off/gates   # 🔴 C:/xgear_tools/board は使わない（Ric 2026-12-20 23:26）
# 🔴 網の監査 段 2b 1 巡目 気づき 4: 同じ札の結果が在れば黙って使っていた = 建て直した後に、前のビルドの結果を読んだ。実行ファイル・VFX の資産・HUD の絵（2 巡目 気づき 2）より古い結果なら断る
old() { local R=/d/xgear_tools/vfx_off/gj_$1.txt U; [ -e "$R" ] || return 0
  for U in /c/UE/XGear5/Binaries/Win64/UnrealEditor-XGear5.dll "$(ls -t /c/UE/XGear5/Content/XGear/VFX/*.uasset 2>/dev/null | head -1)" "$(ls -t /c/UE/XGear5/Content/XGear/VFX2/*.uasset 2>/dev/null | head -1)" "$(ls -t /c/UE/XGear5/Content/XGear/UI/CC/*.uasset 2>/dev/null | head -1)"; do
    [ -n "$U" ] && [ "$R" -ot "$U" ] && { echo "🔴 結果 gj_$1.txt は $(basename "$U") より古い = 前のビルドの結果 = 使わない。別の札で回す"; exit 8; }; done; return 0; }
started() { [ -e /d/xgear_tools/vfx_off/gj_$N.txt ] || { echo "🔴 起きていない（包みが断った = 前の呼び出しの殻がまだ生きている / 門）= 待たずに終わる"; exit 5; }; }   # 🔴 断られたジョブを待った 2 度目（2026-12-23 09:17 = 6 分半）
detex() { case "$1" in
  g) SD=1; EX="xgear.CCTune 0";; j) SD=1; EX="xgear.CCTune 127";;
  l) SD=1; EX="xgear.CCTuneB 3, xgear.CC5tP PanelShape=0";; m) SD=2; EX="xgear.CCTuneB 3, xgear.CC5tP PanelShape=0";;
  n) SD=1; EX="xgear.CCTuneB 7, xgear.CC5tP PanelShape=0";; o) SD=2; EX="xgear.CCTuneB 7, xgear.CC5tP PanelShape=0";;
  p) SD=1; EX="";; q) SD=2; EX="";; k) SD=1; EX="xgear.CCMoveKind 1";; *) echo "字が違う"; exit 9;; esac; }
case "$G" in
  base) K=$3; detex $K; N=z5_det_$K   # 段 2: 新しい既定（壁の新しい形）の基準（z5_det_<字>・比べない = 基準を作る）
        old $N; [ -e /d/xgear_tools/vfx_off/gj_$N.txt ] || $J start $N --dir $D -- bash tools/look/beta/tune2/det_seed.sh z5_det_$K "$SD" "$EX" "" | tail -1 | cut -c1-60
        started; $J wait $N --dir $D 540 | tail -1 | cut -c1-50
        echo "$K（基準・種 $SD・$EX）: $(cat $GD/det_z5_det_$K.done 2>/dev/null) ｜ $(grep -a '試合・' $GD/det_z5_det_$K.txt 2>/dev/null | tail -1 | cut -c1-120)";;
  det)  K=$3; detex $K; N=det${T}_$K   # 段 2: 基準 z5_det_<字> と比べる
        old $N; [ -e /d/xgear_tools/vfx_off/gj_$N.txt ] || $J start $N --dir $D -- bash tools/look/beta/tune2/det_seed.sh ${T}_$K "$SD" "$EX" z5_det_$K | tail -1 | cut -c1-60
        started; $J wait $N --dir $D 540 | tail -1 | cut -c1-50
        echo "$K（種 $SD・$EX・基準 z5）: $(cat $GD/det_${T}_$K.done 2>/dev/null) ｜ $(tail -1 $GD/det_${T}_$K.txt 2>/dev/null | cut -c1-200)";;
  det6) K=$3; detex $K; N=det6${T}_$K; RN=${T}n6_$K   # VFX の外しの回: 既定のまま（口 63）の同じ種 1 本を、登録した基準 z6_det_<字> と比べる（k = 走りの型 1）
        old $N; [ -e /d/xgear_tools/vfx_off/gj_$N.txt ] || $J start $N --dir $D -- bash tools/look/beta/tune2/det_seed.sh $RN "$SD" "$EX" z6_det_$K | tail -1 | cut -c1-60
        started; $J wait $N --dir $D 540 | tail -1 | cut -c1-50
        echo "$K（種 $SD・$EX・基準 z6）: $(cat $GD/det_$RN.done 2>/dev/null) ｜ $(tail -1 $GD/det_$RN.txt 2>/dev/null | cut -c1-200)";;
  deto) K=$3; B=$4; detex $K; [ -n "$EX" ] && EX="$EX, $5" || EX="$5"; N=deto${T}${B}_$K; RN=${T}o${B}_$K   # 🔴 12-22: det と別の名前（前 = det と同じ dete1_<字> = 新しいジョブを起こさず det の結果を読む罠）
        case "$B" in z4|z5) ;; *) echo "基準が違う: $B"; exit 9;; esac   # 基準のラン = C:/xgear_tools/s5/batch/<基準>_det_<字>（det_seed.sh が server.log を比べる）
        old $N; [ -e /d/xgear_tools/vfx_off/gj_$N.txt ] || $J start $N --dir $D -- bash tools/look/beta/tune2/det_seed.sh $RN "$SD" "$EX" ${B}_det_$K | tail -1 | cut -c1-60
        started; $J wait $N --dir $D 540 | tail -1 | cut -c1-50
        echo "$K（種 $SD・$EX・基準 $B）: $(cat $GD/det_$RN.done 2>/dev/null) ｜ $(tail -1 $GD/det_$RN.txt 2>/dev/null | cut -c1-200)";;
  entry|flow|forma|teamkill|ship) N=${G}_$T; W=${3:-560}
        old $N; [ -e /d/xgear_tools/vfx_off/gj_$N.txt ] || $J start $N --dir $D -- bash tools/look/beta/board/gate_p3a.sh $G $T | tail -1 | cut -c1-60
        started; $J wait $N --dir $D $W | tail -1 | cut -c1-50
        tail -4 /d/xgear_tools/vfx_off/gj_$N.txt | cut -c1-300;;
  cck)  N=cck_$T; W=${3:-560}
        old $N; [ -e /d/xgear_tools/vfx_off/gj_$N.txt ] || $J start $N --dir $D -- bash /d/xgear_tools/vfx_off/dev/gate_job.sh cck 1 vfx_off/gates/cck_${T} | tail -1 | cut -c1-60
        started; $J wait $N --dir $D $W | tail -1 | cut -c1-50
        tail -2 $GD/cck_${T}.out 2>/dev/null | cut -c1-300;;
  shot|shotneg) GP=$3; N=shot_${T}$GP   # shotneg = 陰性対照（場面ごとに部品を 2 画素ずらす・--expect-bad で比べる）
        NG=""; [ "$G" = shotneg ] && NG="-neg"; EX=$(py -3 -X utf8 tools/xgear_cc_hudfreeze.py --exec$NG $GP | tail -1); [ -n "$5" ] && EX="$EX, $5"
        old $N; [ -e /d/xgear_tools/vfx_off/gj_$N.txt ] || XGEAR_LOOKDEV_RES=1920x1080 H4D=/d/xgear_tools/vfx_off $J start $N --dir $D -- bash tools/look/beta/hud4/scripts/h4_shot.sh ${T}$GP $4 "$EX" 6 | tail -1 | cut -c1-60
        started; $J wait $N --dir $D 400 | tail -1 | cut -c1-50
        cat /d/xgear_tools/vfx_off/shot_${T}$GP.done 2>/dev/null;;
  shotcmp) A=""; for g in day night resp; do [ -d /d/xgear_tools/vfx_off/shot_${T}$g ] && A="$A --$g D:/xgear_tools/vfx_off/shot_${T}$g"; done
        [ -n "$A" ] || { echo "🔴 撮った組が無い: shot_${T}day ほか"; exit 9; }
        py -3 -X utf8 tools/xgear_cc_hudfreeze.py --check $A 2>&1 | tail -40 | cut -c1-300;;
  world) N=world_$T; W=${3:-570}
        old $N; [ -e /d/xgear_tools/vfx_off/gj_$N.txt ] || $J start $N --dir $D -- bash -c "py -3 -X utf8 tools/xgear_cc_freeze.py --capture && py -3 -X utf8 tools/xgear_cc_freeze.py --check" | tail -1 | cut -c1-60
        started; $J wait $N --dir $D $W | tail -1 | cut -c1-60
        tail -34 /d/xgear_tools/vfx_off/gj_$N.txt | cut -c1-260;;
  net)  NM=$3; N=net_${T}_$NM
        old $N; [ -e /d/xgear_tools/vfx_off/gj_$N.txt ] || MSYS_NO_PATHCONV=1 $J start $N --dir $D -- py -3 -X utf8 tools/net/xgear_net_run.py --map /Game/XGear/Maps/XGear_CCK_HaloB --sec 70 --lag 100 --jitter 10 --res 1920x1080 --server-exec "$4" --client-exec "$5" --out D:/xgear_tools/vfx_off/gates/$N | tail -1 | cut -c1-60
        started; $J wait $N --dir $D 400 | tail -1 | cut -c1-50
        cat /d/xgear_tools/vfx_off/gj_$N.done 2>/dev/null;;
  netl) NM=$3; S=$4; N=net_${T}_$NM   # 秒を決めて回す: g3.sh <札> netl <名> <秒> "<サーバー>" "<クライアント>"（RI1 段 3: 環境変数 SARGS・CARGS = 起動の引数。例 SARGS="-XGearCCPlayerTeam=1"）
        old $N; [ -e /d/xgear_tools/vfx_off/gj_$N.txt ] || MSYS_NO_PATHCONV=1 $J start $N --dir $D -- py -3 -X utf8 tools/net/xgear_net_run.py --map /Game/XGear/Maps/XGear_CCK_HaloB --sec $S --lag 100 --jitter 10 --res 1280x720 --server-exec "$5" --client-exec "$6" ${SARGS:+--server-args="$SARGS"} ${CARGS:+--client-args="$CARGS"} --out D:/xgear_tools/vfx_off/gates/$N | tail -1 | cut -c1-60
        started; $J wait $N --dir $D 540 | tail -1 | cut -c1-50
        cat /d/xgear_tools/vfx_off/gj_$N.done 2>/dev/null;;
  bot)  R=$3; SD=$4; N=bot${T}_r${R}_s${SD}; RN=${T}_bot_r${R}_s${SD}   # 段 2 §14.12: bot の試合（口・種を決める・比べない = 基準でない）
        case "$R$SD" in *[!0-9]*|"") echo "口と種は数: $R $SD"; exit 9;; esac
        old $N; [ -e /d/xgear_tools/vfx_off/gj_$N.txt ] || $J start $N --dir $D -- bash tools/look/beta/tune2/det_seed.sh $RN "$SD" "xgear.CCRi $R" "" | tail -1 | cut -c1-60
        started; $J wait $N --dir $D 540 | tail -1 | cut -c1-50
        echo "口 $R・種 $SD: $(cat $GD/det_$RN.done 2>/dev/null) ｜ $(grep -a '試合・' $GD/det_$RN.txt 2>/dev/null | tail -1 | cut -c1-120)";;
  botk1) R=$3; SD=$4; N=botk1${T}_r${R}_s${SD}; RN=${T}_botk1_r${R}_s${SD}   # 段 2: bot の試合を走行の型 1 で（口・種を決める・比べない）
        case "$R$SD" in *[!0-9]*|"") echo "口と種は数: $R $SD"; exit 9;; esac
        old $N; [ -e /d/xgear_tools/vfx_off/gj_$N.txt ] || $J start $N --dir $D -- bash tools/look/beta/tune2/det_seed.sh $RN "$SD" "xgear.CCRi $R, xgear.CCMoveKind 1" "" | tail -1 | cut -c1-60
        started; $J wait $N --dir $D 540 | tail -1 | cut -c1-50
        echo "口 $R・種 $SD・型 1: $(cat $GD/det_$RN.done 2>/dev/null) ｜ $(grep -a '試合・' $GD/det_$RN.txt 2>/dev/null | tail -1 | cut -c1-120) ｜ $(LC_ALL=C grep -a -m1 'CC-MOVEKIND' /c/xgear_tools/s5/batch/$RN/$(printf 's%03d_c0' $SD)/server.log 2>/dev/null | cut -c1-140)";;
  *) echo "種類が違う: $G"; exit 9;;
esac
