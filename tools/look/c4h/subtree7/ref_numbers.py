# -*- coding: utf-8 -*-
"""C-4H 段 7（設計の役）: 参照の結晶の樹の数を 1 つの表にする（ref_seeded.py の出力 2 框 + 台座・柱・襟・中心の棘の細りの画素の線）。
   🔴 参照の画素は読むだけ。出力 = 数（json / txt）だけ（追跡してよい）。
   H = 台座の上面 → 中心の棘の先（框の外 = 中心の棘の幅の細りを直線で延ばした 0 の所 = 上の推定 / 框の上端 = 下の限り）。
   py -3 -X utf8 ref_numbers.py <ref_001.png> <seed001.json> <seed017.json> <出力の頭>"""
import json
import math
import sys

import numpy as np
from PIL import Image

png, s1p, s17p, out = sys.argv[1:5]
im = np.asarray(Image.open(png).convert("RGB")).astype(np.float64)
L = 0.2126 * im[..., 0] + 0.7152 * im[..., 1] + 0.0722 * im[..., 2]
M = L > 95
Yp, Xc = 315.0, 627.0
lines = ["[REF-NUM] 参照の樹の数（ref_001 = 主・ref_017 = 確かめ）。座標 = ref_001 の画素（1280 × 720）・台座の上面 y %.0f・軸 x %.0f" % (Yp, Xc)]


def run_at(y, x0=590, x1=670, xc=627):
    row = M[y, x0:x1]
    c = xc - x0
    if not row[c]:
        return None
    a = c
    while a - 1 >= 0 and row[a - 1]:
        a -= 1
    b = c
    while b + 1 < len(row) and row[b + 1]:
        b += 1
    return a + x0, b + x0


# ---- 中心の棘の細り（襟の上 y 100 → 框の上端 y 4）→ 幅 0 の所 = 先の推定
ys, ws = [], []
for y in range(100, 3, -6):
    r = run_at(y)
    if r:
        ys.append(y)
        ws.append(r[1] - r[0] + 1)
k, b0 = np.polyfit(np.array(ys, float), np.array(ws, float), 1)      # 幅 = k y + b0
y_tip = -b0 / k
H_hi = Yp - y_tip
H_lo = Yp - 0.0
H = 0.5 * (H_hi + H_lo) + 0.25 * (H_hi - H_lo)       # 推定の中ほどより上（細りは先で速くなる = 直線の延長は上の限り）
lines.append("  中心の棘の幅: y 100 = %d px → y 4 = %d px（%d 点の直線・傾き %.3f px / 行）→ 幅 0 = y %.0f ｜ H（台座の上面 → 先）: 下の限り %.0f（框の上端）・上の推定 %.0f・採る値 %.0f px" % (
    ws[0], ws[-1], len(ys), k, y_tip, H_lo, H_hi, H))
# ---- 台座・柱・襟（画素の線 = 暗い並び / 明るい並びの端）
def dark_extent(y, thr=75.0, x0=480, x1=800):
    row = L[y, x0:x1]
    d = np.flatnonzero(row < thr)
    runs, s, p = [], d[0], d[0]
    for q in d[1:]:
        if q - p > 6:
            runs.append((s + x0, p + x0))
            s = q
        p = q
    runs.append((s + x0, p + x0))
    runs = [r for r in runs if r[1] - r[0] >= 8 and r[0] < Xc + 100 and r[1] > Xc - 100]
    return (min(r[0] for r in runs), max(r[1] for r in runs)) if runs else None


low = [dark_extent(y) for y in (328, 330, 334)]
up = [dark_extent(y) for y in (318, 320, 322)]
lw = float(np.median([r[1] - r[0] + 1 for r in low if r]))
uw = float(np.median([r[1] - r[0] + 1 for r in up if r]))
trunk = [run_at(y) for y in (246, 252, 258, 264)]
tw = float(np.median([r[1] - r[0] + 1 for r in trunk if r]))
num = {"H_px": H, "H_px_lo": H_lo, "H_px_hi": H_hi, "ped_low_w_px": lw, "ped_up_w_px": uw, "ped_h_px": 21.0, "trunk_w_px": tw,
       "collar_top_px": Yp - 119.0, "collar_bot_px": [Yp - 160.0, Yp - 150.0], "collar_w_px": 52.0, "center_w_collar_px": float(ws[0])}
