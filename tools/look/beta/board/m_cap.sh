#!/usr/bin/env bash
# β 朝の 1 組（Ric 2026-11-27・docs/80 §13.22・docs/83 §13.17）の框を撮る = p_cap.sh と同じ作り（1 本 = 1 ジョブ・HUD なし・同じランの中で状態を切り替える）。
#   引数 1 = 組 / 2 = 名前（C:/xgear_tools/board/<名前>）
#   組: mdef = 既定の見え（A 夕暮れ / B1 夜に固定 / B2 夜に固定〔揺れの床〕/ A2 夕暮れ〔揺れの床〕）= ビルドの前と後で同じ命令 = 既定が変わっていない事を画素で見る
#       mtog = 朝の口の入り切り（A 夕暮れ / B1 朝 / B2 夕暮れ〔切った後〕/ B3 夜に固定 / B4 夜に固定 + 朝〔朝が勝つ〕/ B5 夜に固定〔切った後〕/ A2 夕暮れ）
#       mboot = 起動から朝（PRE に xgear.CCMorning 1）→ A で切る: A 夕暮れ〔起動から朝を切った後〕/ B1 朝 / B2 夜に固定 / A2 夕暮れ
set -u
GRP="$1"; NAME="$2"
HERE="$(cd "$(dirname "$0")" && pwd)"
BASE='xgear.CCRidgeHide 1|xgear.CCMesaFar 1'
LF='lfU/aerial/173.7/-121.6/2.6/145/30/80'
OLD='brC/aerial/215/-40/25/233/-12/65'
# 朝の参照のカメラ（P15_1 = 島の全景・1-3 の終わり = 結晶の寄り）を框にも置く: mrP / mr13
MR='mrP/aerial/-276/-329/83/50/-7.8/42~mr13/aerial/23/-152/6/75.4/2.9/40'
export XF_MORE="$LF~$OLD~$MR${XTRA:+~$XTRA}"
FR="${FRS:-v3R:va:vb:vd:vdR:ve:vf:xcc:xcp:xas:cw:baW:bbW:geW:gwW:isW:brC:lfU}"
case "$GRP" in
  mdef)
    export AX="$BASE"
    bash "$HERE/cap.sh" "$NAME" "${SEC:-840}" "$FR" "xgear.CCNightT 300||xgear.CCNightT 300" "--skip-build --skip-content" ;;
  mtog)
    export AX="$BASE|xgear.CCMorning 0"
    bash "$HERE/cap.sh" "$NAME" "${SEC:-900}" "${FRS:-va:vb:vd:xcc:xas:cw:geW:gwW:brC:mrP:mr13}" "xgear.CCMorning 1||xgear.CCMorning 0||xgear.CCNightT 300||xgear.CCNightT 300|xgear.CCMorning 1||xgear.CCNightT 300|xgear.CCMorning 0" "--skip-build --skip-content" ;;
  mboot)
    export AX="$BASE|xgear.CCMorning 0"
    PRE="xgear.CCMorning 1" bash "$HERE/cap.sh" "$NAME" "${SEC:-560}" "${FRS:-va:vb:vd:xcc:xas:cw:geW:gwW:brC:mrP:mr13}" "xgear.CCMorning 1||xgear.CCNightT 300" "--skip-build --skip-content" ;;
  *) echo "組 = mdef / mtog / mboot"; exit 9 ;;
esac
