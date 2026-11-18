# -*- coding: utf-8 -*-
"""C-4H 段 7（設計の役）: 参照の結晶の樹の棘を 1 本ずつ追う（画素の線）。
   ① 要 O のまわりの弧（半径 r0〜r1）で明るい並びの中心を拾う（ref_radial.py と同じ）
   ② 隣の半径の並びを「画素の距離」でつなぐ = 筋（棘 1 本の候補）。筋の点に直線を当てる（主成分）
   ③ 直線に沿って外へ進み、明るさが切れた所 = 先端（枠に当たったら「切れた」= 長さは下限）
   ④ 直線を軸の鉛直の線 x = Xc まで延ばした点 = 棘が出る高さ（投影）
   🔴 参照の画素は読むだけ。出力 = 表（JSON / テキスト）と scratch への枚。
   py -3 -X utf8 ref_spikes.py <框 png> <Ox> <Oy> <r0> <r1> <dr> <閾値 L> <Xc> <基準の高さ y（台座の上面）> <出力の頭（拡張子なし）> [<角の範囲 a0 a1>] [<除く矩形 x0,y0,x1,y1;...>]"""
import json
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

a = sys.argv[1:]
src = a[0]
Ox, Oy, r0, r1, dr, thr, Xc, Yp = (float(v) for v in a[1:9])
out = a[9]
A0, A1 = (float(a[10]), float(a[11])) if len(a) > 11 else (-89.0, 89.0)
excl = []
if len(a) > 12 and a[12]:
    for q in a[12].split(";"):
        excl.append(tuple(float(v) for v in q.split(",")))
im = np.asarray(Image.open(src).convert("RGB")).astype(np.float64)
H, W = im.shape[:2]
L = 0.2126 * im[..., 0] + 0.7152 * im[..., 1] + 0.0722 * im[..., 2]
M = L > thr
for (x0, y0, x1, y1) in excl:
    M[int(y0):int(y1), int(x0):int(x1)] = False
DA = 0.2
angs = np.arange(A0, A1 + 1e-9, DA)


def runs_at(r):
    xs = Ox + r * np.sin(np.radians(angs))
    ys = Oy - r * np.cos(np.radians(angs))
    ok = (xs >= 0) & (xs < W - 1) & (ys >= 0) & (ys < H - 1)
    v = np.zeros(len(angs), bool)
    v[ok] = M[np.round(ys[ok]).astype(int), np.round(xs[ok]).astype(int)]
    out_ = []
    k = 0
    while k < len(v):
        if v[k]:
            j = k
            while j + 1 < len(v) and v[j + 1]:
                j += 1
            wpx = r * math.radians(angs[j] - angs[k] + DA)
            if 2.0 <= wpx <= 60.0:
                ac = 0.5 * (angs[k] + angs[j])
                out_.append((ac, wpx, Ox + r * math.sin(math.radians(ac)), Oy - r * math.cos(math.radians(ac))))
            k = j + 1
        else:
            k += 1
    return out_


tracks = []      # [{"pts": [(r, ang, w, x, y)], "open": bool}]
r = r0
while r <= r1 + 1e-9:
    cur = runs_at(r)
    used = set()
    for t in tracks:
        if not t["open"]:
            continue
        lr, la, lw, lx, ly = t["pts"][-1]
        best, bd = None, 1e9
        for i, (ac, w, x, y) in enumerate(cur):
            if i in used:
                continue
            d = math.hypot(x - lx, y - ly)
            # 次の半径の点は、前の点から「半径の差」+ 幅の半分 + 3px の内（棘の傾きを許す）
            if d < dr * 1.6 + 0.5 * max(w, lw) + 3.0 and d < bd:
                best, bd = i, d
        if best is None:
            t["miss"] = t.get("miss", 0) + 1
            if t["miss"] >= 2:
                t["open"] = False
        else:
            used.add(best)
            ac, w, x, y = cur[best]
            t["pts"].append((r, ac, w, x, y))
            t["miss"] = 0
    for i, (ac, w, x, y) in enumerate(cur):
        if i not in used:
            tracks.append({"pts": [(r, ac, w, x, y)], "open": True})
    r += dr
