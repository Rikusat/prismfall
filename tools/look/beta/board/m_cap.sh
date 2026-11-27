#!/usr/bin/env bash
# β 朝の 1 組（Ric 2026-11-27・docs/80 §13.22・docs/83 §13.17）の框を撮る = p_cap.sh と同じ作り（1 本 = 1 ジョブ・HUD なし・同じランの中で状態を切り替える）。
#   引数 1 = 組 / 2 = 名前（C:/xgear_tools/board/<名前>）
#   組: mdef = 既定の見え（A 夕暮れ / B1 夜に固定 / B2 夜に固定〔揺れの床〕/ A2 夕暮れ〔揺れの床〕）= ビルドの前と後で同じ命令 = 既定が変わっていない事を画素で見る
#       mtog = 朝の口の入り切り（A 夕暮れ / B1 朝 / B2 夕暮れ〔切った後〕/ B3 夜に固定 / B4 夜に固定 + 朝〔朝が勝つ〕/ B5 夜に固定〔切った後〕/ A2 夕暮れ）
#       mboot = 起動から朝（PRE に xgear.CCMorning 1）→ A で切る + 朝どうしの揺れの床 + 見えの全状態の書き出し（下の枝の注）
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
    # 起動から朝（PRE）→ A で切る。B1 夕暮れ + 書き出し / B2 朝 + 書き出し / B3 朝〔すぐ後 = 朝どうしの揺れの床〕/ B4 夜に固定 + 書き出し / B5 夜に固定 + 朝 / B6 朝〔B5 のすぐ後 = 夜の値が残っていないか〕/ A2 夕暮れ
    #   書き出し = Saved/XGearAuto/cclook_rig_*.txt → 名前の置き場へ写す
    export AX="$BASE|xgear.CCMorning 0"
    rm -f /c/UE/XGear5/Saved/XGearAuto/cclook_rig_*.txt
    PRE="xgear.CCMorning 1" bash "$HERE/cap.sh" "$NAME" "${SEC:-1060}" "${FRS:-va:vb:vd:xcc:xas:cw:geW:gwW:brC:mrP:mr13}" "xgear.CCLookDump rig_dusk||xgear.CCMorning 1|xgear.CCLookDump rig_morning||xgear.CCMorning 1||xgear.CCNightT 300|xgear.CCLookDump rig_night||xgear.CCNightT 300|xgear.CCMorning 1||xgear.CCMorning 1" "--skip-build --skip-content"
    mkdir -p "/c/xgear_tools/board/$NAME" && cp /c/UE/XGear5/Saved/XGearAuto/cclook_rig_*.txt "/c/xgear_tools/board/$NAME/" 2>/dev/null ;;
  mcloud)
    # 朝の重さの帰属（[CC-FRAMEMS]）: A 夕暮れ / B1 朝 / B2 朝・空の雲だけ隠す（xgear.CCKitAtmos 1）/ B3 夕暮れ・空の雲だけ出す（xgear.CCKitAtmos 3）/ A2 夕暮れ
    export AX="$BASE|xgear.CCMorning 0|xgear.CCKitAtmos -1"
    bash "$HERE/cap.sh" "$NAME" "${SEC:-330}" "${FRS:-va:cw:geW:mrP:mr13:xcc}" "xgear.CCMorning 1||xgear.CCMorning 1|xgear.CCKitAtmos 1||xgear.CCKitAtmos 3" "--skip-build --skip-content" ;;
  *) echo "組 = mdef / mtog / mboot / mcloud"; exit 9 ;;
esac
