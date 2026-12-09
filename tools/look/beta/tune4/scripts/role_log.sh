#!/usr/bin/env bash
# tune4 監査 i の再現と確かめ（ログだけ・録音なし・1 本 = 1 ジョブ）。引数 1 = 札 / 2 = 台本（xgear.CCRoleScriptFile）/ 3 = 走らせる秒 / 4 = 足す命令（後ろに足す = 前の値を上書き）
#   role_rec.sh と同じ命令から録音（xgear.CCSfxRec）だけを外した形。🔴 前のランは消さない（札ごとの新しいフォルダ・始まりの印より新しいログだけ写す = Ric 2026-12-08）
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
T="$1"; SC="$2"; SEC="${3:-120}"; ADD="${4:-}"
O="/c/xgear_tools/tune4/role_$T"
mkdir -p "$O"; rm -f "$O.done"; touch "$O/.start"
EX="xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCMatchSec 900, xgear.CCEndgameSec 800, xgear.CCBots 0, xgear.CCSfxAmb 0, xgear.CCSfxAmbV2 0, xgear.CCVoice 0, xgear.CCKillTpl 0, xgear.CCMatchCue 0, xgear.CCSoundLog 1, xgear.CCRoleScriptFile $SC, DisableAllScreenMessages${ADD:+, $ADD}"
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --skip-pull --lookdev --kill --lookdev-sec "$SEC" --shots 0 --force-attack 0 --exec-extra "$EX" > "$O/ready.txt" 2>&1
rc=$?
L=/c/UE/XGear5/Saved/Logs/XGear5.log
if [ "$L" -nt "$O/.start" ]; then cp "$L" "$O/ue.log"; else echo "🔴 ログが始まりの印より古い（UE が起きていない）" > "$O/ue.log"; fi
echo "rc=$rc $(date +%H:%M:%S)" > "$O.done"