lines.append("  台座: 下の段の幅 %.0f px・上の塊の幅 %.0f px・高さ 21 px（y 315〜336）｜ 柱の幅 %.0f px（y 246〜264）｜ 襟: 縁の上 y 119（%.0f px）・外の幅 52 px・盃の下 y 150〜160（%.0f〜%.0f px）" % (
    lw, uw, tw, num["collar_top_px"], num["collar_bot_px"][1], num["collar_bot_px"][0]))
# ---- 棘（2 框）
S1 = json.load(open(s1p, encoding="utf-8"))["spikes"]
S17 = {q["name"]: q for q in json.load(open(s17p, encoding="utf-8"))["spikes"]}
lines.append("  棘（ref_001 / ref_017・角 = 鉛直の上から右 +・高さ と 長さ = H を 1・≥ = 框で切れた = 下の限り）:")
lines.append("    名前 ｜ 段 ｜ 角° 001 / 017 ｜ 先の高さ ｜ 軸に交わる高さ ｜ 軸からの長さ ｜ 先の横")
rows = []
for q in S1:
    if not q.get("ok"):
        continue
    o = S17.get(q["name"], {})
    r = {"name": q["name"], "tier": q["tier"], "ang": q["ang_deg"], "ang17": o.get("ang_deg"), "cut": q["cut"],
         "tip_h_H": q["tip_h_px"] / H, "axis_h_H": q["axis_h_px"] / H, "len_H": q["len_axis_px"] / H, "tip_x_H": q["tip_dx_px"] / H}
    rows.append(r)
    lines.append("    %-5s ｜ %-6s ｜ %+6.1f / %s ｜ %s%.2f ｜ %.2f ｜ %s%.2f ｜ %+.2f" % (
        r["name"], r["tier"], r["ang"], ("%+6.1f" % r["ang17"]) if r["ang17"] is not None else "  -  ", "≥" if r["cut"] else " ", r["tip_h_H"], r["axis_h_H"],
        "≥" if r["cut"] else " ", r["len_H"], r["tip_x_H"]))
fan_long = [r for r in rows if r["tier"] == "fan" and (r["len_H"] >= 0.55 or r["cut"])]
outer = [r for r in fan_long if abs(r["ang"]) >= 45.0 and not r["cut"]]
env = float(np.mean([abs(r["ang"]) for r in fan_long if abs(r["ang"]) >= 45.0]))
fan_axis = [r["axis_h_H"] for r in rows if r["tier"] == "fan" and (r["len_H"] >= 0.55 or r["cut"])]
root = [r for r in rows if r["tier"] == "root"]
heart = [r for r in rows if r["tier"] == "heart"]
med = [r for r in rows if r["tier"] == "fan" and not (r["len_H"] >= 0.55 or r["cut"])]
summary = {
    "H_px": H, "envelope_deg": env, "fan_long": [{"name": r["name"], "ang": r["ang"], "cut": r["cut"], "len_H": round(r["len_H"], 3), "tip_h_H": round(r["tip_h_H"], 3)} for r in sorted(fan_long, key=lambda q: q["ang"])],
    "outer_tip_h": [round(min(r["tip_h_H"] for r in outer), 3), round(max(r["tip_h_H"] for r in outer), 3)],
    "fan_emerge_H": [round(float(np.min(fan_axis)), 3), round(float(np.median(fan_axis)), 3), round(float(np.max(fan_axis)), 3)],
    "medium": [{"name": r["name"], "ang": r["ang"], "len_H": round(r["len_H"], 3), "tip_h_H": round(r["tip_h_H"], 3)} for r in med],
    "heart": [{"name": r["name"], "ang": r["ang"], "len_H": round(r["len_H"], 3), "tip_h_H": round(r["tip_h_H"], 3)} for r in heart],
    "root": [{"name": r["name"], "ang": r["ang"], "tip_h_H": round(r["tip_h_H"], 3), "tip_x_H": round(r["tip_x_H"], 3)} for r in root],
    "root_tip_h_H": [round(min(r["tip_h_H"] for r in root if r["tip_h_H"] > 0.08), 3), round(max(r["tip_h_H"] for r in root), 3)],
    "root_span_H": round((max(r["tip_x_H"] for r in root) - min(r["tip_x_H"] for r in root)), 3),
    "ratios": {"collar_top_H": round(num["collar_top_px"] / H, 3), "collar_bot_H": [round(num["collar_bot_px"][1] / H, 3), round(num["collar_bot_px"][0] / H, 3)],
               "collar_rout_H": round(0.5 * num["collar_w_px"] / H, 4), "trunk_d_H": round(tw / H, 4), "center_d_H": round(num["center_w_collar_px"] / H, 4),
               "ped_low_w_H": round(lw / H, 3), "ped_up_w_H": round(uw / H, 3), "ped_h_H": round(21.0 / H, 4)},
    "visible_counts": {"fan_long": len(fan_long), "fan_medium": len(med), "heart": len(heart), "root": len(root)},
    "num": num,
}
crown = max(r["tip_x_H"] for r in rows if r["tier"] == "fan") - min(r["tip_x_H"] for r in rows if r["tier"] == "fan")
summary["crown_span_H_visible"] = round(crown, 3)
summary["ped_over_crown"] = round(lw / H / crown, 3)
lines.append("  まとめ（H = %.0f px を 1）:" % H)
lines.append("    扇の長い棘 見える %d 本（中心を除く）・包絡（外の棘の投影の角の平均）%.1f°・外の棘の先の高さ %.2f〜%.2f・扇の棘が軸に交わる高さ 最小 %.2f / 中央 %.2f / 最大 %.2f" % (
    len(fan_long), env, summary["outer_tip_h"][0], summary["outer_tip_h"][1], *summary["fan_emerge_H"]))
