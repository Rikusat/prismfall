# -*- coding: utf-8 -*-
"""L-B 段 0: 光の釣り合いの掃引（ラン c3）の数。状態ごとに、置いたカメラの框 4 枚（vf・va・xcv・xhp）の中央値 + 暗い東（d3m・d3mR）の p10（空とチーム色を除く = Ric の決まり）+ 色（主色の割合）。"""
import glob
import io
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, r"C:\Users\佐藤　陸\prismfall\prismfall\tools\look")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import lb_gap as G  # noqa: E402

S = os.path.dirname(os.path.abspath(__file__))
C1, C3 = os.path.join(S, "c1"), os.path.join(S, "c3")
STATES = [("A", "既定（太陽 10 lx・空 4.0・EV −0.55）"), ("B3", "太陽 40・空 1.6・EV −0.75 + 距離場の陰 + VSM"), ("B1", "太陽 60・空 1.0・EV −0.85 + 同"),
          ("B2", "太陽 80・空 0.8・EV −1.0 + 同"), ("B4", "B1 + 太陽の色 1.0 : 0.78 : 0.70"), ("B5", "B1 + 床の粗さ 0.30〜0.55"), ("B6", "既定 + 床の粗さ 0.30〜0.55"),
          ("B7", "B1 + 霧 ×1.6"), ("A2", "既定（揺らぎ）")]
AER = ["vf", "va", "xcv", "xhp"]
idx = {c: i + 1 for i, c in enumerate(G.GEOM_ORDER)}
TEAM = [idx[c] for c in ("BASE_A", "BASE_B", "GLOW_A", "GLOW_B")]


def fr(d, n, s):
    c = glob.glob(os.path.join(d, "frame_*_%s_%s.png" % (n, s)))
    assert len(c) == 1, (n, s)
    return c[0]


def hue_stats(rgb, m):
    """主色 3 つ（195〜320°）の彩度加重の割合・青〜藍（225〜255°）・彩度の平均（la_metrics と同じ定義の写し）"""
    c = rgb.astype(np.float32) / 255.0
    mx, mn = c.max(-1), c.min(-1)
    d = mx - mn
    h = np.zeros_like(mx)
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    nz = d > 1e-6
    rm = nz & (mx == r)
    gm = nz & (mx == g) & ~rm
    bm = nz & ~rm & ~gm
    h[rm] = (60 * ((g[rm] - b[rm]) / d[rm])) % 360
    h[gm] = 60 * ((b[gm] - r[gm]) / d[gm]) + 120
    h[bm] = 60 * ((r[bm] - g[bm]) / d[bm]) + 240
    s = np.where(mx > 1e-6, d / np.maximum(mx, 1e-6), 0)
    w = s[m]
    hh = h[m]
    tot = max(1e-6, float(w.sum()))
    return float(w[(hh >= 195) & (hh <= 320)].sum() / tot), float(w[(hh >= 225) & (hh <= 255)].sum() / tot), float(w.mean()), float(w[(hh < 60) | (hh > 330)].sum() / tot)


res = {}
print("| 状態 | S1 陰の面積 | S2 陰の深さ（段）| L2 明暗の比 | A1 明暗の段 | A3 L* の幅 | 面の L* p10 / p50 / p98 | 白飛び（V > 0.95）| 暗い東 d3m / d3mR の p10（≥ 37）| 主色 3 つの割合 / 青〜藍 / 赤〜橙 / 彩度 |")
for sfx, lab in STATES:
    ms = []
    hs = []
    for n in AER:
        rgb, valid = G.load(fr(C3, n, sfx))
        cm = G.class_map(fr(C1, n, "B2"), (rgb.shape[1], rgb.shape[0]))
        m = G.metrics(rgb, valid, cm == 0, None)
        ms.append(m)
        hs.append(hue_stats(rgb, cm != 0))
    med = {k: float(np.median([m[k] for m in ms])) for k in ("S1_shadow_area", "S2_shadow_depth", "L2_ratio", "A1_steps", "A3_range", "L1_p10", "L1_p50", "L1_p98", "E1_core_area")}
    p10 = []
    for n in ("d3m", "d3mR"):
        rgb, valid = G.load(fr(C3, n, sfx))
        cm = G.class_map(fr(C1, n, "B2"), (rgb.shape[1], rgb.shape[0]))
        L, _ = G.lstar(rgb)
        keep = (cm != 0) & ~np.isin(cm, TEAM)
        keep[int(0.62 * L.shape[0]):, int(0.25 * L.shape[1]):int(0.75 * L.shape[1])] = False       # 自機（画面の下の中央）
        p10.append(float(np.percentile(L[keep], 10)))
    hm = np.median(np.array(hs), 0)
    res[sfx] = {"label": lab, **med, "p10_d3m": p10[0], "p10_d3mR": p10[1], "main3": float(hm[0]), "blue": float(hm[1]), "sat": float(hm[2]), "warm": float(hm[3])}
    print("| %s %s | %.1f%% | %.2f | %.1f | %.0f | %.1f | %.1f / %.1f / %.1f | %.2f%% | %.1f / %.1f %s | %.3f / %.3f / %.3f / %.3f |" % (
        sfx, lab, 100 * med["S1_shadow_area"], med["S2_shadow_depth"], med["L2_ratio"], med["A1_steps"], med["A3_range"], med["L1_p10"], med["L1_p50"], med["L1_p98"],
        100 * med["E1_core_area"], p10[0], p10[1], "✅" if min(p10) >= 37 else "🔴", hm[0], hm[1], hm[3], hm[2]))
json.dump(res, io.open(os.path.join(S, "c3_eval.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

W, H = 640, 360
for nm in ("vf", "xcv", "d3m", "xgw"):
    sh = Image.new("RGB", (W * 3, H * 3))
    d = ImageDraw.Draw(sh)
    for i, (sfx, lab) in enumerate(STATES):
        sh.paste(Image.open(fr(C3, nm, sfx)).convert("RGB").resize((W, H), Image.LANCZOS), ((i % 3) * W, (i // 3) * H))
        d.text(((i % 3) * W + 6, (i // 3) * H + 4), sfx, fill=(255, 255, 0))
    sh.save(os.path.join(S, "peek", "c3_%s.jpg" % nm), quality=86)
