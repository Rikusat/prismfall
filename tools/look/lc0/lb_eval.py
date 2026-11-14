# -*- coding: utf-8 -*-
"""L-B 段 1: 盤面の数（段 0 の c3_eval と同じ計器 = lb_gap.metrics）。状態ごとに、置いたカメラの框の中央値 + 暗い東（d3m・d3mR）の p10（空とチーム色と自機を除く = 下限 37）
   + 主色 3 つの割合。使い方: py -3 lb_eval.py <枚の dir> <類の色の状態> <状態,状態…> [--aer vf,va,xcv,xhp]"""
import glob
import io
import json
import os
import sys

import numpy as np

sys.path.insert(0, r"C:\Users\佐藤　陸\prismfall\prismfall\tools\look")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import lb_gap as G  # noqa: E402

d, id_sfx, states = sys.argv[1], sys.argv[2], sys.argv[3].split(",")
AER = ["vf", "va", "xcv", "xhp"]
for i, a in enumerate(sys.argv):
    if a == "--aer":
        AER = sys.argv[i + 1].split(",")
idx = {c: i + 1 for i, c in enumerate(G.GEOM_ORDER)}
TEAM = [idx[c] for c in ("BASE_A", "BASE_B", "GLOW_A", "GLOW_B")]
FLOOR = [idx[c] for c in ("ROAD", "PLAZA", "ARENA")]


def fr(n, s):
    c = glob.glob(os.path.join(d, "frame_*_%s_%s.png" % (n, s)))
    c = [q for q in c if os.path.basename(q).split("_", 2)[2] == "%s_%s.png" % (n, s)]      # 🔴 Windows の glob は大文字小文字を分けない（va と vA）
    return c[0] if len(c) == 1 else None


def hue_stats(rgb, m):
    c = rgb.astype(np.float32) / 255.0
    mx, mn = c.max(-1), c.min(-1)
    dd = mx - mn
    h = np.zeros_like(mx)
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    nz = dd > 1e-6
    rm = nz & (mx == r)
    gm = nz & (mx == g) & ~rm
    bm = nz & ~rm & ~gm
    h[rm] = (60 * ((g[rm] - b[rm]) / dd[rm])) % 360
    h[gm] = 60 * ((b[gm] - r[gm]) / dd[gm]) + 120
    h[bm] = 60 * ((r[bm] - g[bm]) / dd[bm]) + 240
    s = np.where(mx > 1e-6, dd / np.maximum(mx, 1e-6), 0)
    w = s[m]
    hh = h[m]
    tot = max(1e-6, float(w.sum()))
    return float(w[(hh >= 195) & (hh <= 320)].sum() / tot), float(w[(hh >= 225) & (hh <= 255)].sum() / tot), float(w.mean()), float(w[(hh < 60) | (hh > 330)].sum() / tot)


res = {}
KS = ("S1_shadow_area", "S2_shadow_depth", "L2_ratio", "A1_steps", "A3_range", "L1_p10", "L1_p50", "L1_p98", "E1_core_area", "M1_flat", "E3_ring_over_core")
print("| 状態 | S1 陰の面積 | S2 陰の深さ | L2 明暗の比 | A1 明暗の段 | 面の L* p10 / p50 / p98 | 白飛び | M1 無地の面積 | E3 環 ÷ 芯 | 床の無地 | 暗い東 d3m / d3mR の p10（≥ 37）| 主色 3 つ / 青〜藍 / 暖色 / 彩度 |")
for sfx in states:
    ms, hs, fl = [], [], []
    for n in AER:
        p, ip = fr(n, sfx), fr(n, id_sfx)
        if not p or not ip:
            continue
        rgb, valid = G.load(p)
        cm = G.class_map(ip, (rgb.shape[1], rgb.shape[0]))
        m = G.metrics(rgb, valid, cm == 0, None)
        ms.append(m)
        hs.append(hue_stats(rgb, cm != 0))
        fm = np.isin(cm, FLOOR)
        if fm.sum() > 5000:
            fl.append(G.metrics(rgb, valid, cm == 0, fm).get("M1_flat", float("nan")))
    if not ms:
        continue
    med = {k: float(np.median([m.get(k, float("nan")) for m in ms])) for k in KS}
    p10 = []
    for n in ("d3m", "d3mR"):
        p, ip = fr(n, sfx), fr(n, id_sfx)
        if not p or not ip:
            p10.append(float("nan"))
            continue
        rgb, valid = G.load(p)
        cm = G.class_map(ip, (rgb.shape[1], rgb.shape[0]))
        L, _ = G.lstar(rgb)
        keep = (cm != 0) & ~np.isin(cm, TEAM)
        keep[int(0.62 * L.shape[0]):, int(0.25 * L.shape[1]):int(0.75 * L.shape[1])] = False
        p10.append(float(np.percentile(L[keep], 10)))
    hm = np.median(np.array(hs), 0)
    res[sfx] = dict(med, p10_d3m=p10[0], p10_d3mR=p10[1], main3=float(hm[0]), blue=float(hm[1]), sat=float(hm[2]), warm=float(hm[3]), floor_flat=float(np.median(fl)) if fl else None)
    print("| %s | %.1f%% | %.2f | %.1f | %.0f | %.1f / %.1f / %.1f | %.2f%% | %.1f%% | %.2f | %s | %.1f / %.1f %s | %.3f / %.3f / %.3f / %.3f |" % (
        sfx, 100 * med["S1_shadow_area"], med["S2_shadow_depth"], med["L2_ratio"], med["A1_steps"], med["L1_p10"], med["L1_p50"], med["L1_p98"], 100 * med["E1_core_area"],
        100 * med["M1_flat"], med["E3_ring_over_core"], ("%.1f%%" % (100 * np.median(fl))) if fl else "-", p10[0], p10[1],
        "✅" if np.nanmin(p10) >= 37 else "🔴", hm[0], hm[1], hm[3], hm[2]))
json.dump(res, io.open(os.path.join(d, "lb_eval.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
