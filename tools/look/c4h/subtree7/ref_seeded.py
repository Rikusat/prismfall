# -*- coding: utf-8 -*-
"""C-4H 段 7（設計の役）: 参照の結晶の樹の棘を「目で選んだ種」から 1 本ずつ測る（画素の線）。
   種 = 棘 1 本につき (名前, 先端の近く (x, y), 軸の下の点 (x, y), 段〔root / heart / fan / center〕)。
   ① 種の 2 点を結ぶ向きに直交する断面を、先端の近くから下へ 4px おきに取り、種の線に最も近い明るい並びの中心を拾う（重なりで幅が跳ねた断面は捨てる）
   ② 中心の点に直線を当てる（主成分）= 投影の角（鉛直の上から・右 +）
   ③ 直線に沿って先端の外へ進み、明るさが 3px 続けて切れた所 = 先端（枠に当たった = 切れた = 長さは下限）
   ④ 直線を軸の線 x = Xc まで延ばした点 = 軸に交わる高さ（投影）
   🔴 参照の画素は読むだけ。出力 = 表（json / txt）と scratch の枚。
   py -3 -X utf8 ref_seeded.py <框 png> <種の json> <閾値 L> <Xc> <Yp（台座の上面）> <出力の頭> [<枚 png>]"""
import json
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

src, seeds_p = sys.argv[1], sys.argv[2]
thr, Xc, Yp = float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
out = sys.argv[6]
png = sys.argv[7] if len(sys.argv) > 7 else None
im = np.asarray(Image.open(src).convert("RGB")).astype(np.float64)
H, W = im.shape[:2]
L = 0.2126 * im[..., 0] + 0.7152 * im[..., 1] + 0.0722 * im[..., 2]
M = L > thr
seeds = json.load(open(seeds_p, encoding="utf-8"))


def section(c, n, half=30):
    """c を通り n の向きの断面で、c に最も近い明るい並び（中心, 幅）"""
    vals = []
    for s in range(-half, half + 1):
        q = c + n * s
        xi, yi = int(round(q[0])), int(round(q[1]))
        vals.append(bool(0 <= xi < W and 0 <= yi < H and M[yi, xi]))
    best = None
    k = 0
    while k < len(vals):
        if vals[k]:
            j = k
            while j + 1 < len(vals) and vals[j + 1]:
                j += 1
            mid = 0.5 * (k + j) - half
            if best is None or abs(mid) < abs(best[0]):
                best = (mid, j - k + 1)
            k = j + 1
        else:
            k += 1
    return best


