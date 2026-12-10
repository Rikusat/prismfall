#!/usr/bin/env bash
# 試合中の HUD の部品（Ric 2026-12-10）: 台本の枚（xgear.CCVfxDo png:<名前>）を撮る（1 本 = 1 ジョブ）。引数 1 = 札 / 2 = 台本（xgear.CCRoleScriptFile）/ 3 = 走らせる秒 / 4 = 足す命令
#   bot なし（リグの敵 1・味方 1）・アイドリング前進を切る・声と合図を切る。HUD は既定のまま（描く）。
#   🔴 写すのは、この回の始まりの印より新しい hm_*.png・mk_*.png だけ（前の回の物・ほかの名前の物は触らない = Ric 2026-12-08）。写しの元 = scripts/rep_rec.sh
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
T="$1"; SC="$2"; SEC="${3:-40}"; ADD="${4:-}"
O="/c/xgear_tools/tune5/hud_$T"
mkdir -p "$O"; rm -f "$O.done"; touch "$O/.start"
EX="xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCMatchSec 900, xgear.CCEndgameSec 800, xgear.CCBots 0, xgear.CCIdleFwd 0, xgear.CCVoice 0, xgear.CCKillTpl 0, xgear.CCMatchCue 0, xgear.CCRoleScriptFile $SC, DisableAllScreenMessages${ADD:+, $ADD}"
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --skip-pull --lookdev --kill --lookdev-sec "$SEC" --shots 0 --force-attack 0 --exec-extra "$EX" > "$O/ready.txt" 2>&1
rc=$?
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$O/ue.log"
N=0
for f in $(find /c/UE/XGear5/Saved/Screenshots/XGearAuto -maxdepth 1 \( -name "hm_*.png" -o -name "mk_*.png" \) -newer "$O/.start" 2>/dev/null); do cp "$f" "$O/"; N=$((N + 1)); done
echo "rc=$rc $(date +%H:%M:%S) 枚 $N" > "$O.done"
