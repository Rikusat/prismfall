# -*- coding: utf-8 -*-
"""scratch: builds tools/look/beta/sfx2/parts/energy.md from the judge / check JSON dumps (numbers are copied from the tools' output, not typed)."""
import json, os, sys
SP = os.path.dirname(os.path.abspath(__file__))
ROOT = r"C:\Users\佐藤　陸\prismfall\prismfall"
W = os.path.join(SP, "work")
PART = json.load(open(os.path.join(ROOT, "data", "audio", "specs2_parts", "energy.json"), encoding="utf-8"))
JC = json.load(open(os.path.join(W, "judge_cands.json"), encoding="utf-8"))
JP = json.load(open(os.path.join(W, "judge_pick.json"), encoding="utf-8"))
CCn = json.load(open(os.path.join(W, "c_cands.json"), encoding="utf-8"))
CP = json.load(open(os.path.join(W, "c_pick.json"), encoding="utf-8"))
XSJ = json.load(open(os.path.join(W, "cross_strike.json"), encoding="utf-8"))
XS, XI = XSJ["rows"], XSJ["info"]
S1N = {r["name"]: r for r in json.load(open(os.path.join(ROOT, "tools", "look", "beta", "sfx2", "diag", "s1_norm.json"), encoding="utf-8"))}
S1F = {r["name"]: r for r in json.load(open(os.path.join(ROOT, "tools", "look", "beta", "sfx2", "diag", "s1_file.json"), encoding="utf-8"))}
S1SPEC = {s["name"]: s for s in json.load(open(os.path.join(ROOT, "data", "audio", "cc_sfx_specs.json"), encoding="utf-8"))["sounds"]}
jc = {r["name"]: r for r in JC["rows"]}
jp = {r["name"]: r for r in JP["rows"]}
LINE = {"beam_repair": (-21, -32), "beam_stun": (-21, -32), "scan": (-21, -32), "drone": (-21, -32), "scope_in": (-21, -32), "barrier_on": (-21, -32), "road": (-21, -32),
        "fly_up": (-21, -32), "cloak_on": (-21, -32), "ray_warn": (-17, -26), "recovery_field": (-17, -26), "mirage": (-17, -26)}
