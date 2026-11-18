#!/usr/bin/env bash
# C-4H 段 5: 乗っているカメラの同じ框で ASSAULT（倍率の掃引）と OPERATOR を撮る（1 本 = 1 ジョブ・框のリグ chase = 製品のカメラ・HUD なし）
#   引数: 出力 dir・掃引の組（sweep = 縮める前に K を探す / final = 既定の K と前と OPERATOR）
#   読む = py -3 -X utf8 tools/look/c4h/c4h5/ride_size.py <出力 dir> ra,rb,rc --states "<下の STATES>"
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
out="$1"; mode="$2"
FR="ra/chase/-57.36/-81.92/0.07/55/-8/88~rb/chase/-215/0/0.07/90/-8/88~rc/chase/-15.5/-165.3/0.05/113.8/-8/88"
# 🔴 ブルームと目の順応を切る（発光のにじみ・露出の揺れを形に入れない）。1 枚目（A）は置いた直後 = WARM（数えない）
# 🔴 出す = xgear.CCShipHide 3（胴体を真っ黒の光らない材で描く = 明るい盤面との差が大きい・sweep_b41 で背景と色の近い部分が差に入らなかった）
FX="ShowFlag.Bloom 0|ShowFlag.EyeAdaptation 0"
A="$FX|xgear.CCShipHide 3|xgear.CCRole 0|xgear.CCAssaultHullK 1"
H="xgear.CCShipHide 1"
if [ "$mode" = "sweep" ]; then
  # 状態 = WARM:x（A）,AS100:v,AS100:h,AS085:v,AS085:h,AS080:v,AS080:h,AS075:v,AS075:h,AS070:v,AS070:h,OP:v,OP:h（A2 = AS100:v の取り直し）
  B="xgear.CCShipHide 3||$H||xgear.CCAssaultHullK 0.85||xgear.CCAssaultHullK 0.85|$H||xgear.CCAssaultHullK 0.80||xgear.CCAssaultHullK 0.80|$H||xgear.CCAssaultHullK 0.75||xgear.CCAssaultHullK 0.75|$H||xgear.CCAssaultHullK 0.70||xgear.CCAssaultHullK 0.70|$H||xgear.CCRole 3||xgear.CCRole 3|$H"
elif [ "$mode" = "sweep2" ]; then
  # 状態 = WARM:x（A）,AS100:v,AS100:h,AS070:v,AS070:h,AS067:v,AS067:h,AS064:v,AS064:h,AS061:v,AS061:h,OP:v,OP:h（A2 = AS100:v の取り直し）
  B="xgear.CCShipHide 3||$H||xgear.CCAssaultHullK 0.70||xgear.CCAssaultHullK 0.70|$H||xgear.CCAssaultHullK 0.67||xgear.CCAssaultHullK 0.67|$H||xgear.CCAssaultHullK 0.64||xgear.CCAssaultHullK 0.64|$H||xgear.CCAssaultHullK 0.61||xgear.CCAssaultHullK 0.61|$H||xgear.CCRole 3||xgear.CCRole 3|$H"
elif [ "$mode" = "look" ]; then
  # 見せる枚（普通の見え = ブルーム・目の順応は既定）: 状態 = WARM（A）,DEF（既定の倍率）,AS100（縮める前）,OP（A2 = DEF の取り直し）
  A="ShowFlag.Bloom 2|ShowFlag.EyeAdaptation 2|xgear.CCShipHide 0|xgear.CCRole 0|xgear.CCAssaultHullK -1"
  B="xgear.CCShipHide 0||xgear.CCAssaultHullK 1||xgear.CCRole 3"
elif [ "$mode" = "look6" ]; then
  # 🔴 C-4H 段 6: 見せる枚（普通の見え）: 状態 = WARM（A = 既定 0.84）,DEF（0.84）,AS068,AS100,OP（A2 = DEF の取り直し）
  A="ShowFlag.Bloom 2|ShowFlag.EyeAdaptation 2|xgear.CCShipHide 0|xgear.CCRole 0|xgear.CCAssaultHullK -1"
  B="xgear.CCShipHide 0||xgear.CCAssaultHullK 0.68||xgear.CCAssaultHullK 1||xgear.CCRole 3"
elif [ "$mode" = "final6" ]; then
  # 🔴 C-4H 段 6（Ric 2026-11-18「0.84 倍・オペレーター・0.68 倍・1.0 倍と並べて数で出す」）: 状態 = WARM:x（A）,AS084:v,AS084:h,AS068:v,AS068:h,AS100:v,AS100:h,OP:v,OP:h（A2 = AS084:v の取り直し）
  A="$FX|xgear.CCShipHide 3|xgear.CCRole 0|xgear.CCAssaultHullK -1"
  B="xgear.CCShipHide 3||$H||xgear.CCAssaultHullK 0.68||xgear.CCAssaultHullK 0.68|$H||xgear.CCAssaultHullK 1||xgear.CCAssaultHullK 1|$H||xgear.CCRole 3||xgear.CCRole 3|$H"
else
  # final: 状態 = WARM:x（A）,DEF:v,DEF:h,AS100:v,AS100:h,OP:v,OP:h（A2 = DEF:v の取り直し）
  A="$FX|xgear.CCShipHide 3|xgear.CCRole 0|xgear.CCAssaultHullK -1"
  B="xgear.CCShipHide 3||$H||xgear.CCAssaultHullK 1||xgear.CCAssaultHullK 1|$H||xgear.CCRole 3||xgear.CCRole 3|$H"
fi
rm -f /c/UE/XGear5/Saved/Screenshots/XGearAuto/frame_*.png
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --lookdev --kill --skip-pull \
  --lookdev-sec 300 --shots 1 --force-attack 0 \
  --exec-extra "xgear.CCHud 0, xgear.CCFrameABSettle 3, xgear.CCFrameExtra $FR, xgear.CCFrameOnly ra:rb:rc, xgear.CCFrameABCmdA $A, xgear.CCFrameABCmdB $B, xgear.CCRig 8" > /dev/null 2>&1
rc=$?
mkdir -p "$out"
cp /c/UE/XGear5/Saved/Screenshots/XGearAuto/frame_*.png "$out"/ 2>/dev/null
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$out"/XGear5.log
echo "rc=$rc 枚 $(ls "$out"/frame_*.png 2>/dev/null | wc -l) → $out $(date +%H:%M)"
