# -*- coding: utf-8 -*-
"""C-4H 段 4: 機体の「発光」の色を測る（読むだけ）。
   原本の glTF の材には発光が無い（emissiveFactor も emissiveTexture も無い = measure10.txt）。UE の中の発光は
   マスター材 M_XGear_Crystal（tools/ue/01_build_master_material.py）が基本色から作る:
       desat = Desaturation(基本色・線形) = 0.30 R + 0.59 G + 0.11 B（UE の Desaturation の既定の重み）
       mask  = clamp((desat − EmissiveThreshold 0.45) × EmissiveHardness 4.0, 0, 1)
       発光  = 基本色（線形）× mask × EmissiveIntensity 5.0
   → 面の上を面積に比例して標本し（テクスチャの UV を読む）、上の式で発光を出し、発光の強さで重みを付けた色相の分布を出す。
   比べる色 = チーム色（C++ XGearCCTuning.h の灯 / 盤面の材の印）。色相は sRGB に戻した値の HSV と、線形の HSV の両方。
   対照 = 配置済みの ASSAULT_01・DEFENDER_01（同じ材・同じ式）。"""
import colorsys, json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import glbview as V  # noqa: E402

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
N_SAMP = 600000
RNG = np.random.default_rng(1234)
THR, HARD, INTEN = 0.45, 4.0, 5.0
LUM = np.array([0.30, 0.59, 0.11])
TEAM = {  # 線形 RGB（真実源 = tools/ue/cpp_src/XGear/XGearCCTuning.h / tools/c2n/designer/design_c2nc.py の STATE_COL）
    "C++ 灯 青（候補 0 = 既定）": (0.20, 0.55, 1.00), "C++ 灯 青（候補 1）": (0.05, 0.75, 1.00), "C++ 灯 青（候補 2）": (0.55, 0.80, 1.00),
    "C++ 灯 赤": (1.00, 0.16, 0.20), "盤面の印 青（STATE_COL）": (0.10, 0.35, 1.00), "盤面の印 赤（STATE_COL）": (1.00, 0.10, 0.25),
}


def s2l(c):
    c = np.asarray(c, np.float64)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def l2s(c):
    c = np.clip(np.asarray(c, np.float64), 0, None)
    return np.where(c <= 0.0031308, 12.92 * c, 1.055 * np.power(c, 1 / 2.4) - 0.055)


def hue_of(rgb):
    """rgb (n,3) → 色相°（HSV）・彩度・明度"""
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
    d = np.abs((np.asarray(a) - b + 180.0) % 360.0 - 180.0)
    return d


def wq(x, w, qs):
    o = np.argsort(x)
    x, w = x[o], w[o]
    c = np.cumsum(w) / w.sum()
    return [float(x[min(len(x) - 1, np.searchsorted(c, q))]) for q in qs]


def circ_mean(h, w):
    a = np.radians(h)
    return float(np.degrees(np.arctan2((np.sin(a) * w).sum(), (np.cos(a) * w).sum())) % 360)


def sample(G, n):
    P, T, UV = G["P"], G["T"], G["UV"]
    A, B, C = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
    ar = 0.5 * np.linalg.norm(np.cross(B - A, C - A), axis=1)
    k = RNG.choice(len(T), size=n, p=ar / ar.sum())
    u, v = RNG.random(n), RNG.random(n)
    f = u + v > 1
    u[f], v[f] = 1 - u[f], 1 - v[f]
    uv = UV[T[k, 0]] * (1 - u - v)[:, None] + UV[T[k, 1]] * u[:, None] + UV[T[k, 2]] * v[:, None]
    tx = G["tex"]
    h_, w_ = tx.shape[:2]
    ui = np.clip((uv[:, 0] % 1.0) * (w_ - 1), 0, w_ - 1).astype(int)
    vi = np.clip((uv[:, 1] % 1.0) * (h_ - 1), 0, h_ - 1).astype(int)
    return tx[vi, ui] / 255.0, ar.sum()


out = {}
print("チーム色（線形 → sRGB の HSV 色相 / 線形の HSV 色相）:")
team_h = {}
for nm, c in TEAM.items():
    hs, _s, _v = hue_of(l2s(np.array([c])))
    hl, _s2, _v2 = hue_of(np.array([c]))
    team_h[nm] = (float(hs[0]), float(hl[0]))
    print("  %-26s 線形 %s → sRGB %s ｜ 色相 sRGB %.1f° / 線形 %.1f°" % (nm, c, np.round(l2s(np.array(c)), 3), hs[0], hl[0]))
red_h = [team_h["C++ 灯 赤"][0], team_h["盤面の印 赤（STATE_COL）"][0]]
blue_h = [team_h["C++ 灯 青（候補 0 = 既定）"][0], team_h["盤面の印 青（STATE_COL）"][0]]

