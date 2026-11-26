#!/usr/bin/env bash
# β P3 の前倒し（Ric 2026-11-22〜23・docs/78 §5o・§5p）: 盤面 B の見えの直しの框を撮る（1 本 = 1 ジョブ・HUD なし・同じランの中で状態を切り替える）。
#   tools/look/cc_final/cap_view.sh の写し + 西（渓谷の側）を見る框・遠くから樹を見る框。置き場 = C:/xgear_tools/board/<名前>。
#   引数 1 = 名前 / 2 = 秒 / 3 = ONLY（: 区切り）/ 4 = B の状態（|| 区切り）/ 5 = ready に足す引数（例 "--skip-build --skip-content"）
#   環境変数: AX = 「A に戻す」に足す命令（| 区切り）/ XF_MORE = 足す框（~ 区切り）/ MAP = 盤面（既定 = 盤面 B）
set -u
REPO="/c/Users/佐藤　陸/prismfall/prismfall"
S="/c/xgear_tools/board"; mkdir -p "$S"
NAME="$1"; SEC="$2"; ONLY="$3"; B="$4"; MORE="${5:-}"
OUT="$S/$NAME"
rm -f "$S/${NAME}.done"
A='ShowFlag.Bloom 2|ShowFlag.Fog 2|ShowFlag.Atmosphere 2|ShowFlag.Tonemapper 2|ShowFlag.PostProcessing 2|ShowFlag.EyeAdaptation 2|ShowFlag.AntiAliasing 2|ShowFlag.AmbientOcclusion 2|ShowFlag.ScreenSpaceReflections 2|xgear.CCKitFog -1|xgear.CCKitMark -|xgear.CCKitGeom 0|xgear.CCMarkState 0|xgear.CCIsleState 0|xgear.CCIsleBody 1|xgear.CCSubTree -1|xgear.CCCoreLook -1|xgear.LA 511|xgear.LAParam -|xgear.LB -1|xgear.LBParam -|xgear.CCKitAsset -1|xgear.CCKitMoss -|xgear.CCCrystalLook -1|xgear.CCCrystalSort -1|xgear.CCCrystalDup 0|xgear.CCKitSDF -1|xgear.CCKitSun -1|xgear.CCKitSky -1|xgear.CCKitSkyLum -1|xgear.CCKitSunRGB -|xgear.CCKitEV -99|xgear.CCKitVSM -1|xgear.CCKitDFAO -1|r.Lumen.DiffuseIndirect.Allow 0|r.Lumen.Reflections.Allow 0|xgear.GearShadow 0|xgear.LC -1|xgear.CCRidgeFar 1|xgear.CCNight 1|xgear.CCNightT -1'
A="$A${AX:+|$AX}"
# 前からの框（cap_view.sh と同じ）
XF='v3R/aerial/-180/390/150/-65.2/-15/75~va/aerial/-190/-190/24/45/-6/75~vaR/aerial/-190/190/24/-45/-6/75~vb/aerial/-262/-30/30/6.5/-7/80~vd/aerial/0/-250/28/90/-6/80~vdR/aerial/0/250/28/-90/-6/80~ve/aerial/-215/-215/32/45/-8/70~veR/aerial/-215/215/32/-45/-8/70~vf/aerial/-150/-260/20/60/-5/80~xcr/aerial/-38/-166/1.5/221/4/60~xck/aerial/52/-98/2/221/-6/60~xcc/aerial/-30/-30/-3/45/14/70~xcp/aerial/-20/-42/-4.3/131/-6/75~xcv/aerial/-7/-158/1.8/60/-5/70~xrw/aerial/-150/-150/3/225/-6/80~xrc/aerial/-205/-120/22/212/-9/62~xgw/aerial/-205/0/2.5/180/8/85~xas/aerial/-330/-330/70/45/-16/70~fg1/aerial/-92/-30/2.5/60/-8/80~fg2/aerial/-100/0/3/0/-10/80~fg3/aerial/-60/-100/4/75/-8/80~fg4/aerial/-88/-52/2.2/20/-6/75'
# この段の框: 西（渓谷の側）を試合の場所から見る = cw コアの上から / baW 青の拠点から / bbW 赤の拠点から / geW 東の外環から盤面ごしに / gwW 西の外環の門から外へ / isW 南西の中州から
#             樹を遠くから見る = tA 青の拠点（0, −196）から南西の中州と北西の中州 / tC コアの縁から西 / tE 東の外環から西 / tN 赤の拠点から
XF="$XF~cw/aerial/0/0/26/180/-2/80~baW/aerial/0/-196/5/163.2/1/80~bbW/aerial/0/196/5/196.8/1/80~geW/aerial/215/0/6/180/0/80~gwW/aerial/-215/0/5/180/2/80~isW/aerial/-126/-102/5/169/2/80"
XF="$XF~tA/aerial/0/-196/5/135/3/80~tC/aerial/-40/0/8/180/3/80~tE/aerial/215/0/6/180/2/60~tN/aerial/0/196/5/225/3/80~tS/aerial/60/-150/5/160/3/80"
XF="$XF${XF_MORE:+~$XF_MORE}"
EXTRA="${PRE:+$PRE, }xgear.CCHud 0, xgear.CCFrameABSettle ${SETTLE:-2.5}, xgear.CCFrameExtra $XF, xgear.CCFrameOnly $ONLY, xgear.CCFrameABCmdA $A, xgear.CCFrameABCmdB $B, xgear.CCRig 8"
echo "$EXTRA" > "$S/${NAME}_exec.txt"
mkdir -p "$S/_stale" && mv /c/UE/XGear5/Saved/Screenshots/XGearAuto/*.png "$S/_stale/" 2>/dev/null
cd "$REPO" || exit 9
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field cc --map "${MAP:-/Game/XGear/Maps/XGear_CCK_HaloB}" $MORE \
  --lookdev --kill --skip-pull --lookdev-sec "$SEC" --shots 2 --force-attack 0 --exec-extra "$EXTRA" > "$S/${NAME}_ready.txt" 2>&1
rc=$?
mkdir -p "$OUT"
cp /c/UE/XGear5/Saved/Screenshots/XGearAuto/frame_*.png "$OUT/" 2>/dev/null
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$OUT/" 2>/dev/null
echo "exit=$rc frames=$(ls "$OUT"/frame_*.png 2>/dev/null | wc -l) $(date +%H:%M:%S)" | tee "$S/${NAME}.done"
