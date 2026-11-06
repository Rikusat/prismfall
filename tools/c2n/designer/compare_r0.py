# -*- coding: utf-8 -*-
"""批評 1 ラウンドの前後（out_default_r0 → out_default）を出力から機械で並べる"""
import io, json, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kit"))
import c2n_post as PO
H = os.path.dirname(os.path.abspath(__file__))
def J(d, f): return json.load(io.open(os.path.join(H, d, f), encoding="utf-8"))
def sky(d, nm):
    r = os.path.join(H, d, "render")
    im = np.asarray(Image.open(os.path.join(r, nm + ".png")).convert("RGB")); L = PO._lab(im)[0]
    hh, ww = L.shape
    sk = np.asarray(Image.open(os.path.join(r, nm + "__sky.png")).convert("L").resize((ww, hh), Image.NEAREST)) > 127
    far = np.asarray(Image.open(os.path.join(r, nm + "__far.png")).convert("L").resize((ww, hh), Image.NEAREST)) > 127
    return float(np.median(L[sk])), float(np.percentile(L[far], 90) - np.percentile(L[far], 10))
A, B = "out_default_r0", "out_default"
MA, MB = J(A, "view_masks.json"), J(B, "view_masks.json")
FA, FB = J(A, "view_fair.json"), J(B, "view_fair.json")
NA, NB = J(A, "numbers.json"), J(B, "numbers.json")
def fm(s):
    if not s or not s.get("bbox"): return "0%"
    return "%.1f%%（%d〜%d%%）" % (100 * s["frac"], s["bbox"][2], s["bbox"][3])
def fg(v):
    if not v or "L" not in v: return "写らない"
    return "%.0f・%.0f・%.0f%%・%+.0f" % (v["L"], v["C"], 100 * v["blown"], v["dL"] or 0)
print("| 框 | コア 前 → 後（画面の %・上から %） | 発光 コア 前 → 後（L*・彩度・白飛び・差） | チーム 後 | 結晶 後 | 空の L* 中央値 前 → 後 | 遠景の明暗の幅（p90−p10）前 → 後 | 道の L* 前 → 後 |")
print("|---|---|---|---|---|---|---|---|")
for nm in ("d1", "d1R", "d2", "d2R", "d3", "d3R", "d4", "d5"):
    a, b = MA.get(nm, {}), MB.get(nm, {})
    sa, sb = sky(A, nm), sky(B, nm)
    ra, rb = FA["road"].get(nm, {}), FB["road"].get(nm, {})
    print("| %s | %s → **%s** | %s → **%s** | %s | %s | %.1f → **%.1f** | %.1f → **%.1f** | %.1f → %.1f |" % (
        nm, fm(a.get("core")), fm(b.get("core")), fg(a.get("glow", {}).get("core")), fg(b.get("glow", {}).get("core")),
        fg(b.get("glow", {}).get("team")), fg(b.get("glow", {}).get("crystal")), sa[0], sb[0], sa[1], sb[1], ra.get("med", 0), rb.get("med", 0)))
print()
print("真上の框の道 L*: %.1f → **%.1f**（規則 45 ± 3）" % (FA["road"]["top"]["med"], FB["road"]["top"]["med"]))
print()
print("| 組 | 青 / 赤 の差 前 → 後 | 赤を反転して重ねた差 前 → 後 |")
print("|---|---|---|")
for nm in sorted(FB["pairs"]):
    pa, pb = FA["pairs"].get(nm), FB["pairs"].get(nm)
    print("| %s | %+.1f%% → **%+.1f%%** | %.1f → %.1f |" % (nm, pa["diff_pct"], pb["diff_pct"], pa["flip_mad"], pb["flip_mad"]))
print()
for t in ("A", "B"):
    def side(F):
        return " / ".join("%s側 L* %.1f（p10 %.1f・潰れ %.1f%%）" % (k, v[0][1]["L"], v[0][1]["L_p10"], 100 * v[0][1]["dark"]) for k, v in sorted(F["sides"][t].items()))
    print("- 左右（%s）: 前 %s → 後 %s" % ({"A": "青", "B": "赤"}[t], side(FA), side(FB)))
print()
print("| 経路 | 長さ 前 → 後 | 中央比 前 → 後 | D（A / O / S / D）後 | 帯 後 |")
print("|---|---|---|---|---|")
ra = {r["name"]: r for r in NA["routes"] if r["team"] == "A"}
for r in NB["routes"]:
    if r["team"] != "A": continue
    a = ra[r["name"]]
    lo, hi = r["roles"][0]["D"] >= 21.4, r["roles"][-1]["D"] <= 34.4
    band = "✅" if (lo and hi) else ("対象外（前進した出撃）" if r["kind"] == "fwd" else "🔴")
    print("| %s | %.1f → %.1f m | %s → %s | %s | %s |" % (r["name"], a["L"], r["L"], "%+.0f%%" % (100 * a["vs_center"]), "%+.0f%%" % (100 * r["vs_center"]),
          " / ".join("%.1f" % x["D"] for x in r["roles"]), band))
print()
print("対称（青 / 赤の経路）後: " + " ・ ".join("%s %+.2f%%" % (s["name"], 100 * s["diff"]) for s in NB["symmetry"]) +
      " ｜ 太陽が画面に入る道のり 後: " + " ・ ".join("%s %.0f%%/%.0f%%" % (s["name"], 100 * s["sunA"], 100 * s["sunB"]) for s in NB["symmetry"]))
print("走れる面 %.0f → %.0f m²・主戦場 1 機 %.0f → %.0f m²" % (NA["area"], NB["area"], NA["plaza_per_machine"], NB["plaza_per_machine"]))
