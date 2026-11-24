#!/usr/bin/env bash
# docs/78 §5t の重さ = 同じランの A-B-A（CLAUDE.md §8 軽さの方針）。1 本 = 1 ジョブ（鎖にしない・前景で待つ）。
#   xgear.CCHudSeqVar xgear.CC5t + xgear.CCHudSeq <順> = 30 秒ごとに §5t の切り替えを 15（全部入り）/ 0（b272 と同じ）で替える。
#   段ごとの平均 = [CC-HUD-SEQ-MS]（段の頭の 3 秒は捨てる）→ tools/look/beta/ui/hud_seq_ms.py で読む。順を逆にした 2 本で試合の流れを打ち消す。
#   盤面 B（XGear_CCK_HaloB）・bot 8 機（自機も bot が操縦）・枚は撮らない（スクショが床に写る = 計器が自分を測る）。
#   引数 1 = 札（出力 C:/xgear_tools/s5t/perf_<札>/）/ 2 = 順（既定 15:0:15:0:15:0:15:0:15）
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
T="$1"; Q="${2:-15:0:15:0:15:0:15:0:15}"
O="/c/xgear_tools/s5t/perf_$T"
mkdir -p "$O"
rm -f "/c/xgear_tools/board/perf5t_$T.done"
EX="xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCBots 1, xgear.CCBotPlayer 1, xgear.CCRole 4, xgear.CCMatchSec 300, xgear.CCEndgameSec 180, xgear.CCHudSeqVar xgear.CC5t, xgear.CCHudSeq $Q, xgear.CCHudSeqSec 30, DisableAllScreenMessages"
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --lookdev --kill \
  --lookdev-sec 340 --shots 0 --force-attack 0 --exec-extra "$EX" > "$O/ready.txt" 2>&1
rc=$?
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$O/ue.log"
echo "rc=$rc $(date +%H:%M:%S) 段 $(grep -a -c 'CC-HUD-SEQ-MS' "$O/ue.log")" > "/c/xgear_tools/board/perf5t_$T.done"
