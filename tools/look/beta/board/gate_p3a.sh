#!/usr/bin/env bash
# β P3a のゲート: 1 段 = 1 ジョブ（鎖にしない）。引数 1 = 段の名前 / 2 = 札（出力の名前に付く）
#   flow = 導線（実キー）/ ship = 出荷の構成のコンパイル / det = 同じ種の 1 試合（z_det_a と比べる）/ forma = 形 A（サーバー + クライアント・往復 100 ms）
#   盤面 A・B・PRISMFALL は C:/xgear_tools/gate_job.sh（cc・cck・pf）を使う
# 出力: C:/xgear_tools/board/gate_<段>_<札>.txt・終わりの印 = .done
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
K="$1"; T="${2:-p3a}"
# 🔴 RI1 段 1（DESIGN_ri1 §11）: この台本 1 つ = 1 ジョブ（中で UE の道具を 2 回呼ぶ段 = チームの撃破 が在る = 台本を札の使い手にする）。包みの印が無ければ起こさない
py -3 -X utf8 tools/xgear_job.py gate "gate_p3a $K $T" --owner "$(cat /proc/$$/winpid)" || exit $?
O="/c/xgear_tools/board/gate_${K}_${T}"
rm -f "$O.done"
export MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc
# 🔴 Ric 2026-11-24（指示 8）: 対象 = ハローベイスンの CORE CONQUEST だけ。PRISMFALL とほかのフィールドだけのゲートは回すのを止めた（道具は消さない）。
#    止めた物 = flow_old（前の入口 = PRISMFALL のタイトル → モード選択）。戻すとき（PRISMFALL・ほかのフィールドを戻す判定の後）= XGEAR_GATE_RETIRED_OK=1 を付けて回す。一覧 = tools/look/beta/board/GATES.md
case "$K" in flow_old)
  if [ "${XGEAR_GATE_RETIRED_OK:-0}" != "1" ]; then echo "$K は回すのを止めたゲート（Ric 2026-11-24 指示 8・一覧 = tools/look/beta/board/GATES.md）。回すなら XGEAR_GATE_RETIRED_OK=1"; echo "rc=3 $(date +%H:%M:%S)" > "$O.done"; exit 3; fi ;;
