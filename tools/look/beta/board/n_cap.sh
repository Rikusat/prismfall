#!/usr/bin/env bash
# β 夜（Ric 2026-11-26 = docs/80 §13.20 の続き・§13.21）の框を撮る = cap.sh に足す框と状態（1 本 = 1 ジョブ・HUD なし・同じランの中で状態を切り替える）。
#   引数 1 = 組 / 2 = 名前（C:/xgear_tools/board/<名前>）
#   框 = 名前/aerial/x/y/z（絶対 m）/向き°（+X から反時計・+90 = 北）/俯角°（+ = 見上げ）/画角°
set -u
GRP="$1"; NAME="$2"
HERE="$(cd "$(dirname "$0")" && pwd)"
# ---- f3_cap.sh と同じ框（同じ順 = 撮る時刻が同じ = 雲海の流れの位相が合う）
TTL='ttl/aerial/-120/-260/45/65/-9/72'
TOP='topC/aerial/0/0/150/90/-89/75'
EYE='hS/aerial/0/-112/3/90/6/80~arcS/aerial/0/-130/14/90/-4/70~eyNE/aerial/-150/-150/5/45/0/80~hP/aerial/100/40/6/156/2/75'
BRG='bar/aerial/168/118/2.5/215/-8/70~hatch/aerial/18/-2/-3/83/52/70~brE/aerial/230/-10/18/200/-8/75'
PLN='plin/aerial/-110/-118/4/135/-10/70~isl/aerial/-100/-140/8/124/-12/70'
OLD='brC/aerial/215/-40/25/233/-12/65~brN/aerial/60/40/20/36/-5/70~brTop/aerial/120/-55/140/90/-89/75~pdT/aerial/-50/-150/6/124/-10/70'
CB='cbS/aerial/2/-96/3/53.8/14.9/50~cbS2/aerial/-2/-96/3/126.2/14.9/50'
# ---- 夜の框（末尾に足す = 前の框の番号と順を変えない）: 西（夕日の側）を見る / 東を見る / 天頂寄り / コアを近くで / 青の拠点から北（コア）/ 南の道の目の高さ
#      skW = 東の外環から西の空（地平の帯）/ skE = 西の外環から東の空 / skZ = 南の道から見上げる（天頂 + ハロー）/ ngC = コアの縁から結晶 / ngB = 青の拠点から / ngR = 外環を走る目の高さ
NGT='skW/aerial/120/0/8/180/14/80~skE/aerial/-120/0/8/0/14/80~skZ/aerial/0/-150/4/90/38/80~ngC/aerial/-58/-58/4/45/8/75~ngB/aerial/0/-196/5/90/4/80~ngR/aerial/205/-60/3/110/2/80'
export XF_MORE="$TTL~$TOP~$EYE~$BRG~$PLN~$OLD~$CB~$NGT"
BASE='xgear.CCRidgeHide 1|xgear.CCMesaFar 1'
F17="ttl:topC:hS:arcS:eyNE:hP:bar:hatch:brE:plin:isl:brC:brN:brTop:pdT:cbS:cbS2"
case "$GRP" in
  n0)
    # 段 0 の証人（組んだ下書きを既定にした）: A = 前の既定（xgear.CCKitAsset 1136619767 = 組んだ下書きを切）/ B = 新しい既定（−1）
    #   = f3_cap5（A = 前の既定 −1 / B = 1606381815）と同じ框・同じ順・同じ時刻の枠 → 今の A ↔ f3_cap5 の A・今の B ↔ f3_cap5 の B が揺れの床の内
    export AX="$BASE|xgear.CCKitAsset 1136619767"
    bash "$HERE/cap.sh" "$NAME" 540 "$F17" "xgear.CCKitAsset -1" "--skip-build --skip-content" ;;
  nsweep)
    # 段 1 の前（C++ を書く前に今ある口で 1 本振る）: 太陽・空の光・空の明るさ・露出・星・雲海の倍率 = 何を光源として残すか / 空の光（実時間の写し）が太陽を落とすと付いて来るか / 発光の白飛び
    export AX="$BASE"
    S1='xgear.CCKitSun 6|xgear.CCKitSunRGB 0.55:0.68:1.0|xgear.LBParam StarK=4:CSeaLitK=0.45:CSeaShadeK=0.5'
    S2='xgear.CCKitSun 6|xgear.CCKitSunRGB 0.55:0.68:1.0|xgear.CCKitSky 4.0|xgear.LBParam StarK=4:CSeaLitK=0.45:CSeaShadeK=0.5'
    S3='xgear.CCKitSun 3|xgear.CCKitSunRGB 0.55:0.68:1.0|xgear.CCKitSky 6.0|xgear.CCKitSkyLum 2.0|xgear.LBParam StarK=4:CSeaLitK=0.35:CSeaShadeK=0.4'
    S4='xgear.CCKitSun 0.5|xgear.CCKitSunRGB 0.55:0.68:1.0|xgear.CCKitSky 8.0|xgear.CCKitSkyLum 4.0|xgear.LBParam StarK=4:CSeaLitK=0.3:CSeaShadeK=0.35'
    S5='xgear.CCKitSun 6|xgear.CCKitSunRGB 0.55:0.68:1.0|xgear.CCKitSky 4.0|xgear.CCKitEV -0.25|xgear.LBParam StarK=4:CSeaLitK=0.45:CSeaShadeK=0.5'
    bash "$HERE/cap.sh" "$NAME" "${SEC:-420}" "skW:skE:skZ:ngC:ngB:ngR:topC:hS" "$S1||$S2||$S3||$S4||$S5" "--skip-build --skip-content" ;;
  ntime)
    # 段 1: 時刻ごとの同じ場面（xgear.CCNightT = 8:00 の試合の秒）= A 夕暮れ（0）/ B1 暗くなり始めて少し（195）/ B2 中ほど（230）/ B3 夜の手前（265）/ B4 夜（300）。$NV = 夜に足す値（xgear.LBParam の中身・空 = 既定）
    export AX="$BASE"
    P="${NV:+|xgear.LBParam $NV}"
    bash "$HERE/cap.sh" "$NAME" "${SEC:-430}" "${FRS:-skW:skE:skZ:ngC:ngB:ngR:topC:hS:cbS}" "xgear.CCNightT ${T1:-195}$P||xgear.CCNightT ${T2:-230}$P||xgear.CCNightT ${T3:-265}$P||xgear.CCNightT ${T4:-300}$P" "--skip-build --skip-content" ;;
  nval)
    # 段 1: 夜（300）の値を振る = $V1〜$V4（xgear.LBParam の中身）。A = 夕暮れ
    export AX="$BASE"
    bash "$HERE/cap.sh" "$NAME" "${SEC:-430}" "${FRS:-skW:skE:skZ:ngC:ngB:ngR:topC:hS}" "xgear.CCNightT 300|xgear.LBParam ${V1:--}||xgear.CCNightT 300|xgear.LBParam ${V2:--}||xgear.CCNightT 300|xgear.LBParam ${V3:--}||xgear.CCNightT 300|xgear.LBParam ${V4:--}" "--skip-build --skip-content" ;;
  nline)
    # 段 1 の読みやすさの R5（輪・線・印）= 動かないカメラの框: A 夕暮れ / B1〜B5 印の材（ZONE・MARK・GLOW_A・GLOW_B・GLOW_W = 窓を作る）/ B6 夜 / B7 わざと暗い版（run_night_read.py の DARK と同じ値）
    export AX="$BASE"
    DK='NgSunLux=0.25:NgSkyInt=0.45:NgGradK=0.25:NgCSeaLitK=0.12:NgCSeaShadeK=0.12'
    bash "$HERE/cap.sh" "$NAME" "${SEC:-330}" "${FRS:-ngB:hS:topC:ngC:arcS}" "xgear.CCKitMark ZONE||xgear.CCKitMark MARK||xgear.CCKitMark GLOW_A||xgear.CCKitMark GLOW_B||xgear.CCKitMark GLOW_W||xgear.CCNightT 300||xgear.CCNightT 300|xgear.LBParam $DK" "--skip-build --skip-content" ;;
  nstate)
    # 制圧の色（確認部屋の見本 xgear.CCMarkState 1 青 / 2 赤）を夕暮れと夜で: A 夕暮れ・中立 / B1 夕暮れ・赤 / B2 夜・赤 / B3 夜・赤・コアを染める灯を夜も弱めない（NgCoreLightK=1 = 対照）/ B4 夜・青 / B5 夜・中立
    export AX="$BASE"
    bash "$HERE/cap.sh" "$NAME" "${SEC:-300}" "${FRS:-hS:ngC:topC:arcS:ngB}" "xgear.CCMarkState 2||xgear.CCNightT 300|xgear.CCMarkState 2||xgear.CCNightT 300|xgear.CCMarkState 2|xgear.LBParam NgCoreLightK=1:NgRootLightK=1||xgear.CCNightT 300|xgear.CCMarkState 1||xgear.CCNightT 300" "--skip-build --skip-content" ;;
  nleaf)
    # 段 3（可動橋の葉の一式）: A = 立った姿（試合の 5:00 まで）/ B1 = 倒れた姿（xgear.CCBridgeAngle 0）/ B2 = 倒れた姿・夜（葉が倒れるのは 5:00 = 夜になり切る時刻 = 試合で見るのはこの見え）
    #   框（南東の橋 = 軸 161.4, −113.0, 0.05・葉は u = −0.812, 0.569, 0.131 へ 120 m → 折れ目 63.9, −44.7, 15.7 → 採取台 20, −14, 19.3）:
    #   lfR 付け根（台から葉を見る）/ lfA 葉の上の目の高さ（軸から 25 m・先を見る）/ lfK 折れ目から軸を見下ろす / lfP 採取台の手前（肩・脇の桁・車止め）/ brC・brE 横から / brN 北東の橋を正面 / brTop 上 / hatch 下から
    export AX="$BASE"
    LF='lfR/aerial/168.7/-118.2/2.6/145/3/75~lfA/aerial/141.3/-98.9/5.5/145/4/75~lfK/aerial/64.1/-44.9/17.9/325/-9/75~lfP/aerial/34.6/-20.5/20.7/145/-8/80'
    export XF_MORE="$XF_MORE~$LF"
    bash "$HERE/cap.sh" "$NAME" "${SEC:-330}" "${FRS:-lfR:lfA:lfK:lfP:brC:brE:brN:brTop:hatch}" "xgear.CCBridgeAngle 0||xgear.CCBridgeAngle 0|xgear.CCNightT 300" "--skip-build --skip-content" ;;
  *) echo "組 = n0 / nsweep / ntime / nval / nline / nstate / nleaf"; exit 9 ;;
esac