res = []
for sd in seeds:
    name, tip0, low0, tier = sd["name"], np.array(sd["tip"], float), np.array(sd["low"], float), sd["tier"]
    d = low0 - tip0
    Ld = float(np.linalg.norm(d))
    d /= Ld
    n = np.array([-d[1], d[0]])
    pts, widths = [], []
    t = 3.0
    while t <= Ld:
        c = tip0 + d * t
        b = section(c, n, half=int(sd.get("half", 25)))
        if b is not None and abs(b[0]) <= sd.get("tol", 8.0):
            pts.append(c + n * b[0])
            widths.append(b[1])
        t += 4.0
    if len(pts) < 3:
        res.append({"name": name, "tier": tier, "ok": False})
        continue
    P = np.array(pts)
    wv = np.array(widths, float)
    # 重なりで幅が跳ねた断面を捨てる（幅の中央値の 1.8 倍を越える）
    keep = wv <= 1.8 * np.median(wv)
    P2 = P[keep] if keep.sum() >= 3 else P
    c0 = P2.mean(0)
    _, _, vt = np.linalg.svd(P2 - c0)
    u = vt[0]
    if np.dot(u, tip0 - c0) < 0:
        u = -u          # u = 先端へ向く
    # 先端: 先端の種の点を直線に落とし、外へ進む
    q = c0 + u * np.dot(tip0 - c0, u)
    # 種の先端より内から始める（種が先端の外に置かれていても拾えるように 10px 戻る）
    q = q - u * 10.0
    cut, gap, last_on = False, 0, q.copy()
    for _ in range(600):
        q = q + u * 0.5
        xi, yi = int(round(q[0])), int(round(q[1]))
        if not (0 <= xi < W and 0 <= yi < H):
            cut = True
            break
        # 先端の判定は軸の上の 3 画素の帯（細い先でも拾う）
        on = any(M[min(H - 1, max(0, int(round(q[1] + n_[1] * s)))), min(W - 1, max(0, int(round(q[0] + n_[0] * s))))] for n_ in (n,) for s in (-1, 0, 1))
        if on:
            gap = 0
            last_on = q.copy()
        else:
            gap += 1
            if gap >= 6:
                break
    tip = (q - u * 0.5) if cut else last_on
    if abs(u[0]) > 1e-6:
        tt = (Xc - c0[0]) / u[0]
        yx = c0[1] + u[1] * tt
    else:
        yx = float("nan")
    ang = math.degrees(math.atan2(u[0], -u[1]))
    rms = float(np.sqrt(np.mean(((P2 - c0) @ np.array([-u[1], u[0]])) ** 2)))
    res.append({"name": name, "tier": tier, "ok": True, "ang_deg": round(ang, 1), "tip": [round(float(tip[0]), 1), round(float(tip[1]), 1)], "cut": bool(cut),
                "tip_h_px": round(float(Yp - tip[1]), 1), "tip_dx_px": round(float(tip[0] - Xc), 1),
                "axis_h_px": round(float(Yp - yx), 1), "len_axis_px": round(float(math.hypot(tip[0] - Xc, tip[1] - yx)), 1),
                "w_med_px": round(float(np.median(wv)), 1), "w_max_px": round(float(wv[keep].max() if keep.any() else wv.max()), 1),
                "n": int(len(P2)), "rms_px": round(rms, 2), "seed_tip": sd["tip"], "seed_low": sd["low"]})
lines = ["[REF-SEEDED] %s ｜ 閾値 L > %.0f ｜ 軸の線 x = %.1f ｜ 台座の上面 y = %.1f ｜ 種 %d 本" % (src, thr, Xc, Yp, len(seeds))]
lines.append("  名前 ｜ 段 ｜ 角°（鉛直の上から・右 +）｜ 先端 (x, y) ｜ 切れた ｜ 先端の高さ px ｜ 先端の横 px ｜ 軸に交わる高さ px ｜ 軸からの長さ px ｜ 幅 中央 / 最大 px ｜ 点 ｜ rms")
for q in res:
    if not q["ok"]:
        lines.append("  %-6s ｜ %-6s ｜ 🔴 測れない（断面が拾えない）" % (q["name"], q["tier"]))
        continue
    lines.append("  %-6s ｜ %-6s ｜ %+6.1f ｜ (%6.1f, %6.1f) ｜ %s ｜ %6.1f ｜ %+6.1f ｜ %6.1f ｜ %6.1f ｜ %4.1f / %4.1f ｜ %3d ｜ %.2f" % (
        q["name"], q["tier"], q["ang_deg"], q["tip"][0], q["tip"][1], "切" if q["cut"] else "  ", q["tip_h_px"], q["tip_dx_px"], q["axis_h_px"], q["len_axis_px"],
        q["w_med_px"], q["w_max_px"], q["n"], q["rms_px"]))
print("\n".join(lines))
json.dump({"src": src, "thr": thr, "Xc": Xc, "Yp": Yp, "spikes": res}, open(out + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
open(out + ".txt", "w", encoding="utf-8").write("\n".join(lines) + "\n")
if png:
    img = Image.open(src).convert("RGB")
    dd = ImageDraw.Draw(img)
    col = {"root": (60, 255, 60), "heart": (255, 120, 0), "fan": (255, 50, 50), "center": (0, 200, 255)}
    for q in res:
        if not q["ok"]:
            continue
        tx, ty = q["tip"]
        dd.line([(Xc, Yp - q["axis_h_px"]), (tx, ty)], fill=col.get(q["tier"], (255, 255, 255)), width=1)
        dd.text((tx + 2, ty - 10), q["name"], fill=(255, 255, 0))
    dd.line([(Xc, 0), (Xc, H)], fill=(0, 255, 0), width=1)
    dd.line([(0, Yp), (W, Yp)], fill=(0, 255, 0), width=1)
    img.save(png)
