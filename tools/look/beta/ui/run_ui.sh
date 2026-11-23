#!/usr/bin/env bash
# β P2（UI）の枚を撮る 1 本 = 1 ジョブ（鎖にしない）。同じ瞬間を見え 0 / 1 / 2 / 3 と HUD なしで撮る（xgear.CCShotPair・a_ b_ p_ d_ n_ c_）。
#   引数 1 = 札（出力 C:/xgear_tools/ui/<札>/）/ 2 = 自機の役（0 アサルト・1 ディフェンダー・2 サポート・3 オペレーター・4 ジャマー）/ 3 = 追加の命令（任意・カンマ区切り）
#   自機は bot が操縦（xgear.CCBotPlayer 1）。試合 200 秒・終盤 120 秒から・40 秒ごとの枚 + 出来事の枚（撃たれた・倒した・状態・区画のスキル・撃っている）+ 区切り（開始・終盤・決着）
#   🔴 撮るのも UE のジョブ = 前景で 1 本ずつ（CLAUDE.md §8 動画の決まり 3）
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
T="$1"; R="${2:-0}"; X="${3:-}"
O="/c/xgear_tools/ui/$T"
mkdir -p "$O"
rm -f /c/UE/XGear5/Saved/Screenshots/XGearAuto/*.png "/c/xgear_tools/ui/$T.done"
EX="xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCBots 1, xgear.CCBotPlayer 1, xgear.CCRole $R, xgear.CCMatchSec 200, xgear.CCEndgameSec 120, xgear.CCShotPair 1, xgear.CCShotEvent 1, xgear.CCShotEvery 40"
[ -n "$X" ] && EX="$EX, $X"
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --lookdev --kill \
  --lookdev-sec 300 --shots 30 --force-attack 0 --exec-extra "$EX" > "$O/ready.txt" 2>&1
rc=$?
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$O/ue.log"
cp /c/UE/XGear5/Saved/Screenshots/XGearAuto/*.png "$O/" 2>/dev/null
echo "rc=$rc $(date +%H:%M:%S) 枚 $(ls "$O"/*.png 2>/dev/null | wc -l)" > "/c/xgear_tools/ui/$T.done"
