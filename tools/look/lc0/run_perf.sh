#!/usr/bin/env bash
# L-B 段 0: 性能の統制ラン（盤面 B・ハーネス OFF・同じ引数・違いは exec-extra の 1 か所だけ・坂の周回 10 機 180 秒・框の撮影なし・HUD なし）。🔴 1 本 = 1 ジョブ
#   引数 1 = 札 / 引数 2 = 足す cvar（, 区切り・空 = 既定）
set -u
REPO="/c/Users/佐藤　陸/prismfall/prismfall"
S="/c/Users/佐藤　陸/AppData/Local/Temp/claude/dc90ace8c32ba409/9275d9ef-9828-4311-8e27-9ea194115cc7/scratchpad/lc0"
cd "$REPO" || exit 9
tag="perf_$1"
add="${2:-}"
rm -f "$S/${tag}.done"
EXTRA="xgear.CCHud 0, xgear.CCRig 10"
if [ -n "$add" ]; then EXTRA="$EXTRA, $add"; fi
echo "$EXTRA" > "$S/${tag}_exec.txt"
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build \
  --lookdev --kill --lookdev-sec 240 --shots 2 --force-attack 0 --exec-extra "$EXTRA" > "$S/${tag}_ready.txt" 2>&1
rc=$?
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$S/${tag}.log" 2>/dev/null
echo "[PERF] ${tag} exit=$rc PERFW=$(grep -a -c '\[PERFW\]' "$S/${tag}.log") $(date +%H:%M:%S)" | tee "$S/${tag}.done"
