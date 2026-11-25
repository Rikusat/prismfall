#!/usr/bin/env bash
# 導線の画面（タイトル・試合の用意・設定・ロール選択・リザルト）も撮る 1 本 = 1 ジョブ（Ric 2026-11-25 の 4・7 = 前と後の並べ・はみ出しの監査）。鎖にしない。
#   台本 = 導線のゲートと同じ実キー（xgear.CCFlowRig 2・設定も通る）+ 撮る口 9（前と後 v_* + 監査 au_*）+ xgear.CCShotMenus 31（5 つの画面で 1 回ずつ・時間を止める）
#   引数 1 = 札（出力 C:/xgear_tools/ui/<札>/）/ 2 = 追加の命令（任意・カンマ区切り。負け = xgear.CCFlowRigBot 1 / 勝ち = xgear.CCBotLevelA 2, xgear.CCBotLevelB 0）/ 3 = 走らせる秒（既定 200）
#   🔴 撮るのも UE のジョブ = 前景で 1 本ずつ（CLAUDE.md §8）
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
T="$1"; X="${2:-}"; SEC="${3:-200}"
O="/c/xgear_tools/ui/$T"
mkdir -p "$O"
rm -f /c/UE/XGear5/Saved/Screenshots/XGearAuto/*.png "/c/xgear_tools/ui/$T.done"
EX="xgear.CCFlowRig 2, xgear.CCFlowRigSet 1, xgear.CCMatchSec 40, xgear.CCEndgameSec 25, xgear.CCShotPair 9, xgear.CCShotMenus 31, DisableAllScreenMessages"
[ -n "$X" ] && EX="$EX, $X"
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --skip-pull --lookdev --kill --shell \
  --lookdev-sec "$SEC" --shots 2 --force-attack 0 --exec-extra "$EX" > "$O/ready.txt" 2>&1
rc=$?
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$O/ue.log"
cp /c/UE/XGear5/Saved/Screenshots/XGearAuto/*.png "$O/" 2>/dev/null
case "$X" in *CCHudAuditBad*) for f in "$O"/au_*.png; do [ -e "$f" ] && mv "$f" "$O/NEG_$(basename "$f")"; done ;; esac
echo "rc=$rc $(date +%H:%M:%S) 枚 $(ls "$O"/*.png 2>/dev/null | wc -l)" > "/c/xgear_tools/ui/$T.done"
