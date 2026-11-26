#!/usr/bin/env bash
# β 橋と撮影: 本試合の中で部品の洗い出しを 35 秒ごとに 5 回（xgear.CCHudSeq の切り替えの口で xgear.CCPartCensus を 1 → 5）= 60 秒を過ぎた後（GC の後）と橋が倒れている最中の縞の材の数。1 本 = 1 ジョブ
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
T="$1"; O="/c/xgear_tools/board/mcen_$T"; mkdir -p "$O"; rm -f "$O.done" /c/UE/XGear5/Saved/XGearAuto/ccparts_*.txt
EX="xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCBots 1, xgear.CCBotPlayer 1, xgear.CCRole 1, xgear.CCMatchSec 300, xgear.CCEndgameSec 100, xgear.CCHudSeqVar xgear.CCPartCensus, xgear.CCHudSeq 1:2:3:4:5, xgear.CCHudSeqSec 35, DisableAllScreenMessages"
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --skip-pull --lookdev --kill \
  --lookdev-sec 185 --shots 0 --force-attack 0 --exec-extra "$EX" > "$O/ready.txt" 2>&1
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$O/ue.log"; cp /c/UE/XGear5/Saved/XGearAuto/ccparts_*.txt "$O/" 2>/dev/null
echo "rc=$? $(date +%H:%M:%S) $(ls "$O"/ccparts_*.txt 2>/dev/null | wc -l)" > "$O.done"
