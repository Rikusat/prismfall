#!/usr/bin/env bash
# β フィールドの改良（Ric 2026-11-25・docs/80 13.20）の框を撮る = cap.sh の写しに足す框と状態を決めた物（1 本 = 1 ジョブ・HUD なし・同じランの中で状態を切り替える）。
#   引数 1 = 組（mesa = 山と台地の案 / rock = 結晶の根元の岩の前後 + 4 の棚卸しの画 / title = タイトルの背景だけ）/ 2 = 名前（C:/xgear_tools/board/<名前>）
#   A = 新しい既定（遠景の山なし・台地 × 既定・岩あり）。状態の前に毎回 A を流す（cap.sh / RunAbCmds）
#   框 = 名前/aerial/x/y/z（絶対 m）/向き°（+X から反時計・+90 = 北 = 赤の側）/俯角°/画角°
set -u
GRP="$1"; NAME="$2"
HERE="$(cd "$(dirname "$0")" && pwd)"
# タイトルの背景（REPORT_beta_cconly §3: −120 / −260 / 45 m・向き 65°・下へ 9°・画角 72°）
TTL='ttl/aerial/-120/-260/45/65/-9/72'
# 試合の目の高さ（床 + 約 5 m）: 青の拠点から北・西の門から東・南西の外環から北東
EYE='eyN/aerial/0/-196/5/90/0/80~eyE/aerial/-215/0/5/0/0/80~eyNE/aerial/-150/-150/5/45/0/80'
# 結晶の根元: 陰の結晶列の台 / 衛星の 4 群れ / 外の空洞 / 空洞の低い群れ / 南西の真上
ROCK='pdS/aerial/0/-150/5/132/-12/70~pdT/aerial/-50/-150/6/124/-10/70~pdO/aerial/-20/-200/6/135/-10/75~pdL/aerial/-36/-62/2/150/-14/70~topSW/aerial/-70/-120/110/90/-89/80'
# 4 の棚卸し: コアとハローの真上 / 南の道からハロー / 東の可動橋（外環の東から南西へ）/ 可動橋の真上 / 南西の中州の台座
INV='topC/aerial/0/0/150/90/-89/75~arcS/aerial/0/-130/14/90/-4/70~brE/aerial/230/-10/18/200/-8/75~brTop/aerial/120/-55/140/90/-89/75~isl/aerial/-100/-140/8/124/-12/70'
export XF_MORE="$TTL~$EYE~$ROCK~$INV"
export AX='xgear.CCRidgeHide 1|xgear.CCMesaFar 1'
BEFORE='xgear.CCRidgeHide 0|xgear.CCMesaFar 0|xgear.LB 32767'
case "$GRP" in
  mesa)
    # B1 = 前（山あり・台地は前の置き方・岩なし）/ B2 = 案 2（距離 × 2.8・大きさ × 1.0）/ B3 = 案 3（距離 × 2.8・大きさ × 1.6）。A = 案 1（距離 × 2.0・大きさ × 1.0 = C++ の既定）
    bash "$HERE/cap.sh" "$NAME" 420 "ttl:baW:bbW:geW:eyN:eyE:eyNE" "$BEFORE||xgear.LBParam MesaFarR=2.8:MesaFarS=1.0||xgear.LBParam MesaFarR=2.8:MesaFarS=1.6" "--skip-build --skip-content" ;;
  rock)
    # B1 = 結晶の根元の岩だけ前（xgear.LB 32767 = 箱あり・雲から生える）
    bash "$HERE/cap.sh" "$NAME" 420 "ttl:pdS:pdT:pdO:pdL:topSW:topC:arcS:brE:brTop:isl" "xgear.LB 32767" "--skip-build --skip-content" ;;
  title)
    bash "$HERE/cap.sh" "$NAME" 240 "ttl" "${3:-xgear.CCRidgeHide 1}" "--skip-build --skip-content" ;;
  *) echo "組 = mesa / rock / title"; exit 9 ;;
esac
