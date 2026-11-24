#!/usr/bin/env bash
# CC の入口の設定の画面の「保存 → 次の起動で当たる」（2026-11-24・Ric の指示 9 の設定の画面）。1 段 = 1 ジョブ（前景で待つ）。
#   引数 1 = t1（台本で 2 → 照準の感度 + を実クリック → Esc = 保存）/ t2（同じファイルで新しい起動 = 当たるか）
#   🔴 Ric の設定ファイル（Saved/XGearSettings.txt）は使わない = 試しのファイル C:/xgear_tools/meas/settings_front.txt（t1 の前に消す）
#   読む（道具は無い = grep）: t1 のログに「[CC-FLOW] 設定: 照準の感度 ×1.00 → ×1.10」と「設定を出た = 保存した（保存のファイルへ）」・試しのファイルに aimSens=0.1760 /
#     t2 のログの「[CC-SETTINGS] 盤面へ着いた: … 保存 = 照準 0.1760 … 効いている値 = 照準 0.1760」/ Ric の Saved/XGearSettings.txt の sha1 が前後で同じ（2026-11-25 の 2 本 = REPORT_beta_cconly.md 追補 G）
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
K="$1"; F="C:/xgear_tools/meas/settings_front.txt"; O="/c/xgear_tools/board/settings_front_${K}"
mkdir -p /c/xgear_tools/meas; rm -f "$O.done"
export MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc
if [ "$K" = "t1" ]; then
  rm -f "$F"
  py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --skip-pull --lookdev --kill --shell --lookdev-sec 20 --shots 2 --force-attack 0 \
    --settings-file "$F" --exec-extra "xgear.CCFlowRig 2, xgear.CCFlowRigSet 1" > "$O.txt" 2>&1
else
  py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --skip-pull --lookdev --kill --shell --lookdev-sec 12 --shots 2 --force-attack 0 \
    --settings-file "$F" > "$O.txt" 2>&1
fi
rc=$?
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$O.log"
[ -f "$F" ] && cp "$F" "${O}_file.txt"
echo "rc=$rc $(date +%H:%M:%S)" > "$O.done"
