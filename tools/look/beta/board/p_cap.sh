#!/usr/bin/env bash
# β 橋と撮影（Ric 2026-11-27 = docs/80 §13.21 の末尾）の框を撮る = n_cap.sh と同じ作り（1 本 = 1 ジョブ・HUD なし・同じランの中で状態を切り替える）。
#   引数 1 = 組 / 2 = 名前（C:/xgear_tools/board/<名前>）
#   組: psight = 射線の書き出し（目 1.5 m と 0.6 m・Saved/XGearAuto/ccsight_*.txt → 名前の置き場へ写す）
#       pbr    = 可動橋の框（A 立った姿・夕暮れ / B1 倒れた姿・夕暮れ / B2 立った姿・夜 / B3 倒れた姿・夜）
#       pbrm   = 可動橋の途中の姿（A 立った姿 / B1 60° / B2 30° / B3 倒れた姿）
#       ppen   = 鉛筆型の結晶の在った所（中継の標・衛星の尖塔・サブ拠点の標）を近くから
set -u
GRP="$1"; NAME="$2"
HERE="$(cd "$(dirname "$0")" && pwd)"
S="/c/xgear_tools/board"
BASE='xgear.CCRidgeHide 1|xgear.CCMesaFar 1'
# ---- 可動橋の框（南東の橋 = 軸 161.4, −113.0・台は r 197〜209.6・塔 2 本 = 軸 ± 接線 9.5 m）
#   lfR 付け根（台から葉を見る）/ lfA 葉の上の目の高さ / lfK 折れ目から軸を見下ろす / lfP 採取台の手前 / brC・brE 横から / brTop 上 / hatch 下から / bar 北東の橋の閂
#   lfU 台の外の端から塔を見上げる（Ric が見た枚の再現 = 腕の付いた石の塔の後ろに立った葉）/ lfV 外環の上から塔を斜めに見上げる / lfW 塔の脇から葉の裏（下面）を見る / lfS 葉の横（倒れた姿の側面・下面）
LF='lfR/aerial/168.7/-118.2/2.6/145/3/75~lfA/aerial/141.3/-98.9/5.5/145/4/75~lfK/aerial/64.1/-44.9/17.9/325/-9/75~lfP/aerial/34.6/-20.5/20.7/145/-8/80'
LF="$LF~lfU/aerial/173.7/-121.6/2.6/145/30/80~lfV/aerial/159.8/-143.9/2.5/95/30/80~lfW/aerial/186/-100/3/190/22/80~lfS/aerial/120/-112/6/60/8/80"
OLD='bar/aerial/168/118/2.5/215/-8/70~hatch/aerial/18/-2/-3/83/52/70~brE/aerial/230/-10/18/200/-8/75~brC/aerial/215/-40/25/233/-12/65~brN/aerial/60/40/20/36/-5/70~brTop/aerial/120/-55/140/90/-89/75'
# ---- 鉛筆型の在った所（design_c2nc: sub_mark ±128, ±10.5 / relay_pylon ±16, ±98 / sat_spire 127 m・235° ほか = (−72.8, −104.0) の 4 写し）
PEN='pnR/aerial/2/-104/2.5/25/8/75~pnR2/aerial/30/-112/3/135/6/75~pnS/aerial/-112/0/3/180/8/80~pnS2/aerial/-140/-4/3/50/10/75~pnT/aerial/-58/-92/3/219/8/75~pnT2/aerial/-88/-118/4/42/8/75~pnTop/aerial/-60/-50/170/90/-89/75'
export XF_MORE="$LF~$OLD~$PEN${XTRA:+~$XTRA}"
case "$GRP" in
  psight)
    export AX="$BASE|xgear.CCSightDump 1|xgear.CCSightEyeM 1.5|xgear.CCSight 1"
    rm -f /c/UE/XGear5/Saved/XGearAuto/ccsight_*.txt
    bash "$HERE/cap.sh" "$NAME" "${SEC:-200}" "brTop:pnTop" "xgear.CCSightEyeM 0.6|xgear.CCSight 2" "--skip-build --skip-content"
    mkdir -p "$S/$NAME" && cp /c/UE/XGear5/Saved/XGearAuto/ccsight_*.txt "$S/$NAME/" 2>/dev/null ;;
  pbr)
    export AX="$BASE|xgear.CCBridgeAngle -1|xgear.CCBridge 0"
    bash "$HERE/cap.sh" "$NAME" "${SEC:-560}" "${FRS:-lfR:lfA:lfK:lfP:lfU:lfV:lfW:lfS:brC:brE:brTop:hatch:bar}" "xgear.CCBridge 1||xgear.CCNightT 300||xgear.CCBridge 1|xgear.CCNightT 300" "--skip-build --skip-content" ;;
  pbrm)
    export AX="$BASE|xgear.CCBridgeAngle -1|xgear.CCBridge 0"
    bash "$HERE/cap.sh" "$NAME" "${SEC:-420}" "${FRS:-lfU:lfV:lfW:lfS:brC:brE}" "xgear.CCBridgeAngle 60||xgear.CCBridgeAngle 30||xgear.CCBridge 1" "--skip-build --skip-content" ;;
  ppen)
    export AX="$BASE"
    bash "$HERE/cap.sh" "$NAME" "${SEC:-260}" "${FRS:-pnR:pnR2:pnS:pnS2:pnT:pnT2:pnTop}" "xgear.CCNightT 300" "--skip-build --skip-content" ;;
  pcen)
    # 部品の洗い出し（xgear.CCPartCensus）: A = 立った姿（1）/ B1 = 倒れた姿（2）/ B2 = 倒れる途中 40°（3）/ B3 = 陰性対照 = 可動橋の資産を組み込む前（xgear.CCKitAsset 29323511・立った姿 = 4）
    #   B4 = 陰性対照 2 = 段 3 の前（葉の桁・床板・軌条の前 = xgear.CCKitAsset 1539272951・倒れた姿 = 5）。書き出し = Saved/XGearAuto/ccparts_<値>.txt → 名前の置き場へ
    #   B5 = 陰性対照 3 = 側面と下面を石にする前（xgear.CCBridgeLook 15・倒れた姿 = 6）
    export AX="$BASE|xgear.CCBridgeAngle -1|xgear.CCBridge 0|xgear.CCBridgeLook 31|xgear.CCBridgeMerge 1|xgear.CCPartCensus 1"
    rm -f /c/UE/XGear5/Saved/XGearAuto/ccparts_*.txt
    bash "$HERE/cap.sh" "$NAME" "${SEC:-260}" "lfU:brC" "xgear.CCBridge 1|xgear.CCPartCensus 2||xgear.CCBridgeAngle 40|xgear.CCPartCensus 3||xgear.CCKitAsset 29323511|xgear.CCPartCensus 4||xgear.CCKitAsset 1539272951|xgear.CCBridge 1|xgear.CCPartCensus 5||xgear.CCBridgeLook 15|xgear.CCBridge 1|xgear.CCPartCensus 6" "--skip-build --skip-content"
    mkdir -p "$S/$NAME" && cp /c/UE/XGear5/Saved/XGearAuto/ccparts_*.txt "$S/$NAME/" 2>/dev/null ;;
  pmerge)
    # 葉に付く資産のまとめ（xgear.CCBridgeMerge）の見えが同じか: A = 立った姿・まとめ / B1 = 立った姿・1 個ずつ / B2 = 倒れた姿・まとめ / B3 = 倒れた姿・1 個ずつ / B4 = 40°・まとめ / B5 = 40°・1 個ずつ
    export AX="$BASE|xgear.CCBridgeAngle -1|xgear.CCBridge 0|xgear.CCBridgeMerge 1"
    bash "$HERE/cap.sh" "$NAME" "${SEC:-400}" "${FRS:-lfU:lfS:brC:lfK:lfP:hatch}" "xgear.CCBridgeMerge 0||xgear.CCBridge 1||xgear.CCBridge 1|xgear.CCBridgeMerge 0||xgear.CCBridgeAngle 40||xgear.CCBridgeAngle 40|xgear.CCBridgeMerge 0" "--skip-build --skip-content" ;;
  pba)
    # 可動橋の前と後（同じランの中）: 後 = 既定（xgear.CCBridgeLook 31）/ 前 = 側面と下面が縞（xgear.CCBridgeLook 15）× 立った姿・倒れた姿 × 夕暮れ・夜
    #   A 立・夕・後 / B1 立・夕・前 / B2 倒・夕・後 / B3 倒・夕・前 / B4 立・夜・後 / B5 立・夜・前 / B6 倒・夜・後 / B7 倒・夜・前
    export AX="$BASE|xgear.CCBridgeAngle -1|xgear.CCBridge 0|xgear.CCBridgeLook 31|xgear.CCBridgeMerge 1"
    bash "$HERE/cap.sh" "$NAME" "${SEC:-640}" "${FRS:-lfU:lfV:lfS:brC:brE:hatch:lfW}" "xgear.CCBridgeLook 15||xgear.CCBridge 1||xgear.CCBridge 1|xgear.CCBridgeLook 15||xgear.CCNightT 300||xgear.CCNightT 300|xgear.CCBridgeLook 15||xgear.CCBridge 1|xgear.CCNightT 300||xgear.CCBridge 1|xgear.CCNightT 300|xgear.CCBridgeLook 15" "--skip-build --skip-content" ;;
  pchk)
    # 切り分け用の短いラン: A = 既定（立った姿）/ $PB = B の状態（|| 区切り）
    export AX="$BASE|xgear.CCBridgeAngle -1|xgear.CCBridge 0|xgear.CCBridgeLook 31|xgear.CCBridgeMerge 1${PA:+|$PA}"
    rm -f /c/UE/XGear5/Saved/XGearAuto/ccparts_*.txt
    bash "$HERE/cap.sh" "$NAME" "${SEC:-110}" "${FRS:-brC:lfS}" "${PB:-xgear.CCBridge 1}" "--skip-build --skip-content"
    mkdir -p "$S/$NAME" && cp /c/UE/XGear5/Saved/XGearAuto/ccparts_*.txt "$S/$NAME/" 2>/dev/null ;;
  *) echo "組 = psight / pbr / pbrm / ppen / pcen / pmerge / pba / pchk"; exit 9 ;;
esac
