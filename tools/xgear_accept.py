"""xgear_accept.py — 実走ログから **検収レポート**を自動生成する（v15 タスク1-2 / 1-3）

目的: Ric がログを読まずに「**何が起きた試合だったか**」を把握できるようにする。
      さらに、機械判定できる項目は **CC が先に判定**し、Ric に残すのは「面白いか」だけにする。

  py -3 tools/xgear_accept.py            # 最新の実走ログを自動選択
  py -3 tools/xgear_accept.py <log>

出力は 3 部:
  ① 何が起きた試合か  — フェーズ別スコア推移 / 執行 / 順位
  ② 検収項目の実績    — v13/v14 の 7 項目が実際に発生したか（発生していなければそう言う）
  ③ **CC の先行判定** — 機械で判定できるものは合否を出す。
                        🔴 「面白いか」だけは機械では測れないので Ric に残す

🔴 **発生しなかったことを黙らない**。要素が出番ゼロだったなら「出番が無かった」と書く。
   出番の無い要素について感想は訊けない（= 検収の質が落ちる）。
"""

import glob
import io
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
LOGDIR = r"C:\UE\XGear5\Saved\Logs"


def pick_log(argv):
    if len(argv) > 1 and os.path.exists(argv[1]):
        return argv[1]
    best, best_mt = None, -1
    for f in glob.glob(os.path.join(LOGDIR, "XGear5*.log")):
        try:
            head = io.open(f, encoding="utf-8", errors="replace").read(400000)
        except OSError:
            continue
        if "XGearF1GameMode ACTIVE" not in head:
            continue
        mt = os.path.getmtime(f)
        if mt > best_mt:
            best, best_mt = f, mt
    return best


def strip(line, tag):
    i = line.find(tag)
    return line[i:].strip() if i >= 0 else line.strip()