L = []
A = L.append
A("# 音の第 2 段 — 群 energy（光とエネルギーの技 4・右クリックの発動 5・育つ奥の手 3）の設計の報告")
A("")
A("- 書いた役 = 設計役（energy）・2026-11-28。断片 = `data/audio/specs2_parts/energy.json`（12 音 × 候補 3 = 36 設計）。")
A("- 候補の WAV = `assets/audio/cc/cand2/<名前>__<A|B|C>.wav`・残した音 = `assets/audio/cc/new2_energy/<名前>.wav`（どちらも git の外）。")
A("- 🔴 音は耳で聞いていない = 下は全部 道具の数。合否は Ric の耳。")
A("- 🔴 この報告は `tools/look/beta/sfx2/parts/energy.md` に**置いていない**（設計役の Write が報告の .md を拒んだ）。この返事の本文がそのまま報告 = 呼び出し元が保存する。私の誤り: 16:42 にシェルでの連結が途中で失敗し、§0〜§2 だけの古い版（strike 16:37 の版との数・`mirage` を直す前の数）が同じ場所に残っていた = **16:51 に消した**。16:42〜16:51 の間にそれを読んでいたら古い。")
A("- 合わせた物との突き合わせ（読むだけ）: 呼び出し元が 16:46 に書き出した `assets/audio/cc/new2/` のこの群の 12 個は `new2_energy/` と sha256 が 12 / 12 同じ = 下の数は合わせた音の数。16:46 の合わせの後に断片で変えたのは文だけ（`beam_repair`・`cloak_on` の候補の `intent` / `scan`・`road`・`mirage` の `pick_why` / `mirage` の `open`）= 音の設計の数は同じ。🔴 合わせ直すと設計の sha256 が `intent` を含むので `render2 --check` が `beam_repair`・`cloak_on` を「設計が変わった」と出す = 書き出し直せば消える（音は同じ）。")
A("- 守った事: 道具（`tools/audio/*.py`）・基準・第 1 段の物・git・UE に触っていない。書き出しは全部 `--cands` か `--out` つき（`new2/` と `cc_sfx_manifest2.json` には書いていない）。")
A("")
A("## 0. 結論（3 行）")
A("")
nfw = sum(1 for r in JC["rows"] for x in r["res"] if not x[1])
nfc = sum(len(v["bad"]) for v in CCn["rows"].values())
nitems = sum(len(r["res"]) for r in JC["rows"])
A("1. 候補 36 個とも、判定の道具（`xgear_sfx_judge2.py`・W1・W3・W10 の 11 項目）の不合格 **%d / %d**。第 1 段の線（C1〜C5・C9・C10 = 判定の道具が見ない所・`xgear_sfx_analyze.py` の `metrics`・`judge` を読むだけで呼んで測った）の不合格も **%d**。" % (nfw, nitems, nfc))
c8in = sum(1 for r in CP["c8"] if r["close"] and "(s1)" not in r["a"] and "(s1)" not in r["b"])
A("2. 残した 12 音: 判定の道具 不合格 **%d / %d**・第 1 段の線 **%d**・群の中の聞き分け（C8）近すぎる組 **%d**・strike の残した音のうち C8 の「技」の組に居る %d 音（`new2_strike/`・%s の版）との近すぎる組 **%d / %d**。" % (
    sum(1 for r in JP["rows"] for x in r["res"] if not x[1]), sum(len(r["res"]) for r in JP["rows"]), sum(len(v["bad"]) for v in CP["rows"].values()), c8in, XI["n_other"], "・".join(XI["mtimes"]), sum(1 for r in XS if r["close"]), len(XS)))
A("3. 届いていない線 = **1 つ**（群の中では測れない音どうしの段）: W7「奥の手の大きさの段が芯の音でいちばん上」に `ray_warn`（−17 LUFS = 表の幅のうち第 1 段の順を保った数）が hits の `hit_taken`（%.2f）に 1.1 LU 足りない（§3）。合わせた判定（`diag/p1_judge2.md`・16:47）でも「W7 段 ❌ 奥の手の最小 -17.1 ≥ ほかの最大 -16.0 LUFS」と出ている = この音。**呼び出し元に決めてもらう事はこの 1 つ**（−17 のまま W7 を例外に書くか・−16 にしてもなお 0.08 足りない事を受けるか・上り坂の形を緩めるか）。" % XI["hit_taken"]["lufs"])
A("")
A("## 1. 音ごとの表（候補の向き・不合格の数・残した候補）")
A("")
A("不合格の数 = 「W = 判定の道具の落ちた項目 / 項目の数」・「C = 第 1 段の線（C1〜C5・C9・C10）の落ちた数」。")
NH = []
for s in PART["sounds"]:
    lows = {k: jc["%s__%s" % (s["name"], k)]["m"]["low_db"] for k in s["cands"]}
    top = max(lows, key=lows.get)
    if top != s["pick"]:
        NH.append("`%s`（残した %s %.1f ↔ いちばん大きい %s %.1f）" % (s["name"], s["pick"], lows[s["pick"]], top, lows[top]))
