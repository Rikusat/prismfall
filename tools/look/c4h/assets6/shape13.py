# -*- coding: utf-8 -*-
"""C-4H 段 6: 置かれた 13 体と前の原本 5 体の形を数で読む（読むだけ）。前の版の tools/look/c4h/assets3/shape3.py と同じ物差し（同じ式・同じ帯）に、
   部品ごとの読みを足した: 上から見た高さの地図（切り欠き・溝・凹み）・高さの帯ごとの幅（10 段）・輪郭の内の向こうが見える割合（3 方向）・高さの空き（浮いた塊）・足跡の辺の数。
   局所の軸 = cc_face_fit.load_local（x = 長手 L・y = 短手 T・z = 上・底の中心が原点）。
   py -3 -X utf8 shape13.py <前の原本の dir>"""
import io, json, math, os, sys
import numpy as np
REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(REPO, "tools", "c2n", "kit"))
sys.path.insert(0, os.path.join(REPO, "tools"))
sys.path.insert(0, os.path.join(REPO, "tools", "look", "c4h", "assets"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import cc_face_fit as FF  # noqa: E402
import cc_kit_intake as KI  # noqa: E402
import shape_probe as SP  # noqa: E402   # 前の版の輪郭の道具（raster・holes）

OLD = sys.argv[1]
RAW = KI.RAW_ROOT
NEW = [("E2", "isle", "CC_RELIC_PLINTH_01"), ("E13", "bridge", "CC_TB_BAR_01"), ("E8", "bridge", "CC_TB_RIB_01"), ("E11", "bridge", "CC_TB_BUFFER_01"),
       ("E14", "bridge", "CC_TB_HATCH_COLLAR_01"), ("E18", "bridge", "CC_TB_PIVOT_01"), ("E19", "bridge", "CC_TB_CABLE_EYE_01"), ("E10", "bridge", "CC_TB_SADDLE_01"),
       ("E16", "bridge", "CC_TB_HEAD_CORBEL_01"), ("#40", "halo", "CC_PIER_BASE_01"), ("#41", "halo", "CC_PIER_SHAFT_01"), ("#42", "halo", "CC_PIER_SHAFT_02"),
       ("#43", "halo", "CC_PIER_CAPITAL_01")]
OLDK = [("E13", "CC_TB_BAR_01"), ("E8", "CC_TB_RIB_01"), ("E11", "CC_TB_BUFFER_01"), ("E14", "CC_TB_HATCH_COLLAR_01"), ("E10", "CC_TB_SADDLE_01")]


def shape(path):
    tris, ext = FF.load_local(path)
    L, T, H = ext
    lo, hi = np.array([-L / 2, -T / 2, 0.0]), np.array([L / 2, T / 2, H])
    maps = FF.depth_maps(tris, lo, hi)
    N = FF.N
    zz = (np.arange(N) + 0.5) / N
    band = (zz >= 0.2) & (zz <= 0.8)
    res = {"ext_LTH": [L, T, H], "L/H": L / H, "T/H": T / H, "L/T": L / T}
    rec = {}
    for ax, nm in ((1, "T"), (0, "L")):
        dmin, dmax = maps[ax]
        for sg, arr in (("-", dmin), ("+", 1.0 - dmax)):
            sub = arr[:, band]
            fin = np.isfinite(sub)
            deep = (sub > 0.10) & fin
            rec[sg + nm] = {"recess_gt10pct": float(deep.sum() / max(1, sub.size)), "see_through": float((~fin).mean())}
    res["faces_mid_band"] = rec
    dmin2, dmax2 = maps[2]
    cov = np.isfinite(dmax2)
    res["top_cover"] = float(cov.mean())
    res["top_quadrants(-x-y,+x-y,-x+y,+x+y)"] = [round(float(v), 3) for v in (cov[:N // 2, :N // 2].mean(), cov[N // 2:, :N // 2].mean(), cov[:N // 2, N // 2:].mean(), cov[N // 2:, N // 2:].mean())]
    top = np.where(cov, dmax2, np.nan)            # 上から見た最も高い面（0〜1 = 高さの割合）
    res["top_flat_ge_0.95H"] = float(np.nanmean(top >= 0.95)) if cov.any() else 0.0
    # 上の面の高さの分布（切り欠き・溝）: 0.05 刻みの度数
    hist = np.histogram(top[cov], bins=20, range=(0, 1))[0] / max(1, cov.sum())
    res["top_height_hist_0.05"] = [round(float(v), 3) for v in hist]
    res["_top"] = top
    P = np.array([p for t in tris for p in t])
    Tn = np.arange(len(P)).reshape(-1, 3)
    Lx, Ty, Hz = (P[:, 0] - lo[0]) / L, (P[:, 1] - lo[1]) / T, P[:, 2] / H
    for nm, (U, V) in (("front_LxH", (Lx, Hz)), ("side_TxH", (Ty, Hz)), ("top_LxT", (Lx, Ty))):
        M = SP.raster(U, V, Tn, n=192)
        hf, hullf = SP.holes(M)
        res[nm] = {"cover": float(M.mean()), "see_through_in_outline": float(hf)}
        res["_" + nm] = M
    # 高さの帯ごとの幅（10 段・三角形の辺の標本も入れる）
    A, B_, C = P[0::3], P[1::3], P[2::3]
    samp = np.concatenate([P] + [(A * (1 - t) + B_ * t) for t in (0.25, 0.5, 0.75)] + [(B_ * (1 - t) + C * t) for t in (0.25, 0.5, 0.75)] + [(C * (1 - t) + A * t) for t in (0.25, 0.5, 0.75)])
    prof = []
    for k in range(10):
        m = (samp[:, 2] >= k * H / 10) & (samp[:, 2] < (k + 1) * H / 10 + (1e-9 if k == 9 else 0))
        prof.append((round(float((samp[m, 0].max() - samp[m, 0].min()) / L), 3), round(float((samp[m, 1].max() - samp[m, 1].min()) / T), 3)) if m.sum() > 3 else None)
    res["width_by_height10(L,T)"] = prof
    # 高さの空き（その高さの帯に頂点が 1 つも無い = 上の塊が浮いている）: 100 段
    occ = np.zeros(100, bool)
    for k in range(100):
        occ[k] = bool(((samp[:, 2] >= k * H / 100) & (samp[:, 2] < (k + 1) * H / 100 + 1e-9)).any())
    res["empty_height_bands_of_100"] = [int(k) for k in np.flatnonzero(~occ)]
    # 足跡の辺の数（上から見た輪郭の凸包の向きの度数 = 多角形の辺）: 底 30% の頂点の凸包
    bot = samp[samp[:, 2] <= 0.3 * H][:, :2]
    try:
        from scipy.spatial import ConvexHull
        hv = bot[ConvexHull(bot).vertices]
        ang = []
        for i in range(len(hv)):
            d = hv[(i + 1) % len(hv)] - hv[i]
            ln = float(np.hypot(*d))
            if ln > 0.04 * max(L, T):
                ang.append((round(math.degrees(math.atan2(d[1], d[0])) % 180.0, 0), round(ln, 3)))
        res["bottom30_hull_long_edges(deg_mod180,len)"] = ang
    except Exception as e:  # noqa: BLE001
        res["bottom30_hull_long_edges(deg_mod180,len)"] = "scipy 無し %r" % e
    return res


def show(label, r):
    L, T, H = r["ext_LTH"]
    rec = r["faces_mid_band"]
    print("%s | 長 %.3f × 短 %.3f × 高 %.3f（L/H %.2f・T/H %.2f・L/T %.2f）" % (label, L, T, H, r["L/H"], r["T/H"], r["L/T"]))
    print("   面のくぼみ（高さ 20〜80%%・奥へ > 10%% の割合 / 抜け）: %s" % " ・ ".join("%s %.0f%% / %.0f%%" % (k, 100 * v["recess_gt10pct"], 100 * v["see_through"]) for k, v in rec.items()))
    print("   輪郭の内の向こうが見える: 正面 L×H %.1f%% ・ 側面 T×H %.1f%% ・ 上 L×T %.1f%% ｜ 上から見た占有 %.0f%%（象限 %s）・頂の平ら（≥ 0.95H）%.0f%%" % (
        100 * r["front_LxH"]["see_through_in_outline"], 100 * r["side_TxH"]["see_through_in_outline"], 100 * r["top_LxT"]["see_through_in_outline"],
        100 * r["top_cover"], r["top_quadrants(-x-y,+x-y,-x+y,+x+y)"], 100 * r["top_flat_ge_0.95H"]))
    print("   上の面の高さ（0.05 刻みの度数・底 → 頂）: %s" % r["top_height_hist_0.05"])
    print("   高さの帯ごとの幅（L, T ÷ 外接・底 → 頂・10 段）: %s" % r["width_by_height10(L,T)"])
    print("   頂点の無い高さの帯（100 段の番号）: %s ｜ 底 30%% の凸包の長い辺（向き°・長さ）: %s" % (r["empty_height_bands_of_100"] or "無し", r["bottom30_hull_long_edges(deg_mod180,len)"]))


out = {"new": {}, "old": {}}
print("=== 置かれた 13 体（原本・読むだけ）===")
for lab, g, k in NEW:
    r = shape(os.path.join(RAW, g, k + ".glb"))
    show("%s %s" % (lab, k), r)
    out["new"][k] = {kk: vv for kk, vv in r.items() if not kk.startswith("_")}
    np.save(os.path.join(os.environ.get("SHAPE_NPY", HERE), "top_%s.npy" % k), np.nan_to_num(r["_top"], nan=-1.0)) if os.environ.get("SHAPE_NPY") else None
print()
print("=== 前の原本 5 体（影の写し・同じ物差し）===")
for lab, k in OLDK:
    r = shape(os.path.join(OLD, k + ".glb"))
    show("%s（旧）%s" % (lab, k), r)
    out["old"][k] = {kk: vv for kk, vv in r.items() if not kk.startswith("_")}
json.dump(out, io.open(os.path.join(HERE, "shape13.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
