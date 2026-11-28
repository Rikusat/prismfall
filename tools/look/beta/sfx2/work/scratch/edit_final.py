import io, os
SPD = os.path.dirname(os.path.abspath(__file__))


def edit(fn, pairs):
    p = os.path.join(SPD, fn)
    s = io.open(p, encoding="utf-8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (fn, s.count(a), a[:60])
        s = s.replace(a, b)
    io.open(p, "w", encoding="utf-8").write(s)
    print(fn, len(pairs))


edit("notes.json", [
    ("3 つとも機械の線は不合格 0・low_db は 0.4 dB の内（A −15.9・B −15.5・C −15.6）。C = 6 体の像", "3 つとも機械の線は不合格 0。C = low_db がいちばん大きい（−15.0 ↔ A −15.9・B −15.5）+ 6 体の像"),
    ("40〜120 Hz 32%（A 41%・B 39%）= 低音が溜まりにくい。recovery_field との聞き分け r_env 0.56", "40〜120 Hz 29%（A 41%・B 39%）= 低音が溜まりにくい。光の言葉の 2 つの側（立ち上がり 21 ms・伸び 65%）を両方満たすのは C だけ。recovery_field との聞き分け r_env 0.62"),
    ("strike の残した impact と r_spec 0.92・r_env 0.91（スペクトルの側で 0.03 の余白）・anchor_field と r_spec 0.96・r_env 0.81", "strike の残した impact（16:40 の版）と r_spec 0.93・r_env 0.87（両方とも線の下・余白 0.03）・anchor_field と r_spec 0.97・r_env 0.81"),
])
edit("report_hand.py", [
    ("| `mirage` | C9 伸び / 立ち上がり | 伸び 65%（≥ 60%）・立ち上がり 7 ms（≥ 15 に届かない = 伸びの側で通る）| 頭の放電を −2 dB・芯を −5 dB にして伸びを 62 → 65% にした |",
     "| `mirage` | C9 伸び / 立ち上がり | 伸び 65%（≥ 60%）・立ち上がり 21 ms（≥ 15）| どちらの側でも通るが余白は小さい。頭の放電を −2 dB（伸び 62 → 65%）・芯の録音を −2 dB（立ち上がり 7 → 21 ms）にした |"),
    ("| `mirage` ↔ strike の `impact` | C8 | r_spec 0.92（0.95）・r_env 0.91 | スペクトルの側だけで通っている（余白 0.03）|",
     "| `mirage` ↔ strike の `impact` | C8 | r_spec 0.93（0.95）・r_env 0.87（0.90）| 両方とも線の下（余白 0.03）|"),
    ("strike（16:37 の版）・hits（`hit_taken` −15.96）の今の版との数", "strike（`new2_strike/` 16:40 の版）・hits（`new2_hits/` 16:36 の版 = `hit_taken` −15.96）との数"),
])
edit("build_report.py", [
    ('XS = json.load(open(os.path.join(W, "cross_strike.json"), encoding="utf-8"))', 'XSJ = json.load(open(os.path.join(W, "cross_strike.json"), encoding="utf-8"))\nXS, XI = XSJ["rows"], XSJ["info"]'),
    ('strike の残した 10 音（`new2_strike/`・16:37 の版）との近すぎる組 **%d / %d**。" % (', 'strike の残した音のうち C8 の「技」の組に居る %d 音（`new2_strike/`・%s の版）との近すぎる組 **%d / %d**。" % ('),
    ('sum(len(v["bad"]) for v in CP["rows"].values()), c8in, sum(1 for r in XS if r["close"]), len(XS)))', 'sum(len(v["bad"]) for v in CP["rows"].values()), c8in, XI["n_other"], "・".join(XI["mtimes"]), sum(1 for r in XS if r["close"]), len(XS)))'),
    ('（−17 LUFS = 表の幅のうち第 1 段の順を保った数）が hits の `hit_taken`（−15.96）に 1.1 LU 足りない（§3）。")', '（−17 LUFS = 表の幅のうち第 1 段の順を保った数）が hits の `hit_taken`（%.2f）に 1.1 LU 足りない（§3）。**呼び出し元に決めてもらう事はこの 1 つ**（−17 のまま W7 を例外に書くか・−16 にしてもなお 0.08 足りない事を受けるか・上り坂の形を緩めるか）。" % XI["hit_taken"]["lufs"])'),
    ('A("不合格の数 = 「W = 判定の道具の落ちた項目 / 項目の数」・「C = 第 1 段の線（C1〜C5・C9・C10）の落ちた数」。")',
     'A("不合格の数 = 「W = 判定の道具の落ちた項目 / 項目の数」・「C = 第 1 段の線（C1〜C5・C9・C10）の落ちた数」。")\nNH = []\nfor s in PART["sounds"]:\n    lows = {k: jc["%s__%s" % (s["name"], k)]["m"]["low_db"] for k in s["cands"]}\n    top = max(lows, key=lows.get)\n    if top != s["pick"]:\n        NH.append("`%s`（残した %s %.1f ↔ いちばん大きい %s %.1f）" % (s["name"], s["pick"], lows[s["pick"]], top, lows[top]))\nA("")\nA("36 候補とも線の不合格は 0 = 同点。手引きの決め方は「§0 の性格にいちばん合う物 → 同点は low_db が大きい方」。**low_db がいちばん大きい候補を残していない音 = %d 個**（わざと・理由は音ごとの「残した理由」）: %s。" % (len(NH), "・".join(NH)))'),
    ('B("ほかの群（strike の残した 10 音 = `assets/audio/cc/new2_strike/`・2026-11-28 16:37 の版・読むだけ）との上位:")', 'B("ほかの群（strike の残した音のうち C8 の「技」の組に居る %d 音 = `assets/audio/cc/new2_strike/`・2026-11-28 %s の版・読むだけ）との上位。近すぎる組 %d / %d:" % (XI["n_other"], "・".join(XI["mtimes"]), sum(1 for r in XS if r["close"]), len(XS)))'),
])
