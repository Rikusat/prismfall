#!/usr/bin/env bash
# PKG1: 製品の版（Shipping）をクックして梱包する（ハローベイスンだけ = tools/ue/pkg_config.py --cc-only の設定のまま）。1 本 = 1 ジョブ。
#   出す所 = C:/xgear_tools/pkg1/stage（Saved/Cooked はプロジェクトの下に残る）。引数 1 = 札（ログ = C:/xgear_tools/pkg1/pkg_<札>.log）
#   🔴 2026-12-18 の失敗: LOAD1 の台本を sed で写した時に出す所が書き換わっておらず、新しい梱包が C:\xgear_tools\load1\stage（消さない物）へ出た
#      （前の中身は固いリンクの写しから戻した = REPORT_pkg1.md §4）。→ 出す所を変数にして、起こす前に「load1 でない事」を確かめる。
T="${1:-k1}"
LOG="/c/xgear_tools/pkg1/pkg_$T.log"
STAGE='C:\xgear_tools\pkg1\stage'
case "$STAGE" in *load1*) echo "🔴 出す所が load1 = 起こさない: $STAGE" > "$LOG"; exit 6;; esac
if tasklist 2>/dev/null | grep -qi "UnrealEditor"; then echo "🔴 UnrealEditor が動いている" > "$LOG"; exit 7; fi
cd "/c/Program Files/Epic Games/UE_5.7/Engine/Build/BatchFiles" || exit 9
t0=$(date +%s)
echo "出す所 = $STAGE" > "$LOG"
MSYS_NO_PATHCONV=1 cmd /c ".\\RunUAT.bat BuildCookRun -project=C:\\UE\\XGear5\\XGear5.uproject -noP4 -platform=Win64 -clientconfig=Shipping -build -cook -stage -pak -stagingdirectory=$STAGE -nocompileeditor -utf8output -unattended" >> "$LOG" 2>&1
rc=$?
echo "rc=$rc $(( $(date +%s) - t0 )) 秒 $(date +%H:%M:%S)" >> "$LOG"
exit $rc