A("")
A("36 候補とも線の不合格は 0 = 同点。手引きの決め方は「§0 の性格にいちばん合う物 → 同点は low_db が大きい方」。**low_db がいちばん大きい候補を残していない音 = %d 個**（わざと・理由は音ごとの「残した理由」）: %s。" % (len(NH), "・".join(NH)))
A("")
for s in PART["sounds"]:
    n = s["name"]
    A("### `%s` — %s（目標 %s LUFS・高域の切り %d Hz・長さ %d ms）" % (n, s["label"], s["target_lufs"], s["lpf_hz"], s["len_ms"]))
    A("")
    A("| 候補 | 向き | W | C | low_db | sub_db | 芯の録音 |")
    A("|---|---|---:|---:|---:|---:|---|")
    for k in sorted(s["cands"]):
        r = jc["%s__%s" % (n, k)]
        bad = [x for x in r["res"] if not x[1]]
        cb = CCn["rows"]["%s__%s" % (n, k)]["bad"]
        recs = [Lr["src"] for Lr in s["cands"][k]["layers"] if "src" in Lr and Lr.get("role") == "core"]
        A("| %s%s | %s | %d / %d | %d | %.1f | %.1f | %s |" % (k, " ◀ 残した" if k == s["pick"] else "", s["cands"][k]["intent"], len(bad), len(r["res"]), len(cb), r["m"]["low_db"], r["m"]["sub_db"], "・".join("`%s`" % x for x in recs)))
    A("")
    A("- 残した理由: %s" % s["pick_why"])
    if s["open"]:
        A("- 注: %s" % s["open"])
    A("")
A("## 2. 残した音の数（第 1 段と並べる）")
A("")
A("「形」= 大きさを −20 LUFS(K) に揃えた数（`xgear_sfx_weight.py`）。第 1 段 = `diag/s1_norm.json`。線 = CRITERIA2 の W1（low_db / sub_db）。この群に W2（punch）・W4（余韻）・W8（連射）の線は無い = punch・t20・低音の尾は参考・**連射の谷は対象なし**（当たる音が無い）。")
A("")
A("| 音 | 残した | low_db 第 1 段 → 第 2 段（線）| sub_db 第 1 段 → 第 2 段（線）| punch 第 1 段 → 第 2 段 | t20 ms 第 1 段 → 第 2 段 | 低音の尾 ms 第 1 段 → 第 2 段 | 帯の数 | 63 / 125 Hz の帯 dB |")
A("|---|---|---|---|---|---|---|---|---|")
for s in PART["sounds"]:
    n = s["name"]; m = jp[n]["m"]; o = S1N[n]
    A("| `%s` | %s | %.1f → **%.1f**（≥ %d）| %.1f → **%.1f**（≥ %d）| %.1f → %.1f | %.0f → %.0f | %.0f → %.0f | %d → %d | %.0f / %.0f → %.0f / %.0f |" % (
        n, s["pick"], o["low_db"], m["low_db"], LINE[n][0], o["sub_db"], m["sub_db"], LINE[n][1], o["punch_db"], m["punch_db"], o["t20_ms"], m["t20_ms"], o["low_t20_ms"], m["low_t20_ms"],
        o["bands20"], m["bands20"], o["oct63_db"], o["oct125_db"], m["oct63_db"], m["oct125_db"]))
