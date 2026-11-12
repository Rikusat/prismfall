#!/usr/bin/env bash
# L-B 段 0: 盤面 B の今の見え（C-2N-G の最終のビルド = build5・--skip-content --skip-build = コードも content も変えない）を撮る。1 本 = 1 ジョブ。
#   c1 = 批評役と差の診断の枚: A = 既定 / B1 = L-A の前（xgear.LA 0 = 陽性対照）/ B2 = 類の色（型抜き）/ A2 = 既定（揺らぎ）
#        框 = 配置ファイルの框 + 足した框（aaa_ref と同じ構図の候補 va〜vf・細部・y の鏡映の対 = R）
#   c2 = 診断（今どの陰が効いているか・何を入れたら何が出るか）: A = 既定 / B1 = Lumen + VSM / B2 = 距離場の陰（盤面の形を距離場へ）/ B3 = SSAO 切 /
#        B4 = 太陽 : 空 の比を変える / B5 = B4 + 距離場の陰 / B6 = SSR 切 / B7 = VSM だけ / A2
set -u
REPO="/c/Users/佐藤　陸/prismfall/prismfall"
S="/c/Users/佐藤　陸/AppData/Local/Temp/claude/dc90ace8c32ba409/9275d9ef-9828-4311-8e27-9ea194115cc7/scratchpad/lb0"
NAME="${1:-c1}"
SEC="${2:-1150}"
OUT="$S/$NAME"
rm -f "$S/${NAME}.done"
A='ShowFlag.Bloom 2|ShowFlag.Fog 2|ShowFlag.Atmosphere 2|ShowFlag.Tonemapper 2|ShowFlag.PostProcessing 2|ShowFlag.EyeAdaptation 2|ShowFlag.AntiAliasing 2|ShowFlag.AmbientOcclusion 2|ShowFlag.ScreenSpaceReflections 2|xgear.CCKitFog -1|xgear.CCKitMark -|xgear.CCKitGeom 0|xgear.CCMarkState 0|xgear.CCCoreLook -1|xgear.LA 511|xgear.LAParam -|xgear.CCKitAsset -1|xgear.CCKitMoss -|xgear.CCCrystalLook -1|xgear.CCCrystalSort -1|xgear.CCCrystalDup 0|xgear.CCKitSDF -1|xgear.CCKitSun -1|xgear.CCKitSky -1|xgear.CCKitSunRGB -|xgear.CCKitEV -99|r.Shadow.Virtual.Enable 0|r.Lumen.DiffuseIndirect.Allow 0|r.Lumen.Reflections.Allow 0'
GEO='ShowFlag.Bloom 0|ShowFlag.Fog 0|ShowFlag.Atmosphere 0|ShowFlag.Tonemapper 0|ShowFlag.PostProcessing 0|ShowFlag.EyeAdaptation 0|ShowFlag.AntiAliasing 0|xgear.CCKitFog 0|xgear.LA 0'
XF='v3R/aerial/-180/390/150/-65.2/-15/75~va/aerial/-190/-190/24/45/-6/75~vaR/aerial/-190/190/24/-45/-6/75~vb/aerial/-262/-30/30/6.5/-7/80~vd/aerial/0/-250/28/90/-6/80~vdR/aerial/0/250/28/-90/-6/80~ve/aerial/-215/-215/32/45/-8/70~veR/aerial/-215/215/32/-45/-8/70~vf/aerial/-150/-260/20/60/-5/80~vfR/aerial/-150/260/20/-60/-5/80~xcr/aerial/-38/-166/1.5/221/4/60~xcrR/aerial/-38/166/1.5/-221/4/60~xck/aerial/52/-98/2/221/-6/60~xckR/aerial/52/98/2/-221/-6/60~xcc/aerial/-30/-30/-3/45/14/70~xccR/aerial/-30/30/-3/-45/14/70~xhp/aerial/-35.57/-97.73/1.8/70/6/80~xhpR/aerial/-35.57/97.73/1.8/-70/6/80~xcp/aerial/-20/-42/-4.3/131/-6/75~xcpR/aerial/-20/42/-4.3/-131/-6/75~xcv/aerial/-7/-158/1.8/60/-5/70~xcvR/aerial/-7/158/1.8/-60/-5/70~xpy/aerial/0/-100/2.5/90/4/80~xpyR/aerial/0/100/2.5/-90/4/80~xrw/aerial/-150/-150/3/225/-6/80~xrwR/aerial/-150/150/3/-225/-6/80~xrc/aerial/-205/-120/22/212/-9/62~xrcR/aerial/-205/120/22/-212/-9/62~xgw/aerial/-205/0/2.5/180/8/85~xas/aerial/-330/-330/70/45/-16/70~xasR/aerial/-330/330/70/-45/-16/70~vg/aerial/-160/-268/21/59/-10/82~vh/aerial/-170/-262/17.5/57/-7/85~vi/aerial/-140/-275/23/63/-11/78'
case "$NAME" in
  c1*)
    B="xgear.LA 0||$GEO|xgear.CCKitGeom 1"
    ONLY='v3:d1:d1R:d2m:d2mR:d3m:d3mR:d6:m2:m2R:gw:ge:osw:oswR:ose:oseR:v3R:va:vaR:vb:vd:vdR:ve:veR:vf:vfR:xcr:xcrR:xck:xckR:xcc:xccR:xhp:xhpR:xcp:xcpR:xcv:xcvR:xpy:xpyR:xrw:xrwR:xrc:xrcR:xgw:xas:xasR'
    ;;
  c2*)
    B="r.Shadow.Virtual.Enable 1|r.Lumen.DiffuseIndirect.Allow 1|r.Lumen.Reflections.Allow 1||xgear.CCKitSDF 1|r.DistanceFieldAO 1||ShowFlag.AmbientOcclusion 0||xgear.CCKitSun 40|xgear.CCKitSky 1.6||xgear.CCKitSun 40|xgear.CCKitSky 1.6|xgear.CCKitSDF 1|r.DistanceFieldAO 1||ShowFlag.ScreenSpaceReflections 0||r.Shadow.Virtual.Enable 1"
    ONLY='va:vd:vf:vg:vh:vi:d2m:d6:m2:osw:xcr:xcc:xhp:xcv'
    ;;
  c3*)
    # 光の釣り合いの掃引（露出を取り直す）+ 床のつや + 霧の濃さ
    L='xgear.CCKitSDF 1|r.DistanceFieldAO 1|r.Shadow.Virtual.Enable 1'
    B="xgear.CCKitSun 60|xgear.CCKitSky 1.0|xgear.CCKitEV -0.85|$L||xgear.CCKitSun 80|xgear.CCKitSky 0.8|xgear.CCKitEV -1.0|$L||xgear.CCKitSun 40|xgear.CCKitSky 1.6|xgear.CCKitEV -0.75|$L||xgear.CCKitSun 60|xgear.CCKitSky 1.0|xgear.CCKitEV -0.85|xgear.CCKitSunRGB 1.0:0.78:0.70|$L||xgear.CCKitSun 60|xgear.CCKitSky 1.0|xgear.CCKitEV -0.85|$L|xgear.LAParam FloorRoughLo=0.30:FloorRoughHi=0.55||xgear.LAParam FloorRoughLo=0.30:FloorRoughHi=0.55||xgear.CCKitSun 60|xgear.CCKitSky 1.0|xgear.CCKitEV -0.85|$L|xgear.CCKitFog 1.6"
    ONLY='vf:va:xcv:xhp:d3m:d3mR:d2m:m2:xcr:xgw'
    ;;
  *) echo "名前が違う: $NAME"; exit 2 ;;
esac
EXTRA="xgear.CCHud 0, xgear.CCFrameABSettle 2.5, xgear.CCFrameExtra $XF, xgear.CCFrameOnly $ONLY, xgear.CCFrameABCmdA $A, xgear.CCFrameABCmdB $B, xgear.CCRig 8"
echo "$EXTRA" > "$S/${NAME}_exec.txt"
mkdir -p "$S/${NAME}_stale" && mv /c/UE/XGear5/Saved/Screenshots/XGearAuto/*.png "$S/${NAME}_stale/" 2>/dev/null
cd "$REPO" || exit 9
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build \
  --lookdev --kill --lookdev-sec "$SEC" --shots 2 --force-attack 0 --exec-extra "$EXTRA" > "$S/${NAME}_ready.txt" 2>&1
rc=$?
mkdir -p "$OUT"
cp /c/UE/XGear5/Saved/Screenshots/XGearAuto/frame_*.png "$OUT/" 2>/dev/null
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$OUT/" 2>/dev/null
echo "exit=$rc frames=$(ls "$OUT"/frame_*.png 2>/dev/null | wc -l) $(date +%H:%M:%S)" | tee "$S/${NAME}.done"
