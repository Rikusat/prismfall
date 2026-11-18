# -*- coding: utf-8 -*-
"""C-4H 段 8: 機体の「発光」の色の見込み【導】（読むだけ・前の版 = assets3/emis_color.py の作法をそのまま）。
   原本の glTF の材には発光が無い（emissiveFactor も emissiveTexture も無い = measure8.txt）。UE の中の発光は
   マスター材 M_XGear_Crystal（tools/ue/01_build_master_material.py・02 が掛ける MI の親）が基本色から作る:
       desat = 0.30 R + 0.59 G + 0.11 B（基本色・線形）/ mask = clamp((desat − 0.45) × 4.0, 0, 1) / 発光 = 基本色 × mask × 5.0
   → 面を面積に比例して 600,000 点標本し、上の式で発光を出し、発光の強さで重みを付けた色相の分布を出す。
   🔴 今の UE の網の材 = MI_XGear_CC_<鍵>（親 M_XGear_Crystal）= uasset の名前の表で読んだ（10_build_f2 の MI_GearCore4_* は今は網に付いていない）。
   対照 = ASSAULT・前の DEFENDER（= JAMMER）・OPERATOR が前の版の数（円の平均 236.7 / 251.5 / 37.2°）を再現するか。
   チーム色 = C++ XGearCCTuning.h（BlueCands・Red・線形）と盤面の印（design の STATE_COL）。
   + 色覚の模擬（Machado 2009・強さ 1.0・線形 RGB に掛ける）: 発光の平均の色とチーム色の CIELAB の差（ΔE76・色を最大の成分 = 1 にそろえてから）。
   py -3 -B -X utf8 emis_color8.py > emis_color8.txt   （emis_color8.json も書く）"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import glbview as V  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
N_SAMP = 600000
THR, HARD, INTEN = 0.45, 4.0, 5.0
LUM = np.array([0.30, 0.59, 0.11])
TEAM = {"C++ 灯 青（候補 0 = 既定）": (0.20, 0.55, 1.00), "C++ 灯 青（候補 1）": (0.05, 0.75, 1.00), "C++ 灯 青（候補 2）": (0.55, 0.80, 1.00),
        "C++ 灯 赤": (1.00, 0.16, 0.20), "盤面の印 青（STATE_COL）": (0.10, 0.35, 1.00), "盤面の印 赤（STATE_COL）": (1.00, 0.10, 0.25)}
GEARS = [("DEFENDER_NEW", "新しいディフェンダー（→ DEFENDER_01）"), ("SUPPORT_01", "サポート"), ("DEFENDER_01", "ジャマー（前のディフェンダー → JAMMER_01）"),
         ("ASSAULT_01", "アサルト（対照）"), ("OPERATOR_01", "オペレーター（対照）")]
PREV = {"ASSAULT_01": 236.7, "DEFENDER_01": 251.5, "OPERATOR_01": 37.2}   # 前の版の円の平均（assets3/emis_color.txt）
MACHADO = {"1 型（P）": np.array([[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]]),
           "2 型（D）": np.array([[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]])}


def s2l(c):
    c = np.asarray(c, np.float64)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def l2s(c):
    c = np.clip(np.asarray(c, np.float64), 0, None)
    return np.where(c <= 0.0031308, 12.92 * c, 1.055 * np.power(c, 1 / 2.4) - 0.055)


def hue_of(rgb):
    r, g, b = rgb[:, 0], rgb[:, 1], rgb[:, 2]
    mx, mn = rgb.max(1), rgb.min(1)
    d = mx - mn
    h = np.zeros(len(rgb))
    nz = d > 1e-12
    rr = nz & (mx == r)
    gg = nz & (mx == g) & ~rr
    bb = nz & ~rr & ~gg
    h[rr] = (60 * ((g[rr] - b[rr]) / d[rr])) % 360
    h[gg] = 60 * ((b[gg] - r[gg]) / d[gg]) + 120
    h[bb] = 60 * ((r[bb] - g[bb]) / d[bb]) + 240
    s = np.where(mx > 1e-12, d / np.maximum(mx, 1e-12), 0)
    return h, s, mx


def hdist(a, b):
    return np.abs((np.asarray(a) - b + 180.0) % 360.0 - 180.0)


def wq(x, w, qs):
    o = np.argsort(x)
    x, w = x[o], w[o]
    c = np.cumsum(w) / w.sum()
    return [float(x[min(len(x) - 1, np.searchsorted(c, q))]) for q in qs]


def circ_mean(h, w):
    a = np.radians(h)
    return float(np.degrees(np.arctan2((np.sin(a) * w).sum(), (np.cos(a) * w).sum())) % 360)


def lab(lin):
    """線形 sRGB（最大の成分 = 1 にそろえる）→ CIELAB（D65）"""
    lin = np.asarray(lin, np.float64)
    lin = lin / max(lin.max(), 1e-12)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    X, Y, Z = M @ lin
    Xn, Yn, Zn = 0.95047, 1.0, 1.08883

    def f(t):
        return np.cbrt(t) if t > (6 / 29) ** 3 else t / (3 * (6 / 29) ** 2) + 4 / 29
    return np.array([116 * f(Y / Yn) - 16, 500 * (f(X / Xn) - f(Y / Yn)), 200 * (f(Y / Yn) - f(Z / Zn))])


def sample(G, n, rng):
    P, T, UV = G["P"], G["T"], G["UV"]
    A, B, C = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
    ar = 0.5 * np.linalg.norm(np.cross(B - A, C - A), axis=1)
    k = rng.choice(len(T), size=n, p=ar / ar.sum())
    u, v = rng.random(n), rng.random(n)
    f = u + v > 1
    u[f], v[f] = 1 - u[f], 1 - v[f]
    uv = UV[T[k, 0]] * (1 - u - v)[:, None] + UV[T[k, 1]] * u[:, None] + UV[T[k, 2]] * v[:, None]
    tx = G["tex"]
    h_, w_ = tx.shape[:2]
    ui = np.clip((uv[:, 0] % 1.0) * (w_ - 1), 0, w_ - 1).astype(int)
    vi = np.clip((uv[:, 1] % 1.0) * (h_ - 1), 0, h_ - 1).astype(int)
    return tx[vi, ui] / 255.0


out = {}
print("チーム色（線形 → sRGB の HSV 色相）:")
team_h = {}
for nm, c in TEAM.items():
    hs = hue_of(l2s(np.array([c])))[0][0]
    team_h[nm] = float(hs)
    print("  %-26s 線形 %s → 色相 %.1f°" % (nm, c, hs))
red_h = [team_h["C++ 灯 赤"], team_h["盤面の印 赤（STATE_COL）"]]
blue_h = [team_h["C++ 灯 青（候補 0 = 既定）"], team_h["盤面の印 青（STATE_COL）"]]
for raw, nm in GEARS:
    rng = np.random.default_rng(1234)
    G = V.load(os.path.join(REPO, "assets", "ai_models", "core_conquest", "gears", raw + ".glb"))
    srgb = sample(G, N_SAMP, rng)
    lin = s2l(srgb)
    mask = np.clip((lin @ LUM - THR) * HARD, 0, 1)
    emis = lin * mask[:, None] * INTEN
    W = emis @ np.array([0.2126, 0.7152, 0.0722])
    hs, ss, vs = hue_of(srgb)
    on = mask > 0
    res = {"name": nm, "glow_frac": float(on.mean()), "glow_full": float((mask >= 1).mean()), "emis_lum_mean": float(W.mean())}
    print("\n=== %s.glb = %s ===" % (raw, nm))
    print("  発光する面（mask > 0）%.2f%%・mask = 1 %.2f%% ｜ 発光の輝度の平均（線形・面全体）%.4f" % (100 * on.mean(), 100 * (mask >= 1).mean(), W.mean()))
    if on.any():
        mean_lin = emis[on].sum(0) / max(1e-12, mask[on].sum() * INTEN)
        mh = hue_of(l2s(mean_lin[None, :]))[0][0]
        cm = circ_mean(hs[on], W[on])
        hq = wq(hs[on], W[on], (0.05, 0.25, 0.5, 0.75, 0.95))
        print("  発光の色の平均（線形）%s → sRGB %s ｜ 色相 %.1f°" % (np.round(mean_lin, 3), np.round(l2s(mean_lin), 3), mh))
        print("  発光の強さで重みを付けた色相: 円の平均 %.1f° ｜ p5 %.1f・p25 %.1f・p50 %.1f・p75 %.1f・p95 %.1f%s" % (
            cm, *hq, ("（前の版 %.1f° = 差 %.1f°）" % (PREV[raw], hdist(cm, PREV[raw]))) if raw in PREV else ""))
        res.update({"mean_lin": mean_lin.tolist(), "mean_hue": float(mh), "circmean": cm, "hue_q": hq})
        bins = np.arange(0, 361, 30)
        hh, _ = np.histogram(hs[on], bins=bins, weights=W[on])
        hh = hh / hh.sum()
        print("  色相の帯（30° ごと・発光の輝度の割合）: " + " ".join("%d–%d:%.1f%%" % (bins[i], bins[i + 1], 100 * hh[i]) for i in range(len(hh)) if hh[i] >= 0.0005))
        for nm_, hset in (("赤", red_h), ("青", blue_h)):
            dmin = np.min(np.stack([hdist(hs[on], h0) for h0 in hset]), 0)
            fr20 = float(W[on][dmin <= 20].sum() / W[on].sum())
            fr30 = float(W[on][dmin <= 30].sum() / W[on].sum())
            dq = wq(dmin, W[on], (0.05, 0.5))
            print("  %s（%s）との色相の差: 重み付きの p5 %.1f°・p50 %.1f° ｜ 差 ≤ 20° の発光 %.1f%%・≤ 30° %.1f%%" % (
                nm_, "・".join("%.1f°" % h0 for h0 in hset), dq[0], dq[1], 100 * fr20, 100 * fr30))
            res["to_" + ("red" if nm_ == "赤" else "blue")] = {"p5": dq[0], "p50": dq[1], "le20": fr20, "le30": fr30}
        hi = on & (ss >= 0.5)
        if hi.any():
            hq2 = wq(hs[hi], W[hi], (0.05, 0.5, 0.95))
            print("  うち彩度 ≥ 0.5 の発光（発光の輝度の %.1f%%）: 色相 p5 %.1f・p50 %.1f・p95 %.1f" % (100 * W[hi].sum() / W[on].sum(), *hq2))
            res["hi_sat"] = {"share": float(W[hi].sum() / W[on].sum()), "q": hq2}
        # 色覚の模擬 + ΔE76（発光の平均の色 ↔ チーム色）
        L0 = lab(mean_lin)
        dd = {}
        for tn in ("C++ 灯 青（候補 0 = 既定）", "C++ 灯 赤"):
            tc = np.array(TEAM[tn])
            row = ["通常 %.0f" % np.linalg.norm(L0 - lab(tc))]
            dd[tn] = {"normal": float(np.linalg.norm(L0 - lab(tc)))}
            for mn, Mm in MACHADO.items():
                a_, b_ = np.clip(Mm @ mean_lin, 0, None), np.clip(Mm @ tc, 0, None)
                de = float(np.linalg.norm(lab(a_) - lab(b_)))
                row.append("%s %.0f" % (mn, de))
                dd[tn][mn] = de
            print("  発光の平均の色 ↔ %s の ΔE76: %s" % (tn, "・".join(row)))
        res["dE"] = dd
    out[raw] = res
with open(os.path.join(HERE, "emis_color8.json"), "w", encoding="utf-8") as fh:
    json.dump({"team_hue": team_h, "gears": out}, fh, ensure_ascii=False, indent=1)
