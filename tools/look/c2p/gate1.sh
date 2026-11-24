#!/usr/bin/env bash
# 1 本 = 1 ジョブ。引数: 種類（cck | cck_short | cc | cc_short | pf）と反復の番号
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
k="$1"; i="$2"
ap="--append"; [ "$i" = "1" ] && ap=""
# 🔴 Ric 2026-11-24（指示 8）: 対象 = ハローベイスンの CORE CONQUEST だけ。PRISMFALL とほかのフィールドだけのゲートは回すのを止めた（道具は消さない）。
#    止めた物 = cc・cc_short（盤面 A = ベイスン A）/ pf（PRISMFALL のゲート表）/ mpf（PRISMFALL の試合の fps）。戻すとき（PRISMFALL・ほかのフィールドを戻す判定の後）= XGEAR_GATE_RETIRED_OK=1 を付けて回す。一覧 = tools/look/beta/board/GATES.md
case "$k" in cc|cc_short|pf|mpf)
  if [ "${XGEAR_GATE_RETIRED_OK:-0}" != "1" ]; then echo "$k は回すのを止めたゲート（Ric 2026-11-24 指示 8・一覧 = tools/look/beta/board/GATES.md）。回すなら XGEAR_GATE_RETIRED_OK=1"; exit 3; fi ;;
esac
case "$k" in
  cck) out=data/gate_runs_cck.txt; MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_cc_runs.py --kit --n 1 --start "$i" $ap --out $out > /dev/null 2>&1 ;;
  cck_short) out=data/gate_runs_cck_short.txt; MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_cc_runs.py --kit --short --n 1 --start "$i" $ap --out $out > /dev/null 2>&1 ;;
  cc) out=data/gate_runs_cc.txt; MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_cc_runs.py --n 1 --start "$i" $ap --out $out > /dev/null 2>&1 ;;
  cc_short) out=data/gate_runs_cc_short.txt; MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_cc_runs.py --short --n 1 --start "$i" $ap --out $out > /dev/null 2>&1 ;;
  mcc) out=data/gate_runs_match_cc.txt; MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_match_fps.py --mode cc --n 1 --start "$i" $ap --out $out > /dev/null 2>&1 ;;
  mpf) out=data/gate_runs_match_pf.txt; MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_match_fps.py --mode pf --n 1 --start "$i" $ap --out $out > /dev/null 2>&1 ;;
  pf) out=data/gate_runs_c2p_pf.txt; MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_gate_runs.py --n 1 --start "$i" $ap --out $out > /dev/null 2>&1 ;;
esac
echo "$k run$i rc=$? ok=$(grep "^run$i|" $out | grep -c '✅') ng=$(grep "^run$i|" $out | grep -E -c '(決定論的|間欠的|致命的) +(❌|🔴|未測定)') fps=$(grep "^run$i|" $out | grep '性能' | grep -o '最小 [0-9.]* fps' | head -1) $(date +%H:%M)"