esac
case "$K" in
  flow)
    # 🔴 Ric 2026-11-24（指示 8・9）: 導線 = CC の入口（ハローベイスンで起動 → CC のタイトル → 設定 → タイトル → 試合の用意 → ロール選択 → 試合 → リザルト → ハローベイスンを読み直してタイトル）
    #    PRISMFALL のタイトル・モード選択・XGear_F2 を通らない（通ったら ❌ の行）。前の入口の台本 = flow_old（戻すとき用・今は回さない）
    mkdir -p "$O"; touch "$O/.start"   # 🔴 Ric 2026-12-08: 台本が消してよいのは、その回の台本が作った物だけ = 前の枚は消さず、始まりの印より新しい枚だけを写す
    # 🔴 β F3（2026-11-26）: XGEAR_GATE_EXTRA = 導線の命令に足す（例 "xgear.CCKitAsset 1606381815" = 組んだ下書きを入れた状態）。空 = 前と同じ。札を別にして回す（前の結果と混ぜない）
    py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --skip-pull --lookdev --kill --shell --lookdev-sec 170 --shots 2 --force-attack 0 \
      --exec-extra "xgear.CCFlowRig 2, xgear.CCFlowRigBot 1, xgear.CCFlowRigSet 1, xgear.CCFlowRigPrac 1, xgear.CCMatchSec 40, xgear.CCEndgameSec 25${XGEAR_GATE_EXTRA:+, $XGEAR_GATE_EXTRA}" > "$O.txt" 2>&1
    rc=$?
    cp /c/UE/XGear5/Saved/Logs/XGear5.log "$O/flow.log"; find /c/UE/XGear5/Saved/Screenshots/XGearAuto -maxdepth 1 -name "flow_*.png" -newer "$O/.start" -exec cp {} "$O/" \; 2>/dev/null
    py -3 -X utf8 tools/net/xgear_flow_check.py "C:/xgear_tools/board/gate_${K}_${T}/flow.log" --bot-rig --shots "C:/xgear_tools/board/gate_${K}_${T}" >> "$O.txt" 2>&1
    rc=$((rc + $?)) ;;
  entry)
    # 🔴 tune4 段 2（Ric 2026-12-09・docs/78 §5z-24）: 入口のゲート = 導線の台本を 2 巡（xgear.CCFlowRigLoops 2）。
    #    起動のタイトル → 確認部屋 → タイトル → 設定 → 試合 1 → リザルト → タイトル → 試合 2 → リザルト → タイトル = 世界を 5 回 読む・前の試合の後の試合まで通す。
    #    tune3 = 音の部品の静的な印で 2 つ目の世界が落ちた（CC の確かめのランは全部 1 世界）。HUD・音・見えに部品を足したら、ほかの確かめより先にこれを回す。
    #    導線のゲート（flow）は前のまま（1 巡・枚の検査つき）。こちらは枚を見ない（2 巡目が同じ名前の枚を上書きする）。
    mkdir -p "$O"; touch "$O/.start"; : > "$O/flow.log"
    py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --skip-pull --lookdev --kill --shell --lookdev-sec 250 --shots 2 --force-attack 0 --exec-extra "xgear.CCFlowRig 2, xgear.CCFlowRigBot 1, xgear.CCFlowRigSet 1, xgear.CCFlowRigPrac 1, xgear.CCFlowRigLoops 2, xgear.CCRigKill2 12, xgear.CCMatchSec ${XGEAR_ENTRY_SEC:-70}, xgear.CCEndgameSec 25${XGEAR_GATE_EXTRA:+, $XGEAR_GATE_EXTRA}" > "$O.txt" 2>&1
    rc=$?
    # 🔴 UE が起きなかった時に、前のランのログを読まない（始まりの印より新しいログだけを写す）
    [ /c/UE/XGear5/Saved/Logs/XGear5.log -nt "$O/.start" ] && cp /c/UE/XGear5/Saved/Logs/XGear5.log "$O/flow.log"
    py -3 -X utf8 tools/net/xgear_entry_check.py "C:/xgear_tools/board/gate_${K}_${T}/flow.log" >> "$O.txt" 2>&1
    rc=$((rc + $?))
    py -3 -X utf8 tools/net/xgear_entry_check.py "C:/xgear_tools/board/gate_${K}_${T}/flow.log" --neg >> "$O.txt" 2>&1
    rc=$((rc + $?))
    py -3 -X utf8 tools/net/xgear_entry_check.py tools/net/fixtures/entry_neg_tune3_crash.log --expect-fail 2>&1 | tail -1 >> "$O.txt"
    rc=$((rc + ${PIPESTATUS[0]})) ;;
  flow_old)
    # 前の入口（PRISMFALL のタイトル → モード選択 → 盤面 B・2026-11-24 まで）。xgear.CCFront 0 で前の入口へ戻して回す（戻すとき用）
    mkdir -p "$O"; touch "$O/.start"   # 🔴 Ric 2026-12-08: 台本が消してよいのは、その回の台本が作った物だけ = 前の枚は消さず、始まりの印より新しい枚だけを写す
    py -3 tools/xgear_ready.py --field f2 --skip-content --skip-build --skip-pull --lookdev --kill --shell --lookdev-sec 125 --shots 2 --force-attack 0 \
      --exec-extra "xgear.CCFront 0, xgear.ShellCCTest 5, xgear.CCFlowRig 2, xgear.CCFlowRigBot 1, xgear.CCMatchSec 40, xgear.CCEndgameSec 25" > "$O.txt" 2>&1
    rc=$?
    cp /c/UE/XGear5/Saved/Logs/XGear5.log "$O/flow.log"; find /c/UE/XGear5/Saved/Screenshots/XGearAuto -maxdepth 1 -name "flow_*.png" -newer "$O/.start" -exec cp {} "$O/" \; 2>/dev/null
    py -3 -X utf8 tools/net/xgear_flow_check.py "C:/xgear_tools/board/gate_${K}_${T}/flow.log" --old --bot-rig --shots "C:/xgear_tools/board/gate_${K}_${T}" >> "$O.txt" 2>&1
    rc=$((rc + $?)) ;;
  ship)
    "/c/Program Files/Epic Games/UE_5.7/Engine/Build/BatchFiles/Build.bat" XGear5 Win64 Shipping "-Project=C:\\UE\\XGear5\\XGear5.uproject" -WaitMutex > "$O.txt" 2>&1
    rc=$? ;;
  det)
    if [ -d "/c/xgear_tools/s5/batch/b_det_${T}" ] || [ -d "/c/xgear_tools/s5/batch/b_det_${T}off" ] || [ -d "/c/xgear_tools/s5/batch/b_det_${T}s2" ]; then echo "🔴 札 ${T} のランがもう在る（b_det_${T}）= 回さずに在る結果を読んでしまう。別の札で回す" > "$O.txt"; echo "rc=8 $(date +%H:%M:%S)" > "$O.done"; exit 8; fi
    # 🔴 機体とスキルの調整（2026-12-07・docs/78 §5z-15・§5z-16・xgear.CCTune）: det = 「前の仕様に戻した時、前の基準と文字まで同じ」の 3 本（xgear.CCTune 0 を足す）。
    #    既定（調整あり）の新しい基準は detn（z_det_j = 種 1・z_det_k = 種 2）
    py -3 -X utf8 tools/net/xgear_bot_batch.py --name "b_det_${T}" --seeds 1 --comps 0 --exec "xgear.CCTune 0" --max-min 12 > "$O.txt" 2>&1
    rc=$?
    # 🔴 β P2（2026-11-24）: 基準を z_det_b へ（C-354 で坂の周回が 1 m 動いた = bot の道の網が変わった = z_det_a とは最初の行から違って当然）。
    #    z_det_b = b_det_p2a（同じビルドの 2 本 b_det_p2a・b_det_p2b が 50 / 50 行 同じ = 決定論の証人）。z_det_a は控えとして残す
    # 🔴 β P2 §5v（2026-11-24）: 基準を z_det_c へ。b272 の 2 本（b_det_p2i・p2j）と b263 の C++ で建て直した 1 本（b_det_p263r）が 50 / 50 同じ = 今のコードでも
    #    b263 のコードでも同じ新しい結果 = z_det_b（b263 の日に撮った）とは 1 行目から違う = 原因はコードでなく環境の側（候補 = b264 で UI の部品を取り込み直した後の資産の状態・名指しはできていない）。
    #    z_det_b・z_det_a は控えとして残す
    # 🔴 β §5t（2026-11-24）: 既定（xgear.CC5t 15）の結果は b272 と違う = 基準を z_det_d へ（b296 の既定の 1 本 b_det_b296d）。
    #    z_det_c は「切り替え 0 = b272 と同じ」の対照として残す = 下で xgear.CC5t 0 の 1 本を z_det_c と比べる
    # 🔴 β 夜 段 0（2026-11-26・Ric「組んだ下書きを既定にする」）: ハローの梁の当たりの箱 68 が既定で有効 = 飛ぶ機体の動きが変わる = 基準を z_det_e（既定）・z_det_f（xgear.CC5t 0）へ。
    #    帰属 = 同じビルド（n0_build7）で xgear.CCKitAsset 1136619767（箱を切）の 1 本 b_det_n0b7_old が z_det_d と 50 / 50 行 同じ = 差は箱だけ（飛行の直しは箱が無ければ何も変えない）。
    #    決定論の証人 = 既定 b_det_n0b7 ↔ b_det_n0b7_2・切り替え 0 b_det_n0b7off ↔ b_det_n0b7off_2 がどちらも 50 / 50。z_det_d・z_det_c は控えとして残す（箱を切った数で回せば今も一致する）
    # 🔴 β 橋と撮影（2026-11-27・Ric「鉛筆型の結晶 12 本を全部消す」）: 標 12 本の当たりが消えた = 弾と機体が当たらなくなる = 基準を z_det_g（既定）・z_det_h（xgear.CC5t 0）へ。
    #    帰属 = C++ は前のまま（n3_build2）・設計の差は design_c2p.PENCILS だけ（content p1_build1）。前の基準とは 既定 8 行目（t = 80 秒）・切り替え 0 は 3 行目（t = 30 秒）から違う = それまでは文字まで同じ。
    #    決定論の証人 = 既定 b_det_pen1 ↔ b_det_pen1_2 が 56 / 56・切り替え 0 b_det_pen1off ↔ b_det_pen1off_2 が 50 / 50。bot の道の網（[CC-NAV] 節 1688・繋ぎ 3008・退けた 48）は前と同じ。
    #    z_det_e・z_det_f は控えとして残す（design_c2p.PENCILS = True で建て直せば戻る）。🔴 札の使い回しに注意: b_det_<札> が在ると回さずに在る結果を読む（p1 は 11-22 の物が在った）
    py -3 -X utf8 tools/net/xgear_bot_same.py C:/xgear_tools/s5/batch/z_det_g/s001_c0/server.log "C:/xgear_tools/s5/batch/b_det_${T}/s001_c0/server.log" >> "$O.txt" 2>&1
    rc=$((rc + $?))
    py -3 -X utf8 tools/net/xgear_bot_batch.py --name "b_det_${T}off" --seeds 1 --comps 0 --exec "xgear.CCTune 0, xgear.CC5t 0" --max-min 12 >> "$O.txt" 2>&1
    rc=$((rc + $?))
    py -3 -X utf8 tools/net/xgear_bot_same.py C:/xgear_tools/s5/batch/z_det_h/s001_c0/server.log "C:/xgear_tools/s5/batch/b_det_${T}off/s001_c0/server.log" >> "$O.txt" 2>&1
    rc=$((rc + $?))
    # 🔴 音の第 2 段 ③（2026-11-28・docs/78 §5z-4 = 姿を消したジャマーが E を使うと透明が解ける・xgear.CC5t のビット 32・既定 15 → 47）:
    #    種 1 の試合（z_det_g）では透明のまま E を使う場面が 1 回も起きない = 既定 47 でも 切 15 でも z_det_g と 56 / 56 行 同じ（b_det_y1・b_det_y3・b_det_y3r15）= 種 1 だけでは規則を見ていない。
    #    → 種 2 の既定の 1 本を基準 z_det_i に足した（b_y3w の種 2 = E で解けた 1・bot が逃げの透明の間に E を控えた決めの回り 167・透明から E を押した 1）。
    #    決定論の証人 = 種 2 の既定 2 本（b_y3w ↔ b_det_y3s2b）が 54 / 54 行 同じ。規則を切った種 2（b_det_y3s2r15 = xgear.CC5t 15）は結果の行が違う（ジャマーの E 15 回 ↔ 12 回・10 秒ごとの 53 行は同じ）。
    py -3 -X utf8 tools/net/xgear_bot_batch.py --name "b_det_${T}s2" --seeds 2 --comps 0 --exec "xgear.CCTune 0" --max-min 12 >> "$O.txt" 2>&1
    rc=$((rc + $?))
    py -3 -X utf8 tools/net/xgear_bot_same.py C:/xgear_tools/s5/batch/z_det_i/s002_c0/server.log "C:/xgear_tools/s5/batch/b_det_${T}s2/s002_c0/server.log" --label "種 2（規則 ③ が働く試合）" >> "$O.txt" 2>&1
    rc=$((rc + $?)) ;;
  detn)
    # 🔴 機体とスキルの調整（2026-12-07）: 既定（xgear.CCTune = 全部入）の同じ種の基準 = z_det_j（種 1）・z_det_k（種 2）。
    #    決定論の証人 = 段 1 の最後のビルドの 2 本ずつが全行同じ（STATE [T1-*]）。帰属 = 同じビルドで xgear.CCTune 0 が z_det_g・h・i と同じ（det）
    if [ -d "/c/xgear_tools/s5/batch/b_detn_${T}" ] || [ -d "/c/xgear_tools/s5/batch/b_detn_${T}s2" ]; then echo "🔴 札 ${T} のランがもう在る（b_detn_${T}）= 札を替える" > "$O.txt"; echo "rc=8 $(date +%H:%M:%S)" > "$O.done"; exit 8; fi
    py -3 -X utf8 tools/net/xgear_bot_batch.py --name "b_detn_${T}" --seeds 1 --comps 0 --exec "" --max-min 12 > "$O.txt" 2>&1
    rc=$?
    py -3 -X utf8 tools/net/xgear_bot_same.py C:/xgear_tools/s5/batch/z_det_j/s001_c0/server.log "C:/xgear_tools/s5/batch/b_detn_${T}/s001_c0/server.log" --label "既定（調整あり）種 1" >> "$O.txt" 2>&1
    rc=$((rc + $?))
    py -3 -X utf8 tools/net/xgear_bot_batch.py --name "b_detn_${T}s2" --seeds 2 --comps 0 --exec "" --max-min 12 >> "$O.txt" 2>&1
    rc=$((rc + $?))
    py -3 -X utf8 tools/net/xgear_bot_same.py C:/xgear_tools/s5/batch/z_det_k/s002_c0/server.log "C:/xgear_tools/s5/batch/b_detn_${T}s2/s002_c0/server.log" --label "既定（調整あり）種 2" >> "$O.txt" 2>&1
    rc=$((rc + $?)) ;;
  forma)
    mkdir -p "$O"; touch "$O.start"   # 監査 tune4_d 軽-d4: 札を使い回しても前の回のログを読まない（始まりの印より新しいログだけ）
    py -3 -X utf8 tools/net/xgear_net_run.py --map /Game/XGear/Maps/XGear_CCK_HaloB --sec 150 --lag 100 --jitter 10 --out "C:/xgear_tools/board/gate_${K}_${T}" \
      --server-exec "xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCBots 1, xgear.CCBotSeed 1, xgear.CCBotCost 1, xgear.CCMatchSec 120, xgear.CCEndgameSec 60, xgear.CCNetAuto 1" \
      --client-exec "xgear.CCNetAuto 1, xgear.CCNetAutoFire 2, xgear.CCSkillProbe 1, xgear.CCAllySilWhy 1" > "$O.txt" 2>&1
    rc=$?
    # 🔴 監査 β CC だけ 破-1（2026-11-24）: 2 本が繋がっただけで ✅ にしない = サーバーで試合が始まり、規則が動いたこと（陰性対照 = gate_forma_repro_front5）
    for f in server.log client.log; do [ -f "$O/$f" ] && [ ! "$O/$f" -nt "$O.start" ] && { echo "🔴 $f が始まりの印より古い = 前の回のログ（この回は書いていない）" >> "$O.txt"; rc=$((rc + 1)); }; done
    py -3 -X utf8 tools/net/xgear_forma_check.py "C:/xgear_tools/board/gate_${K}_${T}" >> "$O.txt" 2>&1
    rc=$((rc + $?)) ;;
  teamkill)
    # 🔴 tune4（docs/78 §5z-24）: 撃破のアナウンスのチーム共有 = 形 A（往復 100 ms）+ リグ xgear.CCRigKill2 35（同じ刻みの 2 機・倒されている間の味方の撃破・味方名義のまとまり）。
    #    比べる道具 = 手元が鳴らした型 + まとまった数 = サーバーの自分のチームの撃破・敵の撃破は鳴らない・前の道 0・差 ≤ 20 / 50 ms・音 ↔ 印・敵の器 0。XGEAR_GATE_EXTRA = サーバーに足す命令
    mkdir -p "$O"; touch "$O.start"   # 監査 tune4_d 軽-d4: 札を使い回しても前の回のログを読まない（始まりの印より新しいログだけ）
    py -3 -X utf8 tools/net/xgear_net_run.py --map /Game/XGear/Maps/XGear_CCK_HaloB --sec 200 --lag 100 --jitter 10 --out "C:/xgear_tools/board/gate_${K}_${T}" --server-exec "xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCBots 1, xgear.CCBotSeed 1, xgear.CCBotCost 1, xgear.CCMatchSec 120, xgear.CCEndgameSec 60, xgear.CCNetAuto 1, xgear.CCRigKill2 35${XGEAR_GATE_EXTRA:+, $XGEAR_GATE_EXTRA}" --client-exec "xgear.CCNetAuto 1, xgear.CCNetAutoFire 2, xgear.CCSkillProbe 1, xgear.CCAllySilWhy 1" > "$O.txt" 2>&1
    rc=$?
    for f in server.log client.log; do [ -f "$O/$f" ] && [ ! "$O/$f" -nt "$O.start" ] && { echo "🔴 $f が始まりの印より古い = 前の回のログ（この回は書いていない）" >> "$O.txt"; rc=$((rc + 1)); }; done
    py -3 -X utf8 tools/net/xgear_teamkill_check.py "C:/xgear_tools/board/gate_${K}_${T}" ${XGEAR_TK_ARGS:-} >> "$O.txt" 2>&1
    rc=$((rc + $?)) ;;
  seen|seen_pos)
    # 🔴 §5t の判定 ④（Ric 2026-11-24）: U45 = 追尾ドローンが張り付いた時だけ。既定 xgear.CCSeenBits 2 で印のビットが持ち主へ届かない（seen）/ 陽性対照 = サーバーに xgear.CCSeenBits 1（seen_pos）
    SB=""; EX=0; [ "$K" = "seen_pos" ] && SB=", xgear.CCSeenBits 1" && EX=1
    py -3 -X utf8 tools/net/xgear_net_run.py --map /Game/XGear/Maps/XGear_CCK_HaloB --sec 70 --lag 100 --jitter 10 --out "C:/xgear_tools/board/gate_${K}_${T}" \
      --server-exec "xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCBots 1, xgear.CCBotSeed 1, xgear.CCMatchSec 120, xgear.CCEndgameSec 60, xgear.CCNetAuto 1, xgear.CCRuleTest 9${SB}" \
      --client-exec "xgear.CCNetAuto 1, xgear.CCNetAutoFire 2" > "$O.txt" 2>&1
    rc=$?
    py -3 -X utf8 tools/net/xgear_seen_check.py "C:/xgear_tools/board/gate_${K}_${T}" --expect $EX >> "$O.txt" 2>&1
    rc=$((rc + $?)) ;;
  *) echo "段の名前が違う: $K" > "$O.txt"; rc=9 ;;
esac
echo "rc=$rc $(date +%H:%M:%S)" > "$O.done"
