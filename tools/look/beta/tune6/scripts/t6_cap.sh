#!/usr/bin/env bash
# tune6（docs/78 §5z-31 = 壁の撤去・コアの輪・終盤の暗闇）の框を撮る = tools/look/beta/board/cap.sh と同じ作り（1 本 = 1 ジョブ・HUD なし・同じランの中で状態を切り替える）。
#   🔴 違い（Ric 2026-12-08「台本が消してよいのは、その回の台本が作った物だけ」）: 置き場の前の PNG を動かさない・消さない。始まりの印より新しい frame_*.png と ccsight_*.txt だけを写す。
#   引数 1 = 名前（C:/xgear_tools/tune6/<名前>）/ 2 = 秒 / 3 = ONLY（: 区切り）/ 4 = B の状態（|| 区切り）/ 5 = ready に足す引数（既定 "--skip-build --skip-content"）
#   環境変数: AX = 「A に戻す」に足す命令（| 区切り）/ XF = 足す框（~ 区切り）/ PRE = 起動の命令の頭に足す（, 区切り）/ SETTLE = 状態を切り替えた後の待ち（秒）
set -u
REPO="/c/Users/佐藤　陸/prismfall/prismfall"
S="/c/xgear_tools/tune6"; mkdir -p "$S"
NAME="$1"; SEC="$2"; ONLY="$3"; B="$4"; MORE="${5:---skip-build --skip-content}"
OUT="$S/$NAME"
rm -f "$S/${NAME}.done"
A='ShowFlag.Bloom 2|ShowFlag.Fog 2|ShowFlag.Atmosphere 2|ShowFlag.Tonemapper 2|ShowFlag.PostProcessing 2|ShowFlag.EyeAdaptation 2|ShowFlag.AntiAliasing 2|ShowFlag.AmbientOcclusion 2|ShowFlag.ScreenSpaceReflections 2|xgear.CCKitFog -1|xgear.CCKitMark -|xgear.CCKitGeom 0|xgear.CCMarkState 0|xgear.CCIsleState 0|xgear.CCIsleBody 1|xgear.CCSubTree -1|xgear.CCCoreLook -1|xgear.LA 511|xgear.LAParam -|xgear.LB -1|xgear.LBParam -|xgear.CCKitAsset -1|xgear.CCKitMoss -|xgear.CCCrystalLook -1|xgear.CCCrystalSort -1|xgear.CCCrystalDup 0|xgear.CCKitSDF -1|xgear.CCKitSun -1|xgear.CCKitSky -1|xgear.CCKitSkyLum -1|xgear.CCKitSunRGB -|xgear.CCKitEV -99|xgear.CCKitVSM -1|xgear.CCKitDFAO -1|r.Lumen.DiffuseIndirect.Allow 0|r.Lumen.Reflections.Allow 0|xgear.GearShadow 0|xgear.LC -1|xgear.CCRidgeFar 1|xgear.CCNight 1|xgear.CCNightT -1|xgear.CCMorning 0|xgear.CCRidgeHide 1|xgear.CCMesaFar 1|xgear.CCSkyT -1|xgear.CCDark 1|xgear.CCDarkNow 0|xgear.CCDarkLevel 1|xgear.CCDarkLamp 1|xgear.CCDarkBolt 1|xgear.CCDarkRigFast 0|xgear.CCCoreRing 1|xgear.CCRingRed 0|xgear.CCRingSplit 0|xgear.CCGlowHold -1'
A="$A${AX:+|$AX}"
EXTRA="${PRE:+$PRE, }xgear.CCHud 0, xgear.CCFrameABSettle ${SETTLE:-2.5}, xgear.CCFrameExtra ${XF:-}, xgear.CCFrameOnly $ONLY, xgear.CCFrameABCmdA $A, xgear.CCFrameABCmdB $B, xgear.CCRig 8"
echo "$EXTRA" > "$S/${NAME}_exec.txt"
MARK="$S/${NAME}.mark"; : > "$MARK"
cd "$REPO" || exit 9
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field cc --map "${MAP:-/Game/XGear/Maps/XGear_CCK_HaloB}" $MORE \
  --lookdev --kill --skip-pull --lookdev-sec "$SEC" --shots 2 --force-attack 0 --exec-extra "$EXTRA" > "$S/${NAME}_ready.txt" 2>&1
rc=$?
mkdir -p "$OUT"
n=0
for f in /c/UE/XGear5/Saved/Screenshots/XGearAuto/frame_*.png /c/UE/XGear5/Saved/XGearAuto/ccsight_*.txt; do
  [ -f "$f" ] && [ "$f" -nt "$MARK" ] && cp "$f" "$OUT/" && n=$((n+1))
done
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$OUT/" 2>/dev/null
echo "exit=$rc copied=$n frames=$(ls "$OUT"/frame_*.png 2>/dev/null | wc -l) $(date +%H:%M:%S)" | tee "$S/${NAME}.done"
