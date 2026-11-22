#!/usr/bin/env bash
# docs/93 P0-1: 機体の影の名指し（同じランの中・乗っているカメラの框 3 つ・HUD なし）。1 本 = 1 ジョブ。
#   機体を出した枚 − 隠した枚（xgear.CCShipHide 1）= 機体が床に落としている物（影・接触影・AO・映り込み）。
#   それを 接触影なし / AO なし / 映り込みなし で取り直して、どれが描いているかを分ける。陽性対照 = xgear.GearShadow 1（本体が影を落とす）。
#   引数 1 = 出力 dir / 2 = ready に足す引数（省略 = "--skip-content --skip-build"）/ 3 = 足す A の命令（| 区切り）
#   読む = py -3 -X utf8 tools/look/beta/shadow_read.py <dir>
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
out="$1"; MORE="${2:---skip-content --skip-build}"; AX="${3:-}"
FR="ra/chase/-57.36/-81.92/0.07/55/-8/88~rb/chase/-215/0/0.07/90/-8/88~rc/chase/-15.5/-165.3/0.05/113.8/-8/88"
RESET="ShowFlag.Bloom 0|ShowFlag.EyeAdaptation 0|r.ContactShadows 1|ShowFlag.AmbientOcclusion 2|ShowFlag.ScreenSpaceReflections 2|ShowFlag.LumenReflections 2|xgear.GearShadow 0|xgear.CCShipHide 0|xgear.CCCamCollide 1|xgear.CCCamPitch -999|xgear.CCCamArmK -1|xgear.CCCamApply"
[ -n "$AX" ] && RESET="$RESET|$AX"
V="xgear.CCShipHide 0"; H="xgear.CCShipHide 1"
A="$RESET|xgear.CCRole 3"
B=""; STATES="WARM:x"
add() { B="${B:+$B||}$2"; STATES="$STATES,$1"; }
add "WARM2:x" "xgear.CCRole 3|$V"
for r in 3 1 0; do
  case $r in 3) n=OP;; 1) n=DF;; 0) n=AS;; esac
  add "$n-base:v" "xgear.CCRole $r|$V";                               add "$n-base:h" "xgear.CCRole $r|$H"
  add "$n-nocontact:v" "xgear.CCRole $r|r.ContactShadows 0|$V";       add "$n-nocontact:h" "xgear.CCRole $r|r.ContactShadows 0|$H"
  add "$n-noao:v" "xgear.CCRole $r|ShowFlag.AmbientOcclusion 0|$V";   add "$n-noao:h" "xgear.CCRole $r|ShowFlag.AmbientOcclusion 0|$H"
  add "$n-norefl:v" "xgear.CCRole $r|ShowFlag.ScreenSpaceReflections 0|ShowFlag.LumenReflections 0|$V"; add "$n-norefl:h" "xgear.CCRole $r|ShowFlag.ScreenSpaceReflections 0|ShowFlag.LumenReflections 0|$H"
  add "$n-bodyshadow:v" "xgear.CCRole $r|xgear.GearShadow 1|$V"
done
mkdir -p "$out"; rm -f "$out/done.txt"
echo "$STATES" > "$out/states.txt"; printf '%s\n' "$A" > "$out/cmd_a.txt"; printf '%s\n' "$B" > "$out/cmd_b.txt"
rm -f /c/UE/XGear5/Saved/Screenshots/XGearAuto/frame_*.png
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB $MORE --lookdev --kill --skip-pull \
  --lookdev-sec "${LOOKDEV_SEC:-420}" --shots 1 --force-attack 0 \
  --exec-extra "xgear.CCHud 0, xgear.CCFrameABSettle 3, xgear.CCFrameExtra $FR, xgear.CCFrameOnly ra:rb:rc, xgear.CCFrameABCmdA $A, xgear.CCFrameABCmdB $B, xgear.CCRig 8" > "$out/ready.txt" 2>&1
rc=$?
cp /c/UE/XGear5/Saved/Screenshots/XGearAuto/frame_*.png "$out"/ 2>/dev/null
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$out"/XGear5.log
echo "rc=$rc 枚 $(ls "$out"/frame_*.png 2>/dev/null | wc -l) $(date +%H:%M:%S)" > "$out/done.txt"