A("")
A("W10 と第 1 段の線の数（残した音）:")
A("")
A("| 音 | 倍音 dB（≥ −7）| 小さなスピーカー dB（≥ −3）| 40〜120 Hz %（≤ 55）| 2〜5 kHz %（≤ 45）| > 5 kHz %（≤ 15）| 立ち上がり ms | 山 ms | 伸び % | 平らさ | 重心 Hz | 低 < 250 Hz % | 鳴る長さ ms | 真の最大 dBTP |")
A("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
for s in PART["sounds"]:
    n = s["name"]; m = jp[n]["m"]; c = CP["rows"][n]["m"]
    A("| `%s`%s | %.1f | %.1f | %.0f | %.0f | %.0f | %.0f | %.0f | %.0f | %.2f | %.0f | %.0f | %.0f | %.1f |" % (
        n, "（光）" if S1SPEC[n].get("lang") == "energy" else "", m["harm_db"], m["small_drop"], m["sub_pct"], m["harsh_pct"], m["high_pct"], c["attack_ms"], c["peak_ms"], 100 * c["sustain"], c["flat"], c["centroid"], 100 * c["lo"], c["audible_ms"], c["tpeak"]))
A("")
A("- 「（光）」= 第 1 段の言葉が「光とエネルギー」の 6 音 = C9（立ち上がり ≥ 15 ms **か** 伸び ≥ 60 パーセント・平らさ ≤ 0.40・重心 300 Hz〜3 kHz）。6 音とも線の内。こもり（C4 = 低 ≥ 80 パーセント かつ 2 kHz より上 < 3 パーセント）は 12 音とも遠い（低 < 250 Hz は最大 {:.0f} パーセント）。".format(max(100 * CP["rows"][s["name"]]["m"]["lo"] for s in PART["sounds"])))
A("")
A("段（ファイルのまま = W5〜W7 の土台）:")
A("")
A("| 音 | 大きさ LUFS（目標）| low_db 第 1 段 → 第 2 段 | punch 第 1 段 → 第 2 段 |")
A("|---|---|---|---|")
for s in PART["sounds"]:
    n = s["name"]; m = jp[n]["m"]; o = S1F[n]
    A("| `%s` | %.2f（%s）| %.1f → %.1f | %.1f → %.1f |" % (n, m["file_lufs"], s["target_lufs"], o["low_db"], m["file_low_db"], o["punch_db"], m["file_punch_db"]))
A("")
mxl = max((jp[s["name"]]["m"]["file_low_db"], s["name"]) for s in PART["sounds"] if s["group"] != "ult")
mxp = max((jp[s["name"]]["m"]["file_punch_db"], s["name"]) for s in PART["sounds"] if s["group"] != "ult")
A("- W7 の low と punch の側（打つ奥の手が、奥の手でない音より 2 dB 上）: この群の奥の手でない 9 音の最大 = low %.1f（`%s`）・punch %.1f（`%s`）= strike の打つ奥の手の邪魔にはならない高さ（hits の `hit_taken` が low −8.5・punch −5.4 で上に居る）。" % (mxl[0], mxl[1], mxp[0], mxp[1]))
A("")
open(os.path.join(W, "report_auto.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
# C8 tables
L2 = []
B = L2.append
B("## 5. 聞き分け（第 1 段の C8 = r_spec ≥ 0.95 かつ r_env ≥ 0.90 かつ 長さの比 ≤ 1.25 が「近すぎる」）")
B("")
B("群の中（残した 12 音・近い順の上位）:")
B("")
B("| 組 | 対 | r_spec | r_env | 長さの比 | 判定 |")
B("|---|---|---:|---:|---:|---|")
rows = [r for r in CP["c8"] if "(s1)" not in r["a"] and "(s1)" not in r["b"]]
for sn in ("技", "右"):
    rr = sorted([r for r in rows if r["set"] == sn], key=lambda r: max(0.95 - r["r_spec"], 0.90 - r["r_env"], r["ratio"] - 1.25))[:5]
    for r in rr:
        B("| %s | `%s` ↔ `%s` | %.2f | %.2f | %.2f | %s |" % ("技（この群の 7）" if sn == "技" else "右クリック 5", r["a"], r["b"], r["r_spec"], r["r_env"], r["ratio"], "🔴 近すぎる" if r["close"] else "通る"))
B("")
B("ほかの群（strike の残した音のうち C8 の「技」の組に居る %d 音 = `assets/audio/cc/new2_strike/`・2026-11-28 %s の版・読むだけ）との上位。近すぎる組 %d / %d:" % (XI["n_other"], "・".join(XI["mtimes"]), sum(1 for r in XS if r["close"]), len(XS)))
B("")
B("| 対 | r_spec | r_env | 長さの比 | 余白（線までの近い方）| 判定 |")
B("|---|---:|---:|---:|---:|---|")
for r in XS[:8]:
    B("| `%s` ↔ `%s` | %.2f | %.2f | %.2f | %.2f | %s |" % (r["a"], r["b"], r["r_spec"], r["r_env"], r["ratio"], r["margin"], "🔴 近すぎる" if r["close"] else "通る"))
B("")
open(os.path.join(W, "report_c8.md"), "w", encoding="utf-8").write("\n".join(L2) + "\n")
print("ok", nfw, nitems, nfc)
