#!/usr/bin/env bash
# C-4H 段 9（Ric 2026-11-19 AD の判定「乗っているときの画面の面積をアサルト 0.84 と同じにそろえる」）: 5 ロールを乗っているカメラの同じ框で測る（1 本 = 1 ジョブ・同じランの中）
#   段 8 の run_ride8.sh の作法（🔴 框のリグは B のどの状態でも先に A の命令を掛け直す = B の状態ごとにロール・倍率・アームの倍率を全部書く）
#   v = 胴体を真っ黒の光らない材で描く（xgear.CCShipHide 3）/ h = 胴体を隠す（1）= 差 = 胴体の画素
#   mode sweep = アサルト・オペレーター + DEFENDER・SUPPORT は船体の倍率を 2 点・JAMMER・OPERATOR はアームの倍率を 2 点（内挿して表の値を決める）
#        引数: 出力 dir sweep KD1 KD2 KS1 KS2 CJ1 CJ2 CO1 CO2
#   mode table = 表の値だけ（決めた後の確かめ）+ ロールごとのカメラのいちばん高い所（下へ照準 −45° + ブースト全開のアーム + 0.4 m・壁で止まらない）= [CC-FRAME] のカメラの位置
#        引数: 出力 dir table CJ CO（ジャマー・オペレーターの表のアームの倍率 = ブーストの分の ArmK を出すため）
#   読む = py -3 -X utf8 tools/look/c4h/c4h5/ride_size.py <dir> ra,rb,rc --states "$(cat <dir>/states.txt)" --ref AS（と --ref OP）
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
out="$1"; mode="${2:-sweep}"
FR="ra/chase/-57.36/-81.92/0.07/55/-8/88~rb/chase/-215/0/0.07/90/-8/88~rc/chase/-15.5/-165.3/0.05/113.8/-8/88"
FX="ShowFlag.Bloom 0|ShowFlag.EyeAdaptation 0"
V="xgear.CCShipHide 3"; H="xgear.CCShipHide 1"; T="-1:-1:-1:-1:-1"
CAMRESET="xgear.CCCamCollide 1|xgear.CCCamPitch -999|xgear.CCCamArmK -1|xgear.CCCamApply"
R() { echo "xgear.CCRole $1|xgear.CCRoleHullK $2|xgear.CCRoleCamK $3"; }
A="$FX|$V|$CAMRESET|$(R 3 $T $T)"
if [ "$mode" = "table" ]; then
  CJ="${3:-1.0}"; CO="${4:-1.0}"
  # ブースト全開 = アーム + 0.4 m（BoostArmM）= ArmK' = 1.5 + 0.4 ÷ (ロールのアームの倍率 × max(倍率の前の船幅, 0.6 × 船長))（max = [CC-CAM] の段 8 の行: AS 2.04・DF 3.20・SP 2.42・OP 3.20・JM 3.04）
  ak() { py -3 -c "print('%.4f' % (1.5 + 0.4 / ($1 * $2)))"; }
  C() { echo "$(R $1 $T $T)|$V|xgear.CCCamCollide 0|xgear.CCCamPitch -45|xgear.CCCamArmK $2|xgear.CCCamApply"; }
  B="$(R 3 $T $T)|$V||$(R 3 $T $T)|$H||$(R 0 $T $T)|$V||$(R 0 $T $T)|$H||$(R 1 $T $T)|$V||$(R 1 $T $T)|$H"
  B="$B||$(R 2 $T $T)|$V||$(R 2 $T $T)|$H||$(R 4 $T $T)|$V||$(R 4 $T $T)|$H"
  B="$B||$(C 0 "$(ak 1.0 2.04)")||$(C 1 "$(ak 1.0 3.20)")||$(C 2 "$(ak 1.0 2.42)")||$(C 3 "$(ak "$CO" 3.20)")||$(C 4 "$(ak "$CJ" 3.04)")"
  STATES="WARM:x,OP:v,OP:h,AS:v,AS:h,DF:v,DF:h,SP:v,SP:h,JM:v,JM:h,CAS:x,CDF:x,CSP:x,COP:x,CJM:x"
  echo "CJ=$CJ mode=table ArmK' AS $(ak 1.0 2.04) DF $(ak 1.0 3.20) SP $(ak 1.0 2.42) OP $(ak 1.0 3.20) JM $(ak "$CJ" 3.04)" > /dev/null
else
  KD1="$3"; KD2="$4"; KS1="$5"; KS2="$6"; CJ1="$7"; CJ2="$8"; CO1="$9"; CO2="${10}"
  B="$(R 3 $T $T)|$V||$(R 3 $T $T)|$H||$(R 0 $T $T)|$V||$(R 0 $T $T)|$H"
  B="$B||$(R 1 -1:$KD1:-1:-1:-1 $T)|$V||$(R 1 -1:$KD1:-1:-1:-1 $T)|$H||$(R 1 -1:$KD2:-1:-1:-1 $T)|$V||$(R 1 -1:$KD2:-1:-1:-1 $T)|$H"
  B="$B||$(R 2 -1:-1:$KS1:-1:-1 $T)|$V||$(R 2 -1:-1:$KS1:-1:-1 $T)|$H||$(R 2 -1:-1:$KS2:-1:-1 $T)|$V||$(R 2 -1:-1:$KS2:-1:-1 $T)|$H"
  B="$B||$(R 4 $T -1:-1:-1:-1:$CJ1)|$V||$(R 4 $T -1:-1:-1:-1:$CJ1)|$H||$(R 4 $T -1:-1:-1:-1:$CJ2)|$V||$(R 4 $T -1:-1:-1:-1:$CJ2)|$H"
  B="$B||$(R 3 $T -1:-1:-1:$CO1:-1)|$V||$(R 3 $T -1:-1:-1:$CO1:-1)|$H||$(R 3 $T -1:-1:-1:$CO2:-1)|$V||$(R 3 $T -1:-1:-1:$CO2:-1)|$H"
  STATES="WARM:x,OP:v,OP:h,AS:v,AS:h,D1:v,D1:h,D2:v,D2:h,S1:v,S1:h,S2:v,S2:h,J1:v,J1:h,J2:v,J2:h,O1:v,O1:h,O2:v,O2:h"
fi
mkdir -p "$out"
echo "$STATES" > "$out/states.txt"
echo "mode=$mode args=$*" > "$out/k.txt"
printf '%s\n' "$A" > "$out/cmd_a.txt"; printf '%s\n' "$B" | tr '|' '\n' | grep -c . > /dev/null; printf '%s\n' "$B" > "$out/cmd_b.txt"
rm -f /c/UE/XGear5/Saved/Screenshots/XGearAuto/frame_*.png
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --lookdev --kill --skip-pull \
  --lookdev-sec "${LOOKDEV_SEC:-360}" --shots 1 --force-attack 0 \
  --exec-extra "xgear.CCHud 0, xgear.CCFrameABSettle 3, xgear.CCFrameExtra $FR, xgear.CCFrameOnly ra:rb:rc, xgear.CCFrameABCmdA $A, xgear.CCFrameABCmdB $B, xgear.CCRig 8" > /dev/null 2>&1
rc=$?
cp /c/UE/XGear5/Saved/Screenshots/XGearAuto/frame_*.png "$out"/ 2>/dev/null
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$out"/XGear5.log
echo "rc=$rc 枚 $(ls "$out"/frame_*.png 2>/dev/null | wc -l) → $out $(date +%H:%M)"
