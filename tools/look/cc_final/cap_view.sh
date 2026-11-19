#!/usr/bin/env bash
# 完成フェーズ 段 1: 見えの移し替えの前後の框（tools/look/c2p/run_cap.sh の写し・置き場だけ C:/xgear_tools/cc_final_view）。盤面 B の框を撮る（1 本 = 1 ジョブ）。引数 1 = 名前 / 2 = 秒 / 3 = ONLY（: 区切り）/ 4 = B の状態（|| 区切り）/ 5 = ready に足す引数（例 "--skip-build" / 空 = ビルドと content も）
set -u
REPO="/c/Users/佐藤　陸/prismfall/prismfall"
S="/c/xgear_tools/cc_final_view"; mkdir -p "$S"
NAME="$1"; SEC="$2"; ONLY="$3"; B="$4"; MORE="${5:-}"
OUT="$S/$NAME"
rm -f "$S/${NAME}.done"
A='ShowFlag.Bloom 2|ShowFlag.Fog 2|ShowFlag.Atmosphere 2|ShowFlag.Tonemapper 2|ShowFlag.PostProcessing 2|ShowFlag.EyeAdaptation 2|ShowFlag.AntiAliasing 2|ShowFlag.AmbientOcclusion 2|ShowFlag.ScreenSpaceReflections 2|xgear.CCKitFog -1|xgear.CCKitMark -|xgear.CCKitGeom 0|xgear.CCMarkState 0|xgear.CCCoreLook -1|xgear.LA 511|xgear.LAParam -|xgear.LB -1|xgear.LBParam -|xgear.CCKitAsset -1|xgear.CCKitMoss -|xgear.CCCrystalLook -1|xgear.CCCrystalSort -1|xgear.CCCrystalDup 0|xgear.CCKitSDF -1|xgear.CCKitSun -1|xgear.CCKitSky -1|xgear.CCKitSunRGB -|xgear.CCKitEV -99|xgear.CCKitVSM -1|xgear.CCKitDFAO -1|r.Lumen.DiffuseIndirect.Allow 0|r.Lumen.Reflections.Allow 0|xgear.GearShadow 0|xgear.LC -1'
A="$A${AX:+|$AX}"   # 足す「A に戻す」cvar（環境変数 AX）
GEO='ShowFlag.Bloom 0|ShowFlag.Fog 0|ShowFlag.Atmosphere 0|ShowFlag.Tonemapper 0|ShowFlag.PostProcessing 0|ShowFlag.EyeAdaptation 0|ShowFlag.AntiAliasing 0|xgear.CCKitFog 0|xgear.LA 0|xgear.CCKitGeom 1'
B="${B//@GEO@/$GEO}"
XF='v3R/aerial/-180/390/150/-65.2/-15/75~va/aerial/-190/-190/24/45/-6/75~vaR/aerial/-190/190/24/-45/-6/75~vb/aerial/-262/-30/30/6.5/-7/80~vd/aerial/0/-250/28/90/-6/80~vdR/aerial/0/250/28/-90/-6/80~ve/aerial/-215/-215/32/45/-8/70~veR/aerial/-215/215/32/-45/-8/70~vf/aerial/-150/-260/20/60/-5/80~vfR/aerial/-150/260/20/-60/-5/80~xcr/aerial/-38/-166/1.5/221/4/60~xcrR/aerial/-38/166/1.5/-221/4/60~xck/aerial/52/-98/2/221/-6/60~xckR/aerial/52/98/2/-221/-6/60~xcc/aerial/-30/-30/-3/45/14/70~xccR/aerial/-30/30/-3/-45/14/70~xhp/aerial/-35.57/-97.73/1.8/70/6/80~xhpR/aerial/-35.57/97.73/1.8/-70/6/80~xcp/aerial/-20/-42/-4.3/131/-6/75~xcpR/aerial/-20/42/-4.3/-131/-6/75~xcv/aerial/-7/-158/1.8/60/-5/70~xcvR/aerial/-7/158/1.8/-60/-5/70~xpy/aerial/0/-100/2.5/90/4/80~xpyR/aerial/0/100/2.5/-90/4/80~xrw/aerial/-150/-150/3/225/-6/80~xrwR/aerial/-150/150/3/-225/-6/80~xrc/aerial/-205/-120/22/212/-9/62~xrcR/aerial/-205/120/22/-212/-9/62~xgw/aerial/-205/0/2.5/180/8/85~xas/aerial/-330/-330/70/45/-16/70~xasR/aerial/-330/330/70/-45/-16/70~vA/aerial/-160/-268/21/59/-10/82~vAR/aerial/-160/268/21/-59/-10/82~fg1/aerial/-92/-30/2.5/60/-8/80~fg2/aerial/-100/0/3/0/-10/80~fg3/aerial/-60/-100/4/75/-8/80~fg4/aerial/-88/-52/2.2/20/-6/75'
EXTRA="xgear.CCHud 0, xgear.CCFrameABSettle 2.5, xgear.CCFrameExtra $XF, xgear.CCFrameOnly $ONLY, xgear.CCFrameABCmdA $A, xgear.CCFrameABCmdB $B, xgear.CCRig 8"
echo "$EXTRA" > "$S/${NAME}_exec.txt"
mkdir -p "$S/${NAME}_stale" && mv /c/UE/XGear5/Saved/Screenshots/XGearAuto/*.png "$S/${NAME}_stale/" 2>/dev/null
cd "$REPO" || exit 9
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB $MORE \
  --lookdev --kill --lookdev-sec "$SEC" --shots 2 --force-attack 0 --exec-extra "$EXTRA" > "$S/${NAME}_ready.txt" 2>&1
rc=$?
mkdir -p "$OUT"
cp /c/UE/XGear5/Saved/Screenshots/XGearAuto/frame_*.png "$OUT/" 2>/dev/null
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$OUT/" 2>/dev/null
echo "exit=$rc frames=$(ls "$OUT"/frame_*.png 2>/dev/null | wc -l) $(date +%H:%M:%S)" | tee "$S/${NAME}.done"
