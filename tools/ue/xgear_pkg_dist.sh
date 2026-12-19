#!/usr/bin/env bash
# xgear_pkg_dist.sh — 配る版（旗 XGEAR_WITH_PROBE なし = 計器なし）の丸ごとの梱包（BuildCookRun = 建てる・焼く・並べる・pak）。1 本 = 1 ジョブ。
#   RI1 段 1（Ric 2026-12-20・docs/100 §12.1・設計 tools/look/beta/ri1/DESIGN_ri1.md §1.2 の案 A）:
#     ① UAT に -nodebuginfo = デバッグの記号（.pdb）を置き場へ写さない
#     ② 建てた直後に、建てた所の .pdb を手元の控え C:\xgear_tools\symbols\<控えの名前>\ へ写す（次のビルドで上書きされる前に）
#     ③ 置き場に残った *.pdb と記号の一覧の字（Manifest_DebugFiles*.txt）が在れば、控えへ移す
#     ④ 最後の守り = 梱包の中身のゲート (a) の行 G（tools/net/xgear_pkg_check.py --want-probe 0）を、この台本の後に回す
#   🔴 まだ 1 度も回していない（RI1 段 1 では梱包しない）= -nodebuginfo で実際に 0 個になるかは、次の梱包で測る。
#   元 = tools/look/beta/dist1/scripts/pkg_dist.sh（DIST1 で通した形）。
#   使い方（包みから・1 回の呼び出しに 1 本）:
#     py -3 -X utf8 tools/xgear_job.py start <札> --dir <置き場> --stage-out <出す所> -- bash tools/ue/xgear_pkg_dist.sh <札> <控えの名前> <出す所> <ログの置き場>
#     例の控えの名前 = ri1_p1_<コミットの頭 8 字>（版_梱包の番号_コミット）
T="$1"; STAMP="$2"; STAGE="$3"; LD="$4"
REPO="/c/Users/佐藤　陸/prismfall/prismfall"
if [ -z "$T" ] || [ -z "$STAMP" ] || [ -z "$STAGE" ] || [ -z "$LD" ]; then echo "使い方: xgear_pkg_dist.sh <札> <控えの名前> <出す所> <ログの置き場>"; exit 2; fi
mkdir -p "$LD"
LOG="$LD/pkg_$T.log"
if [ -e "$LOG" ]; then echo "🔴 札 $T のログが在る = 別の札で（前の記録を上書きしない）"; exit 8; fi
echo "出す所 = $STAGE ｜ 配る版（旗なし）｜ 控え = $STAMP" > "$LOG"
cd "$REPO" || exit 9
py -3 -X utf8 tools/xgear_job.py gate "pkg_dist $T" --owner "$(cat /proc/$$/winpid)" >> "$LOG" 2>&1 || { echo "rc=6 包みの門が断った = UAT は起こしていない" >> "$LOG"; exit 6; }
py -3 -X utf8 tools/ue/pkg_guard.py "$STAGE" >> "$LOG" 2>&1 || { echo "rc=9 出す所の守りが断った = UAT は起こしていない" >> "$LOG"; exit 9; }
if [ -e "/c/xgear_tools/symbols/$STAMP" ]; then echo "🔴 控えの名前 $STAMP は在る = 別の名前で（前の控えに混ぜない）" >> "$LOG"; exit 8; fi
if tasklist 2>/dev/null | grep -qi "UnrealEditor\|XGear5"; then echo "🔴 UnrealEditor か XGear5 が動いている" >> "$LOG"; exit 7; fi
cd "/c/Program Files/Epic Games/UE_5.7/Engine/Build/BatchFiles" || exit 9
t0=$(date +%s)
MSYS_NO_PATHCONV=1 cmd /c ".\\RunUAT.bat BuildCookRun -project=C:\\UE\\XGear5\\XGear5.uproject -noP4 -platform=Win64 -clientconfig=Shipping -build -cook -stage -pak -nodebuginfo -stagingdirectory=$STAGE -nocompileeditor -utf8output -unattended" >> "$LOG" 2>&1
rc=$?
echo "rc=$rc $(( $(date +%s) - t0 )) 秒 $(date +%H:%M:%S)" >> "$LOG"
if [ $rc -ne 0 ]; then exit $rc; fi
cd "$REPO" || exit 9
# ② 建てた所の .pdb を控えへ写す / ③ 置き場に残った物を控えへ移す（0 個なら何もしない）
py -3 -X utf8 tools/ue/xgear_keep_symbols.py --from-build --stamp "$STAMP" >> "$LOG" 2>&1; r2=$?
MSYS_NO_PATHCONV=1 py -3 -X utf8 tools/ue/xgear_keep_symbols.py --from-stage "$STAGE\\Windows" --stamp "$STAMP" >> "$LOG" 2>&1; r3=$?
echo "控え: 建てた所から rc=$r2 ・置き場から rc=$r3" >> "$LOG"
grep -a "\[SYM\]" "$LOG" | tail -6
if [ $r2 -ne 0 ] || [ $r3 -ne 0 ]; then exit 11; fi
exit 0