def main():
    f = pick_log(sys.argv)
    if not f:
        print("🔴 F1/F2 の実走ログが見つからない（%s）" % LOGDIR)
        return 1
    L = io.open(f, encoding="utf-8", errors="replace").read().splitlines()
    tag = next((x[x.find("XGear cpp"):][:60] for x in L if "XGear cpp v" in x), "(build tag なし)")
    smoke = any("[SMOKE] start" in x for x in L)

    print("=" * 96)
    print("検収レポート  %s（%d 行）" % (os.path.basename(f), len(L)))
    print("  %s / %s" % (tag, "無人スモーク（実機ではない）" if smoke else "**手動実走**"))

    # ---------- ① 何が起きた試合か ----------
    print("=" * 96)
    print("① 何が起きた試合か")
    phase = [strip(x, "[SESSION]") for x in L if "[SESSION] フェーズ" in x]
    for p in phase:
        print("   " + p[:120])
    for p in [strip(x, "[ACCEPT]") for x in L if "[ACCEPT] フェーズ区切り" in x]:
        print("   " + p[:120])
    if not phase:
        print("   ⚠ フェーズ遷移なし = 4:00 に到達していない（8 分走っていない試合）")
    execs = [strip(x, "[SCORE]") for x in L if "[SCORE]" in x and "執行" in x]
    print("   執行 %d 回" % len(execs))
    for e in execs[-4:]:
        print("      " + e[:110])

    # ---------- ② 検収項目の実績 ----------
    print("=" * 96)
    print("② 検収項目の実績（ゲーム側が出した [ACCEPT] ブロック）")
    acc = [strip(x, "[ACCEPT]") for x in L if "[ACCEPT]" in x and "フェーズ区切り" not in x]
    # 🔴 ブロックは中間サマリでも出る（累積値）。**最後の 1 ブロックだけ**が試合の結果。
    #    全部並べると「同じことが 3 回書いてある」ように見えて、かえって読めなくなる。
    head = "──"
    starts = [i for i, a in enumerate(acc) if head in a]
    if starts:
        acc = acc[starts[-1]:]
    if acc:
        for a in acc:
            print("   " + a[:140])
    else:
        print("   ⚠ [ACCEPT] ブロックが無い（v15 より前のバイナリ / 終了画面まで到達していない）")

    # ---------- ③ CC の先行判定 ----------
    print("=" * 96)
    print("③ CC の先行判定（機械で判定できるもの。🔴 「面白いか」は判定しない）")

    def count(pat):
        return len([x for x in L if pat in x])

    checks = []
    # A-1 消灯 — 発動と解除の対がログに出ているか
    stl_on = count("[STEALTH]") and count("消灯（")
    stl_off = count("点灯（解除フレア")
    checks.append((
        "A-1 消灯が機構として動いた",
        stl_on > 0 and stl_off > 0,
        "発動 %d / 解除 %d" % (stl_on, stl_off),
        "自機が一度も C キーを押していない可能性 → 検収時に使ってもらう必要がある"))
    # D-2 下剋上 — 「発動しうる状況」と「実際の発動」を分けて判定する
    stall = count("を失速させた")
    upset = count("⚡UPSET")
    checks.append((
        "D-2 が発動しうる状況（Clash で相手を失速させた）が起きた",
        stall > 0,
        "失速させた %d 回（うち下剋上 %d 回）" % (stall, upset),
        "🔴 一度も起きていない = 下剋上の可否を Ric に訊いても答えられない"))
    # C-1 停電 — 発火 + 復帰の読み戻しが OK か
    blk = count("[BLACKOUT] リグ発火") + count("[BLACKOUT] 第")
    blk_ok = count("未復帰の発光メッシュ 0 体 → OK")
    checks.append((
        "C-1 停電が発火し、環境光が完全復帰した",
        blk > 0 and blk_ok > 0,
        "発火 %d 回 / 復帰の読み戻し OK %d 回" % (blk, blk_ok),
        "停電が起きていない（4:00 に到達していない）か、復帰が不完全"))
    # 好敵手化 — archetype が 3 種に分離して存在するか
    arch = set(re.findall(r"= \*\*(EXECUTOR|STALKER|COLLECTOR)\*\*", "\n".join(L)))
    hunts = count("→HUNT")
    checks.append((
        "徘徊機体の archetype が分離して存在した",
        len(arch) >= 2,
        "検出 %s / HUNT 遷移 %d 回" % ("・".join(sorted(arch)) or "なし", hunts),
        "性格が偏っている（同じ archetype しか湧いていない）"))
    # E-1 寄生 — 付着と移転
    para_on = count("に寄生（")
    para_mv = count("[PARA] 移転")
    checks.append((
        "E-1 寄生が付着した",
        para_on > 0,
        "付着 %d 回 / 移転 %d 回" % (para_on, para_mv),
        "寄生に一度も触れていない = 押し付け合いの可否を訊けない"))

    # ---- v25 の要素（v26 で追加）------------------------------------------------
    # 🔴 なぜ後から足したか: v25 は content を一度も通さずに出荷され、10_build_f2 は
    #    以後ずっと FAIL していた（不具合31）。**「出したはずのものが出ていない」を
    #    検収レポートが黙っていた**のが本当の欠陥。実装した要素は必ずここに 1 行足す。
    #    資産の欠落は「今回は出さない」という 1 行で静かに素通りする経路がある（下の未インポート）。
    gate_in = count("[KING] 扉 出現")
    # 🔴 v32 是正: v29 で「破砕（destroyed）」→「開扉（opened）」に設計変更済み（docs/30 §23.1）
    #    なのに検出器が旧語「破砕」を探し続けて恒常 🔴 だった（検出器の陳腐化 = BuildTag 停滞と同型）。
    gate_br = count("扉 開扉開始") + count("扉 破砕")   # 旧ログ互換で両方数える
    eye_in = count("目 出現")
    eye_op = count("目 開眼 完了")
    noimp = count("未インポート")
    checks.append((
        "王の顕現（扉→開扉→目→開眼）が全段そろった",
        gate_in > 0 and gate_br > 0 and eye_in > 0 and eye_op > 0 and noimp == 0,
        "扉 %d / 開扉 %d / 目 %d / 開眼 %d / 未インポート %d" % (
            gate_in, gate_br, eye_in, eye_op, noimp),
        "🔴 未インポートが 1 以上なら 02_import_ai_assets.py を通していない"
        "（KING_GATE_01 / KING_EYE_01）。0 なのに出ていないなら時刻か配置の問題"))
    orb_drop = count("執行ドロップ")
    orb_get = count("[ORB]") and len([x for x in L if "[ORB]" in x and "取得" in x])
    orb_evo = len([x for x in L if "[ORB]" in x and "進化" in x])
    checks.append((
        "オーブ経済が回った（執行ドロップ → 取得 → 進化）",
        orb_drop > 0 and orb_get > 0,
        "執行ドロップ %d / 取得 %d / 進化 %d" % (orb_drop, orb_get, orb_evo),
        "🔴 執行ドロップ 0 = 「強化には他者の死の現場へ行く」経済が成立していない"
        "（docs/26 / CLAUDE.md §2.0c）"))
    # PE: **配置の計画（10_build_f2 の表の行数）と、実際に ACTIVE になった数**を突合する。
    #     期待値をここに書かない = 不具合31 と同じ固定長ハードコードを繰り返さない。
    mob_active = count("[MOB]") and len([x for x in L if "[MOB]" in x and "ACTIVE" in x])
    plan = None
    try:
        f2 = io.open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                  "tools", "ue", "10_build_f2.py"), encoding="utf-8").read()
        blk = re.search(r"PE_PLACEMENT = \[(.*?)\n\]", f2, re.S)
        plan = len(re.findall(r'^\s*\("F2_PE', blk.group(1), re.M)) if blk else None
    except Exception:  # noqa: BLE001
        plan = None
    checks.append((
        "PE が計画どおり ACTIVE になった",
        plan is not None and mob_active == plan,
        "ACTIVE %d / 計画 %s（10_build_f2 の PE_PLACEMENT 行数）" % (mob_active, plan),
        "🔴 計画と実数が違う = 配置か生成のどこかで落ちている"
        "（10_build_f2 のカウント検証も併せて見ること）"))
    # 性能
    # 🔴 v26: **`-nullrhi` のランは描画していない**ので frame 時間は性能の指標ではない。
    # 🔴 v30 不具合32: 実 RHI の frame 実測を**必須項目**へ格上げ。v27〜v29 は実 RHI 計測ゼロの
    #    まま出荷され、「積み上げで気づいたら重い」を許した。以後、実測が無い版は 🔴（— にしない。
    #    「判定不能」は免罪符になっていた）。実走ログには [PERFW]（30s 窓・常設）が出るので、
    #    手動実走でもここが埋まる。版の記録は `py -3 tools/xgear_perf.py --record`。
    joined = "\n".join(L)
    nullrhi = "nullrhi" in joined.lower()
    m = re.findall(r"\[PERF\] avg frame ([\d.]+)ms", joined)
    steady = re.findall(r"\[PERF\] steady avg（t>=\d+s）([\d.]+)ms", joined)
    perfw = [(int(t), float(ms), float(g), float(r2), float(u)) for t, ms, g, r2, u in
             re.findall(r"\[PERFW\] t=(\d+)s frame ([\d.]+)ms（[\d.]+ fps）"
                        r"game ([\d.]+) / render ([\d.]+) / GPU ([\d.]+)", joined)]
    if nullrhi:
        checks.append((
            "実 RHI の frame 実測（60fps）",
            False,
            ("🔴 このログは -nullrhi = 計測不能（参考 %sms）" % m[-1]) if m else "🔴 計測不能（-nullrhi）",
            "v30 規約: 版の検収には実 RHI の実測が必須。"
            "`py -3 tools/xgear_perf.py --run --sec 500 --record` を 1 本回すこと"))
    else:
        # 代表値の優先順: steady（起動除外）> [PERFW] t>=60s 窓平均 > 全ラン平均
        rep, src = None, ""
        if steady:
            rep, src = float(steady[-1]), "steady(t>=60s)"
        elif perfw:
            st = [ms for t, ms, *_ in perfw if t >= 60]
            if st:
                rep, src = sum(st) / len(st), "PERFW 窓平均(t>=60s)"
        if rep is None and m:
            rep, src = float(m[-1]), "全ラン平均（起動込み・参考）"
        if rep is None:
            checks.append((
                "実 RHI の frame 実測（60fps）",
                False,
                "🔴 実測なし（[PERF]/[PERFW] がログに無い）",
                "v30 規約: 実 RHI の実測が無い版は検収に出さない"
                "（`py -3 tools/xgear_perf.py --run --sec 500 --record`）"))
        else:
            worst = max((ms for t, ms, *_ in perfw if t >= 60), default=rep)
            checks.append((
                "実 RHI の frame 実測（60fps）",
                rep <= 16.7,
                "%s %.1fms / 最重窓 %.1fms（窓 %d 本）" % (src, rep, worst, len(perfw)),
                "描画負荷が上がっている → 二分探索は F2 で xgear.ExecFlash/KingGateFx/"
                "KingPillars/KingPulse/TurfPillar/ThrallLight を個別 0 に"))
    # 版ごとの推移（data/perf_history.json = xgear_perf.py --record が書く）
    try:
        import json as _json
        hist = _json.load(io.open(os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "data", "perf_history.json"), encoding="utf-8"))
        if hist:
            tail = hist[-3:]
            print("   （推移）" + " → ".join(
                "%s %s %.1fms" % (e.get("build", "?"), e.get("label", ""),
                                  e.get("steady_ms") or e.get("avg_ms") or -1) for e in tail))
    except Exception:  # noqa: BLE001
        pass
    # NaN
    nan = re.findall(r"NaNResets[:=] ?(\d+)", "\n".join(L))
    checks.append((
        "NaN が出ていない",
        bool(nan) and nan[-1] == "0",
        "NaNResets=%s" % (nan[-1] if nan else "不明"),
        "数値破綻が起きている"))

    ng = 0
    for name, ok, detail, why in checks:
        # ok is None = **判定不能**（測れないものに合否を出さない / v26）
        print("   %s %-44s %s" % ("—" if ok is None else ("✅" if ok else "🔴"), name, detail))
        if ok is None:
            print("        → %s" % why)
        elif not ok:
            ng += 1
            print("        → %s" % why)

    print("=" * 96)
    print("🔴 Ric に残る判断（機械では測れない）: **面白いか**。具体的には")
    print("   ・消灯の「見えない代わりに自分も見えない」という取引は割に合うか")
    print("   ・下剋上に狙われる/狙う緊張は気持ちいいか")
    print("   ・停電 10 秒は怖いか（暗すぎて理不尽ではないか）")
    print("   ・徘徊機体が「読める」と感じるか")
    print("   ・そして **もう 1 回やりたいか**（a 面白かった / b 悔しい・次はこうする）")
    if ng:
        print("⚠ 先行判定で %d 件が未達 — 上の 🔴 は**検収の前に CC 側で潰すべきもの**" % ng)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
