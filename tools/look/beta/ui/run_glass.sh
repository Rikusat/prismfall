#!/usr/bin/env bash
# β P2（Ric 2026-11-24・docs/78 §5u）の枚を撮る 1 本 = 1 ジョブ（鎖にしない）。同じ瞬間を 見え 3（前）・見え 4 の書体の組 1 / 2 / 3・見え 4 のぼかし無し で撮る
#   （xgear.CCShotPair 3 = n_ g1_ g2_ g3_ gx_）。引数 1 = 札（出力 C:/xgear_tools/ui/<札>/）/ 2 = 自機の役（0〜4）/ 3 = 追加の命令（任意・カンマ区切り）
#   自機は bot が操縦（xgear.CCBotPlayer 1）。試合 200 秒・終盤 120 秒から・40 秒ごとの枚 + 出来事の枚 + 区切り（開始・終盤・決着）
#   🔴 撮るのも UE のジョブ = 前景で 1 本ずつ（CLAUDE.md §8 動画の決まり 3）
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
SEC="${5:-300}"   # 5 = UE を走らせる秒（既定 300。監査の短いラン = 110 と xgear.CCMatchSec を追加の命令で）
T="$1"; R="${2:-0}"; X="${3:-}"; M="${4:-3}"   # 4 = 撮る口（3 = 書体の比べ / 4 = 批評の枚 n_ g_ f_ c_ / 5 = 動画の枚 n_ g_）
O="/c/xgear_tools/ui/$T"
mkdir -p "$O"
rm -f /c/UE/XGear5/Saved/Screenshots/XGearAuto/*.png "/c/xgear_tools/ui/$T.done"
EX="xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCBots 1, xgear.CCBotPlayer 1, xgear.CCRole $R, xgear.CCMatchSec 200, xgear.CCEndgameSec 120, xgear.CCShotPair $M, xgear.CCShotEvent 1, xgear.CCShotEvery 40, DisableAllScreenMessages"   # p267: エディタの画面の知らせ（Preparing Shaders ほか）を枚に写さない
[ -n "$X" ] && EX="$EX, $X"
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --lookdev --kill \
  --lookdev-sec "$SEC" --shots 30 --force-attack 0 --exec-extra "$EX" > "$O/ready.txt" 2>&1
rc=$?
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$O/ue.log"
cp /c/UE/XGear5/Saved/Screenshots/XGearAuto/*.png "$O/" 2>/dev/null
# 🔴 陰性対照のラン（追加の命令に xgear.CCHudAuditBad が在る）= 枚の名前の頭に NEG_ を付ける（置き場から出しても陽性の枚と見分けられる = 監査役 2026-11-25）
case "$X" in *CCHudAuditBad*) for f in "$O"/au_*.png; do [ -e "$f" ] && mv "$f" "$O/NEG_$(basename "$f")"; done ;; esac
echo "rc=$rc $(date +%H:%M:%S) 枚 $(ls "$O"/*.png 2>/dev/null | wc -l)" > "/c/xgear_tools/ui/$T.done"
