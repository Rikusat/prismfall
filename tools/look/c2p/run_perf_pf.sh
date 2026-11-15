#!/usr/bin/env bash
# L-C 段 B: PRISMFALL（F-2 の本試合・自動操縦・HUD あり = 製品の条件）の性能の統制ラン。240 秒・違いは exec-extra の 1 か所だけ。🔴 1 本 = 1 ジョブ
#   引数 1 = 札 / 引数 2 = 足す cvar（, 区切り・空 = 既定）/ 引数 3 = 秒（既定 240）
set -u
REPO="/c/Users/佐藤　陸/prismfall/prismfall"
S="/c/Users/佐藤　陸/AppData/Local/Temp/claude/dc90ace8c32ba409/9275d9ef-9828-4311-8e27-9ea194115cc7/scratchpad/c2p"
cd "$REPO" || exit 9
tag="pfperf_$1"
add="${2:-}"
sec="${3:-240}"
rm -f "$S/${tag}.done"
echo "$add" > "$S/${tag}_exec.txt"
if [ -n "$add" ]; then
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field f2 --map /Game/XGear/Maps/XGear_F2 --skip-content --skip-build --nomenu \
  --lookdev --kill --lookdev-sec "$sec" --shots 2 --force-attack 0 --exec-extra "$add" > "$S/${tag}_ready.txt" 2>&1
else
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field f2 --map /Game/XGear/Maps/XGear_F2 --skip-content --skip-build --nomenu \
  --lookdev --kill --lookdev-sec "$sec" --shots 2 --force-attack 0 > "$S/${tag}_ready.txt" 2>&1
fi
rc=$?
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$S/${tag}.log" 2>/dev/null
echo "[PERF] ${tag} exit=$rc PERFW=$(grep -a -c '\[PERFW\]' "$S/${tag}.log") $(date +%H:%M:%S)" | tee "$S/${tag}.done"
