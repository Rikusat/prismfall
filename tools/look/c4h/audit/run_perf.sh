#!/usr/bin/env bash
# C-4H 段 4: 性能の統制ラン（tools/look/lc1/run_perf.sh の写し・保存先を引数に）。盤面 B・HUD なし・坂の周回 10 機 180 秒（xgear.CCRig 10）・
#   同じ引数・違いは exec-extra の 1 か所だけ。🔴 1 本 = 1 ジョブ（鎖にしない）。
#   引数 1 = 札 / 引数 2 = 足す cvar（, 区切り・空 = 既定）/ 引数 3 = 保存先 dir
set -u
REPO="/c/Users/佐藤　陸/prismfall/prismfall"
S="${3:?保存先 dir}"
mkdir -p "$S"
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
