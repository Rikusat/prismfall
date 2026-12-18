#!/usr/bin/env bash
# PKG1: 製品の版（Shipping）をクックして梱包する（ハローベイスンだけ = tools/ue/pkg_config.py --cc-only の設定のまま）。1 本 = 1 ジョブ。
#   使い方: pkg_ship.sh <札> [<出す所 = 既定 C:\xgear_tools\pkg1\stage>]
#     環境の変数 XGEAR_PROBE = 1（測る版 = 計器 -XGearProbe / -XGearExec 入り）/ 0 か無し（配る版 = 計器なし）→ UBT へ -ProjectDefine:XGEAR_WITH_PROBE=1 を渡す（引数が変わると UBT は作り直す・XGearCCProbe.h）
#     環境の変数 PKG_GUARD_ONLY = 1 → 守りだけ通して UAT を起こさずに終わる（守りの陰性対照・空走り用）
#   ログ = C:/xgear_tools/pkg1/pkg_<札>.log（Saved/Cooked はプロジェクトの下に残る = 前の焼いた物は上書きされる）
#   🔴 2026-12-18 の失敗: LOAD1 の台本を sed で写した時に出す所が書き換わっておらず、新しい梱包が C:\xgear_tools\load1\stage（消さない物）へ出た
#      （REPORT_pkg1.md §6）。→ 出す所は変数 1 つ（UAT に渡す字そのもの）・起こす前に tools/ue/pkg_guard.py が道を正して「消さない置き場」と比べる。
T="${1:-k1}"
# 🔴 監査 pkg1b（問い b）: 測る版と配る版を同じ置き場へ出さない = 既定の出す所を旗で分ける（測る版 = stage / 配る版 = stage_dist）
if [ "${XGEAR_PROBE:-0}" = "1" ]; then DEF='C:\xgear_tools\pkg1\stage'; else DEF='C:\xgear_tools\pkg1\stage_dist'; fi
STAGE="${2:-$DEF}"
LOG="/c/xgear_tools/hud4j/pkg_$T.log"
REPO="/c/Users/佐藤　陸/prismfall/prismfall"
if [ -e "$LOG" ]; then echo "🔴 札 $T のログが在る = 別の札で（前の記録を上書きしない）"; exit 8; fi
echo "出す所 = $STAGE ｜ XGEAR_PROBE=${XGEAR_PROBE:-（無し = 0）}" > "$LOG"
py -3 -X utf8 "$REPO/tools/ue/pkg_guard.py" "$STAGE" >> "$LOG" 2>&1 || { echo "rc=6 守りが断った = UAT は起こしていない" >> "$LOG"; exit 6; }
if [ "${PKG_GUARD_ONLY:-0}" = "1" ]; then echo "rc=0 PKG_GUARD_ONLY = 守りだけ（UAT は起こしていない）" >> "$LOG"; exit 0; fi
if tasklist 2>/dev/null | grep -qi "UnrealEditor\|XGear5"; then echo "🔴 UnrealEditor か XGear5 が動いている" >> "$LOG"; exit 7; fi
UBTA=""; if [ "${XGEAR_PROBE:-0}" = "1" ]; then UBTA=" -ubtargs=-ProjectDefine:XGEAR_WITH_PROBE=1"; fi
cd "/c/Program Files/Epic Games/UE_5.7/Engine/Build/BatchFiles" || exit 9
t0=$(date +%s)
MSYS_NO_PATHCONV=1 cmd /c ".\\RunUAT.bat BuildCookRun -project=C:\\UE\\XGear5\\XGear5.uproject -noP4 -platform=Win64 -clientconfig=Shipping -build -cook -stage -pak -stagingdirectory=$STAGE -nocompileeditor -utf8output -unattended$UBTA" >> "$LOG" 2>&1
rc=$?
echo "rc=$rc $(( $(date +%s) - t0 )) 秒 $(date +%H:%M:%S)" >> "$LOG"
exit $rc
