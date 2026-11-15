#!/usr/bin/env bash
# One job: run gate1.sh <mode> <i>, keep the UE log under scratch c2p/<keepdir>/run<i>.log, print the row and the stuck-bot window count.
set -u
D="$(cd "$(dirname "$0")" && pwd)"
S="/c/Users/佐藤　陸/AppData/Local/Temp/claude/dc90ace8c32ba409/9275d9ef-9828-4311-8e27-9ea194115cc7/scratchpad/c2p"
k="$1"; i="$2"; keep="$3"
mkdir -p "$S/$keep"
bash "$D/gate1.sh" "$k" "$i"
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$S/$keep/run$i.log" 2>/dev/null
case "$k" in
  mpf) grep "^run$i|" "$D/../../../data/gate_runs_match_pf.txt" | grep -o '最小 [0-9.]* fps（[^｜]*｜ 窓[^｜]*｜ 平均[^｜]*' | cut -c1-200 ;;
  pf)  grep "^run$i|" "$D/../../../data/gate_runs_c2p_pf.txt" | grep '❌\|未測定' | cut -c1-220 ;;
esac
echo "stuck windows: $(grep -ac '\[BOT-STUCK\]' "$S/$keep/run$i.log") | $(grep -a '\[BOT-STUCK\]' "$S/$keep/run$i.log" | grep -ao 'XGearPawn_[0-9]:' | sort | uniq -c | tr '\n' ' ')"