lines.append("    扇の中くらいの棘 %d 本（長さ %s）・心臓の短い棘 %d 本（長さ %s）・根元 %d 本（先の高さ %.2f〜%.2f・先の横の広がり %.2f）" % (
    len(med), " ".join("%.2f" % r["len_H"] for r in med), len(heart), " ".join("%.2f" % r["len_H"] for r in heart), len(root),
    summary["root_tip_h_H"][0], summary["root_tip_h_H"][1], summary["root_span_H"]))
lines.append("    襟の縁の上 %.2f・盃の下 %.2f〜%.2f・外の半径 %.3f ｜ 柱の径 %.3f・中心の棘の根元の径 %.3f ｜ 台座 下の段の幅 %.2f・上の塊 %.2f・高さ %.3f ｜ 冠の差し渡し（見えた先）%.2f・台座 ÷ 冠 %.2f" % (
    summary["ratios"]["collar_top_H"], *summary["ratios"]["collar_bot_H"], summary["ratios"]["collar_rout_H"], summary["ratios"]["trunk_d_H"], summary["ratios"]["center_d_H"],
    summary["ratios"]["ped_low_w_H"], summary["ratios"]["ped_up_w_H"], summary["ratios"]["ped_h_H"], crown, summary["ped_over_crown"]))
lines.append("  全周の本数の推定（1 視点 = 奥行きの向きは推定）: 横から見ると、向き φ と −φ（手前と奥）の棘は同じ投影の角に重なり、見る向きに倒れた棘は鉛直に寄る。"
             "見える別の向き n なら 全周 N は n 〜 2n（奥の棘が全部手前の棘に隠れる = 2n・奥に棘が無い = n）。")
for nm, n in (("扇の長い棘", len(fan_long)), ("扇の中くらい", len(med)), ("心臓", len(heart)), ("根元", len(root))):
    lines.append("    %s: 見える %d → 全周 %d〜%d" % (nm, n, n, 2 * n))
summary["full_ring_estimate"] = {"fan_long": [len(fan_long), 2 * len(fan_long)], "fan_medium": [len(med), 2 * len(med)], "heart": [len(heart), 2 * len(heart)], "root": [len(root), 2 * len(root)]}
summary["lines"] = lines
json.dump(summary, open(out + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
open(out + ".txt", "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("\n".join(lines))
