#!/usr/bin/env bash
# C-4H 段 8: 新しい 3 体（DEFENDER・SUPPORT・JAMMER）を乗っているカメラの同じ框で測る（1 本 = 1 ジョブ・同じランの中）= 段 5 の run_ride_size.sh の作法
#   状態 = WARM:x（A = OPERATOR を出す）,OP:v,OP:h,DF100:v,DF100:h,DFk:v,DFk:h,SP100:v,SP100:h,SPk:v,SPk:h,JM100:v,JM100:h,JMk:v,JMk:h（A2 = OP:v の取り直し）
#   v = 胴体を真っ黒の光らない材で描く（xgear.CCShipHide 3）/ h = 胴体を隠す（1）= 差 = 胴体の画素。倍率 = xgear.CCRoleHullK（A:D:S:O:J）
#   引数: 出力 dir・mode（sweep = 倍率 1 と見込みの倍率 / table = 表の値だけ = 決めた後の確かめ）・（sweep の時）DFk SPk JMk
#   読む = py -3 -X utf8 tools/look/c4h/c5/ride_size.py … ではなく tools/look/c4h/c4h5/ride_size.py <dir> ra,rb,rc --states "<下の STATES>"
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
out="$1"; mode="${2:-sweep}"; KD="${3:-0.98}"; KS="${4:-0.885}"; KJ="${5:-1.054}"
FR="ra/chase/-57.36/-81.92/0.07/55/-8/88~rb/chase/-215/0/0.07/90/-8/88~rc/chase/-15.5/-165.3/0.05/113.8/-8/88"
FX="ShowFlag.Bloom 0|ShowFlag.EyeAdaptation 0"
V="xgear.CCShipHide 3"; H="xgear.CCShipHide 1"
K() { echo "xgear.CCRoleHullK $1"; }
# 🔴 框のリグは B のどの状態でも先に A の命令（xgear.CCRole 3）を掛け直してから B を重ねる = B の状態ごとにロールと倍率を全部書く
#    （1 回目 = 倍率だけの状態がオペレーターへ戻り・隠す枚もオペレーターのカメラで撮られた = 出来すぎの 0% と画面全体の差）
R() { echo "xgear.CCRole $1|xgear.CCRoleHullK $2"; }
A="$FX|$V|xgear.CCRole 3|$(K -1:-1:-1:-1:-1)"
if [ "$mode" = "table" ]; then
  # 決めた後（表の値 = xgear.CCRoleHullK は全部 −1）: 状態 = WARM,OP:v,OP:h,DF:v,DF:h,SP:v,SP:h,JM:v,JM:h
  B="$(R 3 -1:-1:-1:-1:-1)|$V||$(R 3 -1:-1:-1:-1:-1)|$H||$(R 1 -1:-1:-1:-1:-1)|$V||$(R 1 -1:-1:-1:-1:-1)|$H||$(R 2 -1:-1:-1:-1:-1)|$V||$(R 2 -1:-1:-1:-1:-1)|$H||$(R 4 -1:-1:-1:-1:-1)|$V||$(R 4 -1:-1:-1:-1:-1)|$H"
  STATES="WARM:x,OP:v,OP:h,DF:v,DF:h,SP:v,SP:h,JM:v,JM:h"
else
  B="$(R 3 -1:-1:-1:-1:-1)|$V||$(R 3 -1:-1:-1:-1:-1)|$H"
  B="$B||$(R 1 -1:1:-1:-1:-1)|$V||$(R 1 -1:1:-1:-1:-1)|$H||$(R 1 -1:$KD:-1:-1:-1)|$V||$(R 1 -1:$KD:-1:-1:-1)|$H"
  B="$B||$(R 2 -1:-1:1:-1:-1)|$V||$(R 2 -1:-1:1:-1:-1)|$H||$(R 2 -1:-1:$KS:-1:-1)|$V||$(R 2 -1:-1:$KS:-1:-1)|$H"
  B="$B||$(R 4 -1:-1:-1:-1:1)|$V||$(R 4 -1:-1:-1:-1:1)|$H||$(R 4 -1:-1:-1:-1:$KJ)|$V||$(R 4 -1:-1:-1:-1:$KJ)|$H"
  STATES="WARM:x,OP:v,OP:h,DF100:v,DF100:h,DFk:v,DFk:h,SP100:v,SP100:h,SPk:v,SPk:h,JM100:v,JM100:h,JMk:v,JMk:h"
fi
mkdir -p "$out"
echo "$STATES" > "$out/states.txt"
echo "KD=$KD KS=$KS KJ=$KJ mode=$mode" > "$out/k.txt"
rm -f /c/UE/XGear5/Saved/Screenshots/XGearAuto/frame_*.png
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --lookdev --kill --skip-pull \
  --lookdev-sec 360 --shots 1 --force-attack 0 \
  --exec-extra "xgear.CCHud 0, xgear.CCFrameABSettle 3, xgear.CCFrameExtra $FR, xgear.CCFrameOnly ra:rb:rc, xgear.CCFrameABCmdA $A, xgear.CCFrameABCmdB $B, xgear.CCRig 8" > /dev/null 2>&1
rc=$?
cp /c/UE/XGear5/Saved/Screenshots/XGearAuto/frame_*.png "$out"/ 2>/dev/null
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$out"/XGear5.log
echo "rc=$rc 枚 $(ls "$out"/frame_*.png 2>/dev/null | wc -l) → $out $(date +%H:%M)"
