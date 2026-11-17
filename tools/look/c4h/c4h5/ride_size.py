# -*- coding: utf-8 -*-
"""C-4H 段 5（Ric 2026-11-18「アサルトを小さくする」）: 乗っているカメラの同じ框で、機体が画面に占める大きさ（幅・高さ・画素の面積）を数える。

撮り方（1 本 = 1 ジョブ・同じランの中・框のリグ = chase = 製品のカメラ・HUD なし）:
  框ごとに状態を A → B1 … Bn → A2 と切り替える。状態の並び = --states に書く（「名前:出す/隠す」をカンマで）。
  胴体だけを隠す口 = xgear.CCShipHide 1（灯・当たり・カメラはそのまま）→ 同じ状態の「出す」と「隠す」の枚の差 = 胴体の画素。

  py -3 -X utf8 ride_size.py <枚の dir> <框の名前,…> --states "AS100:v,AS100:h,AS085:v,AS085:h,…,OP:v,OP:h" [--ref OP] [--thr 12,24]
  枚の名前 = frame_NN_<框>_A.png / _B1.png … / _A2.png（A = 並びの 1 つ目・A2 = A の取り直し）

数え方（決めてから撮る = 測る前に書いた）:
  ① 差の画素 = 出す枚と隠す枚の sRGB の差のどれかの成分 > しきい値（12 と 24 の 2 つで出す = 発光のにじみの影響を見せる）
  ② 幅 = 差の画素の x の 1〜99 百分位の幅・高さ = y の 1〜99 百分位の幅・面積 = 差の画素の数
  ③ 陰性対照: A2 と同じ状態の最初の枚の差 = 0 に近いこと / 隠した枚どうし（ASSAULT の倍率だけ違う = 同じカメラ）の差 = 0 に近いこと（= カメラが前のまま・背景が動いていない）
     状態の名前 WARM = 置いた直後の 1 枚（数えない）。撮る時はブルームと目の順応を切る（ShowFlag.Bloom 0・ShowFlag.EyeAdaptation 0 = 発光のにじみと露出の揺れを形に入れない）
  ④ 合わせ方（Ric「幅と高さ・画素の面積で合わせる」）: 倍率 K ごとの ln(幅比)・ln(高さ比)・ln(面積比)（比 = ASSAULT ÷ 参照 OPERATOR）を K で直線に補い、
     K* = 3 つの |ln 比| の最大が一番小さい K（0.005 刻み）。框ごとの K* と、框をまとめた K*（3 つの比を框で平均してから）を出す
"""
import argparse
import math
import os
import re
import sys

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ap = argparse.ArgumentParser()
ap.add_argument("shots")
ap.add_argument("frames")
ap.add_argument("--states", required=True)
ap.add_argument("--ref", default="OP")
ap.add_argument("--thr", default="12,24")
a = ap.parse_args()
states = [tuple(x.split(":")) for x in a.states.split(",")]
thrs = [int(t) for t in a.thr.split(",")]


def find(fr, idx, n):
    """idx 0 = A / 1..n-1 = B1.. / n = A2"""
    pat = re.compile(r"frame_\d+_%s_(A|A2|B\d*)\.png$" % re.escape(fr))
    want = "A" if idx == 0 else ("A2" if idx == n else ("B" if n == 2 else "B%d" % idx))
    for f in sorted(os.listdir(a.shots)):
        m = pat.search(f)
        if m and m.group(1) == want:
            return os.path.join(a.shots, f)
    return None


def img(p):
    return np.asarray(Image.open(p).convert("RGB")).astype(np.int16)


def diff_mask(p, q, t):
    return (np.abs(img(p) - img(q)).max(axis=2) > t)


def shape(mask):
    ys, xs = np.nonzero(mask)
    if len(xs) < 20:
        return 0.0, 0.0, int(len(xs))
    return float(np.percentile(xs, 99) - np.percentile(xs, 1)), float(np.percentile(ys, 99) - np.percentile(ys, 1)), int(len(xs))


def kval(name):
    """状態の名前 AS100 / AS085 … = ASSAULT の倍率 ×1.00 / ×0.85（3 桁 ÷ 100）。ほか（OP）= 参照"""
    m = re.match(r"AS(\d{3})$", name)
    return int(m.group(1)) / 100.0 if m else None


