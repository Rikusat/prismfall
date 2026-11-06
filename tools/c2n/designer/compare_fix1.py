# -*- coding: utf-8 -*-
"""C-2N 直し 2 の前後（直し 1 の設計を今の道具と同じ框で描いた out_default_fix1b → 直し 2 の out_default）を、両方の出力から機械で並べる。
   項目ごと（(1)〜(9)）に計器の行を入れる。手で写さない。py -3 -X utf8 compare_fix1.py → compare_fix1.md"""
import io
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, "..", "kit"))
sys.path.insert(0, H)
import c2n_kit as K  # noqa: E402
import c2n_post as PO  # noqa: E402

A, B = "out_default_fix1b", "out_default"
BLUE = ("d1", "d2", "d3", "d4", "d5", "d2m", "d3m", "d6", "d7")
ALL = [n for b in BLUE for n in (b, b + "R")]


def J(d, f):
    p = os.path.join(H, d, f)
    return json.load(io.open(p, encoding="utf-8")) if os.path.exists(p) else None


def Y(L):
    return ((L + 16.0) / 116.0) ** 3


def dE(d, nm, g="core", ring_px=14):
    """【この表で足した派生の数・道具の計器ではない】型抜きの中と、まわりの輪（glow_stats と同じ 14px）の平均の Lab の差 ΔE*ab = 明るさだけでなく色で読めるか"""
    r = os.path.join(H, d, "render")
    p, mp = os.path.join(r, nm + "_bloom.png"), os.path.join(r, "%s__%s.png" % (nm, g))
    if not (os.path.exists(p) and os.path.exists(mp)):
        return None
    im = Image.open(p).convert("RGB")
    mk = Image.open(mp).convert("L").resize(im.size, Image.NEAREST)
    m = np.asarray(mk) > 127
    if m.sum() < 20:
        return None
    ring = (np.asarray(mk.filter(ImageFilter.MaxFilter(2 * ring_px + 1))) > 127) & ~m
    L, a, b = PO._lab(np.asarray(im))
    c1 = np.array([L[m].mean(), a[m].mean(), b[m].mean()])
    c2 = np.array([L[ring].mean(), a[ring].mean(), b[ring].mean()])
    return float(np.linalg.norm(c1 - c2))


def fg(v, h=True):
    if not v or "L" not in v:
        return "写らない"
    return "%.0f・%.0f・%s%.0f%%・%+.0f" % (v["L"], v["C"], ("%.0f°・" % v["h"]) if (h and v.get("h") is not None) else "", 100 * v["blown"], v["dL"] or 0)


def ok(b):
    return "✅" if b else "🔴"