for key in ("OPERATOR_01", "ASSAULT_01", "DEFENDER_01"):
    G = V.load(os.path.join(REPO, "assets", "ai_models", "core_conquest", "gears", key + ".glb"))
    srgb, area = sample(G, N_SAMP)
    lin = s2l(srgb)
    desat = lin @ LUM
    mask = np.clip((desat - THR) * HARD, 0, 1)
    emis = lin * mask[:, None] * INTEN
    epow = emis @ np.array([0.2126, 0.7152, 0.0722])          # 発光の輝度（線形・Rec.709 の重み）
    hs, ss, vs = hue_of(srgb)
    hl, sl, vl = hue_of(lin)
    on = mask > 0
    full = mask >= 1
    W = epow
    res = {"surface_frac_mask_gt0": float(on.mean()), "surface_frac_mask_1": float(full.mean()),
           "emis_lum_mean_over_surface": float(epow.mean()), "emis_lum_mean_over_glowing": float(epow[on].mean()) if on.any() else 0.0}
    print("\n=== %s ===" % key)
    print("  面の標本 %d（面積 %.4f・原本の単位）｜ 発光する面（mask > 0）%.2f%%・mask = 1 %.2f%% ｜ 発光の輝度の平均（線形）: 面全体 %.4f・発光する面 %.4f" % (
        N_SAMP, area, 100 * on.mean(), 100 * full.mean(), epow.mean(), res["emis_lum_mean_over_glowing"]))
    if on.any():
        mean_lin = (emis[on]).sum(0) / max(1e-12, mask[on].sum() * INTEN)     # 発光の色の平均（mask で重み・線形の基本色）
        mh_s = hue_of(l2s(mean_lin[None, :]))[0][0]
        mh_l = hue_of(mean_lin[None, :])[0][0]
        print("  発光の色の平均（線形の基本色を mask で重み）= %s → sRGB %s ｜ 色相 sRGB %.1f° / 線形 %.1f°" % (np.round(mean_lin, 3), np.round(l2s(mean_lin), 3), mh_s, mh_l))
        res["mean_lin"] = [float(x) for x in mean_lin]
        res["mean_hue_srgb"], res["mean_hue_lin"] = float(mh_s), float(mh_l)
        hq = wq(hs[on], W[on], (0.05, 0.25, 0.5, 0.75, 0.95))
        cm = circ_mean(hs[on], W[on])
        print("  発光の強さで重みを付けた色相（sRGB の HSV）: 円の平均 %.1f° ｜ p5 %.1f・p25 %.1f・p50 %.1f・p75 %.1f・p95 %.1f" % (cm, *hq))
        sq = wq(ss[on], W[on], (0.05, 0.5, 0.95))
        vq = wq(vs[on], W[on], (0.05, 0.5, 0.95))
        print("  同じ重みの彩度（sRGB）p5 %.2f・p50 %.2f・p95 %.2f ｜ 明度 p5 %.2f・p50 %.2f・p95 %.2f" % (*sq, *vq))
        res.update({"hue_circmean_srgb": cm, "hue_q_srgb": hq, "sat_q": sq, "val_q": vq})
        # 色相の帯ごとの発光の割合（30° ごと）
        bins = np.arange(0, 361, 30)
        hh, _ = np.histogram(hs[on], bins=bins, weights=W[on])
        hh = hh / hh.sum()
        print("  色相の帯（30° ごと・発光の輝度の割合）: " + " ".join("%d–%d:%.1f%%" % (bins[i], bins[i + 1], 100 * hh[i]) for i in range(len(hh)) if hh[i] >= 0.0005))
        res["hue_hist30"] = [float(x) for x in hh]
        # チーム色との色相の距離（発光の強さで重み）
        for nm_, hset in (("赤", red_h), ("青", blue_h)):
            dmin = np.min(np.stack([hdist(hs[on], h0) for h0 in hset]), 0)
            fr20 = float(W[on][dmin <= 20].sum() / W[on].sum())
            fr30 = float(W[on][dmin <= 30].sum() / W[on].sum())
            dq = wq(dmin, W[on], (0.05, 0.5))
            print("  %s（色相 %s）との色相の差: 重み付きの p5 %.1f°・p50 %.1f° ｜ 差 ≤ 20° の発光 %.2f%%・≤ 30° %.2f%%" % (
                nm_, "・".join("%.1f°" % h0 for h0 in hset), dq[0], dq[1], 100 * fr20, 100 * fr30))
            res["to_" + ("red" if nm_ == "赤" else "blue")] = {"p5": dq[0], "p50": dq[1], "le20": fr20, "le30": fr30}
        # 彩度の高い発光だけ（彩度 ≥ 0.5 = 色として読まれる側）
        hi_s = on & (ss >= 0.5)
        if hi_s.any():
            cm2 = circ_mean(hs[hi_s], W[hi_s])
            hq2 = wq(hs[hi_s], W[hi_s], (0.05, 0.5, 0.95))
            dmin = np.min(np.stack([hdist(hs[hi_s], h0) for h0 in red_h]), 0)
            print("  うち彩度 ≥ 0.5 の発光（発光の輝度の %.1f%%）: 色相 円の平均 %.1f°・p5 %.1f・p50 %.1f・p95 %.1f ｜ 赤との差 ≤ 20° %.2f%%" % (
                100 * W[hi_s].sum() / W[on].sum(), cm2, *hq2, 100 * W[hi_s][dmin <= 20].sum() / W[hi_s].sum()))
            res["hi_sat"] = {"share": float(W[hi_s].sum() / W[on].sum()), "circmean": cm2, "q": hq2, "red_le20": float(W[hi_s][dmin <= 20].sum() / W[hi_s].sum())}
    # 基本色そのもの（発光しない面も含む）の明るい画素（sRGB の明度 ≥ 0.8）
    br = vs >= 0.8
    if br.any():
        cmb = circ_mean(hs[br], np.ones(br.sum()))
        print("  （参考）基本色の明るい標本（sRGB の明度 ≥ 0.8・面の %.2f%%）の色相 円の平均 %.1f°・p5/p50/p95 %s" % (100 * br.mean(), cmb, [round(x, 1) for x in wq(hs[br], np.ones(br.sum()), (0.05, 0.5, 0.95))]))
    out[key] = res
json.dump({"team_hue": team_h, "gears": out}, open(os.path.join(HERE, "emis_color.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
