#!/usr/bin/env bash
# tune4 の 2 つ目の追記（docs/78 §5z-26）: ロール別の音の録音の確かめ（1 本 = 1 ジョブ）。引数 1 = 札 / 2 = 台本（xgear.CCRoleScriptFile）/ 3 = 録る秒 / 4 = 足す命令
#   bot なし・環境の音・声・撃破の型を切る・当て先でない音は台本の 1 行目が 0 にする（xgear.CCSfxP）= 口 2 の区間が無音かを録音で見る
#   🔴 前の録音は消さない（始まりの印より新しい物だけ写す = Ric 2026-12-08）
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
T="$1"; SC="$2"; SEC="${3:-210}"; ADD="${4:-}"
O="/c/xgear_tools/tune4/role_$T"
mkdir -p "$O"; rm -f "$O.done"; touch "$O/.start"
EX="xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCMatchSec 900, xgear.CCEndgameSec 800, xgear.CCBots 0, xgear.CCSfxAmb 0, xgear.CCSfxAmbV2 0, xgear.CCVoice 0, xgear.CCKillTpl 0, xgear.CCMatchCue 0, xgear.CCSoundLog 1, xgear.CCSfxRec $SEC, xgear.CCRoleScriptFile $SC, DisableAllScreenMessages${ADD:+, $ADD}"
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --skip-pull --lookdev --kill --lookdev-sec $((SEC + 45)) --shots 0 --force-attack 0 --exec-extra "$EX" > "$O/ready.txt" 2>&1
rc=$?
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$O/ue.log"
NEW=$(find /c/UE/XGear5/Saved/XGearAuto -name "sfx_rec_*.wav" -newer "$O/.start" | sort | tail -1); [ -n "$NEW" ] && cp "$NEW" "$O/rec.wav"
echo "rc=$rc $(date +%H:%M:%S) rec $(ls "$O"/rec.wav 2>/dev/null | wc -l)" > "$O.done"