def main():
    MA, MB = J(A, "view_masks.json"), J(B, "view_masks.json")
    FA, FB = J(A, "view_fair.json"), J(B, "view_fair.json")
    NA, NB = J(A, "numbers.json"), J(B, "numbers.json")
    out = []
    W = out.append
    W("# C-2N 直し 2 — 前後の表（機械で作った = `designer\\compare_fix1.py`）")
    W("")
    W("- 前 = `designer\\out_default_fix1b\\`（直し 1 の設計 `design_default_fix1.py` を、今の道具〔型抜き struct・発光の色相〕と直し 2 の框 d2m・d3m・d6・d7 を足して描いた物）/ 後 = `designer\\out_default\\`（直し 2 の `design_default.py`）。どちらも 1600 × 900・32。")
    W("- 框の位置は `fix2_cams.py`（両方の設計が読む）= 同じ所の比べ。赤の框（名 + R）は陣営の写し（y → −y）。")
    W("")
    # ---------------- (1)
    W("## (1) 構造物の面（`[C2N-STRUCT]` = 型抜き COVER・WALL・TRIM・BRIDGE・PIER・CLIFF・CRADLE の画素の L*）— 目安 = 全框で p10 ≥ 20・L* 20 未満 ≤ 5%")
    W("")
    W("| 框 | 前 中央値 / p10 / 20 未満 / 画面の % | 後 中央値 / p10 / 20 未満 / 画面の % | 後 |")
    W("|---|---|---|---|")
    worst = {"p10": 999.0, "d20": 0.0}
    for nm in ALL:
        a, b = FA["struct"].get(nm), FB["struct"].get(nm)
        if not b:
            continue
        worst["p10"] = min(worst["p10"], b["p10"])
        worst["d20"] = max(worst["d20"], b["dark20"])
        if nm.endswith("R"):
            continue
        W("| %s | %.1f / %.1f / %.1f%% / %.1f%% | **%.1f / %.1f / %.1f%%** / %.1f%% | %s |" % (
            nm, a["med"], a["p10"], 100 * a["dark20"], 100 * a["frac"], b["med"], b["p10"], 100 * b["dark20"], 100 * b["frac"],
            ok(b["p10"] >= 20 and b["dark20"] <= 0.05)))
    wa = min(FA["struct"][n]["p10"] for n in ALL if n in FA["struct"])
    W("")
    W("- 全 18 框（赤を含む）の最小 p10: 前 %.1f → **後 %.1f** ／ L* 20 未満の最大: 前 %.1f%% → **後 %.1f%%**。" % (
        wa, worst["p10"], 100 * max(FA["struct"][n]["dark20"] for n in ALL if n in FA["struct"]), 100 * worst["d20"]))
    W("")
    # ---------------- (2)
    tbA = [MA[n]["glow"]["team"]["h"] for n in ("d1", "d2", "d3")]
    trA = [MA[n]["glow"]["team"]["h"] for n in ("d1R", "d2R", "d3R")]
    tbB = [MB[n]["glow"]["team"]["h"] for n in ("d1", "d2", "d3")]
    trB = [MB[n]["glow"]["team"]["h"] for n in ("d1R", "d2R", "d3R")]
    W("## (2) コアの発光（`[C2N-GLOW]` core = 型抜きの中の L*・彩度・色相〔Lab〕・白飛び・まわりとの差）— 目安 = 色相の差 青・赤それぞれ ≥ 40°・彩度 ≥ 25・白飛び ≤ 20%・差 ≥ +10")
    W("")
    W("- チームの色相（同じ回の走行の框の team の型抜き）: 前 青 %s / 赤 %s ・ 後 青 %s / 赤 %s。色相の差は、その回のチームの色相（3 框）の**いちばん近い物**との差。" % (
        "・".join("%.0f°" % x for x in tbA), "・".join("%.0f°" % x for x in trA), "・".join("%.0f°" % x for x in tbB), "・".join("%.0f°" % x for x in trB)))
    W("- ΔE = 型抜きの中と、まわりの輪の平均の Lab の差（【この表で足した派生の数・道具の計器ではない】= 明るさの差が小さい逆光の框でも色で読めるか）。")
    W("")
    W("| 框 | 前 L*・彩度・色相・白飛び・差 | 前 色相の差 青 / 赤 | 後 L*・彩度・色相・白飛び・差 | 後 色相の差 青 / 赤 | ΔE 前 → 後 | 後 |")
    W("|---|---|---|---|---|---|---|")
    for nm in BLUE:
        a, b = MA[nm]["glow"]["core"], MB[nm]["glow"]["core"]

        def hd(v, tb, tr):
            return min(abs(v["h"] - x) for x in tb), min((x - v["h"]) % 360 for x in tr)
        da, db = hd(a, tbA, trA), hd(b, tbB, trB)
        good = db[0] >= 40 and db[1] >= 40 and b["C"] >= 25 and b["blown"] <= 0.20 and b["dL"] >= 10
        ea, eb = dE(A, nm), dE(B, nm)
        W("| %s | %s | %.0f° / %.0f° | **%s** | **%.0f° / %.0f°** | %.0f → %.0f | %s |" % (nm, fg(a), da[0], da[1], fg(b), db[0], db[1], ea or 0, eb or 0,
                                                                     ok(good) + ("" if good else "（%s）" % "・".join(x for x, c in (("色相", db[0] < 40 or db[1] < 40), ("彩度 %.1f" % b["C"], b["C"] < 25), ("白飛び", b["blown"] > 0.2), ("差 %+.1f" % b["dL"], b["dL"] < 10)) if c))))
    W("")
    W("- 結晶（crystal）の色相: 前 %s → 後 %s（コアと同じ菫の仲間 = コアは結晶の山の主）。" % (
        "〜".join("%.0f°" % x for x in (min(MA[n]["glow"]["crystal"]["h"] for n in BLUE), max(MA[n]["glow"]["crystal"]["h"] for n in BLUE))),
        "〜".join("%.0f°" % x for x in (min(MB[n]["glow"]["crystal"]["h"] for n in BLUE), max(MB[n]["glow"]["crystal"]["h"] for n in BLUE)))))
    W("")
    # ---------------- (3)
    W("## (3) 盤面の中の結晶（型抜き crystal = CRYSTAL・GLOW_V の画面の %）と結晶の発光")
    W("")
    W("| 框 | 結晶の画面の % 前 → 後 | 結晶の発光 前（L*・彩度・色相・白飛び・差） | 後 |")
    W("|---|---|---|---|")
    for nm in BLUE:
        a, b = MA[nm], MB[nm]
        W("| %s | %.2f%% → **%.2f%%** | %s | %s |" % (nm, 100 * a["crystal"]["frac"], 100 * b["crystal"]["frac"], fg(a["glow"]["crystal"]), fg(b["glow"]["crystal"])))
    W("")
    W("- 経路と対称（numbers.txt）= 直し 1 と同じか: " + " ・ ".join(
        "%s %.1f → %.1f m（青 / 赤 %+.2f%%）" % (s["name"], [x for x in NA["symmetry"] if x["name"] == s["name"]][0]["A"], s["A"], 100 * s["diff"]) for s in NB["symmetry"]) +
      " ｜ 走れる面 %.0f → %.0f m²" % (NA["area"], NB["area"]))
    W("")
    # ---------------- (4)
    W("## (4) 遠景（型抜き far = RIDGE1〜3・CLOUD・ROCK・WATER）と空 — 目安 = D1 の遠景 %（直し 1 = 8.4%）を大きく下げない")
    W("")
    W("| 框 | 遠景の画面の % 前 → 後（上から %） | 空の画面の % 前 → 後 |")
    W("|---|---|---|")
    for nm in BLUE:
        a, b = MA[nm], MB[nm]
        W("| %s | %.1f%% → **%.1f%%**（%s〜%s%%） | %.1f%% → %.1f%% |" % (nm, 100 * a["far"]["frac"], 100 * b["far"]["frac"], b["far"]["bbox"][2], b["far"]["bbox"][3],
                                                            100 * a["sky"]["frac"], 100 * b["sky"]["frac"]))
    W("")
    # ---------------- (5)
    import design_default as D
    BD = D.make("N1")
    oi = BD.outer_info
    W("## (5) 外の水道橋の環（見えだけ・走れない）")
    W("")
    W("| | 前（直し 1） | 後（直し 2） |")
    W("|---|---|---|")
    W("| 形 | 一続きの床の環 r 209〜221（幅 12m・360°・z 0）+ 橋脚 | 切れ目のある廃墟の弧（南西の 1/4 に 4 弧 × 4 = 16 弧・切れ目 = 滝・拠点・東西の軸）・細い梁（幅 2.4m）・梁は約 7 割だけ残る・弧ごとに高さ z +4〜+9 |")
    W("| 弧が覆う角度 | 360° | %.0f°（%.0f%%） |" % (oi["arc_deg"], 100 * oi["arc_deg"] / 360.0))
    W("| 平らな上面の面積（道に見える面） | %.0f m²（π(221² − 209²)） | %.0f m²（梁 %d 本・長さ計 %.0f m × 幅 2.4m） |" % (math.pi * (221 ** 2 - 209 ** 2), oi["top_area"], oi["beams"], oi["beam_len"]))
    W("| 橋脚 / 結晶 | 橋脚（16m おき） | 橋脚 %d・結晶の群生 %d（`outer_arcade`） |" % (oi["piers"], sum(c["copies"] for c in BD.crys if c["kind"] == "outer_arcade")))
    NR = J("out_n1r", "numbers.json")
    if NR:
        r = [x for x in NR["routes"] if x["name"] == "outer_W" and x["team"] == "A"][0]
        W("")
        W("- **N1R（外環も走れる案・Ric の裁定 R2 の材料・`designer\\out_n1r\\`）**: 走れる面 %.0f m²（1 機 %.0f m²・N1 は %.0f / %.0f）・外環を通る経路 outer_W（青の出撃点 → 外環 → 西の門 → サブ拠点 西 → 制圧エリアの縁）%.1f m（中央比 %+.0f%%）・D（A / O / S / D）%s s = 帯（21.4〜34.4s）の %s。中央・側面の経路は N1 と同じ（%s）。" % (
            NR["area"], NR["per_machine"], NB["area"], NB["per_machine"], r["L"], 100 * r["vs_center"], " / ".join("%.1f" % x["D"] for x in r["roles"]),
            "外（上限を超える）" if r["roles"][-1]["D"] > 34.4 else "中",
            " ・ ".join("%s %.1f m" % (x["name"], x["L"]) for x in NR["routes"] if x["team"] == "A" and x["name"] != "outer_W")))
    W("")
    # ---------------- (6)
    W("## (6) 拠点の灯（前 = 点光 2・影あり〔直し 1 の絵〕/ 後 = 点光なし・拠点の床と尖塔の発光）— 目安 = d1 / d1R のチーム色 彩度 ≥ 25・白飛び ≤ 20%・差 ≥ +10、陣営の差（全組）≤ ±3%")
    W("")
    W("| 框 | チーム色 前（L*・彩度・色相・白飛び・差） | 後 | 後 |")
    W("|---|---|---|---|")
    for nm in ("d1", "d1R", "d2", "d2R", "d3", "d3R"):
        a, b = MA[nm]["glow"]["team"], MB[nm]["glow"]["team"]
        good = b and "L" in b and b["C"] >= 25 and b["blown"] <= 0.2 and b["dL"] >= 10
        W("| %s | %s | **%s** | %s |" % (nm, fg(a), fg(b), ok(good) if nm in ("d1", "d1R") else "（参考）"))
    W("")
    W("| 組 | 陣営の差 前 → 後 | 赤を反転して重ねた差 前 → 後 |")
    W("|---|---|---|")
    mx = 0.0
    for nm in BLUE:
        pa, pb = FA["pairs"].get(nm), FB["pairs"].get(nm)
        if pa and pb:
            mx = max(mx, abs(pb["diff_pct"]))
            W("| %s | %+.1f%% → **%+.1f%%** | %.1f → %.1f |" % (nm, pa["diff_pct"], pb["diff_pct"], pa["flip_mad"], pb["flip_mad"]))
    W("")
    W("- 陣営の差の最大（後）= %.1f%% %s" % (mx, ok(mx <= 3.0)))
    W("")
    # ---------------- (7)
    W("## (7) 西 / 東の明るさ（`[C2N-SIDE]` = 框の平均の L*〔空とチーム色を除く〕・p10・L* 12 未満の潰れ）— 主な計器 = 弧の 50% の d2m（西）/ d3m（東）")
    W("")
    W("| 側 | 框 | 前 L*（p10・潰れ） | 後 L*（p10・潰れ） | 後 構造物の面 p10 |")
    W("|---|---|---|---|---|")
    for t, lab in (("A", "青"), ("B", "赤")):
        for side in ("W", "E"):
            for (nm, fa), (_, fb) in zip(FA["sides"][t][side], FB["sides"][t][side]):
                W("| %s %s | %s | %.1f（%.1f・%.1f%%） | **%.1f（%.1f・%.1f%%）** | %.1f |" % (
                    lab, {"W": "西（明るい道）", "E": "東（暗い道）"}[side], nm, fa["L"], fa["L_p10"], 100 * fa["dark"], fb["L"], fb["L_p10"], 100 * fb["dark"],
                    FB["struct"][nm]["p10"]))
    W("")

    def ratio(F, w, e):
        dw = dict(F["sides"]["A"]["W"])[w]["L"]
        de = dict(F["sides"]["A"]["E"])[e]["L"]
        return 100.0 * (Y(de) / Y(dw) - 1.0), dw, de
    for w, e in (("d2m", "d3m"), ("d2", "d3")):
        ra, rb = ratio(FA, w, e), ratio(FB, w, e)
        W("- 東 / 西（%s / %s・輝度の比）: 前 %+.0f%%（L* %.1f / %.1f）→ **後 %+.0f%%（L* %.1f / %.1f）** = 西が明るい %s" % (e, w, ra[0], ra[2], ra[1], rb[0], rb[2], rb[1], ok(rb[0] < 0)))
    e = dict(FB["sides"]["A"]["E"])
    W("- 暗い側で確かめるのに困らないか（後）: 東の框の p10 %s・潰れ %s・構造物の面 p10 %s %s" % (
        " / ".join("%s %.1f" % (n, f["L_p10"]) for n, f in e.items()), " / ".join("%s %.1f%%" % (n, 100 * f["dark"]) for n, f in e.items()),
        " / ".join("%s %.1f" % (n, FB["struct"][n]["p10"]) for n in e), ok(all(f["L_p10"] >= 20 and f["dark"] == 0 for f in e.values()) and all(FB["struct"][n]["p10"] >= 20 for n in e))))
    W("")
    # ---------------- (8)
    W("## (8) 逆光の框 d6（東のサブ拠点の出撃点 → 西 = 太陽の方位）・d7（南東の衛星 → コア）")
    W("")
    W("| 框 | コア 前（L*・彩度・色相・白飛び・差） | コア 後 | ΔE 前 → 後 | 構造物の面 p10・20 未満 前 → 後 | 框の p10・潰れ 前 → 後 | 道の L* 前 → 後 |")
    W("|---|---|---|---|---|---|---|")
    for nm in ("d6", "d7"):
        a, b = MA[nm]["glow"]["core"], MB[nm]["glow"]["core"]
        sa, sb = FA["struct"][nm], FB["struct"][nm]
        fa = K  # noqa
        pa = PO.frame_L(os.path.join(H, A, "render", nm + ".png"), os.path.join(H, A, "render", nm + "__sky.png"))
        pb = PO.frame_L(os.path.join(H, B, "render", nm + ".png"), os.path.join(H, B, "render", nm + "__sky.png"))
        W("| %s | %s | **%s** | %.0f → %.0f | %.1f・%.1f%% → **%.1f・%.1f%%** | %.1f・%.1f%% → **%.1f・%.1f%%** | %.1f → %.1f |" % (
            nm, fg(a), fg(b), dE(A, nm) or 0, dE(B, nm) or 0, sa["p10"], 100 * sa["dark20"], sb["p10"], 100 * sb["dark20"],
            pa["L_p10"], 100 * pa["dark"], pb["L_p10"], 100 * pb["dark"], FA["road"][nm]["med"], FB["road"][nm]["med"]))
    W("")
    W("- 太陽の余白: 加速時の画面の上端 +%.1f°（道具の定数 CAM_TOP_EL_BOOST）+ 揺れ 0.5° = +%.1f° と太陽の仰角 %.0f° の差 = **%.1f°**（カメラの値〔俯角・画角・揺れ〕が変わると太陽が画面に入る）。" % (
        K.CAM_TOP_EL_BOOST, K.CAM_TOP_EL_BOOST + 0.5, NB["sun"]["el"], NB["sun"]["el"] - K.CAM_TOP_EL_BOOST - 0.5))
    W("")
    # ---------------- (9)
    import order_fix2 as O
    c = O.counts(BD)
    rows = O.order_rows(c)
    tot = sum(r[4] * r[5] for r in rows) + O.MACHINES + O.RELIC
    tot1 = sum(n * t for v in O.FIX1.values() for _, n, t in v) + O.MACHINES + O.RELIC
    W("## (9) 発注の区画")
    W("")
    W("- 前: 水道橋の区画 28（「gently curved」で弧に並べる）・胸壁の区画 44（「join seamlessly」でつなぐ）= Text to 3D の縦横比と曲がりが揃わず環が閉じない・継ぎ目が出る。")
    W("- 後: 水道橋の床板・溝・縁の光・アーチと胸壁は **手続き生成（弧に沿った押し出し）**。頼むのは単体の部品だけ（橋脚 %d・ひれの飾り %d・結晶の群生 大 %d / 中 %d ほか）= `order_fix2.md`。" % (c["pier"], c["fin"], c["clusterL"], c["clusterM"]))
    W("- 面数の合計の目安: 前 約 %.0f 万 → **後 約 %.0f 万**（%+.0f%%）。" % (tot1 / 1e4, tot / 1e4, 100.0 * (tot / tot1 - 1)))
    W("")
    # ---------------- 変わらないこと
    W("## 変えていないこと（確かめ）")
    W("")
    W("- 真上の框の道の L*（露出の規則 45 ± 3）: 前 %.1f → **後 %.1f** %s" % (FA["road"]["top"]["med"], FB["road"]["top"]["med"], ok(abs(FB["road"]["top"]["med"] - 45) <= 3)))
    W("- 太陽が画面に入る道のり（全経路・青 / 赤・加速時）: " + " ・ ".join("%s %.0f%%/%.0f%%（%.0f%%/%.0f%%）" % (s["name"], 100 * s["sunA"], 100 * s["sunB"], 100 * s["sunA_b"], 100 * s["sunB_b"]) for s in NB["symmetry"]))
    W("- 経路の帯: " + " ・ ".join("%s %s" % (r["name"], "✅" if (r["roles"][0]["D"] >= K.BAND[0] and r["roles"][-1]["D"] <= K.BAND[1]) else ("対象外（前進した出撃）" if r["kind"] == "fwd" else "🔴")) for r in NB["routes"] if r["team"] == "A"))
    io.open(os.path.join(H, "compare_fix1.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
