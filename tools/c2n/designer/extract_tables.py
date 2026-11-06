# -*- coding: utf-8 -*-
"""第 2 段の出力（numbers.json・view_masks.json・view_fair.json）から design_n1.md §9 の表を作る（数を手で写さない）。
   py -3 -X utf8 extract_tables.py > tables_stage2.md"""
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def load(d, f):
    p = os.path.join(HERE, d, f)
    return json.load(io.open(p, encoding="utf-8")) if os.path.exists(p) else None


def routes(d, title):
    N = load(d, "numbers.json")
    out = ["**%s**（%s・走れる面 %.0f m²・1 機 %.0f m²・主戦場 %.0f m² → 1 機 %.0f m²）" % (
        title, d, N["area"], N["per_machine"], N.get("plaza_area", 0), N.get("plaza_per_machine", 0)), "",
        "| 経路 | 長さ m | 中央比 | 最大勾配 | D（A / O / S / D）s | +8.5% の D s | 帯 | 太陽が画面に入る（青 / 赤・加速時） |",
        "|---|---:|---:|---:|---|---|---|---|"]
    sym = {s["name"]: s for s in N["symmetry"]}
    for r in N["routes"]:
        if r["team"] != "A":
            continue
        ds = " / ".join("%.1f" % x["D"] for x in r["roles"])
        dm = " / ".join("%.1f" % x["D_meas"] for x in r["roles"])
        lo, hi = r["roles"][0]["D"] >= 21.4, r["roles"][-1]["D"] <= 34.4
        band = "✅" if lo and hi else ("下限より短い（前進したリスポーン = 取った側の利）" if not lo else "🔴 上限")
        s = sym.get(r["name"], {})
        out.append("| %s | %.1f | %s | %.1f° | %s | %s | %s | %.0f%% / %.0f%%・%.0f%% / %.0f%% |" % (
            r["name"], r["L"], ("%+.0f%%" % (100 * r["vs_center"])) if r["vs_center"] is not None else "—", r["slope_max"], ds, dm, band,
            100 * s.get("sunA", 0), 100 * s.get("sunB", 0), 100 * s.get("sunA_b", 0), 100 * s.get("sunB_b", 0)))
    out.append("")
    out.append("対称（青 / 赤の経路の長さ）: " + " ・ ".join("%s %+.2f%%" % (s["name"], 100 * s["diff"]) for s in N["symmetry"]))
    return out


def masks(d):
    M = load(d, "view_masks.json")
    F = load(d, "view_fair.json")
    out = ["| 框 | コア（画面の %・上から %） | 遠景 | 空 | 発光 コア（L*・彩度・白飛び・差） | チーム | 結晶 | 道の L* |",
           "|---|---|---|---|---|---|---|---|"]

    def fm(s):
        if not s:
            return "—"
        if not s.get("bbox"):
            return "0%（写らない）"
        return "%.1f%%（%d〜%d%%）" % (100 * s["frac"], s["bbox"][2], s["bbox"][3])

    def fg(v):
        if not v or "L" not in v:
            return "写らない"
        return "%.0f・%.0f・%.0f%%・%+.0f" % (v["L"], v["C"], 100 * v["blown"], v["dL"] or 0)
    road = (F or {}).get("road", {})
    for nm in sorted(M):
        st = M[nm]
        g = st.get("glow", {})
        rd = road.get(nm)
        out.append("| %s | %s | %s | %s | %s | %s | %s | %s |" % (nm, fm(st.get("core")), fm(st.get("far")), fm(st.get("sky")),
                   fg(g.get("core")), fg(g.get("team")), fg(g.get("crystal")), ("%.1f" % rd["med"]) if rd else "—"))
    if road.get("top"):
        out.append("")
        out.append("真上の框の道の L* 中央値 = **%.1f**（p25 %.1f・p75 %.1f）= 露出の規則 45 ± 3" % (road["top"]["med"], road["top"]["p25"], road["top"]["p75"]))
    return out


def fair(d):
    F = load(d, "view_fair.json")
    out = ["| 組 | 青 L* | 赤 L* | 差 | 赤を左右反転して重ねた差 | 暗く潰れた画素 青 / 赤 |", "|---|---:|---:|---:|---:|---|"]
    for nm, ps in sorted(F["pairs"].items()):
        if ps:
            out.append("| %s / %sR | %.1f | %.1f | %+.1f%% | %.1f | %.1f%% / %.1f%% |" % (nm, nm, ps["LA"], ps["LB"], ps["diff_pct"], ps["flip_mad"], 100 * ps["darkA"], 100 * ps["darkB"]))
    out.append("")
    for team, sides in F["sides"].items():
        parts = []
        for k, v in sorted(sides.items()):
            for nm, f in v:
                parts.append("%s側 %s L* %.1f（p10 %.1f・潰れ %.1f%%）" % (k, nm, f["L"], f["L_p10"], 100 * f["dark"]))
        out.append("- 左右（%s）: %s" % ({"A": "青", "B": "赤"}[team], " ／ ".join(parts)))
    return out


if __name__ == "__main__":
    L = []
    for d, t in (("out_default", "既定案 N1"), ("out_alt", "別案 N2")):
        if load(d, "numbers.json"):
            L += routes(d, t) + [""] + masks(d) + [""] + fair(d) + [""]
    print("\n".join(L))