res = []
for t in tracks:
    P = np.array([(p[3], p[4]) for p in t["pts"]])
    if len(P) < 4:
        continue
    c = P.mean(0)
    u, s, vt = np.linalg.svd(P - c)
    d = vt[0]
    if np.dot(d, P[-1] - P[0]) < 0:
        d = -d
    # 先端: 最後の点から直線に沿って外へ。明るさが 3px 続けて切れた所 = 先端・枠に当たった = 切れた
    p = P[-1].copy()
    proj = c + d * np.dot(p - c, d)
    q = proj.copy()
    cut = False
    gap = 0
    last_on = q.copy()
    for _ in range(400):
        q = q + d
        xi, yi = int(round(q[0])), int(round(q[1]))
        if not (0 <= xi < W and 0 <= yi < H):
            cut = True
            break
        if M[yi, xi]:
            gap = 0
            last_on = q.copy()
        else:
            gap += 1
            if gap >= 3:
                break
    tip = last_on
    if cut:
        tip = q - d
    # 軸の鉛直の線 x = Xc に交わる点（棘の出る高さ）
    if abs(d[0]) > 1e-6:
        tt = (Xc - c[0]) / d[0]
        yx = c[1] + d[1] * tt
    else:
        yx = float("nan")
    ang = math.degrees(math.atan2(d[0], -d[1]))      # 鉛直の上から（右 +）
    wmed = float(np.median([p_[2] for p_ in t["pts"]]))
    res.append({"n": len(P), "r_first": t["pts"][0][0], "r_last": t["pts"][-1][0], "ang_deg": round(ang, 1),
                "tip": [round(float(tip[0]), 1), round(float(tip[1]), 1)], "cut": cut, "y_at_axis": round(float(yx), 1),
                "len_from_axis_px": round(float(math.hypot(tip[0] - Xc, tip[1] - yx)), 1), "tip_h_px": round(float(Yp - tip[1]), 1),
                "emerge_h_px": round(float(Yp - yx), 1), "w_med_px": round(wmed, 1),
                "rms_px": round(float(np.sqrt(np.mean(((P - c) @ np.array([-d[1], d[0]])) ** 2))), 2)})
res.sort(key=lambda q: q["ang_deg"])
lines = ["[REF-SPIKES] %s ｜ 要 O (%.0f, %.0f)・半径 %.0f〜%.0f・閾値 L > %.0f・軸の線 x = %.1f・基準 y = %.1f（台座の上面）・角の範囲 %.0f〜%.0f°・除く矩形 %d" % (
    src, Ox, Oy, r0, r1, thr, Xc, Yp, A0, A1, len(excl))]
lines.append("  # ｜ 角° ｜ 先端 (x, y) ｜ 切れた ｜ 先端の高さ px ｜ 軸の線に交わる高さ px ｜ 軸から先端の長さ px ｜ 幅の中央 px ｜ 点 ｜ 直線からのずれ rms")
for i, q in enumerate(res):
    lines.append("  %2d ｜ %+6.1f ｜ (%6.1f, %6.1f) ｜ %s ｜ %6.1f ｜ %6.1f ｜ %6.1f ｜ %5.1f ｜ %3d ｜ %.2f" % (
        i, q["ang_deg"], q["tip"][0], q["tip"][1], "切" if q["cut"] else "  ", q["tip_h_px"], q["emerge_h_px"], q["len_from_axis_px"], q["w_med_px"], q["n"], q["rms_px"]))
print("\n".join(lines))
json.dump({"src": src, "O": [Ox, Oy], "thr": thr, "Xc": Xc, "Yp": Yp, "spikes": res}, open(out + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
open(out + ".txt", "w", encoding="utf-8").write("\n".join(lines) + "\n")
if len(a) > 13 and a[13]:
    img = Image.open(src).convert("RGB")
    dd = ImageDraw.Draw(img)
    for i, q in enumerate(res):
        tx, ty = q["tip"]
        dd.line([(Xc, Yp - q["emerge_h_px"]), (tx, ty)], fill=(255, 60, 60) if not q["cut"] else (255, 200, 0), width=1)
        dd.text((tx + 2, ty), str(i), fill=(255, 255, 0))
    dd.line([(Xc, 0), (Xc, H)], fill=(0, 255, 0), width=1)
    dd.line([(0, Yp), (W, Yp)], fill=(0, 255, 0), width=1)
    img.save(a[13])