n = len(states)          # 枚 = A + B1..B(n-1) + A2 = n + 1 枚
print("状態 %d（%s）・しきい値 %s" % (n, ", ".join("%s:%s" % s for s in states), thrs))
allr = {}
for fr in a.frames.split(","):
    files = [find(fr, i, n) for i in range(n + 1)]
    if any(f is None for f in files):
        print("🔴 %s: 枚が欠けている = %s" % (fr, [i for i, f in enumerate(files) if f is None]))
        continue
    by = {}
    for i, (nm, vh) in enumerate(states):
        if nm == "WARM":
            continue          # 🔴 1 枚目（置いた直後 1.5 秒）は落ち着く前 = 数えない（sweep_b40 で A と A2 が機体の縁で 77k px 違った）
        by.setdefault(nm, {}).setdefault(vh, files[i])
    first_v = by[states[1][0]]["v"] if states[0][0] == "WARM" else files[0]
    for t in thrs:
        neg_a = int(diff_mask(first_v, files[n], t).sum())          # A2（最後の取り直し）と同じ状態の最初の枚
        hid = [by[nm]["h"] for nm in by if nm.startswith("AS") and "h" in by[nm]]   # 🔴 同じカメラ（ASSAULT の倍率違い）の隠した枚どうしだけ
        hid = list(dict.fromkeys(hid))
        neg_h = max(int(diff_mask(hid[0], h, t).sum()) for h in hid[1:]) if len(hid) > 1 else -1
        res = {}
        for nm in by:
            if "v" in by[nm] and "h" in by[nm]:
                res[nm] = shape(diff_mask(by[nm]["v"], by[nm]["h"], t))
        ref = res.get(a.ref)
        # 🔴 形の陰性対照 = 同じ状態（A2 = 最初の出すと同じ）を最後にもう一度測った形の差（機体は数 px 揺れる = 画素の差ではなく形の数で比べる）
        rep_txt = ""
        n0 = states[1][0] if states[0][0] == "WARM" else states[0][0]
        if "h" in by.get(n0, {}):
            w1, h1, a1 = res[n0]
            w2, h2, a2_ = shape(diff_mask(files[n], by[n0]["h"], t))
            rep = max(abs(w2 / w1 - 1), abs(h2 / h1 - 1), abs(a2_ / a1 - 1)) if w1 and h1 and a1 else 9.0
            rep_txt = "・同じ状態の取り直しの形 幅 %+.1f%% 高さ %+.1f%% 面積 %+.1f%%（%s）" % (
                100 * (w2 / w1 - 1), 100 * (h2 / h1 - 1), 100 * (a2_ / a1 - 1), "✅" if rep <= 0.03 else "🔴 3% 超")
        print("== 框 %s・しきい値 %d ｜ 陰性対照: 隠した枚どうしの差 最大 %d px（%s）%s ｜ 参考: 取り直しの画素の差 %d px（機体の縁の揺れ）" % (
            fr, t, neg_h, "✅" if neg_h < 3000 else "🔴 背景かカメラが動いた", rep_txt, neg_a))
        for nm, (w, h, ar) in res.items():
            if ref and ref[2] > 0:
                print("   %-6s 幅 %6.0f px（%+5.1f%%）・高さ %5.0f px（%+5.1f%%）・面積 %7d px（%+5.1f%%）" % (
                    nm, w, 100 * (w / ref[0] - 1), h, 100 * (h / ref[1] - 1), ar, 100 * (ar / ref[2] - 1)))
            else:
                print("   %-6s 幅 %6.0f px・高さ %5.0f px・面積 %7d px" % (nm, w, h, ar))
        allr.setdefault(t, {})[fr] = res


def kstar(rows):
    """rows = [(K, lw, lh, la)] → K* = max(|lw|,|lh|,|la|) が最小の K（直線で補う）"""
    rows = sorted(rows)
    if len(rows) < 2:
        return None, None
    best = (9e9, None, None)
    k = rows[0][0]
    while k <= rows[-1][0] + 1e-9:
        for (k0, *v0), (k1, *v1) in zip(rows, rows[1:]):
            if k0 - 1e-9 <= k <= k1 + 1e-9:
                u = (k - k0) / (k1 - k0) if k1 > k0 else 0.0
                v = [v0[j] + (v1[j] - v0[j]) * u for j in range(3)]
                c = max(abs(x) for x in v)
                if c < best[0]:
                    best = (c, k, v)
                break
        k += 0.005
    return best[1], best[2]


for t, per in allr.items():
    pooled = {}
    for fr, res in per.items():
        ref = res.get(a.ref)
        if not ref or ref[2] == 0:
            continue
        rows = []
        for nm, (w, h, ar) in res.items():
            K = kval(nm)
            if K is None or w <= 0:
                continue
            r = (K, math.log(w / ref[0]), math.log(h / ref[1]), math.log(ar / ref[2]))
            rows.append(r)
            pooled.setdefault(K, []).append(r[1:])
        ks, v = kstar(rows)
        if ks is not None:
            print("K*（框 %s・しきい値 %d）= %.3f ｜ そのときの比 幅 %+.1f%%・高さ %+.1f%%・面積 %+.1f%%" % (fr, t, ks, *(100 * (math.exp(x) - 1) for x in v)))
    rows = [(K, *(sum(x[j] for x in L) / len(L) for j in range(3))) for K, L in pooled.items()]
    ks, v = kstar(rows)
    if ks is not None:
        print("🔴 K*（框をまとめる・しきい値 %d）= %.3f ｜ 比 幅 %+.1f%%・高さ %+.1f%%・面積 %+.1f%%" % (t, ks, *(100 * (math.exp(x) - 1) for x in v)))
