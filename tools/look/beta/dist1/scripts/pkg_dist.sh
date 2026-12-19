#!/usr/bin/env bash
# DIST1 手順 3f: 配る版（旗 XGEAR_WITH_PROBE なし = 計器なし）を丸ごとの梱包（BuildCookRun = 建てる・焼く・並べる・pak）で通す。1 本 = 1 ジョブ。
#   PKG1 の tools/look/beta/pkg1/scripts/pkg_ship.sh の写し（出す所 = 変数 1 つ・起こす前に tools/ue/pkg_guard.py が「消さない置き場」と比べる）。
#   使い方: pkg_dist.sh <札> [<出す所 = 既定 C:\xgear_tools\dist1\stage_dist>]
#   ログ = C:/xgear_tools/dist1/pkg_<札>.log
T="${1:-d1}"
STAGE="${2:-C:\\xgear_tools\\dist1\\stage_dist}"
LOG="/c/xgear_tools/dist1/pkg_$T.log"
REPO="/c/Users/佐藤　陸/prismfall/prismfall"
if [ -e "$LOG" ]; then echo "🔴 札 $T のログが在る = 別の札で（前の記録を上書きしない）"; exit 8; fi
echo "出す所 = $STAGE ｜ 配る版（旗なし）" > "$LOG"
py -3 -X utf8 "$REPO/tools/ue/pkg_guard.py" "$STAGE" >> "$LOG" 2>&1 || { echo "rc=6 守りが断った = UAT は起こしていない" >> "$LOG"; exit 6; }
if tasklist 2>/dev/null | grep -qi "UnrealEditor\|XGear5"; then echo "🔴 UnrealEditor か XGear5 が動いている" >> "$LOG"; exit 7; fi
cd "/c/Program Files/Epic Games/UE_5.7/Engine/Build/BatchFiles" || exit 9
t0=$(date +%s)
MSYS_NO_PATHCONV=1 cmd /c ".\\RunUAT.bat BuildCookRun -project=C:\\UE\\XGear5\\XGear5.uproject -noP4 -platform=Win64 -clientconfig=Shipping -build -cook -stage -pak -stagingdirectory=$STAGE -nocompileeditor -utf8output -unattended" >> "$LOG" 2>&1
rc=$?
echo "rc=$rc $(( $(date +%s) - t0 )) 秒 $(date +%H:%M:%S)" >> "$LOG"
exit $rc
