#!/usr/bin/env bash
# 段 2: 撮る場面（台本 40〜52）を 1 本だけ回して、枚を C:/xgear_tools/tune1/cap/<名前>/ へ写す（1 本 = 1 ジョブ）
#   引数 1 = 名前 / 2 = 台本の番号 / 3 = 人の役（0〜4）/ 4 = 撮る時刻（試合の秒・; 区切り）/ 5 = 足す命令（例 "xgear.CCFxTune 0"・空でもよい）
#   撮る時刻は 試合の秒 + 11.2（起動から試合の始まりまで = 測った値）で xgear.ShotSec へ渡す
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
N="$1"; TEST="$2"; ROLE="$3"; TS="$4"; EX="$5"
# 速い場面は台本が時間を 1/4 にする（XGearCCRules.cpp の台本 40〜52 と同じ表）= 試合の秒 → 実の秒
CONV='import sys
W = {43: (11.9, 13.0), 44: (4.95, 6.6), 45: (6.8, 7.8), 46: (6.8, 7.8), 47: (4.9, 5.6), 51: (4.95, 6.2), 52: (4.95, 6.2)}
a, b = W.get(int(sys.argv[2]), (1e9, 1e9))
def real(t):
    return t if t <= a else (a + (min(t, b) - a) * 4.0 + max(t - b, 0.0))
ts = [real(float(x)) + 11.2 for x in sys.argv[1].split(";")]
print(";".join("%.2f" % x for x in ts) if sys.argv[3] == "s" else int(max(ts) + 4))'
SH=$(py -3 -c "$CONV" "$TS" "$TEST" s)
LAST=$(py -3 -c "$CONV" "$TS" "$TEST" l)
rm -f /c/UE/XGear5/Saved/Screenshots/XGearAuto/shot_*.png
SHOTS="$SH" bash tools/look/cc_final/run_meas.sh "cap_$N" "$LAST" "xgear.CCMatch 1, xgear.CCRuleTest $TEST, xgear.CCPreSec 4, xgear.CCRole $ROLE${EX:+, $EX}" > /dev/null 2>&1
O="/c/xgear_tools/tune1/cap/$N"; rm -rf "$O"; mkdir -p "$O"
cp /c/UE/XGear5/Saved/Screenshots/XGearAuto/shot_*.png "$O/" 2>/dev/null
grep -a "台本 $TEST\|CC-TUNEFX" "/c/xgear_tools/meas/cap_$N.log" | cut -c60-400 > "$O/_log.txt"
echo "枚 $(ls "$O"/*.png 2>/dev/null | wc -l)" >> "$O/_log.txt"
# 枚ごとの試合の秒（ログの時刻から = 起動の速さで 1 秒ほど動く）
py -3 -X utf8 - "$N" "$TEST" <<'PYEOF' >> "$O/_log.txt"
import sys, re, datetime
n, test = sys.argv[1], sys.argv[2]
t0 = None; shots = []
for ln in open("C:/xgear_tools/meas/cap_%s.log" % n, encoding="utf-8", errors="replace"):
    m = re.match(r"\[(\d+)\.(\d+)\.(\d+)-(\d+)\.(\d+)\.(\d+):(\d+)\]", ln)
    if not m:
        continue
    ts = int(m.group(4)) * 3600 + int(m.group(5)) * 60 + int(m.group(6)) + int(m.group(7)) / 1000.0
    k = re.search(r"t=([0-9.]+) 台本 %s" % test, ln)
    if k and t0 is None:
        t0 = ts - float(k.group(1))
    k = re.search(r"\[SHOT\] t=([0-9.]+)s", ln)
    if k:
        shots.append(ts)
if t0 is not None:
    print("枚の試合の秒: " + " ".join("%.2f" % (s - t0) for s in shots))
PYEOF
