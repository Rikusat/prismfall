# -*- coding: utf-8 -*-
"""C-4H 段 4: 可動橋の部品の形を数で読む（原本・読むだけ）。局所の軸 = cc_face_fit.load_local（x = 長手 L・y = 短手 T・z = 上・底の中心が原点）。
   ① 面ごとの「くぼみ」= 外接の面から奥へ（その辺の 10% 超）入っている画素の割合（高さの 20〜80% の帯）→ 開いた面・溝の面
   ② 3 方向の投影の「向こうが見える」割合（輪郭の内）= 枠（肋）・口（小屋）・柱の間（閂）
   ③ 上から見た足跡の占有（外接の箱に対する割合）と 4 象限ごとの占有（L 字なら 1 象限が空く）
   ④ 高さの段ごとの幅（底 → 頂）"""
import io, json, os, sys
import numpy as np
REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
sys.path.insert(0, os.path.join(REPO, "tools", "c2n", "kit"))
sys.path.insert(0, os.path.join(REPO, "tools"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import cc_face_fit as FF  # noqa: E402
import cc_kit_intake as KI  # noqa: E402
sys.path.insert(0, os.path.join(REPO, "tools", "look", "c4h", "assets"))
import shape_probe as SP  # noqa: E402   # 前の版の輪郭の道具（raster・holes）

reg = {r["key"]: r for r in KI.registry()}
KEYS = ["CC_TB_TOWER_01", "CC_TB_LIFTBEAM_01", "CC_TB_COUNTERWEIGHT_01", "CC_TB_RIB_01", "CC_TB_WINCH_01",
        "CC_TB_SADDLE_01", "CC_TB_BUFFER_01", "CC_TB_BAR_01", "CC_TB_HATCH_COLLAR_01"]
out = {}
for key in KEYS:
    tris, ext = FF.load_local(reg[key]["path"])
    L, T, H = ext
    lo, hi = np.array([-L / 2, -T / 2, 0.0]), np.array([L / 2, T / 2, H])
    maps = FF.depth_maps(tris, lo, hi)
    N = FF.N
    zz = (np.arange(N) + 0.5) / N
    band = (zz >= 0.2) & (zz <= 0.8)
    res = {"ext_LTH": [L, T, H]}
    # ① 面ごとのくぼみ（maps[k] = 軸 k に沿って見た奥行き（0〜1）の最小 / 最大。軸 0 = L（端の面）・軸 1 = T（長い面）・軸 2 = 上下）
    rec = {}
    for ax, nm in ((1, "T"), (0, "L")):
        dmin, dmax = maps[ax]
        # 格子 = (他の 2 軸)。高さは最後の軸（z）
        a_, b_ = [q for q in range(3) if q != ax]
        # depth_maps の格子は [u = 軸 a_, v = 軸 b_]。b_ が z（= 2）
        for sg, arr in (("-", dmin), ("+", 1.0 - dmax)):
            sub = arr[:, band]
            fin = np.isfinite(sub)
            deep = (sub > 0.10) & fin
            rec[sg + nm] = {"recess_gt10pct": float(deep.sum() / max(1, sub.size)), "see_through": float((~fin).mean())}
    res["faces_mid_band"] = rec
    # ③ 上から（軸 2 の地図 = 格子 [x, y]）
    dmin2, dmax2 = maps[2]
    cov = np.isfinite(dmax2)
    q = [cov[:N // 2, :N // 2].mean(), cov[N // 2:, :N // 2].mean(), cov[:N // 2, N // 2:].mean(), cov[N // 2:, N // 2:].mean()]
    res["top_cover"] = float(cov.mean())
    res["top_quadrants(-x-y,+x-y,-x+y,+x+y)"] = [round(float(v), 3) for v in q]
    # 高さの地図（上から見た最も高い面 = dmax2）の段: 頂の平らな所の割合
    top = np.where(cov, dmax2, np.nan)
    res["top_flat_ge_0.95H"] = float(np.nanmean(top >= 0.95)) if cov.any() else 0.0
    # ② 輪郭の内の「向こうが見える」（前の版の道具）
    P = np.array([p for t in tris for p in t])
    Tn = np.arange(len(P)).reshape(-1, 3)
    Lx = (P[:, 0] - lo[0]) / L
    Ty = (P[:, 1] - lo[1]) / T
    Hz = P[:, 2] / H
    for nm, (U, V) in (("front_LxH", (Lx, Hz)), ("side_TxH", (Ty, Hz)), ("top_LxT", (Lx, Ty))):
        M = SP.raster(U, V, Tn, n=192)
        hf, hullf = SP.holes(M)
        res[nm] = {"cover": float(M.mean()), "see_through_in_outline": float(hf)}
    # ④ 高さの段ごとの幅（L・T の差し渡し ÷ 外接）
    prof = []
    for k in range(5):
        m = (P[:, 2] >= k * H / 5) & (P[:, 2] < (k + 1) * H / 5 + (1e-9 if k == 4 else 0))
        prof.append((round(float((P[m, 0].max() - P[m, 0].min()) / L), 3), round(float((P[m, 1].max() - P[m, 1].min()) / T), 3)) if m.sum() > 3 else None)
    res["width_by_height(L,T)"] = prof
    out[key] = res
    print("%s | 長 %.3f × 短 %.3f × 高 %.3f（L/H %.2f・T/H %.2f）" % (key, L, T, H, L / H, T / H))
    print("   面のくぼみ（高さ 20〜80%%・奥へ > 10%% の割合 / 抜け）: %s" % " ・ ".join("%s %.0f%% / %.0f%%" % (k, 100 * v["recess_gt10pct"], 100 * v["see_through"]) for k, v in rec.items()))
    print("   輪郭の内の向こうが見える: 正面 L×H %.1f%% ・ 側面 T×H %.1f%% ・ 上 L×T %.1f%% ｜ 上から見た占有 %.0f%%（象限 %s）・頂の平ら（≥ 0.95H）%.0f%%" % (
        100 * res["front_LxH"]["see_through_in_outline"], 100 * res["side_TxH"]["see_through_in_outline"], 100 * res["top_LxT"]["see_through_in_outline"],
        100 * res["top_cover"], res["top_quadrants(-x-y,+x-y,-x+y,+x+y)"], 100 * res["top_flat_ge_0.95H"]))
    print("   高さの段ごとの幅（L, T ÷ 外接・底 → 頂）: %s" % prof)
json.dump(out, io.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "shape3.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
