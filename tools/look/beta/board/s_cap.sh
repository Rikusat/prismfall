#!/usr/bin/env bash
# β 空の流れ（Ric 2026-11-27・docs/80 §13.23・docs/83 §13.18）の框を撮る = cap.sh に足す状態（1 本 = 1 ジョブ・HUD なし・同じランの中で状態を切り替える・試合の外 = 流れは口で固定）。
#   引数 1 = 組 / 2 = 名前（C:/xgear_tools/board/<名前>）
#   組: sms   = 重さ（[CC-FRAMEMS]）: A 昼（試合の外）/ B1 朝・軽い雲 / B2 朝・立体の雲 / B3 朝・雲なし / B4 昼（流れ 90 秒）/ B5 夕焼け・軽い雲 / B6 夕焼け・立体の雲 / B7 夕焼け・雲なし / B8 夜（流れ 300 秒）
#                 / B9 流れている間（100 秒から実の速さで進める = 昼 → 夕焼け）/ B10 流れている間（10 秒から = 朝 → 昼 = 太陽が一番速い）/ B11 流れている間・太陽を毎フレーム回す（SfSunStepDeg=0 = 前の作り = 対照）/ A2 昼
#       sline = 読みやすさの R5（輪・線・印）= 動かないカメラ: A 昼 / B1〜B5 印の材（ZONE・MARK・GLOW_A・GLOW_B・GLOW_W）/ B6 前の仕組みの夜 / B7 わざと暗い版 / B8 朝 / B9 朝 → 昼 / B10 夕焼け / B11 昼 → 夕焼け / B12 夕焼け → 夜 / B13 夜 / A2 昼
#       smir  = 光の公平の鏡像（真上の框 topC）: A 昼 / B1 朝 / B2 夕焼け / B3 夜 / B4 朝の 1 組を止めて出す（xgear.CCMorning 1 = 太陽 110° = 陽性対照 = 鏡像が崩れる）/ B5 前の仕組みの夜（太陽 22°）/ A2 昼
#       shold = 流れている間の重さの名指し（xgear.CCSkyHold）
set -u
GRP="$1"; NAME="$2"
HERE="$(cd "$(dirname "$0")" && pwd)"
TOP='topC/aerial/0/0/150/90/-89/75'
EYE='hS/aerial/0/-112/3/90/6/80~arcS/aerial/0/-130/14/90/-4/70'
NGT='ngC/aerial/-58/-58/4/45/8/75~ngB/aerial/0/-196/5/90/4/80'
MR='mrP/aerial/-276/-329/83/50/-7.8/42~mr13/aerial/23/-152/6/75.4/2.9/40'
export XF_MORE="$TOP~$EYE~$NGT~$MR"
export AX='xgear.CCRidgeHide 1|xgear.CCMesaFar 1|xgear.CCMorning 0|xgear.CCNight 1|xgear.CCNightT -1|xgear.CCSkyT -1|xgear.CCSkyRate 0|xgear.CCSkyCloud 1|xgear.CCKitAtmos -1|xgear.CCSkyHold 0|xgear.CCKitMark -|xgear.LBParam -'
T() { echo "xgear.CCSkyT $1"; }
case "$GRP" in
  sms)
    bash "$HERE/cap.sh" "$NAME" "${SEC:-400}" "${FRS:-va:cw:geW:mrP:mr13:xcc}" \
      "$(T 0)||$(T 0)|xgear.CCSkyCloud 0|xgear.CCKitAtmos 3||$(T 0)|xgear.CCSkyCloud 0||$(T 90)||$(T 180)||$(T 180)|xgear.CCSkyCloud 0|xgear.CCKitAtmos 3||$(T 180)|xgear.CCSkyCloud 0||$(T 300)||$(T 100)|xgear.CCSkyRate 1||$(T 10)|xgear.CCSkyRate 1||$(T 100)|xgear.CCSkyRate 1|xgear.LBParam SfSunStepDeg=0" "--skip-build --skip-content" ;;
  sline)
    DK='NgSunLux=0.25:NgSkyInt=0.45:NgGradK=0.25:NgCSeaLitK=0.12:NgCSeaShadeK=0.12'
    # B14 = 朝・発光の補いを切る（SfEmisComp=0 = 朝の 1 組と同じ発光の尺）= 補いの効きを同じランで見る
    bash "$HERE/cap.sh" "$NAME" "${SEC:-495}" "${FRS:-ngB:hS:topC:ngC:arcS}" \
      "xgear.CCKitMark ZONE||xgear.CCKitMark MARK||xgear.CCKitMark GLOW_A||xgear.CCKitMark GLOW_B||xgear.CCKitMark GLOW_W||xgear.CCNightT 300||xgear.CCNightT 300|xgear.LBParam $DK||$(T 0)||$(T 45)||$(T 180)||$(T 135)||$(T 240)||$(T 300)||$(T 0)|xgear.LBParam SfEmisComp=0" "--skip-build --skip-content" ;;
  smir)
    bash "$HERE/cap.sh" "$NAME" "${SEC:-150}" "${FRS:-topC}" "$(T 0)||$(T 180)||$(T 300)||xgear.CCMorning 1||xgear.CCNightT 300" "--skip-build --skip-content" ;;
  shold)
    # 流れている間の重さの名指し: どの部品への書き込みが重いか（xgear.CCSkyHold = 止める部品のビット）。B1 止めた昼 / B2 流す / B3〜B10 流す + 1 つだけ止める / B11 流す + 全部止める（255）
    F="$(T 100)|xgear.CCSkyRate 1"
    bash "$HERE/cap.sh" "$NAME" "${SEC:-330}" "${FRS:-va:cw:geW}" "$(T 100)||$F||$F|xgear.CCSkyHold 1||$F|xgear.CCSkyHold 2||$F|xgear.CCSkyHold 4||$F|xgear.CCSkyHold 8||$F|xgear.CCSkyHold 16||$F|xgear.CCSkyHold 32||$F|xgear.CCSkyHold 64||$F|xgear.CCSkyHold 128||$F|xgear.CCSkyHold 255" "--skip-build --skip-content" ;;
  *) echo "組 = sms / sline / smir / shold"; exit 9 ;;
esac
