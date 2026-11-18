#!/usr/bin/env bash
# C-4H 段 6: 落とし口の入り方の行列（段 17）だけを盤面 B で 1 本（1 本 = 1 ジョブ）。引数 1 = 名前・2 = 足す cvar（カンマ区切り・空可）
S="${C4H6_SCRATCH:-/c/Users/佐藤　陸/AppData/Local/Temp/claude/dc90ace8c32ba409/cebf44ba-f6a7-4338-8ab7-488360037569/scratchpad/c4h6}"
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
name="$1"; extra="${2:-}"
X="xgear.CCHud 0, xgear.CCRig 17"
[ -n "$extra" ] && X="xgear.CCHud 0, $extra, xgear.CCRig 17"
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --lookdev --kill --skip-pull \
  --lookdev-sec 660 --shots 1 --force-attack 0 --exec-extra "$X" > "$S/${name}.txt" 2>&1
rc=$?
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$S/${name}.log"
echo "rc=$rc $(date +%H:%M) $(grep -a -o -E '判定 \S+ 落とし口の入り方 [0-9]+ / [0-9]+' "$S/${name}.log" | tail -1)"
