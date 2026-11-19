#!/usr/bin/env bash
# 完成フェーズ: 測るランを 1 本（1 本 = 1 ジョブ）。引数 1 = 名前 / 2 = 秒 / 3 = 起動時のコマンド（カンマ区切り）/ 4 = マップ（省略 = 盤面 B）
#   ログの写し = C:/xgear_tools/meas/<名前>.log・終わりの印 = <名前>.done
set -u
REPO="/c/Users/佐藤　陸/prismfall/prismfall"
S="/c/xgear_tools/meas"; mkdir -p "$S"
NAME="$1"; SEC="$2"; EXTRA="$3"; MAP="${4:-/Game/XGear/Maps/XGear_CCK_HaloB}"
rm -f "$S/${NAME}.done"
cd "$REPO" || exit 9
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field cc --map "$MAP" --skip-content --skip-build --skip-pull \
  --lookdev --kill --lookdev-sec "$SEC" --shots "${SHOTS:-2}" --force-attack 0 --exec-extra "$EXTRA" > "$S/${NAME}_ready.txt" 2>&1
rc=$?
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$S/${NAME}.log" 2>/dev/null
echo "exit=$rc $(date +%H:%M:%S)" | tee "$S/${NAME}.done"
